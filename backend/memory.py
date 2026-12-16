"""The only module that talks to Hindsight (hindsight-client 1.3.x).

The client calls here are synchronous, so call these from plain `def` routes, not `async def`.
"""

import os
import re
import threading
from pathlib import Path

from dotenv import load_dotenv
from hindsight_client import Hindsight

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

BANK_ID = "preflight"

RETAIN_MISSION = (
    "Track deploy and build failures. For each incident keep the service, the exact error "
    "message, the root cause, every fix that was tried and whether it worked or FAILED, "
    "and the final fix. Failed fixes matter as much as successful ones."
)
REFLECT_MISSION = (
    "You are the on-call memory of a small dev team. Track deploy failures, root causes, "
    "and which fixes worked or failed. Name past incident ids, warn against fixes that "
    "failed before, and say so plainly when no past incident is relevant."
)

# Recall only reads the first 500 tokens of a query, so send the telling part of a log.
_MAX_QUERY_CHARS = 1500
_ERROR_LINE = re.compile(
    r"error|exception|fail|fatal|denied|refused|timeout|timed out|killed|oom|"
    r"caused by|not found|unable|cannot|could not|exit(ed)? (code|status)",
    re.IGNORECASE,
)

_local = threading.local()


def _client() -> Hindsight:
    """One client per thread: each sync call drives its own event loop."""
    if not hasattr(_local, "client"):
        base_url = os.getenv("HINDSIGHT_BASE_URL")
        if not base_url:
            raise RuntimeError("HINDSIGHT_BASE_URL is not set. Add it to .env.")
        _local.client = Hindsight(base_url=base_url, api_key=os.getenv("HINDSIGHT_API_KEY") or None)
    return _local.client


def _focus(log: str) -> str:
    """Shorten a long log to its error lines, most recent kept."""
    log = log.strip()
    if len(log) <= _MAX_QUERY_CHARS:
        return log
    lines = [line.strip()[:300] for line in log.splitlines() if line.strip()]
    wanted = [line for line in lines if _ERROR_LINE.search(line)] or lines
    picked: list[str] = []
    size = 0
    for line in reversed(wanted):
        if line in picked:
            continue
        if size + len(line) > _MAX_QUERY_CHARS:
            break
        picked.append(line)
        size += len(line) + 1
    return "\n".join(reversed(picked))


def _format_incident(incident: dict) -> str:
    """Turn an Incident (see API_CONTRACT.md) into the text Hindsight extracts facts from."""
    iid = incident["id"]
    lines = [
        f"Incident {iid} on {incident['date']}: deploy failure in service {incident['service']}.",
        f"Error log: {incident['error_log']}",
        f"Root cause: {incident.get('root_cause') or 'not yet known'}.",
    ]
    for attempt in incident.get("fixes_tried", []):
        outcome = "WORKED" if attempt["result"] == "worked" else "FAILED and did not fix it"
        lines.append(f"In incident {iid}, the fix '{attempt['fix']}' {outcome}.")
    if incident.get("final_fix"):
        lines.append(f"Final fix for incident {iid}: {incident['final_fix']}.")
    else:
        lines.append(f"Incident {iid} is still unresolved.")
    if incident.get("minutes_to_resolve") is not None:
        lines.append(f"Minutes to resolve: {incident['minutes_to_resolve']}.")
    return "\n".join(lines)


def create_bank(bank_id: str = BANK_ID) -> None:
    """Create the bank, or update its missions if it exists."""
    _client().create_bank(
        bank_id=bank_id,
        retain_mission=RETAIN_MISSION,
        reflect_mission=REFLECT_MISSION,
    )


def save_incident(incident: dict, bank_id: str = BANK_ID) -> None:
    """Retain one whole incident. The same id replaces the earlier version.

    Blocks until Hindsight has processed it, so the next recall sees it.
    """
    response = _client().retain(
        bank_id=bank_id,
        content=_format_incident(incident),
        timestamp=incident["date"],
        context="deploy failure post-mortem",
        document_id=incident["id"],
        metadata={"incident_id": incident["id"], "service": incident["service"]},
    )
    if not response.success:
        raise RuntimeError(f"Hindsight did not retain {incident['id']}")


def find_similar(log: str, limit: int = 3, bank_id: str = BANK_ID) -> list[dict]:
    """Past incidents related to a log, best first: [{"incident_id", "facts"}].

    Recall returns extracted facts, so they are grouped back by incident. There is no
    relevance cut-off: the caller must judge whether a match really applies.
    """
    query = _focus(log)
    if not query:
        return []
    response = _client().recall(
        bank_id=bank_id,
        query=query,
        types=["world", "experience"],  # observations span incidents and have no document_id
        budget="mid",
    )
    matches: dict[str, list[str]] = {}
    for result in response.results:
        if result.document_id:
            matches.setdefault(result.document_id, []).append(result.text)
    return [{"incident_id": i, "facts": f} for i, f in list(matches.items())[:limit]]


def reflect_on(query: str, context: str | None = None, bank_id: str = BANK_ID) -> dict:
    """Reasoned answer across memories: {"text", "incident_ids"}."""
    response = _client().reflect(
        bank_id=bank_id,
        query=query,
        context=context,
        budget="low",
        include_facts=True,
    )
    facts = (response.based_on.memories if response.based_on else None) or []
    ids = dict.fromkeys(fact.document_id for fact in facts if fact.document_id)
    return {"text": response.text, "incident_ids": list(ids)}
