"""Tests for small helpers used by the Gradio UI."""

from __future__ import annotations

from sysdesign_forge.ui.gradio_app import _parse_session_id_filter, _truncate_answer_preview


def test_parse_session_id_filter_empty() -> None:
    assert _parse_session_id_filter(None) == (None, None)
    assert _parse_session_id_filter("") == (None, None)
    assert _parse_session_id_filter("   ") == (None, None)


def test_parse_session_id_filter_positive() -> None:
    assert _parse_session_id_filter("5") == (5, None)
    assert _parse_session_id_filter(" 12 ") == (12, None)


def test_parse_session_id_filter_zero_invalid() -> None:
    assert _parse_session_id_filter("0") == (None, "MSG_INVALID_SESSION_ID_FILTER")


def test_parse_session_id_filter_invalid() -> None:
    assert _parse_session_id_filter("-1") == (None, "MSG_INVALID_SESSION_ID_FILTER")
    assert _parse_session_id_filter("abc") == (None, "MSG_INVALID_SESSION_ID_FILTER")
    assert _parse_session_id_filter("1.5") == (None, "MSG_INVALID_SESSION_ID_FILTER")


def test_truncate_answer_preview() -> None:
    assert _truncate_answer_preview(None) == ""
    assert _truncate_answer_preview("   ") == ""
    short = "hello world"
    assert _truncate_answer_preview(short) == short
    long = "x" * 100
    out = _truncate_answer_preview(long, max_len=80)
    assert len(out) < len(long)
    assert out.endswith("…")
