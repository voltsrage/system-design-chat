"""Tests for interview session type and curated question bank."""

from __future__ import annotations

import json
from unittest.mock import MagicMock

from sysdesign_forge.ai_client import AIClient
from sysdesign_forge.config import Settings
from sysdesign_forge.interview_questions import (
    all_interview_questions,
    get_interview_question_by_id,
    pick_random_interview_question,
)
from sysdesign_forge.models import QUESTION_INTENSITY_NOT_APPLICABLE, SessionType
from sysdesign_forge.parser import parse_scenario
from sysdesign_forge.prompts import build_discussion_facilitator_prompt, build_scenario_generator_prompt
from sysdesign_forge.services.session_service import SessionService
from sysdesign_forge.taxonomy import VALID_CATEGORIES


def test_interview_question_bank_has_valid_categories() -> None:
    for q in all_interview_questions():
        assert q.category in VALID_CATEGORIES


def test_pick_random_is_from_bank() -> None:
    q = pick_random_interview_question()
    assert q in all_interview_questions()


def test_get_interview_question_by_id() -> None:
    assert get_interview_question_by_id("url_shortener") is not None
    assert get_interview_question_by_id("no_such_id") is None


def test_fallback_scenario_interview_is_parseable() -> None:
    settings = Settings()
    client = AIClient(settings)
    raw = client.fallback_scenario_json(
        session_type="interview",
        question_intensity=QUESTION_INTENSITY_NOT_APPLICABLE,
        interview_strictness="medium",
    )
    scenario = parse_scenario(raw)
    assert scenario.session_type == SessionType.INTERVIEW


def test_scenario_generator_prompt_interview_has_canonical() -> None:
    text = build_scenario_generator_prompt(
        session_type="interview",
        domain_pool="(unused)",
        question_intensity=QUESTION_INTENSITY_NOT_APPLICABLE,
        interview_strictness="medium",
        canonical_interview_question="Design URL shortener: ...",
        locale="en",
    )
    assert "canonical_interview_question" in text
    assert "question_intensity" in text.lower()


def test_facilitator_prompt_interview_mode_skips_intensity_bands() -> None:
    text = build_discussion_facilitator_prompt(
        session_type="interview",
        current_scale_tier=1,
        domain="payments",
        scenario="scenario",
        architecture_state="diagram",
        decision_log="[]",
        conversation_history="",
        user_answer="answer",
        question_intensity=QUESTION_INTENSITY_NOT_APPLICABLE,
        interview_strictness="medium",
        locale="en",
    )
    assert "interview mode" in text.lower()
    assert "Axis 1 — question_intensity" not in text


def test_start_session_interview_persists_intensity_na() -> None:
    settings = Settings()
    client = AIClient(settings)
    repo = MagicMock()
    repo.create_session.return_value = 501
    svc = SessionService(
        repository=repo,
        ai_client=client,
        simulator_service=MagicMock(),
        summary_service=MagicMock(),
        rubric_service=None,
    )
    active = svc.start_session(session_type="interview")
    assert active.question_intensity == QUESTION_INTENSITY_NOT_APPLICABLE
    assert active.scenario.session_type == SessionType.INTERVIEW
    repo.create_session.assert_called_once()
    kwargs = repo.create_session.call_args[1]
    assert kwargs.get("question_intensity") == QUESTION_INTENSITY_NOT_APPLICABLE


def test_interview_fallback_json_contains_session_type() -> None:
    settings = Settings()
    client = AIClient(settings)
    raw = client.fallback_scenario_json("interview", interview_question=pick_random_interview_question())
    data = json.loads(raw)
    assert data["session_type"] == "interview"
