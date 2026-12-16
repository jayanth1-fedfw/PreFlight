"""Run the held-out logs without and with memory and print them side by side."""

import json
import shutil
import sys
import textwrap
from itertools import zip_longest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from backend import main as api  # noqa: E402
from backend import store  # noqa: E402
from backend.models import DiagnoseRequest  # noqa: E402

WIDTH = max(40, (shutil.get_terminal_size((160, 40)).columns - 3) // 2)


def block(result: dict) -> list[str]:
    parts = [
        f"cause: {result['likely_cause']}",
        f"next: {result['next_step']}",
        *[f"avoid [{a['incident_id']}]: {a['fix']}" for a in result["avoid"]],
        f"evidence: {', '.join(result['evidence']) or 'none'}",
        f"confidence: {result['confidence']}",
    ]
    if result["notice"]:
        parts.append(f"notice: {result['notice']}")
    return [line for part in parts for line in textwrap.wrap(part, WIDTH)]


def main() -> int:
    folder = ROOT / "data" / "test_logs"
    expected = json.loads((folder / "expected.json").read_text(encoding="utf-8"))
    known = store.incidents()
    problems = 0
    for name, family in expected.items():
        text = (folder / name).read_text(encoding="utf-8")
        without, with_memory = (api.diagnose(DiagnoseRequest(log=text, use_memory=m)) for m in (False, True))
        print(f"\n{'=' * (WIDTH * 2 + 3)}\n{name}  (family: {family})")
        print(f"{'WITHOUT MEMORY':<{WIDTH}} | WITH MEMORY")
        for left, right in zip_longest(block(without), block(with_memory), fillvalue=""):
            print(f"{left:<{WIDTH}} | {right}")
        cited = with_memory["evidence"] + [a["incident_id"] for a in with_memory["avoid"]]
        if any(i not in known for i in cited) or with_memory["fallback"] or not with_memory["used_memory"]:
            problems += 1
    print(f"\n{len(expected) - problems}/{len(expected)} logs got a memory answer with only real ids")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
