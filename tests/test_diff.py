import subprocess
import tempfile
from pathlib import Path

from git_done.diff import get_commit_diffstat, get_repo_summary


def setup_fake_repo():
    """Create a temp repo with a known commit."""
    tmp = tempfile.mkdtemp()
    repo = Path(tmp)
    subprocess.run(["git", "init"], cwd=repo, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@test.com"], cwd=repo, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, capture_output=True)
    (repo / "hello.py").write_text("print('hello')\n")
    subprocess.run(["git", "add", "."], cwd=repo, capture_output=True)
    subprocess.run(["git", "commit", "-m", "initial"], cwd=repo, capture_output=True)
    return repo


def test_diffstat():
    repo = setup_fake_repo()
    sha = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo, capture_output=True, text=True,
    ).stdout.strip()

    files, ins, dels = get_commit_diffstat(repo, sha)
    assert files >= 1
    assert ins >= 1


def test_repo_summary():
    repo = setup_fake_repo()
    summary = get_repo_summary(repo, "1 week ago")
    assert summary is not None
    assert summary["commits"] == 1
    assert summary["insertions"] >= 1
