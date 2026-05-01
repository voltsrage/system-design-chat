"""End-of-session summary generation and persistence."""

from __future__ import annotations

from dataclasses import dataclass

from sysdesign_forge.ai_client import AIClient
from sysdesign_forge.repository import Repository
from sysdesign_forge.ui.i18n import normalize_locale


@dataclass
class SessionSummaryResult:
    """Summary result payload returned to UI/service callers."""

    session_id: int
    summary: str


class SummaryService:
    """Generate session summary using captured session artifacts."""

    def __init__(self, repository: Repository, ai_client: AIClient) -> None:
        self.repository = repository
        self.ai_client = ai_client

    def summarize_session(
        self,
        session_id: int,
        session_type: str,
        domain: str,
        scale_reached: int,
        locale: str = "en",
    ) -> SessionSummaryResult:
        """Generate and store summary for a completed session."""
        loc = normalize_locale(locale)
        decisions = self.repository.get_session_decisions(session_id)
        turns = self.repository.get_session_turns(session_id)
        summary = self.ai_client.summarize_session(
            session_type=session_type,
            domain=domain,
            scale_reached=scale_reached,
            decisions_log=str(decisions),
            questions_and_responses=str(turns),
            concepts_encountered="[]",
            locale=loc,
        )
        self.repository.update_session_summary(
            session_id=session_id,
            summary=summary,
            scale_reached=scale_reached,
        )
        return SessionSummaryResult(session_id=session_id, summary=summary)

