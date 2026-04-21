import json
import os
import tempfile
from pathlib import Path

from git_done.config import load_config, DEFAULT_CONFIG


def test_default_config():
    """Default config without any files."""
    config = load_config()
    assert config["depth"] == 5
    assert config["markdown"] is False
    assert config["show_stats"] is True


def test_config_file_override(monkeypatch):
    """.git-donerc in cwd overrides defaults."""
    with tempfile.TemporaryDirectory() as tmp:
        cwd = Path(tmp)
        monkeypatch.chdir(cwd)
        rc = cwd / ".git-donerc"
        rc.write_text(json.dumps({"depth": 3, "show_stats": False}))
        config = load_config()
        assert config["depth"] == 3
        assert config["show_stats"] is False
        # Unchanged keys still default
        assert config["markdown"] is False


def test_env_override(monkeypatch):
    """Env vars override config file."""
    monkeypatch.setenv("GIT_DONE_AUTHOR", "test@example.com")
    monkeypatch.setenv("GIT_DONE_SINCE", "1 week ago")
    config = load_config()
    assert config["author"] == "test@example.com"
    assert config["since"] == "1 week ago"
