"""Mask obvious secrets before text is stored or sent to Groq or Hindsight. Not exhaustive."""

import re

_PATTERNS = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.S), "[REDACTED KEY]"),
    (re.compile(r"(\b[a-z][a-z0-9+.-]*://[^\s:/@]*:)[^\s/]+(@)", re.I), r"\1[REDACTED]\2"),
    (re.compile(r"\b(Bearer\s+)[A-Za-z0-9._~+/=-]{12,}", re.I), r"\1[REDACTED]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+"), "[REDACTED JWT]"),
    (re.compile(r"\b(sk-|sk_live_|sk_test_|gsk_|ghp_|github_pat_|xox[abprs]-|AKIA)[A-Za-z0-9_-]{12,}"), "[REDACTED]"),
    (
        re.compile(
            r"""([A-Za-z0-9_.-]*(?:password|passwd|secret|token|api[_-]?key)[A-Za-z0-9_.-]*["']?\s*[=:]\s*)"""
            r"""(?!\$|\[REDACTED)("[^"\n]*"|'[^'\n]*'|[^\s,;"']+)""",
            re.I,
        ),
        r"\1[REDACTED]",
    ),
]


def redact(text: str) -> str:
    for pattern, replacement in _PATTERNS:
        text = pattern.sub(replacement, text)
    return text
