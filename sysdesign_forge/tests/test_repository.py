"""Tests for repository helpers."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sysdesign_forge.repository import Repository


class TestRepository(unittest.TestCase):
    """SQLite repository coverage."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        path = Path(self._tmp.name) / "t.db"
        self.repo = Repository(path.as_posix())
        self.repo.init_db()

    def test_get_session_missing_returns_none(self) -> None:
        self.assertIsNone(self.repo.get_session(999))

    def test_get_session_returns_row(self) -> None:
        sid = self.repo.create_session(
            "classic",
            "payments",
            "open prompt",
            question_intensity="low",
            interview_strictness="high",
        )
        row = self.repo.get_session(sid)
        assert row is not None
        self.assertEqual(row["id"], sid)
        self.assertEqual(row["session_type"], "classic")
        self.assertEqual(row["domain"], "payments")
        self.assertEqual(row["question_intensity"], "low")
        self.assertEqual(row["interview_strictness"], "high")

    def test_category_quality_stats_empty(self) -> None:
        self.assertEqual(self.repo.category_quality_stats(limit_sessions=5), [])

    def test_category_quality_stats_aggregates(self) -> None:
        sid = self.repo.create_session("classic", "ecommerce", "x")
        self.repo.update_session_summary(sid, "done", scale_reached=1)
        q1 = self.repo.create_question(sid, "q1", "scaling", scale_tier=None)
        self.repo.create_response(q1, "a1", "c1", "weak")
        q2 = self.repo.create_question(sid, "q2", "scaling", scale_tier=None)
        self.repo.create_response(q2, "a2", "c2", "strong")
        rows = self.repo.category_quality_stats(limit_sessions=10)
        by_qual = {(r["category"], r["quality"]): r["cnt"] for r in rows}
        self.assertEqual(by_qual.get(("scaling", "weak")), 1)
        self.assertEqual(by_qual.get(("scaling", "strong")), 1)

    def test_recent_session_type_counts(self) -> None:
        self.repo.create_session("classic", "a", "s")
        self.repo.create_session("incident", "b", "s")
        rows = self.repo.recent_session_type_counts(limit=10)
        types_ = {r["session_type"]: r["cnt"] for r in rows}
        self.assertEqual(types_.get("classic"), 1)
        self.assertEqual(types_.get("incident"), 1)

    def test_recent_domain_histogram(self) -> None:
        self.repo.create_session("classic", "payments", "s")
        self.repo.create_session("classic", "payments", "s")
        rows = self.repo.recent_domain_histogram(limit=10)
        dom = {r["domain"]: r["cnt"] for r in rows}
        self.assertEqual(dom.get("payments"), 2)


if __name__ == "__main__":
    unittest.main()
