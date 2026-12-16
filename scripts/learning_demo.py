"""Diagnose, mark the suggestion failed, give the real fix, then diagnose a reworded log.

Each run adds one learned incident to the bank named by PREFLIGHT_BANK (default "preflight").
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8")

from backend import main as api  # noqa: E402
from backend import memory  # noqa: E402
from backend.models import DiagnoseRequest, OutcomeRequest  # noqa: E402

FIRST = """org.postgresql.util.PSQLException: ERROR: prepared statement "S_1" already exists
  at org.postgresql.core.v3.QueryExecutorImpl.receiveErrorResponse
api-gateway 500 on roughly one request in five since PgBouncer was switched on"""
REWORDED = """Intermittent 500s from the gateway behind the connection pooler.
Postgres driver complains: prepared statement "S_3" does not exist"""
REAL_FIX = "Point the gateway datasource straight at Postgres on port 5432, bypassing PgBouncer"


def show(title: str, result: dict) -> None:
    print(f"\n--- {title}")
    print(f"cause:      {result['likely_cause']}")
    print(f"next step:  {result['next_step']}")
    for item in result["avoid"]:
        print(f"avoid:      [{item['incident_id']}] {item['fix']} ({item['reason']})")
    print(f"evidence:   {result['evidence']}\nconfidence: {result['confidence']}")
    if result["notice"]:
        print(f"notice:     {result['notice']}")


def main() -> int:
    print(f"Bank: {memory.BANK_ID}")
    first = api.diagnose(DiagnoseRequest(log=FIRST, service="api-gateway"))
    show("FIRST DIAGNOSIS", first)
    if first["fallback"] or not first["used_memory"]:
        print("\nCannot run the demo: see the notice above.")
        return 1

    began = time.monotonic()
    record = api.outcome(
        OutcomeRequest(diagnosis_id=first["diagnosis_id"], worked=False, actual_fix=REAL_FIX)
    )["incident"]
    print(f"\nmarked failed, retained {record['id']} in {time.monotonic() - began:.1f}s")

    # Retain is synchronous, but give Hindsight a while if the new incident is not recalled yet.
    for attempt in range(7):
        second = api.diagnose(DiagnoseRequest(log=REWORDED, service="api-gateway"))
        if record["id"] in second["evidence"] or attempt == 6:
            break
        recalled = [m["incident_id"] for m in memory.find_similar(REWORDED, limit=4)]
        print(f"not cited yet (recalled {recalled}, pending consolidation: {memory.pending_consolidation()})")
        time.sleep(10)
    show("SECOND DIAGNOSIS (reworded log)", second)

    checks = {
        "cites the new incident": record["id"] in second["evidence"],
        "warns against a failed fix from it": any(a["incident_id"] == record["id"] for a in second["avoid"]),
        "recommends the real fix": any(w in second["next_step"].lower() for w in ("5432", "bypass")),
    }
    print()
    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'}: {name}")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
