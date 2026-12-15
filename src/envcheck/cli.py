"""Command-line entry point: `envcheck`."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from .checks import (
    ERROR,
    WARNING,
    Finding,
    check_against_example,
    check_duplicates,
    check_example_secrets,
    check_gitignored,
    check_parse,
)
from .parser import parse_file

EXIT_OK, EXIT_PROBLEMS, EXIT_USAGE = 0, 1, 2

CODES = ("parse-error", "duplicate-key", "missing-key", "empty-value", "extra-key",
         "secret-in-example", "not-gitignored")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="envcheck",
        description="Check a .env file against .env.example before it breaks your deploy.",
        epilog="Exit codes: 0 = OK, 1 = problems found, 2 = bad usage or missing file.",
    )
    p.add_argument("--env", default=".env", help="the real env file (default: .env)")
    p.add_argument("--example", default=".env.example", help="the template (default: .env.example)")
    p.add_argument(
        "--from-environ",
        action="store_true",
        help="check the current process environment instead of a .env file (for CI and deploys)",
    )
    p.add_argument(
        "--example-only",
        action="store_true",
        help="only check the template itself (secrets, syntax); no .env needed",
    )
    p.add_argument("--strict", action="store_true", help="fail on warnings too")
    p.add_argument(
        "--allow-empty", metavar="KEY", nargs="+", default=[], help="keys that may be empty"
    )
    p.add_argument(
        "--ignore", metavar="CODE", nargs="+", default=[], choices=CODES,
        help="skip these finding codes: " + ", ".join(CODES),
    )
    p.add_argument(
        "--format", choices=("text", "json", "github"), default="text",
        help="output format; 'github' prints workflow annotations (default: text)",
    )
    p.add_argument("--no-color", action="store_true", help="disable colored output")
    p.add_argument("--version", action="version", version=f"envcheck {__version__}")
    return p


def run_checks(args: argparse.Namespace) -> list[Finding]:
    example = parse_file(args.example)
    findings = check_parse(example) + check_duplicates(example) + check_example_secrets(example)

    if args.example_only:
        pass
    elif args.from_environ:
        findings += check_against_example(
            dict(os.environ), example, source="the environment", allow_empty=args.allow_empty
        )
    else:
        env = parse_file(args.env)
        findings += check_parse(env) + check_duplicates(env)
        findings += check_against_example(
            env.as_dict(),
            example,
            source=env.path,
            allow_empty=args.allow_empty,
            actual_lines={e.key: e.line for e in env.entries},
        )
        findings += check_gitignored(args.env)

    ignored = set(args.ignore)
    return [f for f in findings if f.code not in ignored]


def _use_color(args: argparse.Namespace) -> bool:
    return not args.no_color and "NO_COLOR" not in os.environ and sys.stdout.isatty()


def render_text(findings: list[Finding], color: bool) -> str:
    def paint(s: str, code: str) -> str:
        return f"\033[{code}m{s}\033[0m" if color else s

    if not findings:
        return paint("OK  envcheck: everything looks good", "32")
    lines = []
    for f in findings:
        tag = paint("error  ", "31;1") if f.level == ERROR else paint("warning", "33;1")
        where = ""
        if f.file:
            where = f.file + (f":{f.line}" if f.line else "")
            where = paint(where, "2") + "  "
        lines.append(f"{tag}  {where}{f.message}  {paint('[' + f.code + ']', '2')}")
    errors = sum(f.level == ERROR for f in findings)
    warnings = len(findings) - errors
    lines.append("")
    lines.append(f"{errors} error(s), {warnings} warning(s)")
    return "\n".join(lines)


def render_github(findings: list[Finding]) -> str:
    def esc(s: str) -> str:
        return s.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")

    out = []
    for f in findings:
        props = []
        if f.file:
            props.append(f"file={f.file}")
        if f.line:
            props.append(f"line={f.line}")
        props.append(f"title=envcheck {f.code}")
        out.append(f"::{f.level} {','.join(props)}::{esc(f.message)}")
    if not findings:
        out.append("envcheck: everything looks good")
    return "\n".join(out)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.from_environ and args.example_only:
        parser.error("--from-environ and --example-only cannot be used together")

    if not Path(args.example).is_file():
        print(f"envcheck: template not found: {args.example}", file=sys.stderr)
        return EXIT_USAGE
    if not (args.from_environ or args.example_only) and not Path(args.env).is_file():
        print(
            f"envcheck: {args.env} not found. Create it from the template, e.g.\n"
            f"    cp {args.example} {args.env}\n"
            "or use --from-environ to check the process environment instead.",
            file=sys.stderr,
        )
        return EXIT_USAGE

    findings = run_checks(args)

    if args.format == "json":
        print(json.dumps({"findings": [f.to_dict() for f in findings]}, indent=2))
    elif args.format == "github":
        print(render_github(findings))
    else:
        print(render_text(findings, _use_color(args)))

    failing = {ERROR, WARNING} if args.strict else {ERROR}
    return EXIT_PROBLEMS if any(f.level in failing for f in findings) else EXIT_OK


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
