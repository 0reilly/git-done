import subprocess
import tempfile
from pathlib import Path


def setup_repo_with_commit():
    tmp = tempfile.mkdtemp()
    repo = Path(tmp)
    subprocess.run(["git", "init"], cwd=repo, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@t.com"], cwd=repo, capture_output=True)
    subprocess.run(["git", "config", "user.name", "T"], cwd=repo, capture_output=True)
    (repo / "a.txt").write_text("hi")
    subprocess.run(["git", "add", "."], cwd=repo, capture_output=True)
    subprocess.run(["git", "commit", "-m", "x"], cwd=repo, capture_output=True)
    return repo


def test_dry_run():
    repo = setup_repo_with_commit()
    result = subprocess.run(
        ["python3", "-m", "git_done.cli", str(repo), "--dry-run", "--since", "1 week ago"],
        capture_output=True, text=True, cwd=str(repo),
    )
    assert result.returncode == 0
    assert "Would scan" in result.stdout
    assert repo.name in result.stdout


def test_output_file():
    repo = setup_repo_with_commit()
    out = repo.parent / "out.md"
    result = subprocess.run(
        ["python3", "-m", "git_done.cli", str(repo), "--since", "1 week ago", "--output", str(out)],
        capture_output=True, text=True, cwd=str(repo),
    )
    assert result.returncode == 0
    assert out.exists()
    assert "Standup Summary" in out.read_text()
