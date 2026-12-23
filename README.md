# Expense Tracker

A web app for keeping track of your own spending, in Indian rupees. Sign up, add
your expenses, and see what you spent by period and category.

It currently runs on your own computer. It has not been deployed yet.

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
| Database | SQLite for development, with PostgreSQL planned for production |
| Login | JWT tokens, and passwords hashed with argon2 |
| Frontend | React, TypeScript, Vite |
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
| The API stops with a `jwt_secret` error | Set a long `JWT_SECRET` in `backend/.env` |
| The website says "The server has a problem" | Check that the API is running, and look at its terminal |
