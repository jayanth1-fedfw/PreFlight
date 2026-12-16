"""Retain two incidents, recall them with different wording, then reflect.

Uses its own bank so the demo bank stays clean. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8")

from backend import memory  # noqa: E402

BANK = "preflight-smoke"

INCIDENTS = [
    {
        "id": "SMOKE-PORT",
        "date": "2026-09-03",
        "service": "api-gateway",
        "error_log": "==> No open ports detected. Port scan timeout reached. Tomcat started on port 8080.",
        "root_cause": "The app ignored the PORT variable set by Render",
        "fixes_tried": [
            {"fix": "Restarted the deploy", "result": "failed"},
            {"fix": "Set server.port=${PORT:8080}", "result": "worked"},
        ],
        "final_fix": "Set server.port=${PORT:8080}",
        "minutes_to_resolve": 45,
    },
    {
        "id": "SMOKE-POOL",
        "date": "2026-10-18",
        "service": "orders-api",
        "error_log": "sqlalchemy.exc.TimeoutError: QueuePool limit of size 5 overflow 10 reached",
        "root_cause": "Sessions were not closed in a background task, leaking connections",
        "fixes_tried": [
            {"fix": "Raised pool_size to 30", "result": "failed"},
            {"fix": "Closed sessions with a context manager", "result": "worked"},
        ],
        "final_fix": "Closed sessions with a context manager",
        "minutes_to_resolve": 120,
    },
]

# Deliberately worded differently from the incidents above.
QUERIES = [
    ("The platform says my web service never began listening, so the release was marked unhealthy.",
     "SMOKE-PORT"),
    ("Requests hang and then fail because the app can't get a free database connection.",
     "SMOKE-POOL"),
]


def main() -> int:
    print(f"Bank: {BANK}")
    memory.create_bank(BANK)

    for incident in INCIDENTS:
        memory.save_incident(incident, BANK)
        print(f"retained {incident['id']}")

    failures = 0
    for query, expected in QUERIES:
        matches = memory.find_similar(query, bank_id=BANK)
        top = matches[0]["incident_id"] if matches else None
        ok = top == expected
        failures += not ok
        print(f"\nQUERY: {query}")
        print(f"ranking: {[m['incident_id'] for m in matches]}")
        print(f"{'PASS' if ok else 'FAIL'}: top match {top}, expected {expected}")
        for fact in matches[0]["facts"] if matches else []:
            print(f"  - {fact}")

    question = "Our database connections are running out. What should we not bother trying, and why?"
    answer = memory.reflect_on(question, bank_id=BANK)
    print(f"\nREFLECT: {question}\n{answer['text']}\nbased on: {answer['incident_ids']}")

    print(f"\n{len(QUERIES) - failures}/{len(QUERIES)} paraphrased queries matched")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
