# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project: Expense Tracker

Full-stack app: users sign up, log in, and manage their own expenses.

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
    routers/       # auth.py, expenses.py
  alembic/
  tests/
  requirements.txt
  .env.example
frontend/
  src/
    api/           # one fetch wrapper that attaches the token
    pages/         # Login, Signup, Expenses
    components/    # ExpenseForm, ExpenseList, Filters
```

## Data model
- User: id, email (unique, stored lowercase), password_hash, created_at
- Expense: id, user_id (FK, indexed), title, amount_paise (integer, > 0), category, expense_date (date), note (optional), created_at, updated_at
- Category is a fixed enum: Groceries, Leisure, Electronics, Utilities, Clothing, Health, Others
- Currency is INR. The API takes and returns integer paise; the UI converts to rupees. Never use floats for money.

Database notes:
- `config.py` converts `postgresql://` and `postgres://` URLs to `postgresql+psycopg://`, so the driver is always psycopg 3 (SQLAlchemy 2.0 defaults to psycopg2, 2.1 to psycopg 3). The app and Alembic both use the converted URL.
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
1. Backend skeleton, `.gitignore`, `.env.example`, config, `/api/health`
2. Database, models, first migration
3. Signup, login, JWT protection
4. Expense CRUD
5. Filters and pagination
6. Frontend setup, signup, login, protected routes
7. Frontend expense list, add, edit, delete, filters
8. Loading and error states, README
9. Deploy the database (Neon)
10. Deploy the API (Render)
11. Deploy the frontend (Vercel)

## Deployment (steps 9 to 11)
- I create the accounts and enter secrets in each dashboard myself. Tell me exactly what to click; never ask me to paste a secret into the chat.
- Use free plans only. Check the current limits before we start.
- Neon: the app reads `DATABASE_URL`; run `alembic upgrade head` against it.
- Render: root `backend`, start with `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, set `DATABASE_URL` and a new `JWT_SECRET`. Do not use SQLite here, because the files are lost on restart.
- Vercel: root `frontend`; in `vercel.json`, rewrite `/api/*` to the Render URL and other routes to `index.html`.
- Finish by testing signup, login and CRUD on the live URL.