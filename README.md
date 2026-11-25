# The Reading Room

Personal book archive with a TypeScript + Vite frontend, FastAPI API, and PostgreSQL.

## Start the database

```sh
docker compose up -d db
```

## Start the API

```sh
cd backend
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs. The API creates the initial tables on startup for local development; use versioned migrations before deploying schema changes.

## Start the frontend

In another terminal at the project root:

```sh
npm install
npm run dev
```

Open http://localhost:5173. The frontend hydrates from `/api/books` when the database contains books and retains its sample reading list when the database is empty or offline. Adding a book calls the API; reviews and quotations on API backed books are persisted through their API routes. Sample books remain local demo data until added to PostgreSQL. API routes are available at `/api`; PostgreSQL settings can be changed with `backend/.env` (see `.env.example`). The current prototype is single-user and does not yet include login or per-user data isolation.

## Data model

Books represent bibliographic identity. Reading sessions store status, dates, and page progress so rereads remain separate. Reviews, quotes, and collections link to books. Yearly insight totals are derived from finished reading sessions.
