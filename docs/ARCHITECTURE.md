# Evento – Architecture & Design Decisions

## 1. High-Level System Architecture

Evento is structured as a **modular monolith** with **Zero Backend Coupling** between domain modules, served behind a single unified HTTP API Gateway and an Nginx reverse proxy in Docker:

```text
Browser (RTL SPA: frontend/index.html, frontend/app.js, frontend/css/*.css)
        │
        ▼
  Nginx (port 8080) ──► static assets (/css/*, /assets/themes/*, /favicon.svg)
        │
        ▼ (/api/*)
Unified API Gateway (gateway/server.py, port 8000)
        │  - Bearer session authentication & TTL cache
        │  - Ownership & collaborator role checks (owner / co_organizer / viewer)
        │  - Body size cap (4 MB), JSON validation, clean 503/500 error handling
        │
        ├──► modules/user_accounts/       (Auth, PBKDF2, Sessions, Profile, Recovery)
        ├──► modules/event_management/    (Events CRUD, Public Registration Token)
        ├──► modules/event_collaboration/ (Co-organizer & Viewer Role Sharing)
        ├──► modules/vendor_management/   (Quotes, Budget Selection, Payments)
        ├──► modules/guest_management/    (Guests, Split RSVP, Open Join, XLSX/CSV)
        ├──► modules/task_management/     (Tasks, Priorities, Progress Tracking)
        └──► modules/ai_assistant/        (Gemini REST + Offline Engine + Guardrails)
                                │
                                ▼
             Repository Abstraction Layer
        ┌───────────────┬──────────────────┬───────────────────────┐
        ▼               ▼                  ▼                       ▼
   In-Memory        SQLite (WAL +      Supabase Cloud        Gemini REST API
  (Unit Tests)    RLock / Closing)   (PostgREST + RLS)    (Optional + Fallback)
```

---

## 2. Key Architectural Decision Records (ADRs)

### ADR-01: Zero External Python Runtime Dependencies
* **Decision:** Build all 7 backend modules, the HTTP Gateway, PBKDF2 password hashing, `.xlsx` ZIP/XML parsing, SMTP TLS delivery, and Supabase/Gemini REST clients using only the Python 3.12 standard library.
* **Why:** Eliminates third-party supply-chain vulnerabilities (CVEs), keeps Docker builds deterministic and fast, and forces clean domain boundaries without framework magic.
* **Trade-off at Scale:** `ThreadingHTTPServer` is ideal for development, academic evaluation, and low-to-moderate traffic, but for high-concurrency production workloads (>1,000 RPS), migrating the HTTP layer to **FastAPI + Uvicorn/Gunicorn** behind a load balancer provides async I/O, OpenAPI generation, and worker process isolation.

### ADR-02: Strict Module Isolation via Repository & Access-Checker Injection
* **Decision:** Domain modules (`vendor_management`, `guest_management`, `task_management`, `ai_assistant`) never import `user_accounts`, `event_management`, or `event_collaboration`. Instead, the Gateway injects a lightweight `access_checker(event_id, user_email) -> "edit" | "view" | None` callback.
* **Why:** Every module is independently testable in milliseconds with in-memory repositories and zero database setup, while the Gateway remains the single enforcement point for authentication and cross-module cascades.

### ADR-03: Three-Tier Persistence Abstraction (In-Memory / SQLite / Supabase Cloud)
* **Decision:** Every repository implements a uniform interface with three backends:
  1. **In-Memory** for deterministic, sub-second unit tests.
  2. **SQLite** (thread-safe via `threading.RLock()` + `PRAGMA journal_mode=WAL` or `@contextmanager` connection closing) for zero-config local/Docker runs.
  3. **Supabase Cloud (PostgreSQL via PostgREST)** with **Row Level Security (RLS)** enabled on all 9 tables, `anon`/`authenticated` privileges revoked, and backend access exclusively via `service_role`.
* **Trade-off at Scale:** PostgREST over HTTP is simple and zero-dependency, but at higher scale direct connection pooling (`psycopg` + PgBouncer) with versioned SQL migrations (Alembic) and multi-statement SQL transactions (e.g., atomic cascade deletes) is preferable.

### ADR-04: Security Defense-in-Depth
* **Authentication & Authorization:** Mandatory Bearer token verification on all private `/api/*` routes; client-supplied `organizer_id` / `owner_organizer_id` / `email` fields are always overwritten by the verified authenticated user.
* **Public RSVP Isolation:** Public endpoints (`/api/rsvp`, `/api/rsvp/open`) require no login and strip internal `event_id` and organizer `created_by` PII from responses.
* **Input & Resource Guards:** 4 MB POST body cap, strict finite-number financial validation (`math.isfinite` + `allow_nan=False`), 128-char password cap against PBKDF2 CPU DoS, bounded XLSX decompression (10 MB XML cap, 64 max columns), verified TLS context for SMTP `starttls()`, HTML escaping against Stored XSS, and CSV formula neutralization.
* **Secure by Default:** `EVENTO_DEV_OUTBOX` defaults to `false` so developer email inspection routes return `403` unless explicitly enabled in local/CI environments.

---

## 3. Production Scaling Roadmap (Next Evolution)

When evolving Evento beyond single-node deployment:
1. **Shared State:** Replace in-process auth/access caches and the AI sliding-window rate limiter with **Redis** so multiple backend replicas stay consistent.
2. **Auth Hardening:** Move session tokens from `localStorage` to `HttpOnly; Secure; SameSite=Lax` cookies with CSRF protection, store `SHA-256(session_token)` in DB, and add per-IP/per-account rate limiting and 6-digit code attempt lockouts.
3. **Cloud Media Storage:** Persist user profile photos and custom event backgrounds in **Supabase Storage** (currently isolated per user in browser `localStorage`).
4. **Frontend Modularity:** Split `frontend/app.js` into native ES Modules (`api.js`, `state.js`, `events.js`, `guests.js`, `vendors.js`, `tasks.js`, `ai.js`) alongside the modularized `frontend/css/` stylesheets and root `gateway/` server.
