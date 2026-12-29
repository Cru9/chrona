"""Local SQLite study history, daily streaks, and consistency grid queries."""

from __future__ import annotations

import csv
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Iterator, Optional

from chrona_timer.config import STATS_DB_FILE


@dataclass(frozen=True)
class StudyEntry:
    id: int
    completed_at: datetime
    phase: str
    duration_minutes: int
    subject: str


class StudyHistoryStore:
    """Offline-first SQLite repository for study blocks."""

    def __init__(self, db_path: Path = STATS_DB_FILE) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS study_blocks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    completed_at TEXT NOT NULL,
                    phase TEXT NOT NULL,
                    duration_minutes INTEGER NOT NULL,
                    subject TEXT NOT NULL DEFAULT ''
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_blocks_completed_at ON study_blocks(completed_at)"
            )

    def record_block(
        self,
        phase: str,
        duration_minutes: int,
        subject: str = "",
        completed_at: Optional[datetime] = None,
    ) -> int:
        ts = (completed_at or datetime.now()).isoformat(timespec="seconds")
        clean_subject = (subject or "").strip()[:80]
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO study_blocks (completed_at, phase, duration_minutes, subject)
                VALUES (?, ?, ?, ?)
                """,
                (ts, phase, max(1, int(duration_minutes)), clean_subject),
            )
            return int(cursor.lastrowid or 0)

    def get_today_summary(self, today: Optional[date] = None) -> tuple[int, int]:
        day_prefix = (today or date.today()).isoformat()
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT COUNT(*), COALESCE(SUM(duration_minutes), 0)
                FROM study_blocks
                WHERE phase = 'focus' AND completed_at LIKE ?
                """,
                (f"{day_prefix}%",),
            ).fetchone()
        return int(row[0]), int(row[1])

    def get_total_summary(self) -> tuple[int, int]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT COUNT(*), COALESCE(SUM(duration_minutes), 0)
                FROM study_blocks
                WHERE phase = 'focus'
                """
            ).fetchone()
        return int(row[0]), int(row[1])

    def get_current_streak(self, today: Optional[date] = None) -> int:
        ref_day = today or date.today()
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT DISTINCT substr(completed_at, 1, 10) AS d
                FROM study_blocks
                WHERE phase = 'focus'
                ORDER BY d DESC
                """
            ).fetchall()

        active_days = set()
        for (d_str,) in rows:
            try:
                active_days.add(date.fromisoformat(d_str))
            except ValueError:
                continue

        if not active_days:
            return 0

        cursor_day = ref_day
        if cursor_day not in active_days:
            yesterday = ref_day - timedelta(days=1)
            if yesterday not in active_days:
                return 0
            cursor_day = yesterday

        streak = 0
        while cursor_day in active_days:
            streak += 1
            cursor_day -= timedelta(days=1)
        return streak

    def get_heatmap_data(
        self, weeks: int = 19, today: Optional[date] = None
    ) -> dict[date, tuple[int, int]]:
        ref_day = today or date.today()
        start_day = ref_day - timedelta(days=weeks * 7 + 7)
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT substr(completed_at, 1, 10) AS d, COUNT(*), COALESCE(SUM(duration_minutes), 0)
                FROM study_blocks
                WHERE phase = 'focus' AND substr(completed_at, 1, 10) >= ?
                GROUP BY d
                """,
                (start_day.isoformat(),),
            ).fetchall()

        result: dict[date, tuple[int, int]] = {}
        for d_str, count, mins in rows:
            try:
                result[date.fromisoformat(d_str)] = (int(count), int(mins))
            except ValueError:
                continue
        return result

    def get_recent_entries(self, limit: int = 12, *, include_breaks: bool = False) -> list[StudyEntry]:
        query = (
            """
            SELECT id, completed_at, phase, duration_minutes, subject
            FROM study_blocks
            ORDER BY completed_at DESC, id DESC
            LIMIT ?
            """
            if include_breaks
            else """
            SELECT id, completed_at, phase, duration_minutes, subject
            FROM study_blocks
            WHERE phase = 'focus'
            ORDER BY completed_at DESC, id DESC
            LIMIT ?
            """
        )
        with self._connect() as conn:
            rows = conn.execute(query, (limit,)).fetchall()

        entries: list[StudyEntry] = []
        for row_id, ts_str, phase, mins, subj in rows:
            try:
                dt = datetime.fromisoformat(ts_str)
            except ValueError:
                dt = datetime.now()
            entries.append(
                StudyEntry(
                    id=int(row_id),
                    completed_at=dt,
                    phase=str(phase),
                    duration_minutes=int(mins),
                    subject=str(subj or ""),
                )
            )
        return entries

    def clear_all(self) -> int:
        """Delete all recorded study blocks and return the number of removed rows."""
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM study_blocks")
            return int(cursor.rowcount if cursor.rowcount is not None else 0)

    @staticmethod
    def _sanitize_csv_cell(value: str) -> str:
        """Prevent spreadsheet formula injection when exported CSV is opened in Excel."""
        if value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
            return f"'{value}"
        return value

    def export_csv(self, output_path: Path, lang: str = "es") -> int:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, completed_at, phase, duration_minutes, subject
                FROM study_blocks
                ORDER BY completed_at DESC, id DESC
                """
            ).fetchall()

        headers = (
            ["ID", "Date", "Phase", "Minutes", "Subject"]
            if lang == "en"
            else ["ID", "Fecha", "Fase", "Minutos", "Materia"]
        )
        safe_rows = [
            (row_id, ts, phase, mins, self._sanitize_csv_cell(str(subj or "")))
            for row_id, ts, phase, mins, subj in rows
        ]

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(safe_rows)
        return len(safe_rows)
