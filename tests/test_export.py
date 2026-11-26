from copy import deepcopy

import pytest

from classroom.errors import AppError
from classroom.export import export_winners
from classroom.sheets import SheetGateway, SheetSnapshot, parse_notes
from classroom.store import Store


class RecordingGateway:
    """Exercises the actual parser, with a recording worksheet transport."""

    def __init__(self, grid):
        self.sheet = SheetSnapshot(
            source="demo", reference="original", title="學習單",
            grid=grid, formula_cells=set(),
        )
        self.reads = []
        self.batches = []
        self.read_error = None
        self.write_error = None
        self.lose_response = False

    def read(self, source, reference):
        self.reads.append((source, reference))
        if self.read_error:
            raise self.read_error
        return deepcopy(self.sheet)

    def write(self, snapshot, updates):
        assert snapshot.reference == self.sheet.reference
        self.batches.append(list(updates))
        if self.write_error:
            raise self.write_error
        for row, col, answer in updates:
            cells = self.sheet.grid[row]
            cells.extend([""] * max(0, col + 1 - len(cells)))
            cells[col] = answer
        if self.lose_response:
            self.lose_response = False
            raise AppError(503, "連線中斷，請重新讀取")


@pytest.fixture
def gateway():
    return RecordingGateway([
        ["題號", "題目", "作答"],
        ["3", "第一個題目", ""],
        ["1", "第二個題目", ""],
        ["2", "無人作答題", "參考資料"],
    ])


def winner(question_id, answer):
    return {"question_id": question_id, "team": "第 1 組", "answer": answer}


def test_order_is_from_sheet_and_unanswered_formula_is_untouched(gateway):
    sheet = gateway.sheet
    sheet.grid[3][2] = "=1+1"
    sheet.formula_cells.add((3, 2))
    mapping = parse_notes(sheet)
    winners = [winner("1", "B"), winner("3", "=1+2")]
    sheet.title = "已重新命名"

    assert export_winners(gateway, mapping, winners) == {"written": 2, "unchanged": 0}
    assert export_winners(gateway, mapping, winners) == {"written": 0, "unchanged": 2}
    assert gateway.batches == [[(1, 2, "=1+2"), (2, 2, "B")]]
    assert gateway.reads == [("demo", "original")] * 2
    assert sheet.grid[3][2] == "=1+1"
    assert sheet.formula_cells == {(3, 2)}


def test_shifted_columns_and_sparse_last_row():
    gateway = RecordingGateway([
        ["主題"], [], ["作答", "備註", "題號", "題目"],
        ["", "", "8", "左欄作答"], [], ["", "保持", "1", "左欄作答二"],
    ])
    mapping = parse_notes(gateway.sheet)
    assert export_winners(gateway, mapping, [winner("1", "左")]) == {
        "written": 1, "unchanged": 0,
    }
    assert gateway.batches == [[(5, 0, "左")]]
    assert gateway.sheet.grid[5] == ["左", "保持", "1", "左欄作答二"]

    sparse = RecordingGateway([["題號", "題目", "作答"], ["7", "短列"]])
    mapping = parse_notes(sparse.sheet)
    assert export_winners(sparse, mapping, [winner("7", "右")])["written"] == 1
    assert sparse.batches == [[(1, 2, "右")]]


def test_no_winners_requires_no_write(gateway):
    mapping = parse_notes(gateway.sheet)
    assert export_winners(gateway, mapping, []) == {"written": 0, "unchanged": 0}
    assert gateway.batches == []


@pytest.mark.parametrize("original,current,old_formula,current_formula,answer", [
    ("", "其他內容", False, False, "B"),
    ("原有內容", "原有內容", False, False, "B"),
    ("原有內容", "", False, False, "B"),
    (" ", " ", False, False, "B"),
    ("", "=1+2", False, True, "=1+2"),
    ("=1+2", "", True, False, "B"),
    ("", 1, False, False, "1"),
    ("", False, False, False, "False"),
])
def test_last_conflict_cancels_the_entire_batch(
    gateway, original, current, old_formula, current_formula, answer,
):
    sheet = gateway.sheet
    sheet.grid[2][2] = original
    if old_formula:
        sheet.formula_cells.add((2, 2))
    mapping = parse_notes(sheet)
    sheet.grid[2][2] = current
    sheet.formula_cells = {(2, 2)} if current_formula else set()

    with pytest.raises(AppError) as error:
        export_winners(gateway, mapping, [winner("3", "A"), winner("1", answer)])
    assert error.value.status == 409
    assert gateway.batches == []
    assert sheet.grid[1][2] == ""


@pytest.mark.parametrize("old_formula", [False, True])
def test_current_exact_literal_is_unchanged_regardless_of_original(gateway, old_formula):
    gateway.sheet.grid[1][2] = "=OLD" if old_formula else "先前的值"
    if old_formula:
        gateway.sheet.formula_cells.add((1, 2))
    mapping = parse_notes(gateway.sheet)
    gateway.sheet.grid[1][2] = "=結果"
    gateway.sheet.formula_cells.clear()

    assert export_winners(gateway, mapping, [winner("3", "=結果"), winner("1", "B")]) == {
        "written": 1, "unchanged": 1,
    }
    assert gateway.batches == [[(2, 2, "B")]]


def test_legacy_mapping_missing_formula_flag_can_fill_an_original_blank(gateway):
    mapping = parse_notes(gateway.sheet)
    for slot in mapping["questions"]:
        slot.pop("original_is_formula")
    assert export_winners(gateway, mapping, [winner("3", "A")])["written"] == 1


@pytest.mark.parametrize("change", ["source", "reference", "prompt", "id", "row", "col", "order", "header"])
def test_rejects_changed_source_or_question_layout_even_for_an_unanswered_question(gateway, change):
    sheet = gateway.sheet
    mapping = parse_notes(sheet)
    if change == "source":
        sheet.source = "google"
    elif change == "reference":
        sheet.reference = "different"
    elif change == "prompt":
        sheet.grid[3][1] = "第三方改題"
    elif change == "id":
        sheet.grid[3][0] = "9"
    elif change == "row":
        sheet.grid.insert(2, [])
    elif change == "col":
        for row in sheet.grid:
            row.insert(0, "")
    elif change == "order":
        sheet.grid[2], sheet.grid[3] = sheet.grid[3], sheet.grid[2]
    else:
        sheet.grid[0][2] = "不同表頭"

    with pytest.raises(AppError) as error:
        export_winners(gateway, mapping, [winner("3", "A")])
    assert error.value.status == 409
    assert gateway.batches == []


@pytest.mark.parametrize("extra", [winner("3", "B"), winner("99", "B")])
def test_rejects_duplicate_or_unknown_winner_before_writing(gateway, extra):
    with pytest.raises(AppError) as error:
        export_winners(gateway, parse_notes(gateway.sheet), [winner("3", "A"), extra])
    assert error.value.status == 409
    assert gateway.batches == []


@pytest.mark.parametrize("read_failure", [True, False])
def test_permission_denied_reaches_caller_and_preserves_workbook(gateway, read_failure):
    mapping = parse_notes(gateway.sheet)
    before = deepcopy(gateway.sheet.grid)
    failure = AppError(403, "請確認試算表權限")
    if read_failure:
        gateway.read_error = failure
    else:
        gateway.write_error = failure

    with pytest.raises(AppError) as error:
        export_winners(gateway, mapping, [winner("3", "A")])
    assert error.value is failure
    assert gateway.sheet.grid == before
    assert len(gateway.batches) == (0 if read_failure else 1)


def test_lost_acknowledgment_then_retry_does_not_write_again(gateway):
    mapping = parse_notes(gateway.sheet)
    winners = [winner("3", "相同答案")]
    gateway.lose_response = True
    with pytest.raises(AppError) as error:
        export_winners(gateway, mapping, winners)
    assert error.value.status == 503
    assert export_winners(gateway, mapping, winners) == {"written": 0, "unchanged": 1}
    assert len(gateway.batches) == 1


@pytest.mark.parametrize("layout,number", [("basic", 6), ("shifted", 3)])
def test_demo_export(tmp_path, layout, number):
    gateway = SheetGateway(tmp_path, tmp_path / "secrets")
    reference = gateway.new_demo(layout)
    before = gateway.read("demo", reference)
    mapping = parse_notes(before)
    slots = mapping["questions"]
    assert len(slots) == number
    first_id, second_id = slots[0]["id"], slots[1]["id"]

    store = Store(tmp_path / "round.db")
    activity_id = store.create_activity("測試回填", mapping, ["A", "B"])
    store.transition(activity_id, "open")
    store.submit(activity_id, "B", second_id, "=純文字")
    store.submit(activity_id, "A", first_id, "先送到")
    store.submit(activity_id, "B", first_id, "稍晚送到")
    with pytest.raises(AppError) as error:
        store.export_data(activity_id)
    assert error.value.status == 409
    store.transition(activity_id, "closed")

    saved_mapping, winners = store.export_data(activity_id)
    assert [(w["question_id"], w["team"]) for w in winners] == [(first_id, "A"), (second_id, "B")]
    assert export_winners(gateway, saved_mapping, winners) == {"written": 2, "unchanged": 0}
    expected = deepcopy(before.grid)
    for slot, answer in zip(slots[:2], ["先送到", "=純文字"]):
        expected[slot["row"]][slot["col"]] = answer
    assert gateway.read("demo", reference).grid == expected
    assert export_winners(gateway, saved_mapping, winners) == {"written": 0, "unchanged": 2}


def test_parenthesized_student_answer_is_still_a_literal_on_retry(gateway):
    mapping = parse_notes(gateway.sheet)
    winners = [winner("3", "(1)")]
    assert export_winners(gateway, mapping, winners) == {"written": 1, "unchanged": 0}
    assert export_winners(gateway, mapping, winners) == {"written": 0, "unchanged": 1}
