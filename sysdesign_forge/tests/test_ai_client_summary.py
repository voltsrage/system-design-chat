"""Tests for session summary JSON to Markdown formatting."""

from __future__ import annotations

from sysdesign_forge.ai_client import AIClient
from sysdesign_forge.config import Settings


def test_format_session_summary_output_valid_json() -> None:
    raw = """
    {
      "summary": "You discussed caching and latency targets.",
      "decisions": [{"decision": "Add Redis", "tradeoffs": "Stale reads vs speed"}],
      "category_scores": {"classic_design": 3},
      "concepts_encountered": ["caching"],
      "best_practices": ["measure p95"],
      "recommended_focus": ["invalidation"]
    }
    """
    out = AIClient._format_session_summary_output(
        raw,
        session_type="classic",
        domain="rideshare",
        scale_reached=2,
    )
    assert "You discussed caching" in out
    assert "### Decisions" in out
    assert "**Add Redis**" in out
    assert "### Category scores" in out
    assert "`classic_design`" in out
    assert "### Concepts encountered" in out
    assert "### Best practices noted" in out
    assert "### Recommended focus" in out


def test_format_session_summary_output_fenced_json() -> None:
    raw = """```json
{"summary": "Fenced narrative only."}
```"""
    out = AIClient._format_session_summary_output(
        raw,
        session_type="classic",
        domain="x",
        scale_reached=1,
    )
    assert out.strip().startswith("Fenced narrative")


def test_format_session_summary_output_malformed_falls_back() -> None:
    out = AIClient._format_session_summary_output(
        "not json",
        session_type="classic",
        domain="payments",
        scale_reached=3,
    )
    assert "Session summary (classic)" in out
    assert "payments" in out
    assert "scale tier 3" in out


def test_format_session_summary_output_missing_summary_falls_back() -> None:
    out = AIClient._format_session_summary_output(
        '{"decisions": []}',
        session_type="evolution",
        domain="messaging",
        scale_reached=1,
    )
    assert "Session summary (evolution)" in out


def test_summarize_session_formats_via_api_path(monkeypatch) -> None:
    settings = Settings(openai_api_key="sk-test")
    client = AIClient(settings)
    payload = '{"summary": "API path summary text."}'

    def fake_responses(_prompt: str) -> str:
        return payload

    monkeypatch.setattr(client, "_responses_text", fake_responses)
    out = client.summarize_session(
        session_type="classic",
        domain="d",
        scale_reached=1,
        decisions_log="[]",
        questions_and_responses="[]",
        concepts_encountered="[]",
        locale="en",
    )
    assert out == "API path summary text."
