# Expense Tracker

A web app for keeping track of your own spending, in Indian rupees. Sign up, add
your expenses, and see what you spent by period and category.

**Live website: https://spendlog-one.vercel.app**

The first visit after a quiet spell can take about a minute, because the free
server sleeps when nobody uses it. The API has its own test page at
https://expense-tracker-fastapi-gi32.onrender.com/docs.

## Features

- Sign up, log in and log out
- Add, edit and delete expenses, each with a title, amount, category, date and optional note
- Filter by the last 7, 30 or 90 days, your own dates, or a category
- See the total for everything that matches, not just the current page
- Each person can only see and change their own expenses

## Built with

| Part | Tools |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy, Alembic |
| Database | SQLite for development, PostgreSQL (Neon) for production |
| Login | JWT tokens, and passwords hashed with argon2 |
| Frontend | React, TypeScript, Vite |
| Hosting | Vercel (website), Render (API), Neon (database) |
| Tests | pytest, Vitest |

## Run it

You need Python 3.11 or newer and a recent version of Node.js.

**1. Set up the backend**

```
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

Open `backend/.env` and replace `change-me` with the random text printed by the
last command. The app will not start until you do.

**2. Create the database and start the API**

```
alembic upgrade head
uvicorn app.main:app --reload
```

**3. Start the website** in a second terminal

```
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The API's own test page is at http://localhost:8000/docs.

## Run the tests

```
cd backend && source .venv/bin/activate && pytest
```

```
cd frontend && npm test
```

The backend tests use SQLite. See below for running them on PostgreSQL.

## The online database (Neon)

Your own copy of the app keeps using `backend/expenses.db`. The address of the
online database goes in a separate file, `backend/.env.neon`, which must never be
committed:

```
DATABASE_URL="postgresql://..."
```

Use Neon's direct address, the one without `-pooler`. The app does not read this
file by itself, so you only reach the online database when you ask to. The
brackets keep the address from staying in your terminal afterwards.

Create or update the online tables, from `backend/`:

```
(set -a; source .env.neon; set +a; alembic upgrade head)
```

Run the tests on PostgreSQL. This is slow, because every query travels to Neon.
Each test works in its own temporary schema, so your tables are not touched:

```
(source .env.neon; TEST_DATABASE_URL="$DATABASE_URL" pytest)
```

On the free plan, Neon can restore the database to any point in the last 6 hours.

## The online API (Render)

Render runs the API from the `backend` folder of the `main` branch. Every push
that changes `backend/` goes live automatically.

| Render setting | Value |
|---|---|
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/api/health` |
| `PYTHON_VERSION` | `3.15.2` |
| `WEB_CONCURRENCY` | `1`, because login attempts are counted in one process's memory |
| `DATABASE_URL`, `JWT_SECRET` | Secrets, entered only in Render |

- Deploying does not change the database tables. Run `alembic upgrade head`
  yourself, as shown above, before pushing code that needs new tables.
- On the free plan the API sleeps after 15 minutes without visitors. The next
  request takes about a minute.

## The online website (Vercel)

Vercel builds the `frontend` folder of the `main` branch after every push. In
Vercel, Root Directory is `frontend` and the Framework Preset is Vite. It needs no
environment variables.

`frontend/vercel.json` sends `/api` requests to Render, sends other addresses to the
app, and adds the security headers. If the API's address ever changes, update it
there.

## Settings

The backend reads these from `backend/.env`, which must never be committed.

| Name | Meaning |
|---|---|
| `DATABASE_URL` | Which database to use. The default is the file `backend/expenses.db`. |
| `JWT_SECRET` | Signs login tokens. At least 32 characters, and secret. |

## How it is organised

```
backend/
  app/          the API: routes, database models, input rules and login
  alembic/      scripts that create and update the database tables
  tests/
frontend/
  src/
    api/        calls to the backend
    auth/       login state
    components/ the form, list and filters
    pages/      login, signup and expenses
```

- Amounts are stored as whole paise, never as decimals, so totals are always exact.
- "Today" means the date in India, wherever the server runs.

## If something goes wrong

| Problem | Fix |
|---|---|
| `no such table: users` | Run `alembic upgrade head` in `backend/` |
| The live API takes a minute to answer | It was asleep. Wait, then try again |
| The API stops with a `jwt_secret` error | Set a long `JWT_SECRET` in `backend/.env` |
| The website says "The server has a problem" | Check that the API is running, and look at its terminal |
