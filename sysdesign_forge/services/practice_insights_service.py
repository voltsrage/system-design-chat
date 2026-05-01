"""Practice recommendations from recent session and response statistics."""

from __future__ import annotations

from typing import Any

from sysdesign_forge.models import QUESTION_INTENSITY_NOT_APPLICABLE, PracticeRecommendations
from sysdesign_forge.repository import Repository
from sysdesign_forge.taxonomy import VALID_CATEGORIES


# Must match Session tab domain dropdown in gradio_app.py
_DOMAIN_CHOICES: tuple[str, ...] = (
    "",
    "social media",
    "payments",
    "rideshare",
    "ecommerce",
    "messaging",
)

_SESSION_TYPES: tuple[str, ...] = ("classic", "evolution", "incident", "query_review", "interview")


class PracticeInsightsService:
    """Derive suggested practice settings from repository aggregates."""

    def __init__(self, repository: Repository) -> None:
        self.repository = repository

    def get_recommendations(self) -> PracticeRecommendations:
        """Return deterministic recommendations and short rationale lines."""
        type_rows = self.repository.recent_session_type_counts(limit=20)
        domain_rows = self.repository.recent_domain_histogram(limit=30)
        cq_rows = self.repository.category_quality_stats(limit_sessions=30)

        total_recent_sessions = sum(int(r["cnt"]) for r in type_rows)
        if total_recent_sessions == 0:
            return PracticeRecommendations(
                suggested_session_type="classic",
                suggested_domain="",
                suggested_question_intensity="medium",
                suggested_interview_strictness="medium",
                rationale_lines=[
                    "No session history yet. Complete a session to unlock tailored suggestions.",
                ],
            )

        type_counts = {str(r["session_type"]): int(r["cnt"]) for r in type_rows}
        weak_ratio, total_labeled = _weak_answer_ratio(cq_rows)

        rationale_lines: list[str] = []
        suggested_session_type = _pick_session_type(type_counts, total_recent_sessions, rationale_lines)
        suggested_domain = _pick_domain(domain_rows, rationale_lines)
        suggested_question_intensity, suggested_interview_strictness = _pick_intensity_strictness(
            weak_ratio, total_labeled, rationale_lines
        )
        if suggested_session_type == "interview":
            suggested_question_intensity = QUESTION_INTENSITY_NOT_APPLICABLE

        categories_seen = {str(r["category"]) for r in cq_rows}
        missing = [c for c in VALID_CATEGORIES if c not in categories_seen]
        if missing and len(cq_rows) > 0:
            sample = ", ".join(missing[:3])
            rationale_lines.append(f"Little or no practice in taxonomy areas such as: {sample}.")

        return PracticeRecommendations(
            suggested_session_type=suggested_session_type,
            suggested_domain=suggested_domain,
            suggested_question_intensity=suggested_question_intensity,
            suggested_interview_strictness=suggested_interview_strictness,
            rationale_lines=rationale_lines,
        )


def _weak_answer_ratio(cq_rows: list[dict[str, Any]]) -> tuple[float, int]:
    """Return (weak / all labeled, total labeled responses)."""
    strong = partial = weak = 0
    for row in cq_rows:
        q = str(row.get("quality") or "").lower()
        c = int(row.get("cnt") or 0)
        if q == "strong":
            strong += c
        elif q == "partial":
            partial += c
        elif q == "weak":
            weak += c
    total = strong + partial + weak
    if total == 0:
        return 0.0, 0
    return weak / total, total


def _pick_session_type(
    type_counts: dict[str, int],
    total_recent_sessions: int,
    rationale_lines: list[str],
) -> str:
    """Prefer underused session types in recent history."""
    if total_recent_sessions < 2:
        return "classic"

    if type_counts.get("incident", 0) == 0 and total_recent_sessions >= 3:
        rationale_lines.append("No incident-style sessions in your last 20 runs — try one for ops depth.")
        return "incident"
    if type_counts.get("query_review", 0) == 0 and total_recent_sessions >= 2:
        rationale_lines.append("No query-review sessions recently — useful for data-access depth.")
        return "query_review"
    if type_counts.get("evolution", 0) == 0 and type_counts.get("classic", 0) >= 2:
        rationale_lines.append("Try evolution to practice tiered scaling tradeoffs.")
        return "evolution"
    if type_counts.get("interview", 0) == 0 and total_recent_sessions >= 5:
        rationale_lines.append("No interview-style canonical questions recently — try interview mode.")
        return "interview"
    return "classic"


def _pick_domain(domain_rows: list[dict[str, Any]], rationale_lines: list[str]) -> str:
    """Suggest an underrepresented domain from recent sessions."""
    counts: dict[str, int] = {d: 0 for d in _DOMAIN_CHOICES}
    for row in domain_rows:
        dom = str(row.get("domain") or "")
        cnt = int(row.get("cnt") or 0)
        if dom in counts:
            counts[dom] += cnt

    min_count = min(counts[d] for d in _DOMAIN_CHOICES)
    candidates = [d for d in _DOMAIN_CHOICES if counts[d] == min_count]
    chosen = candidates[0] if candidates else ""
    if chosen:
        rationale_lines.append(
            f"Domain '{chosen or '(any)'}' is underrepresented in recent sessions — consider selecting it."
        )
    return chosen


def _pick_intensity_strictness(
    weak_ratio: float,
    total_labeled: int,
    rationale_lines: list[str],
) -> tuple[str, str]:
    """Tighten practice when weak answers dominate."""
    if total_labeled == 0:
        return "medium", "medium"
    if weak_ratio >= 0.45:
        rationale_lines.append("Many weak-labeled answers recently — bumping intensity and strictness.")
        return "high", "high"
    if weak_ratio >= 0.28:
        rationale_lines.append("Mixed answer quality — try higher intensity for deeper follow-ups.")
        return "high", "medium"
    if weak_ratio <= 0.12:
        rationale_lines.append("Strong track record lately — you can raise intensity for stretch practice.")
        return "high", "medium"
    return "medium", "medium"
