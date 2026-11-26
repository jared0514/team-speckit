"""Import Guided Notes and update individual cells in the original worksheet."""

import json
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import httplib2
from google.auth.exceptions import GoogleAuthError, TransportError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .errors import AppError


HEADINGS = ("題號", "題目", "作答")
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
DEMO_LOCK = threading.Lock()


@dataclass
class SheetSnapshot:
    source: str
    reference: str
    title: str
    grid: list[list]
    formula_cells: set[tuple[int, int]] = field(default_factory=set)


def _text(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def parse_notes(snapshot: SheetSnapshot) -> dict:
    """Locate the unique header, then map each single question to one answer cell."""
    headings = None
    for index, row in enumerate(snapshot.grid):
        tokens = [_text(cell).strip() for cell in row]
        if all(name in tokens for name in HEADINGS):
            if headings is not None or any(tokens.count(name) != 1 for name in HEADINGS):
                raise AppError(422, f"第 {index + 1} 列出現重複表頭，請保留一組題號、題目、作答。")
            headings = (index, *(tokens.index(name) for name in HEADINGS))
    if headings is None:
        raise AppError(422, "找不到單題表頭，請在同一列放入「題號」「題目」「作答」。")

    header, id_col, prompt_col, answer_col = headings
    questions = []
    seen = set()
    for index in range(header + 1, len(snapshot.grid)):
        row = snapshot.grid[index]
        ident, prompt, answer = (
            _text(row[col]) if col < len(row) else ""
            for col in (id_col, prompt_col, answer_col)
        )
        ident = ident.strip()
        if not (ident or prompt.strip() or answer.strip()):
            continue
        if not ident or not prompt.strip():
            raise AppError(422, f"第 {index + 1} 列無法對應單題。請確認題號及題目完整，並使用單題版學習單。")
        if ident in seen:
            raise AppError(422, f"第 {index + 1} 列題號重複，請為各題設定不同題號。")
        seen.add(ident)
        questions.append({
            "id": ident, "prompt": prompt, "row": index, "col": answer_col,
            "original": answer, "original_is_formula": (index, answer_col) in snapshot.formula_cells,
        })
    if not questions:
        raise AppError(422, "工作表只有表頭，請至少放入一道含題號與題目的單題。")
    return {"source": snapshot.source, "reference": snapshot.reference,
            "sheet_title": snapshot.title, "questions": questions}


def _google_reference(reference):
    if not isinstance(reference, str):
        raise AppError(422, "請貼上 Google Sheets 試算表的完整 HTTPS 網址。")
    try:
        url = urlsplit(reference)
    except (ValueError, TypeError, AttributeError):
        raise AppError(422, "請貼上 Google Sheets 試算表的完整 HTTPS 網址。") from None
    match = re.fullmatch(r"/spreadsheets/(?:u/\d+/)?d/([A-Za-z0-9_-]+)(?:/.*)?", url.path)
    if url.scheme != "https" or url.netloc.lower() != "docs.google.com" or not match:
        raise AppError(422, "請貼上 docs.google.com 的 Google Sheets 試算表 HTTPS 網址。")
    gids = (parse_qs(url.query, keep_blank_values=True).get("gid", [])
            + parse_qs(url.fragment, keep_blank_values=True).get("gid", []))
    if gids and (len(set(gids)) != 1 or not re.fullmatch(r"[0-9]{1,10}", gids[0])):
        raise AppError(422, "工作表 gid 無效或不一致，請重新複製指定分頁的網址。")
    return match.group(1), int(gids[0]) if gids else None


def _demo_grid(layout):
    if layout == "basic":
        title = "本機練習・六題學習單"
        rows = [[title], [], [], ["", "題號", "題目", "", "", "", "作答"]]
        prompts = ["2 加 3 等於多少？", "三角形有幾個角？", "水結冰時的攝氏溫度是多少？",
                   "一年有幾個月？", "寫出一種再生能源。", "一小時有幾分鐘？"]
        for n, prompt in enumerate(prompts, 1):
            rows.extend([["", str(n), prompt, "", "", "", ""], []])
    elif layout == "shifted":
        title = "本機練習・位移三題學習單"
        rows = [[title], [], [], [], ["", "作答", "", "題目", "", "題號"], [],
                ["", "", "", "哪個季節氣溫較低？", "", "A"], [], [],
                ["", "", "", "地球的衛星是什麼？", "", "B"], [],
                ["", "", "", "寫出一種觀測工具。", "", "C"]]
    else:
        raise AppError(422, "請選擇 basic 或 shifted 本機練習版面。")
    return {"title": title, "grid": rows}


def _grid_snapshot(reference, sheet):
    grid, formulas = [], set()
    for block in sheet.get("data", []):
        start_row, start_col = block.get("startRow", 0), block.get("startColumn", 0)
        for row_index, row in enumerate(block.get("rowData", []), start_row):
            for col, cell in enumerate(row.get("values", []), start_col):
                value = cell.get("userEnteredValue")
                if not value:
                    continue
                while len(grid) <= row_index:
                    grid.append([])
                cells = grid[row_index]
                if col >= len(cells):
                    cells.extend([""] * (col - len(cells) + 1))
                if "formulaValue" in value:
                    formulas.add((row_index, col))
                cells[col] = next(iter(value.values()))
    return SheetSnapshot("google", reference, sheet["properties"]["title"], grid, formulas)


class SheetGateway:
    def __init__(self, data_dir: Path, secrets_dir: Path):
        self.demo_dir = Path(data_dir) / "demo-sheets"
        self.secrets_dir = Path(secrets_dir)

    def _demo_path(self, reference):
        if not isinstance(reference, str) or not re.fullmatch(r"[0-9a-f]{32}", reference):
            raise AppError(422, "本機練習表識別無效，請從本次活動重新開啟。")
        return self.demo_dir / f"{reference}.json"

    @staticmethod
    def _save_demo(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
                temporary = Path(file.name)
                json.dump(data, file, ensure_ascii=False)
            temporary.replace(path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def new_demo(self, layout: str) -> str:
        data = _demo_grid(layout)
        reference = uuid4().hex
        self._save_demo(self._demo_path(reference), data)
        return reference

    def _google(self):
        token_path = self.secrets_dir / "token.json"
        if not token_path.is_file():
            raise AppError(503, "尚未完成 Google 授權，請先完成本機桌面 OAuth 登入後再匯入。")
        try:
            credentials = Credentials.from_authorized_user_file(str(token_path), SCOPES)
            if credentials.expired and credentials.refresh_token:
                credentials.refresh(Request())
            if not credentials.valid:
                raise AppError(503, "Google 憑證已失效，請在本機重新進行桌面授權。")
            return build("sheets", "v4", credentials=credentials, cache_discovery=False).spreadsheets()
        except TransportError:
            raise AppError(503, "目前無法連線至 Google 取得授權，請檢查網路後再試。") from None
        except (GoogleAuthError, ValueError, KeyError, OSError):
            raise AppError(503, "Google 授權資料無法使用，請在本機重新進行桌面授權。") from None

    @staticmethod
    def _execute(request):
        try:
            return request.execute()
        except HttpError as error:
            status = int(error.resp.status)
            if status == 401:
                raise AppError(503, "Google 授權失效，請在本機重新進行桌面授權。") from None
            if status == 403:
                raise AppError(403, "Google 拒絕存取。請確認授權帳號具備該副本的讀取或編輯權限。") from None
            if status == 404:
                raise AppError(404, "找不到可存取的 Google 試算表，請確認網址及帳號權限。") from None
            if status == 400:
                raise AppError(409, "Google 無法處理分頁或格位，請重新開啟試算表核對。") from None
        except (TransportError, httplib2.HttpLib2Error, OSError):
            pass
        raise AppError(503, "Google 暫時無法回應。請檢查網路；若正在回填，先重新讀表確認結果。")

    def read(self, source: str, reference: str) -> SheetSnapshot:
        if source == "demo":
            path = self._demo_path(reference)
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                return SheetSnapshot("demo", reference, data["title"], data["grid"])
            except FileNotFoundError:
                raise AppError(404, "找不到這份本機練習表，請從本次活動重新開啟。") from None
            except (OSError, ValueError, KeyError):
                raise AppError(503, "無法讀取本機練習表，請確認資料目錄可供讀取。") from None
        if source != "google":
            raise AppError(422, "請選擇 Google Sheets 或本機練習來源。")
        key, gid = _google_reference(reference)
        api = self._google()
        if gid is None:
            meta = self._execute(api.get(spreadsheetId=key, fields="sheets(properties(sheetId,index))"))
            tabs = [entry["properties"] for entry in meta.get("sheets", [])]
            if not tabs:
                raise AppError(404, "Google 試算表沒有可讀取的分頁。")
            gid = min(tabs, key=lambda tab: tab.get("index", 0))["sheetId"]
        reply = self._execute(api.getByDataFilter(
            spreadsheetId=key, body={"dataFilters": [{"gridRange": {"sheetId": gid}}]},
            fields="sheets(properties(sheetId,title),data(startRow,startColumn,rowData(values(userEnteredValue))))",
        ))
        sheet = next((s for s in reply.get("sheets", []) if s["properties"]["sheetId"] == gid), None)
        if sheet is None:
            raise AppError(404, "找不到指定的工作表分頁，請確認網址中的 gid。")
        canonical = f"https://docs.google.com/spreadsheets/d/{key}/edit#gid={gid}"
        return _grid_snapshot(canonical, sheet)

    def write(self, snapshot: SheetSnapshot, updates: list[tuple[int, int, str]]) -> None:
        if not updates:
            return
        width = max((len(row) for row in snapshot.grid), default=0)
        seen = set()
        for row, col, text in updates:
            if (type(row) is not int or type(col) is not int or not 0 <= row < len(snapshot.grid)
                    or not 0 <= col < width or (row, col) in seen or not isinstance(text, str)):
                raise AppError(422, "答案格位、文字或重複指定有誤，請重新核對學習單。")
            seen.add((row, col))
        if snapshot.source == "demo":
            with DEMO_LOCK:
                current = self.read("demo", snapshot.reference)
                for row, col, text in updates:
                    cells = current.grid[row]
                    if col >= len(cells):
                        cells.extend([""] * (col - len(cells) + 1))
                    cells[col] = text
                self._save_demo(self._demo_path(snapshot.reference), {"title": current.title, "grid": current.grid})
            return
        if snapshot.source != "google":
            raise AppError(422, "工作表來源無效，請重新匯入。")
        key, gid = _google_reference(snapshot.reference)
        if gid is None:
            raise AppError(409, "遺失工作表分頁識別，請重新匯入。")
        requests = []
        for row, col, text in updates:
            requests.append({"updateCells": {
                "start": {"sheetId": gid, "rowIndex": row, "columnIndex": col},
                "rows": [{"values": [{"userEnteredValue": {"stringValue": text}}]}],
                "fields": "userEnteredValue",
            }})
        self._execute(self._google().batchUpdate(spreadsheetId=key, body={"requests": requests}))
