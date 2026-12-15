# Contributing

Thanks for helping. Bug reports, new secret patterns and docs fixes are all welcome.

## Setup

```bash
git clone https://github.com/YOUR_USERNAME/envcheck.git
cd envcheck
python -m pip install -e ".[dev]"
python -m pytest
```

## Guidelines

- envcheck has **no runtime dependencies**. Please keep it that way.
- Every new check or secret pattern needs a test, including a test that a
  common placeholder value is *not* flagged. False alarms get tools switched off.
- Keep finding codes (`missing-key`, `empty-value`, ...) stable: people use them in `--ignore`.
- Add a line to `CHANGELOG.md` under the unreleased version.

## Reporting a leaked-secret pattern we miss

Open an issue with the token *format* (prefix, length, character set) and a link to the
provider's docs. Never paste a real token.
