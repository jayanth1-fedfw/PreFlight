# PreFlight

An agent for small dev teams that remembers failed builds and deploys: the error, the root cause,
what fixed it, and what did **not** fix it.

## The problem
When a deploy fails, the knowledge of last time sits in one person's head or an old chat thread.
The team retries the obvious fix, even if it already failed once.

## What it does
- **Diagnose:** paste a failing log, get a likely cause, a next step, past incidents as evidence,
  and fixes not to try.
- **Outcome:** mark the suggestion worked or failed and add the real fix. It is retained.
- **Preflight check:** describe a change before deploying, get up to 3 warnings from past incidents.
- **Memory on/off and Compare:** the same model and instructions, with or without memory.
- **Timeline:** what was learned and when.

The incident history in `data/incidents.json` is invented for one fictional company.

## Setup
Tested on Windows with Python 3.12 and Node 24. Run from the repository root in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend\requirements-dev.txt
npm --prefix frontend ci
Copy-Item .env.example .env                    # then fill in the three values
.\.venv\Scripts\python -m pytest -q          # mocked, needs no keys
.\.venv\Scripts\python scripts\smoke_test.py  # checks Hindsight
.\.venv\Scripts\python scripts\seed.py        # loads the incidents
.\start.ps1                                    # API and UI, http://localhost:5173
```

`.env` needs `HINDSIGHT_BASE_URL`, `HINDSIGHT_API_KEY` and `GROQ_API_KEY`. If PowerShell blocks
the script, run `powershell -ExecutionPolicy Bypass -File start.ps1`.

For a separate memory bank, set `$env:PREFLIGHT_BANK = "name"` before `seed.py`, then `.\start.ps1 name`.

Without keys you can still try the screen with canned answers marked `[FAKE]`: run
`.\.venv\Scripts\python -m tests.fake_server` and `npm --prefix frontend run dev`.

## Architecture
```mermaid
flowchart LR
    UI[React UI] -->|/api| API[FastAPI]
    API --> R[Redact secrets]
    R -->|recall, reflect, retain| H[(Hindsight bank)]
    H -->|incident ids, reflection, playbooks| API
    R -->|log or change + recalled incidents| G[Groq gpt-oss-120b]
    API <--> S[(JSON files: full incidents and diagnoses)]
    G -->|JSON answer| V[Verify against records]
    V --> UI
```

## How Hindsight memory is used
All Hindsight calls are in [`backend/memory.py`](backend/memory.py).

- **Bank missions** ([code](backend/memory.py#L30-L39)): tell retain to keep
  failed fixes, and reflect to warn against them.
- **Retain** ([code](backend/memory.py#L119-L141)): each incident is one document,
  keyed by its id and dated by when it happened, so seeding again replaces instead of duplicating.
  Every outcome [retains the updated incident](backend/main.py#L206-L212).
- **Recall** ([code](backend/memory.py#L145-L164)): the error lines of the log are the
  query, and facts are grouped back into incidents.
- **Reflect** ([code](backend/memory.py#L167-L178)): runs
  [alongside recall](backend/main.py#L79-L98) in Diagnose.
  It is shown as "What memory says" and may pull in an incident recall ranked lower. Only incidents
  recall returned can be cited as evidence.
- **Mental models** ([code](backend/memory.py#L181-L206)): one playbook per
  failure family, created by `seed.py` and added to the diagnose prompt.

## Before and after
Copied from `scripts/compare.py` against real Hindsight and Groq. Answers vary between runs.

### Memory helped (`3_oom.log`)
Without memory:
```
cause: The pod was OOMKilled because it exceeded its memory limit of 384Mi,
causing a CrashLoopBackOff.
next: Increase the memory limit for the orders-api pod (e.g., to 512Mi or
higher) and redeploy, or profile the application to reduce its memory usage.
evidence: none
confidence: high
```
With memory:
```
cause: The pod is OOMKilled because the orders‑api service runs too many
uvicorn workers that each load a large pricing table, exceeding the 384Mi
memory limit.
next: Reduce the number of uvicorn workers per pod (e.g., to two) and scale
the deployment horizontally to handle load.
avoid [INC-032]: Raised the memory limit by 128Mi
avoid [INC-019]: Upgraded the Render instance size, memory filled again within
a day
evidence: INC-032, INC-019
confidence: high
```

Without memory the advice is to raise the limit. The team had already tried that (INC-032).

### Memory did not help (`5_web_env.log`)
Without memory:
```
cause: The frontend is constructing the request URL with an undefined segment,
resulting in a request to '/undefined/orders' which returns 404.
next: Inspect the code or configuration that builds the orders endpoint URL
and ensure the base path or variable is correctly defined before the fetch
call.
evidence: none
confidence: medium
```
With memory:
```
cause: The client is requesting a malformed URL
(https://app.acme.example/undefined/orders) resulting in a 404; likely the
frontend routing or base path is misconfigured, causing the fetch to hit an
undefined route.
next: Configure the static host to rewrite all client‑side routes (e.g., add a
rewrite of /* to /index.html) so that unknown paths are served by the SPA and
the correct API endpoint can be reached.
avoid [INC-026]: Changed the router basename
evidence: INC-026
confidence: medium
```

This is wrong: the matching incident is INC-013, a `VITE_` variable missing at build time. In three
repeat runs it found INC-013 once, chose INC-026 once and reported no match once. The log barely
hints at the cause.

### All five held-out logs, in that run
| Log | With memory |
|---|---|
| `1_env` | No past incident cited |
| `2_port` | Cited a port incident but misread the cause; three later runs suggested the right fix |
| `3_oom` | More specific, and warns off the fix that failed |
| `4_pool` | More specific, and warns off both fixes that failed |
| `5_web_env` | Wrong |

### Learning from a failed fix
Output of `scripts/learning_demo.py` on a freshly seeded bank:
```
Bank: preflight-proof2

--- FIRST DIAGNOSIS
cause:      PgBouncer is using a pooling mode (e.g., session pooling) that reuses connections with prepared statements, causing PostgreSQL to see duplicate prepared statement names ("S_1") when the same statement is prepared multiple times on the same backend connection.
next step:  Reconfigure PgBouncer to use transaction pooling (or disable statement caching) and reload/restart PgBouncer so that each client request gets a fresh connection without lingering prepared statements.
evidence:   []
confidence: medium
notice:     No relevant past incident found.

marked failed, retained INC-B47CD2 in 5.0s

--- SECOND DIAGNOSIS (reworded log)
cause:      PgBouncer statement caching with session pooling is causing prepared statements to disappear, leading to "prepared statement \"S_3\" does not exist" errors.
next step:  Bypass PgBouncer for the api-gateway datasource (point it directly to PostgreSQL on port 5432) to verify if the issue is resolved.
avoid:      [INC-B47CD2] Reconfigure PgBouncer to use transaction pooling (or disable statement caching) and reload/restart PgBouncer so that each client request gets a fresh connection without lingering prepared statements. (This fix was tried and failed in the past incident.)
evidence:   ['INC-B47CD2']
confidence: high

PASS: cites the new incident
PASS: warns against a failed fix from it
PASS: recommends the real fix
```

## Limits
- `high` confidence now requires a cited incident with a matching error. This check is newer than the
  example outputs above, and the demo has not been re-run in the browser since it was added.
- Local demo only: no authentication, so anyone who can reach the API can add to memory.
- Secret masking catches common patterns, not all. Don't paste logs with live credentials.
- `confidence` is the model's own opinion, and it has been `high` on a wrong answer.
- Groq's rate limit can add pauses when several requests run in a row.

More: [API_CONTRACT.md](API_CONTRACT.md), [DEMO.md](DEMO.md), [REVIEW.md](REVIEW.md).
