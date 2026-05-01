"""Review mode data retrieval and AI-assisted answers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from sysdesign_forge.ai_client import AIClient
from sysdesign_forge.repository import Repository
from sysdesign_forge.ui.i18n import normalize_locale


@dataclass
class ReviewQueryResult:
    """Response payload for review questions."""

    answer: str
    matched_rows: int


class ReviewService:
    """Provide review filters and review assistant answer generation."""

    def __init__(self, repository: Repository, ai_client: AIClient) -> None:
        self.repository = repository
        self.ai_client = ai_client

    def list_sessions(self) -> list[dict]:
        """List recent sessions for UI selection."""
        return self.repository.list_sessions(limit=100)

    def get_filtered_rows(
        self,
        category: str = "",
        quality: str = "",
        session_id: Optional[int] = None,
    ) -> list[dict]:
        """Return review dataset rows based on user filters."""
        return self.repository.get_review_dataset(
            category=category,
            quality=quality,
            session_id=session_id,
            limit=200,
        )

    def answer_review_question(
        self,
        question: str,
        category: str = "",
        quality: str = "",
        session_id: Optional[int] = None,
        locale: str = "en",
    ) -> ReviewQueryResult:
        """Answer review questions using filtered historical rows."""
        loc = normalize_locale(locale)
        rows = self.get_filtered_rows(
            category=category,
            quality=quality,
            session_id=session_id,
        )
        answer = self.ai_client.answer_review_query(
            user_question=question,
            relevant_rows=str(rows[:30]),
            locale=loc,
        )
        return ReviewQueryResult(answer=answer, matched_rows=len(rows))

