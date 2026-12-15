"""The checks envcheck runs. Each returns a list of Findings; nothing here prints."""

from __future__ import annotations

import fnmatch
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Mapping

from .parser import EnvFile
from .secrets import find_secret

ERROR = "error"
WARNING = "warning"


@dataclass(frozen=True)
class Finding:
    level: str  # "error" or "warning"
    code: str  # stable id, e.g. "missing-key", for scripts and --ignore
    message: str
    key: str | None = None
    file: str | None = None
    line: int | None = None

    def to_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v is not None}


def check_parse(env: EnvFile) -> list[Finding]:
    return [Finding(ERROR, "parse-error", i.message, file=env.path, line=i.line) for i in env.issues]


def check_duplicates(env: EnvFile) -> list[Finding]:
    first_line: dict[str, int] = {}
    out: list[Finding] = []
    for e in env.entries:
        if e.key in first_line:
            out.append(
                Finding(
                    WARNING,
                    "duplicate-key",
                    f"{e.key} is defined again (first on line {first_line[e.key]}); the last value wins",
                    key=e.key,
                    file=env.path,
                    line=e.line,
                )
            )
        else:
            first_line[e.key] = e.line
    return out


def check_against_example(
    actual: Mapping[str, str],
    example: EnvFile,
    *,
    source: str,
    allow_empty: Iterable[str] = (),
    actual_lines: Mapping[str, int] | None = None,
) -> list[Finding]:
    """Compare real values against the template.

    `actual` may be a parsed .env file or the process environment (deploy/CI mode).
    In environment mode extra keys are never reported: the environment always has
    PATH, HOME and friends.
    """
    allow = set(allow_empty)
    lines = actual_lines or {}
    out: list[Finding] = []
    example_lines = {e.key: e.line for e in example.entries}

    for key in example.keys():
        if key not in actual:
            out.append(
                Finding(
                    ERROR,
                    "missing-key",
                    f"{key} is in {example.path} but not set in {source}",
                    key=key,
                    file=example.path,
                    line=example_lines.get(key),
                )
            )
        elif actual[key].strip() == "" and key not in allow:
            out.append(
                Finding(
                    ERROR,
                    "empty-value",
                    f"{key} is set but empty in {source}",
                    key=key,
                    file=source if actual_lines is not None else None,
                    line=lines.get(key),
                )
            )

    if actual_lines is not None:  # only for files, see docstring
        example_keys = set(example_lines)
        for key in actual:
            if key not in example_keys:
                out.append(
                    Finding(
                        WARNING,
                        "extra-key",
                        f"{key} is in {source} but missing from {example.path} "
                        "(add it so teammates know it exists)",
                        key=key,
                        file=source,
                        line=lines.get(key),
                    )
                )
    return out


def check_example_secrets(example: EnvFile) -> list[Finding]:
    """A template is committed to git, so a real credential in it is a leak."""
    out: list[Finding] = []
    for e in example.entries:
        kind = find_secret(e.value)
        if kind:
            out.append(
                Finding(
                    ERROR,
                    "secret-in-example",
                    f"{e.key} in {example.path} looks like a real {kind}. "
                    "Replace it with a placeholder and rotate the credential",
                    key=e.key,
                    file=example.path,
                    line=e.line,
                )
            )
    return out


def _gitignore_covers(patterns: list[str], name: str) -> bool:
    covered = False
    for raw in patterns:
        pat = raw.strip()
        if not pat or pat.startswith("#"):
            continue
        negate = pat.startswith("!")
        if negate:
            pat = pat[1:]
        pat = pat.lstrip("/").rstrip("/")
        if pat.startswith("**/"):
            pat = pat[3:]
        if fnmatch.fnmatch(name, pat):
            covered = not negate
    return covered


def check_gitignored(env_path: str | Path) -> list[Finding]:
    """Warn when a .gitignore sits next to the .env file but does not ignore it."""
    p = Path(env_path)
    gitignore = p.parent / ".gitignore"
    if not gitignore.is_file():
        return []
    patterns = gitignore.read_text(encoding="utf-8", errors="replace").splitlines()
    if _gitignore_covers(patterns, p.name):
        return []
    return [
        Finding(
            WARNING,
            "not-gitignored",
            f"{p.name} is not listed in {gitignore}; it could be committed by accident",
            file=str(p),
        )
    ]
