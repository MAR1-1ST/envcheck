import json

import pytest

from envcheck.cli import main


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env.example").write_text("DATABASE_URL=\nSECRET_KEY=\nDEBUG=false\n")
    (tmp_path / ".gitignore").write_text(".env\n")
    return tmp_path


def test_ok(project, capsys):
    (project / ".env").write_text("DATABASE_URL=postgres://x\nSECRET_KEY=abc\nDEBUG=true\n")
    assert main([]) == 0
    assert "everything looks good" in capsys.readouterr().out


def test_missing_key_fails(project, capsys):
    (project / ".env").write_text("DATABASE_URL=postgres://x\nDEBUG=true\n")
    assert main(["--no-color"]) == 1
    out = capsys.readouterr().out
    assert "SECRET_KEY" in out and "[missing-key]" in out


def test_warning_only_passes_unless_strict(project):
    (project / ".env").write_text("DATABASE_URL=a\nSECRET_KEY=b\nDEBUG=c\nNEW_THING=1\n")
    assert main([]) == 0
    assert main(["--strict"]) == 1


def test_ignore(project):
    (project / ".env").write_text("DATABASE_URL=a\nDEBUG=c\n")
    assert main(["--ignore", "missing-key"]) == 0


def test_json_output(project, capsys):
    (project / ".env").write_text("DATABASE_URL=\nSECRET_KEY=b\nDEBUG=c\n")
    assert main(["--format", "json"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["findings"][0]["code"] == "empty-value"
    assert data["findings"][0]["line"] == 1


def test_github_output(project, capsys):
    (project / ".env").write_text("DEBUG=c\n")
    main(["--format", "github"])
    out = capsys.readouterr().out
    assert out.startswith("::error file=.env.example,line=1,title=envcheck missing-key::")


def test_from_environ(project, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "a")
    monkeypatch.setenv("SECRET_KEY", "b")
    monkeypatch.setenv("DEBUG", "1")
    assert main(["--from-environ"]) == 0
    monkeypatch.delenv("SECRET_KEY")
    assert main(["--from-environ"]) == 1


def test_example_only_catches_leak(project):
    (project / ".env.example").write_text("TOKEN=ghp_" + "Q" * 36 + "\n")
    assert main(["--example-only"]) == 1


def test_missing_env_file_is_usage_error(project, capsys):
    assert main([]) == 2
    assert "cp .env.example .env" in capsys.readouterr().err


def test_missing_example_is_usage_error(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main([]) == 2


def test_output_is_ascii_safe(project, capsys):
    # Windows consoles often use cp1252; non-ASCII symbols crashed print() there.
    (project / ".env").write_text("DATABASE_URL=a\nSECRET_KEY=b\nDEBUG=c\n")
    main([])
    capsys.readouterr().out.encode("ascii")
