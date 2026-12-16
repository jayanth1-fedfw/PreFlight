# PreFlight

## Product
An agent for small dev teams that remembers every failed build and deploy: the error,
the root cause, what fixed it and what did NOT fix it. Built in an 8-hour hackathon.

Features (the complete list):
1. **Diagnose**: paste a failing log, get the likely cause and next step, citing past incidents.
2. **Outcome**: mark the fix worked or failed. The agent retains it and answers better next time.
3. **Preflight** (stretch): describe a change before deploying, get warnings from past incidents.
4. **Memory on/off switch** to show the difference.

Judging: innovation 30, Hindsight memory 25, technical 20, UX 15, impact 10.

## Stack
- Backend: Python 3.12, FastAPI
- Frontend: React, Vite, Tailwind
- Memory: Hindsight (`hindsight-client`)
- LLM: Groq, model `openai/gpt-oss-120b`. Do not use `qwen/qwen3-32b` (shut down).

## Rules
- Read the Hindsight docs before calling a method you haven't verified. Don't guess parameters.
- Keys only in `.env`. Never hardcode, log or commit them. Keep `.env.example` current with empty values.
- Small commits: one working change each.
- No feature outside the list above without asking.
- `backend/memory.py` is the only file that imports or calls Hindsight.
- `API_CONTRACT.md` is the source of truth for the HTTP API. Change it in the same commit as the code.
- Remove secrets from any real log before it goes into `data/`.

## Folder layout
```
backend/
  main.py          FastAPI app and routes
  memory.py        only Hindsight caller: create_bank, save_incident, find_similar, reflect_on
  llm.py           Groq calls and prompts
  redact.py        masks secrets before storing or sending
  verify.py        checks model output against the recalled records
  store.py         full incident records and diagnoses (JSON files)
  models.py        request/response schemas
  requirements.txt
frontend/          React + Vite + Tailwind
data/
  incidents.json   seed incidents
  test_logs/       held-out logs, never seeded
  runtime/         records created while running (gitignored)
scripts/
  smoke_test.py
  seed.py
.env               gitignored
.env.example
```

## Environment (`.env`)
```
HINDSIGHT_BASE_URL=
HINDSIGHT_API_KEY=
GROQ_API_KEY=
```

## Run commands (PowerShell, from the repo root)
These apply once the files above exist.
```powershell
# one-time setup
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
npm --prefix frontend install

# memory check and seed
python scripts\smoke_test.py
python scripts\seed.py

# tests (mocked, no keys) and demos (real services)
pip install -r backend\requirements-dev.txt
python -m pytest -q
python scripts\compare.py
python scripts\learning_demo.py

# click through the UI with Hindsight and Groq faked (instead of uvicorn)
python -m tests.fake_server

# run both with .\start.ps1, or in two terminals:
uvicorn backend.main:app --reload --port 8000
npm --prefix frontend run dev          # http://localhost:5173, proxies /api to :8000
```

## Hindsight notes
Docs: https://hindsight.ai/oss/sdks/python and
https://hindsight.ai/oss/developer/api/ (`retain`, `recall`, `reflect`).

Checked against the docs and the installed client (1.3.2), not yet run against the API:
- Retain stores **extracted facts**, not the original text. Recall returns facts, so keep the full
  incident record in `store.py` and join on `document_id` (= incident id).
- Retaining the same `document_id` again replaces the old document (default `update_mode="replace"`).
  Re-retain the whole record, never a fragment.
- In `retain_batch`, set `document_id` on **each item**. A single batch-level id would merge all
  incidents into one document. Check the installed client's signature.
- Recall scores are only comparable within one query. Don't show them as confidence.
- Set missions with `retain_mission` and `reflect_mission`. `mission` is deprecated.
- Recall reads only the first 500 tokens of a query. `memory.py` sends error lines, not the whole log.
- The client is synchronous. Use plain `def` routes in FastAPI.
