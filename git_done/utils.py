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


def format_relative_time(timestamp_str: str) -> str:
    """Format a git timestamp as a short relative time, e.g. '14:32' or 'yesterday'.
    Input format expected: '2025-04-21 14:32:05 -0400' or ISO format.
    """
    try:
        # Try git format: 2025-04-21 14:32:05 -0400
        if " " in timestamp_str and "-" in timestamp_str.split()[0]:
            dt = datetime.strptime(timestamp_str[:19], "%Y-%m-%d %H:%M:%S")
        else:
            dt = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
            dt = dt.replace(tzinfo=None)
    except Exception:
        return ""

    now = datetime.now()
    delta = now - dt
    if delta.days >= 2:
        return dt.strftime("%b %d")
    elif delta.days == 1:
        return "yesterday " + dt.strftime("%H:%M")
    elif delta.total_seconds() < 60:
        return "just now"
    elif delta.total_seconds() < 3600:
        return f"{int(delta.total_seconds() // 60)}m ago"
    else:
        return dt.strftime("%H:%M")
