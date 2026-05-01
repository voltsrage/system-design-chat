"""Minimal Gradio app for system design session flows."""

from __future__ import annotations

from typing import Any

import gradio as gr

from sysdesign_forge.models import (
    QUESTION_INTENSITY_NOT_APPLICABLE,
    PracticeRecommendations,
    Scenario,
    SessionType,
    normalize_interview_strictness,
    normalize_question_intensity,
)
from sysdesign_forge.services.practice_insights_service import PracticeInsightsService
from sysdesign_forge.services.review_service import ReviewService
from sysdesign_forge.services.session_service import ActiveSession, SessionService
from sysdesign_forge.ui.i18n import gettext, is_scenario_empty_placeholder, normalize_locale
from sysdesign_forge.ui.mermaid_render import (
    render_mermaid_diagram_fallback_pre,
    render_mermaid_diagram_html,
)


def _format_practice_recommendations(rec: PracticeRecommendations, ui_locale: str) -> str:
    """Render practice suggestions as Markdown."""

    def t(key: str) -> str:
        return gettext(ui_locale, key)

    dom = rec.suggested_domain if rec.suggested_domain is not None else ""
    domain_display = dom if dom else t("PRACTICE_DOMAIN_ANY")
    qi_show = rec.suggested_question_intensity
    if qi_show == QUESTION_INTENSITY_NOT_APPLICABLE:
        qi_show = t("INTENSITY_NA")
    lines = [
        f"### {t('PRACTICE_PANEL_TITLE')}",
        "",
        *[f"- {line}" for line in rec.rationale_lines],
        "",
        f"- **{t('PRACTICE_REC_SESSION_TYPE')}:** `{rec.suggested_session_type}`",
        f"- **{t('PRACTICE_REC_DOMAIN')}:** `{domain_display}`",
        f"- **{t('LABEL_QUESTION_INTENSITY')}:** `{qi_show}`",
        f"- **{t('LABEL_INTERVIEW_STRICTNESS')}:** `{rec.suggested_interview_strictness}`",
    ]
    return "\n".join(lines)


def _format_scenario(active_session: ActiveSession, ui_locale: str) -> str:
    def t(key: str) -> str:
        return gettext(ui_locale, key)

    scenario = active_session.scenario
    tier_text = (
        str(active_session.current_tier)
        if scenario.session_type.value == "evolution"
        else t("TIER_NA")
    )
    extra_context = ""
    if scenario.session_type.value == "incident":
        extra_context = f"\n\n**{t('HDR_INCIDENT_CLUE')}**\n{scenario.incident_red_herring}"
    elif scenario.session_type.value == "query_review":
        extra_context = f"\n\n**{t('HDR_QUERY_CONTEXT')}**\n{scenario.query_context}"

    intensity_display = (
        t("INTENSITY_NA")
        if active_session.question_intensity == QUESTION_INTENSITY_NOT_APPLICABLE
        else active_session.question_intensity
    )
    return (
        f"### {scenario.company} ({scenario.domain})\n\n"
        f"**{t('HDR_SESSION_TYPE')}:** {scenario.session_type.value} | **{t('HDR_CURRENT_TIER')}:** {tier_text} | "
        f"**{t('HDR_QUESTION_INTENSITY')}:** {intensity_display} | "
        f"**{t('HDR_INTERVIEW_STRICTNESS')}:** {active_session.interview_strictness}\n\n"
        f"{scenario.backstory}\n\n"
        f"**{t('HDR_INITIAL_ARCHITECTURE')}**\n{scenario.initial_architecture_text}\n\n"
        f"**{t('HDR_MERMAID_DIAGRAM')}**\n\n"
        f"**{t('HDR_PROMPT')}**\n{scenario.opening_prompt}"
        f"{extra_context}"
    )


def _format_scenario_diagram_html(active_session: ActiveSession) -> str:
    """HTML block for Mermaid (Gradio Markdown does not run Mermaid.js)."""
    body = render_mermaid_diagram_html(active_session.current_diagram)
    src = render_mermaid_diagram_fallback_pre(active_session.current_diagram)
    return body + (src if src else "")


def build_app(
    session_service: SessionService,
    review_service: ReviewService,
    practice_insights_service: PracticeInsightsService,
    default_locale: str = "en",
) -> gr.Blocks:
    """Create the Session tab UI for starting a session and one-turn dialogue."""
    loc0 = normalize_locale(default_locale)

    def T(locale: str, key: str) -> str:
        return gettext(locale, key)

    with gr.Blocks(title="SysDesign Forge") as demo:
        lang_dd = gr.Dropdown(
            choices=[
                (T(loc0, "LANGUAGE_CHOICE_EN"), "en"),
                (T(loc0, "LANGUAGE_CHOICE_ZH_TW"), "zh_TW"),
            ],
            value=loc0,
            label=T(loc0, "LABEL_LANGUAGE"),
        )
        intro_md = gr.Markdown(T(loc0, "INTRO_MARKDOWN"))
        view_mode = gr.Radio(
            choices=[
                (T(loc0, "SESSION_TAB_LABEL"), "session"),
                (T(loc0, "REVIEW_TAB_LABEL"), "review"),
            ],
            value="session",
            label="",
        )
        with gr.Column(visible=True) as session_column:
            session_intro_md = gr.Markdown(T(loc0, "SESSION_TAB_INTRO"))
            practice_md = gr.Markdown(value="")
            with gr.Row():
                practice_refresh_btn = gr.Button(T(loc0, "BTN_REFRESH_PRACTICE"))
                practice_apply_btn = gr.Button(T(loc0, "BTN_APPLY_RECOMMENDATION"))
            with gr.Accordion(T(loc0, "SESSION_SETTINGS_ACCORDION_LABEL"), open=False):
                session_settings_body_md = gr.Markdown(T(loc0, "SESSION_SETTINGS_ACCORDION"))
            session_state = gr.State(value=None)
            with gr.Row():
                session_type = gr.Dropdown(
                    choices=["classic", "evolution", "incident", "query_review", "interview"],
                    value="classic",
                    label=T(loc0, "LABEL_SESSION_TYPE"),
                    info=T(loc0, "INFO_SESSION_TYPE"),
                )
                domain = gr.Dropdown(
                    choices=["", "social media", "payments", "rideshare", "ecommerce", "messaging"],
                    value="",
                    label=T(loc0, "LABEL_DOMAIN"),
                    info=T(loc0, "INFO_DOMAIN"),
                )
            with gr.Row():
                question_intensity = gr.Dropdown(
                    choices=["low", "medium", "high"],
                    value="medium",
                    label=T(loc0, "LABEL_QUESTION_INTENSITY"),
                    info=T(loc0, "INFO_QUESTION_INTENSITY"),
                )
                interview_strictness = gr.Dropdown(
                    choices=["low", "medium", "high"],
                    value="medium",
                    label=T(loc0, "LABEL_INTERVIEW_STRICTNESS"),
                    info=T(loc0, "INFO_INTERVIEW_STRICTNESS"),
                )
                start_btn = gr.Button(T(loc0, "BTN_START_SESSION"), variant="primary")
            scenario_md = gr.Markdown(value=T(loc0, "SCENARIO_PLACEHOLDER"))
            scenario_diagram_html = gr.HTML(value="")

            user_answer = gr.Textbox(
                label=T(loc0, "LABEL_YOUR_ANSWER"),
                placeholder=T(loc0, "PLACEHOLDER_YOUR_ANSWER"),
                lines=5,
                info=T(loc0, "INFO_YOUR_ANSWER"),
            )
            with gr.Row():
                submit_btn = gr.Button(T(loc0, "BTN_SUBMIT_TURN"))
                end_btn = gr.Button(T(loc0, "BTN_END_SESSION"))
            reply_md = gr.Markdown(value="")
            summary_md = gr.Markdown(value="")

            def on_session_type_change(selected: str, ai_locale: str) -> tuple[Any, Any]:
                def t(key: str) -> str:
                    return gettext(ai_locale, key)

                if selected == "interview":
                    return (
                        gr.update(interactive=False, info=t("INFO_QUESTION_INTENSITY_INTERVIEW")),
                        gr.update(interactive=False, info=t("INFO_DOMAIN_INTERVIEW")),
                    )
                return (
                    gr.update(interactive=True, info=t("INFO_QUESTION_INTENSITY")),
                    gr.update(interactive=True, info=t("INFO_DOMAIN")),
                )

            session_type.change(
                fn=on_session_type_change,
                inputs=[session_type, lang_dd],
                outputs=[question_intensity, domain],
            )

            def on_start(
                selected_type: str,
                selected_domain: str,
                intensity: str,
                strictness: str,
                ai_locale: str,
            ) -> tuple[dict[str, Any], str, str, str, str]:
                sloc = normalize_locale(ai_locale)
                active = session_service.start_session(
                    session_type=selected_type,
                    selected_domain=selected_domain,
                    question_intensity=intensity,
                    interview_strictness=strictness,
                    locale=sloc,
                )
                return (
                    {
                        "session_id": active.session_id,
                        "scenario": active.scenario.__dict__,
                        "history_text": active.history_text,
                        "current_tier": active.current_tier,
                        "current_diagram": active.current_diagram,
                        "decisions": active.decisions or [],
                        "question_intensity": active.question_intensity,
                        "interview_strictness": active.interview_strictness,
                        "locale": active.locale,
                    },
                    _format_scenario(active, ai_locale),
                    _format_scenario_diagram_html(active),
                    "",
                    "",
                )

            def on_start_safe(
                selected_type: str,
                selected_domain: str,
                intensity: str,
                strictness: str,
                ai_locale: str,
            ) -> tuple[dict[str, Any], str, str, str, str]:
                try:
                    return on_start(
                        selected_type,
                        selected_domain,
                        intensity,
                        strictness,
                        ai_locale,
                    )
                except Exception as exc:
                    return (
                        {},
                        T(ai_locale, "SCENARIO_PLACEHOLDER"),
                        "",
                        f"**Error:** {exc}",
                        "",
                    )

            def on_submit(
                state: dict[str, Any] | None,
                answer: str,
                ui_locale: str,
            ) -> tuple[dict[str, Any], str, str, str, str]:
                if not state:
                    return (
                        {},
                        T(ui_locale, "MSG_CLICK_START"),
                        "",
                        T(ui_locale, "MSG_START_SESSION_FIRST"),
                        "",
                    )
                if not answer or not answer.strip():
                    active = _active_from_state(state)
                    return (
                        state,
                        _format_scenario(active, ui_locale),
                        _format_scenario_diagram_html(active),
                        T(ui_locale, "MSG_PROVIDE_ANSWER"),
                        "",
                    )

                active = _active_from_state(state)
                result = session_service.process_turn(active, answer)
                new_state = _state_from_active(active)
                scenario_view = _format_scenario(active, ui_locale)
                diagram_html = _format_scenario_diagram_html(active)
                reply_text = (
                    f"{result['reply']}\n\n**{T(ui_locale, 'HDR_CURRENT_TIER_REPLY')}:** {result['tier']}"
                )
                return new_state, scenario_view, diagram_html, reply_text, ""

            def on_submit_safe(
                state: dict[str, Any] | None,
                answer: str,
                ui_locale: str,
            ) -> tuple[dict[str, Any], str, str, str, str]:
                try:
                    return on_submit(state, answer, ui_locale)
                except Exception as exc:
                    err_display = f"**Error:** {exc}"
                    if not state:
                        return (
                            {},
                            T(ui_locale, "MSG_CLICK_START"),
                            "",
                            err_display,
                            "",
                        )
                    active = _active_from_state(state)
                    return (
                        state,
                        _format_scenario(active, ui_locale),
                        _format_scenario_diagram_html(active),
                        err_display,
                        "",
                    )

            def on_end_session(state: dict[str, Any] | None, ui_locale: str) -> tuple[str, Any]:
                if not state:
                    return T(ui_locale, "MSG_START_BEFORE_SUMMARY"), ""
                active = _active_from_state(state)
                end_result = session_service.end_session(active)
                parts = [
                    f"### {T(ui_locale, 'MSG_SESSION_SUMMARY_TITLE')}\n\n{end_result.summary}",
                ]
                if end_result.rubric.strip():
                    parts.append(
                        f"\n\n### {T(ui_locale, 'MSG_SESSION_RUBRIC_TITLE')}\n\n{end_result.rubric}"
                    )
                return "".join(parts), gr.update()

            def on_refresh_practice(ui_locale: str) -> str:
                rec = practice_insights_service.get_recommendations()
                return _format_practice_recommendations(rec, ui_locale)

            def on_apply_practice(_ui_locale: str) -> Any:
                rec = practice_insights_service.get_recommendations()
                st = rec.suggested_session_type or "classic"
                loc = normalize_locale(_ui_locale)
                if st == "interview":
                    return (
                        gr.update(value=st),
                        gr.update(value="", interactive=False, info=gettext(loc, "INFO_DOMAIN_INTERVIEW")),
                        gr.update(
                            value="medium",
                            interactive=False,
                            info=gettext(loc, "INFO_QUESTION_INTENSITY_INTERVIEW"),
                        ),
                        gr.update(value=rec.suggested_interview_strictness),
                    )
                return (
                    gr.update(value=st),
                    gr.update(
                        value=rec.suggested_domain if rec.suggested_domain is not None else "",
                        interactive=True,
                        info=gettext(loc, "INFO_DOMAIN"),
                    ),
                    gr.update(
                        value=rec.suggested_question_intensity,
                        interactive=True,
                        info=gettext(loc, "INFO_QUESTION_INTENSITY"),
                    ),
                    gr.update(value=rec.suggested_interview_strictness),
                )

            start_btn.click(
                fn=lambda: gr.update(interactive=False),
                inputs=None,
                outputs=start_btn,
            ).then(
                fn=on_start_safe,
                inputs=[session_type, domain, question_intensity, interview_strictness, lang_dd],
                outputs=[session_state, scenario_md, scenario_diagram_html, reply_md, summary_md],
            ).then(
                fn=lambda: gr.update(interactive=True),
                inputs=None,
                outputs=start_btn,
            )
            submit_btn.click(
                fn=lambda: gr.update(interactive=False),
                inputs=None,
                outputs=submit_btn,
            ).then(
                fn=on_submit_safe,
                inputs=[session_state, user_answer, lang_dd],
                outputs=[session_state, scenario_md, scenario_diagram_html, reply_md, summary_md],
            ).then(
                fn=lambda: gr.update(interactive=True),
                inputs=None,
                outputs=submit_btn,
            )
            end_btn.click(
                fn=on_end_session,
                inputs=[session_state, lang_dd],
                outputs=[summary_md, reply_md],
            )
            practice_refresh_btn.click(
                fn=on_refresh_practice,
                inputs=[lang_dd],
                outputs=[practice_md],
            )
            practice_apply_btn.click(
                fn=on_apply_practice,
                inputs=[lang_dd],
                outputs=[session_type, domain, question_intensity, interview_strictness],
            )

        with gr.Column(visible=False) as review_column:
            review_intro_md = gr.Markdown(T(loc0, "REVIEW_TAB_INTRO"))
            with gr.Accordion(T(loc0, "REVIEW_FILTERS_ACCORDION_LABEL"), open=False):
                review_filters_body_md = gr.Markdown(T(loc0, "REVIEW_FILTERS_ACCORDION"))
            category_filter = gr.Dropdown(
                choices=["", "scaling", "database", "performance", "reliability", "classic_design"],
                value="",
                label=T(loc0, "LABEL_CATEGORY_FILTER"),
                info=T(loc0, "INFO_CATEGORY_FILTER"),
            )
            quality_filter = gr.Dropdown(
                choices=["", "strong", "partial", "weak", "off_topic"],
                value="",
                label=T(loc0, "LABEL_QUALITY_FILTER"),
                info=T(loc0, "INFO_QUALITY_FILTER"),
            )
            session_id_input = gr.Textbox(
                value="",
                label=T(loc0, "LABEL_SESSION_ID_FILTER"),
                placeholder=T(loc0, "PLACEHOLDER_SESSION_ID_FILTER"),
                info=T(loc0, "INFO_SESSION_ID_FILTER"),
                lines=1,
                max_lines=1,
            )
            refresh_btn = gr.Button(T(loc0, "BTN_REFRESH_REVIEW"))
            rows_md = gr.Markdown(value="")

            review_question = gr.Textbox(
                label=T(loc0, "LABEL_REVIEW_QUESTION"),
                placeholder=T(loc0, "PLACEHOLDER_REVIEW_QUESTION"),
                lines=3,
                info=T(loc0, "INFO_REVIEW_QUESTION"),
            )
            ask_btn = gr.Button(T(loc0, "BTN_ASK_REVIEW"))
            review_answer_md = gr.Markdown(value="")

            def on_refresh(
                category: str,
                quality: str,
                session_id_raw: str,
                ui_locale: str,
            ) -> str:
                parsed_session_id, err_key = _parse_session_id_filter(session_id_raw)
                if err_key:
                    return f"**{T(ui_locale, err_key)}**"
                rows = review_service.get_filtered_rows(
                    category=category,
                    quality=quality,
                    session_id=parsed_session_id,
                )
                sessions = review_service.list_sessions()[:5]
                session_lines = [
                    f"- #{item['id']} {item['session_type']} {item['domain']}"
                    for item in sessions
                ]
                preview = rows[:10]
                lines = [
                    f"### {T(ui_locale, 'REVIEW_SECTION_RECENT_SESSIONS')}",
                    *session_lines,
                    "",
                    f"### {T(ui_locale, 'REVIEW_SECTION_MATCHED_ROWS')}: {len(rows)}",
                ]
                for row in preview:
                    qid = row.get("question_id", "")
                    created = row.get("created_at")
                    created_s = str(created)[:19] if created else ""
                    snippet = _truncate_answer_preview(row.get("user_answer"))
                    head = (
                        f"- [S{row['session_id']}] **{T(ui_locale, 'REVIEW_ROW_QID')}{qid}** "
                        f"({row['category']}/{row['quality']})"
                    )
                    if created_s:
                        head += f" · {T(ui_locale, 'REVIEW_ROW_AT')} {created_s}"
                    lines.append(head)
                    lines.append(f"  **Q:** {row['question']}")
                    if snippet:
                        lines.append(
                            f"  _{T(ui_locale, 'REVIEW_ROW_SNIPPET')}: {snippet}_"
                        )
                return "\n".join(lines)

            def on_ask_review(
                question: str,
                category: str,
                quality: str,
                session_id_raw: str,
                ui_locale: str,
            ) -> str:
                if not question.strip():
                    return T(ui_locale, "MSG_ENTER_REVIEW_QUESTION")
                parsed_session_id, err_key = _parse_session_id_filter(session_id_raw)
                if err_key:
                    return T(ui_locale, err_key)
                result = review_service.answer_review_question(
                    question=question,
                    category=category,
                    quality=quality,
                    session_id=parsed_session_id,
                    locale=normalize_locale(ui_locale),
                )
                return (
                    f"### {T(ui_locale, 'REVIEW_ASSISTANT_TITLE')}\n\n{result.answer}\n\n"
                    f"_{T(ui_locale, 'REVIEW_MATCHED_ROWS_NOTE')}: {result.matched_rows}_"
                )

            refresh_btn.click(
                fn=on_refresh,
                inputs=[category_filter, quality_filter, session_id_input, lang_dd],
                outputs=[rows_md],
            )
            ask_btn.click(
                fn=on_ask_review,
                inputs=[review_question, category_filter, quality_filter, session_id_input, lang_dd],
                outputs=[review_answer_md],
            )

        def on_switch_view(mode: str) -> tuple[Any, Any]:
            return gr.update(visible=mode == "session"), gr.update(visible=mode == "review")

        view_mode.change(on_switch_view, view_mode, [session_column, review_column])

        def apply_language(
            new_locale: str,
            scenario_current: str,
            current_session_type: str,
            session_state: dict[str, Any] | None,
        ) -> list[Any]:
            loc = normalize_locale(new_locale)
            s = lambda k: gettext(loc, k)
            if session_state and session_state.get("session_id"):
                active = _active_from_state(session_state)
                scenario_val = _format_scenario(active, loc)
                diagram_val = _format_scenario_diagram_html(active)
            else:
                scenario_val = (
                    s("SCENARIO_PLACEHOLDER") if is_scenario_empty_placeholder(scenario_current) else scenario_current
                )
                diagram_val = ""
            rec = practice_insights_service.get_recommendations()
            practice_body = _format_practice_recommendations(rec, loc)
            if current_session_type == "interview":
                qi_field = gr.update(
                    label=s("LABEL_QUESTION_INTENSITY"),
                    info=s("INFO_QUESTION_INTENSITY_INTERVIEW"),
                    interactive=False,
                )
                domain_field = gr.update(
                    label=s("LABEL_DOMAIN"),
                    info=s("INFO_DOMAIN_INTERVIEW"),
                    interactive=False,
                )
            else:
                qi_field = gr.update(
                    label=s("LABEL_QUESTION_INTENSITY"),
                    info=s("INFO_QUESTION_INTENSITY"),
                    interactive=True,
                )
                domain_field = gr.update(
                    label=s("LABEL_DOMAIN"),
                    info=s("INFO_DOMAIN"),
                    interactive=True,
                )
            return [
                gr.update(
                    choices=[(s("LANGUAGE_CHOICE_EN"), "en"), (s("LANGUAGE_CHOICE_ZH_TW"), "zh_TW")],
                    value=loc,
                    label=s("LABEL_LANGUAGE"),
                ),
                gr.update(value=s("INTRO_MARKDOWN")),
                gr.update(
                    choices=[(s("SESSION_TAB_LABEL"), "session"), (s("REVIEW_TAB_LABEL"), "review")],
                ),
                gr.update(value=practice_body),
                gr.update(value=s("BTN_REFRESH_PRACTICE")),
                gr.update(value=s("BTN_APPLY_RECOMMENDATION")),
                gr.update(value=s("SESSION_TAB_INTRO")),
                gr.update(value=s("SESSION_SETTINGS_ACCORDION")),
                gr.update(label=s("LABEL_SESSION_TYPE"), info=s("INFO_SESSION_TYPE")),
                domain_field,
                qi_field,
                gr.update(label=s("LABEL_INTERVIEW_STRICTNESS"), info=s("INFO_INTERVIEW_STRICTNESS")),
                gr.update(value=s("BTN_START_SESSION")),
                gr.update(value=scenario_val),
                gr.update(value=diagram_val),
                gr.update(
                    label=s("LABEL_YOUR_ANSWER"),
                    placeholder=s("PLACEHOLDER_YOUR_ANSWER"),
                    info=s("INFO_YOUR_ANSWER"),
                ),
                gr.update(value=s("BTN_SUBMIT_TURN")),
                gr.update(value=s("BTN_END_SESSION")),
                gr.update(value=s("REVIEW_TAB_INTRO")),
                gr.update(value=s("REVIEW_FILTERS_ACCORDION")),
                gr.update(label=s("LABEL_CATEGORY_FILTER"), info=s("INFO_CATEGORY_FILTER")),
                gr.update(label=s("LABEL_QUALITY_FILTER"), info=s("INFO_QUALITY_FILTER")),
                gr.update(
                    label=s("LABEL_SESSION_ID_FILTER"),
                    placeholder=s("PLACEHOLDER_SESSION_ID_FILTER"),
                    info=s("INFO_SESSION_ID_FILTER"),
                ),
                gr.update(value=s("BTN_REFRESH_REVIEW")),
                gr.update(
                    label=s("LABEL_REVIEW_QUESTION"),
                    placeholder=s("PLACEHOLDER_REVIEW_QUESTION"),
                    info=s("INFO_REVIEW_QUESTION"),
                ),
                gr.update(value=s("BTN_ASK_REVIEW")),
            ]

        demo.load(
            fn=lambda loc: _format_practice_recommendations(
                practice_insights_service.get_recommendations(),
                loc,
            ),
            inputs=[lang_dd],
            outputs=[practice_md],
        )

        lang_dd.change(
            fn=apply_language,
            inputs=[lang_dd, scenario_md, session_type, session_state],
            outputs=[
                lang_dd,
                intro_md,
                view_mode,
                practice_md,
                practice_refresh_btn,
                practice_apply_btn,
                session_intro_md,
                session_settings_body_md,
                session_type,
                domain,
                question_intensity,
                interview_strictness,
                start_btn,
                scenario_md,
                scenario_diagram_html,
                user_answer,
                submit_btn,
                end_btn,
                review_intro_md,
                review_filters_body_md,
                category_filter,
                quality_filter,
                session_id_input,
                refresh_btn,
                review_question,
                ask_btn,
            ],
        )

    return demo


def _active_from_state(state: dict[str, Any]) -> ActiveSession:
    scenario_raw = dict(state["scenario"])
    scenario_raw["session_type"] = SessionType(scenario_raw["session_type"])
    return ActiveSession(
        session_id=int(state["session_id"]),
        scenario=Scenario(**scenario_raw),
        history_text=str(state.get("history_text", "")),
        current_tier=int(state.get("current_tier", 1)),
        current_diagram=str(state.get("current_diagram", "")),
        decisions=list(state.get("decisions", [])),
        question_intensity=normalize_question_intensity(str(state.get("question_intensity", "medium"))),
        interview_strictness=normalize_interview_strictness(str(state.get("interview_strictness", "medium"))),
        locale=normalize_locale(str(state.get("locale", "en"))),
    )


def _state_from_active(active: ActiveSession) -> dict[str, Any]:
    return {
        "session_id": active.session_id,
        "scenario": active.scenario.__dict__,
        "history_text": active.history_text,
        "current_tier": active.current_tier,
        "current_diagram": active.current_diagram,
        "decisions": active.decisions or [],
        "question_intensity": active.question_intensity,
        "interview_strictness": active.interview_strictness,
        "locale": active.locale,
    }


def _parse_session_id_filter(raw: str | None) -> tuple[int | None, str | None]:
    """Return (session_id or None for all sessions, i18n key for error or None). Zero is invalid."""
    if raw is None:
        return None, None
    s = str(raw).strip()
    if not s:
        return None, None
    if not s.isdigit():
        return None, "MSG_INVALID_SESSION_ID_FILTER"
    n = int(s)
    if n <= 0:
        return None, "MSG_INVALID_SESSION_ID_FILTER"
    return n, None


def _truncate_answer_preview(text: str | None, max_len: int = 80) -> str:
    if not text or not str(text).strip():
        return ""
    t = " ".join(str(text).split())
    if len(t) <= max_len:
        return t
    return t[: max_len - 1] + "…"
