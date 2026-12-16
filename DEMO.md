# Demo script (3 minutes)

Rehearsed once in the browser against real services. The model's wording varies, so describe what is
on screen.

## Before you go on
1. A clean bank `preflight-stage` has been seeded. Don't run `learning_demo.py` against it.
2. Start with `.\start.ps1 preflight-stage`. Browser full screen on http://localhost:5173.
3. To rehearse, seed and use another bank name, and **record the screen** during a good run.
4. After any full run the stage bank has learned the new failure. Seed a new name for the next one:
   `$env:PREFLIGHT_BANK = "preflight-stage2"; .\.venv\Scripts\python scripts\seed.py`

## Script
| Time | Do | Say |
|---|---|---|
| 0:00 | Show the empty screen | "A deploy fails. Last time someone tried the obvious fix and it didn't work. Nobody remembers." |
| 0:20 | Click **DB pool**. Turn **Memory OFF**. **Diagnose** | "Same model, no memory. Read the next step: this is general advice." |
| 0:50 | Turn **Memory ON**. Press **Compare** | "Now it has our history. Look at the dated incidents and at *Don't try this*." |
| 1:30 | Click **New failure**. **Diagnose** | "Something we have never seen. It should say it has no matching incident." |
| 1:50 | **It failed**. Actual fix: `Point the gateway datasource straight at Postgres on port 5432, bypassing PgBouncer`. **Save failure** | "The suggestion didn't work. We tell it what did. It is now in memory, and in the timeline." |
| 2:15 | Replace the log with the text below. **Diagnose** | "Different words, same problem." |
| 2:35 | Point at next step, *Don't try this*, and the new incident | "It recommends our fix and warns us off the one that failed." |
| 2:45 | Preflight: `Moving orders-api from Render to Kubernetes`. **Check before deploying** | "And it warns us before we break it again." |

Log for 2:15:

```
Intermittent 500s from the gateway behind the connection pooler.
Postgres driver complains: prepared statement "S_3" does not exist
```

**If an answer cites something unrelated,** say so and move on. Don't talk over it.

## If the network drops
Both Hindsight and Groq are remote, so live diagnosis stops working.

1. **Preferred:** play the recording from rehearsal. Say "this was recorded earlier".
2. **If only Hindsight is down:** the app answers without memory and says so. Show that notice, then
   switch to the recording for the memory part.
3. **No recording:** stop the server, run `.\.venv\Scripts\python -m tests.fake_server`, and say
   "this is a simulation of the screen; the answers are canned". Never present it as the agent.
