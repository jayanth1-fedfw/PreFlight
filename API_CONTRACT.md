# PreFlight API contract

Base path `/api`, JSON in and out, `http://localhost:8000` in development. No auth (local demo).

## Shared types

### Incident
The full record, used in `data/incidents.json` and in citations.
```json
{
  "id": "INC-014",
  "date": "2026-09-03",
  "service": "api-gateway",
  "error_log": "Web server failed to start. Port 8080 was already in use.",
  "root_cause": "App ignored the PORT variable set by the platform",
  "fixes_tried": [
    { "fix": "Restarted the deploy", "result": "failed" },
    { "fix": "Set server.port=${PORT:8080}", "result": "worked" }
  ],
  "final_fix": "Set server.port=${PORT:8080}",
  "minutes_to_resolve": 45
}
```
- `result`: `"worked"` or `"failed"`.
- `root_cause`, `final_fix`, `minutes_to_resolve` are `null` while an incident is unresolved.

### Error
Every non-2xx response:
```json
{ "error": { "code": "llm_unavailable", "message": "Groq request failed" } }
```
| Status | code |
|---|---|
| 404 | `diagnosis_not_found` |
| 422 | `invalid_request` |
| 502 | `llm_unavailable`, `memory_unavailable` |

A memory failure never silently falls back to a memory-off answer.

## GET /api/health
```json
{ "status": "ok", "memory": true, "llm": true }
```
`memory` and `llm` report whether each is configured and reachable.

## POST /api/diagnose
Request:
```json
{ "log": "…failing log…", "service": "api-gateway", "use_memory": true }
```
- `log`: required, 1 to 20000 characters.
- `service`: optional.
- `use_memory`: optional, default `true`.

Response `200`:
```json
{
  "diagnosis_id": "dg_8f2a",
  "used_memory": true,
  "likely_cause": "The service is not binding to the platform's PORT",
  "next_step": "Set server.port=${PORT:8080} and redeploy",
  "avoid": [
    { "fix": "Restarting the deploy", "reason": "Did not help last time", "incident_id": "INC-014" }
  ],
  "citations": [
    { "why": "Same startup port failure", "incident": { "id": "INC-014", "…": "full Incident" } }
  ]
}
```
- `use_memory: false`: nothing is recalled, `citations` is `[]` and `avoid` is `[]`.
- No relevant past incident: same empty arrays, with `used_memory: true`.
- Only incidents actually returned by recall may be cited. The backend drops any other id.

## POST /api/outcome
Request:
```json
{
  "diagnosis_id": "dg_8f2a",
  "result": "failed",
  "fix_applied": "Raised the health check timeout",
  "root_cause": null,
  "minutes_spent": 20
}
```
- `diagnosis_id`, `result`, `fix_applied`: required. `root_cause`, `minutes_spent`: optional.
- The first outcome for a diagnosis creates an Incident. Later outcomes for the same diagnosis
  append to its `fixes_tried`. The whole record is retained again under the same id.
- `result: "worked"` sets `final_fix`.
- `minutes_spent` values are added into `minutes_to_resolve`, set when a fix works.
- The response is sent only after the retain finishes, so the next diagnose can use it.
- Outcomes are retained whatever the memory switch is set to. The switch affects reading only.

Response `200`:
```json
{ "incident": { "id": "INC-041", "…": "full Incident" }, "retained": true }
```

## POST /api/preflight (stretch)
Request:
```json
{ "change": "Moving the FastAPI service from Render to Kubernetes", "use_memory": true }
```
Response `200`:
```json
{
  "used_memory": true,
  "warnings": [
    {
      "risk": "Missing DATABASE_URL in the new manifest",
      "check": "Compare Render env vars with the ConfigMap and Secret",
      "incident_ids": ["INC-007"]
    }
  ],
  "citations": [ { "why": "…", "incident": { "id": "INC-007", "…": "full Incident" } } ]
}
```
With `use_memory: false`, warnings are generic and `incident_ids` and `citations` are empty.
