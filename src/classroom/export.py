from operator import itemgetter

from .errors import AppError
from .sheets import SheetGateway, parse_notes


def export_winners(gateway: SheetGateway, mapping: dict, winners: list[dict]) -> dict[str, int]:
    """Write winners to the imported worksheet after checking the complete batch."""
    snapshot = gateway.read(mapping["source"], mapping["reference"])
    if (snapshot.source, snapshot.reference) != (mapping["source"], mapping["reference"]):
        raise AppError(409, "重新讀取的工作表與原表不同，請核對活動來源。")

    try:
        current_mapping = parse_notes(snapshot)
    except AppError as exc:
        raise AppError(409, f"原表結構無法辨識，請核對後再回填。{exc.message}") from exc

    slots = mapping["questions"]
    coordinates = itemgetter("id", "prompt", "row", "col")
    if list(map(coordinates, slots)) != list(map(coordinates, current_mapping["questions"])):
        raise AppError(409, "原表的題號、題文或答案位置已變動，請核對原始版面。")

    answers = {winner["question_id"]: winner["answer"] for winner in winners}
    if len(answers) != len(winners) or answers.keys() - {slot["id"] for slot in slots}:
        raise AppError(409, "得勝題號重複或與原表不符，請核對本場結果。")

    updates = []
    unchanged = 0
    for slot in slots:
        question_id = slot["id"]
        if question_id not in answers:
            continue
        row, col = slot["row"], slot["col"]
        answer = answers[question_id]
        if (row, col) in snapshot.formula_cells:
            raise AppError(409, f"第 {question_id} 題的作答格含有公式，請核對原表。")
        cells = snapshot.grid[row]
        current = cells[col] if col < len(cells) else ""
        if isinstance(current, str) and current == answer:
            unchanged += 1
            continue
        if slot.get("original_is_formula") or slot["original"] not in ("", None) or current not in ("", None):
            raise AppError(409, f"第 {question_id} 題的作答格原有資料或目前已有內容，請核對原表。")
        updates.append((row, col, answer))

    if updates:
        gateway.write(snapshot, updates)
    return {"written": len(updates), "unchanged": unchanged}
