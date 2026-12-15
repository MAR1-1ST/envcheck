# envcheck

**Catch missing, empty and leaked environment variables before they break your deploy.**

Your app reads a dozen settings from `.env`. A teammate adds `STRIPE_WEBHOOK_SECRET`
to the code and to `.env.example`, and you pull. Everything looks fine until the app
crashes in production at 2 a.m. envcheck runs in about a second and tells you first:

```
$ envcheck
error    .env.example:4  STRIPE_WEBHOOK_SECRET is in .env.example but not set in .env  [missing-key]
error    .env:2  SECRET_KEY is set but empty in .env  [empty-value]
warning  .env:9  OLD_API_URL is in .env but missing from .env.example (add it so teammates know it exists)  [extra-key]

2 error(s), 1 warning(s)
```

- **No dependencies.** One small Python package, works on Linux, macOS and Windows.
- **Works for any language.** Node, Python, Ruby, Go, PHP, Docker Compose: if it uses `.env`, envcheck can check it.
- **Made for CI.** Clear exit codes, JSON output, and GitHub annotations that point at the exact line.

## Install

Requires Python 3.9 or newer.

```bash
pip install git+https://github.com/MAR1-1ST/envcheck@v0.1.0
```

or run it once without installing it permanently:

```bash
pipx run --spec git+https://github.com/MAR1-1ST/envcheck@v0.1.0 envcheck
```

## What it checks

| Code | Level | Meaning |
|---|---|---|
| `missing-key` | error | A key in `.env.example` is not set |
| `empty-value` | error | A key is set but empty (allow with `--allow-empty KEY`) |
| `secret-in-example` | error | `.env.example` contains what looks like a **real** credential: AWS, GitHub, Stripe live, Slack, OpenAI, Anthropic, Google keys, private keys, passwords inside URLs |
| `parse-error` | error | A line that is not `KEY=value`, a bad key name, an unclosed quote |
| `extra-key` | warning | A key is in `.env` but not documented in `.env.example` |
| `duplicate-key` | warning | The same key appears twice; the last one silently wins |
| `not-gitignored` | warning | A `.gitignore` sits next to `.env` but does not ignore it |

Placeholders such as `changeme`, `your-key-here`, `sk_test_...` or `${DB_PASSWORD}` are
recognised and never reported as secrets.

## Usage

```bash
envcheck                                # compare .env with .env.example
envcheck --env .env.local               # a different env file
envcheck --example config/env.template  # a different template
envcheck --from-environ                 # check real environment variables (CI, Docker, deploy scripts)
envcheck --example-only                 # only scan the template for leaked secrets
envcheck --allow-empty SENTRY_DSN       # this key may be blank
envcheck --strict                       # fail on warnings too
envcheck --ignore extra-key             # skip a check
envcheck --format json                  # machine-readable output
```

Exit codes: `0` all good (warnings allowed), `1` problems found, `2` missing file or bad arguments.

### Before your app starts

Fail fast in a container or deploy script instead of crashing later:

```bash
envcheck --from-environ --example .env.example && exec python app.py
```

### As a pre-commit hook

```yaml
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: envcheck
        name: envcheck
        entry: envcheck --example-only
        language: system
        pass_filenames: false
        files: \.env\.example$
```

### In GitHub Actions

Stop real secrets from being committed in the template on every pull request:

```yaml
- uses: actions/checkout@v4
- uses: MAR1-1ST/envcheck@v0.1.0
  with:
    mode: example-only
```

Or check that a deploy job has every variable it needs:

```yaml
- uses: MAR1-1ST/envcheck@v0.1.0
  with:
    mode: environ
    args: --allow-empty SENTRY_DSN
  env:
    DATABASE_URL: ${{ secrets.DATABASE_URL }}
    SECRET_KEY: ${{ secrets.SECRET_KEY }}
```

Problems show up as annotations on the right line of the pull request.

| Input | Default | Description |
|---|---|---|
| `mode` | `example-only` | `example-only`, `environ` or `file` |
| `example` | `.env.example` | Path to the template |
| `env` | `.env` | Path to the env file when `mode: file` |
| `strict` | `false` | Fail on warnings too |
| `args` | | Extra command-line arguments |

## The `.env` format

envcheck follows the format used by `python-dotenv`, `dotenv` for Node and Docker Compose:

```bash
# comments and blank lines are ignored
PLAIN=value
export WITH_EXPORT=value
SINGLE='kept exactly as written'
DOUBLE="supports \n escapes"
URL=https://example.com/#anchor   # a "#" after a space starts a comment
```

## Contributing

Bug reports and new secret patterns are very welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
