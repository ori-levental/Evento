# EVENTO – AI-Assisted Event Planning & Management Platform

**Evento** is a modular web platform for event organizers to manage their accounts, create and manage multiple independent events, and collaborate with co-organizers and team members.

The project is architected with **strict backend module isolation (Zero Backend Coupling)** using Python's standard library (`sqlite3`, `http.server`, `hashlib`, `hmac`, `secrets`, `unittest`) and a **full-screen unified SPA frontend**.

---

## Architecture & Isolated Backend Modules

1. **`modules/user_accounts/` – User Accounts & Security (Epic 1)**
   - Email and password registration and authentication (`first_name` and `last_name` persisted in the database, with no `username` concept).
   - Strong password validation rules (minimum 8 characters, at least 1 uppercase letter, 1 digit, 1 special character, and matching confirmation input).
   - One-way salted password encryption using `PBKDF2-HMAC-SHA256` (`secrets.token_hex` salt and constant-time `hmac.compare_digest` verification).
   - Session token management (`UserSession`) and secure logout.
   - Forgot Password recovery flow via a 6-digit one-time email verification code.
   - Direct profile name update (`first_name`, `last_name`) without requiring an email code, and a two-step email-verified workflow for changing email, changing password, or deleting an account.
   - Dedicated SQLite database: `evento_users.db` (`SQLiteUserRepository`).

2. **`modules/event_management/` – Core Event Management & Data Validation (Epic 2)**
   - Create, view (`Events Dashboard` & `Event Overview`), update, and delete multiple events per organizer in complete isolation (**Objective 1.1**).
   - Strict domain validation (`name`, `event_type`, ISO `event_date`, and positive integer `expected_attendees`).
   - Dedicated SQLite database: `evento_events.db` (`SQLiteEventRepository`).

3. **`modules/event_collaboration/` – Event Collaboration & Team Sharing (Epic 10)**
   - Share events with registered co-organizers (`co_organizer`) or viewers (`viewer`) by email address.
   - Automated email notifications upon sharing, collaborator listing, access permission checks (`has_event_access`), and collaborator removal.
   - Dedicated SQLite database: `evento_collaboration.db` (`SQLiteCollaborationRepository`).

5. **`modules/ai_assistant/` – Context-Aware AI Planning Assistant (Epics #31 & #116, Feature #437, User Story #438)**
   - Personalized Hebrew task checklists, budget analyses, vendor gap detection, and timeline recommendations based on live read-only event, vendor, and collaboration context.
   - Strict **Guardrails & Token Protection** (AI Constraint 6.5, Feature #437): blocks read-only violations, off-topic abuse (math, recipes, coding, trivia), and prompt-injection locally before calling Gemini (0 tokens), enforces a domain-only Gemini system prompt, and applies per-user rate limiting (`429 Too Many Requests`).
   - Supports optional live Google Gemini REST API (`EVENTO_GEMINI_API_KEY` in `.env`, zero external dependencies) with seamless automatic fallback to the offline `ContextAwareRuleEngine`.
   - Role-based access injected by the gateway: event owner, co-organizers, and viewers can chat and request recommendations; only owners/co-organizers can clear history; unauthorized users get `403` and anonymous requests get `401`.
   - API: `GET /api/ai/history?event_id=`, `POST /api/ai/chat`, `POST /api/ai/recommendations`, `POST /api/ai/clear`.
   - Dedicated SQLite database: `evento_ai.db` (`SQLiteAIRepository`).

---

## Running the Unified Application

Start the unified web server (serving the full-screen UI and `/api/auth/*`, `/api/events/*`, and `/api/collaboration/*` endpoints):

```powershell
.\.venv\Scripts\python.exe modules/user_accounts/web_server.py
```

Open in your browser:
**http://127.0.0.1:8000**

---

## Optional: Real SMTP Email Delivery (`.env`)

By default, verification codes and collaboration invitations are logged and displayed in the in-app notification center. To also send **real emails** via SMTP TLS (e.g., Gmail):

1. Copy `.env.example` to `.env` in the project root.
2. Set `EVENTO_SMTP_EMAIL` and `EVENTO_SMTP_PASSWORD` (your 16-character Google App Password).

---

## Running Unit & API Tests

All 15 automated unit and API tests in `tests/` use the `Israel Israeli` (`israel.israeli@example.com`) persona and run with zero external dependencies:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

To run individual test suites directly:
```powershell
.\.venv\Scripts\python.exe tests/test_user_accounts.py
.\.venv\Scripts\python.exe tests/test_credential_change.py
.\.venv\Scripts\python.exe tests/test_event_management.py
.\.venv\Scripts\python.exe tests/test_event_collaboration.py
```
