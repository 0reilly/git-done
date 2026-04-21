import tempfile
from datetime import datetime
from pathlib import Path

from git_done.utils import write_file, get_week_start, format_duration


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
