"""Run the classroom workflow against two disposable tabs in an authorized test copy."""
import argparse
from copy import deepcopy
from pathlib import Path
import secrets
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

from fastapi.testclient import TestClient
from googleapiclient.discovery import build

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from authorize import authorize
from classroom.main import create_app


def text_row(*values):
    return {"values": [{"userEnteredValue": {"stringValue": v}} if v else {} for v in values]}


def cells(api, spreadsheet_id, tab_id):
    result = api.getByDataFilter(
        spreadsheetId=spreadsheet_id, body={"dataFilters": [{"gridRange": {"sheetId": tab_id}}]},
        fields="sheets(data(startRow,startColumn,rowData(values(userEnteredValue,userEnteredFormat,note))),merges)",
    ).execute()["sheets"][0]
    content = {}
    for block in result.get("data", []):
        for r, row in enumerate(block.get("rowData", []), block.get("startRow", 0)):
            for c, item in enumerate(row.get("values", []), block.get("startColumn", 0)):
                if item:
                    content[r, c] = item
    return content, result.get("merges", [])


def run_round(client, api, book, tab, ids, target_positions, teacher):
    base = "/api/activities"
    def call(method, url, token, body=None):
        kwargs = {"headers": {"Authorization": "Bearer " + token}}
        if body is not None:
            kwargs["json"] = body
        response = client.request(method, url, **kwargs)
        if not response.is_success:
            raise RuntimeError(f"{method} {url} failed: {response.status_code} {response.json().get('detail')}")
        return response.json()

    ref = f"https://docs.google.com/spreadsheets/d/{book}/edit#gid={tab}"
    before, merges = cells(api, book, tab)
    state = call("POST", base, teacher, {"title": "Sheets 驗收", "source": "google", "reference": ref,
                                         "team_names": ["甲", "乙"]})
    assert [q["id"] for q in state["questions"]] == ids, "Imported question IDs differ from the fixture."
    assert cells(api, book, tab) == (before, merges), "Import mutated the sheet."
    activity = f"{base}/{state['id']}"
    groups = {g["name"]: g["code"] for g in state["teams"]}
    for code in groups.values():
        assert client.post("/api/student/join", json={"code": code}).is_success
    call("POST", activity + "/start", teacher)
    accepted = [(ids[0], "甲", "=原樣文字"), (ids[1], "乙", "第二題測試")]
    expected = deepcopy(before)
    for (qid, name, answer), position in zip(accepted, target_positions, strict=True):
        assert not expected.get(position, {}).get("userEnteredValue"), "Fixture answer cell must be blank."
        call("POST", activity + "/answers", groups[name], {"question_id": qid, "answer": answer})
        expected.setdefault(position, {})["userEnteredValue"] = {"stringValue": answer}
    student = call("GET", activity, groups["乙"])
    assert all(x["answer"] != accepted[0][2] for x in student["mine"]) and student["winners"] == []
    call("POST", activity + "/answers", groups["乙"], {"question_id": ids[0], "answer": "稍晚送出"})
    closed = call("POST", activity + "/end", teacher)
    assert [(x["question_id"], x["team"], x["answer"]) for x in closed["winners"]] == accepted
    for code in groups.values():
        assert call("GET", activity, code)["winners"] == closed["winners"]
    assert call("POST", activity + "/export", teacher) == {"written": 2, "unchanged": 0}
    assert cells(api, book, tab) == (expected, merges), "Unexpected change to cells, formats, notes or merges."
    assert call("POST", activity + "/export", teacher) == {"written": 0, "unchanged": 2}
    assert cells(api, book, tab) == (expected, merges)
    print(f"PASS: {len(ids)} questions, two student teams, two exact cells, all formats preserved, repeat 0 writes.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spreadsheet-id", required=True, help="An editable test copy of the six-question course template")
    parser.add_argument("--sheet-id", required=True, type=int, help="Numeric gid of the six-question course template tab")
    args = parser.parse_args()
    book = args.spreadsheet_id
    config = ROOT / ".secrets"
    credentials = authorize(config)
    api = build("sheets", "v4", credentials=credentials, cache_discovery=False).spreadsheets()
    prefix = "SpecKit_QA_" + uuid4().hex[:12]
    first, second = secrets.SystemRandom().sample(range(1, 2**30), 2)
    names = {first: prefix + "_course", second: prefix + "_shifted"}
    setup = [
        {"duplicateSheet": {"sourceSheetId": args.sheet_id, "newSheetId": first, "newSheetName": names[first]}},
        {"addSheet": {"properties": {"sheetId": second, "title": names[second]}}},
        {"updateCells": {"start": {"sheetId": second, "rowIndex": 6, "columnIndex": 3},
                         "rows": [text_row("作答", "題目", "題號"), text_row("", "位置變動後的第一題", "A"),
                                  {}, text_row("", "不同題數的第二題", "B"), text_row("", "保留空格", "C")],
                         "fields": "userEnteredValue"}},
    ]
    with TemporaryDirectory() as tmp:
        teacher = secrets.token_urlsafe(32)
        with TestClient(create_app(Path(tmp), config, teacher)) as client:
            assert client.post("/api/teacher/login", json={"key": teacher}).is_success
            try:
                api.batchUpdate(spreadsheetId=book, body={"requests": setup}).execute(num_retries=0)
                run_round(client, api, book, first, [str(i) for i in range(1, 7)], [(4, 6), (6, 6)], teacher)
                run_round(client, api, book, second, ["A", "B", "C"], [(7, 3), (9, 3)], teacher)
            finally:
                tabs = api.get(spreadsheetId=book, fields="sheets(properties(sheetId,title))").execute()["sheets"]
                # Match ID and our fresh unique name before removing only this run's temporary tabs.
                owned = [s["properties"]["sheetId"] for s in tabs
                         if names.get(s["properties"]["sheetId"]) == s["properties"]["title"]]
                if owned:
                    api.batchUpdate(spreadsheetId=book, body={"requests": [
                        {"deleteSheet": {"sheetId": tab}} for tab in owned]}).execute()
                    print(f"Removed {len(owned)} test tabs.")


if __name__ == "__main__":
    main()
