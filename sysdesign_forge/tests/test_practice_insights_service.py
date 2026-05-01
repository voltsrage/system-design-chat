"""Tests for practice recommendation logic."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sysdesign_forge.repository import Repository
from sysdesign_forge.services.practice_insights_service import (
    PracticeInsightsService,
    _pick_intensity_strictness,
    _weak_answer_ratio,
)


class TestPracticeInsightsService(unittest.TestCase):
    """PracticeInsightsService rules."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        path = Path(self._tmp.name) / "t.db"
        self.repo = Repository(path.as_posix())
        self.repo.init_db()
        self.svc = PracticeInsightsService(self.repo)

    def test_empty_history_message(self) -> None:
        rec = self.svc.get_recommendations()
        self.assertEqual(rec.suggested_session_type, "classic")
        self.assertIn("No session history", rec.rationale_lines[0])

    def test_suggests_incident_when_missing(self) -> None:
        for i in range(3):
            sid = self.repo.create_session("classic", "payments", f"s{i}")
            self.repo.update_session_summary(sid, "done", scale_reached=1)
        rec = self.svc.get_recommendations()
        self.assertEqual(rec.suggested_session_type, "incident")

    def test_weak_ratio_helpers(self) -> None:
        r, total = _weak_answer_ratio(
            [
                {"category": "scaling", "quality": "weak", "cnt": 3},
                {"category": "scaling", "quality": "strong", "cnt": 1},
            ]
        )
        self.assertEqual(total, 4)
        self.assertAlmostEqual(r, 0.75)

    def test_intensity_from_weak_ratio(self) -> None:
        rationale: list[str] = []
        qi, st = _pick_intensity_strictness(0.5, 10, rationale)
        self.assertEqual(qi, "high")
        self.assertEqual(st, "high")
        self.assertTrue(rationale)


if __name__ == "__main__":
    unittest.main()
