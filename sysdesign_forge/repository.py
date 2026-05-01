"""SQLite repository and schema initialization."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Optional


class Repository:
    """Data access layer for SysDesign Forge."""

    def __init__(self, database_path: str) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Yield a SQLite connection with row factory enabled."""
        connection = sqlite3.connect(self.database_path.as_posix())
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def init_db(self) -> None:
        """Create database schema if it does not exist."""
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_type TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    scenario TEXT NOT NULL,
                    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    ended_at DATETIME,
                    scale_reached INTEGER DEFAULT 1,
                    summary TEXT,
                    question_intensity TEXT NOT NULL DEFAULT 'medium',
                    interview_strictness TEXT NOT NULL DEFAULT 'medium'
                );

                CREATE TABLE IF NOT EXISTS questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER REFERENCES sessions(id),
                    scale_tier INTEGER,
                    question TEXT NOT NULL,
                    category TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS responses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question_id INTEGER REFERENCES questions(id),
                    user_answer TEXT NOT NULL,
                    ai_critique TEXT NOT NULL,
                    quality TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS decisions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER REFERENCES sessions(id),
                    scale_tier INTEGER,
                    decision TEXT NOT NULL,
                    tradeoffs TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS concepts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    explanation TEXT,
                    first_seen_session INTEGER REFERENCES sessions(id),
                    times_encountered INTEGER DEFAULT 1
                );

                CREATE TABLE IF NOT EXISTS best_practices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    concept_id INTEGER REFERENCES concepts(id),
                    practice TEXT NOT NULL,
                    context TEXT,
                    source_qid INTEGER REFERENCES questions(id),
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            self._ensure_session_columns(conn)

    @staticmethod
    def _ensure_session_columns(conn: sqlite3.Connection) -> None:
        """Add new session columns when upgrading existing databases."""
        rows = conn.execute("PRAGMA table_info(sessions)").fetchall()
        column_names = {str(row[1]) for row in rows}
        if "question_intensity" not in column_names:
            conn.execute(
                """
                ALTER TABLE sessions
                ADD COLUMN question_intensity TEXT NOT NULL DEFAULT 'medium'
                """
            )
        if "interview_strictness" not in column_names:
            conn.execute(
                """
                ALTER TABLE sessions
                ADD COLUMN interview_strictness TEXT NOT NULL DEFAULT 'medium'
                """
            )

    def create_session(
        self,
        session_type: str,
        domain: str,
        scenario: str,
        question_intensity: str = "medium",
        interview_strictness: str = "medium",
    ) -> int:
        """Create a new session and return its ID."""
        with self.connect() as conn:
            self._ensure_session_columns(conn)
            cursor = conn.execute(
                """
                INSERT INTO sessions (
                    session_type,
                    domain,
                    scenario,
                    question_intensity,
                    interview_strictness
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (session_type, domain, scenario, question_intensity, interview_strictness),
            )
            return int(cursor.lastrowid)

    def update_session_summary(
        self,
        session_id: int,
        summary: str,
        scale_reached: Optional[int] = None,
    ) -> None:
        """Save summary and mark the session complete."""
        with self.connect() as conn:
            if scale_reached is None:
                conn.execute(
                    """
                    UPDATE sessions
                    SET summary = ?, ended_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (summary, session_id),
                )
            else:
                conn.execute(
                    """
                    UPDATE sessions
                    SET summary = ?, scale_reached = ?, ended_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (summary, scale_reached, session_id),
                )

    def create_question(
        self,
        session_id: int,
        question: str,
        category: str,
        scale_tier: Optional[int] = None,
    ) -> int:
        """Persist a question and return the question ID."""
        with self.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO questions (session_id, scale_tier, question, category)
                VALUES (?, ?, ?, ?)
                """,
                (session_id, scale_tier, question, category),
            )
            return int(cursor.lastrowid)

    def create_response(
        self,
        question_id: int,
        user_answer: str,
        ai_critique: str,
        quality: str,
    ) -> int:
        """Persist a user response and critique and return row ID."""
        with self.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO responses (question_id, user_answer, ai_critique, quality)
                VALUES (?, ?, ?, ?)
                """,
                (question_id, user_answer, ai_critique, quality),
            )
            return int(cursor.lastrowid)

    def get_session_turns(self, session_id: int) -> list[dict[str, Any]]:
        """Return joined question/response turns for a session."""
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    q.id AS question_id,
                    q.question,
                    q.category,
                    r.user_answer,
                    r.ai_critique,
                    r.quality
                FROM questions q
                LEFT JOIN responses r ON r.question_id = q.id
                WHERE q.session_id = ?
                ORDER BY q.id ASC
                """,
                (session_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def create_decision(
        self,
        session_id: int,
        decision: str,
        scale_tier: Optional[int] = None,
        tradeoffs: str = "",
    ) -> int:
        """Persist a design decision and return row ID."""
        with self.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO decisions (session_id, scale_tier, decision, tradeoffs)
                VALUES (?, ?, ?, ?)
                """,
                (session_id, scale_tier, decision, tradeoffs),
            )
            return int(cursor.lastrowid)

    def get_session(self, session_id: int) -> Optional[dict[str, Any]]:
        """Return one session row by id, or None if missing."""
        with self.connect() as conn:
            self._ensure_session_columns(conn)
            row = conn.execute(
                """
                SELECT
                    id,
                    session_type,
                    domain,
                    scenario,
                    question_intensity,
                    interview_strictness,
                    scale_reached,
                    summary,
                    started_at,
                    ended_at
                FROM sessions
                WHERE id = ?
                """,
                (session_id,),
            ).fetchone()
        return dict(row) if row else None

    def list_sessions(self, limit: int = 50) -> list[dict[str, Any]]:
        """Return recent sessions for review views."""
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    id,
                    session_type,
                    domain,
                    started_at,
                    ended_at,
                    scale_reached,
                    summary
                FROM sessions
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_session_decisions(self, session_id: int) -> list[dict[str, Any]]:
        """Return decisions captured for a single session."""
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT decision, tradeoffs, scale_tier, created_at
                FROM decisions
                WHERE session_id = ?
                ORDER BY id ASC
                """,
                (session_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_review_dataset(
        self,
        category: str = "",
        quality: str = "",
        session_id: Optional[int] = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Return joined review rows filtered by category, quality, and session."""
        where_parts = []
        params: list[Any] = []

        if category:
            where_parts.append("q.category = ?")
            params.append(category)
        if quality:
            where_parts.append("r.quality = ?")
            params.append(quality)
        if session_id is not None:
            where_parts.append("q.session_id = ?")
            params.append(session_id)

        where_clause = ""
        if where_parts:
            where_clause = f"WHERE {' AND '.join(where_parts)}"

        params.append(limit)

        query = f"""
            SELECT
                q.session_id,
                q.id AS question_id,
                q.category,
                q.question,
                r.user_answer,
                r.ai_critique,
                r.quality,
                q.created_at
            FROM questions q
            JOIN responses r ON r.question_id = q.id
            {where_clause}
            ORDER BY q.id DESC
            LIMIT ?
        """
        with self.connect() as conn:
            rows = conn.execute(query, tuple(params)).fetchall()
        return [dict(row) for row in rows]

    def category_quality_stats(self, limit_sessions: int = 30) -> list[dict[str, Any]]:
        """Aggregate response counts by (category, quality) for recent completed sessions."""
        limit_sessions = max(1, int(limit_sessions))
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    q.category AS category,
                    r.quality AS quality,
                    COUNT(*) AS cnt
                FROM questions q
                INNER JOIN responses r ON r.question_id = q.id
                INNER JOIN sessions s ON s.id = q.session_id
                WHERE s.ended_at IS NOT NULL
                  AND s.id IN (
                      SELECT id FROM sessions
                      WHERE ended_at IS NOT NULL
                      ORDER BY id DESC
                      LIMIT ?
                  )
                GROUP BY q.category, r.quality
                """,
                (limit_sessions,),
            ).fetchall()
        return [dict(row) for row in rows]

    def recent_session_type_counts(self, limit: int = 20) -> list[dict[str, Any]]:
        """Count sessions by session_type among the last `limit` sessions by id."""
        limit = max(1, int(limit))
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT session_type, COUNT(*) AS cnt
                FROM sessions
                WHERE id IN (
                    SELECT id FROM sessions ORDER BY id DESC LIMIT ?
                )
                GROUP BY session_type
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def recent_domain_histogram(self, limit: int = 30) -> list[dict[str, Any]]:
        """Count sessions by domain among the last `limit` sessions by id."""
        limit = max(1, int(limit))
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT domain, COUNT(*) AS cnt
                FROM sessions
                WHERE id IN (
                    SELECT id FROM sessions ORDER BY id DESC LIMIT ?
                )
                GROUP BY domain
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_recent_scenarios(
        self,
        limit: int = 5,
        *,
        session_type: str | None = None,
        domain: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return recent scenario JSON rows for anti-repeat guards.

        The recency window (last N sessions) is intentionally small because this is used
        to prevent back-to-back repetition, not to enforce long-horizon global uniqueness.
        """
        limit = max(1, int(limit))
        where_parts: list[str] = []
        params: list[Any] = []

        if session_type is not None and str(session_type).strip():
            where_parts.append("session_type = ?")
            params.append(str(session_type).strip())
        if domain is not None and str(domain).strip():
            where_parts.append("domain = ?")
            params.append(str(domain).strip())

        where_clause = f"WHERE {' AND '.join(where_parts)}" if where_parts else ""
        params.append(limit)
        query = f"""
            SELECT id, session_type, domain, scenario, started_at
            FROM sessions
            {where_clause}
            ORDER BY id DESC
            LIMIT ?
        """
        with self.connect() as conn:
            rows = conn.execute(query, tuple(params)).fetchall()
        return [dict(row) for row in rows]

