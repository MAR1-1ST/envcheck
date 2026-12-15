"""Detect values that look like real credentials.

The patterns are deliberately conservative: a template file full of false alarms
gets the tool switched off, which is worse than missing an exotic token format.
"""

from __future__ import annotations

import re

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("AWS access key ID", re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{60,}\b")),
    ("Stripe live key", re.compile(r"\b(sk|rk)_live_[A-Za-z0-9]{20,}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    # Anthropic before OpenAI: "sk-ant-..." would also match the broader OpenAI pattern.
    ("Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{32,}\b")),
    ("OpenAI API key", re.compile(r"\bsk-(proj-)?[A-Za-z0-9_-]{32,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("Password in URL", re.compile(r"://[^/\s:@]+:([^/\s:@]{4,})@")),
]

# Values people put in templates on purpose. Matching is case-insensitive.
PLACEHOLDER_HINTS = (
    "changeme", "change_me", "change-me", "example", "placeholder", "your", "xxx",
    "dummy", "fake", "test", "sample", "todo", "replace", "secret", "password", "<", "${",
)


def looks_like_placeholder(value: str) -> bool:
    low = value.lower()
    return any(h in low for h in PLACEHOLDER_HINTS)


def find_secret(value: str) -> str | None:
    """Return the kind of secret the value looks like, or None."""
    if not value:
        return None
    for name, pattern in SECRET_PATTERNS:
        m = pattern.search(value)
        if not m:
            continue
        if name == "Password in URL":
            if looks_like_placeholder(m.group(1)):
                continue
        elif looks_like_placeholder(m.group(0)):
            continue
        return name
    return None
