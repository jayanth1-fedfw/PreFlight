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
| Smoke test against real Hindsight | 2 of 2 reworded queries found the right incident |
| Held-out logs with memory, real services | 4 of 5 more specific; 1 wrong (below) |
| Learning demo, real services | Passed all three checks, one run |
| One Compare in the browser, real services | Worked |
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
All Hindsight calls are in [`backend/memory.py`](backend/memory.py).

- **Bank missions** ([code](backend/memory.py#L29-L38), [create](backend/memory.py#L108-L114)):
  tell retain to keep failed fixes, and reflect to warn against them.
- **Retain** ([code](backend/memory.py#L117-L140)): each incident is one document, keyed by its id and
  dated by when it happened, so seeding again replaces instead of duplicating. An outcome
  [retains the updated incident](backend/main.py#L181-L187).
- **Recall** ([code](backend/memory.py#L143-L162)): the error lines of the log are the query. Facts are
  grouped back to incidents, and [diagnose](backend/main.py#L63-L78) loads the full records.
- **Reflect** ([code](backend/memory.py#L165-L176)): used by the smoke test only. The app does not
  call it yet.
- **Mental models** ([code](backend/memory.py#L179-L204)): one playbook per failure family (env var,
  port, memory, connection pool), created by `seed.py` and added to the diagnose prompt.

## Before and after
Copied from `scripts/compare.py` run against real Hindsight and Groq. Answers vary between runs.

### A log where memory helped (`3_oom.log`)
Without memory:
```
cause: The pod was OOMKilled because it exceeded its memory limit of 384Mi,
causing a CrashLoopBackOff.
next: Increase the memory limit for the orders-api pod (e.g., to 512Mi or
higher) and redeploy, then monitor the pod to see if it stabilizes.
evidence: none
confidence: high
```
With memory:
```
cause: The pod is OOMKilled because the default number of uvicorn workers
loads a large pricing table, exceeding the 384Mi memory limit.
next: Reduce the number of uvicorn workers per pod (e.g., to two) and scale
the deployment horizontally to handle load.
avoid [INC-032]: Raised the memory limit by 128Mi
evidence: INC-032
confidence: high
```

Without memory the advice is to raise the limit. The team had already tried that (INC-032).

### A log where memory hurt (`5_web_env.log`)
Without memory:
```
cause: The client code is constructing the request URL with an undefined
segment, resulting in a request to '/undefined/orders' which returns 404.
next: Search the frontend code for the orders API call and verify that the
variable used for the path segment is correctly set before the fetch request.
evidence: none
confidence: medium
```
With memory:
```
cause: The static host does not have a rewrite rule for client‑side routes, so
the request to /undefined/orders returns a 404.
next: Add a rewrite rule that maps all paths (e.g., /*) to /index.html on the
static host.
avoid [INC-026]: Changed the router basename
evidence: INC-026
confidence: high
```

This one is wrong. The log is from the missing-variable family (the matching incident is INC-013,
a `VITE_` variable not set at build time), but the answer picked a routing incident and said
`high` confidence. Treat the confidence label as the model's opinion, not a measurement.

### Learning from a failed fix
Output of `scripts/learning_demo.py`:
```
Bank: preflight

--- FIRST DIAGNOSIS
cause:      PgBouncer was enabled in session pooling mode, causing the PostgreSQL server to see duplicate prepared statements ("S_1" already exists) when connections are reused across requests.
next step:  Reconfigure PgBouncer to use transaction pooling mode (or disable statement pooling) and restart the PgBouncer service.
evidence:   []
confidence: medium
notice:     No relevant past incident found.

marked failed, retained INC-64DC10 in 5.4s

--- SECOND DIAGNOSIS (reworded log)
cause:      PgBouncer statement pooling causing missing prepared statements in the PostgreSQL driver
next step:  Set prepareThreshold=0 on the JDBC URL so the driver stops using server-side prepared statements
avoid:      [INC-64DC10] Reconfigure PgBouncer to use transaction pooling mode (or disable statement pooling) and restart the PgBouncer service. (This fix was tried and failed in the matching past incident)
evidence:   ['INC-64DC10']
confidence: high

PASS: cites the new incident
PASS: warns against a failed fix from it
PASS: recommends the real fix
```

## Limits
- Local demo only: no authentication.
- Secret masking catches common patterns, not all. Don't paste logs with live credentials.
- The API is described in [API_CONTRACT.md](API_CONTRACT.md).
