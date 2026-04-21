import tempfile
from datetime import datetime
from pathlib import Path

from git_done.utils import write_file, get_week_start, format_duration, format_relative_time


def test_write_file():
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "subdir" / "out.md"
        write_file(p, "hello")
        assert p.read_text() == "hello"


def test_week_start_is_monday():
    since = get_week_start()
    dt = datetime.strptime(since, "%Y-%m-%d %H:%M:%S")
    assert dt.weekday() == 0  # Monday
    assert dt.hour == 0


def test_format_duration():
    assert format_duration(45) == "45s"
    assert format_duration(125) == "2m 5s"


def test_format_relative_time():
    now = datetime.now()
    today_str = now.strftime("%Y-%m-%d %H:%M:%S")
    assert "just now" in format_relative_time(today_str) or format_relative_time(today_str) == now.strftime("%H:%M")

    yesterday = now.replace(day=max(1, now.day - 1))
    yest_str = yesterday.strftime("%Y-%m-%d %H:%M:%S")
    out = format_relative_time(yest_str)
    assert "yesterday" in out or now.day == 1
