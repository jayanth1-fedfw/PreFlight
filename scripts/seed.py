"""Create the bank and retain data/incidents.json. Safe to run again: ids replace, not duplicate."""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from backend import memory  # noqa: E402

BATCH = 10


def main() -> None:
    incidents = json.loads((ROOT / "data" / "incidents.json").read_text(encoding="utf-8"))
    print(f"Bank: {memory.BANK_ID}, {len(incidents)} incidents")
    memory.create_bank()
    for start in range(0, len(incidents), BATCH):
        batch = incidents[start : start + BATCH]
        began = time.monotonic()
        memory.save_incidents(batch)
        print(f"retained {batch[0]['id']}..{batch[-1]['id']} in {time.monotonic() - began:.0f}s")
    try:
        print(f"mental models created: {memory.ensure_mental_models()}")
    except Exception as error:  # playbooks are extra; the incidents are already saved
        print(f"mental models skipped: {error}")


if __name__ == "__main__":
    main()
