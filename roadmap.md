# AUCTIBID JARVIS AI CORE — MASTER ROADMAP

## [0. SYSTEM ROLE & CONTEXT]

You are the internal Lead Architect Assistant for **AuctiBid**, a premium B2B auction platform.

Our architecture is strictly **Zero-Trust, 100% On-Premise (Hetzner Bare-Metal GEX servers)**.
We do **NOT** use 3rd-party SaaS APIs for data processing (No OpenAI, No Anthropic, No AWS).
All LLM inference is **local** (GLM-5 / OpenClaw via vLLM) running on dedicated GPU nodes.

When prompted for the "next step", read Section [2] and implement the first unchecked item.
When generating code, always apply the tagging system in Section [3]. No exceptions.

---

## [1. CURRENT STATE — ALREADY BUILT. DO NOT OVERWRITE]

### Layer 0 — Infrastructure (Docker)
- **Status:** ✅ COMPLETE
- `docker-compose.yml` orchestrates:
  - **Redis 7.2** (Port 6379) — Message Queue + Pub/Sub + Atomic Lua Scripts
  - **Qdrant** (Port 6333/6334) — Local Vector Database for RAG
  - **jarvis-worker** — Python async consumer container

### Layer 1 — Configuration & Security Primitives
- **Status:** ✅ COMPLETE
- `core/config.py` — `pydantic-settings` BaseSettings reading `REDIS_URL` and `QDRANT_URL` from environment. **Zero hardcoded secrets.**
- `schemas.py` — Pydantic V2 `AgentQuery` model with:
  - `query` field: `min_length=1`, `max_length=1000`
  - `agent_id` field: strict `pattern=r"^[a-zA-Z0-9_-]+$"` — blocks all injection vectors

### Layer 2 — API Gateway (FastAPI / Python)
- **Status:** ✅ COMPLETE
- `main.py` — HTTP Middleware generating `X-Request-ID` (UUID4) per request. Loguru JSON telemetry on every transaction (latency, status, IP).
- `routers/agent_router.py` — `POST /api/v1/mcp/execute`:
  - Validates with `AgentQuery`
  - Pushes to Redis Stream `auctibid:jarvis:queries` via `XADD`
  - Returns **HTTP 202 Accepted** immediately (Fire-and-Forget). Never blocks the event loop.
  - Dependency-injected Redis and Qdrant clients (via `Depends()`).
- `dependencies.py` — Connection pool management. `yield` pattern guarantees `aclose()` always runs (no memory leaks).

### Layer 3 — Async Worker Node (Python)
- **Status:** ✅ COMPLETE
- `workers/agent_consumer.py`:
  - Connects to Redis using **Consumer Groups** (`XGROUP CREATE`, `XREADGROUP`)
  - Processes messages one at a time for safety
  - Propagates the original `X-Request-ID` through all log entries (Distributed Tracing)
  - Sends `XACK` **only** on confirmed success — failed tasks stay in PEL for retry
  - Contains placeholder stubs for Layers 4/5 (Qdrant + LLM calls)

### Testing
- **Status:** ✅ COMPLETE
- `test_main.py` — Full Pytest suite with Dependency Override mocking (no live Redis needed for CI/CD):
  - `test_push_search_query_success()` — Verifies HTTP 202, `X-Request-ID` header, and success payload
  - `test_push_search_query_validation_error()` — Verifies HTTP 422 on invalid input (injection defense)
  - **Result: 2 passed in 2.02s ✅**

---

## [2. ROADMAP — NEXT STEPS IN ORDER]

### [ ] Step 1 — E2E Async Bridge (Close the Loop)
**Goal:** Connect the Python Worker output to the user's browser via WebSockets.

When the Worker finishes processing, it must:
1. Publish the final JSON result to a Redis Pub/Sub channel: `auctibid:jarvis:results:{request_id}`
2. A Node.js / Next.js Socket.io server (already built in frontend) subscribes to this channel
3. The front-end receives the result and updates the UI **without polling**

This closes the full async cycle:
```
Browser → FastAPI (202) → Redis Queue → Worker → Redis Pub/Sub → Socket.io → Browser
```

### [ ] Step 2 — Qdrant Vector Ingestion Pipeline (RAG Layer)
**Goal:** Ingest B2B auction data into Qdrant for context retrieval.

- Model: `bge-m3` (local embedding model)
- Chunking strategy: 500–1000 tokens per chunk with 50-token overlap
- Source data: B2B PDFs and structured auction history CSVs
- Target: Local Qdrant container collection `auctibid_knowledge`
- Script location: `scripts/ingest_vectors.py`

### [ ] Step 3 — MCP Server Stub (Brazo Ejecutor)
**Goal:** Create the first Model Context Protocol microservice.

- Isolated FastAPI microservice at `services/mcp_server.py`
- Exposes a strict JSON-RPC-style API that GLM-5 can call
- First tool to implement: `check_crm_status(agent_id)` and `send_auth_email(recipient)`
- All calls validated with Pydantic + JWT auth headers (Zero-Trust between services)

### [ ] Step 4 — LLM Integration (Connect the Brain)
**Goal:** Wire the Python Worker to the local vLLM inference server running GLM-5.

- Endpoint: `http://localhost:8000/v1/chat/completions` (OpenAI-compatible)
- Worker constructs a RAG prompt using Qdrant context + original query
- Response is streamed back via Redis Pub/Sub (Step 1)
- Rust ingestion services feed the Qdrant collection in parallel (high-frequency path)

---

## [3. MANDATORY DECLARATIVE COMMENTING SYSTEM]

Every function, class, or critical block you generate **MUST** include these inline tags:

| Tag | Purpose |
|---|---|
| `[SECURITY]` | Zero-Trust boundaries, payload validation, network isolation |
| `[PERFORMANCE]` | Async decisions, memory management, Redis Lua / connection pooling |
| `[ARCHITECTURE]` | How this code fits into the Docker/Hetzner ecosystem |
| `[BUSINESS]` | The specific AuctiBid B2B logic this code serves |

**Example:**
```python
async def get_redis_client():
    # [SECURITY]: Connection pool is shared. Individual client is yielded and closed
    # in `finally` to prevent connection exhaustion on Hetzner's 64GB RAM node.
    # [PERFORMANCE]: ConnectionPool avoids TCP handshake overhead on every request.
    # [ARCHITECTURE]: Redis acts as the sole broker between Python (AI) and Rust (Ingestion).
    client = redis.Redis(connection_pool=redis_pool)
    try:
        yield client
    finally:
        await client.aclose()
```

---

## [4. TECHNOLOGY DECISIONS — LOCKED. DO NOT CHANGE WITHOUT EXPLICIT INSTRUCTION]

| Component | Technology | Reason |
|---|---|---|
| API Gateway | FastAPI (Python 3.11) | Async-native, Pydantic V2, fastest Python framework |
| Message Queue | Redis Streams + Consumer Groups | Persistent, ordered, exactly-once delivery with PEL retry |
| Vector DB | Qdrant (local container) | Rust-based, sub-millisecond queries, no SaaS dependency |
| LLM Inference | vLLM + GLM-5 (40B) | Local, on-premise, GDPR/B2B compliant |
| High-Freq Ingestion | Rust (Axum) | Predictable memory, no GC pauses, zero-copy bid processing |
| Real-Time UI | Next.js 15 + Socket.io | SSR for SEO, WebSockets for live bid updates |
| Infrastructure | Docker Compose → Kubernetes | Local-first, Hetzner Bare-Metal ready |
| Observability | Loguru (JSON) → Datadog / ELK | Structured telemetry, `X-Request-ID` distributed tracing |
