"""Session orchestration service with evolution support."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from sysdesign_forge.ai_client import AIClient
from sysdesign_forge.interview_questions import InterviewQuestion, pick_random_interview_question
from sysdesign_forge.models import (
    QUESTION_INTENSITY_NOT_APPLICABLE,
    EndSessionResult,
    Scenario,
    SessionType,
    normalize_interview_strictness,
    normalize_question_intensity,
)
from sysdesign_forge.parser import (
    ParseError,
    extract_scenario_variety_fingerprint,
    find_scenario_exclusion_violations,
    parse_facilitator_turn,
    parse_scenario,
)
from sysdesign_forge.repository import Repository
from sysdesign_forge.services.rubric_service import RubricService
from sysdesign_forge.services.summary_service import SummaryService
from sysdesign_forge.ui.i18n import normalize_locale


@dataclass
class ActiveSession:
    """Runtime session state used by the Gradio UI."""

    session_id: int
    scenario: Scenario
    history_text: str = ""
    current_tier: int = 1
    current_diagram: str = ""
    decisions: list[str] | None = None
    question_intensity: str = "medium"
    interview_strictness: str = "medium"
    locale: str = "en"


class SessionService:
    """Coordinate scenario generation, turn handling, and persistence."""

    def __init__(
        self,
        repository: Repository,
        ai_client: AIClient,
        simulator_service: Any,
        summary_service: SummaryService,
        rubric_service: RubricService | None = None,
    ) -> None:
        self.repository = repository
        self.ai_client = ai_client
        self.simulator_service = simulator_service
        self.summary_service = summary_service
        self.rubric_service = rubric_service

    @staticmethod
    def _tokenize_alignment_text(text: str) -> set[str]:
        """Tokenize text for lightweight semantic alignment checks."""
        stop_words = {
            "a",
            "an",
            "and",
            "as",
            "at",
            "by",
            "design",
            "for",
            "from",
            "in",
            "is",
            "like",
            "of",
            "on",
            "or",
            "service",
            "system",
            "the",
            "to",
            "with",
        }
        tokens = {t for t in re.findall(r"[a-z0-9]+", text.lower()) if len(t) >= 3}
        return {t for t in tokens if t not in stop_words}

    @classmethod
    def _is_interview_scenario_aligned(cls, scenario: Scenario, picked: InterviewQuestion) -> bool:
        """Ensure generated interview prompt/diagram still match the picked canonical question."""
        canonical_tokens = cls._tokenize_alignment_text(
            f"{picked.title} {picked.opening_prompt} {picked.domain}"
        )
        canonical_diagram_tokens = cls._tokenize_alignment_text(picked.mermaid_diagram)
        if not canonical_tokens:
            return True

        opening_tokens = cls._tokenize_alignment_text(scenario.opening_prompt)
        diagram_tokens = cls._tokenize_alignment_text(scenario.mermaid_diagram)

        # Require basic overlap in both the user-visible prompt and starting diagram.
        opening_overlap = len(canonical_tokens.intersection(opening_tokens))
        diagram_overlap = len(canonical_diagram_tokens.intersection(diagram_tokens))
        return opening_overlap >= 2 and diagram_overlap >= 2

    def start_session(
        self,
        session_type: str = "classic",
        selected_domain: str = "",
        question_intensity: str = "medium",
        interview_strictness: str = "medium",
        locale: str = "en",
    ) -> ActiveSession:
        """Create a new session and return runtime state."""
        loc = normalize_locale(locale)
        st = normalize_interview_strictness(interview_strictness)
        domain_locked = bool(selected_domain.strip())
        exclusions = self._build_scenario_exclusions(
            session_type=session_type,
            selected_domain=selected_domain,
            domain_locked=domain_locked,
        )
        # Keep retries small to cap extra latency while still catching repeat drift.
        max_retries = 2
        raw_scenario = ""
        if session_type == "interview":
            qi = QUESTION_INTENSITY_NOT_APPLICABLE
            picked = pick_random_interview_question()
            scenario: Scenario | None = None
            scenario_accepted = False
            for _ in range(max_retries + 1):
                raw_scenario = self.ai_client.generate_scenario(
                    session_type=session_type,
                    selected_domain="",
                    question_intensity=qi,
                    interview_strictness=st,
                    locale=loc,
                    interview_question=picked,
                    excluded_industries=exclusions["excluded_industries"],
                    excluded_concepts=exclusions["excluded_concepts"],
                    excluded_architecture_patterns=exclusions["excluded_architecture_patterns"],
                    excluded_opening_situations=exclusions["excluded_opening_situations"],
                    domain_industry_locked=domain_locked,
                )
                try:
                    scenario = parse_scenario(raw_scenario)
                except (ParseError, ValueError):
                    scenario = None
                    continue
                fingerprint = extract_scenario_variety_fingerprint(raw_scenario)
                has_exclusion_violations = bool(
                    find_scenario_exclusion_violations(
                        fingerprint,
                        exclusions,
                        domain_industry_locked=domain_locked,
                    )
                )
                if has_exclusion_violations:
                    continue
                if not self._is_interview_scenario_aligned(scenario, picked):
                    continue
                scenario_accepted = True
                break
            if scenario is None or not scenario_accepted:
                raw_scenario = self.ai_client.fallback_scenario_json(
                    session_type=session_type,
                    selected_domain="",
                    question_intensity=qi,
                    interview_strictness=st,
                    interview_question=picked,
                )
                scenario = parse_scenario(raw_scenario)
        else:
            qi = normalize_question_intensity(question_intensity)
            scenario = None
            scenario_accepted = False
            for _ in range(max_retries + 1):
                raw_scenario = self.ai_client.generate_scenario(
                    session_type=session_type,
                    selected_domain=selected_domain,
                    question_intensity=qi,
                    interview_strictness=st,
                    locale=loc,
                    excluded_industries=exclusions["excluded_industries"],
                    excluded_concepts=exclusions["excluded_concepts"],
                    excluded_architecture_patterns=exclusions["excluded_architecture_patterns"],
                    excluded_opening_situations=exclusions["excluded_opening_situations"],
                    domain_industry_locked=domain_locked,
                )
                try:
                    scenario = parse_scenario(raw_scenario)
                except (ParseError, ValueError):
                    scenario = None
                    continue
                fingerprint = extract_scenario_variety_fingerprint(raw_scenario)
                if not find_scenario_exclusion_violations(
                    fingerprint,
                    exclusions,
                    domain_industry_locked=domain_locked,
                ):
                    scenario_accepted = True
                    break
            if scenario is None or not scenario_accepted:
                raw_scenario = self.ai_client.fallback_scenario_json(
                    session_type=session_type,
                    selected_domain=selected_domain,
                    question_intensity=qi,
                    interview_strictness=st,
                )
                scenario = parse_scenario(raw_scenario)
        session_id = self.repository.create_session(
            session_type=scenario.session_type.value,
            domain=scenario.domain,
            scenario=raw_scenario,
            question_intensity=qi,
            interview_strictness=st,
        )
        return ActiveSession(
            session_id=session_id,
            scenario=scenario,
            current_tier=1,
            current_diagram=scenario.mermaid_diagram,
            decisions=[],
            question_intensity=qi,
            interview_strictness=st,
            locale=loc,
        )

    def process_turn(self, active_session: ActiveSession, user_answer: str) -> dict[str, Any]:
        """Process one user turn, store Q/A, and return facilitator reply."""
        is_evolution = active_session.scenario.session_type == SessionType.EVOLUTION
        scale_tier = active_session.current_tier if is_evolution else None

        raw_turn = self.ai_client.facilitate_turn(
            session_type=active_session.scenario.session_type.value,
            current_scale_tier=active_session.current_tier,
            domain=active_session.scenario.domain,
            scenario_text=active_session.scenario.opening_prompt,
            architecture_state=active_session.current_diagram,
            decision_log=str(active_session.decisions or []),
            conversation_history=active_session.history_text[-3000:],
            user_answer=user_answer,
            category=active_session.scenario.category,
            question_intensity=active_session.question_intensity,
            interview_strictness=active_session.interview_strictness,
            locale=active_session.locale,
        )
        try:
            reply, meta = parse_facilitator_turn(raw_turn)
        except ParseError:
            raw_turn = self.ai_client._fallback_facilitation(
                category=active_session.scenario.category,
                user_answer=user_answer,
                session_type=active_session.scenario.session_type.value,
                conversation_history=active_session.history_text[-3000:],
                current_scale_tier=active_session.current_tier,
                question_intensity=active_session.question_intensity,
                interview_strictness=active_session.interview_strictness,
            )
            reply, meta = parse_facilitator_turn(raw_turn)

        on_topic = bool(meta.get("on_topic", True))
        if not on_topic:
            meta["decisions_made"] = []
            meta["advance_tier"] = False
            meta["quality"] = "off_topic"

        question_id = self.repository.create_question(
            session_id=active_session.session_id,
            question=str(meta["question_asked"]),
            category=str(meta["category"]),
            scale_tier=scale_tier,
        )
        self.repository.create_response(
            question_id=question_id,
            user_answer=user_answer,
            ai_critique=reply,
            quality=str(meta["quality"]),
        )

        decisions_made = [str(item) for item in meta.get("decisions_made", []) if str(item).strip()]
        for decision in decisions_made:
            self.repository.create_decision(
                session_id=active_session.session_id,
                decision=decision,
                scale_tier=scale_tier,
            )
        if decisions_made:
            if active_session.decisions is None:
                active_session.decisions = []
            active_session.decisions.extend(decisions_made)

        if is_evolution and self.simulator_service.should_advance_tier(
            bool(meta.get("advance_tier")),
            active_session.current_tier,
        ):
            active_session.current_tier = self.simulator_service.next_tier(
                active_session.current_tier,
            )
            active_session.current_diagram = self.ai_client.update_architecture_diagram(
                current_diagram=active_session.current_diagram,
                decisions_made_this_turn="\n".join(decisions_made),
                scale_tier=active_session.current_tier,
                locale=active_session.locale,
            )

        active_session.history_text += (
            f"\nUser: {user_answer.strip()}\nTutor: {reply.strip()}\n"
        )
        return {
            "reply": reply,
            "meta": meta,
            "tier": active_session.current_tier,
            "diagram": active_session.current_diagram,
        }

    def end_session(self, active_session: ActiveSession) -> EndSessionResult:
        """Generate and persist a summary for the current session; optionally attach rubric."""
        result = self.summary_service.summarize_session(
            session_id=active_session.session_id,
            session_type=active_session.scenario.session_type.value,
            domain=active_session.scenario.domain,
            scale_reached=active_session.current_tier,
            locale=active_session.locale,
        )
        rubric = ""
        if self.rubric_service is not None:
            rubric = self.rubric_service.build_rubric(
                session_id=active_session.session_id,
                locale=active_session.locale,
            )
        return EndSessionResult(summary=result.summary, rubric=rubric)

    def _build_scenario_exclusions(
        self,
        *,
        session_type: str,
        selected_domain: str,
        domain_locked: bool,
        recent_limit: int = 5,
    ) -> dict[str, list[str]]:
        """Build exclusion lists from the recent session window."""
        rows = self.repository.list_recent_scenarios(
            limit=recent_limit,
            session_type=session_type,
            domain=selected_domain if domain_locked else None,
        )
        industries: set[str] = set()
        concepts: set[str] = set()
        patterns: set[str] = set()
        situations: set[str] = set()
        for row in rows:
            fp = extract_scenario_variety_fingerprint(str(row.get("scenario") or ""))
            if fp["industry"]:
                industries.add(fp["industry"])
            if fp["concept_category"]:
                concepts.add(fp["concept_category"])
            if fp["architecture_pattern"]:
                patterns.add(fp["architecture_pattern"])
            if fp["opening_situation"]:
                situations.add(fp["opening_situation"])

        return {
            "excluded_industries": sorted(industries) if not domain_locked else [],
            "excluded_concepts": sorted(concepts),
            "excluded_architecture_patterns": sorted(patterns),
            "excluded_opening_situations": sorted(situations),
        }

