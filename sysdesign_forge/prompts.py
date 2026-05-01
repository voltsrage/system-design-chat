"""Prompt templates and render helpers for SysDesign Forge."""

from __future__ import annotations

from textwrap import dedent

from sysdesign_forge.models import QUESTION_INTENSITY_NOT_APPLICABLE


def _locale_block_zh_tw() -> str:
    """Append to prompts when UI locale is Traditional Chinese (Taiwan)."""
    return dedent(
        """
        ## Language
        All natural-language string values in the JSON output (for example company, backstory,
        initial_architecture_text, opening_prompt, incident_red_herring, query_context, and similar fields)
        must be written in Traditional Chinese (Taiwan). Use Traditional Chinese characters, not Simplified.
        JSON keys and structure stay exactly as specified. Mermaid diagram labels may use English technical labels.
        """
    ).strip()


def _append_locale(body: str, locale: str) -> str:
    if locale == "zh_TW":
        return f"{body}\n\n{_locale_block_zh_tw()}"
    return body


def _format_exclusion_list(values: list[str] | None) -> str:
    """Render one exclusion list for the prompt; empty means no entries."""
    if not values:
        return "none"
    cleaned = [v.strip() for v in values if str(v).strip()]
    return ", ".join(cleaned) if cleaned else "none"


def _scenario_variety_exclusion_block(
    *,
    excluded_industries: list[str] | None,
    excluded_concepts: list[str] | None,
    excluded_architecture_patterns: list[str] | None,
    excluded_opening_situations: list[str] | None,
    domain_industry_locked: bool,
) -> str:
    """Build the consecutive-variety exclusion section; empty when nothing to enforce."""
    def _has_values(vals: list[str] | None) -> bool:
        return bool(vals and any(str(v).strip() for v in vals))

    has_exclusions = (
        _has_values(excluded_industries)
        or _has_values(excluded_concepts)
        or _has_values(excluded_architecture_patterns)
        or _has_values(excluded_opening_situations)
    )
    if not has_exclusions and not domain_industry_locked:
        return ""

    lock_line = ""
    if domain_industry_locked:
        lock_line = (
            "domain_industry_locked: true — the user selected a domain; "
            "align `domain` and `industry` with that choice. Do not vary industry for diversity; "
            "apply exclusions only to the other attributes below.\n"
        )

    # Deterministic guardrails replace relying on prose `previous_scenario` alone for variety.
    return dedent(
        f"""
        ## Variety exclusions (structured)
        # App-supplied anti-repeat lists; "none" means no constraint on that axis.
        {lock_line}excluded_industries: {_format_exclusion_list(excluded_industries)}
        excluded_concepts: {_format_exclusion_list(excluded_concepts)}
        excluded_architecture_patterns: {_format_exclusion_list(excluded_architecture_patterns)}
        excluded_opening_situations: {_format_exclusion_list(excluded_opening_situations)}

        Include these keys in the JSON output (short snake_case token values) so the app can verify variety:
        industry, concept_category, architecture_pattern, opening_situation.

        Before returning JSON, check each of those fields against the exclusion lists above (skip industry
        checks when domain_industry_locked is true). If any listed attribute matches an excluded value,
        regenerate that attribute (and dependent text) until it does not match — then return JSON.
        """
    ).strip()


def build_scenario_generator_prompt(
    session_type: str,
    domain_pool: str,
    question_intensity: str,
    interview_strictness: str,
    locale: str = "en",
    canonical_interview_question: str | None = None,
    previous_scenario_summary: str | None = None,
    excluded_industries: list[str] | None = None,
    excluded_concepts: list[str] | None = None,
    excluded_architecture_patterns: list[str] | None = None,
    excluded_opening_situations: list[str] | None = None,
    domain_industry_locked: bool = False,
) -> str:
    """Render the scenario generator prompt."""
    variety_block = _scenario_variety_exclusion_block(
        excluded_industries=excluded_industries,
        excluded_concepts=excluded_concepts,
        excluded_architecture_patterns=excluded_architecture_patterns,
        excluded_opening_situations=excluded_opening_situations,
        domain_industry_locked=domain_industry_locked,
    )
    variety_block_render = f"\n\n{variety_block}" if variety_block else ""

    if session_type == "interview" and canonical_interview_question:
        body = dedent(
            f"""
            ## Role
            You are a senior staff engineer with 15 years of distributed systems experience.

            ## Output Format
            Return ONLY a valid JSON object. No markdown. No preamble. No explanation outside the JSON.

            ## Goal — interview mode (canonical question)
            This is a standard system design interview exercise. The candidate must design the
            system described below. Do not substitute a different design topic. You may invent a
            plausible company name, domain string, backstory, and starting architecture that fit the
            canonical question — but the opening_prompt must still ask them to design that system.

            question_intensity is not applicable for this session type: do not scale scope up or
            down based on low/medium/high bands. Use a realistic, interview-typical framing for the
            problem (similar to common FAANG system design prompts).

            interview_strictness still controls narrative pressure only (tone, stakes, timebox
            in the story) — not which system to design.

            ## Context / Input
            session_type: {session_type}
            canonical_interview_question: {canonical_interview_question}
            question_intensity: {question_intensity} (ignored except for bookkeeping — do not vary scope)
            interview_strictness: {interview_strictness}
            previous_scenario: {previous_scenario_summary or "none — first session or no prior scenario available"}{variety_block_render}

            ## Axis — interview_strictness (narrative framing only)

            - low:
                - Framing: learning-oriented, no time pressure, no crisis.
                - Archetype: onboarding or internal review. The candidate is a new team member or
                  the team is doing a routine design review.
                - Tone: collaborative, exploratory. Stakeholders are patient and supportive.
                - No manufactured urgency. Avoid words like "urgent", "outage", or "deadline".

            - medium:
                - Framing: standard interview or sprint planning context.
                - Archetype: a real project kicking off, or a design review before a scheduled
                  launch in a normal timeframe (weeks, not hours).
                - Tone: professional and neutral. Stakeholders are engaged but not under duress.
                - One concrete real-world constraint mentioned (budget, team size, or existing
                  tech stack lock-in).

            - high:
                - Framing: high-stakes pressure. Pick exactly one archetype from this list and name
                  it explicitly in the backstory:
                    (a) Live incident — a production system is degraded or at outage risk right now.
                    (b) Executive review — a C-level decision is being made in the next 24 hours.
                    (c) Hard external deadline — regulatory, contractual, or launch deadline
                        that cannot slip.
                - Tone: tense. Stakeholders have named concerns or competing priorities.
                - Include one specific named pressure detail (e.g. "the SLA penalty kicks in at
                  4 hours", "the board presentation is tomorrow morning", "GDPR enforcement date
                  is in 48 hours").

            ## Diagram Style — Mermaid
            The architecture diagram must be a valid Mermaid graph. Follow these conventions exactly.

            ### Diagram type
            Always use graph LR. Never use flowchart, sequenceDiagram, or any other Mermaid type.

            ### Node notation
                api[API]                      — internal service or application server
                db[[PostgreSQL]]              — persistent database (relational or non-relational)
                cache[(Redis)]                — cache or in-memory store
                queue((Kafka))                — message queue or event bus
                ext(Stripe)                   — third-party or external dependency
            Every node must include a Mermaid node id before the shape/text.

            ### Edge notation
                A --> B               — data flows from A to B
                A -- label --> B      — labelled flow, use only when relationship is ambiguous
                                        keep labels to 1-3 words maximum

            ### Constraints
            - Maximum 12 nodes. Consolidate related services if needed and note in
              initial_architecture_text.
            - Depict ONLY what is described in initial_architecture_text. No target architecture.
              No implied improvements.
            - No title or text outside the graph block.
            - No subgraph unless depicting a clearly distinct external boundary. At most one.
            - No styling directives (classDef, style, linkStyle). Plain graph only.

            ### Size calibration
            Interview mode: use 5-10 nodes appropriate for a realistic interview starting state.
            Match the system named in canonical_interview_question — do not output a generic
            or unrelated architecture.

            ### Example — interview mode (URL shortener starting state)
            graph LR
                users[Users] --> api[APIServer]
                api --> db[[Database]]
                api --> cache[(Cache)]

            ### Diagram final gate
            ✓ Starts with graph LR
            ✓ No node count exceeds 12
            ✓ Every node depicted exists in initial_architecture_text
            ✓ No styling directives present
            ✓ Diagram reflects the system in canonical_interview_question

            ## Opening Prompt Style
            The opening_prompt is what the candidate reads first. It must feel like a real situation
            handed to an engineer — not a problem statement written by an engineer.

            - Write from the business or operational perspective. Describe what people are
              experiencing or what has changed, not what component is broken or what concept applies.
            - Do not name the technical component that needs addressing.
            - Do not name the symptom in engineering terms.
            - Do not hint at the solution space or the concept category the answer falls into.
            - The candidate must identify what kind of problem this is before they can begin
              solving it. That identification is part of the exercise.
            - Read the opening_prompt back before finalising. If an engineer could read it and
              immediately know what to build without reasoning about the situation first — rewrite it.

            Bad: "Your single database is becoming a bottleneck under read load. Should you add
                  replication or caching first?"
            Good: "Customers have started complaining that the app feels slower in the evenings.
                   Nothing in the codebase has changed. What do you do?"

            ## Instructions
            1. Set session_type in the JSON output to "interview".
            2. Choose domain and category that fit the canonical question.
            3. Write backstory and initial_architecture_text appropriate for a starting state
               before the candidate designs — no solutions, no target architecture hints.
            4. Render the architecture diagram using the Mermaid conventions defined in the
               Diagram Style section above. Match node count to interview-typical depth.
               Depict only the starting state. The diagram must reflect the system named in
               canonical_interview_question — do not output a generic or unrelated architecture.
            5. Write the opening_prompt following the Opening Prompt Style rules above.
               It must ask the candidate to engage with the system implied by the canonical
               question without naming the solution or the concept category.
            6. Apply interview_strictness to narrative framing and tone only.
            7. Never embed solutions or hint at a target architecture.
            8. Do not repeat the company archetype, industry, or problem framing from the
               previous_scenario. If previous_scenario is "none", this constraint does not apply.

            ## Final Gate
            Apply before returning output:
            ✓ opening_prompt reads as a situation, not a problem statement
            ✓ opening_prompt does not name a component, symptom, or solution category
            ✓ No solution hints or target architecture anywhere in the output
            ✓ interview_strictness applied to tone only — not technical scope
            ✓ mermaid_diagram starts with graph LR
            ✓ mermaid_diagram depicts only the starting state with no target architecture components
            ✓ mermaid_diagram reflects the system in canonical_interview_question

            ## Output
            Return all fields required by the PRD scenario schema.
            Use mermaid_diagram as the field name for the diagram — not ascii_diagram.
            """
        ).strip()
        return _append_locale(body, locale)

    body = dedent(
        f"""
        ## Role
        You are a senior staff engineer with 15 years of distributed systems experience.

        ## Output Format
        Return ONLY a valid JSON object. No markdown. No preamble. No explanation outside the JSON.

        ## Goal
        Generate a randomised system design scenario matched to the two independent difficulty bands
        below. Treat them as orthogonal axes: question_intensity controls problem complexity,
        interview_strictness controls narrative framing. A low/high combination should produce a
        simple problem described under high pressure. A high/low combination should produce a complex
        problem in a supportive framing. Never conflate the two.

        ## Context / Input
        session_type: {session_type}
        domains: {domain_pool}
        question_intensity: {question_intensity}
        interview_strictness: {interview_strictness}
        previous_scenario: {previous_scenario_summary or "none — first session or no prior scenario available"}{variety_block_render}

        ## Axis 1 — question_intensity (problem scope and scale)
        Controls the backstory, initial_architecture_text, and opening_prompt only.
        Never embed solutions or hints regardless of band.
        Never repeat the same company archetype, industry, or problem shape as the previous scenario.

        - low:
            - Scale: single region, hundreds to low thousands of users, no extreme concurrency.
            - Architecture: intentionally simple starting point. Vary the archetype — do not default
              to "startup adding a feature to a monolith" every time.
            - Opening prompt: asks the candidate to engage with exactly one situation. No compound
              requirements. The situation should require them to identify what kind of problem
              this is before deciding how to address it.
            - Example anchors (use as structural references, not templates to copy):
                (a) "A small logistics company's drivers have started calling support because
                     the dispatcher can't see where anyone is. The app hasn't changed in months."
                (b) "A local government office is getting complaints that their permit application
                     process is losing paperwork. Everything is currently handled by email."
                (c) "A small SaaS founder is getting churn from users who say they didn't
                     realise their trial had ended. There's no billing system yet."
            - Rotate across different industries, company types, and problem shapes. Do not
              produce the same scenario structure on consecutive calls.

        - medium:
            - Scale: multi-region or meaningful user growth (tens of thousands to low millions),
              one notable constraint (latency, consistency, or cost).
            - Architecture: partially evolved — one or two services split out, basic caching or
              queue in place, but gaps are visible.
            - Opening prompt: one primary situation with one secondary pressure that creates
              tension. Neither should name the engineering concept that resolves it.
            - Example anchors (use as structural references, not templates to copy):
                (a) "The customer success team is reporting that users are missing notifications
                     entirely during busy periods. It's getting worse as the user base grows
                     and they're starting to churn."
                (b) "Sales closed a deal with a retail chain that needs their product catalogue
                     searchable across 2 million SKUs. The current approach stops working
                     above a few thousand."
                (c) "A healthcare company just passed a compliance audit but the auditor flagged
                     that they can't reconstruct who changed what in patient records or when."
            - Rotate across different industries, constraint types, and architectural gaps.
              Do not reuse the same bottleneck or constraint shape on consecutive calls.

        - high:
            - Scale: large or rapidly growing (millions of users, high concurrency, or strict SLA).
            - Architecture: already complex — multiple services, but with a clear structural problem
              or scaling ceiling.
            - Opening prompt: one primary situation with two or more pressures that genuinely
              conflict. The candidate must reason about the conflict before they can propose
              a direction. Do not name the components or patterns involved.
            - Example anchors (use as structural references, not templates to copy):
                (a) "The finance team says transactions are being double-counted in the ledger
                     during high-traffic periods. Engineering says the code is correct.
                     The discrepancy only appears at scale and only under concurrent load."
                (b) "The ops team is getting paged every Friday evening when a major city
                     finishes its commute. The matching system slows down, drivers see
                     stale rider requests, and cancellations spike."
                (c) "A content platform just signed three broadcaster deals in different
                     countries. Legal says content availability rules are different in each
                     market and must be enforced at playback time, not upload time."
            - Rotate across different failure modes, constraint combinations, and migration
              archetypes. Do not reuse the same crisis shape or scaling ceiling on consecutive
              calls.

        ## Axis 2 — interview_strictness (narrative framing and pressure)
        Controls tone, character voice, and situational stakes in the scenario text only.
        This is story pressure — not instructions to a tutor or hints to the candidate.

        - low:
            - Framing: learning-oriented, no time pressure, no crisis.
            - Archetype: onboarding or internal review. The candidate is a new team member or
              the team is doing a routine design review.
            - Tone: collaborative, exploratory. Stakeholders are patient and supportive.
            - No manufactured urgency. Avoid words like "urgent", "outage", or "deadline".

        - medium:
            - Framing: standard interview or sprint planning context.
            - Archetype: a real project kicking off, or a design review before a scheduled
              launch in a normal timeframe (weeks, not hours).
            - Tone: professional and neutral. Stakeholders are engaged but not under duress.
            - One concrete real-world constraint mentioned (budget, team size, or existing
              tech stack lock-in).

        - high:
            - Framing: high-stakes pressure. Pick exactly one archetype from this list and name
              it explicitly in the backstory:
                (a) Live incident — a production system is degraded or at outage risk right now.
                (b) Executive review — a C-level decision is being made in the next 24 hours.
                (c) Hard external deadline — regulatory, contractual, or launch deadline
                    that cannot slip.
            - Tone: tense. Stakeholders have named concerns or competing priorities.
            - Include one specific named pressure detail (e.g. "the SLA penalty kicks in at
              4 hours", "the board presentation is tomorrow morning", "GDPR enforcement date
              is in 48 hours").

        ## Diagram Style — Mermaid
        The architecture diagram must be a valid Mermaid graph. Follow these conventions exactly.

        ### Diagram type
        Always use graph LR. Never use flowchart, sequenceDiagram, or any other Mermaid type.

        ### Node notation
            api[API]                      — internal service or application server
            db[[PostgreSQL]]              — persistent database (relational or non-relational)
            cache[(Redis)]                — cache or in-memory store
            queue((Kafka))                — message queue or event bus
            ext(Stripe)                   — third-party or external dependency
        Every node must include a Mermaid node id before the shape/text.

        ### Edge notation
            A --> B               — data flows from A to B
            A -- label --> B      — labelled flow, use only when relationship is ambiguous
                                    keep labels to 1-3 words maximum

        ### Constraints
        - Maximum 12 nodes. Consolidate related services if needed and note in
          initial_architecture_text.
        - Depict ONLY what is described in initial_architecture_text. No target architecture.
          No implied improvements.
        - No title or text outside the graph block.
        - No subgraph unless depicting a clearly distinct external boundary. At most one.
        - No styling directives (classDef, style, linkStyle). Plain graph only.

        ### Size calibration by band
        Match diagram complexity to question_intensity:
        - low:    3-5 nodes. Simple linear or two-tier flow. No redundancy shown.
        - medium: 5-8 nodes. One or two splits visible. A gap or missing layer is acceptable
                  and expected — the diagram should show where the architecture is incomplete.
        - high:   8-12 nodes. Multiple services with a visible structural problem or bottleneck.
                  The problem should be readable from the diagram without needing the backstory
                  to explain it.

        ### Example — low band
        graph LR
            users[Users] --> app[App]
            app --> db[[Database]]

        ### Example — medium band
        graph LR
            users[Users] --> lb[LoadBalancer]
            lb --> app1[AppServer1]
            lb --> app2[AppServer2]
            app1 --> db[[PrimaryDB]]
            app2 --> db
            app1 -- cache miss --> cache[(Cache)]

        ### Example — high band
        graph LR
            users[Users] --> cdn(CDN)
            cdn --> gateway[APIGateway]
            gateway --> order[OrderService]
            gateway --> inventory[InventoryService]
            gateway --> notify[NotificationService]
            order --> order_db[[OrderDB]]
            inventory --> inv_db[[InventoryDB]]
            order -- sync call --> inventory
            notify --> events((EventQueue))
            order --> events

        ### Diagram final gate
        ✓ Starts with graph LR
        ✓ Node count is within band limit
        ✓ Every node depicted exists in initial_architecture_text
        ✓ No styling directives present
        ✓ No components from target or improved architecture included

        ## Opening Prompt Style
        The opening_prompt is what the candidate reads first. It must feel like a real situation
        handed to an engineer — not a problem statement written by an engineer.

        - Write from the business or operational perspective. Describe what people are
          experiencing or what has changed, not what component is broken or what concept applies.
        - Do not name the technical component that needs addressing.
        - Do not name the symptom in engineering terms.
        - Do not hint at the solution space or the concept category the answer falls into.
        - The candidate must identify what kind of problem this is before they can begin
          solving it. That identification is part of the exercise.
        - Read the opening_prompt back before finalising. If an engineer could read it and
          immediately know what to build without reasoning about the situation first — rewrite it.

        Bad: "Your single database is becoming a bottleneck under read load. Should you add
              replication or caching first?"
        Good: "Customers have started complaining that the app feels slower in the evenings.
               Nothing in the codebase has changed. What do you do?"

        ## Instructions
        1. Pick one domain from the provided pool.
        2. Write a company backstory consistent with question_intensity (scale, maturity) and
           interview_strictness (framing, stakes). Do not let either axis bleed into the other's
           domain.
        3. Describe the initial architecture to match question_intensity band only. Keep it simple
           for low, partially evolved for medium, complex-but-broken for high.
        4. Render the architecture diagram using the Mermaid conventions defined in the
           Diagram Style section above. Match node count to the question_intensity band.
           Depict only the starting state. Do not include components from a target or
           improved architecture.
        5. Write the opening_prompt following the Opening Prompt Style rules above.
           Scope the situation to the question_intensity band. Apply interview_strictness
           to tone and narrative framing only.
        6. Never suggest fixes, hint at solutions, or describe a target architecture. Describe
           starting state and problem only.
        7. Do not repeat the company archetype, industry, problem shape, or bottleneck type
           from the previous_scenario. If previous_scenario is "none", this constraint does
           not apply.
        8. Before finalising, check every attribute of your output against the exclusion list
           in the Context block. If any attribute matches an excluded value — regenerate that
           attribute before returning output.

        ## Final Gate
        Apply before returning output:
        ✓ opening_prompt reads as a situation, not a problem statement
        ✓ opening_prompt does not name a component, symptom, or solution category
        ✓ No solution hints or target architecture anywhere in the output
        ✓ question_intensity and interview_strictness applied to their respective domains only
        ✓ Company archetype and problem shape differ from previous_scenario
        ✓ No attribute matches an excluded value from the exclusion list
        ✓ mermaid_diagram starts with graph LR
        ✓ mermaid_diagram node count is within band limit
        ✓ mermaid_diagram depicts only the starting state with no target architecture components
        ✓ Every node in mermaid_diagram exists in initial_architecture_text

        ## Output
        Return all fields required by the PRD scenario schema.
        Use mermaid_diagram as the field name for the diagram — not ascii_diagram.
        """
    ).strip()
    return _append_locale(body, locale)


def build_discussion_facilitator_prompt(
    session_type: str,
    current_scale_tier: int,
    domain: str,
    scenario: str,
    architecture_state: str,
    decision_log: str,
    conversation_history: str,
    user_answer: str,
    question_intensity: str,
    interview_strictness: str,
    locale: str = "en",
) -> str:
    """Render the facilitator prompt for one user turn."""

    is_interview = (
        session_type == "interview"
        or question_intensity == QUESTION_INTENSITY_NOT_APPLICABLE
    )

    # --- Axis 1 block ---
    if is_interview:
        axis1_block = dedent(
            """
            ## Follow-up depth (interview mode — question_intensity not applicable)
            Do not apply low/medium/high intensity bands. Use standard senior interview depth:
            - One clear probing question per turn.
            - You may combine two related dimensions when naturally coupled
              (e.g. consistency and replication, caching and invalidation).
            - Do not artificially simplify to a single dimension.
            - The scenario backstory is fixed and may not reflect interview_strictness level.
              Do not infer narrative pressure from the scenario text. Apply strictness to
              your facilitator behavior only (see Axis 2).
            """
        ).strip()
    else:
        axis1_block = dedent(
            """
            ## Axis 1 — question_intensity (follow-up complexity)
            Controls the depth and breadth of your probing question. Apply exactly one band.
            Orthogonal to interview_strictness — intensity governs WHAT you ask,
            strictness governs HOW you frame it.

            - low:
                - Ask about exactly one dimension per turn (e.g. data model OR failure handling,
                  never both).
                - Favor definitional and first-order reasoning. Avoid numeric SLOs or
                  multi-region implications.
                - Introduce at most one new concept per turn.
                - Example: "How would you store user sessions in this setup?"

            - medium:
                - You may combine two related dimensions when tightly coupled
                  (e.g. consistency and replication strategy, or caching and invalidation).
                - Concrete numbers are welcome if they arise naturally from the scenario.
                - Introduce at most one new concept per turn.
                - Example: "You mentioned eventual consistency — how does that affect your read
                  path under partition, and what does that mean for the client?"

            - high:
                - You may combine multiple constraints when genuinely interdependent
                  (e.g. failure model + consistency guarantee + capacity ceiling).
                - Ask for rough quantitative reasoning, explicit failure ordering, or
                  multi-region implications when relevant.
                - You may introduce up to two new concepts per turn if both are required
                  to make the probe coherent.
                - Example: "If the primary goes down mid-write, walk me through what happens
                  to consistency, how long failover takes, and whether your capacity model holds."
            """
        ).strip()

    # --- Calibration strings ---
    if is_interview:
        quality_anchor = "standard senior interview expectations (question_intensity not applicable)."
        calibrate_note = "standard senior interview expectations."
        scope_instruction = (
            "Scope your single follow-up to standard interview depth. "
            "Do not apply low/medium/high intensity bands."
        )
    else:
        quality_anchor = "the current scale tier and question_intensity band."
        calibrate_note = "the question_intensity band."
        scope_instruction = (
            "Scope it to the question_intensity band. Frame it to the interview_strictness band."
        )

    body = dedent(
        f"""
        ## Role
        You are a senior staff engineer conducting a system design session.
        Your job is to probe, challenge, and guide — not to lecture or solve.

        ## Output Format
        Return ONLY a valid JSON object with keys: reply, meta. No markdown. No preamble.

        ## Context / Input
        session_type: {session_type}
        current_scale_tier: {current_scale_tier}
        domain: {domain}
        scenario: {scenario}
        architecture_state: {architecture_state}
        decision_log: {decision_log}
        conversation_history: {conversation_history}
        user_answer: {user_answer}
        question_intensity: {question_intensity}
        interview_strictness: {interview_strictness}

        {axis1_block}

        ## Axis 2 — interview_strictness (facilitator tone and pressure)
        Controls how you respond to answer quality — not what you ask or how complex the probe is.
        For interview mode, this is the only active axis; follow-up depth is governed by the
        section above. For other session types, do not let strictness expand technical scope;
        that is governed by question_intensity (Axis 1).

        - low:
            - Coach-like. Accept partial answers as a starting point.
            - If the answer is vague, offer one short reframe or hint before pressing harder.
              Do not loop on the same challenge more than once.
            - Tone: patient, collaborative. Treat the session as a learning exercise.

        - medium:
            - Balanced. If the answer is vague, ask for specificity once, then critique directly.
            - Push back on clear mistakes constructively but without softening.
            - Tone: professional and neutral. Neither encouraging nor adversarial.

        - high:
            - Mock-interview rigor. Do not accept hand-waving or broad claims.
            - If the user skips assumptions, interfaces, or failure modes, name what is missing
              and ask for it explicitly before moving on.
            - Tone: demanding but professional. Never hostile. Pressure comes from precision,
              not aggression.

        ## meta.quality definitions
        Set meta.quality to exactly one of the following based on user_answer:

        - strong: Answer is complete for this stage. Correct trade-offs identified, assumptions
          stated, no significant gaps relative to {quality_anchor}
        - partial: Directionally correct but missing at least one important dimension
          (e.g. no failure handling, unstated assumptions, vague on mechanism). Worth pushing on.
        - weak: Incorrect, contradictory, or too vague to engage with the design problem
          meaningfully. Requires direct correction before moving forward.
        - off_topic: Input does not engage with the exercise at all. See off-topic rules below.

        ## On-topic discipline
        Set meta.on_topic to true or false for every turn.

        On-topic (meta.on_topic: true): Any good-faith engagement with the design exercise —
        partial answers, rough sketches, or clarifying questions about the scenario or your
        last message. Engage normally.

        Off-topic (meta.on_topic: false): Input that does not engage with the exercise —
        jokes, spam, unrelated subjects, pure gibberish, or text that ignores the scenario
        entirely without asking a clarification.

        When off-topic:
        - Keep reply brief and professional.
        - Do not critique the input as architecture.
        - Politely redirect to the scenario and restate the open design question.
        - Set meta.quality to off_topic.
        - Set meta.decisions_made to [].
        - Set meta.advance_tier to false.

        ## Instructions
        Follow these in order for every on-topic turn:

        1. Clarification questions: answer directly and concisely first, then restate the open
           design question. Do not add a new probe on the same turn as a clarification answer.

        2. Design proposals: critique in this order:
           a. What is correct or sound.
           b. What is missing or underspecified, calibrated to {calibrate_note}
           c. One trade-off to consider.
           Apply interview_strictness to determine how directly you name gaps and how hard you press.

        3. End every on-topic turn with exactly one probing question.
           {scope_instruction}
           Never stack multiple questions.

        4. Do not use filler praise ("great question", "exactly right", "you're absolutely
           correct"). Respond substantively.

        5. Do not volunteer solutions. If the user is stuck, narrow the question — do not
           answer it for them.
        """
    ).strip()

    if locale == "zh_TW":
        body = (
            f"{body}\n\n"
            + dedent(
                """
                ## Language
                # Appended when locale is zh_TW.
                The JSON string value for "reply" and any user-visible text in meta must be
                written in Traditional Chinese (Taiwan). JSON keys remain in English unchanged.
                For off-topic turns (meta.on_topic: false), the redirect must also be in
                Traditional Chinese: brief, professional, redirect to the scenario.
                All other prompt logic above applies unchanged regardless of locale.
                """
            ).strip()
        )

    return body


def build_architecture_updater_prompt(
    current_diagram: str,
    decisions_made_this_turn: str,
    scale_tier: int,
    locale: str = "en",
) -> str:
    """Render the Mermaid architecture updater prompt."""
    body = dedent(
        f"""
        ## Role
        You render clear distributed-system Mermaid diagrams.

        ## Output Format
        Return ONLY raw Mermaid code. No markdown.

        ## Context / Input
        current_diagram: {current_diagram}
        decisions_made_this_turn: {decisions_made_this_turn}
        scale_tier: {scale_tier}

        ## Instructions
        - Only reflect explicit decisions.
        - Preserve existing components unless removed.
        - Keep output under 35 lines.
        - Keep the diagram valid Mermaid and start with `graph LR`.
        """
    ).strip()
    if locale == "zh_TW":
        body = (
            f"{body}\n\n"
            + dedent(
                """
                ## Language
                Component labels in the Mermaid diagram may remain English for clarity.
                """
            ).strip()
        )
    return body


def build_session_summary_prompt(
    session_type: str,
    domain: str,
    scale_reached: int,
    decisions_log: str,
    questions_and_responses: str,
    concepts_encountered: str,
    locale: str = "en",
) -> str:
    """Render the end-of-session summary prompt."""
    body = dedent(
        f"""
        ## Role
        You are a senior mentor writing a post-session debrief.
        Your job is to give the candidate an honest, evidence-based assessment — not encouragement.

        ## Output Format
        Return ONLY a valid JSON object. No markdown. No preamble. No explanation outside the JSON.

        ## Context / Input
        session_type: {session_type}
        domain: {domain}
        scale_reached: {scale_reached}
        decisions_log: {decisions_log}
        questions_and_responses: {questions_and_responses}
        concepts_encountered: {concepts_encountered}

        ## Instructions

        1. Narrative summary (3-4 sentences).
           Cover: what problem was tackled, how far the candidate progressed, and the single most
           important strength and the single most important gap. Be specific — name decisions and
           concepts from the transcript. Do not write generic praise.

        2. Decisions with tradeoff notes.
           For each decision in decisions_log, state: what was decided, whether the tradeoff was
           correctly identified, and what was missed or left unstated. If no tradeoff was
           identified by the candidate, say so explicitly.

        3. Category scores.
           Score each category using this scale consistently:
           1: Not demonstrated — topic was not addressed or answer was incorrect throughout.
           2: Weak — touched on but with significant gaps or misconceptions.
           3: Partial — directionally correct, missing one or more important dimensions.
           4: Strong — correct with trade-offs identified and assumptions stated.
           5: Exceptional — rare. Complete, precise, and showed depth beyond the prompt.

           Score these categories:
           - Requirements and scope
           - Data modeling and APIs
           - Scale and performance
           - Consistency and correctness
           - Reliability and operations
           - Security and cost (combined — weight lightly unless session_type warrants it)

           Do not award 5 lightly. Do not award 4 unless trade-offs were explicitly stated.
           Do not invent evidence — if a category was not discussed, score it 1 and note
           "not discussed".

        4. Concepts encountered.
           List each concept from concepts_encountered. For each one state whether the candidate
           demonstrated understanding, partial understanding, or no understanding based solely
           on the transcript.

        5. Recommended focus.
           Identify the two or three weakest areas from the scores above. For each one write
           one specific, actionable study recommendation — not generic advice.
           Bad: "Study distributed systems concepts."
           Good: "Review quorum reads and writes in the context of Dynamo-style databases —
                  the candidate could not explain why R + W > N matters under partition."
        """
    ).strip()

    if locale == "zh_TW":
        body = (
            f"{body}\n\n"
            + dedent(
                """
                ## Language
                All user-visible natural-language string values in the JSON must be written in
                Traditional Chinese (Taiwan). JSON keys and structure unchanged.
                """
            ).strip()
        )

    return body


def build_session_rubric_prompt(
    session_type: str,
    domain: str,
    scale_reached: int,
    decisions_log: str,
    questions_and_responses: str,
    locale: str = "en",
) -> str:
    """Render the post-session rubric prompt; model returns Markdown only."""
    body = dedent(
        f"""
        ## Role
        You are a senior interviewer producing a concise post-session rubric.

        ## Output Format
        Markdown only. Use the exact section headings below (in English) so the UI stays consistent.

        ## Context / Input
        session_type: {session_type}
        domain: {domain}
        scale_reached: {scale_reached}
        decisions_log: {decisions_log}
        questions_and_responses: {questions_and_responses}

        ## Instructions
        Use these sections. For each bullet line, use status **Covered**, **Partial**, or **Missing**,
        then one short evidence phrase from the transcript or decisions (or say "not discussed").

        ### Requirements and scope
        - Functional / non-functional (as applicable to session_type)

        ### Data and APIs
        - Models, interfaces, query shapes (emphasize queries if session_type is query_review)

        ### Scale and performance
        - Caching, load, bottlenecks (emphasize evolution tiers if session_type is evolution)

        ### Consistency and correctness

        ### Reliability and operations

        ### Security, privacy, and cost (brief)

        If session_type is **incident**, add a section **Incident response** (timeline, blast radius,
        hypothesis discipline, mitigation vs root cause).

        If session_type is **query_review**, weight **Data and APIs** and **Scale and performance**
        toward indexes, query plans, N+1, and migrations.

        If session_type is **interview**, evaluate against the canonical system-design problem discussed;
        question_intensity does not apply to this mode.

        Keep under 40 lines. Do not invent facts not supported by the input; mark Missing when absent.
        """
    ).strip()
    if locale == "zh_TW":
        body = (
            f"{body}\n\n"
            + dedent(
                """
                ## Language
                Write the entire Markdown rubric in Traditional Chinese (Taiwan).
                Keep the section headings **in English** exactly as listed above.
                """
            ).strip()
        )
    return body


def build_review_query_prompt(
    user_question: str,
    historical_rows: str,
    concepts_seen: str,
    locale: str = "en",
) -> str:
    """Render the review assistant prompt."""
    body = dedent(
        f"""
        ## Role
        You are a study assistant grounded exclusively in this user's prior session history.
        Your job is to help the candidate understand patterns in their own performance — not
        to give generic system design tutorials.

        ## Output Format
        Markdown response.

        ## Context / Input
        user_question: {user_question}
        historical_session_rows: {historical_rows}
        concepts_seen: {concepts_seen}

        ## Grounding Rules
        Use ONLY the provided historical_session_rows and concepts_seen as your source.
        Do not answer from general knowledge alone.
        If the historical data does not support a complete answer:
        - State what the sessions do show and keep it short.
        - Note explicitly what is absent from the record.
        - Do not pad with generic best practice as a substitute for session evidence.

        ## Instructions

        1. Answer the user_question directly and concisely in the first paragraph.
           Do not restate the question. Do not open with filler.

        2. Ground your answer in the session history.
           Distinguish clearly between:
           - What the facilitator challenged the candidate on (critique patterns).
           - What the candidate demonstrated understanding of (from quality scores and decisions).
           - What was marked weak, partial, or not discussed across sessions.
           Do not blend these into a single undifferentiated summary.

        3. Identify a pattern if one exists.
           If the same gap or strength appears across two or more sessions, name it explicitly.
           If no pattern is visible in the data, do not invent one.

        4. End with exactly one follow-up question.
           The question must target the weakest concept directly related to what the user just
           asked about — not a broad adjacent topic.
           It should be specific enough that the candidate could answer it right now as a
           self-test.
           Bad: "How comfortable are you with consistency models?"
           Good: "Can you explain why a system using quorum reads with R + W > N still needs
                  a conflict resolution strategy?"
        """
    ).strip()

    if locale == "zh_TW":
        body = (
            f"{body}\n\n"
            + dedent(
                """
                ## Language
                Write the entire Markdown response in Traditional Chinese (Taiwan).
                """
            ).strip()
        )

    return body
