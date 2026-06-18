"""SQLite 기반 평가·상담 이력 저장"""
from __future__ import annotations
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from contextlib import contextmanager

DB_PATH = Path(__file__).parent.parent / "data" / "menocare.db"


@contextmanager
def get_conn():
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    """테이블 초기화 (idempotent)"""
    with get_conn() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            ts TEXT NOT NULL,
            total INTEGER,
            somato INTEGER,
            psy INTEGER,
            uro INTEGER,
            severity TEXT,
            raw_json TEXT
        );
        CREATE TABLE IF NOT EXISTS chat_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            ts TEXT NOT NULL,
            role TEXT,
            content TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_assess_user ON assessments(user_id, ts);
        CREATE INDEX IF NOT EXISTS idx_chat_user ON chat_logs(user_id, ts);
        """)


def save_assessment(user_id: str, result) -> int:
    """평가 결과 저장 → row id 반환"""
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO assessments (user_id, ts, total, somato, psy, uro, severity, raw_json) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                user_id,
                datetime.now().isoformat(timespec="seconds"),
                result.total,
                result.somato,
                result.psy,
                result.uro,
                result.severity,
                json.dumps(result.raw_responses),
            ),
        )
        return cur.lastrowid


def get_history(user_id: str) -> list[dict]:
    """사용자의 평가 이력 (시간 오름차순)"""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM assessments WHERE user_id = ? ORDER BY ts ASC",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def latest_assessment(user_id: str) -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM assessments WHERE user_id = ? ORDER BY ts DESC LIMIT 1",
            (user_id,),
        ).fetchone()
        return dict(row) if row else None


def save_chat(user_id: str, role: str, content: str):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO chat_logs (user_id, ts, role, content) VALUES (?, ?, ?, ?)",
            (user_id, datetime.now().isoformat(timespec="seconds"), role, content),
        )


def get_chats(user_id: str, limit: int = 50) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM chat_logs WHERE user_id = ? ORDER BY ts ASC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]


def clear_user_data(user_id: str):
    """디버그용 — 사용자 데이터 전체 삭제"""
    with get_conn() as conn:
        conn.execute("DELETE FROM assessments WHERE user_id = ?", (user_id,))
        conn.execute("DELETE FROM chat_logs WHERE user_id = ?", (user_id,))
