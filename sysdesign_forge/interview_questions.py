"""Curated canonical system design interview questions (in-repo bank).

Used by ``interview`` session type so the model does not invent question topics.
"""

from __future__ import annotations

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class InterviewQuestion:
    """One standard interview prompt with fallback scenario fields."""

    id: str
    title: str
    domain: str
    category: str
    backstory: str
    opening_prompt: str
    initial_architecture_text: str
    mermaid_diagram: str


_CANONICAL_INTERVIEW_QUESTIONS: tuple[InterviewQuestion, ...] = (
    # ------------------------------------------------------------------ #
    # Infrastructure                                                       #
    # ------------------------------------------------------------------ #
    InterviewQuestion(
        id="url_shortener",
        title="URL shortener",
        domain="infrastructure",
        category="networking",
        backstory=(
            "A product team needs a URL shortening service for marketing campaigns and deep links."
        ),
        opening_prompt=(
            "Design a URL shortening service like bit.ly: create short aliases, resolve redirects "
            "at scale, and handle analytics basics."
        ),
        initial_architecture_text=(
            "A single API service stores full URL and short code in one PostgreSQL table; redirects "
            "hit the DB on every request."
        ),
        mermaid_diagram=(
            "Clients -> [API] -> [PostgreSQL]\n"
            "           \\-> [Redirect handler]"
        ),
    ),
    InterviewQuestion(
        id="web_crawler",
        title="Web crawler",
        domain="infrastructure",
        category="queues",
        backstory=(
            "A search indexing team needs to crawl billions of pages continuously "
            "while respecting robots.txt and avoiding duplicate work."
        ),
        opening_prompt=(
            "Design a distributed web crawler: URL frontier, politeness controls, "
            "deduplication, and raw page storage."
        ),
        initial_architecture_text=(
            "Single queue feeds a pool of workers; URL frontier tracked in PostgreSQL; "
            "raw pages written to object storage."
        ),
        mermaid_diagram=(
            "Scheduler -> [Queue] -> [Workers] -> [Object Store]\n"
            "              \\-> [URL Frontier DB]\n"
            "              \\-> [Robots cache]"
        ),
    ),
    InterviewQuestion(
        id="job_scheduler",
        title="Distributed job scheduler",
        domain="infrastructure",
        category="queues",
        backstory=(
            "A platform team needs to run millions of cron-like tasks per day across "
            "a fleet of workers with exactly-once semantics and failure recovery."
        ),
        opening_prompt=(
            "Design a distributed job scheduler: task definition, scheduling guarantees, "
            "worker assignment, retries, and observability."
        ),
        initial_architecture_text=(
            "A single scheduler process reads a cron table in PostgreSQL and forks jobs "
            "directly; no retry logic; failures are silently dropped."
        ),
        mermaid_diagram=(
            "Cron table -> [Scheduler] -> [Workers]\n"
            "                          \\-> [PostgreSQL job log]"
        ),
    ),
    # ------------------------------------------------------------------ #
    # Storage                                                              #
    # ------------------------------------------------------------------ #
    InterviewQuestion(
        id="pastebin",
        title="Pastebin",
        domain="storage",
        category="database",
        backstory=(
            "Users paste text snippets and share read-only links; "
            "retention policies and abuse prevention are concerns."
        ),
        opening_prompt=(
            "Design Pastebin: store arbitrary text blobs, serve by id, and enforce expiration."
        ),
        initial_architecture_text=(
            "Monolith writes blobs to object storage; metadata (id, TTL, owner) in PostgreSQL."
        ),
        mermaid_diagram=(
            "Clients -> [Web] -> [PostgreSQL]\n"
            "                \\-> [Object Store]"
        ),
    ),
    InterviewQuestion(
        id="file_sync_dropbox",
        title="Dropbox / file sync",
        domain="storage",
        category="reliability",
        backstory=(
            "A file sync product needs to keep files consistent across multiple devices "
            "with conflict handling and support for large blobs."
        ),
        opening_prompt=(
            "Design a file sync service like Dropbox: metadata management, "
            "chunked uploads, delta sync, and conflict resolution."
        ),
        initial_architecture_text=(
            "Metadata stored in PostgreSQL; file chunks in object storage; "
            "clients upload full files on every change."
        ),
        mermaid_diagram=(
            "Clients -> [API] -> [Metadata DB]\n"
            "           \\-> [Chunk store]"
        ),
    ),
    InterviewQuestion(
        id="object_storage",
        title="Object storage (S3-like)",
        domain="storage",
        category="reliability",
        backstory=(
            "A cloud platform team needs to build a durable, scalable object store "
            "supporting PUT/GET/DELETE with high availability and eventual consistency."
        ),
        opening_prompt=(
            "Design an S3-like object storage system: data placement, replication, "
            "metadata indexing, and failure recovery."
        ),
        initial_architecture_text=(
            "Single region; objects written to one storage node; metadata in a central DB; "
            "no replication or erasure coding."
        ),
        mermaid_diagram=(
            "Clients -> [API Gateway] -> [Metadata DB]\n"
            "                        \\-> [Storage nodes]"
        ),
    ),
    # ------------------------------------------------------------------ #
    # Database / Caching                                                   #
    # ------------------------------------------------------------------ #
    InterviewQuestion(
        id="distributed_cache",
        title="Distributed cache",
        domain="caching",
        category="caching",
        backstory=(
            "A platform team needs a horizontally scalable in-memory key-value layer "
            "for sub-millisecond reads with TTL and eviction support."
        ),
        opening_prompt=(
            "Design a distributed in-memory cache: sharding strategy, eviction policy, "
            "replication, and consistency model."
        ),
        initial_architecture_text=(
            "Client-side consistent hashing routes to cache nodes; "
            "async replication to a secondary; no eviction policy defined."
        ),
        mermaid_diagram=(
            "Clients -> [Router] -> [Cache nodes]\n"
            "              \\-> [Gossip / config]"
        ),
    ),
    InterviewQuestion(
        id="key_value_store",
        title="Key-value store (Dynamo-like)",
        domain="database",
        category="consistency",
        backstory=(
            "A storage team needs to build a Dynamo-style distributed KV store "
            "with tunable consistency, partitioning, and hinted handoff."
        ),
        opening_prompt=(
            "Design a distributed key-value store: partitioning scheme, replication, "
            "consistency model, and partition tolerance strategy."
        ),
        initial_architecture_text=(
            "Single-region prototype with one leader per partition and synchronous replication; "
            "no hinted handoff or anti-entropy."
        ),
        mermaid_diagram=(
            "Client -> [Router] -> [Partition leaders] -> [Replicas]"
        ),
    ),
    # ------------------------------------------------------------------ #
    # Messaging                                                            #
    # ------------------------------------------------------------------ #
    InterviewQuestion(
        id="chat_whatsapp",
        title="Chat / messaging",
        domain="messaging",
        category="reliability",
        backstory=(
            "A messaging product needs 1:1 and small group chat with "
            "delivery receipts, read receipts, and presence indicators."
        ),
        opening_prompt=(
            "Design a WhatsApp-style messaging system: message delivery, "
            "ordering guarantees, and online presence."
        ),
        initial_architecture_text=(
            "Clients connect to edge gateways over WebSocket; "
            "messages stored per conversation in PostgreSQL; no offline queue."
        ),
        mermaid_diagram=(
            "Mobile -> [Gateway] -> [Message Service] -> [PostgreSQL]"
        ),
    ),
    InterviewQuestion(
        id="notification_system",
        title="Notification system",
        domain="messaging",
        category="queues",
        backstory=(
            "A platform team needs to deliver push, email, and SMS notifications "
            "at scale with per-user preferences and at-least-once guarantees."
        ),
        opening_prompt=(
            "Design a notification system: event ingestion, fan-out, "
            "template rendering, delivery retries, and user preference enforcement."
        ),
        initial_architecture_text=(
            "App events go directly to provider SDKs in-process; "
            "no queue, no retry logic, no preference checks."
        ),
        mermaid_diagram=(
            "App -> [Ingest] -> [Queue] -> [Workers] -> [Providers]\n"
            "                                       \\-> [PostgreSQL prefs]"
        ),
    ),
    # ------------------------------------------------------------------ #
    # API / Networking                                                     #
    # ------------------------------------------------------------------ #
    InterviewQuestion(
        id="rate_limiter",
        title="Distributed rate limiter",
        domain="api",
        category="consistency",
        backstory=(
            "A platform team needs to protect APIs from abuse with per-user "
            "and per-IP rate limits enforced globally across edge nodes."
        ),
        opening_prompt=(
            "Design a distributed rate limiter: algorithm choice (token bucket or sliding window), "
            "global state synchronisation, and failure behavior."
        ),
        initial_architecture_text=(
            "Each edge node counts requests in local memory; "
            "limits reset on process restart; no cross-node coordination."
        ),
        mermaid_diagram=(
            "Clients -> [Edge nodes] -> [Redis cluster]\n"
            "                       \\-> [Config service]"
        ),
    ),
    # ------------------------------------------------------------------ #
    # Search                                                               #
    # ------------------------------------------------------------------ #
    InterviewQuestion(
        id="search_autocomplete",
        title="Typeahead / search suggestions",
        domain="search",
        category="performance",
        backstory=(
            "A search team needs low-latency prefix suggestions as users type, "
            "with personalisation and freshness constraints on a large corpus."
        ),
        opening_prompt=(
            "Design a typeahead search system: prefix indexing, candidate ranking, "
            "freshness pipeline, and latency budget."
        ),
        initial_architecture_text=(
            "Inverted index rebuilt nightly offline; "
            "API serves top-k results from a Redis cache on each request."
        ),
        mermaid_diagram=(
            "Client -> [Suggest API] -> [Redis cache]\n"
            "                       \\-> [Offline index builder]"
        ),
    ),
    InterviewQuestion(
        id="search_engine",
        title="Search engine (document search)",
        domain="search",
        category="performance",
        backstory=(
            "A product team needs full-text search over a corpus of tens of millions "
            "of documents with relevance ranking and near-realtime index updates."
        ),
        opening_prompt=(
            "Design a document search engine: indexing pipeline, query execution, "
            "relevance ranking, and index freshness."
        ),
        initial_architecture_text=(
            "Documents written to PostgreSQL full-text index; "
            "queries run as sequential scans with ILIKE; ranking is chronological only."
        ),
        mermaid_diagram=(
            "Ingest -> [Index pipeline] -> [Inverted index]\n"
            "Client -> [Query service] -> [Inverted index]\n"
            "                         \\-> [Ranking model]"
        ),
    ),
    # ------------------------------------------------------------------ #
    # Social media                                                         #
    # ------------------------------------------------------------------ #
    InterviewQuestion(
        id="news_feed",
        title="News feed (Twitter-like)",
        domain="social media",
        category="scaling",
        backstory=(
            "A social platform needs a home timeline and posting feature; "
            "fan-out strategy under a skewed follower graph is the core tension."
        ),
        opening_prompt=(
            "Design a Twitter-like feed: post ingestion, timeline read path, "
            "and fan-out strategy for both celebrity and normal accounts."
        ),
        initial_architecture_text=(
            "Monolith with a relational posts table; "
            "timeline reads join across the follow graph on every request."
        ),
        mermaid_diagram=(
            "Clients -> [API] -> [PostgreSQL posts]\n"
            "                \\-> [Follow graph]\n"
            "                \\-> [Blob store for media]"
        ),
    ),
    InterviewQuestion(
        id="instagram",
        title="Instagram (photo sharing)",
        domain="social media",
        category="scaling",
        backstory=(
            "A photo sharing product needs media upload, feed generation, "
            "and social graph management at hundreds of millions of users."
        ),
        opening_prompt=(
            "Design Instagram: media upload and storage, feed generation, "
            "and social graph at scale."
        ),
        initial_architecture_text=(
            "Monolith handles upload and feed; images served via CDN; "
            "relational core for users, follows, and likes."
        ),
        mermaid_diagram=(
            "Apps -> [API] -> [PostgreSQL]\n"
            "      \\-> [CDN] <- [Object storage]"
        ),
    ),
    # ------------------------------------------------------------------ #
    # Media                                                                #
    # ------------------------------------------------------------------ #
    InterviewQuestion(
        id="video_netflix",
        title="Video streaming (Netflix-like)",
        domain="media",
        category="performance",
        backstory=(
            "A streaming platform needs on-demand video with catalog browsing, "
            "transcoding pipeline, and adaptive bitrate playback globally."
        ),
        opening_prompt=(
            "Design a video streaming platform: upload and transcoding pipeline, "
            "catalog service, CDN strategy, and adaptive playback."
        ),
        initial_architecture_text=(
            "Origin stores raw uploads; a CDN serves pre-encoded segments; "
            "catalog and user state in a relational DB."
        ),
        mermaid_diagram=(
            "Clients -> [CDN] <- [Origin / Encoder]\n"
            "        \\-> [API] -> [PostgreSQL]"
        ),
    ),
    # ------------------------------------------------------------------ #
    # Rideshare / Location                                                 #
    # ------------------------------------------------------------------ #
    InterviewQuestion(
        id="ride_hailing",
        title="Ride hailing (Uber-like)",
        domain="rideshare",
        category="networking",
        backstory=(
            "A rideshare product needs to match riders to nearby drivers in real time "
            "with dynamic pricing and live location tracking."
        ),
        opening_prompt=(
            "Design a ride-hailing system: driver-rider matching, dynamic pricing, "
            "and real-time location updates."
        ),
        initial_architecture_text=(
            "Monolith handles matching and pricing; "
            "driver locations polled from Redis; trip state in PostgreSQL."
        ),
        mermaid_diagram=(
            "Rider/Driver apps -> [API] -> [PostgreSQL]\n"
            "                          \\-> [Redis location]"
        ),
    ),
    InterviewQuestion(
        id="proximity_service",
        title="Proximity service (Yelp-like)",
        domain="location",
        category="networking",
        backstory=(
            "A local discovery product needs to return nearby businesses ranked by "
            "distance and rating with low latency across a global dataset."
        ),
        opening_prompt=(
            "Design a proximity search service: geospatial indexing, radius queries, "
            "ranking, and cache strategy."
        ),
        initial_architecture_text=(
            "Business records in PostgreSQL with lat/lng columns; "
            "radius queries use a sequential scan with Haversine filter."
        ),
        mermaid_diagram=(
            "Client -> [Search API] -> [PostgreSQL + geo index]\n"
            "                      \\-> [Cache]"
        ),
    ),
    # ------------------------------------------------------------------ #
    # E-commerce                                                           #
    # ------------------------------------------------------------------ #
    InterviewQuestion(
        id="ticket_booking",
        title="Ticket booking (high contention)",
        domain="ecommerce",
        category="database",
        backstory=(
            "An events platform sees thundering-herd demand for popular events; "
            "seat hold contention and payment completion are the core problems."
        ),
        opening_prompt=(
            "Design a ticket booking system: inventory management, short-lived seat holds, "
            "payment integration, and contention handling."
        ),
        initial_architecture_text=(
            "Relational inventory table; seat holds stored as rows with a TTL column; "
            "a background job expires them; checkout calls an external payment API."
        ),
        mermaid_diagram=(
            "Users -> [API] -> [PostgreSQL inventory]\n"
            "              \\-> [Redis holds] -> [Payment API]"
        ),
    ),
    # ------------------------------------------------------------------ #
    # Payments                                                             #
    # ------------------------------------------------------------------ #
    InterviewQuestion(
        id="payment_ledger",
        title="Payment ledger",
        domain="payments",
        category="reliability",
        backstory=(
            "A fintech product needs a double-entry ledger with idempotent transfers, "
            "audit trail, and downstream reconciliation."
        ),
        opening_prompt=(
            "Design a payments ledger: idempotent transfer semantics, double-entry bookkeeping, "
            "auditing, and downstream event delivery."
        ),
        initial_architecture_text=(
            "Single PostgreSQL DB with strong consistency; "
            "outbox table feeds downstream consumers."
        ),
        mermaid_diagram=(
            "API -> [Ledger DB] -> [Outbox] -> [Consumers]"
        ),
    ),
    # ------------------------------------------------------------------ #
    # Collaboration                                                        #
    # ------------------------------------------------------------------ #
    InterviewQuestion(
        id="google_docs",
        title="Collaborative document editor (Google Docs-like)",
        domain="collaboration",
        category="consistency",
        backstory=(
            "A productivity product needs real-time collaborative editing "
            "with presence awareness and conflict-free concurrent updates."
        ),
        opening_prompt=(
            "Design a collaborative document editor: concurrency model (OT or CRDT), "
            "real-time sync, presence, and persistence."
        ),
        initial_architecture_text=(
            "Central document service accepts sequential writes; "
            "clients poll for changes every two seconds; no conflict resolution."
        ),
        mermaid_diagram=(
            "Browsers <-> [WS gateway] <-> [Doc service] -> [Store]"
        ),
    ),
    # ------------------------------------------------------------------ #
    # Analytics                                                            #
    # ------------------------------------------------------------------ #
    InterviewQuestion(
        id="ad_click_aggregator",
        title="Ad click aggregator",
        domain="analytics",
        category="scaling",
        backstory=(
            "An ad platform needs to count click events in near-realtime "
            "for billing and reporting across billions of daily events."
        ),
        opening_prompt=(
            "Design an ad click aggregation system: event ingestion, "
            "stream processing, aggregation windows, and query serving."
        ),
        initial_architecture_text=(
            "Click events written directly to PostgreSQL; "
            "reports run as full-table COUNT queries at request time."
        ),
        mermaid_diagram=(
            "Ad servers -> [Ingest API] -> [Stream processor]\n"
            "                          \\-> [Aggregation store]\n"
            "Reporting   -> [Query API] -> [Aggregation store]"
        ),
    ),
    InterviewQuestion(
        id="leaderboard",
        title="Real-time leaderboard",
        domain="analytics",
        category="scaling",
        backstory=(
            "A gaming platform needs a global leaderboard that reflects score updates "
            "within seconds and serves ranked queries at high read throughput."
        ),
        opening_prompt=(
            "Design a real-time leaderboard: score ingestion, rank computation, "
            "read path, and consistency trade-offs."
        ),
        initial_architecture_text=(
            "Scores written to PostgreSQL; rank computed with ORDER BY on every read; "
            "no caching; leaderboard pages timeout under load."
        ),
        mermaid_diagram=(
            "Game servers -> [Score API] -> [PostgreSQL]\n"
            "Clients      -> [Rank API]  -> [PostgreSQL]"
        ),
    ),
)


def all_interview_questions() -> tuple[InterviewQuestion, ...]:
    """Return the full curated bank (immutable)."""
    return _CANONICAL_INTERVIEW_QUESTIONS


def pick_random_interview_question(
    exclude_ids: set[str] | None = None,
) -> InterviewQuestion:
    """Randomly select one canonical interview question, optionally excluding seen ids."""
    pool = (
        [q for q in _CANONICAL_INTERVIEW_QUESTIONS if q.id not in exclude_ids]
        if exclude_ids
        else list(_CANONICAL_INTERVIEW_QUESTIONS)
    )
    if not pool:
        pool = list(_CANONICAL_INTERVIEW_QUESTIONS)
    return random.choice(pool)


def get_interview_question_by_id(question_id: str) -> InterviewQuestion | None:
    """Return a question by id, or None if unknown."""
    key = (question_id or "").strip().lower()
    for q in _CANONICAL_INTERVIEW_QUESTIONS:
        if q.id == key:
            return q
    return None