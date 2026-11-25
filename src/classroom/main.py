"""HTTP boundary for the teacher and student classroom views."""
import hmac
import os
from pathlib import Path
import secrets
from tempfile import NamedTemporaryFile
from threading import Lock
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from .errors import AppError
from .export import export_winners
from .sheets import SheetGateway, parse_notes
from .store import Store

ROOT = Path(__file__).resolve().parents[2]
STATIC = Path(__file__).with_name("static")


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TeacherLogin(Payload):
    key: str = Field(min_length=1, max_length=512)


class StudentLogin(Payload):
    code: str = Field(min_length=1, max_length=256)


class NewActivity(Payload):
    title: str = Field(min_length=1, max_length=200)
    source: Literal["demo", "google"]
    reference: str = Field(min_length=1, max_length=4096)
    team_names: list[str] = Field(min_length=1, max_length=150)


class Answer(Payload):
    question_id: str = Field(min_length=1, max_length=200)
    answer: str = Field(min_length=1, max_length=10000)


def local_teacher_key(directory: Path) -> str:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "teacher-key.txt"
    if not path.exists():
        # Publish a complete key even when two server processes start together.
        with NamedTemporaryFile("w", dir=directory, delete=False, encoding="utf-8") as f:
            f.write(secrets.token_urlsafe(32))
        try:
            os.link(f.name, path)
        except FileExistsError:
            pass
        finally:
            Path(f.name).unlink(missing_ok=True)
    value = path.read_text(encoding="utf-8").strip()
    if not value:
        raise RuntimeError("老師金鑰檔案是空的，請恢復有效金鑰後重啟。")
    return value


def create_app(data_dir: Path | None = None, secrets_dir: Path | None = None,
               teacher_key: str | None = None, gateway: SheetGateway | None = None) -> FastAPI:
    data_dir = Path(data_dir or os.environ.get("CLASSROOM_DATA_DIR", ROOT / ".runtime"))
    secrets_dir = Path(secrets_dir or os.environ.get("CLASSROOM_SECRETS_DIR", ROOT / ".secrets"))
    data_dir.mkdir(parents=True, exist_ok=True)
    key = teacher_key or os.environ.get("CLASSROOM_TEACHER_KEY") or local_teacher_key(secrets_dir)
    sheets = gateway if gateway is not None else SheetGateway(data_dir, secrets_dir)
    store = Store(data_dir / "classroom.sqlite3")
    export_lock = Lock()
    app = FastAPI(title="課堂搶答")
    app.state.store = store
    app.state.gateway = sheets

    @app.exception_handler(AppError)
    async def expected_error(request: Request, error: AppError):
        return JSONResponse({"detail": error.message}, status_code=error.status)

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request: Request, error: RequestValidationError):
        return JSONResponse({"detail": "請確認欄位、資料長度與格式，再重新送出。"}, status_code=422)

    @app.middleware("http")
    async def prevent_state_cache(request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    def bearer(request: Request) -> str:
        method, _, value = request.headers.get("Authorization", "").partition(" ")
        if method.lower() != "bearer" or not value:
            raise AppError(401, "請先以老師金鑰或組別登入碼登入。")
        return value

    def is_teacher(value: str) -> bool:
        return hmac.compare_digest(key.encode("utf-8"), value.encode("utf-8"))

    def require_teacher(request: Request):
        token = bearer(request)
        if not is_teacher(token):
            store.find_team(token)
            raise AppError(403, "這項操作僅開放給老師。")

    def group_for(activity_id: int, token: str) -> str:
        group_activity, group = store.find_team(token)
        if group_activity != activity_id:
            raise AppError(403, "登入碼只能用於所屬活動。")
        return group

    @app.post("/api/teacher/login")
    def teacher_login(body: TeacherLogin):
        if not is_teacher(body.key):
            raise AppError(401, "老師金鑰無效，請核對本機老師金鑰。")
        return {"role": "teacher"}

    @app.post("/api/student/join")
    def student_join(body: StudentLogin):
        activity_id, team = store.find_team(body.code.strip())
        return {"role": "student", "activity_id": activity_id, "team": team}

    @app.get("/api/activities")
    def list_activities(request: Request):
        require_teacher(request)
        return {"activities": store.list_activities()}

    @app.post("/api/activities")
    def create_activity(body: NewActivity, request: Request):
        require_teacher(request)
        names = [name.strip() for name in body.team_names]
        if not body.title.strip() or not all(names) or len(names) != len(set(names)):
            raise AppError(400, "請填寫活動名稱及不重複的組名。")
        if any(len(name) > 100 for name in names):
            raise AppError(400, "每個組名請使用 100 字以內。")
        ref = sheets.new_demo(body.reference) if body.source == "demo" else body.reference.strip()
        mapping = parse_notes(sheets.read(body.source, ref))
        return store.state(store.create_activity(body.title.strip(), mapping, names))

    @app.get("/api/activities/{activity_id}")
    def activity_state(activity_id: int, request: Request):
        token = bearer(request)
        team = None if is_teacher(token) else group_for(activity_id, token)
        return store.state(activity_id, team=team)

    def transition(activity_id: int, target: str, request: Request):
        require_teacher(request)
        store.transition(activity_id, target)
        return store.state(activity_id)

    @app.post("/api/activities/{activity_id}/start")
    def start(activity_id: int, request: Request):
        return transition(activity_id, "open", request)

    @app.post("/api/activities/{activity_id}/end")
    def end(activity_id: int, request: Request):
        return transition(activity_id, "closed", request)

    @app.post("/api/activities/{activity_id}/answers")
    def submit(activity_id: int, body: Answer, request: Request):
        token = bearer(request)
        if is_teacher(token):
            raise AppError(403, "請在學生頁面以該組登入碼作答。")
        return store.submit(activity_id, group_for(activity_id, token), body.question_id, body.answer)

    @app.post("/api/activities/{activity_id}/export")
    def export(activity_id: int, request: Request):
        require_teacher(request)
        with export_lock:
            mapping, winners = store.export_data(activity_id)
            return export_winners(sheets, mapping, winners)

    @app.get("/api/activities/{activity_id}/worksheet")
    def worksheet(activity_id: int, request: Request):
        require_teacher(request)
        mapping, _ = store.export_data(activity_id)
        snapshot = sheets.read(mapping["source"], mapping["reference"])
        return {"title": snapshot.title, "grid": snapshot.grid}

    @app.get("/", include_in_schema=False)
    def home():
        return FileResponse(STATIC / "index.html")

    @app.get("/teacher", include_in_schema=False)
    def teacher_page():
        return FileResponse(STATIC / "teacher.html")

    @app.get("/student", include_in_schema=False)
    def student_page():
        return FileResponse(STATIC / "student.html")

    app.mount("/static", StaticFiles(directory=STATIC, check_dir=False), name="static")
    return app
