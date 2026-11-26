"""Cross-feature HTTP acceptance, using a new local worksheet and database per test."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import secrets
from threading import Barrier

from fastapi.testclient import TestClient
import pytest

from classroom.main import create_app


@pytest.fixture
def classroom(tmp_path):
    options = {
        "data_dir": tmp_path / "data",
        "secrets_dir": tmp_path / "secrets",
        "teacher_key": secrets.token_urlsafe(24),
    }
    with TestClient(create_app(**options)) as client:
        teacher = {"Authorization": "Bearer " + options["teacher_key"]}
        assert client.post("/api/teacher/login", json={"key": options["teacher_key"]}).json() == {
            "role": "teacher"
        }
        yield client, teacher, options


def new_activity(client, teacher, layout="basic"):
    response = client.post("/api/activities", headers=teacher, json={
        "title": "整合驗收", "source": "demo", "reference": layout, "team_names": ["甲組", "乙組"],
    })
    response.raise_for_status()
    activity = response.json()
    students = {}
    for team in activity["teams"]:
        joined = client.post("/api/student/join", json={"code": team["code"]})
        assert joined.json() == {
            "role": "student", "team": team["name"], "activity_id": activity["id"]
        }
        students[team["name"]] = {"Authorization": "Bearer " + team["code"]}
    return f"/api/activities/{activity['id']}", activity, students


def submit(client, path, headers, question, answer):
    return client.post(path + "/answers", headers=headers, json={"question_id": question, "answer": answer})


def test_student_visibility_and_roles(classroom):
    client, teacher, _ = classroom
    path, activity, students = new_activity(client, teacher)
    other, _, _ = new_activity(client, teacher)
    a, b = students["甲組"], students["乙組"]
    q1, q2 = [q["id"] for q in activity["questions"][:2]]
    assert client.get(path).status_code == 401
    assert client.get(other, headers=a).status_code in {403, 404}
    assert client.get("/api/activities", headers=a).status_code == 403
    for operation in ("start", "end", "export"):
        assert client.post(path + "/" + operation, headers=a).status_code == 403
    assert client.get(path + "/worksheet", headers=a).status_code == 403

    assert activity["stage"] == "ready"
    assert submit(client, path, a, q1, "pending").status_code == 409
    assert client.post(path + "/export", headers=teacher).status_code == 409
    assert client.post(path + "/start", headers=teacher).json()["stage"] == "open"
    initial_b = client.get(path, headers=b).json()
    assert set(initial_b) == {"id", "title", "stage", "questions", "winners", "team", "mine"}
    assert all(set(question) == {"id"} for question in initial_b["questions"])
    assert initial_b["team"] == "乙組"
    assert initial_b["winners"] == initial_b["mine"] == []

    assert submit(client, path, a, q1, " \t ").status_code in {400, 422}
    assert submit(client, path, a, "missing-question", "unused").status_code in {400, 404, 422}
    receipt = {"question_id": q1, "answer": "甲組的有效答案"}
    assert submit(client, path, a, q1, receipt["answer"]).json() == receipt
    assert submit(client, path, a, q1, receipt["answer"]).json() == receipt
    assert submit(client, path, a, q1, "改答").status_code == 409
    assert client.get(path, headers=b).json() == initial_b
    assert client.get(path, headers=a).json()["mine"] == [receipt]
    b_receipt = {"question_id": q1, "answer": "乙組的有效答案"}
    assert submit(client, path, b, q1, b_receipt["answer"]).json() == b_receipt
    assert client.get(path, headers=b).json()["mine"] == [b_receipt]
    progress = client.get(path, headers=teacher).json()["submissions"]
    assert [(s["team"], s["answer"]) for s in progress] == [
        ("甲組", receipt["answer"]), ("乙組", b_receipt["answer"])
    ]
    assert progress[0]["sequence"] < progress[1]["sequence"]

    expected = [{"team": "甲組", **receipt}]
    assert client.post(path + "/end", headers=teacher).json()["winners"] == expected
    assert submit(client, path, a, q1, receipt["answer"]).json() == receipt
    assert submit(client, path, a, q1, "更動").status_code == 409
    assert submit(client, path, a, q2, "太晚").status_code == 409
    assert client.post(path + "/start", headers=teacher).status_code == 409
    for role in (teacher, a, b):
        final = client.get(path, headers=role).json()
        assert final["stage"] == "closed"
        assert final["winners"] == expected
    assert client.get(path, headers=teacher).json()["submissions"] == progress


def test_concurrent_teams_and_close_serialize(classroom):
    client, teacher, _ = classroom
    path, activity, students = new_activity(client, teacher)
    q1, q2 = [q["id"] for q in activity["questions"][:2]]
    client.post(path + "/start", headers=teacher).raise_for_status()
    gate = Barrier(2)

    def race(action):
        gate.wait(timeout=10)
        return action()

    with ThreadPoolExecutor(max_workers=2) as pool:
        pending = [pool.submit(race, lambda t=team: submit(client, path, students[t], q1, t)) for team in students]
        for attempt in pending:
            attempt.result(timeout=15).raise_for_status()
        gate = Barrier(2)
        close = pool.submit(race, lambda: client.post(path + "/end", headers=teacher))
        submit_last = pool.submit(race, lambda: submit(client, path, students["甲組"], q2, "最後一筆"))
        close.result(timeout=15).raise_for_status()
        last = submit_last.result(timeout=15)
    assert last.is_success or last.status_code == 409
    final = client.get(path, headers=teacher).json()
    first_question = sorted(
        [s for s in final["submissions"] if s["question_id"] == q1], key=lambda s: s["sequence"]
    )
    assert {s["team"] for s in first_question} == set(students)
    assert len(first_question) == 2
    assert first_question[0]["sequence"] < first_question[1]["sequence"]
    first = first_question[0]
    expected = [{key: first[key] for key in ("team", "question_id", "answer")}]
    if last.is_success:
        expected.append({"team": "甲組", "question_id": q2, "answer": "最後一筆"})
    assert final["winners"] == expected
    assert len(final["submissions"]) == len(expected) + 1


@pytest.mark.parametrize(("layout", "expected_ids", "rows", "answer_col"), [
    ("basic", ["1", "2", "3", "4", "5", "6"], [4, 6, 8, 10, 12, 14], 6),
    ("shifted", ["A", "B", "C"], [6, 9, 11], 1),
])
def test_winners_written_only_to_original_cells(classroom, layout, expected_ids, rows, answer_col):
    client, teacher, options = classroom
    path, activity, students = new_activity(client, teacher, layout)
    untouched_path, _, _ = new_activity(client, teacher, layout)
    for current in (path, untouched_path):
        client.post(current + "/start", headers=teacher).raise_for_status()
    ids = [q["id"] for q in activity["questions"]]
    assert ids == expected_ids
    q1, q2 = ids[:2]
    answer1, answer2 = "=1+2", "  保留逐字內容  "
    submit(client, path, students["乙組"], q1, answer1).raise_for_status()
    submit(client, path, students["甲組"], q1, "另一組稍後送達").raise_for_status()
    submit(client, path, students["甲組"], q2, answer2).raise_for_status()
    for current in (path, untouched_path):
        client.post(current + "/end", headers=teacher).raise_for_status()
    before = client.get(path + "/worksheet", headers=teacher).json()
    other_before = client.get(untouched_path + "/worksheet", headers=teacher).json()
    grid = deepcopy(before["grid"])
    # Expected worksheet positions are independent of the production parser.
    for row_index, value in zip(rows, (answer1, answer2)):
        row = grid[row_index]
        if len(row) <= answer_col:
            row.extend([""] * (answer_col + 1 - len(row)))
        assert row[answer_col] == ""
        row[answer_col] = value

    assert client.post(path + "/export", headers=teacher).json() == {"written": 2, "unchanged": 0}
    expected_sheet = {"title": before["title"], "grid": grid}
    assert client.get(path + "/worksheet", headers=teacher).json() == expected_sheet
    assert client.post(path + "/export", headers=teacher).json() == {"written": 0, "unchanged": 2}
    assert client.get(untouched_path + "/worksheet", headers=teacher).json() == other_before
    with TestClient(create_app(**options)) as reopened:
        assert reopened.get(path + "/worksheet", headers=teacher).json() == expected_sheet
        assert reopened.get(path, headers=students["乙組"]).json()["stage"] == "closed"
