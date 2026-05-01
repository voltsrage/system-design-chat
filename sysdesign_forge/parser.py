"""Parsers for model outputs used in Phase 2."""

from __future__ import annotations

import json
import re
from typing import Any

from sysdesign_forge.models import QualityLabel, Scenario, SessionType
from sysdesign_forge.taxonomy import require_valid_category


class ParseError(ValueError):
    """Raised when model output cannot be parsed safely."""


def _loads_json(raw_text: str) -> dict[str, Any]:
    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError:
        parsed = _extract_json_object(raw_text)

    if not isinstance(parsed, dict):
        raise ParseError("Expected top-level JSON object.")
    return parsed


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    """Extract first valid JSON object from mixed model output text."""
    start = raw_text.find("{")
    while start != -1:
        depth = 0
        for index in range(start, len(raw_text)):
            char = raw_text[index]
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    candidate = raw_text[start : index + 1]
                    try:
                        parsed = json.loads(candidate)
                    except json.JSONDecodeError:
                        break
                    if isinstance(parsed, dict):
                        return parsed
                    break
        start = raw_text.find("{", start + 1)
    raise ParseError("Invalid JSON output: could not extract a JSON object.")


def _try_parse_scenario_dict(raw_text: str) -> dict[str, Any] | None:
    """Best-effort parse of scenario JSON; returns None if no object can be read."""
    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError:
        try:
            parsed = _extract_json_object(raw_text)
        except ParseError:
            return None
    if not isinstance(parsed, dict):
        return None
    return parsed


def extract_scenario_variety_fingerprint(raw_text: str) -> dict[str, str]:
    """Normalized variety fields for consecutive-scenario guards.

    Phase-1: missing keys are empty strings so callers skip checks for that axis
    (non-blocking). If ``industry`` is absent but ``domain`` is present, ``domain``
    is used as industry for fingerprinting only.
    """
    payload = _try_parse_scenario_dict(raw_text)
    if not payload:
        return {
            "industry": "",
            "concept_category": "",
            "architecture_pattern": "",
            "opening_situation": "",
        }

    def norm(key: str) -> str:
        return str(payload.get(key) or "").strip().lower()

    industry = norm("industry") or norm("domain")
    return {
        "industry": industry,
        "concept_category": norm("concept_category"),
        "architecture_pattern": norm("architecture_pattern"),
        "opening_situation": norm("opening_situation"),
    }


def find_scenario_exclusion_violations(
    fingerprint: dict[str, str],
    exclusions: dict[str, list[str]],
    *,
    domain_industry_locked: bool,
) -> list[str]:
    """Return field names that match an exclusion list; empty means acceptable output."""
    excluded_industries = {s.strip().lower() for s in exclusions.get("excluded_industries", [])}
    excluded_concepts = {s.strip().lower() for s in exclusions.get("excluded_concepts", [])}
    excluded_patterns = {s.strip().lower() for s in exclusions.get("excluded_architecture_patterns", [])}
    excluded_situations = {s.strip().lower() for s in exclusions.get("excluded_opening_situations", [])}

    industry = fingerprint.get("industry", "")
    concept = fingerprint.get("concept_category", "")
    pattern = fingerprint.get("architecture_pattern", "")
    situation = fingerprint.get("opening_situation", "")

    violations: list[str] = []
    if not domain_industry_locked and industry and industry in excluded_industries:
        violations.append("industry")
    if concept and concept in excluded_concepts:
        violations.append("concept_category")
    if pattern and pattern in excluded_patterns:
        violations.append("architecture_pattern")
    if situation and situation in excluded_situations:
        violations.append("opening_situation")
    return violations


def parse_scenario(raw_text: str) -> Scenario:
    """Parse scenario JSON into a strongly typed Scenario object."""
    payload = _loads_json(raw_text)
    payload = _normalize_scenario_payload(payload)

    try:
        session_type = SessionType(payload["session_type"])
    except KeyError as exc:
        raise ParseError("Missing required field: session_type") from exc
    except ValueError as exc:
        raise ParseError("Invalid session_type in scenario output.") from exc

    category = require_valid_category(str(payload.get("category", "classic_design")))

    required_fields = (
        "domain",
        "company",
        "backstory",
        "initial_architecture_text",
        "mermaid_diagram",
        "opening_prompt",
    )
    for field in required_fields:
        if not payload.get(field):
            raise ParseError(f"Missing required field: {field}")

    return Scenario(
        domain=str(payload["domain"]),
        company=str(payload["company"]),
        backstory=str(payload["backstory"]),
        session_type=session_type,
        category=category,
        initial_architecture_text=str(payload["initial_architecture_text"]),
        mermaid_diagram=str(payload["mermaid_diagram"]),
        opening_prompt=str(payload["opening_prompt"]),
        scale_events=list(payload.get("scale_events", [])),
        classic_decision_points=list(payload.get("classic_decision_points", [])),
        incident_root_cause=str(payload.get("incident_root_cause", "")),
        incident_red_herring=str(payload.get("incident_red_herring", "")),
        query_context=str(payload.get("query_context", "")),
    )


def _normalize_scenario_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Normalize common model key variants to PRD schema keys."""
    normalized = dict(payload)
    aliases = {
        "sessionType": "session_type",
        "initial_architecture": "initial_architecture_text",
        "architecture_text": "initial_architecture_text",
        "diagram": "mermaid_diagram",
        "ascii_diagram": "mermaid_diagram",
        "opening_question": "opening_prompt",
    }
    for old_key, new_key in aliases.items():
        if old_key in normalized and new_key not in normalized:
            normalized[new_key] = normalized[old_key]

    normalized.setdefault("session_type", "classic")
    normalized.setdefault("category", "classic_design")
    normalized.setdefault("domain", "general")
    normalized.setdefault("company", "System Design App")
    normalized.setdefault(
        "backstory",
        "A design exercise generated from model output.",
    )
    normalized.setdefault(
        "initial_architecture_text",
        "Single application and database baseline architecture.",
    )
    normalized.setdefault(
        "mermaid_diagram",
        "graph LR\n    Users --> [App]\n    [App] --> [[Database]]",
    )
    normalized["mermaid_diagram"] = normalize_mermaid_diagram(str(normalized["mermaid_diagram"]))
    normalized.setdefault(
        "opening_prompt",
        "What is your first architecture decision for this system?",
    )
    return normalized


def normalize_mermaid_diagram(raw: str) -> str:
    """Normalize pseudo-Mermaid into valid ``graph LR`` text for Mermaid 11.

    - Handles labeled edges ``A -- text --> B`` without splitting them on ``-->``.
    - Avoids double-wrapping ``id[label]`` tokens (which produced nested brackets).
    - Uses quoted labels when the label contains spaces or bracket characters.
    """
    text = (raw or "").strip()
    if not text:
        return "graph LR\n    users[Users] --> app[App]\n    app --> db[[Database]]"

    lines_in = [ln.rstrip() for ln in text.splitlines() if ln.strip()]
    if not lines_in:
        return "graph LR\n    users[Users] --> app[App]\n    app --> db[[Database]]"

    out: list[str] = []
    if not lines_in[0].strip().startswith("graph "):
        out.append("graph LR")

    for line in lines_in:
        stripped = line.strip()
        if stripped.startswith("graph "):
            out.append("graph LR")
            continue
        sanitized = stripped.replace("\\->", "-->")
        # Do not turn "-->" into "---->": only replace "->" that is not part of "-->".
        sanitized = re.sub(r"(?<!\-)->", "-->", sanitized)
        out.append(f"    {_normalize_mermaid_line(sanitized)}")
    return "\n".join(out)


def _normalize_mermaid_line(line: str) -> str:
    """Normalize one edge line: labeled ``-- x -->`` first, then unlabeled chains."""
    line = line.strip()
    if "-->" not in line:
        return line

    # Split on arrow token only (not on "--" inside labels).
    segments = re.split(r"\s-->\s", line)
    segments = [s.strip() for s in segments if s.strip()]
    if len(segments) < 2:
        return line

    if len(segments) == 2:
        left, right = segments[0], segments[1]
        if re.search(r"\s--\s", left):
            parts = re.split(r"\s--\s", left, maxsplit=1)
            if len(parts) == 2:
                return (
                    f"{_normalize_mermaid_node(parts[0])} -- {parts[1]} --> "
                    f"{_normalize_mermaid_node(right)}"
                )
        return f"{_normalize_mermaid_node(left)} --> {_normalize_mermaid_node(right)}"

    # Chain A --> B --> C ... or labeled first edge: "A -- lab --> B" --> C
    first = segments[0]
    if re.search(r"\s--\s", first):
        split_l = re.split(r"\s--\s", first, maxsplit=1)
        if len(split_l) == 2:
            lnode, lab = split_l[0], split_l[1]
            rest = segments[1:]
            head = f"{_normalize_mermaid_node(lnode)} -- {lab} --> {_normalize_mermaid_node(rest[0])}"
            if len(rest) > 1:
                tail = " --> ".join(_normalize_mermaid_node(x) for x in rest[1:])
                return f"{head} --> {tail}"
            return head
    return " --> ".join(_normalize_mermaid_node(s) for s in segments)


def _slug_node_id(label: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")
    return s or "node"


def _label_needs_quotes(label: str) -> bool:
    if not label:
        return False
    if any(c in label for c in ' []()"\''):
        return True
    if " " in label:
        return True
    return False


def _rect_with_id(node_id: str, label: str) -> str:
    nid = _slug_node_id(node_id) if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", node_id) else node_id
    if _label_needs_quotes(label):
        safe = label.replace('"', "'")
        return f'{nid}["{safe}"]'
    return f"{nid}[{label}]"


def _db_with_id(node_id: str, label: str) -> str:
    nid = _slug_node_id(node_id) if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", node_id) else node_id
    if _label_needs_quotes(label):
        safe = label.replace('"', "'")
        return f'{nid}[["{safe}"]]'
    return f"{nid}[[{label}]]"


def _normalize_mermaid_node(token: str) -> str:
    """Convert bare ``[App]`` to ``app[App]``; fix ``id[Label]`` without double-wrapping."""
    t = token.strip()
    if not t:
        return t

    # Already ``id + shape`` (do not wrap again).
    parsed = _parse_prefixed_node(t)
    if parsed is not None:
        nid, kind, inner = parsed
        inner = inner.strip() or "Node"
        if kind == "db":
            return _db_with_id(nid, inner)
        if kind == "cache":
            nid2 = _slug_node_id(nid) if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", nid) else nid
            return f"{nid2}[({inner})]"
        if kind == "queue":
            nid2 = _slug_node_id(nid) if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", nid) else nid
            return f"{nid2}(({inner}))"
        if kind == "ext":
            nid2 = _slug_node_id(nid) if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", nid) else nid
            if _label_needs_quotes(inner):
                safe = inner.replace('"', "'")
                return f'{nid2}("{safe}")'
            return f"{nid2}({inner})"
        return _rect_with_id(nid, inner)

    # Bare shapes only.
    if t.startswith("[["):
        if t.endswith("]]"):
            inner = t[2:-2].strip() or "Database"
            return _db_with_id(_slug_node_id(inner), inner)
    if t.startswith("[(") and t.endswith(")]"):
        inner = t[2:-2].strip() or "Cache"
        nid = _slug_node_id(inner)
        return f"{nid}[({inner})]"
    if t.startswith("((") and t.endswith("))"):
        inner = t[2:-2].strip() or "Queue"
        nid = _slug_node_id(inner)
        return f"{nid}(({inner}))"
    if t.startswith("(") and t.endswith(")") and not t.startswith("(("):
        inner = t[1:-1].strip() or "External"
        nid = _slug_node_id(inner)
        if _label_needs_quotes(inner):
            safe = inner.replace('"', "'")
            return f'{nid}("{safe}")'
        return f"{nid}({inner})"
    if t.startswith("[") and t.endswith("]"):
        inner = t[1:-1].strip() or "Service"
        return _rect_with_id(_slug_node_id(inner), inner)

    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", t):
        return t
    return _rect_with_id(_slug_node_id(t), t)


def _parse_prefixed_node(t: str) -> tuple[str, str, str] | None:
    """If ``t`` is ``id`` + shape, return ``(id, kind, inner)``; else None.

    kind: ``db`` | ``cache`` | ``queue`` | ``ext`` | ``rect``
    """
    m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)(.+)$", t)
    if not m:
        return None
    nid, rest = m.group(1), m.group(2)
    if rest.startswith("[["):
        if rest.endswith("]]"):
            return (nid, "db", rest[2:-2])
        return None
    if rest.startswith("[(") and rest.endswith(")]"):
        return (nid, "cache", rest[2:-2])
    if rest.startswith("((") and rest.endswith("))"):
        return (nid, "queue", rest[2:-2])
    if rest.startswith("(") and rest.endswith(")") and not rest.startswith("(("):
        return (nid, "ext", rest[1:-1])
    if rest.startswith("[") and rest.endswith("]"):
        return (nid, "rect", rest[1:-1])
    return None


def parse_facilitator_turn(raw_text: str) -> tuple[str, dict[str, Any]]:
    """Parse facilitator JSON output into reply text and metadata."""
    payload = _loads_json(raw_text)
    reply = payload.get("reply")
    meta = payload.get("meta")

    if not isinstance(reply, str) or not reply.strip():
        raise ParseError("Facilitator output missing non-empty 'reply'.")
    if not isinstance(meta, dict):
        raise ParseError("Facilitator output missing 'meta' object.")

    meta.setdefault("question_asked", "Can you walk me through your next decision?")
    meta.setdefault("category", "classic_design")
    meta.setdefault("quality", "partial")
    meta.setdefault("on_topic", True)

    raw_on_topic = meta.get("on_topic")
    if isinstance(raw_on_topic, bool):
        meta["on_topic"] = raw_on_topic
    elif isinstance(raw_on_topic, str):
        meta["on_topic"] = raw_on_topic.strip().lower() in ("true", "1", "yes")
    else:
        meta["on_topic"] = True

    meta["category"] = require_valid_category(str(meta["category"]))
    try:
        meta["quality"] = QualityLabel(str(meta["quality"])).value
    except ValueError:
        meta["quality"] = QualityLabel.PARTIAL.value

    return reply.strip(), meta

