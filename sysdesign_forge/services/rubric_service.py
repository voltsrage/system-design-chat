"""Post-session rubric generation from persisted session artifacts."""

from __future__ import annotations

import json

from sysdesign_forge.ai_client import AIClient
from sysdesign_forge.repository import Repository
from sysdesign_forge.ui.i18n import normalize_locale


class RubricService:
    """Build a Markdown rubric for a session using stored turns and decisions."""

    def __init__(self, repository: Repository, ai_client: AIClient) -> None:
        self.repository = repository
        self.ai_client = ai_client

    def build_rubric(self, session_id: int, locale: str = "en") -> str:
        """Return a Markdown rubric string for the session."""
        loc = normalize_locale(locale)
        row = self.repository.get_session(session_id)
        if row is None:
            return ""

        turns = self.repository.get_session_turns(session_id)
        decisions = self.repository.get_session_decisions(session_id)
        turns_json = json.dumps(turns, ensure_ascii=False)

        return self.ai_client.score_session_rubric(
            session_type=str(row["session_type"]),
            domain=str(row["domain"]),
            scale_reached=int(row.get("scale_reached") or 1),
            decisions_log=str(decisions),
            questions_and_responses=turns_json,
            locale=loc,
        )
