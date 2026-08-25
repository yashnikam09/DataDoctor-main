# DataDoctor

An AI data quality and context agent. It scans a PostgreSQL database, identifies trust issues, generates business context, and explains whether a question can be answered safely.

## Run locally (no Docker)

Prerequisites: Python 3.12+, Node 20+, and a running local PostgreSQL server.

```bash
# Create and seed the generated demo database.
createdb datadoctor_demo
psql -d datadoctor_demo -f db/init/01_demo.sql

# Terminal 1: API
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# Terminal 2: UI
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`; the API docs are at `http://localhost:8000/docs`.

## Run with Docker

```bash
docker compose up --build
```

Open `http://localhost:5173`. The API docs are at `http://localhost:8000/docs`.

The seeded e-commerce data deliberately contains null order statuses, duplicate customer emails, stale inventory records, an orphaned relationship-like column, and incomplete schema descriptions. This lets the scan surface realistic caveats around a revenue question.

## Optional LLM

Set `OPENAI_API_KEY` and `OPENAI_MODEL` in the backend environment to enable LLM enrichment. The default evaluator and question flow remain usable without an API key.

## Safety

External scans accept PostgreSQL URLs only. Database credentials are never persisted, and generated SQL is validated as a single read-only `SELECT` query before it can be run.
