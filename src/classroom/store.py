"""Transactional activity state, first-answer ordering, and role-specific views."""
from collections.abc import Iterator, Sequence
from contextlib import closing, contextmanager
import json
from pathlib import Path
import secrets
import sqlite3

from .errors import AppError


class Store:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._transaction(write=True) as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS activities (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL,
                    stage TEXT NOT NULL DEFAULT 'ready' CHECK (stage IN ('ready', 'open', 'closed')),
                    mapping TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS teams (
                    activity_id INTEGER NOT NULL REFERENCES activities(id),
                    name TEXT NOT NULL,
                    code TEXT NOT NULL UNIQUE,
                    PRIMARY KEY (activity_id, name)
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS submissions (
                    sequence INTEGER PRIMARY KEY,
                    activity_id INTEGER NOT NULL,
                    team TEXT NOT NULL,
                    question_id TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    UNIQUE (activity_id, team, question_id),
                    FOREIGN KEY (activity_id, team) REFERENCES teams(activity_id, name)
                )
            """)

    @contextmanager
    def _transaction(self, *, write: bool = False) -> Iterator[sqlite3.Connection]:
        with closing(sqlite3.connect(self.path, isolation_level=None, timeout=10)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys = ON")
            # Both closing a round and accepting an answer must check stage under the same lock.
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            with db:
                yield db

    def create_activity(self, title: str, mapping: dict, team_names: Sequence[str]) -> int:
        if not isinstance(title, str) or not title.strip():
            raise AppError(400, "請填寫活動名稱。")
        if not team_names or any(not isinstance(name, str) or not name.strip() for name in team_names):
            raise AppError(400, "請提供至少一組，每個組別都要有名稱。")
        names = [name.strip() for name in team_names]
        if len(set(names)) != len(names):
            raise AppError(400, "同一活動的組別名稱不可重複。")

        with self._transaction(write=True) as db:
            cursor = db.execute(
                "INSERT INTO activities(title, mapping) VALUES (?, ?)",
                (title.strip(), json.dumps(mapping, ensure_ascii=False)),
            )
            activity_id = cursor.lastrowid
            for name in names:
                # Retain code uniqueness across activities, retrying even a random collision.
                while True:
                    code = secrets.token_urlsafe(12)
                    added = db.execute(
                        "INSERT INTO teams(activity_id, name, code) VALUES (?, ?, ?) "
                        "ON CONFLICT(code) DO NOTHING",
                        (activity_id, name, code),
                    )
                    if added.rowcount == 1:
                        break
            return activity_id

    def list_activities(self) -> list[dict]:
        with self._transaction() as db:
            rows = db.execute("""
                SELECT id, title, stage, json_array_length(mapping, '$.questions') AS question_count
                FROM activities ORDER BY id DESC
            """)
            return [dict(row) for row in rows]

    def find_team(self, code: str) -> tuple[int, str]:
        with self._transaction() as db:
            row = db.execute(
                "SELECT activity_id, name FROM teams WHERE code = ?", (code.strip(),)
            ).fetchone()
            if row is None:
                raise AppError(401, "組別登入碼無效。")
            return row["activity_id"], row["name"]

    @staticmethod
    def _activity(db: sqlite3.Connection, activity_id: int) -> sqlite3.Row:
        row = db.execute("SELECT * FROM activities WHERE id = ?", (activity_id,)).fetchone()
        if row is None:
            raise AppError(404, "找不到這場活動。")
        return row

    @staticmethod
    def _require_team(db: sqlite3.Connection, activity_id: int, team: str) -> None:
        row = db.execute(
            "SELECT 1 FROM teams WHERE activity_id = ? AND name = ?", (activity_id, team)
        ).fetchone()
        if row is None:
            raise AppError(403, "組別無法操作這場活動。")

    def transition(self, activity_id: int, target: str) -> None:
        with self._transaction(write=True) as db:
            current = self._activity(db, activity_id)["stage"]
            if (current, target) not in {("ready", "open"), ("open", "closed")}:
                raise AppError(409, "目前活動階段無法執行這項變更。")
            db.execute("UPDATE activities SET stage = ? WHERE id = ?", (target, activity_id))

    def submit(self, activity_id: int, team: str, question_id: str, answer: str) -> dict:
        with self._transaction(write=True) as db:
            activity = self._activity(db, activity_id)
            self._require_team(db, activity_id, team)
            key = (activity_id, team, question_id)
            previous = db.execute(
                "SELECT question_id, answer FROM submissions "
                "WHERE activity_id = ? AND team = ? AND question_id = ?", key,
            ).fetchone()
            if previous is not None:
                if previous["answer"] == answer:
                    return dict(previous)
                raise AppError(409, "本組已提交此題，保留第一次的答案。")
            if activity["stage"] != "open":
                raise AppError(409, "活動尚未開始或已結束，無法新增作答。")
            if not isinstance(answer, str) or not answer.strip():
                raise AppError(400, "答案不可空白。")
            questions = json.loads(activity["mapping"])["questions"]
            if not any(question["id"] == question_id for question in questions):
                raise AppError(400, "這場活動沒有此題號。")
            db.execute(
                "INSERT INTO submissions(activity_id, team, question_id, answer) VALUES (?, ?, ?, ?)",
                (*key, answer),
            )
            return {"question_id": question_id, "answer": answer}

    @staticmethod
    def _winners(db: sqlite3.Connection, activity_id: int, questions: list[dict]) -> list[dict]:
        rows = db.execute("""
            SELECT question_id, team, answer FROM submissions
            WHERE sequence IN (
                SELECT MIN(sequence) FROM submissions WHERE activity_id = ? GROUP BY question_id
            )
        """, (activity_id,))
        by_question = {row["question_id"]: dict(row) for row in rows}
        return [by_question[q["id"]] for q in questions if q["id"] in by_question]

    def state(self, activity_id: int, team: str | None = None) -> dict:
        with self._transaction() as db:
            activity = self._activity(db, activity_id)
            if team is not None:
                self._require_team(db, activity_id, team)
            mapping = json.loads(activity["mapping"])
            questions = mapping["questions"]
            closed = activity["stage"] == "closed"
            result = {
                "id": activity_id,
                "title": activity["title"],
                "stage": activity["stage"],
                "questions": [{"id": q["id"]} for q in questions],
                "winners": self._winners(db, activity_id, questions) if closed else [],
            }
            if team is not None:
                own = db.execute(
                    "SELECT question_id, answer FROM submissions "
                    "WHERE activity_id = ? AND team = ? ORDER BY sequence", (activity_id, team),
                )
                return {**result, "team": team, "mine": [dict(row) for row in own]}

            teams = db.execute(
                "SELECT name, code FROM teams WHERE activity_id = ? ORDER BY rowid", (activity_id,),
            )
            submissions = db.execute(
                "SELECT question_id, team, answer, sequence FROM submissions "
                "WHERE activity_id = ? ORDER BY sequence", (activity_id,),
            )
            return {
                **result,
                "teams": [dict(row) for row in teams],
                "submissions": [dict(row) for row in submissions],
                "source": mapping["source"],
                "sheet_title": mapping["sheet_title"],
            }

    def export_data(self, activity_id: int) -> tuple[dict, list[dict]]:
        with self._transaction() as db:
            activity = self._activity(db, activity_id)
            if activity["stage"] != "closed":
                raise AppError(409, "請先結束活動再匯出得勝答案。")
            mapping = json.loads(activity["mapping"])
            return mapping, self._winners(db, activity_id, mapping["questions"])
