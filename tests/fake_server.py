"""The real API with Hindsight and Groq faked, to click through the UI without keys.

    python -m tests.fake_server

Matching is crude word overlap and answers are templated. It proves the screen and the API
wiring, nothing about memory or model quality.
"""

import os
import re
import tempfile
import time

import uvicorn

os.environ.setdefault("PREFLIGHT_RUNTIME_DIR", tempfile.mkdtemp(prefix="preflight-fake-"))

from backend import llm, main, memory, store  # noqa: E402

_WORDS = re.compile(r"[A-Za-z_]{5,}")


def _words(text: str) -> set[str]:
    return {w.lower() for w in _WORDS.findall(text)}


def find_similar(log, limit=4, bank_id=None):
    query = _words(log)
    scored = sorted(
        ((len(query & _words(r["error_log"])), r["date"], i) for i, r in store.incidents().items()),
        reverse=True,
    )
    return [{"incident_id": i, "facts": []} for score, _, i in scored[:limit] if score >= 3]


def diagnose(log, service, incidents, playbooks, reflection=""):
    time.sleep(0.6)
    if not incidents:
        return {"likely_cause": "[FAKE] Generic guess.", "next_step": "[FAKE] Read the log and redeploy.",
                "avoid": [], "evidence": [], "confidence": "low"}
    top = incidents[0]
    return {
        "likely_cause": f"[FAKE] {top['root_cause'] or top['notes'] or 'Same failure as ' + top['id']}",
        "next_step": top["final_fix"] or "[FAKE] Investigate further.",
        "avoid": [{"fix": a["fix"], "reason": "failed before", "incident_id": top["id"]}
                  for a in top["fixes_tried"] if a["result"] == "failed"],
        "evidence": [top["id"]],
        "confidence": "medium",
    }


memory.find_similar = find_similar
memory.reflect_on = lambda query, context=None, bank_id=None: {"text": "[FAKE] No real reflection.", "incident_ids": []}
llm.preflight = lambda change, incidents: {"warnings": [{"incident_id": incidents[0]["id"], "check": "[FAKE] Check it."}]}
memory.playbooks = lambda bank_id=None: []
memory.save_incident = lambda record, bank_id=None: time.sleep(0.6)
memory.pending_consolidation = lambda bank_id=None: 0
llm.diagnose = diagnose
llm.configured = lambda: True

if __name__ == "__main__":
    uvicorn.run(main.app, host="127.0.0.1", port=8000, log_level="warning")
