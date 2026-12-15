from envcheck.checks import (
    check_against_example,
    check_duplicates,
    check_example_secrets,
    check_gitignored,
)
from envcheck.parser import parse_text
from envcheck.secrets import find_secret


def codes(findings):
    return sorted(f.code for f in findings)


def test_missing_empty_extra():
    example = parse_text("A=\nB=\nC=\n", ".env.example")
    env = parse_text("A=1\nB=\nD=4\n", ".env")
    found = check_against_example(
        env.as_dict(), example, source=".env", actual_lines={e.key: e.line for e in env.entries}
    )
    assert codes(found) == ["empty-value", "extra-key", "missing-key"]
    missing = next(f for f in found if f.code == "missing-key")
    assert missing.key == "C" and missing.line == 3


def test_allow_empty():
    example = parse_text("A=\n", ".env.example")
    found = check_against_example({"A": ""}, example, source=".env", allow_empty=["A"])
    assert found == []


def test_environ_mode_ignores_extras():
    example = parse_text("A=\n", ".env.example")
    found = check_against_example({"A": "1", "PATH": "/bin"}, example, source="the environment")
    assert found == []


def test_duplicates():
    found = check_duplicates(parse_text("A=1\nA=2\n", ".env"))
    assert codes(found) == ["duplicate-key"]
    assert found[0].line == 2


def test_secret_detection():
    assert find_secret("AKIA" + "ABCDEFGHIJKLMNOP") == "AWS access key ID"
    assert find_secret("ghp_" + "a" * 36) == "GitHub token"
    assert find_secret("sk-ant-" + "b" * 40) == "Anthropic API key"
    assert find_secret("postgres://admin:hunter22@db:5432/app") == "Password in URL"
    assert find_secret("-----BEGIN RSA PRIVATE KEY-----") == "Private key"


def test_placeholders_are_not_secrets():
    for value in ["", "changeme", "sk-your-key-here", "postgres://user:password@localhost/db",
                  "postgres://user:${DB_PASS}@db/app", "AKIAEXAMPLEEXAMPLE12", "https://example.com"]:
        assert find_secret(value) is None, value


def test_secret_in_example_reports_line():
    example = parse_text("SAFE=changeme\nLEAK=ghp_" + "Z" * 36 + "\n", ".env.example")
    found = check_example_secrets(example)
    assert codes(found) == ["secret-in-example"]
    assert found[0].line == 2


def test_gitignore(tmp_path):
    env = tmp_path / ".env"
    env.write_text("A=1\n")
    assert check_gitignored(env) == []  # no .gitignore: nothing to say
    (tmp_path / ".gitignore").write_text("node_modules/\n")
    assert codes(check_gitignored(env)) == ["not-gitignored"]
    (tmp_path / ".gitignore").write_text("*.log\n.env*\n!.env.example\n")
    assert check_gitignored(env) == []
    (tmp_path / ".gitignore").write_text(".env\n!.env\n")
    assert codes(check_gitignored(env)) == ["not-gitignored"]
