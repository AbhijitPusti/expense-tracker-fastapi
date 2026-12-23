# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project: Expense Tracker

Full-stack app: users sign up, log in, and manage their own expenses.

## Status (updated 2026-12-24)
- Steps 1 to 8 are done and pushed to `main`, along with two extras: abuse limits (see Security rules) and a website redesign.
- Step 9 is done: the Neon database (project `expense-tracker`, Singapore, Postgres 18) has its tables.
- Step 10 is done: the API is live on Render's free plan at https://expense-tracker-fastapi-gi32.onrender.com. Pushing a change in `backend/` to `main` deploys it.
- Step 11, round 1 is done: the website is live on Vercel at https://spendlog-one.vercel.app. Every push to `main` deploys it.
- Next: step 11, round 2, the login limit per visitor.
- Tests: 155 backend (on SQLite and on Neon) and 73 frontend, all passing.
- Open items to settle during deployment:
  - Backups: Neon's 6-hour restore for now; take a manual snapshot once there is real data.
  - Step 11, round 2: add a limit per visitor (IP address). First check which address reaches the API through Vercel and Render, and whether it can be faked by calling Render directly.

Update this section when a step is finished.

## Stack
- Backend: Python 3.11+, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2
- Database: SQLite for development and tests, PostgreSQL (Neon) in production, chosen by `DATABASE_URL`; `psycopg[binary]` as the driver
- Auth: JWT with PyJWT, password hashing with argon2 (`argon2-cffi`)
- Frontend: React, TypeScript, Vite, React Router, plain CSS
- Tests: pytest (backend), Vitest (frontend)
- Supporting packages: `uvicorn`, `pydantic-settings`, `email-validator`, `tzdata`, `httpx` (FastAPI test client); `jsdom`, `@testing-library/react` (frontend tests)

## Layout
```
backend/
  app/
    main.py        # app setup, router registration
    config.py      # settings from environment
    database.py    # engine and session
    models.py      # User, Expense
    schemas.py     # request and response models
    security.py    # hashing, JWT, current-user dependency
    rate_limit.py  # in-memory login and signup limits
    dates.py       # today in Asia/Kolkata, period ranges
    routers/       # auth.py, expenses.py
  alembic/
  tests/
  requirements.txt
  .env.example
frontend/
  src/
    api/           # one fetch wrapper that attaches the token
    auth/          # login state and token storage
    pages/         # Login, Signup, Expenses
    components/    # AuthForm, ProtectedRoute, ExpenseForm, ExpenseList, Filters, SlowNotice
    money.ts       # rupees <-> paise
    dates.ts       # date helpers
  vercel.json      # API forwarding, page fallback, security headers
```

## Data model
- User: id, email (unique, stored lowercase), password_hash, created_at
- Expense: id, user_id (FK, indexed), title, amount_paise (integer, > 0), category, expense_date (date), note (optional), created_at, updated_at
- Category is a fixed enum: Groceries, Leisure, Electronics, Utilities, Clothing, Health, Others
- Currency is INR. The API takes and returns integer paise; the UI converts to rupees. Never use floats for money.

Database notes:
- Deploying does not run migrations. Run them by hand against Neon before pushing code that needs them.
- `config.py` converts `postgresql://` and `postgres://` URLs to `postgresql+psycopg://`, so the driver is always psycopg 3 (SQLAlchemy 2.0 defaults to psycopg2, 2.1 to psycopg 3). The app and Alembic both use the converted URL.
- `backend/.env.neon` (git-ignored) holds the direct Neon address. The app never reads it by itself; load it for one command: `(set -a; source .env.neon; set +a; alembic upgrade head)`.
- Tests run on SQLite, or on Postgres when `TEST_DATABASE_URL` is set. Each test then uses its own temporary schema.
- SQLite ignores foreign keys unless `PRAGMA foreign_keys=ON` is set on every connection. Set it in `database.py`, and make sure tests use it too.

## API (prefix `/api`)
| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | /health | no | health check |
| POST | /auth/signup | no | create account (201, 409 if email taken) |
| POST | /auth/login | no | return access token (401 on bad credentials) |
| GET | /auth/me | yes | current user |
| GET | /expenses | yes | list and filter |
| POST | /expenses | yes | create (201) |
| GET | /expenses/{id} | yes | read one |
| PATCH | /expenses/{id} | yes | update |
| DELETE | /expenses/{id} | yes | delete (204) |

`GET /expenses` query parameters:
- `period`: `week` (today - 6 days through today), `month` (today - 29 days through today), `3months` (today - 89 days through today), `custom`. Omitted means all.
- `start_date`, `end_date` (YYYY-MM-DD): required with `custom`, rejected otherwise. Return 422 if start is after end.
- Both ends of every range are inclusive, and rolling ranges include today.
- "Today" is the date in Asia/Kolkata.
- `category` (optional), `limit` (default 20, max 100), `offset`.
- Sort by expense_date, then id, newest first. Return `items`, `total`, and `total_amount_paise` for the whole filtered set.

## Security rules
- Every expense query filters by the current user's id. Never take user_id from the request.
- Another user's expense returns 404, not 403.
- JWT: HS256, `sub` = user id, expires in 60 minutes. Reject expired or invalid tokens with 401.
- `JWT_SECRET` comes from `.env`. The app must fail to start if it is missing.
- Never commit `.env` or the database file. Never log passwords or tokens.
- Passwords: minimum 8 characters.
- Limits: 10 wrong passwords block an email for up to 15 minutes; 30 signups an hour across the site; at most 2 passwords hashed at a time; requests over 64 KB get 413.
- Frontend keeps the token in localStorage (simple, but exposed to XSS, so never render raw HTML). On 401, clear it and go to login.

## Commands
Backend (from `backend/`):
```
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload     # http://localhost:8000/docs
pytest
pytest tests/test_expenses.py::test_name    # one test (example path)
```
Frontend (from `frontend/`):
```
npm install
npm run dev                       # http://localhost:5173, proxies /api to :8000
npm test
npm test -- src/path/File.test.tsx          # one file (example path)
npm test -- -t "test name"                  # by name
npm run build
```

## How we work (follow for every step)
1. **Plan:** say what you will build and which files you will touch. Wait for my "go".
2. **Build:** only that step. Write tests for backend and frontend logic.
3. **Test:** run the tests and show the result. Then give me manual test steps: exact commands or clicks, and what I should see, including at least one failure case.
4. **Explain:** for each new or changed file, say what it does and why. Walk through the important functions and how a request flows through them. Use plain language.
5. **Wait:** stop and ask "Approve, or changes?" Do not commit or push yet.
6. **Push:** only after I reply "approved", run `git status`, check that no secrets or database files are included, commit with a clear message and push to `origin main`.
7. **Stop:** do not start the next step until I ask.

An approval covers the current step only. If I ask for changes, make them, retest and ask again.

## Other rules
- Ask before adding a dependency not listed above.
- Keep it simple: no Docker, Redis or state-management library unless asked.
- Must be tested: user A cannot read, update or delete user B's expense; each date filter at its boundaries; expired token.
- Keep `.env.example` up to date, with placeholder values only.

## Steps
1. Backend skeleton, `.gitignore`, `.env.example`, config, `/api/health` (done)
2. Database, models, first migration (done)
3. Signup, login, JWT protection (done)
4. Expense CRUD (done)
5. Filters and pagination (done)
6. Frontend setup, signup, login, protected routes (done)
7. Frontend expense list, add, edit, delete, filters (done)
8. Loading and error states, README (done)
9. Deploy the database (Neon) (done)
10. Deploy the API (Render) (done)
11. Deploy the frontend (Vercel)

## Deployment (steps 9 to 11)
- I create the accounts and enter secrets in each dashboard myself. Tell me exactly what to click; never ask me to paste a secret into the chat.
- Use free plans only. Check the current limits before we start.
- Neon: the app reads `DATABASE_URL`; run `alembic upgrade head` against it.
- Render settings kept on purpose: `WEB_CONCURRENCY=1` (attempt counts live in one process's memory), `PYTHON_VERSION=3.15.2`, and `/docs` stays public.
- `backend/constraints.txt` pins every backend package, including indirect ones. Update it with `requirements.txt`.
- Render: root `backend`, start with `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, set `DATABASE_URL` and a new `JWT_SECRET`. Do not use SQLite here, because the files are lost on restart.
- The security headers in `vercel.json` allow only our own scripts, styles and API calls. Inline scripts, outside fonts and outside services are blocked until they are added there.
- Vercel: root `frontend`; in `vercel.json`, rewrite `/api/*` to the Render URL and other routes to `index.html`.
- Finish by testing signup, login and CRUD on the live URL.