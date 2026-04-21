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


def test_json_output():
    repo = setup_repo_with_commit()
    result = subprocess.run(
        ["python3", "-m", "git_done.cli", str(repo), "--since", "1 week ago", "--json"],
        capture_output=True, text=True, cwd=str(repo),
    )
    assert result.returncode == 0
    assert "generated_at" in result.stdout
    assert "repos" in result.stdout
    assert repo.name in result.stdout


def test_exclude_pattern():
    repo = setup_repo_with_commit()
    result = subprocess.run(
        ["python3", "-m", "git_done.cli", str(repo.parent), "--since", "1 week ago", "--dry-run", "--exclude", repo.name],
        capture_output=True, text=True, cwd=str(repo),
    )
    assert result.returncode == 0
    assert repo.name not in result.stdout


def test_quiet_flag():
    repo = setup_repo_with_commit()
    result = subprocess.run(
        ["python3", "-m", "git_done.cli", str(repo), "--since", "1 week ago", "--quiet", "--output", str(repo.parent / "q.txt")],
        capture_output=True, text=True, cwd=str(repo),
    )
    assert result.returncode == 0
    assert "Saved to" not in result.stdout
    assert "Standup Summary" not in result.stdout


def test_init_creates_config():
    tmp = tempfile.mkdtemp()
    rc = Path(tmp) / ".git-donerc"
    assert not rc.exists()
    result = subprocess.run(
        ["python3", "-m", "git_done.cli", "--init"],
        capture_output=True, text=True, cwd=tmp,
    )
    assert result.returncode == 0
    assert rc.exists()
    text = rc.read_text()
    assert "author" in text


def test_parallel_scan_multiple_repos():
    """Parallel scanning should handle multiple repos without error."""
    import tempfile
    tmp = tempfile.mkdtemp()
    root = Path(tmp)
    for name in ("repo-a", "repo-b", "repo-c"):
        r = root / name
        r.mkdir()
        subprocess.run(["git", "init"], cwd=r, capture_output=True)
        subprocess.run(["git", "config", "user.email", "t@t.com"], cwd=r, capture_output=True)
        subprocess.run(["git", "config", "user.name", "T"], cwd=r, capture_output=True)
        (r / "f.txt").write_text(name)
        subprocess.run(["git", "add", "."], cwd=r, capture_output=True)
        subprocess.run(["git", "commit", "-m", f"init {name}"], cwd=r, capture_output=True)

    result = subprocess.run(
        ["python3", "-m", "git_done.cli", str(root), "--since", "1 week ago", "--dry-run"],
        capture_output=True, text=True, cwd=str(root),
    )
    assert result.returncode == 0
    assert "repo-a" in result.stdout
    assert "repo-b" in result.stdout
    assert "repo-c" in result.stdout


def test_group_by_author():
    """--group-by-author should produce author-grouped output."""
    repo = setup_repo_with_commit()
    result = subprocess.run(
        ["python3", "-m", "git_done.cli", str(repo), "--since", "1 week ago", "--group-by-author"],
        capture_output=True, text=True, cwd=str(repo),
    )
    assert result.returncode == 0
    assert "Team Standup" in result.stdout
    assert "t@t.com" in result.stdout
    assert "x" in result.stdout


def test_csv_output():
    repo = setup_repo_with_commit()
    result = subprocess.run(
        ["python3", "-m", "git_done.cli", str(repo), "--since", "1 week ago", "--format", "csv"],
        capture_output=True, text=True, cwd=str(repo),
    )
    assert result.returncode == 0
    assert "repo,branch,sha,subject,author,timestamp" in result.stdout
    assert repo.name in result.stdout


def test_jira_output():
    repo = setup_repo_with_commit()
    result = subprocess.run(
        ["python3", "-m", "git_done.cli", str(repo), "--since", "1 week ago", "--format", "jira"],
        capture_output=True, text=True, cwd=str(repo),
    )
    assert result.returncode == 0
    assert "h2. Standup Summary" in result.stdout
    assert "h3." in result.stdout
    assert repo.name in result.stdout


def test_format_flag_with_markdown():
    repo = setup_repo_with_commit()
    result = subprocess.run(
        ["python3", "-m", "git_done.cli", str(repo), "--since", "1 week ago", "--format", "markdown"],
        capture_output=True, text=True, cwd=str(repo),
    )
    assert result.returncode == 0
    assert "# Standup Summary" in result.stdout


def test_format_compact_default():
    repo = setup_repo_with_commit()
    result = subprocess.run(
        ["python3", "-m", "git_done.cli", str(repo), "--since", "1 week ago", "--format", "compact"],
        capture_output=True, text=True, cwd=str(repo),
    )
    assert result.returncode == 0
    assert "Standup Summary" in result.stdout
    assert "# Standup Summary" not in result.stdout


def test_limit_flag():
    """--limit should cap total commits shown."""
    import tempfile
    tmp = tempfile.mkdtemp()
    root = Path(tmp)
    for name in ("repo-a", "repo-b"):
        r = root / name
        r.mkdir()
        subprocess.run(["git", "init"], cwd=r, capture_output=True)
        subprocess.run(["git", "config", "user.email", "t@t.com"], cwd=r, capture_output=True)
        subprocess.run(["git", "config", "user.name", "T"], cwd=r, capture_output=True)
        (r / "f.txt").write_text(name)
        subprocess.run(["git", "add", "."], cwd=r, capture_output=True)
        subprocess.run(["git", "commit", "-m", f"init {name}"], cwd=r, capture_output=True)
        (r / "f2.txt").write_text(name + "2")
        subprocess.run(["git", "add", "."], cwd=r, capture_output=True)
        subprocess.run(["git", "commit", "-m", f"second {name}"], cwd=r, capture_output=True)

    result = subprocess.run(
        ["python3", "-m", "git_done.cli", str(root), "--since", "1 week ago", "--limit", "2"],
        capture_output=True, text=True, cwd=str(root),
    )
    assert result.returncode == 0
    assert "Total commits: 2" in result.stdout or "Total commits: 2" in result.stdout


def test_grep_filter():
    """--grep should filter commits by message."""
    repo = setup_repo_with_commit()
    result = subprocess.run(
        ["python3", "-m", "git_done.cli", str(repo), "--since", "1 week ago", "--grep", "nonexistent"],
        capture_output=True, text=True, cwd=str(repo),
    )
    assert result.returncode == 0
    assert "Total commits: 0" in result.stdout or "No commits found" in result.stdout


def test_until_filter():
    """--until should limit commits to before a time."""
    repo = setup_repo_with_commit()
    result = subprocess.run(
        ["python3", "-m", "git_done.cli", str(repo), "--since", "1 week ago", "--until", "1 year ago"],
        capture_output=True, text=True, cwd=str(repo),
    )
    assert result.returncode == 0
    assert "Total commits: 0" in result.stdout or "No commits found" in result.stdout
