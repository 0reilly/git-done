"""Configuration and defaults for git-done."""

import json
import os
from pathlib import Path

DEFAULT_CONFIG = {
    "author": None,           # auto-detect from git config
    "since": "24 hours ago",
    "depth": 5,
    "markdown": False,
    "all_authors": False,
    "ignore_patterns": [
        "node_modules", "vendor", ".venv", "venv", "__pycache__",
        ".tox", "dist", "build", ".git", ".idea", ".vscode", "target",
        ".next", ".nuxt", "coverage", ".pytest_cache"
    ],
    "exclude_repos": [],      # repo names to skip
    "format": "compact",      # compact, detailed, markdown
    "max_commits_per_repo": 20,
    "show_stats": True,       # show lines changed
}


def find_config():
    """Find .git-donerc in cwd or home."""
    cwd = Path.cwd() / ".git-donerc"
    if cwd.exists():
        return cwd
    home = Path.home() / ".git-donerc"
    if home.exists():
        return home
    return None


def load_config():
    """Merge defaults with config file and env vars."""
    config = dict(DEFAULT_CONFIG)
    
    path = find_config()
    if path:
        try:
            with open(path) as f:
                user = json.load(f)
                config.update(user)
        except Exception:
            pass
    
    # Env overrides
    if os.environ.get("GIT_DONE_AUTHOR"):
        config["author"] = os.environ["GIT_DONE_AUTHOR"]
    if os.environ.get("GIT_DONE_SINCE"):
        config["since"] = os.environ["GIT_DONE_SINCE"]
    
    return config
