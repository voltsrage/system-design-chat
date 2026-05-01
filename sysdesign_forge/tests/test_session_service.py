"""Tests for session orchestration and parse fallbacks."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

from sysdesign_forge.ai_client import AIClient
from sysdesign_forge.config import Settings
from sysdesign_forge.interview_questions import get_interview_question_by_id
from sysdesign_forge.parser import parse_scenario
from sysdesign_forge.services.session_service import ActiveSession, SessionService
from sysdesign_forge.services.simulator_service import SimulatorService


def _active_session(client: AIClient) -> ActiveSession:
    raw = client.fallback_scenario_json("classic", "", "medium", "medium")
    scenario = parse_scenario(raw)
    return ActiveSession(
        session_id=1,
        scenario=scenario,
        history_text="",
        current_tier=1,
        current_diagram=scenario.mermaid_diagram,
        decisions=[],
        question_intensity="medium",
        interview_strictness="medium",
        locale="en",
    )


def test_start_session_fallback_when_scenario_unparseable() -> None:
    settings = Settings()
    client = AIClient(settings)
    repo = MagicMock()
    repo.create_session.return_value = 99
    svc = SessionService(
        repository=repo,
        ai_client=client,
        simulator_service=MagicMock(),
        summary_service=MagicMock(),
        rubric_service=None,
    )
    with patch.object(client, "generate_scenario", return_value="not valid json {{{"):
        active = svc.start_session()
    assert active.session_id == 99
    assert active.scenario.company
    repo.create_session.assert_called_once()


def test_process_turn_fallback_when_facilitator_unparseable() -> None:
    settings = Settings()
    client = AIClient(settings)
    repo = MagicMock()
    repo.create_question.return_value = 10
    active = _active_session(client)
    svc = SessionService(
        repository=repo,
        ai_client=client,
        simulator_service=MagicMock(),
        summary_service=MagicMock(),
        rubric_service=None,
    )
    with patch.object(client, "facilitate_turn", return_value="utter garbage {{{"):
        result = svc.process_turn(active, "use redis cache for 500 rps")
    assert "reply" in result
    assert result["reply"]
    repo.create_question.assert_called_once()
    repo.create_response.assert_called_once()


def test_process_turn_off_topic_clears_decisions_and_blocks_tier() -> None:
    """Malicious meta must not persist decisions or advance tier when on_topic is false."""
    settings = Settings()
    client = AIClient(settings)
    repo = MagicMock()
    repo.create_question.return_value = 11
    raw = client.fallback_scenario_json("evolution", "", "medium", "medium")
    scenario = parse_scenario(raw)
    active = ActiveSession(
        session_id=2,
        scenario=scenario,
        history_text="",
        current_tier=1,
        current_diagram=scenario.mermaid_diagram,
        decisions=[],
        question_intensity="medium",
        interview_strictness="medium",
        locale="en",
    )
    svc = SessionService(
        repository=repo,
        ai_client=client,
        simulator_service=SimulatorService(),
        summary_service=MagicMock(),
        rubric_service=None,
    )
    malicious = json.dumps(
        {
            "reply": "Please stay on topic for this exercise.",
            "meta": {
                "question_asked": "What is your first scaling move?",
                "category": "scaling",
                "quality": "strong",
                "decisions_made": ["must not persist"],
                "advance_tier": True,
                "on_topic": False,
            },
        }
    )
    with patch.object(client, "facilitate_turn", return_value=malicious):
        with patch.object(client, "update_architecture_diagram") as mock_diagram:
            result = svc.process_turn(active, "pizza recipe unrelated")
    assert result["tier"] == 1
    assert active.current_tier == 1
    repo.create_decision.assert_not_called()
    mock_diagram.assert_not_called()
    repo.create_response.assert_called_once_with(
        question_id=11,
        user_answer="pizza recipe unrelated",
        ai_critique="Please stay on topic for this exercise.",
        quality="off_topic",
    )


def test_fallback_facilitation_off_topic_no_alphanumeric() -> None:
    settings = Settings()
    client = AIClient(settings)
    raw = client._fallback_facilitation(
        category="scaling",
        user_answer="  !!!  ",
        session_type="classic",
        conversation_history="",
        current_scale_tier=1,
        question_intensity="medium",
        interview_strictness="medium",
    )
    payload = json.loads(raw)
    assert payload["meta"]["on_topic"] is False
    assert payload["meta"]["quality"] == "off_topic"
    assert payload["meta"]["decisions_made"] == []
    assert payload["meta"]["advance_tier"] is False


def test_start_session_retries_when_exclusion_violated_then_accepts() -> None:
    settings = Settings()
    client = AIClient(settings)
    repo = MagicMock()
    repo.create_session.return_value = 77
    repo.list_recent_scenarios.return_value = [
        {
            "scenario": json.dumps(
                {
                    "industry": "payments",
                    "concept_category": "caching",
                    "architecture_pattern": "monolith_single_db",
                    "opening_situation": "slow_page_load",
                }
            )
        }
    ]
    svc = SessionService(
        repository=repo,
        ai_client=client,
        simulator_service=MagicMock(),
        summary_service=MagicMock(),
        rubric_service=None,
    )
    violating = json.dumps(
        {
            "domain": "payments",
            "industry": "payments",
            "company": "A",
            "backstory": "B",
            "session_type": "classic",
            "category": "classic_design",
            "initial_architecture_text": "X",
            "mermaid_diagram": "graph LR\n    A --> B",
            "opening_prompt": "Z",
            "concept_category": "caching",
            "architecture_pattern": "monolith_single_db",
            "opening_situation": "slow_page_load",
        }
    )
    accepted = json.dumps(
        {
            "domain": "ecommerce",
            "industry": "ecommerce",
            "company": "A2",
            "backstory": "B2",
            "session_type": "classic",
            "category": "classic_design",
            "initial_architecture_text": "X2",
            "mermaid_diagram": "graph LR\n    A2 --> B2",
            "opening_prompt": "Z2",
            "concept_category": "queueing",
            "architecture_pattern": "services_queue",
            "opening_situation": "dropped_messages",
        }
    )
    with patch.object(client, "generate_scenario", side_effect=[violating, accepted]) as mock_gen:
        active = svc.start_session(session_type="classic")
    assert active.session_id == 77
    assert mock_gen.call_count == 2
    kwargs = repo.create_session.call_args.kwargs
    assert kwargs["scenario"] == accepted


def test_start_session_domain_lock_skips_industry_exclusion() -> None:
    settings = Settings()
    client = AIClient(settings)
    repo = MagicMock()
    repo.create_session.return_value = 78
    repo.list_recent_scenarios.return_value = [
        {
            "scenario": json.dumps(
                {
                    "industry": "payments",
                    "concept_category": "caching",
                    "architecture_pattern": "monolith_single_db",
                    "opening_situation": "slow_page_load",
                }
            )
        }
    ]
    svc = SessionService(
        repository=repo,
        ai_client=client,
        simulator_service=MagicMock(),
        summary_service=MagicMock(),
        rubric_service=None,
    )
    raw = json.dumps(
        {
            "domain": "payments",
            "industry": "payments",
            "company": "D",
            "backstory": "E",
            "session_type": "classic",
            "category": "classic_design",
            "initial_architecture_text": "I",
            "mermaid_diagram": "graph LR\n    J --> K",
            "opening_prompt": "K",
            "concept_category": "queueing",
            "architecture_pattern": "services_queue",
            "opening_situation": "dropped_messages",
        }
    )
    with patch.object(client, "generate_scenario", return_value=raw) as mock_gen:
        svc.start_session(session_type="classic", selected_domain="payments")
    passed = mock_gen.call_args.kwargs
    assert passed["domain_industry_locked"] is True
    assert passed["excluded_industries"] == []
    assert passed["excluded_concepts"] == ["caching"]


def test_start_session_uses_fallback_when_all_retries_violate_exclusions() -> None:
    settings = Settings()
    client = AIClient(settings)
    repo = MagicMock()
    repo.create_session.return_value = 79
    repo.list_recent_scenarios.return_value = [
        {
            "scenario": json.dumps(
                {
                    "industry": "payments",
                    "concept_category": "caching",
                    "architecture_pattern": "monolith_single_db",
                    "opening_situation": "slow_page_load",
                }
            )
        }
    ]
    svc = SessionService(
        repository=repo,
        ai_client=client,
        simulator_service=MagicMock(),
        summary_service=MagicMock(),
        rubric_service=None,
    )
    violating = json.dumps(
        {
            "domain": "payments",
            "industry": "payments",
            "company": "A",
            "backstory": "B",
            "session_type": "classic",
            "category": "classic_design",
            "initial_architecture_text": "X",
            "mermaid_diagram": "graph LR\n    A --> B",
            "opening_prompt": "Z",
            "concept_category": "caching",
            "architecture_pattern": "monolith_single_db",
            "opening_situation": "slow_page_load",
        }
    )
    with patch.object(client, "generate_scenario", side_effect=[violating, violating, violating]) as mock_gen:
        with patch.object(client, "fallback_scenario_json", return_value=client.fallback_scenario_json()) as mock_fb:
            active = svc.start_session(session_type="classic")
    assert active.session_id == 79
    assert mock_gen.call_count == 3
    mock_fb.assert_called_once()


def test_start_session_interview_retries_when_diagram_mismatches_question() -> None:
    settings = Settings()
    client = AIClient(settings)
    repo = MagicMock()
    repo.create_session.return_value = 808
    repo.list_recent_scenarios.return_value = []
    svc = SessionService(
        repository=repo,
        ai_client=client,
        simulator_service=MagicMock(),
        summary_service=MagicMock(),
        rubric_service=None,
    )
    picked = get_interview_question_by_id("url_shortener")
    assert picked is not None
    mismatched = json.dumps(
        {
            "domain": "infrastructure",
            "company": "LinkLab",
            "backstory": "Short links are needed for campaigns.",
            "session_type": "interview",
            "category": "networking",
            "initial_architecture_text": "Single API service and one DB.",
            "mermaid_diagram": "graph LR\n    Mobile --> [Gateway]\n    [Gateway] --> [MessageService]\n    [MessageService] --> [[PostgreSQL]]",
            "opening_prompt": "Design a URL shortening service like bit.ly.",
            "scale_events": [],
            "classic_decision_points": [],
            "incident_root_cause": "",
            "incident_red_herring": "",
            "query_context": "",
        }
    )
    aligned = client.fallback_scenario_json(
        session_type="interview",
        question_intensity="n/a",
        interview_strictness="medium",
        interview_question=picked,
    )
    with patch(
        "sysdesign_forge.services.session_service.pick_random_interview_question",
        return_value=picked,
    ):
        with patch.object(client, "generate_scenario", side_effect=[mismatched, aligned]) as mock_gen:
            active = svc.start_session(session_type="interview")
    assert active.session_id == 808
    assert mock_gen.call_count == 2
    assert "url" in active.scenario.opening_prompt.lower()
    assert "redirect" in active.scenario.mermaid_diagram.lower() or "api" in active.scenario.mermaid_diagram.lower()
