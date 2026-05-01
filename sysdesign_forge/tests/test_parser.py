"""Tests for JSON parsers."""

from __future__ import annotations

import json

import pytest

from sysdesign_forge.parser import (
    ParseError,
    extract_scenario_variety_fingerprint,
    find_scenario_exclusion_violations,
    parse_facilitator_turn,
)


def _facilitator_payload(**meta_overrides: object) -> str:
    meta = {
        "question_asked": "Next?",
        "category": "scaling",
        "quality": "partial",
        "on_topic": True,
    }
    meta.update(meta_overrides)
    return json.dumps({"reply": "Hello.", "meta": meta})


def test_parse_facilitator_turn_defaults_on_topic_true_when_missing() -> None:
    raw = json.dumps(
        {
            "reply": "Hi.",
            "meta": {"question_asked": "Q", "category": "scaling", "quality": "weak"},
        }
    )
    _, meta = parse_facilitator_turn(raw)
    assert meta["on_topic"] is True


def test_parse_facilitator_turn_preserves_on_topic_false() -> None:
    _, meta = parse_facilitator_turn(_facilitator_payload(on_topic=False))
    assert meta["on_topic"] is False


def test_parse_facilitator_turn_coerces_string_false() -> None:
    _, meta = parse_facilitator_turn(_facilitator_payload(on_topic="false"))
    assert meta["on_topic"] is False


def test_parse_facilitator_turn_invalid_on_topic_type_defaults_true() -> None:
    _, meta = parse_facilitator_turn(_facilitator_payload(on_topic=123))
    assert meta["on_topic"] is True


def test_parse_facilitator_turn_accepts_off_topic_quality() -> None:
    _, meta = parse_facilitator_turn(_facilitator_payload(quality="off_topic"))
    assert meta["quality"] == "off_topic"


def test_parse_facilitator_turn_empty_reply_raises() -> None:
    raw = json.dumps({"reply": "   ", "meta": {"category": "scaling"}})
    with pytest.raises(ParseError):
        parse_facilitator_turn(raw)


def test_extract_scenario_variety_fingerprint_uses_domain_when_industry_missing() -> None:
    raw = json.dumps(
        {
            "domain": "PaymentsCo",
            "concept_category": "caching",
            "architecture_pattern": "monolith_single_db",
            "opening_situation": "slow_checkout",
        }
    )
    fp = extract_scenario_variety_fingerprint(raw)
    assert fp["industry"] == "paymentsco"
    assert fp["concept_category"] == "caching"


def test_find_scenario_exclusion_violations_skips_empty_fields() -> None:
    fp = {
        "industry": "",
        "concept_category": "",
        "architecture_pattern": "",
        "opening_situation": "",
    }
    exclusions = {
        "excluded_industries": ["x"],
        "excluded_concepts": ["y"],
        "excluded_architecture_patterns": ["z"],
        "excluded_opening_situations": ["w"],
    }
    assert find_scenario_exclusion_violations(fp, exclusions, domain_industry_locked=False) == []


def test_find_scenario_exclusion_violations_respects_domain_lock() -> None:
    fp = {"industry": "ecommerce", "concept_category": "", "architecture_pattern": "", "opening_situation": ""}
    exclusions = {"excluded_industries": ["ecommerce"], "excluded_concepts": [], "excluded_architecture_patterns": [], "excluded_opening_situations": []}
    assert find_scenario_exclusion_violations(fp, exclusions, domain_industry_locked=True) == []
    assert "industry" in find_scenario_exclusion_violations(fp, exclusions, domain_industry_locked=False)
