"""SQLite contract and race checks; each case uses its own temporary file."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from classroom.errors import AppError
from classroom.store import Store


@pytest.fixture
def mapping():
    return {
        "source": "demo",
        "reference": "worksheet1",
        "sheet_title": "練習",
        "questions": [
            {"id": str(i), "prompt": f"題目 {i}", "row": i, "col": 2, "original": ""}
            for i in (1, 2, 3)
        ],
    }


@pytest.fixture
def activity(tmp_path, mapping):
    store = Store(tmp_path / "class.db")
    activity_id = store.create_activity("測驗", mapping, ["A", "B"])
    return store, activity_id


def expect_status(status, call, *args):
    with pytest.raises(AppError) as exc:
        call(*args)
    assert exc.value.status == status


def simultaneous(*operations):
    barrier = Barrier(len(operations))

    def run(operation):
        barrier.wait(timeout=10)
        try:
            return operation()
        except AppError as exc:
            return exc.status

    with ThreadPoolExecutor(max_workers=len(operations)) as pool:
        return list(pool.map(run, operations))


def test_creation_identity_and_persistence(tmp_path, mapping):
    path = tmp_path / "nested" / "class.db"
    store = Store(path)
    first = store.create_activity("舊", mapping, ["A", "B"])
    second = store.create_activity("新", mapping, ["A"])
    first_teams = store.state(first)["teams"]
    second_teams = store.state(second)["teams"]
    codes = [t["code"] for t in first_teams + second_teams]
    assert len(set(codes)) == len(codes)
    assert [t["name"] for t in first_teams] == ["A", "B"]
    for team in first_teams:
        assert store.find_team(team["code"]) == (first, team["name"])
    assert store.find_team(second_teams[0]["code"]) == (second, "A")
    expect_status(401, store.find_team, "invalid")
    expect_status(403, store.state, second, "B")
    expect_status(403, store.submit, second, "B", "1", "wrong room")
    expect_status(404, store.state, second + 1)
    assert store.list_activities() == [
        {"id": second, "title": "新", "stage": "ready", "question_count": 3},
        {"id": first, "title": "舊", "stage": "ready", "question_count": 3},
    ]
    store.transition(first, "open")
    store.submit(first, "A", "1", "原答")
    reopened = Store(path)
    assert reopened.state(first, "A")["stage"] == "open"
    assert reopened.find_team(codes[0]) == (first, "A")
    assert reopened.state(first, "A")["mine"] == [{"question_id": "1", "answer": "原答"}]


@pytest.mark.parametrize("title,teams", [(" ", ["A"]), ("題", []), ("題", [" "]), ("題", ["A", " A "])])
def test_invalid_creation_leaves_no_partial_activity(tmp_path, mapping, title, teams):
    store = Store(tmp_path / "class.db")
    expect_status(400, store.create_activity, title, mapping, teams)
    assert store.list_activities() == []


def test_only_forward_transitions(activity):
    store, aid = activity
    expect_status(409, store.transition, aid, "closed")
    expect_status(409, store.submit, aid, "A", "1", "尚早")
    expect_status(409, store.export_data, aid)
    store.transition(aid, "open")
    expect_status(409, store.export_data, aid)
    expect_status(409, store.transition, aid, "open")
    store.transition(aid, "closed")
    for target in ["open", "ready", "closed", "other"]:
        expect_status(409, store.transition, aid, target)
    expect_status(409, store.submit, aid, "A", "1", "逾時")
    assert store.state(aid)["submissions"] == []


def test_raw_answer_idempotent_and_invalid_rejected(activity):
    store, aid = activity
    store.transition(aid, "open")
    expect_status(400, store.submit, aid, "A", "404", "不存在")
    expect_status(400, store.submit, aid, "A", "1", " \n\t ")
    expect_status(403, store.submit, aid, "外組", "1", "越界")
    receipt = {"question_id": "1", "answer": "  太空  "}
    assert store.submit(aid, "A", "1", "  太空  ") == receipt
    before = store.state(aid)["submissions"]
    for stage in ["open", "closed"]:
        if stage == "closed":
            store.transition(aid, "closed")
        assert store.submit(aid, "A", "1", "  太空  ") == receipt
        expect_status(409, store.submit, aid, "A", "1", "太空")
        assert store.state(aid)["submissions"] == before
    expect_status(409, store.submit, aid, "A", "2", "新增")


def test_private_projection_and_question_order(activity, mapping):
    store, aid = activity
    ready = store.state(aid, "B")
    common = {"id": aid, "title": "測驗", "questions": [{"id": str(i)} for i in (1, 2, 3)]}
    assert ready == {**common, "stage": "ready", "team": "B", "mine": [], "winners": []}
    store.transition(aid, "open")
    store.submit(aid, "A", "3", "不可在開放中被 B 看到")
    assert store.state(aid, "B") == {**common, "stage": "open", "team": "B", "mine": [], "winners": []}
    b_receipt = store.submit(aid, "B", "1", "B 答案")
    store.submit(aid, "A", "1", "A 答案")
    assert store.state(aid, "B")["mine"] == [b_receipt]
    teacher = store.state(aid)
    assert set(teacher) == {*common, "stage", "teams", "source", "sheet_title", "submissions", "winners"}
    assert teacher["winners"] == []
    assert teacher["source"] == "demo" and teacher["sheet_title"] == "練習"
    assert [row["team"] for row in teacher["submissions"]] == ["A", "B", "A"]
    assert all(set(row) == {"question_id", "team", "answer", "sequence"} for row in teacher["submissions"])
    expected = [
        {"question_id": "1", "team": "B", "answer": "B 答案"},
        {"question_id": "3", "team": "A", "answer": "不可在開放中被 B 看到"},
    ]
    store.transition(aid, "closed")
    assert store.state(aid)["winners"] == expected
    assert store.state(aid, "A")["winners"] == expected
    assert store.state(aid, "B") == {
        **common, "stage": "closed", "team": "B", "mine": [b_receipt], "winners": expected,
    }
    assert store.export_data(aid) == (mapping, expected)


def test_distinct_teams_race_has_one_first_sequence(activity):
    store, aid = activity
    store.transition(aid, "open")
    results = simultaneous(
        lambda: store.submit(aid, "A", "1", "甲"),
        lambda: store.submit(aid, "B", "1", "乙"),
    )
    assert results == [{"question_id": "1", "answer": "甲"}, {"question_id": "1", "answer": "乙"}]
    store.transition(aid, "closed")
    teacher = store.state(aid)
    first, second = teacher["submissions"]
    assert first["sequence"] < second["sequence"]
    assert {first["team"], second["team"]} == {"A", "B"}
    assert teacher["winners"] == [{"question_id": "1", "team": first["team"], "answer": first["answer"]}]


def test_same_team_racing_answers_cannot_change_original(activity):
    store, aid = activity
    store.transition(aid, "open")
    results = simultaneous(
        lambda: store.submit(aid, "A", "1", "甲"),
        lambda: store.submit(aid, "A", "1", "乙"),
    )
    assert results.count(409) == 1
    receipts = [result for result in results if isinstance(result, dict)]
    assert len(store.state(aid)["submissions"]) == len(receipts) == 1
    assert store.state(aid, "A")["mine"] == receipts


def test_end_races_new_answer(activity):
    store, aid = activity
    store.transition(aid, "open")
    receipt, _ = simultaneous(
        lambda: store.submit(aid, "A", "1", "競態"),
        lambda: store.transition(aid, "closed"),
    )
    teacher = store.state(aid)
    assert teacher["stage"] == "closed"
    if receipt == 409:
        assert teacher["submissions"] == teacher["winners"] == []
    else:
        assert receipt == {"question_id": "1", "answer": "競態"}
        assert len(teacher["submissions"]) == 1
        assert teacher["winners"] == [{"question_id": "1", "team": "A", "answer": "競態"}]
    expect_status(409, store.submit, aid, "B", "1", "逾時")
