"""OpenAI integration for scenario generation and facilitation."""

from __future__ import annotations

import json
import random
import re
from typing import Any

from openai import OpenAI

from sysdesign_forge.config import Settings
from sysdesign_forge.interview_questions import InterviewQuestion, pick_random_interview_question
from sysdesign_forge.models import (
    QUESTION_INTENSITY_NOT_APPLICABLE,
    normalize_interview_strictness,
    normalize_question_intensity,
)
from sysdesign_forge.parser import normalize_mermaid_diagram
from sysdesign_forge.prompts import (
    build_architecture_updater_prompt,
    build_discussion_facilitator_prompt,
    build_review_query_prompt,
    build_scenario_generator_prompt,
    build_session_rubric_prompt,
    build_session_summary_prompt,
)


class AIClient:
    """Wrapper for model interactions used in the learning workflows."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._client: OpenAI | None = None
        if settings.openai_api_key:
            self._client = OpenAI(api_key=settings.openai_api_key)

    def generate_scenario(
        self,
        session_type: str = "classic",
        selected_domain: str = "",
        question_intensity: str = "medium",
        interview_strictness: str = "medium",
        locale: str = "en",
        interview_question: InterviewQuestion | None = None,
        excluded_industries: list[str] | None = None,
        excluded_concepts: list[str] | None = None,
        excluded_architecture_patterns: list[str] | None = None,
        excluded_opening_situations: list[str] | None = None,
        domain_industry_locked: bool = False,
    ) -> str:
        """Generate a scenario JSON string from model or fallback."""
        qi = normalize_question_intensity(question_intensity)
        st = normalize_interview_strictness(interview_strictness)
        if session_type == "interview":
            if interview_question is None:
                interview_question = pick_random_interview_question()
            canonical = f"{interview_question.title}: {interview_question.opening_prompt}"
            if self._client is None:
                return self._fallback_scenario(
                    session_type,
                    selected_domain=selected_domain,
                    question_intensity=qi,
                    interview_strictness=st,
                    interview_question=interview_question,
                )

            prompt = build_scenario_generator_prompt(
                session_type=session_type,
                domain_pool="(not used in interview mode)",
                question_intensity=qi,
                interview_strictness=st,
                locale=locale,
                canonical_interview_question=canonical,
                excluded_industries=excluded_industries,
                excluded_concepts=excluded_concepts,
                excluded_architecture_patterns=excluded_architecture_patterns,
                excluded_opening_situations=excluded_opening_situations,
                domain_industry_locked=domain_industry_locked,
            )
            try:
                return self._responses_text(prompt)
            except Exception:
                return self._fallback_scenario(
                    session_type,
                    selected_domain=selected_domain,
                    question_intensity=qi,
                    interview_strictness=st,
                    interview_question=interview_question,
                )

        if self._client is None:
            return self._fallback_scenario(
                session_type,
                selected_domain=selected_domain,
                question_intensity=qi,
                interview_strictness=st,
            )

        domain_pool = selected_domain or "social media, payments, rideshare, ecommerce, messaging"
        prompt = build_scenario_generator_prompt(
            session_type=session_type,
            domain_pool=domain_pool,
            question_intensity=qi,
            interview_strictness=st,
            locale=locale,
            excluded_industries=excluded_industries,
            excluded_concepts=excluded_concepts,
            excluded_architecture_patterns=excluded_architecture_patterns,
            excluded_opening_situations=excluded_opening_situations,
            domain_industry_locked=domain_industry_locked,
        )
        try:
            return self._responses_text(prompt)
        except Exception:
            return self._fallback_scenario(
                session_type,
                selected_domain=selected_domain,
                question_intensity=qi,
                interview_strictness=st,
            )

    def fallback_scenario_json(
        self,
        session_type: str = "classic",
        selected_domain: str = "",
        question_intensity: str = "medium",
        interview_strictness: str = "medium",
        interview_question: InterviewQuestion | None = None,
    ) -> str:
        """Return deterministic scenario JSON (same shape as generate_scenario offline fallback)."""
        qi = normalize_question_intensity(question_intensity)
        st = normalize_interview_strictness(interview_strictness)
        return self._fallback_scenario(
            session_type,
            selected_domain=selected_domain,
            question_intensity=qi,
            interview_strictness=st,
            interview_question=interview_question,
        )

    def facilitate_turn(
        self,
        session_type: str,
        current_scale_tier: int,
        domain: str,
        scenario_text: str,
        architecture_state: str,
        decision_log: str,
        conversation_history: str,
        user_answer: str,
        category: str,
        question_intensity: str = "medium",
        interview_strictness: str = "medium",
        locale: str = "en",
    ) -> str:
        """Generate facilitator critique JSON string from model or fallback."""
        if self._client is None:
            return self._fallback_facilitation(
                category=category,
                user_answer=user_answer,
                session_type=session_type,
                conversation_history=conversation_history,
                current_scale_tier=current_scale_tier,
                question_intensity=question_intensity,
                interview_strictness=interview_strictness,
            )

        prompt = build_discussion_facilitator_prompt(
            session_type=session_type,
            current_scale_tier=current_scale_tier,
            domain=domain,
            scenario=scenario_text,
            architecture_state=architecture_state,
            decision_log=decision_log,
            conversation_history=conversation_history,
            user_answer=user_answer,
            question_intensity=question_intensity,
            interview_strictness=interview_strictness,
            locale=locale,
        )
        try:
            return self._responses_text(prompt)
        except Exception:
            return self._fallback_facilitation(
                category=category,
                user_answer=user_answer,
                session_type=session_type,
                conversation_history=conversation_history,
                current_scale_tier=current_scale_tier,
                question_intensity=question_intensity,
                interview_strictness=interview_strictness,
            )

    def update_architecture_diagram(
        self,
        current_diagram: str,
        decisions_made_this_turn: str,
        scale_tier: int,
        locale: str = "en",
    ) -> str:
        """Return updated architecture diagram after tier progression decisions."""
        if self._client is None:
            return self._fallback_diagram_update(current_diagram, decisions_made_this_turn)

        prompt = build_architecture_updater_prompt(
            current_diagram=current_diagram,
            decisions_made_this_turn=decisions_made_this_turn,
            scale_tier=scale_tier,
            locale=locale,
        )
        try:
            updated = self._responses_text(prompt)
            candidate = updated.strip() or current_diagram
            return self._coerce_to_mermaid(candidate)
        except Exception:
            return self._fallback_diagram_update(current_diagram, decisions_made_this_turn)

    def summarize_session(
        self,
        session_type: str,
        domain: str,
        scale_reached: int,
        decisions_log: str,
        questions_and_responses: str,
        concepts_encountered: str,
        locale: str = "en",
    ) -> str:
        """Return a summary string for completed sessions."""
        if self._client is None:
            return self._fallback_summary(
                session_type=session_type,
                domain=domain,
                scale_reached=scale_reached,
            )

        prompt = build_session_summary_prompt(
            session_type=session_type,
            domain=domain,
            scale_reached=scale_reached,
            decisions_log=decisions_log,
            questions_and_responses=questions_and_responses,
            concepts_encountered=concepts_encountered,
            locale=locale,
        )
        try:
            raw = self._responses_text(prompt)
            return self._format_session_summary_output(
                raw,
                session_type=session_type,
                domain=domain,
                scale_reached=scale_reached,
            )
        except Exception:
            return self._fallback_summary(
                session_type=session_type,
                domain=domain,
                scale_reached=scale_reached,
            )

    def score_session_rubric(
        self,
        session_type: str,
        domain: str,
        scale_reached: int,
        decisions_log: str,
        questions_and_responses: str,
        locale: str = "en",
    ) -> str:
        """Return a Markdown rubric for a completed session."""
        if self._client is None:
            return self._fallback_rubric(
                session_type=session_type,
                domain=domain,
                scale_reached=scale_reached,
                questions_and_responses=questions_and_responses,
            )

        prompt = build_session_rubric_prompt(
            session_type=session_type,
            domain=domain,
            scale_reached=scale_reached,
            decisions_log=decisions_log,
            questions_and_responses=questions_and_responses,
            locale=locale,
        )
        try:
            return self._responses_text(prompt)
        except Exception:
            return self._fallback_rubric(
                session_type=session_type,
                domain=domain,
                scale_reached=scale_reached,
                questions_and_responses=questions_and_responses,
            )

    @staticmethod
    def _fallback_rubric(
        session_type: str,
        domain: str,
        scale_reached: int,
        questions_and_responses: str,
    ) -> str:
        """Deterministic stub rubric when the model is unavailable."""
        rows: list[Any] = []
        try:
            parsed = json.loads(questions_and_responses)
            if isinstance(parsed, list):
                rows = parsed
        except (json.JSONDecodeError, TypeError):
            rows = []

        by_cat: dict[str, dict[str, int]] = {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            cat = str(row.get("category") or "unknown")
            qual = str(row.get("quality") or "").lower()
            if cat not in by_cat:
                by_cat[cat] = {"strong": 0, "partial": 0, "weak": 0}
            if qual in by_cat[cat]:
                by_cat[cat][qual] += 1

        lines = [
            "### Requirements and scope",
            "- **Partial** — Rubric unavailable offline; complete session for full scoring.",
            "",
            "### Data and APIs",
        ]
        if not by_cat:
            lines.append("- **Missing** — No stored turns to score (JSON parse failed or empty).")
        else:
            for cat, counts in sorted(by_cat.items()):
                total = counts["strong"] + counts["partial"] + counts["weak"]
                weak = counts["weak"]
                if total >= 1 and weak / total >= 0.5:
                    status = "**Partial**"
                elif counts["strong"] >= counts["weak"]:
                    status = "**Covered**"
                else:
                    status = "**Partial**"
                lines.append(
                    f"- {status} — category `{cat}`: "
                    f"strong={counts['strong']}, partial={counts['partial']}, weak={counts['weak']}"
                )
        lines.extend(
            [
                "",
                "### Scale and performance",
                f"- **Partial** — session_type `{session_type}`, domain `{domain}`, tier/scale `{scale_reached}`.",
                "",
                "### Consistency and correctness",
                "- **Partial** — See facilitator critiques in session history.",
                "",
                "### Reliability and operations",
                "- **Partial** — Offline stub; use API for full rubric.",
                "",
                "### Security, privacy, and cost (brief)",
                "- **Partial** — Not scored offline.",
            ]
        )
        if session_type == "incident":
            lines.extend(
                [
                    "",
                    "### Incident response",
                    "- **Partial** — Confirm timeline and blast radius in a full run.",
                ]
            )
        return "\n".join(lines)

    def answer_review_query(self, user_question: str, relevant_rows: str, locale: str = "en") -> str:
        """Return review assistant answer grounded in historical rows."""
        if self._client is None:
            return self._fallback_review_answer(user_question=user_question, relevant_rows=relevant_rows)

        prompt = build_review_query_prompt(
            user_question=user_question,
            historical_rows=relevant_rows,
            concepts_seen="[]",
            locale=locale,
        )
        try:
            return self._responses_text(prompt)
        except Exception:
            return self._fallback_review_answer(user_question=user_question, relevant_rows=relevant_rows)

    def _responses_text(self, prompt: str) -> str:
        """Call OpenAI Responses API and return text output."""
        assert self._client is not None
        response = self._client.responses.create(
            model=self.settings.openai_model,
            input=prompt,
            temperature=self.settings.temperature,
            timeout=self.settings.request_timeout_seconds,
        )
        return response.output_text.strip()

    @staticmethod
    def _fallback_scenario(
        session_type: str,
        selected_domain: str = "",
        question_intensity: str = "medium",
        interview_strictness: str = "medium",
        interview_question: InterviewQuestion | None = None,
    ) -> str:
        """Deterministic local scenario for development without API key (English only)."""
        qi = normalize_question_intensity(question_intensity)
        st = normalize_interview_strictness(interview_strictness)
        strictness_suffix = {
            "low": " Take your time; walk through your reasoning at a comfortable pace.",
            "medium": "",
            "high": " Stakeholders expect a concrete, defensible first step in this session.",
        }.get(st, "")

        if session_type == "interview":
            iq = interview_question or pick_random_interview_question()
            opening = f"{iq.opening_prompt}{strictness_suffix}"
            payload: dict[str, Any] = {
                "domain": iq.domain,
                "company": iq.title,
                "backstory": iq.backstory,
                "session_type": "interview",
                "category": iq.category,
                "initial_architecture_text": iq.initial_architecture_text,
                "mermaid_diagram": AIClient._coerce_to_mermaid(iq.mermaid_diagram),
                "opening_prompt": opening,
                "scale_events": [],
                "classic_decision_points": [
                    "requirements and constraints",
                    "APIs and data model",
                    "scaling and reliability",
                ],
                "incident_root_cause": "",
                "incident_red_herring": "",
                "query_context": "",
            }
            return json.dumps(payload)

        scenario_pool = [
            ("PulseFeed", "social media", "A fast-growing short-post platform for campus communities."),
            ("CartSprint", "ecommerce", "A flash-sale marketplace with highly bursty traffic spikes."),
            ("RideLoop", "rideshare", "A city rides app expanding into suburban commuter markets."),
            ("PayMesh", "payments", "A wallet and payouts platform onboarding regional merchants."),
            ("SignalNest", "messaging", "A group messaging app adding realtime collaboration features."),
        ]
        preferred_domain = selected_domain.strip().lower()
        filtered = [item for item in scenario_pool if item[1] == preferred_domain]
        company, domain, backstory = random.choice(filtered or scenario_pool)
        scale_events: list[dict[str, Any]] = []
        opening_prompt = (
            f"Design a feed system for {company}. Start with requirements and your first API design choice."
        )
        category = "classic_design"
        incident_root_cause = ""
        incident_red_herring = ""
        query_context = ""
        initial_architecture_text = (
            "Single web app with one PostgreSQL instance handling users, posts, and feeds."
        )

        if qi == "low":
            backstory = (
                f"Early-stage product with regional traction and modest traffic—not web-scale yet. {backstory}"
            )
        elif qi == "high":
            backstory = f"Rapid growth and operational pressure. {backstory}"

        if session_type == "evolution":
            category = "scaling"
            opening_prompt = (
                f"{company} just hit 1k users and p95 feed latency is rising. "
                "What is your first scaling move?"
            )
            if qi == "low":
                scale_events = [
                    {"tier": 1, "users": 1000, "breaks": "single DB read saturation"},
                    {"tier": 2, "users": 10000, "breaks": "read path contention under load"},
                    {"tier": 3, "users": 100000, "breaks": "feed fan-out write amplification"},
                    {"tier": 4, "users": 1000000, "breaks": "hot partition and cache churn"},
                ]
            else:
                scale_events = [
                    {"tier": 1, "users": 1000, "breaks": "single DB read saturation"},
                    {"tier": 2, "users": 100000, "breaks": "feed fan-out write amplification"},
                    {"tier": 3, "users": 1000000, "breaks": "hot partition and cache churn"},
                    {"tier": 4, "users": 10000000, "breaks": "cross-region consistency and failover"},
                ]
            if qi == "low":
                opening_prompt = (
                    f"{company} hit 1k daily active users; p95 feed latency is rising. "
                    "What is the first place you would look before changing architecture?"
                )
        elif session_type == "incident":
            category = "reliability"
            opening_prompt = (
                "Incident: P99 feed latency jumped from 220ms to 4s after deployment. "
                "What is your first diagnostic step?"
            )
            incident_root_cause = "Connection pool exhaustion due to synchronous downstream calls."
            incident_red_herring = "CDN cache miss rate increased by 4%."
            if qi == "low":
                opening_prompt = (
                    "Latency regressed after the last deploy. What is the first check you would run?"
                )
        elif session_type == "query_review":
            category = "performance"
            opening_prompt = (
                "Review this slow query path and identify the first optimization you would make."
            )
            query_context = (
                "Query scans posts table for home feed using ORDER BY created_at "
                "without composite index on (user_id, created_at)."
            )
            if qi == "low":
                query_context = (
                    "Home feed query filters by user_id and orders by created_at; planner may table-scan."
                )

        if session_type == "classic":
            if qi == "low":
                opening_prompt = (
                    f"For {company} at modest scale (tens of thousands of active users, not millions), "
                    "what is the first technical decision you would make for the core read path?"
                )
                initial_architecture_text = (
                    "A monolith and one PostgreSQL database—minimal moving parts while the team proves product-market fit."
                )
            elif qi == "high":
                opening_prompt = (
                    f"Design a feed for {company} for large scale: millions of DAU, tight latency goals, "
                    "and high availability. Where do you start?"
                )

        intensity_prefix = {
            "low": "Scope: modest traffic and a small team—do not assume web-scale unless you justify it. ",
            "medium": "",
            "high": "Scope: aggressive growth and demanding SLOs—think through tradeoffs explicitly. ",
        }.get(qi, "")
        opening_prompt = f"{intensity_prefix}{opening_prompt}{strictness_suffix}"

        payload: dict[str, Any] = {
            "domain": domain,
            "company": company,
            "backstory": backstory,
            "session_type": session_type,
            "category": category,
            "initial_architecture_text": initial_architecture_text,
            "mermaid_diagram": (
                "graph LR\n"
                "    Users --> [WebApp]\n"
                "    [WebApp] --> [[PostgreSQL]]\n"
                "    [WebApp] --> (BlobStorage)"
            ),
            "opening_prompt": opening_prompt,
            "scale_events": scale_events,
            "classic_decision_points": [
                "feed fan-out strategy",
                "storage schema",
                "read latency targets",
            ],
            "incident_root_cause": incident_root_cause,
            "incident_red_herring": incident_red_herring,
            "query_context": query_context,
        }
        return json.dumps(payload)

    @staticmethod
    def _fallback_answer_is_off_topic(user_answer: str) -> bool:
        """Conservative heuristic: no alphanumeric content means not a design answer."""
        s = user_answer.strip()
        if not s:
            return False
        return not any(c.isalnum() for c in s)

    @staticmethod
    def _fallback_answer_is_clarification(user_answer: str) -> bool:
        """Heuristic for clarification turns that should not add a new probe."""
        s = user_answer.strip().lower()
        if not s or "?" not in s:
            return False
        cues = (
            "what do you mean",
            "clarify",
            "can you explain",
            "which part",
            "do you mean",
            "should i assume",
            "are we assuming",
            "what are the requirements",
            "what's the requirement",
        )
        return any(cue in s for cue in cues)

    def _fallback_facilitation(
        self,
        category: str,
        user_answer: str,
        session_type: str,
        conversation_history: str,
        current_scale_tier: int,
        question_intensity: str = "medium",
        interview_strictness: str = "medium",
    ) -> str:
        """Heuristic facilitation response when model access is unavailable."""
        question_intensity = normalize_question_intensity(question_intensity)
        interview_strictness = normalize_interview_strictness(interview_strictness)
        if self._fallback_answer_is_off_topic(user_answer):
            question_asked = (
                "What is your first concrete architecture decision for this scenario?"
                if session_type in {"classic", "evolution", "interview"}
                else (
                    "What is the first signal you would check to narrow down the cause?"
                    if session_type == "incident"
                    else "What is the first change you would try to validate for this query?"
                )
            )
            reply = (
                "That response does not look like a design answer. "
                "Please stay on topic for this exercise.\n\n"
                f"{question_asked}"
            )
            payload = {
                "reply": reply,
                "meta": {
                    "question_asked": question_asked,
                    "category": category or "classic_design",
                    "quality": "off_topic",
                    "concepts_mentioned": [],
                    "best_practices": [],
                    "decisions_made": [],
                    "advance_tier": False,
                    "on_topic": False,
                },
            }
            return json.dumps(payload)

        answer_text = user_answer.lower()
        is_clarification = self._fallback_answer_is_clarification(user_answer)
        turn_count = conversation_history.count("\nUser:")
        scaled_keywords = ("cache", "replica", "queue", "shard", "cdn", "load balancer")
        can_advance = session_type == "evolution" and any(
            keyword in answer_text for keyword in scaled_keywords
        )
        has_targets = any(token in answer_text for token in ("qps", "latency", "p95", "rps"))
        has_cache = "cache" in answer_text or "redis" in answer_text
        has_shard = "shard" in answer_text
        has_replica = "replica" in answer_text
        has_queue = "queue" in answer_text or "kafka" in answer_text
        has_metrics = any(token in answer_text for token in ("p99", "error", "cpu", "db", "pool"))
        has_index = "index" in answer_text
        has_explain = "explain" in answer_text

        right_points: list[str] = []
        missing_points: list[str] = []
        consider_points: list[str] = []

        if has_targets:
            right_points.append("You grounded the design in measurable targets.")
        if has_cache:
            right_points.append("You identified caching as a scaling lever.")
        if has_shard:
            right_points.append("You considered partitioning strategy.")
        if has_replica:
            right_points.append("You considered read scaling via replicas.")
        if has_queue:
            right_points.append("You considered async buffering for load smoothing.")
        if not right_points and user_answer.strip():
            right_points.append("You proposed an actionable first direction.")
        if not user_answer.strip():
            right_points.append("You acknowledged the problem context.")

        if session_type in {"classic", "evolution", "interview"}:
            if not has_targets:
                missing_points.append("You have not specified QPS and latency objectives.")
            if has_cache and "invalidation" not in answer_text:
                missing_points.append("Cache invalidation and TTL policy are not defined.")
            if has_shard and "hot" not in answer_text:
                missing_points.append("You did not address hot partition risk.")
            if has_replica and "consisten" not in answer_text:
                missing_points.append("Replica lag and consistency expectations are unclear.")
            if not missing_points:
                missing_points.append("Tradeoffs were implied but not made explicit.")
            if has_cache:
                consider_points.append("Plan cache-failure behavior and graceful degradation.")
            elif has_shard:
                consider_points.append("Define shard key migration and rebalancing strategy.")
            elif has_queue:
                consider_points.append("Specify ordering and idempotency boundaries.")
            else:
                consider_points.append("Sequence decisions: targets, data model, then scaling tactics.")
            if session_type == "evolution":
                consider_points[0] = (
                    f"{consider_points[0]} Current tier focus: {current_scale_tier}."
                )

            if not has_targets and turn_count == 0:
                question_asked = "What QPS and P95 read latency target are you designing for?"
            elif has_cache and "ttl" not in answer_text:
                question_asked = "What TTL and invalidation strategy would you apply for this cache?"
            elif has_shard:
                question_asked = "How will you prevent hot partitions and rebalance shards safely?"
            elif has_replica:
                question_asked = "What replica lag can your read path tolerate before user impact?"
            else:
                question_asked = "Which single bottleneck do you expect first, and how will you measure it?"

        elif session_type == "incident":
            if not has_metrics:
                missing_points.append("The triage plan lacks concrete telemetry checks.")
            if "rollback" not in answer_text and "mitigat" not in answer_text:
                missing_points.append("Immediate mitigation/rollback path is not stated.")
            if not missing_points:
                missing_points.append("Dependency isolation sequence needs more specificity.")
            consider_points.append("Use correlated timeline analysis across deploys, errors, and saturation.")
            question_asked = (
                "What is your first mitigation if connection pool saturation keeps climbing?"
                if "pool" in answer_text
                else "Which three metrics will confirm whether this is app, DB, or dependency bound?"
            )
        else:  # query_review
            if not has_index:
                missing_points.append("Index strategy is missing.")
            if not has_explain:
                missing_points.append("You have not defined how you will validate execution plan improvement.")
            if not missing_points:
                missing_points.append("Expected selectivity and write amplification tradeoff is not quantified.")
            consider_points.append("Validate with EXPLAIN ANALYZE and realistic cardinality.")
            question_asked = (
                "How will you confirm the index is used under production-like cardinality?"
                if has_index
                else "What composite index would you add first for this access pattern?"
            )

        if session_type == "incident":
            pass

        missing = missing_points[0]
        if interview_strictness == "low":
            missing = f"One area to explore: {missing}"
        elif interview_strictness == "high":
            missing = f"Before moving on, tighten this: {missing}"

        if (
            question_intensity != QUESTION_INTENSITY_NOT_APPLICABLE
            and question_intensity == "high"
            and not is_clarification
        ):
            if session_type in {"classic", "evolution", "interview"}:
                question_asked = (
                    "Given your approach, what is the first component you expect to saturate under growth?"
                )
            elif session_type == "incident":
                question_asked = (
                    "What single measurement would most change your current incident hypothesis?"
                )
            else:
                question_asked = (
                    "How would you prove this plan using EXPLAIN ANALYZE under production-like cardinality?"
                )
        elif (
            question_intensity != QUESTION_INTENSITY_NOT_APPLICABLE
            and question_intensity == "low"
            and not is_clarification
        ):
            consider_points[0] = consider_points[0].split(".")[0] + "."

        if is_clarification:
            reply = (
                "Good clarification. Assume realistic production constraints and make your best explicit assumptions. "
                "If anything critical is missing, state it before proposing changes.\n\n"
                f"{question_asked}"
            )
        else:
            reply = (
                f"{right_points[0]} "
                f"{missing} "
                f"{consider_points[0]}\n\n"
                f"{question_asked}"
            )

        payload = {
            "reply": reply,
            "meta": {
                "question_asked": question_asked,
                "category": category or "classic_design",
                "quality": "partial" if user_answer.strip() else "weak",
                "concepts_mentioned": [self._infer_concept_name(answer_text, session_type)],
                "best_practices": [],
                "decisions_made": [user_answer.strip()] if user_answer.strip() else [],
                "advance_tier": can_advance,
                "on_topic": True,
            },
        }
        return json.dumps(payload)

    @staticmethod
    def _infer_concept_name(answer_text: str, session_type: str) -> str:
        """Infer one concept label from a user answer."""
        if "cache" in answer_text or "redis" in answer_text:
            return "cache invalidation"
        if "shard" in answer_text:
            return "partitioning strategy"
        if "replica" in answer_text:
            return "read consistency"
        if "queue" in answer_text or "kafka" in answer_text:
            return "backpressure"
        if session_type == "incident":
            return "incident triage"
        if session_type == "query_review":
            return "query optimization"
        return "capacity planning"

    @staticmethod
    def _fallback_diagram_update(current_diagram: str, decisions_made_this_turn: str) -> str:
        """Simple deterministic diagram update for local development."""
        decision = decisions_made_this_turn.lower()
        additions: list[str] = []
        if "cache" in decision:
            additions.append("[Redis Cache]")
        if "queue" in decision:
            additions.append("[Message Queue]")
        if "load balancer" in decision:
            additions.append("[Load Balancer]")
        if "replica" in decision:
            additions.append("[Read Replica]")

        if not additions:
            return current_diagram

        lines = [line.rstrip() for line in current_diagram.splitlines() if line.strip()]
        if not lines:
            lines = ["graph LR", "    users[Users] --> app[App]", "    app --> db[[Database]]"]
        if lines[0].strip() != "graph LR":
            lines.insert(0, "graph LR")
        base = "app[App]"
        for item in additions:
            label = item.strip("[]").strip() or "Node"
            slug = "".join(ch.lower() if ch.isalnum() else "_" for ch in label).strip("_") or "node"
            lines.append(f"    {base} --> {slug}[{label}]")
        return normalize_mermaid_diagram("\n".join(lines))

    @staticmethod
    def _coerce_to_mermaid(diagram: str) -> str:
        """Best-effort conversion of legacy ASCII diagrams to Mermaid graph LR."""
        text = (diagram or "").strip()
        if not text:
            return normalize_mermaid_diagram(
                "graph LR\n    users[Users] --> app[App]\n    app --> db[[Database]]"
            )
        if text.startswith("graph LR"):
            return normalize_mermaid_diagram(text)
        lines = ["graph LR"]
        for raw in text.splitlines():
            line = raw.strip()
            if not line:
                continue
            line = line.replace("\\->", "-->")
            line = re.sub(r"(?<!\-)->", "-->", line)
            if "-->" not in line:
                continue
            parts = [p.strip() for p in line.split("-->")]
            norm_parts: list[str] = []
            for part in parts:
                if part.startswith("[[") and part.endswith("]]"):
                    label = part[2:-2].strip() or "Database"
                    node_id = "".join(ch.lower() if ch.isalnum() else "_" for ch in label).strip("_") or "db"
                    norm_parts.append(f"{node_id}[[{label}]]")
                elif part.startswith("[") and part.endswith("]"):
                    label = part[1:-1].strip() or "Service"
                    node_id = "".join(ch.lower() if ch.isalnum() else "_" for ch in label).strip("_") or "svc"
                    norm_parts.append(f"{node_id}[{label}]")
                elif part.startswith("((") and part.endswith("))"):
                    label = part[2:-2].strip() or "Queue"
                    node_id = "".join(ch.lower() if ch.isalnum() else "_" for ch in label).strip("_") or "queue"
                    norm_parts.append(f"{node_id}(({label}))")
                elif part.startswith("(") and part.endswith(")"):
                    label = part[1:-1].strip() or "External"
                    node_id = "".join(ch.lower() if ch.isalnum() else "_" for ch in label).strip("_") or "ext"
                    norm_parts.append(f"{node_id}({label})")
                elif " " in part:
                    node_id = "".join(ch.lower() if ch.isalnum() else "_" for ch in part).strip("_") or "node"
                    norm_parts.append(f"{node_id}[{part}]")
                else:
                    norm_parts.append(part)
            lines.append(f"    {' --> '.join(norm_parts)}")
        merged = "\n".join(lines) if len(lines) > 1 else "graph LR\n    users[Users] --> app[App]"
        return normalize_mermaid_diagram(merged)

    @staticmethod
    def _strip_json_fenced_block(text: str) -> str:
        """Remove optional ``` or ```json fences from model output."""
        t = text.strip()
        if not t.startswith("```"):
            return t
        lines = t.split("\n")
        if not lines:
            return t
        lines = lines[1:]
        while lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        return "\n".join(lines).strip()

    @staticmethod
    def _format_session_summary_output(
        raw: str,
        *,
        session_type: str,
        domain: str,
        scale_reached: int,
    ) -> str:
        """Convert model JSON summary to readable Markdown, or deterministic fallback."""
        text = AIClient._strip_json_fenced_block(raw or "")
        if not text:
            return AIClient._fallback_summary(session_type, domain, scale_reached)
        try:
            parsed = json.loads(text)
        except (json.JSONDecodeError, TypeError):
            return AIClient._fallback_summary(session_type, domain, scale_reached)
        if not isinstance(parsed, dict):
            return AIClient._fallback_summary(session_type, domain, scale_reached)
        summary = parsed.get("summary")
        if not isinstance(summary, str) or not summary.strip():
            return AIClient._fallback_summary(session_type, domain, scale_reached)

        lines: list[str] = [summary.strip()]

        decisions = parsed.get("decisions")
        if isinstance(decisions, list) and decisions:
            lines.append("")
            lines.append("### Decisions")
            for item in decisions:
                if isinstance(item, dict):
                    dec = str(item.get("decision") or "").strip()
                    trade = str(item.get("tradeoffs") or "").strip()
                    if dec:
                        lines.append(f"- **{dec}**")
                        if trade:
                            lines.append(f"  - {trade}")
                elif isinstance(item, str) and item.strip():
                    lines.append(f"- {item.strip()}")

        scores = parsed.get("category_scores")
        if isinstance(scores, dict) and scores:
            lines.append("")
            lines.append("### Category scores")
            for key, val in scores.items():
                lines.append(f"- `{key}`: {val}")

        concepts = parsed.get("concepts_encountered")
        if isinstance(concepts, list) and concepts:
            lines.append("")
            lines.append("### Concepts encountered")
            for c in concepts:
                if isinstance(c, str) and c.strip():
                    lines.append(f"- {c.strip()}")

        practices = parsed.get("best_practices")
        if isinstance(practices, list) and practices:
            lines.append("")
            lines.append("### Best practices noted")
            for p in practices:
                if isinstance(p, str) and p.strip():
                    lines.append(f"- {p.strip()}")

        focus = parsed.get("recommended_focus")
        if isinstance(focus, list) and focus:
            lines.append("")
            lines.append("### Recommended focus")
            for line in focus:
                if isinstance(line, str) and line.strip():
                    lines.append(f"- {line.strip()}")

        return "\n".join(lines)

    @staticmethod
    def _fallback_summary(session_type: str, domain: str, scale_reached: int) -> str:
        """Deterministic summary used when model access is unavailable."""
        return (
            f"Session summary ({session_type}) for {domain}: "
            f"you progressed through the exercise with scale tier {scale_reached}. "
            "Strengths: clear problem framing. "
            "Focus next on explicit tradeoff articulation and measurable targets."
        )

    @staticmethod
    def _fallback_review_answer(user_question: str, relevant_rows: str) -> str:
        """Deterministic review answer used without model access."""
        row_count_hint = 0 if relevant_rows.strip() in {"[]", ""} else 1
        return (
            f"Review answer to: '{user_question}'. "
            f"I found historical matches ({row_count_hint}+). "
            "Your prior sessions emphasize defining measurable targets and naming tradeoffs explicitly."
        )

