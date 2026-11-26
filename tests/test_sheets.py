"""Feature 001 tests. Network cases use a Google API substitute, never account credentials."""

import json
from unittest.mock import Mock

import httplib2
import pytest
from googleapiclient.errors import HttpError

from classroom.errors import AppError
from classroom.sheets import SheetGateway, SheetSnapshot, parse_notes


BOOK = "https://docs.google.com/spreadsheets/d/book_001"


@pytest.fixture
def gateway(tmp_path):
    return SheetGateway(tmp_path / "data", tmp_path / "secrets")


def snapshot(rows):
    return SheetSnapshot("demo", "example", "練習", rows)


def google_rows():
    # One leading row and column outside this GridData block.
    return {"sheets": [{"properties": {"sheetId": 17, "title": "第二張"}, "data": [{
        "startRow": 2, "startColumn": 1, "rowData": [
            {"values": [{"userEnteredValue": {"stringValue": v}} for v in ("作答", "題號", "題目")]},
            {},
            {"values": [{"userEnteredValue": {"formulaValue": "=1+1"}},
                        {"userEnteredValue": {"numberValue": 8.0}}, {"userEnteredValue": {"stringValue": "問一"}}]},
            {"values": [{"userEnteredValue": {"stringValue": "=1+1"}},
                        {"userEnteredValue": {"numberValue": 10}}, {"userEnteredValue": {"stringValue": "問二"}}]},
            {"values": [{"userEnteredValue": {"boolValue": False}},
                        {"userEnteredValue": {"stringValue": "A"}}, {"userEnteredValue": {"stringValue": "問三"}}]},
        ],
    }]}]}


@pytest.mark.parametrize("reference", [BOOK + "/edit?gid=17", BOOK + "/edit#gid=17",
                                       BOOK + "/edit?gid=17#gid=17"])
def test_selected_google_tab_coordinates_originals_and_no_write(gateway, monkeypatch, reference):
    api = Mock()
    monkeypatch.setattr(gateway, "_google", lambda: api)
    api.getByDataFilter.return_value.execute.return_value = google_rows()
    sheet = gateway.read("google", reference)
    parsed = parse_notes(sheet)
    assert (sheet.reference, sheet.title) == (BOOK + "/edit#gid=17", "第二張")
    assert sheet.grid[4][2] == 8.0 and sheet.grid[6][1] is False
    assert sheet.formula_cells == {(4, 1)}
    assert [(q["id"], q["row"], q["col"], q["original"], q["original_is_formula"])
            for q in parsed["questions"]] == [
                ("8", 4, 1, "=1+1", True), ("10", 5, 1, "=1+1", False), ("A", 6, 1, "FALSE", False)]
    assert api.getByDataFilter.call_args.kwargs["body"] == {"dataFilters": [{"gridRange": {"sheetId": 17}}]}
    api.get.assert_not_called()
    api.batchUpdate.assert_not_called()


def test_first_tab_then_read_same_tab_after_rename(gateway, monkeypatch):
    api = Mock()
    monkeypatch.setattr(gateway, "_google", lambda: api)
    api.get.return_value.execute.return_value = {"sheets": [
        {"properties": {"sheetId": 9, "index": 2}}, {"properties": {"sheetId": 17, "index": 0}}]}
    renamed = google_rows()
    renamed["sheets"][0]["properties"]["title"] = "已改名"
    api.getByDataFilter.return_value.execute.side_effect = [google_rows(), renamed]
    first = gateway.read("google", BOOK)
    again = gateway.read("google", first.reference)
    assert (again.reference, again.title) == (BOOK + "/edit#gid=17", "已改名")
    assert api.get.call_count == 1


@pytest.mark.parametrize("url", ["", "https://example.org/spreadsheets/d/x/edit", "http://docs.google.com/spreadsheets/d/x",
                                 BOOK + "/edit#gid=bad", BOOK + "/edit?gid=1#gid=2", None])
def test_invalid_google_url_precedes_any_credential_access(gateway, monkeypatch, url):
    api = Mock()
    monkeypatch.setattr(gateway, "_google", api)
    with pytest.raises(AppError) as e:
        gateway.read("google", url)
    assert e.value.status == 422
    api.assert_not_called()


def test_missing_and_invalid_credentials(gateway):
    with pytest.raises(AppError, match="授權") as e:
        gateway.read("google", BOOK)
    assert e.value.status == 503
    gateway.secrets_dir.mkdir()
    (gateway.secrets_dir / "token.json").write_text("sensitive-error-marker", encoding="utf-8")
    with pytest.raises(AppError, match="授權") as e:
        gateway.read("google", BOOK)
    assert "sensitive-error-marker" not in str(e.value)


@pytest.mark.parametrize("status,expected", [(401, 503), (403, 403), (404, 404), (429, 503), (503, 503)])
def test_remote_errors_translated_without_private_detail(gateway, monkeypatch, status, expected):
    api = Mock()
    monkeypatch.setattr(gateway, "_google", lambda: api)
    api.getByDataFilter.return_value.execute.side_effect = HttpError(
        httplib2.Response({"status": status}), b'{"error":{"message":"sensitive-error-marker"}}')
    with pytest.raises(AppError) as e:
        gateway.read("google", BOOK + "/edit#gid=17")
    assert e.value.status == expected
    assert "sensitive-error-marker" not in str(e.value)
    api.batchUpdate.assert_not_called()


def test_missing_tab(gateway, monkeypatch):
    api = Mock()
    monkeypatch.setattr(gateway, "_google", lambda: api)
    api.getByDataFilter.return_value.execute.return_value = {"sheets": []}
    with pytest.raises(AppError, match="分頁"):
        gateway.read("google", BOOK + "/edit#gid=2")


@pytest.mark.parametrize("rows,message", [
    ([["題號", "題目"]], "表頭"), ([["題號", "題目", "作答"]], "至少"),
    ([["作答", "題號", "題目", "作答"]], "重複表頭"),
    ([["作答", "題號", "題目"], ["作答", "題號", "題目"]], "重複表頭"),
    ([["題號", "作答", "題目"], ["1", "", "問題"], [" 1", "", "其他"]], "第 3 列題號重複"),
    ([["題號", "作答", "題目"], ["1", "（1）", "上位題"], ["", "（2）", "子題"]], "第 3 列"),
    ([["題號", "作答", "題目"], ["1"]], "第 2 列"),
    ([["題號", "作答", "題目"], ["", "沒有題號的作答", ""]], "第 2 列"),
])
def test_ambiguous_input_refused_as_a_whole(rows, message):
    with pytest.raises(AppError, match=message) as e:
        parse_notes(snapshot(rows))
    assert e.value.status == 422


def test_ignore_decoration_blank_rows_preserve_exact_original():
    rows = [["裝飾"], [" 題目 ", "", "作答", "題號"], ["", "插圖說明"], ["第一題", "", "  文本  ", " A "],
            [], ["第二題", "", "（2）", "09"]]
    mapping = parse_notes(snapshot(rows))
    assert [(q["id"], q["row"], q["col"], q["original"]) for q in mapping["questions"]] == [
        ("A", 3, 2, "  文本  "), ("09", 5, 2, "（2）")]


def test_exact_google_batch_and_empty_batch(gateway, monkeypatch):
    api = Mock()
    connect = Mock(return_value=api)
    monkeypatch.setattr(gateway, "_google", connect)
    sheet = SheetSnapshot("google", BOOK + "/edit#gid=0", "工作表", [[""] * 6 for _ in range(9)])
    gateway.write(sheet, [])
    connect.assert_not_called()
    gateway.write(sheet, [(2, 5, "=2+2"), (8, 1, "保留\n換行")])
    args = api.batchUpdate.call_args.kwargs
    assert args["spreadsheetId"] == "book_001"
    for req, (r, c, value) in zip(args["body"]["requests"], [(2, 5, "=2+2"), (8, 1, "保留\n換行")], strict=True):
        assert req == {"updateCells": {"start": {"sheetId": 0, "rowIndex": r, "columnIndex": c},
            "rows": [{"values": [{"userEnteredValue": {"stringValue": value}}]}], "fields": "userEnteredValue"}}
    api.batchUpdate.return_value.execute.assert_called_once()


def test_network_failure_during_write_requests_readback(gateway, monkeypatch):
    api = Mock()
    monkeypatch.setattr(gateway, "_google", lambda: api)
    api.batchUpdate.return_value.execute.side_effect = TimeoutError()
    with pytest.raises(AppError, match="重新讀表"):
        gateway.write(SheetSnapshot("google", BOOK + "/edit#gid=17", "工作表", [[""]]), [(0, 0, "x")])
    assert api.batchUpdate.call_count == 1


def test_demo_slots_isolation_reset_and_literal_replay(gateway):
    first, independent = [gateway.new_demo("basic") for _ in range(2)]
    assert first != independent
    before = gateway.read("demo", first)
    expected_grid = json.loads(json.dumps(before.grid))
    qs = parse_notes(before)["questions"]
    assert [(q["id"], q["row"], q["col"]) for q in qs] == [(str(i), 2*i+2, 6) for i in range(1, 7)]
    assert before.title.startswith("本機練習")
    gateway.write(before, [(4, 6, "=2+2"), (6, 6, "(1)")])
    expected_grid[4][6], expected_grid[6][6] = "=2+2", "(1)"
    reopened = SheetGateway(gateway.demo_dir.parent, gateway.secrets_dir).read("demo", first)
    assert reopened.grid == expected_grid
    assert parse_notes(reopened)["questions"][0]["original_is_formula"] is False
    assert gateway.read("demo", independent).grid == before.grid
    other = parse_notes(gateway.read("demo", gateway.new_demo("shifted")))["questions"]
    assert [(q["id"], q["row"], q["col"]) for q in other] == [("A", 6, 1), ("B", 9, 1), ("C", 11, 1)]


@pytest.mark.parametrize("updates", [[(99, 0, "bad")], [(1, -1, "bad")], [(1, 2, "a"), (1, 2, "b")]])
def test_invalid_updates_do_not_partially_write(gateway, updates):
    before = gateway.read("demo", gateway.new_demo("basic"))
    with pytest.raises(AppError, match="答案格位"):
        gateway.write(before, [(4, 6, "should not persist"), *updates])
    assert gateway.read("demo", before.reference).grid == before.grid


def test_invalid_sources_and_missing_files(gateway):
    for source, reference in [("demo", "../outside"), ("csv", "none"), ("demo", "0" * 32)]:
        with pytest.raises(AppError):
            gateway.read(source, reference)
    with pytest.raises(AppError):
        gateway.new_demo("unlisted")
