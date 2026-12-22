# Sales Ops Assistant

An internal AI assistant that answers revenue questions in plain English. It uses **Claude tool calling** to decide how to handle each request: query a **SQL** sales database, search internal playbooks with **embeddings (RAG)**, or **route a support request** to the right team.

![Answer with SQL trace](docs/answer.png)

## What it does
- **Text-to-SQL:** "Which region has the highest Closed Won revenue?" → Claude writes a SQL query, the backend runs it on a read-only connection, and Claude explains the result.
- **RAG over playbooks:** "Who approves a 25% discount?" → semantic search over internal policy docs with sentence-transformer embeddings.
- **Request routing:** "My CRM dashboard is broken and blocking a deal" → creates a ticket for the right team with a priority.
- **Transparent answers:** every response shows its intent and a step-by-step trace (SQL, retrieved passages, created ticket).

## Architecture
```
React UI          ──► FastAPI (/ask) ──► Agent loop (Claude tool calling)
                                               ├── query_sales_db   → SQLite (read-only, SELECT-only guard)
                                               ├── search_playbooks → sentence-transformers + vector search
                                               └── create_ticket    → intent routing to 4 teams
```

## Tech stack
Python, FastAPI, Anthropic Claude API (tool use), SQLite, sentence-transformers, NumPy, pytest, React (JavaScript), Vite, Docker

## Run locally
**Backend**
```bash
cd backend
python3.11 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # add your ANTHROPIC_API_KEY
python data/seed.py         # creates data/sales.db
uvicorn app.main:app --reload
```
**Frontend**
```bash
cd frontend
npm install
npm run dev                 # http://localhost:5173
```

**Or with Docker**
```bash
docker compose up --build   # UI on http://localhost:5173
```

## Tests and evaluation
```bash
cd backend
pytest -q                   # SQL guard, retrieval, routing, agent loop, API (no API key needed)
python eval/run_eval.py     # scores tool choice and answer accuracy against the real model
```

## Safety
- SQL runs on a read-only SQLite connection, single SELECT statements only, capped at 50 rows.
- Tool errors are returned to the model instead of crashing the request.
- The sample data and playbooks are fictional.
