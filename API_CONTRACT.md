# PreFlight API contract

Base path `/api`, JSON in and out, `http://localhost:8000` in development. No auth (local demo).
Secrets that look like keys or passwords are masked before anything is stored or sent out.

## Incident
The record used in `data/incidents.json` and in diagnose answers.
```json
{
  "id": "INC-014",
  "date": "2026-09-03",
  "service": "api-gateway",
  "error_log": "Port scan timeout reached",
  "root_cause": "App ignored the PORT variable",
  "fixes_tried": [{ "fix": "Restarted the deploy", "result": "failed" }],
  "final_fix": "Set server.port=${PORT:8080}",
  "minutes_to_resolve": 45
}
```
`result` is `"worked"` or `"failed"`. `root_cause`, `final_fix` and `minutes_to_resolve` may be `null`.
Learned incidents have random ids such as `INC-9F3A2C`, and also carry `notes`, `related` (ids) and `events`.

## Errors
```json
{ "error": { "code": "invalid_request", "message": "log: Field required" } }
```
| Status | code |
|---|---|
| 404 | `diagnosis_not_found` |
| 422 | `invalid_request` |
| 502 | `memory_unavailable` (outcome only) |

## GET /api/health
`{ "status": "ok", "memory": true, "llm": true }`. `memory` means Hindsight answered;
`llm` means a Groq key is configured (it is not called).

## POST /api/diagnose
```json
{ "log": "…", "service": "api-gateway", "use_memory": true }
```
`log`: 1 to 20000 characters. `service` optional. `use_memory` defaults to `true`.

```json
{
  "diagnosis_id": "dg_8f2a11",
  "used_memory": true,
  "fallback": false,
  "notice": null,
  "reflection": "Past incident INC-008 matches…",
  "likely_cause": "…",
  "next_step": "…",
  "avoid": [{ "fix": "Restarting", "reason": "Did not help", "incident_id": "INC-008" }],
  "evidence": ["INC-008"],
  "incidents": [{ "id": "INC-008", "…": "full Incident, same order as evidence" }],
  "confidence": "high"
}
```
- `evidence` and `avoid` only ever name incidents that recall returned; other ids in the text are replaced.
- `avoid[].fix` is the recorded failed fix, in the record's words, and only from incidents in `evidence`.
- `reflection` is Hindsight's `reflect` summary, or `null` (memory off, or reflect failed).
- If `next_step` matches a fix that already failed, `confidence` is `low` and `notice` says so.
- `use_memory: false`: nothing is recalled; `evidence`, `avoid`, `incidents` are empty.
- Hindsight unreachable: `200`, `used_memory: false`, and `notice` says so.
- Model failure (bad output twice, rate limit, no key): `200`, `fallback: true`,
  `confidence: "low"`, `notice` says why. `evidence` then lists what was recalled, unassessed.
- Nothing relevant: empty `evidence` and a `notice`.

## POST /api/outcome
```json
{ "diagnosis_id": "dg_8f2a11", "worked": false, "actual_fix": "…", "notes": "…" }
```
`worked` rates the suggested `next_step`. `actual_fix` and `notes` are optional.
- `worked: true`: the suggestion is recorded as worked (`actual_fix`, if given, becomes the final fix).
- `worked: false`: the suggestion is recorded as failed; `actual_fix` as what worked.
- After a `fallback` answer there is no suggestion to rate, so `actual_fix` is required.
- The first outcome of a diagnosis creates an incident; later ones append to it and retain the
  whole record again under the same id.
- Replies after Hindsight has retained it. Outcomes are retained whatever the memory switch says.

Response: `{ "incident": { "…": "full Incident" }, "retained": true }`

## GET /api/timeline
What the agent learned, newest first.
```json
{ "events": [{ "at": "2026-12-16T09:30:00+00:00", "incident_id": "INC-9F3A2C", "service": "api-gateway",
  "worked": false, "suggested": "…", "actual_fix": "…", "notes": null, "retained": true }] }
```

## POST /api/preflight
`{ "change_description": "…" }`, 1 to 4000 characters.
```json
{
  "used_memory": true,
  "notice": null,
  "warnings": [{ "incident_id": "INC-022", "date": "2026-09-11", "service": "orders-api",
    "what_broke": "…", "check": "…", "fixed_by": "…" }]
}
```
At most 3 warnings, each for a recalled incident. `what_broke` and `fixed_by` come from the record;
only `check` is written by the model. Hindsight or model failure: `200`, no warnings, and a `notice`.
