"""Contract checks for updated prompt templates."""

from __future__ import annotations

from sysdesign_forge.prompts import (
    build_discussion_facilitator_prompt,
    build_review_query_prompt,
    build_scenario_generator_prompt,
    build_session_summary_prompt,
)


def test_facilitator_prompt_mentions_on_topic_and_off_topic_quality() -> None:
    text = build_discussion_facilitator_prompt(
        session_type="classic",
        current_scale_tier=1,
        domain="payments",
        scenario="scenario",
        architecture_state="diagram",
        decision_log="[]",
        conversation_history="",
        user_answer="answer",
        question_intensity="medium",
        interview_strictness="medium",
        locale="en",
    )
    assert "meta.on_topic" in text
    assert "off_topic" in text
    assert "exactly one probing question" in text


def test_summary_prompt_requires_json_only_and_evidence_based_tone() -> None:
    text = build_session_summary_prompt(
        session_type="classic",
        domain="payments",
        scale_reached=2,
        decisions_log="[]",
        questions_and_responses="[]",
        concepts_encountered="[]",
        locale="en",
    )
    assert "Return ONLY a valid JSON object" in text
    assert "evidence-based assessment" in text
    assert "Do not invent evidence" in text


def test_review_prompt_is_history_grounded_only() -> None:
    text = build_review_query_prompt(
        user_question="Where am I weak?",
        historical_rows="[]",
        concepts_seen="[]",
        locale="en",
    )
    assert "grounded exclusively in this user's prior session history" in text
    assert "Use ONLY the provided historical_session_rows" in text
    assert "End with exactly one follow-up question" in text


def test_scenario_prompt_includes_variety_exclusions_when_provided() -> None:
    text = build_scenario_generator_prompt(
        session_type="classic",
        domain_pool="ecommerce",
        question_intensity="low",
        interview_strictness="medium",
        excluded_industries=["ecommerce"],
        excluded_concepts=["caching"],
        excluded_architecture_patterns=["monolith_single_db"],
        excluded_opening_situations=["slow_page_load"],
    )
    assert "## Variety exclusions (structured)" in text
    assert "excluded_industries: ecommerce" in text
    assert "excluded_concepts: caching" in text
    assert "excluded_architecture_patterns: monolith_single_db" in text
    assert "excluded_opening_situations: slow_page_load" in text
    assert "regenerate that attribute" in text


def test_scenario_prompt_domain_lock_adds_note_without_exclusion_lists() -> None:
    text = build_scenario_generator_prompt(
        session_type="classic",
        domain_pool="payments",
        question_intensity="medium",
        interview_strictness="medium",
        domain_industry_locked=True,
    )
    assert "domain_industry_locked: true" in text
    assert "Do not vary industry for diversity" in text
