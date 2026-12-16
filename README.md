# PreFlight

An agent for small dev teams that remembers failed builds and deploys: the error, the root cause,
what fixed it, and what did **not** fix it.

## The problem
When a deploy fails, the knowledge of last time sits in one person's head or an old chat thread.
The team retries the obvious fix, even if it already failed once.

## Status
| | |
|---|---|
| API, UI, seed data (40 invented incidents, 5 held-out logs) | Built |
| Tests with Hindsight and Groq mocked | Pass |
| UI flow in a browser with **faked** services | Run |
| Anything against real Hindsight or Groq | **Not yet run** |
| Preflight check (describe a change, get warnings) | Not built |

Known problems are listed in [REVIEW.md](REVIEW.md).

## What it is meant to do
- **Diagnose:** paste a failing log, get a likely cause, a next step, and past incidents as evidence.
- **Outcome:** mark the suggestion worked or failed, and add the real fix. It is retained.
- **Memory on/off and Compare:** the same model and instructions, with or without recalled incidents.
- **Timeline:** what was learned and when.

## Setup
Tested on Windows with Python 3.12 and Node 24. Run from the repository root in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend\requirements-dev.txt
npm --prefix frontend ci
Copy-Item .env.example .env
.\.venv\Scripts\python -m pytest -q          # mocked, needs no keys
```

### Try the screen without keys
Answers are canned and marked `[FAKE]`. This shows the interface only.

```powershell
.\.venv\Scripts\python -m tests.fake_server   # terminal 1
npm --prefix frontend run dev                 # terminal 2, http://localhost:5173
```

### Run it for real
Fill in `.env`: `HINDSIGHT_BASE_URL`, `HINDSIGHT_API_KEY`, `GROQ_API_KEY`.

```powershell
.\.venv\Scripts\python scripts\smoke_test.py  # checks Hindsight
.\.venv\Scripts\python scripts\seed.py        # loads data\incidents.json
.\.venv\Scripts\python -m uvicorn backend.main:app --port 8000   # terminal 1
npm --prefix frontend run dev                                    # terminal 2
```

## Architecture
```mermaid
flowchart LR
    UI[React UI] -->|/api| API[FastAPI]
    API --> R[Redact secrets]
    R -->|recall, retain| H[(Hindsight bank)]
    R -->|log + recalled incidents| G[Groq gpt-oss-120b]
    API <--> S[(JSON files: full incidents and diagnoses)]
    H -->|incident ids| API
    G -->|JSON answer| API
    API -->|only recalled ids kept as evidence| UI
```

## How Hindsight memory is used
All Hindsight calls are in [`backend/memory.py`](backend/memory.py). This section describes the code;
it has not yet run against a live server.

- **Bank missions** ([code](backend/memory.py#L29-L38), [create](backend/memory.py#L108-L114)):
  tell retain to keep failed fixes, and reflect to warn against them.
- **Retain** ([code](backend/memory.py#L117-L140)): each incident is one document, keyed by its id and
  dated by when it happened, so seeding again replaces instead of duplicating. An outcome
  [retains the updated incident](backend/main.py#L171-L172).
- **Recall** ([code](backend/memory.py#L143-L162)): the error lines of the log are the query. Facts are
  grouped back to incidents, and [diagnose](backend/main.py#L59-L69) loads the full records.
- **Reflect** ([code](backend/memory.py#L165-L176)): used by the smoke test only. The app does not
  call it yet.
- **Mental models** ([code](backend/memory.py#L179-L204)): one playbook per failure family (env var,
  port, memory, connection pool), created by `seed.py` and added to the diagnose prompt.

## Before and after
No real output has been captured yet, so there is no example here. To capture one:

```powershell
.\.venv\Scripts\python scripts\compare.py        # held-out logs, without and with memory
.\.venv\Scripts\python scripts\learning_demo.py  # fail a fix, then ask again
```

## Limits
- Local demo only: no authentication.
- Secret masking catches common patterns, not all. Don't paste logs with live credentials.
- The API is described in [API_CONTRACT.md](API_CONTRACT.md).
