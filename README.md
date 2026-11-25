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

4. **`modules/vendor_management/` – Vendor Management (Epic: Vendor Management)**
   - Add, edit, delete and filter the vendors of each event (Venue, Catering, Photography, Music, Decoration, Other).
   - Quotes, deposits and payment status (`not_paid` / `deposit_paid` / `fully_paid`) with an automatic budget summary (total quoted, paid, balance due).
   - Role-based access injected by the gateway: event owner and co-organizers can edit, viewers can only read, everyone else gets `403`; anonymous requests get `401`.
   - API: `GET /api/vendors?event_id=&category=`, `POST /api/vendors/create`, `POST /api/vendors/update`, `POST /api/vendors/delete`.
   - Dedicated SQLite database: `evento_vendors.db` (`SQLiteVendorRepository`).

---

## Running with Docker (recommended)

Requirements: [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```powershell
copy .env.example .env      # optional: fill in SMTP settings for real e-mails
docker compose up --build
```

| Service    | Container         | URL                     | Role                                               |
|------------|-------------------|-------------------------|----------------------------------------------------|
| `frontend` | `evento-frontend` | http://localhost:8080   | nginx – serves the SPA and forwards `/api/*`       |
| `backend`  | `evento-backend`  | http://localhost:8000   | Python API server (`modules/user_accounts/web_server.py`) |

SQLite data is stored in the named volume `evento-data`, so it survives `docker compose down`.
To wipe it: `docker compose down -v`.

Run the full test suite inside a container:

```powershell
docker compose --profile test run --build --rm tests
```

### Project structure

```
Enento/
├── docker/
│   ├── backend/Dockerfile      # Python 3.12 image for the API server
│   └── frontend/               # nginx image + reverse-proxy config
├── docker-compose.yml          # frontend + backend (+ tests profile)
├── modules/                    # isolated backend modules + SPA frontend
├── tests/                      # unit & API tests
├── docs/                       # backlog documentation
├── .env.example                # template – copy to .env (never committed)
└── .gitignore
```

### Continuous Integration

Every pull request to `master` runs `.github/workflows/ci.yml`: unit + API tests with a coverage report, then a Docker build with a smoke test through nginx.

### Git workflow / PR policy

- No direct pushes to `master`.
- Every team member works on their own branch (`feature/<name>`, `fix/<name>`, `infra/<name>`).
- Code goes into `master` only through a Pull Request approved by the team lead.
- Link each branch/PR to its Azure DevOps task (`AB#<work item id>` in the commit or PR title).
- `.env` holds secrets and is kept locally by each member – it is listed in `.gitignore`.

---

## Running the Unified Application (without Docker)

Start the unified web server (serving the full-screen UI and `/api/auth/*`, `/api/events/*`, and `/api/collaboration/*` endpoints):

```powershell
.\.venv\Scripts\python.exe modules/user_accounts/web_server.py
```

Open in your browser:
**http://127.0.0.1:8000**

---

## Running Unit & API Tests

All 31 automated unit and API tests in `tests/` use the `Israel Israeli` (`israel.israeli@example.com`) persona and run with zero external dependencies:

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
