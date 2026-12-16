"""Full incident records and diagnoses, in JSON files. Hindsight holds only extracted facts."""

import json
import os
import secrets
import threading
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
SEED_FILE = DATA / "incidents.json"
lock = threading.RLock()


def _runtime() -> Path:
    # one folder per bank, so switching to a fresh bank also starts with fresh local records
    return Path(os.getenv("PREFLIGHT_RUNTIME_DIR") or DATA / "runtime" / os.getenv("PREFLIGHT_BANK", "preflight"))


def _read(path: Path, default):
    with lock:  # Windows cannot replace a file another thread has open
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def _write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2), encoding="utf-8")
    temp.replace(path)


def incidents() -> dict[str, dict]:
    records = _read(SEED_FILE, []) + list(learned().values())
    return {record["id"]: record for record in records}


def learned() -> dict[str, dict]:
    return _read(_runtime() / "incidents.json", {})


def save_incident(record: dict) -> None:
    with lock:
        _write(_runtime() / "incidents.json", {**learned(), record["id"]: record})


def next_incident_id() -> str:
    # Random, not sequential: the Hindsight bank is shared and a repeated id replaces a memory,
    # while the local files that would count upwards differ per clone and can be deleted.
    return f"INC-{secrets.token_hex(3).upper()}"


def diagnosis(diagnosis_id: str) -> dict | None:
    return _read(_runtime() / "diagnoses.json", {}).get(diagnosis_id)


def save_diagnosis(diagnosis_id: str, value: dict) -> None:
    with lock:
        path = _runtime() / "diagnoses.json"
        _write(path, {**_read(path, {}), diagnosis_id: value})
