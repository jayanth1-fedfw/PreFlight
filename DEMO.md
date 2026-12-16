# Demo script (3 minutes)

**Not yet rehearsed as a script.** The two scripts behind it have run against real services once, but
do not present until every step below has been seen to work in the browser. The model's wording will vary, so describe what is on screen.

## Before you go on
1. `.env` filled. Set a fresh bank for both the seed and the server:
   `$env:PREFLIGHT_BANK = "preflight-stage"`
2. Delete `data\runtime` (only together with a fresh bank name), then run `scripts\seed.py`.
3. Start the server and UI (see README). Browser full screen on http://localhost:5173.
4. Rehearse with a different bank name, and **record the screen** during a good run.

## Script
| Time | Do | Say |
|---|---|---|
| 0:00 | Show the empty screen | "A deploy fails. Last time someone tried the obvious fix and it didn't work. Nobody remembers." |
| 0:20 | Click **DB pool**. Turn **Memory OFF**. **Diagnose** | "Same model, no memory. Read the next step: this is general advice." |
| 0:50 | Turn **Memory ON**. Press **Compare** | "Now it has our history. Look at the dated incidents and at *Don't try this*." |
| 1:30 | Click **New failure**. **Diagnose** | "Something we have never seen. It should say it has no matching incident." |
| 1:50 | **It failed**. Actual fix: `Set prepareThreshold=0 on the JDBC URL`. **Save failure** | "The suggestion didn't work. We tell it what did. It is now in memory, and in the timeline." |
| 2:15 | Replace the log with the text below. **Diagnose** | "Different words, same problem." |
| 2:40 | Point at next step, *Don't try this*, and the new incident | "It recommends our fix and warns us off the one that failed." |

Log for 2:15:

```
Intermittent 500s from the gateway behind the connection pooler.
Postgres driver complains: prepared statement "S_3" does not exist
```

**Check in rehearsal:** at 1:30 the answer may cite an unrelated pooling incident; at 2:40 it may not
pick up the new one. If either happens, fix it before presenting. Don't talk over it.

## If the network drops
Both Hindsight and Groq are remote, so live diagnosis stops working.

1. **Preferred:** play the recording from rehearsal. Say "this was recorded earlier".
2. **If only Hindsight is down:** the app answers without memory and says so. Show that notice, then
   switch to the recording for the memory part.
3. **No recording:** stop the server, run `.\.venv\Scripts\python -m tests.fake_server`, and say
   "this is a simulation of the screen; the answers are canned". Never present it as the agent.
