# Review for the builder

Reviewed at commit `2525faf`. The reviewer also wrote this code, so this is not an independent review.
Weights: innovation 30, Hindsight memory 25, technical 20, UX 15, impact 10.
"Reproduced" means shown with mocked services. Nothing has run against real Hindsight or Groq.

## Status after fixes
Fixed and covered by mocked tests: **2, 3, 4, 6, 8, 9** (the listed cases), **10, 11**.
Still open: **1, 5, 7, 12-16**. Line numbers below refer to `2525faf`, before the fixes.
Item 3 is narrowed, not closed: `avoid` now shows only recorded failed fixes and unknown ids are
scrubbed, but the model's cause and next step are still its own words.

## First live run (after the fixes)
Item 1 is largely closed: smoke test, seeding, `compare.py`, `learning_demo.py` and one Compare in
the browser ran against real services. Saving an outcome from the browser has not. New finding:
**17 (High).** `data/test_logs/5_web_env.log` gets a confidently wrong memory answer (see README).
`compare.py` also hit Groq rate limits and waited up to 10 s, which can happen on stage.

## Second pass
Also fixed: **5** (Diagnose now calls `reflect`), **12, 13, 14**. Item **7** is reduced by a mission
instruction, not closed. Open: **15, 16, 17** (`5_web_env.log` is still unreliable).

## Third pass
- **15 fixed:** a notice names recalled ids that have no local record.
- **16 fixed:** `compare.py` checks citations against the incidents the model was given.
- **17 partly fixed:** code now caps confidence at `medium` when the cited incidents do not share the
  log's error, or memory's summary does not point to them. The answer itself is still often wrong.
  A stricter matching rule in the prompt was tried and **removed**: in the browser run it lost the DB
  pool match, the learned fix and the Preflight warnings.

With that stricter rule, three `compare.py` runs gave for `5_web_env.log`: right with `high` (run 1),
wrong with `medium` (runs 2 and 3). All runs cited only recalled incidents. These runs do **not**
describe the final prompt. `5_web_env.log` influenced these rules, so it is no longer a held-out test.
**Not yet done with the final code:** `compare.py` three times, and the `DEMO.md` browser flow.

## Critical
1. **Nothing has run live** (all of `backend/memory.py`, `backend/llm.py:104`). Recall quality,
   learning, mental models and the strict-schema call are all unproven. This puts every weight at risk.
   Add the keys, then run `smoke_test`, `seed`, `compare`, `learning_demo`.

## High
2. **One slow retain freezes the app** (`backend/main.py:118-177`, `backend/store.py:18`).
   `outcome` holds the store lock while Hindsight retains, and every store read and write needs it.
   Reproduced: a diagnose waited the full 4 s behind a 4 s retain. The timeout is 180 s with 2 attempts.
   *UX, technical.*
3. **Ids are checked, the words around them are not** (`backend/main.py:80-83,102-104`).
   Reproduced: "INC-999" in `likely_cause`, a made-up failed fix attributed to a real id, and a
   `next_step` that matches a failed fix all reach the screen. Playbook text (`backend/llm.py:82-83`)
   also puts ids that were not recalled into the prompt. *Memory, technical.*
4. **Learned incident ids can collide and overwrite memory** (`backend/store.py:43-45`,
   `backend/memory.py:122`). Ids come from local files, but the Hindsight bank is shared and a
   repeated `document_id` replaces. A second clone, or deleting `data/runtime`, reissues `INC-041`.
   Until fixed, only delete `data/runtime` together with switching to a new `PREFLIGHT_BANK`.
5. **`reflect` is not used by the app** (`backend/memory.py:165`). Only `scripts/smoke_test.py:75`
   calls it. Mental models run reflect on the server, but have never run. *Memory.*
6. **Two Groq responses cause a 500** (`backend/llm.py:126,131`). Reproduced: an empty `choices`
   list, and a `retry-after` header that is a date. *Technical.*

## Medium
7. **Stored prompt injection** (`backend/memory.py:91-102`, `backend/llm.py:81-83`). A pasted log or
   note is retained, then returns in later prompts and in playbooks. The extraction step has no
   "this is data" guard, and `/api/outcome` has no auth. By code reading, not reproduced live.
8. **`service` skips both protections** (`backend/llm.py:85`, `backend/main.py:109,129`). It is not
   redacted and sits outside the data block. Reproduced. The UI offers fixed values; the API does not.
9. **Redaction misses common secrets** (`backend/redact.py:5-19`). Reproduced leaks: `Authorization:
   Basic …`, `DB_PASS=…`, `--password …`, Google `AIza…` keys.
10. **A long unbroken log stalls redaction** (`backend/redact.py:7,13`). Reproduced: 14.4 s for
    20 000 identical characters, which the API accepts.
11. **A retried outcome leaves a false entry** (`backend/main.py:157-177`). After a failed retain and
    a successful retry, the timeline shows both, one still "Not yet retained". Reproduced.
12. **Python dependencies are unpinned** (`backend/requirements.txt:1-5`). A later clean install may
    get a client with a different API.
13. **The UI can spin forever** (`frontend/src/api.js:4`), and Compare drops both answers if one
    request fails (`frontend/src/App.jsx:33`).

## Low
14. A 413 (request too large) is reported as "Check the API key" (`backend/llm.py:144-146`). Reproduced.
15. Recalled ids with no local record are dropped silently (`backend/main.py:69`).
16. `compare.py` checks ids against every known incident, not the recalled ones (`scripts/compare.py:37,47`).

## Checked and fine
- **Secrets in git history:** none found. `.env` was never committed; the only key-like strings are a
  regex and a dummy test value.
- **Invented ids in `evidence` and `avoid[].incident_id`:** filtered to recalled ids.
- **Hindsight down during diagnose:** caught, answered without memory, and said so.
- **Log breaking out of its prompt block:** blocked by a random delimiter. Whether the model obeys the
  instruction is untested.
- **Run from the README:** there was no README at review time. One now exists.

## Rubric notes
- **Innovation:** "Don't try this" is the differentiator, and it relies on the model alone (item 3).
- **Impact:** there is no measured number. `minutes_to_resolve` values are invented, so don't quote them.

## Fix order
1, 2, 4, 6, 3, 5.
