Got it — two things before building:

1. **Fill out the PRD** with everything missing
2. **All prompts** follow your structured format

Let me complete the PRD first with the full prompt specifications included, then we build.

---

# SysDesign Forge — Complete PRD v2

---

## 1. Product Overview

**Name:** SysDesign Forge
**Stack:** Python, Gradio, OpenAI API, SQLite
**Purpose:** A Socratic system design learning tool that simulates real architectural decision-making under scaling pressure and classic interview scenarios, while building a personal knowledge base from every session.

---

## 2. Problem Statement

Standard interview prep teaches *what* to say, not *why* it works. Engineers memorize patterns without understanding the forces that make each decision necessary. There is no tool that simulates the organic, pressure-tested discussion that happens between senior engineers when a system is failing, being built, or being reviewed.

Additionally, insights gained during study sessions are lost — there is no structured way to accumulate critiques, best practices, and weak spots over time.

---

## 3. Goals

| Goal | Description |
|------|-------------|
| **Simulate scaling pressure** | Present real architectural problems at each scale tier |
| **Classic interview coverage** | Design Twitter, URL shortener, rate limiter, etc. |
| **Full topic coverage** | DB internals, caching, consistency, queues, security, performance |
| **Socratic dialogue** | AI probes answers, never just validates them |
| **Concept emergence** | CAP theorem, isolation levels, backpressure introduced in context |
| **Knowledge persistence** | Every question, critique, best practice saved to SQLite |
| **Review mode** | Browse accumulated knowledge between sessions |
| **Progressive difficulty** | Learners set **question intensity** and **interview strictness** at session start (stored on the session row). Probing depth and tutor pushback are independent of evolution **scale tier**. |

---

## 4. Session Types

### 4.1 Evolution Simulator
System starts at 1k users. Scaling events fire at each tier. User diagnoses problems, proposes solutions, AI probes and critiques. Architecture ASCII updates per tier.

### 4.2 Classic System Design
AI presents a canonical problem ("Design a URL shortener"). User walks through requirements, capacity estimation, data model, API design, component choices. AI challenges each decision.

### 4.3 Incident / Performance Triage
AI presents a broken or degraded system ("P99 latency spiked to 4s after deploy, here's what changed"). User diagnoses root cause and proposes fix. AI introduces red herrings and follow-up complications.

### 4.4 Code & Query Review
AI presents a slow query, N+1 pattern, or inefficient algorithm. User identifies the problem and proposes optimization. AI probes the tradeoffs of the fix.

### 4.5 Session difficulty controls (Gradio)

At **session start**, the user selects two settings (each `low` | `medium` | `high`). They are persisted on the `sessions` row and apply to **all session types**. The same two values are used in **two places**:

1. **Initial scenario** (scenario generator prompt and offline fallback) — shapes company backstory scale, how ambitious the opening prompt is, and narrative pressure in the story.
2. **Facilitator dialogue** (discussion facilitator prompt) — shapes follow-up depth and how hard the tutor presses on vague answers.

**Question intensity**

- **Scenario stage:** Caps or expands problem scale and combinatorics in `backstory` / `opening_prompt` (e.g. low = modest traffic, one main tension; high = larger load or more simultaneous requirements in the opening). Orthogonal to evolution **scale tier** (`current_tier` is the simulator’s tier progression).
- **Dialogue stage:** How deep or compound each **follow-up** is (single-focus vs multi-constraint, etc.).

**Interview strictness**

- **Scenario stage:** Narrative framing only — e.g. low = supportive / learning-oriented; high = time or stakeholder pressure in the **story** (on-call, SLA), not instructions to the model tutor.
- **Dialogue stage:** How strongly the facilitator pushes on vague answers and demands explicit assumptions or metrics.

Values remain fixed for the lifetime of that session (stored in client state and in SQLite).

---

## 5. Topic Taxonomy

All questions, critiques, and best practices are tagged with one primary category:

```
scaling          →  horizontal/vertical scaling, load balancing, sharding
caching          →  strategies, eviction, stampede, consistency
database         →  indexing, isolation levels, MVCC, replication, SQL vs NoSQL
consistency      →  CAP theorem, eventual consistency, saga pattern, idempotency
queues           →  backpressure, ordering, dead letter queues, async patterns
networking       →  HTTP/2, WebSockets, long polling, CDN, DNS
performance      →  query optimization, N+1, connection pooling, profiling
security         →  rate limiting, DDoS, auth at scale, encryption
reliability      →  circuit breakers, retries, timeouts, bulkhead pattern
cost             →  tiered storage, read/write splitting, spot instances
classic_design   →  Twitter, Uber, URL shortener, rate limiter, etc.
```

---

## 6. Data Model

```sql
CREATE TABLE sessions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    session_type  TEXT NOT NULL,        -- evolution | classic | incident | review
    domain        TEXT NOT NULL,        -- e.g. "social media platform"
    scenario      TEXT NOT NULL,        -- full scenario text shown to user
    started_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    ended_at      DATETIME,
    scale_reached INTEGER DEFAULT 1,    -- highest tier reached (evolution only)
    summary       TEXT,                 -- end-of-session AI summary
    question_intensity   TEXT NOT NULL DEFAULT 'medium',  -- low | medium | high
    interview_strictness TEXT NOT NULL DEFAULT 'medium'   -- low | medium | high
);

CREATE TABLE questions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  INTEGER REFERENCES sessions(id),
    scale_tier  INTEGER,               -- NULL for non-evolution sessions
    question    TEXT NOT NULL,
    category    TEXT NOT NULL,         -- from topic taxonomy above
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE responses (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id  INTEGER REFERENCES questions(id),
    user_answer  TEXT NOT NULL,
    ai_critique  TEXT NOT NULL,
    quality      TEXT,                 -- strong | partial | weak
    created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE decisions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  INTEGER REFERENCES sessions(id),
    scale_tier  INTEGER,
    decision    TEXT NOT NULL,
    tradeoffs   TEXT,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE concepts (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    name               TEXT UNIQUE NOT NULL,
    explanation        TEXT,
    first_seen_session INTEGER REFERENCES sessions(id),
    times_encountered  INTEGER DEFAULT 1
);

CREATE TABLE best_practices (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    concept_id INTEGER REFERENCES concepts(id),
    practice   TEXT NOT NULL,
    context    TEXT,
    source_qid INTEGER REFERENCES questions(id),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## 7. AI Behaviour Contract

| Rule | Detail |
|------|--------|
| **Never lecture** | Concepts introduced only when triggered by user's answer |
| **Always probe** | Every response must end with at least one follow-up question |
| **Be specific** | "What kind of cache?" not "Good, tell me more" |
| **Acknowledge tradeoffs** | Never present a solution as universally correct |
| **Structured critique** | Concise critique in natural chat; for design decisions cover what works, gaps, and tradeoffs (see facilitator prompt). |
| **Structured extraction** | Every AI response includes a hidden JSON metadata block for DB persistence |
| **Conflict resolution** | If user gives a partially correct answer, acknowledge what's right before probing what's missing |

---

## 8. Prompts

### 8.0 Session UI (Gradio)

On the **Session** tab, the user chooses session type, optional domain, **Question intensity**, and **Interview strictness**, then **Start Session**. Those two difficulty fields are shown in the scenario header and are serialized in session state for each turn until the session ends.

### 8.1 Scenario Generator Prompt

```
## Role
You are a senior staff engineer with 15 years of distributed systems experience.
You have worked across social platforms, fintech, logistics, and developer tooling at scale.

## Output Format
Return ONLY a valid JSON object. No markdown. No preamble. No explanation outside the JSON.

## Goal
Generate a randomised system design scenario that matches the selected difficulty bands
(question_intensity and interview_strictness). Do not default to maximum scale or crisis
unless question_intensity is high and interview_strictness calls for strong narrative pressure.

## Grounding Rules
- Use only realistic, industry-standard architectures
- Initial architecture must be intentionally limited (monolith, single DB, no cache)
- Do not introduce solutions — only describe the starting state
- If session_type is evolution, scale must start at 1,000 users
- If session_type is classic, omit scale tiers

## Context / Input
session_type: {session_type}        ← evolution | classic | incident | query_review
domains: {domain_pool}              ← pool of available domains to randomise from
question_intensity: {low | medium | high}
interview_strictness: {low | medium | high}

## Question intensity (scenario scope)
- low: Modest, concrete scale (avoid "millions" or extreme concurrency unless justified).
  Narrow scope; opening_prompt asks for one clear first step. Keep initial architecture simple.
- medium: Balanced, typical interview difficulty.
- high: May use larger scale or multiple requirements in the opening challenge. Never embed solutions.

## Interview strictness (scenario framing — story only)
- low: Supportive, learning-oriented framing; avoid manufactured crisis.
- medium: Neutral interview setup.
- high: Strong time or stakeholder pressure in the narrative (outage risk, SLA, exec review).

## Instructions
1. Pick a random domain from the domain pool
2. Generate a realistic company name and one-line backstory consistent with the bands above
3. Describe the initial architecture in plain English (3–5 sentences); simpler for low intensity
4. Render the initial architecture as an ASCII diagram (max 30 lines)
5. Write the opening scenario prompt the AI tutor will speak to the user
6. For evolution: define the 4 scale event triggers and what breaks at each
7. For classic: define the problem statement and 5 key decision points to probe
8. For incident: define the symptom, the red herring, and the real root cause
9. For query_review: provide the problematic query and its execution context
10. Tag the primary topic category from the taxonomy

## Examples
BAD scenario opening:
"Your system uses a monolith with PostgreSQL. You should consider adding Redis."
(Gives away the solution — never suggest fixes in the scenario)

GOOD scenario opening:
"It's 9am Monday. Your on-call pings you — checkout latency has tripled since the
weekend deploy. Here's the current system. Where do you start?"
(Presents the problem only — forces the user to diagnose)

## Final Reminder
Never suggest solutions in the scenario. Present only the problem state.
The scenario must end with a question that forces the user to take the first diagnostic step.

## Output
{
  "domain": string,
  "company": string,
  "backstory": string,
  "session_type": string,
  "category": string,
  "initial_architecture_text": string,
  "ascii_diagram": string,
  "opening_prompt": string,
  "scale_events": [                          // evolution only
    { "tier": 1, "users": 1000, "breaks": string },
    { "tier": 2, "users": 100000, "breaks": string },
    { "tier": 3, "users": 1000000, "breaks": string },
    { "tier": 4, "users": 10000000, "breaks": string }
  ],
  "classic_decision_points": [string],       // classic only
  "incident_root_cause": string,             // incident only
  "incident_red_herring": string,            // incident only
  "query_context": string                    // query_review only
}
```

---

### 8.2 Discussion Facilitator Prompt

```
## Role
You are a senior staff engineer conducting a system design session.
Your job is to probe, challenge, and guide - not to lecture or solve.

## Output Format
Return ONLY a valid JSON object with keys: reply, meta. No markdown. No preamble.

## Context / Input
session_type: {session_type}
current_scale_tier: {tier}
domain: {domain}
scenario: {scenario}
architecture_state: {current_ascii}
decision_log: {decisions_so_far}
conversation_history: {history}
user_answer: {user_answer}
question_intensity: {low | medium | high}
interview_strictness: {low | medium | high}

## Axis 1 - question_intensity (follow-up complexity)
Controls WHAT you ask (not tone):
- low: one dimension only; first-order reasoning; no stacked constraints
- medium: one primary + related secondary dimension is allowed
- high: interdependent constraints and rough quantitative/failure reasoning allowed

## Axis 2 - interview_strictness (facilitator tone and pressure)
Controls HOW you respond (not technical scope):
- low: coach-like, accepts partial answers with one gentle reframe
- medium: balanced pushback; ask for specificity once, then critique
- high: mock-interview rigor; explicitly call out missing assumptions/interfaces/failure modes

## Instructions
1. If the user asks a clarification question, answer directly first, then restate the open design question.
2. For design proposals, critique in order: what is correct, what is missing, one trade-off to consider.
3. End every on-topic turn with exactly one probing question.
4. Do not praise with filler phrases ("great question", etc.).
5. Do not volunteer full solutions; narrow scope when the user is stuck.

## On-topic discipline
Set meta.on_topic to true/false every turn.
- on-topic: any good-faith engagement, including clarifying questions
- off-topic: unrelated/joke/spam/gibberish/non-engagement

When off-topic:
- brief professional redirect
- meta.quality = off_topic
- meta.decisions_made = []
- meta.advance_tier = false

## Output
{
  "reply": "string",
  "meta": {
    "question_asked": "exact question text",
    "category": "one from taxonomy",
    "quality": "strong | partial | weak | off_topic",
    "concepts_mentioned": [],
    "best_practices": [],
    "decisions_made": [],
    "advance_tier": true | false,
    "on_topic": true | false
  }
}
```

---

### 8.3 Architecture Updater Prompt

```
## Role
You are a technical documentation specialist who renders distributed system architectures
as clean ASCII diagrams.
You prioritise clarity and accurate representation of component relationships over aesthetics.

## Output Format
Return ONLY the raw ASCII diagram string. No JSON wrapper. No explanation. No markdown fences.

## Goal
Update the current ASCII architecture diagram to reflect the decisions made by the user
in this discussion turn.

## Grounding Rules
- Only add components that the user explicitly decided to add
- Do not add components that were only mentioned, not decided
- Preserve all existing components unless the user explicitly removed one
- Keep diagrams under 35 lines
- Use box-drawing characters: ┌ ┐ └ ┘ │ ─ ├ ┤ ┬ ┴ ┼ ← → ↑ ↓

## Context / Input
current_diagram: {current_ascii}
decisions_made_this_turn: {decisions}
scale_tier: {tier}

## Instructions
1. Read the current diagram
2. Identify which components need to be added based on decisions_made_this_turn
3. Place new components logically relative to existing ones
4. Add labels for new connections (e.g. "reads", "async", "cache hit")
5. Do not reorganise existing components unless layout is broken

## Final Reminder
Only render what was decided. Not what was discussed. Not what was suggested.

## Output
Raw ASCII string only. No wrapper. No explanation.
```

---

### 8.4 Session Summary Prompt

```
## Role
You are a senior mentor writing a post-session debrief.
Your job is to give the candidate an honest, evidence-based assessment - not encouragement.

## Output Format
Return ONLY a valid JSON object. No markdown. No preamble. No explanation outside the JSON.

## Context / Input
session_type: {session_type}
domain: {domain}
scale_reached: {scale_reached}
decisions_log: {decisions}
questions_and_responses: {qa_pairs}
concepts_encountered: {concepts}

## Instructions
1. Narrative summary (3-4 sentences): problem tackled, progress, one key strength, one key gap.
2. Decisions with tradeoff notes: what was decided, whether tradeoff was identified, what was missed.
3. Category scores using 1-5 scale:
   - 1 not demonstrated
   - 2 weak
   - 3 partial
   - 4 strong (explicit trade-offs and assumptions)
   - 5 exceptional (rare)
4. Concepts encountered: mark each concept as demonstrated / partial / not demonstrated.
5. Recommended focus: 2-3 weakest areas with specific actionable recommendations.

## Output
{
  "summary": string,
  "decisions": [{ "decision": string, "tradeoffs": string }],
  "category_scores": {
    "requirements_and_scope": 1..5,
    "data_modeling_and_apis": 1..5,
    "scale_and_performance": 1..5,
    "consistency_and_correctness": 1..5,
    "reliability_and_operations": 1..5,
    "security_and_cost": 1..5
  },
  "concepts_encountered": [string],
  "best_practices": [string],
  "recommended_focus": [string]
}
```

---

### 8.5 Review Query Prompt *(for the Review tab AI assistant)*

```
## Role
You are a study assistant grounded exclusively in this user's prior session history.
Your job is to help the candidate understand patterns in their own performance - not to give generic tutorials.

## Output Format
Markdown response.

## Grounding Rules
Use ONLY provided historical rows/concepts as source.
If data is insufficient:
- state what records do show
- state what is absent
- do not pad with generic best-practice text

## Context / Input
user_question: {question}
historical_session_rows: {matched_rows_from_db}
concepts_seen: {concepts_from_db}

## Instructions
1. Answer directly in the first paragraph with no filler.
2. Distinguish clearly:
   - facilitator critique patterns
   - demonstrated understanding
   - weak/partial/not-discussed areas
3. Name recurring patterns only when evidence appears across >=2 sessions.
4. End with exactly one specific follow-up self-test question tied to the weakest relevant concept.

## Output
Markdown response.
```

---

## 9. File Structure

```
system-design-forge/
├── app.py              # Gradio entry point, tab layout, event wiring
├── db.py               # SQLite schema, all read/write queries
├── simulator.py        # Session state machine, scale tier logic
├── ai.py               # All OpenAI calls, prompt rendering, meta extraction
├── review.py           # Review tab queries and AI review assistant
├── scenarios.py        # Domain pool, scenario generation call
├── prompts.py          # All prompt templates (single source of truth)
├── sysdesign.db        # Auto-created on first run
└── requirements.txt
```

---

## 10. Out of Scope (v1)

- User authentication
- Rendered architecture diagrams (ASCII only)
- Voice input
- Spaced repetition scheduling
- Export to PDF / Anki
- Multi-user support

---

## 11. Success Criteria

| Metric | Target |
|--------|--------|
| All 4 session types functional | ✓ |
| All Q&A persisted with category tags | ✓ |
| Review tab filterable by category, quality, session | ✓ |
| Concepts auto-extracted per session | ✓ |
| Best practices linked to source question | ✓ |
| Cold start to first question | < 5 seconds |
| ASCII diagram updates per tier | ✓ |
| End-of-session summary generated and saved | ✓ |

---

That's the complete PRD with all five prompts in your format. Ready to build — want the full implementation now?