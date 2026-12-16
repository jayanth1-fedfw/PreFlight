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


# Words and names too common to show that two logs record the same failure.
_COMMON = set(
    "error errors exception failed failure fatal info warn debug service status code request "
    "with from that this after during when deploy http https application springframework".split()
)
_MARKER = re.compile(r"\b(?!(?:TypeError|RuntimeError)\b)(?:[A-Z]\w+(?:Error|Exception)|[A-Z]{2,}(?:_[A-Z]+)+|OOMKilled)\b")


def _words(text: str) -> set[str]:
    text = re.sub(r"https?://[^/\s]+", " ", text)  # a shared host says nothing about the failure
    return {word.lower() for word in re.findall(r"[A-Za-z_]{4,}", text)} - _COMMON


def same_signature(log: str, incident: dict) -> bool:
    """Do the two logs share a specific error name, or at least three telling words?"""
    recorded = incident["error_log"]
    if set(_MARKER.findall(log)) & set(_MARKER.findall(recorded)):
        return True
    return len(_words(log) & _words(recorded)) >= 3


def weak_evidence(log: str, cited: list[dict], reflection: str) -> str | None:
    """Why the cited incidents do not justify high confidence, or None if they do."""
    if not cited:
        return "no past incident supports it"
    if not any(same_signature(log, incident) for incident in cited):
        return "the cited incidents show a different error from this log"
    if reflection and not {i["id"] for i in cited} & set(named_ids(reflection)):
        return "memory's own summary does not point to the cited incidents"
    return None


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
