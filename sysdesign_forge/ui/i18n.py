"""Internationalization: English and Traditional Chinese (Taiwan) UI strings."""

from __future__ import annotations

SUPPORTED_LOCALES = ("en", "zh_TW")

_STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "INTRO_MARKDOWN": """
# SysDesign Forge

Practice system design in a simulated interview: you get a scenario, discuss tradeoffs with an AI facilitator, and can review your past answers afterward.
""",
        "SESSION_TAB_LABEL": "Session · 工作階段",
        "REVIEW_TAB_LABEL": "Review · 複習",
        "SESSION_TAB_INTRO": """
### How to use this tab

1. Choose a **session type** and optional **domain**. Set **question intensity** and **interview strictness** to match how you want to practice (intensity is N/A for **interview**).
2. Click **Start Session** to generate a scenario.
3. Read the backstory, initial architecture, Mermaid diagram, and opening prompt (and any extra context for incident or query-review sessions).
4. Type your answer in **Your answer**, then **Submit Turn**. Repeat for as many turns as you like.
5. When you are done, click **End Session and Summarize** to get a written summary of the session.
""",
        "SESSION_SETTINGS_ACCORDION_LABEL": "What do these settings mean? · 這些設定代表什麼？",
        "SESSION_SETTINGS_ACCORDION": """
#### Session type

- **classic** — A standard greenfield or brownfield design discussion.
- **evolution** — The scenario progresses through **scale tiers**. **Current tier** in the header shows where you are (not used for other session types).
- **incident** — Troubleshooting or postmortem style. You may see an **Incident Clue**; treat it as part of the exercise (it may be misleading on purpose).
- **query_review** — Emphasis on data access and queries. **Query Context** may appear when relevant.
- **interview** — A **canonical** system design question is chosen at random from a fixed in-app list (like common interview prompts). **Question intensity** does not apply.

#### Domain (optional)

Narrows the scenario toward that product area (for example payments or messaging). Leave blank to allow any domain from the pool.

#### Question intensity

Controls how **wide** the scenario feels and how **deep or compound** the facilitator’s follow-up questions are. Low keeps scope modest and one focused follow-up at a time; high allows senior-level probes and combined constraints. **Not used** in **interview** mode (shown as N/A).

#### Interview strictness

How the facilitator **pushes back**: supportive and coaching-like at low settings, balanced in the middle, and closer to a strict mock interview at high settings. This is about the assistant’s **tone and rigor**, not the same thing as question intensity.
""",
        "LABEL_LANGUAGE": "Language",
        "LANGUAGE_CHOICE_EN": "English",
        "LANGUAGE_CHOICE_ZH_TW": "繁體中文（台灣）",
        "LABEL_SESSION_TYPE": "Session type",
        "INFO_SESSION_TYPE": "Exercise style: scale tiers apply to evolution; interview picks a canonical question.",
        "LABEL_DOMAIN": "Domain (optional)",
        "INFO_DOMAIN": "Leave blank for any domain.",
        "LABEL_QUESTION_INTENSITY": "Question intensity",
        "INFO_QUESTION_INTENSITY": "Scenario scope and depth of follow-up questions.",
        "INFO_QUESTION_INTENSITY_INTERVIEW": "Not applicable for interview mode — intensity is disabled.",
        "INFO_DOMAIN_INTERVIEW": "Not used for interview — the question is picked from the canonical list.",
        "LABEL_INTERVIEW_STRICTNESS": "Interview strictness",
        "INFO_INTERVIEW_STRICTNESS": "How firmly the facilitator pushes; separate from intensity.",
        "BTN_START_SESSION": "Start Session",
        "SCENARIO_PLACEHOLDER": "Click start to generate a scenario.",
        "LABEL_YOUR_ANSWER": "Your answer",
        "PLACEHOLDER_YOUR_ANSWER": "Provide your diagnosis or design decision...",
        "INFO_YOUR_ANSWER": "Your design reasoning or diagnosis for this turn.",
        "BTN_SUBMIT_TURN": "Submit Turn",
        "BTN_END_SESSION": "End Session and Summarize",
        "REVIEW_TAB_INTRO": """
### Review your history

Browse saved question rows from past sessions. Use the filters to narrow what you see, then **Refresh Review Rows** to load **Recent Sessions** and **Matched Rows**. If the list looks empty, adjust filters or complete a session first.

The **Review Assistant** answers natural-language questions about your filtered history—for example patterns in weak areas or themes across sessions.
""",
        "REVIEW_FILTERS_ACCORDION_LABEL": "Filter glossary · 篩選說明",
        "REVIEW_FILTERS_ACCORDION": """
#### Category filter

Topic bucket for stored items: scaling, database, performance, reliability, classic_design. Leave blank to include all categories.

#### Quality filter

How past answers were labeled: **strong**, **partial**, **weak**, or **off_topic**. Leave blank for any quality.

#### Session ID filter (optional)

Enter a positive integer (session id) to limit rows (and assistant context) to that session only. Leave empty for all sessions that match the other filters. Zero is treated as empty (all sessions).
""",
        "LABEL_CATEGORY_FILTER": "Category filter",
        "INFO_CATEGORY_FILTER": "Topic bucket; leave blank for all.",
        "LABEL_QUALITY_FILTER": "Quality filter",
        "INFO_QUALITY_FILTER": (
            "Past answer quality (strong, partial, weak, or off_topic); leave blank for all."
        ),
        "LABEL_SESSION_ID_FILTER": "Session ID filter (optional)",
        "PLACEHOLDER_SESSION_ID_FILTER": "e.g. 5 — leave empty for all sessions",
        "INFO_SESSION_ID_FILTER": "Optional positive integer; leave empty to include all sessions.",
        "MSG_INVALID_SESSION_ID_FILTER": "Session ID must be empty or a whole number greater than zero.",
        "REVIEW_ROW_QID": "Q#",
        "REVIEW_ROW_AT": "At",
        "REVIEW_ROW_SNIPPET": "Answer snippet",
        "BTN_REFRESH_REVIEW": "Refresh Review Rows",
        "LABEL_REVIEW_QUESTION": "Ask about your history",
        "PLACEHOLDER_REVIEW_QUESTION": "What are my recurring weak areas in caching discussions?",
        "INFO_REVIEW_QUESTION": "Ask in plain language; uses rows matching the filters above.",
        "BTN_ASK_REVIEW": "Ask Review Assistant",
        "HDR_SESSION_TYPE": "Session Type",
        "HDR_CURRENT_TIER": "Current Tier",
        "HDR_QUESTION_INTENSITY": "Question intensity",
        "INTENSITY_NA": "N/A",
        "HDR_INTERVIEW_STRICTNESS": "Interview strictness",
        "HDR_INITIAL_ARCHITECTURE": "Initial Architecture",
        "HDR_MERMAID_DIAGRAM": "Mermaid Diagram",
        "HDR_PROMPT": "Prompt",
        "HDR_INCIDENT_CLUE": "Incident Clue",
        "HDR_QUERY_CONTEXT": "Query Context",
        "TIER_NA": "N/A",
        "MSG_CLICK_START": "Click start to generate a scenario.",
        "MSG_START_SESSION_FIRST": "Start a session first.",
        "MSG_PROVIDE_ANSWER": "Please provide an answer before submitting.",
        "HDR_CURRENT_TIER_REPLY": "Current Tier",
        "MSG_SESSION_SUMMARY_TITLE": "Session Summary",
        "MSG_SESSION_RUBRIC_TITLE": "Session Rubric",
        "PRACTICE_PANEL_TITLE": "Practice suggestions",
        "PRACTICE_REC_SESSION_TYPE": "Suggested session type",
        "PRACTICE_REC_DOMAIN": "Suggested domain",
        "PRACTICE_DOMAIN_ANY": "(any)",
        "BTN_REFRESH_PRACTICE": "Refresh practice suggestions",
        "BTN_APPLY_RECOMMENDATION": "Apply recommendation",
        "MSG_START_BEFORE_SUMMARY": "Start and run a session before generating summary.",
        "REVIEW_SECTION_RECENT_SESSIONS": "Recent Sessions",
        "REVIEW_SECTION_MATCHED_ROWS": "Matched Rows",
        "REVIEW_ASSISTANT_TITLE": "Review Assistant",
        "REVIEW_MATCHED_ROWS_NOTE": "Matched historical rows",
        "MSG_ENTER_REVIEW_QUESTION": "Enter a review question first.",
    },
    "zh_TW": {
        "INTRO_MARKDOWN": """
# SysDesign Forge

在模擬面試中練習系統設計：取得情境、與 AI 引導者討論取捨，並可回顧過往作答。
""",
        "SESSION_TAB_LABEL": "Session · 工作階段",
        "REVIEW_TAB_LABEL": "Review · 複習",
        "SESSION_TAB_INTRO": """
### 使用方式

1. 選擇**工作階段類型**與選填的**領域**。依練習目標設定**題目強度**與**面試嚴格度**（**interview** 時題目強度為不適用）。
2. 點選**開始工作階段**以產生情境。
3. 閱讀背景、初始架構、Mermaid 圖與開場提示（事件或查詢複核類型可能還有額外脈絡）。
4. 在**你的回答**中輸入內容，再**提交回合**。可依需求重複多次。
5. 結束時點選**結束工作階段並產生摘要**以取得文字摘要。
""",
        "SESSION_SETTINGS_ACCORDION_LABEL": "What do these settings mean? · 這些設定代表什麼？",
        "SESSION_SETTINGS_ACCORDION": """
#### 工作階段類型

- **classic** — 典型綠地或棕地設計討論。
- **evolution** — 情境會依**規模階層**演進；標題中的**目前階層**顯示進度（其他類型不使用）。
- **incident** — 故障排除或事後檢討風格。可能出現**事件線索**；視為練習的一部分（可能刻意誤導）。
- **query_review** — 著重資料存取與查詢；相關時會出現**查詢脈絡**。
- **interview** — 從固定題庫**隨機**抽取常見系統設計面試題。**題目強度**不適用。

#### 領域（選填）

將情境收窄到該產品領域（例如支付或訊息）。留空則從題庫中任意領域挑選。

#### 題目強度

控制情境**廣度**與引導者**追問深度或複合度**。低：範圍收斂、一次一個追問；高：可含資深級探問與複合限制。**interview** 模式不使用（顯示為不適用）。

#### 面試嚴格度

引導者**挑戰程度**：低較像教練、中為平衡、高較接近嚴格模擬面試。此為**語氣與嚴謹度**，與題目強度不同。
""",
        "LABEL_LANGUAGE": "語言",
        "LANGUAGE_CHOICE_EN": "English",
        "LANGUAGE_CHOICE_ZH_TW": "繁體中文（台灣）",
        "LABEL_SESSION_TYPE": "工作階段類型",
        "INFO_SESSION_TYPE": "演練風格：階層演進僅適用 evolution；interview 從固定題庫抽題。",
        "LABEL_DOMAIN": "領域（選填）",
        "INFO_DOMAIN": "留空表示不限制領域。",
        "LABEL_QUESTION_INTENSITY": "題目強度",
        "INFO_QUESTION_INTENSITY": "情境範圍與追問深度。",
        "INFO_QUESTION_INTENSITY_INTERVIEW": "interview 模式不適用 — 已停用題目強度。",
        "INFO_DOMAIN_INTERVIEW": "interview 不使用領域 — 題目由固定題庫決定。",
        "LABEL_INTERVIEW_STRICTNESS": "面試嚴格度",
        "INFO_INTERVIEW_STRICTNESS": "引導者挑戰力度；與題目強度不同。",
        "BTN_START_SESSION": "開始工作階段",
        "SCENARIO_PLACEHOLDER": "點選開始以產生情境。",
        "LABEL_YOUR_ANSWER": "你的回答",
        "PLACEHOLDER_YOUR_ANSWER": "請輸入診斷或設計決策……",
        "INFO_YOUR_ANSWER": "本回合的設計推理或診斷。",
        "BTN_SUBMIT_TURN": "提交回合",
        "BTN_END_SESSION": "結束工作階段並產生摘要",
        "REVIEW_TAB_INTRO": """
### 複習紀錄

瀏覽過去工作階段儲存的題目列。使用篩選縮小範圍後，**重新整理複習列**以載入**近期工作階段**與**符合列**。若為空，請調整篩選或先完成一場工作階段。

**複習助理**會依篩選後的紀錄回答自然語言問題，例如弱點模式或跨場主題。
""",
        "REVIEW_FILTERS_ACCORDION_LABEL": "Filter glossary · 篩選說明",
        "REVIEW_FILTERS_ACCORDION": """
#### 類別篩選

儲存項目的主題分類：scaling、database、performance、reliability、classic_design。留空表示全部。

#### 品質篩選

過往作答標記：**strong**、**partial**、**weak**、**off_topic**。留空表示不限。

#### 工作階段 ID 篩選（選填）

輸入正整數（工作階段 id）以僅限該工作階段的列（與助理脈絡）。留空表示依其他篩選符合的全部工作階段。輸入 0 視同留空（全部）。
""",
        "LABEL_CATEGORY_FILTER": "類別篩選",
        "INFO_CATEGORY_FILTER": "主題分類；留空為全部。",
        "LABEL_QUALITY_FILTER": "品質篩選",
        "INFO_QUALITY_FILTER": "過往作答品質（strong、partial、weak、off_topic）；留空為全部。",
        "LABEL_SESSION_ID_FILTER": "工作階段 ID 篩選（選填）",
        "PLACEHOLDER_SESSION_ID_FILTER": "例：5 — 留空表示全部工作階段",
        "INFO_SESSION_ID_FILTER": "選填正整數；留空表示包含全部工作階段。",
        "MSG_INVALID_SESSION_ID_FILTER": "工作階段 ID 須為空或大於零的整數。",
        "REVIEW_ROW_QID": "Q#",
        "REVIEW_ROW_AT": "時間",
        "REVIEW_ROW_SNIPPET": "作答摘錄",
        "BTN_REFRESH_REVIEW": "重新整理複習列",
        "LABEL_REVIEW_QUESTION": "向紀錄提問",
        "PLACEHOLDER_REVIEW_QUESTION": "我在快取討論中反覆出現的弱點是什麼？",
        "INFO_REVIEW_QUESTION": "以自然語言提問；使用上方篩選符合的列。",
        "BTN_ASK_REVIEW": "詢問複習助理",
        "HDR_SESSION_TYPE": "工作階段類型",
        "HDR_CURRENT_TIER": "目前階層",
        "HDR_QUESTION_INTENSITY": "題目強度",
        "INTENSITY_NA": "不適用",
        "HDR_INTERVIEW_STRICTNESS": "面試嚴格度",
        "HDR_INITIAL_ARCHITECTURE": "初始架構",
        "HDR_MERMAID_DIAGRAM": "Mermaid 圖",
        "HDR_PROMPT": "提示",
        "HDR_INCIDENT_CLUE": "事件線索",
        "HDR_QUERY_CONTEXT": "查詢脈絡",
        "TIER_NA": "不適用",
        "MSG_CLICK_START": "點選開始以產生情境。",
        "MSG_START_SESSION_FIRST": "請先開始工作階段。",
        "MSG_PROVIDE_ANSWER": "提交前請先輸入回答。",
        "HDR_CURRENT_TIER_REPLY": "目前階層",
        "MSG_SESSION_SUMMARY_TITLE": "工作階段摘要",
        "MSG_SESSION_RUBRIC_TITLE": "工作階段評分表",
        "PRACTICE_PANEL_TITLE": "練習建議",
        "PRACTICE_REC_SESSION_TYPE": "建議工作階段類型",
        "PRACTICE_REC_DOMAIN": "建議領域",
        "PRACTICE_DOMAIN_ANY": "（不限）",
        "BTN_REFRESH_PRACTICE": "重新整理練習建議",
        "BTN_APPLY_RECOMMENDATION": "套用建議",
        "MSG_START_BEFORE_SUMMARY": "請先開始並進行工作階段再產生摘要。",
        "REVIEW_SECTION_RECENT_SESSIONS": "近期工作階段",
        "REVIEW_SECTION_MATCHED_ROWS": "符合列",
        "REVIEW_ASSISTANT_TITLE": "複習助理",
        "REVIEW_MATCHED_ROWS_NOTE": "符合的歷史列數",
        "MSG_ENTER_REVIEW_QUESTION": "請先輸入複習問題。",
    },
}


def normalize_locale(raw: str) -> str:
    """Map env or user input to a supported locale code."""
    v = (raw or "").strip().replace("-", "_")
    if not v:
        return "en"
    lower = v.lower()
    if lower in ("zh_tw", "zhtw"):
        return "zh_TW"
    if lower == "en":
        return "en"
    return "en"


def gettext(locale: str, key: str) -> str:
    """Return translated string; fall back to English, then to key."""
    loc = normalize_locale(locale)
    table = _STRINGS.get(loc) or _STRINGS["en"]
    if key in table:
        return table[key]
    return _STRINGS["en"].get(key, key)


def scenario_placeholder_values() -> frozenset[str]:
    """All empty-state scenario markdown strings across locales."""
    return frozenset(gettext(loc, "SCENARIO_PLACEHOLDER") for loc in SUPPORTED_LOCALES)


def is_scenario_empty_placeholder(value: str | None) -> bool:
    if value is None:
        return True
    s = value.strip()
    if not s:
        return True
    return s in scenario_placeholder_values()
