"""Tests for rubric generation."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from sysdesign_forge.ai_client import AIClient
from sysdesign_forge.config import Settings
from sysdesign_forge.repository import Repository
from sysdesign_forge.services.rubric_service import RubricService


class TestRubricService(unittest.TestCase):
    """RubricService delegates to AI client."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        path = Path(self._tmp.name) / "t.db"
        self.repo = Repository(path.as_posix())
        self.repo.init_db()
        self.sid = self.repo.create_session("classic", "messaging", "prompt")
        self.repo.update_session_summary(self.sid, "summary", scale_reached=1)

    def test_build_rubric_returns_ai_text(self) -> None:
        settings = Settings(
            openai_api_key="",
            openai_model="gpt-4o-mini",
            database_path=":memory:",
        )
        client = AIClient(settings)
        client._client = None  # force fallback path through score_session_rubric
        svc = RubricService(repository=self.repo, ai_client=client)
        qid = self.repo.create_question(self.sid, "Q?", "database", None)
        self.repo.create_response(qid, "ans", "crit", "partial")
        text = svc.build_rubric(self.sid, locale="en")
        self.assertIn("### Requirements and scope", text)
        self.assertIn("database", text)

    def test_build_rubric_missing_session(self) -> None:
        settings = Settings(
            openai_api_key="",
            openai_model="gpt-4o-mini",
            database_path=":memory:",
        )
        client = AIClient(settings)
        svc = RubricService(repository=self.repo, ai_client=client)
        self.assertEqual(svc.build_rubric(99999, locale="en"), "")

    def test_build_rubric_calls_model_when_configured(self) -> None:
        settings = Settings(
            openai_api_key="sk-test-placeholder",
            openai_model="gpt-4o-mini",
            database_path=":memory:",
        )
        client = AIClient(settings)
        mock = MagicMock(return_value="## Rubric\nDone")
        client._responses_text = mock  # type: ignore[method-assign]
        svc = RubricService(repository=self.repo, ai_client=client)
        qid = self.repo.create_question(self.sid, "Q?", "caching", None)
        self.repo.create_response(qid, "a", "c", "strong")
        text = svc.build_rubric(self.sid, locale="en")
        self.assertEqual(text, "## Rubric\nDone")
        mock.assert_called_once()


if __name__ == "__main__":
    unittest.main()
