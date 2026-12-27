# Evento – AI-Assisted Event Planning & Management Platform

[![CI](https://github.com/ori-levental/Evento/actions/workflows/ci.yml/badge.svg)](https://github.com/ori-levental/Evento/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat&logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat&logo=docker&logoColor=white)
![Supabase](https://img.shields.io/badge/Database-Supabase%20%2F%20SQLite-3ECF8E?style=flat&logo=supabase&logoColor=white)
![Gemini AI](https://img.shields.io/badge/AI-Google%20Gemini-4285F4?style=flat&logo=google&logoColor=white)
![Playwright](https://img.shields.io/badge/E2E-Playwright%20(10%20Tests)-2EAD33?style=flat&logo=playwright&logoColor=white)
![Status](https://img.shields.io/badge/Status-Completed-success)

## Overview
**Evento** is a full-stack, Hebrew-first (RTL) web platform for event organizers to plan and manage private events from a single unified workspace—covering user accounts, multi-event management, co-organizer collaboration, vendor & budget tracking, guest lists with a public RSVP portal, event tasks, and a context-aware AI planning assistant.

**Project Context:** Built as a Software Engineering team project following Agile/Scrum practices (Azure DevOps Boards + GitHub CI/CD), emphasizing strict backend modularity (**Zero Backend Coupling**), zero external Python runtime dependencies, cloud database abstraction, and automated Unit, API, Security, and Playwright E2E testing inside Docker. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for architecture diagrams, ADRs, and production scaling trade-offs.

---

## Screenshots

### Events Dashboard & Ambient Themes
![Evento Events Dashboard](docs/screenshots/dashboard.jpg)

### Event Workspace, Budget & Vendor Tracking
![Evento Event Workspace & Vendors](docs/screenshots/event-workspace.jpg)

### Context-Aware AI Planning Assistant
![Evento AI Planning Assistant](docs/screenshots/ai-assistant.jpg)

---

## Core Modules & Capabilities

1. **`modules/user_accounts/` – User Accounts & Security (Epic #1)**
   - Email/password registration and login with strong password validation (`8+` chars, uppercase, digit, special character) and `PBKDF2-HMAC-SHA256` salted hashing.
   - Session management (`UserSession`), secure logout, forgot-password 6-digit email recovery, direct profile name updates, and two-step email-verified credential changes / account deletion.
2. **`modules/event_management/` – Core Event Management (Epic #2)**
   - Create, view (`Events Dashboard` & `Event Overview`), edit, and delete multiple events per organizer in strict isolation (**Objective 1.1**).
3. **`modules/event_collaboration/` – Event Collaboration (Epic #10)**
   - Share events with registered collaborators as `co_organizer` (edit access) or `viewer` (read-only), with automated email notifications and access control checks.
4. **`modules/vendor_management/` – Vendor & Payment Tracking (Epic #467)**
   - Manage event vendors by category (`Venue`, `Catering`, `Photography`, `Music`, `Decoration`, `Other`), collect optional-contact quotes, select chosen vendors (`is_selected`) to include in live budget totals, and track deposits and payment statuses (`not_paid` / `deposit_paid` / `fully_paid`).
5. **`modules/ai_assistant/` – Context-Aware AI Planning Assistant (Epics #31 & #116, Feature #437, US #438)**
   - Live **Google Gemini REST API** integration (`gemini-3.5-flash-lite` / `gemini-3.8-flash`) with automatic fallback to an offline `ContextAwareRuleEngine`.
   - Enforces **3 protection layers**: local off-topic & prompt-injection filtering (0 LLM tokens spent), strict **Read-Only** advisory guardrails + history scrubbing, and per-user sliding-window rate limiting (`HTTP 429`).
6. **`modules/guest_management/` – Guest List, Excel/CSV Import & Split-Party RSVP Portal (Epics #1 & #21)**
   - Guest CRUD, inline split-party RSVP editing, duplicate contact protection, debounced live search/status filtering, capacity overflow alerts, zero-dependency **Excel (`.xlsx`) & CSV import/export**, and a **Public Guest RSVP Portal** (`/?rsvp=<token>`) requiring no login with per-invitation `max_guests` (finite or unlimited) and split `attending` / `maybe` / `declined` counts.
7. **`modules/task_management/` – Event Task Management (Epic #11)**
   - Create, prioritize (`low` / `medium` / `high`), filter, and track event tasks (`todo` / `in_progress` / `done`) with live completion percentage.

---

## Architecture
The platform enforces **Zero Backend Coupling**: none of the 7 domain modules import one another. Cross-cutting concerns (`access_checker` and read-only `context_provider`) are injected strictly at the unified API Gateway layer, and all data access is abstracted behind pluggable repositories.

`Browser SPA (Nginx) → Unified API Gateway (ThreadingHTTPServer) → Isolated Domain Modules → Repository Layer (Supabase Cloud / SQLite / In-Memory)`

```text
┌──────────────────────────────────────────────────────────┐
│  Presentation Layer (Frontend SPA)                       │
│  Nginx (:8080) · Vanilla HTML/CSS/JS (RTL Hebrew)        │
├──────────────────────────────────────────────────────────┤
│  Unified API Gateway (modules/user_accounts/web_server)  │
│  ThreadingHTTPServer (:8000) · Auth & RBAC Injection     │
├──────────────────────────────────────────────────────────┤
│  7 Isolated Domain Modules (Zero Cross-Module Imports)   │
│  user_accounts · event_management · event_collaboration  │
│  vendor_management · ai_assistant · guest_management     │
│  task_management                                         │
├──────────────────────────────────────────────────────────┤
│  Pluggable Data Access Layer                             │
│  Supabase Cloud (PostgREST HTTPS Keep-Alive)             │
│  Local SQLite (evento_*.db) · In-Memory (Unit Tests)     │
└──────────────────────────────────────────────────────────┘
```

---

## Design Decisions & Technical Challenges

* **Zero Backend Coupling & Dependency Injection:** Each module defines its own models, validators, repository, service, and route handler without importing sibling modules. Role-based permissions (`edit` / `view` / `None`) and read-only event snapshots for the AI assistant are injected by the gateway.
* **Database Agnosticism (Zero External Dependencies):** `modules/supabase_db/` implements all 7 cloud repositories directly over Supabase's PostgREST HTTPS API using Python's standard library (`http.client` with thread-local **HTTPS Keep-Alive** connection pooling). When `SUPABASE_URL` and `SUPABASE_KEY` are set in `.env`, the server automatically runs on **Supabase Cloud**; otherwise it seamlessly falls back to local SQLite for offline development and CI.
* **AI Cost Control & Security Guardrails:** Off-topic abuse (math, recipes, coding, trivia), prompt-injection attempts, and mutating commands are intercepted locally before calling Gemini (consuming **0 tokens**), scrubbed from subsequent LLM conversation history, and bounded by a per-user sliding-window rate limiter (`HTTP 429`).
* **Concurrency & Latency Optimization:** Upgraded the gateway to `ThreadingHTTPServer`, pooled TLS sockets to Supabase via Keep-Alive, and parallelized Event Overview fetches (`Promise.all`) to cut cloud page load latency dramatically.

---

## Technology Stack
* **Backend:** Python 3.12 (Standard Library only — `http.server`, `http.client`, `sqlite3`, `hashlib`, `hmac`, `secrets`, `unittest`)
* **Frontend:** Vanilla HTML5, CSS3, JavaScript (ES6+, RTL Hebrew SPA) served via Nginx 1.27
* **Cloud Database:** Supabase (PostgreSQL via PostgREST HTTPS API) / Local SQLite fallback
* **AI Engine:** Google Gemini REST API (`gemini-3.5-flash-lite` / `gemini-3.8-flash`) + offline Context-Aware Rule Engine
* **Containerization & CI:** Docker, Docker Compose, GitHub Actions, GitGuardian
* **Testing:** `unittest` (70 Unit, API & Security tests) + `ruff` lint + Playwright (10 System / Integration E2E browser tests)

---

## Project Structure
```text
Evento/
├── gateway/
│   └── server.py                  # Unified HTTP API Gateway & Auth/RBAC enforcement
├── frontend/
│   ├── index.html                 # RTL SPA entry point
│   ├── css/                       # Modular stylesheets (base, components, layout, themes)
│   ├── js/                        # 9 domain-focused JS modules (auth, events, vendors, ...)
│   └── assets/themes/             # 50 curated royalty-free event theme images
├── docker/
│   ├── backend/Dockerfile         # Python 3.12 API server image (zero pip deps)
│   ├── frontend/                  # Nginx reverse-proxy + security headers + SPA
│   └── e2e/Dockerfile             # Playwright Python image for Stage 5 E2E suite
├── docs/
│   ├── ARCHITECTURE.md            # System diagram, ADRs & scaling trade-offs
│   ├── azure_devops_backlog_ori.md
│   └── supabase_schema.sql        # One-click PostgreSQL schema + RLS + service_role GRANTs
├── modules/
│   ├── user_accounts/             # Module 1 – Auth, PBKDF2, Sessions & Profile
│   ├── event_management/          # Module 2 – Multi-event CRUD & Public Join Token
│   ├── event_collaboration/       # Module 3 – Team sharing & roles
│   ├── vendor_management/         # Module 4 – Vendors, quotes & payment summary
│   ├── ai_assistant/              # Module 5 – Gemini AI, Guardrails & Rate Limit
│   ├── guest_management/          # Module 6 – Guests, XLSX/CSV Import & Public RSVP Portal
│   ├── task_management/           # Module 7 – Event tasks & completion tracking
│   └── supabase_db/               # Cloud DB PostgREST client & 7 repo adapters
├── tests/
│   ├── test_*.py                  # 70 automated Unit, API & Security tests (zero network)
│   └── e2e/                       # 10 Stage 5 Playwright E2E tests + runner
│       ├── test_01_*.py .. test_10_*.py
│       └── run_all_e2e_tests.py
├── .github/workflows/ci.yml       # Automated ruff, Unit/API, Docker & Playwright CI
├── docker-compose.yml             # frontend, backend, tests & e2e profiles
├── .env.example                   # Environment template (never commit .env)
└── README.md
```

---

## Getting Started

### Prerequisites
* [Docker Desktop](https://www.docker.com/products/docker-desktop/) (recommended — runs the full stack and all tests with zero local setup)
* *(Optional, without Docker)* Python 3.7+ / 3.12

### Running the Project with Docker Compose (Recommended)
1. Clone the repository:
   ```sh
   git clone https://github.com/ori-levental/Evento.git
   cd Evento
   ```
2. Create your local `.env` file from the template (kept out of Git via `.gitignore`):
   ```powershell
   copy .env.example .env
   ```
3. Build and start the full stack:
   ```powershell
   docker compose up --build
   ```
4. Open the application in your browser at **http://localhost:8080**

| Service | Container | URL | Role |
|---|---|---|---|
| `frontend` | `evento-frontend` | http://localhost:8080 | Nginx — serves the SPA and proxies `/api/*` |
| `backend` | `evento-backend` | http://localhost:8000 | Python `ThreadingHTTPServer` API (Modules 1–7) |

*(Local SQLite fallback data persists in the `evento-data` Docker volume; wipe with `docker compose down -v`.)*

### Running Locally (Without Docker)
```powershell
.\.venv\Scripts\python.exe modules/user_accounts/web_server.py
```
Open **http://127.0.0.1:8000** in your browser.

---

## Optional Cloud & External Integrations (`.env`)

All integrations below are optional and configured solely in your local `.env` file:

* **Shared Cloud Database (Supabase):**
  1. Create a free project at [supabase.com](https://supabase.com).
  2. Paste and run [`docs/supabase_schema.sql`](docs/supabase_schema.sql) once in the Supabase **SQL Editor** (creates all 9 tables + `service_role` privileges).
  3. Set `SUPABASE_URL` and `SUPABASE_KEY` (`service_role` / Secret key) in `.env` and restart. The server will log `DB: Supabase Cloud`.
* **Live Google Gemini AI:**
  Set `EVENTO_GEMINI_API_KEY` (and optionally `EVENTO_GEMINI_MODEL=gemini-3.5-flash-lite`) in `.env`. Without a key, the assistant seamlessly uses the built-in offline `ContextAwareRuleEngine`.
* **Real SMTP Email Delivery:**
  Set `EVENTO_SMTP_EMAIL` and `EVENTO_SMTP_PASSWORD` (Gmail App Password) in `.env`. Without SMTP credentials, emails are logged in the in-app outbox panel.

---

## Running Tests (Docker Compose & Local)

### 1. Unit & API Tests via Docker Compose (62 Tests)
```powershell
docker compose --profile test run --build --rm tests
```

### 2. Stage 5 System / Integration E2E Tests via Docker Compose (10 Playwright Tests)
Runs all 10 browser E2E test files (`tests/e2e/test_01_*.py` – `test_10_*.py`) via `tests/e2e/run_all_e2e_tests.py` against the live Dockerized `frontend` + `backend` containers:
```powershell
docker compose up --build -d
docker compose --profile e2e run --build --rm e2e
```
Tear down containers when finished:
```powershell
docker compose down -v
```

### 3. Running Unit & API Tests Locally (Without Docker)
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
Test suites included:
* `tests/test_user_accounts.py` & `tests/test_user_accounts_api.py`
* `tests/test_credential_change.py`
* `tests/test_event_management.py` & `tests/test_event_management_api.py`
* `tests/test_event_collaboration.py` & `tests/test_event_collaboration_api.py`
* `tests/test_vendor_management.py` & `tests/test_vendor_management_api.py`
* `tests/test_ai_assistant.py` & `tests/test_ai_assistant_api.py`
* `tests/test_guests_and_tasks.py`
* `tests/test_split_party_rsvp.py`
* `tests/test_guest_import.py`
* `tests/test_logical_improvements.py`
* `tests/test_supabase_db.py`

---

## CI/CD & Git Workflow
* **GitHub Actions (`.github/workflows/ci.yml`):** Every Pull Request to `master` automatically executes:
  1. All **62 Unit & API tests** on Python 3.12 with a coverage report.
  2. Full **Docker Compose build**, Nginx smoke test, in-container unit test suite, and all **10 Playwright Stage 5 E2E tests**.
  3. **GitGuardian** secret scanning.
* **Branching & Azure Boards Policy:** No direct pushes to `master`. Every task is developed on a dedicated branch (`feature/*`, `fix/*`, `perf/*`, `docs/*`), commits and PRs reference Azure DevOps Work Items (`AB#<id>`, `Fixes AB#<id>`), and merges require passing CI.

---

## Authors & Team

**Ori Levental**
* LinkedIn: [linkedin.com/in/ori-levental](https://www.linkedin.com/in/ori-levental)
* GitHub: [@ori-levental](https://github.com/ori-levental)

**Daniel Bar**
* GitHub: [@danielbarsh](https://github.com/danielbarsh)

**Shmuel Zagah**
* GitHub: [@shmuelZagah](https://github.com/shmuelZagah)

**Alon Greenstein**  
**Daniel Bar**  
**Shmuel Zaga**
