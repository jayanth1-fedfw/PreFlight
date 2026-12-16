"""Check what the model wrote against the records it was given."""

import re
from difflib import SequenceMatcher

_ID = re.compile(r"\bINC-[0-9A-Z]+\b", re.IGNORECASE)


def _norm(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def _similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, _norm(a), _norm(b), autojunk=False).ratio()


def scrub_ids(text: str, real: dict) -> str:
    """Replace incident ids that were not recalled."""
    return _ID.sub(lambda m: m[0] if m[0].upper() in real else "(unverified incident)", text)


def named_ids(text: str) -> list[str]:
    return list(dict.fromkeys(match.upper() for match in _ID.findall(text)))


def checked_avoid(items: list, real: dict) -> list[dict]:
    """Keep only fixes recorded as failed for that incident, in the record's own words."""
    kept = []
    for item in items:
        incident = real.get(item.get("incident_id"))
        failed = [a["fix"] for a in incident["fixes_tried"] if a["result"] == "failed"] if incident else []
        best = max(failed, key=lambda fix: _similarity(fix, item.get("fix", "")), default=None)
        if best is None or _similarity(best, item.get("fix", "")) < 0.6:
            continue
        entry = {"fix": best, "reason": scrub_ids(item.get("reason", ""), real), "incident_id": incident["id"]}
        if all((k["fix"], k["incident_id"]) != (best, incident["id"]) for k in kept):
            kept.append(entry)
    return kept


def failed_before(step: str, incidents: list[dict]) -> str | None:
    """Id of a cited incident where this same step failed."""
    for incident in incidents:
        for attempt in incident["fixes_tried"]:
            if attempt["result"] == "failed" and _similarity(attempt["fix"], step) >= 0.85:
                return incident["id"]
    return None
