"""Parse dotenv files into ordered entries, keeping line numbers for error reports."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.\-]*$")


@dataclass(frozen=True)
class Entry:
    key: str
    value: str
    line: int


@dataclass(frozen=True)
class ParseIssue:
    line: int
    message: str


@dataclass
class EnvFile:
    path: str
    entries: list[Entry]
    issues: list[ParseIssue]

    def as_dict(self) -> dict[str, str]:
        """Last definition wins, matching how most dotenv loaders behave."""
        return {e.key: e.value for e in self.entries}

    def keys(self) -> list[str]:
        seen: dict[str, None] = {}
        for e in self.entries:
            seen.setdefault(e.key, None)
        return list(seen)


def _strip_inline_comment(raw: str) -> str:
    # An unquoted value ends at " #". A bare "#" inside a value (e.g. a URL fragment) is kept.
    idx = raw.find(" #")
    if idx == -1:
        idx = raw.find("\t#")
    return raw[:idx] if idx != -1 else raw


def _parse_value(raw: str) -> tuple[str, str | None]:
    """Return (value, error). Supports single, double and unquoted values."""
    raw = raw.strip()
    if not raw:
        return "", None
    quote = raw[0]
    if quote in ("'", '"', "`"):
        end = raw.find(quote, 1)
        while quote == '"' and end != -1 and raw[end - 1] == "\\":
            end = raw.find(quote, end + 1)
        if end == -1:
            return raw[1:], f"unterminated {quote} quote"
        value = raw[1:end]
        if quote == '"':
            value = (
                value.replace("\\n", "\n").replace("\\t", "\t").replace('\\"', '"').replace("\\\\", "\\")
            )
        return value, None
    return _strip_inline_comment(raw).strip(), None


def parse_text(text: str, path: str = "<string>") -> EnvFile:
    entries: list[Entry] = []
    issues: list[ParseIssue] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("export "):
            stripped = stripped[len("export ") :].lstrip()
        if "=" not in stripped:
            issues.append(ParseIssue(lineno, f"line has no '=': {stripped[:40]!r}"))
            continue
        key, _, raw_value = stripped.partition("=")
        key = key.strip()
        if not _KEY_RE.match(key):
            issues.append(ParseIssue(lineno, f"invalid key name {key!r}"))
            continue
        value, err = _parse_value(raw_value)
        if err:
            issues.append(ParseIssue(lineno, f"{key}: {err}"))
        entries.append(Entry(key, value, lineno))
    return EnvFile(path, entries, issues)


def parse_file(path: str | Path) -> EnvFile:
    p = Path(path)
    text = p.read_text(encoding="utf-8-sig")
    return parse_text(text, str(p))
