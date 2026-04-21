"""Utility helpers for git-done."""

import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path


def copy_to_clipboard(text: str) -> bool:
    """Copy text to system clipboard. Returns True on success."""
    platform_cmds = {
        "darwin": ["pbcopy"],
        "linux": ["xclip", "-selection", "clipboard"],
    }
    plat = sys.platform
    if plat not in platform_cmds:
        return False
    try:
        proc = subprocess.run(
            platform_cmds[plat],
            input=text,
            capture_output=True,
            text=True,
            timeout=3,
        )
        return proc.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def write_file(path: Path, text: str) -> None:
    """Write text to path, creating parent dirs if needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def get_week_start() -> str:
    """Return ISO timestamp for start of current week (Monday 00:00)."""
    now = datetime.now()
    days_since_monday = now.weekday()
    monday = now - timedelta(days=days_since_monday)
    monday = monday.replace(hour=0, minute=0, second=0, microsecond=0)
    return monday.strftime("%Y-%m-%d %H:%M:%S")


def format_duration(seconds: int) -> str:
    """Format seconds as Xm Ys or Ys."""
    m, s = divmod(seconds, 60)
    if m > 0:
        return f"{m}m {s}s"
    return f"{s}s"
