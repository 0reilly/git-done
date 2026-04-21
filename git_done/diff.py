"""Diff statistics for commits — the killer feature."""

import subprocess
from typing import Optional


def run_git(repo, args):
    """Run git command in repo, return stdout or None."""
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True, text=True, timeout=10,
        )
        if result.returncode != 0:
            return None
        return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None


def get_commit_diffstat(repo, sha):
    """Return (files_changed, insertions, deletions) for a commit."""
    stdout = run_git(repo, ["show", "--stat", "--format=", sha])
    if not stdout:
        return 0, 0, 0
    
    files = insertions = deletions = 0
    for line in stdout.splitlines():
        line = line.strip()
        if "|" in line and ("+" in line or "-" in line):
            files += 1
            # Parse "file.py | 10 +++"
            if "insertion" in line or "deletion" in line:
                # Last summary line: "5 files changed, 10 insertions(+), 3 deletions(-)"
                parts = line.split(",")
                for p in parts:
                    p = p.strip()
                    if "insertion" in p:
                        insertions = int(p.split()[0])
                    elif "deletion" in p:
                        deletions = int(p.split()[0])
                continue
            # Inline per-file stats: "file.py | 5 +++--"
            parts = line.split("|")
            if len(parts) == 2:
                stat = parts[1].strip()
                plus = stat.count("+")
                minus = stat.count("-")
                insertions += plus
                deletions += minus
    
    return files, insertions, deletions


def get_commit_files(repo, sha):
    """Return list of files changed in a commit."""
    stdout = run_git(repo, ["diff-tree", "--no-commit-id", "--name-only", "-r", sha])
    if not stdout:
        return []
    return [f for f in stdout.splitlines() if f.strip()]


def get_repo_summary(repo, since, author_email=None):
    """Get aggregated diff stats for all commits in a repo since a time."""
    args = ["log", f"--since={since}", "--format=%H", "--no-merges", "--reverse"]
    if author_email:
        args.append(f"--author={author_email}")
    
    stdout = run_git(repo, args)
    if not stdout:
        return None
    
    shas = stdout.splitlines()
    if not shas:
        return None
    
    total_files = set()
    total_ins = total_del = 0
    commit_count = len(shas)
    
    for sha in shas:
        files, ins, dels = get_commit_diffstat(repo, sha)
        total_files.update(get_commit_files(repo, sha))
        total_ins += ins
        total_del += dels
    
    return {
        "commits": commit_count,
        "files": len(total_files),
        "insertions": total_ins,
        "deletions": total_del,
    }
