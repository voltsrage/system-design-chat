"""Tests for fallback facilitation prompt-contract behavior."""

from __future__ import annotations

import json

from sysdesign_forge.ai_client import AIClient
from sysdesign_forge.config import Settings


def _client() -> AIClient:
    return AIClient(Settings(openai_api_key=""))


def test_fallback_facilitation_off_topic_sets_on_topic_false() -> None:
    client = _client()
    raw = client._fallback_facilitation(
        category="classic_design",
        user_answer="???",
        session_type="classic",
        conversation_history="",
        current_scale_tier=1,
        question_intensity="medium",
        interview_strictness="medium",
    )
    payload = json.loads(raw)
    assert payload["meta"]["on_topic"] is False
    assert payload["meta"]["quality"] == "off_topic"


def test_fallback_facilitation_high_intensity_keeps_single_question() -> None:
    client = _client()
    raw = client._fallback_facilitation(
        category="scaling",
        user_answer="Add cache and replica to reduce latency and improve throughput",
        session_type="classic",
        conversation_history="\nUser: first turn",
        current_scale_tier=1,
        question_intensity="high",
        interview_strictness="high",
    )
    payload = json.loads(raw)
    question = payload["meta"]["question_asked"]
    assert question.count("?") == 1
    assert payload["meta"]["on_topic"] is True


def test_fallback_facilitation_clarification_turn_restates_open_question() -> None:
    client = _client()
    raw = client._fallback_facilitation(
        category="reliability",
        user_answer="Can you clarify what constraints I should assume?",
        session_type="incident",
        conversation_history="\nUser: earlier",
        current_scale_tier=1,
        question_intensity="high",
        interview_strictness="medium",
    )
    payload = json.loads(raw)
    reply = payload["reply"]
    assert "Good clarification." in reply
    assert payload["meta"]["question_asked"] in reply
    assert payload["meta"]["question_asked"].count("?") == 1
