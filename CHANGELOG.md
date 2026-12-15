# Changelog

## 0.1.0 (2026-12-15)

First release.

- Compare `.env` with `.env.example`: missing keys, empty values, extra keys, duplicate keys.
- `--from-environ` checks the real process environment, for CI jobs and deploy scripts.
- `--example-only` scans the template for real credentials that were committed by mistake.
- Warns when `.env` is not covered by the `.gitignore` next to it.
- Text, JSON and GitHub-annotation output; exit codes 0 / 1 / 2.
- GitHub Action.
