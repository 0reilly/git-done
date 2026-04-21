#!/usr/bin/env python3
"""
git-done: Generate standup summaries from recent git activity across repos.

Usage:
    git-done [options] [PATH]

Examples:
    git-done                    # scan current directory
    git-done ~/projects         # scan a specific directory
    git-done --since "2 days ago" --author "john@example.com"
"""

import argparse
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path


def run_git_command(repo_path, args):
    """Run a git command and return stdout, or None on failure."""
    try:
        result = subprocess.run(
            ["git", "-C", str(repo_path), *args],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode != 0:
            return None
        return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None


def get_current_user_email(repo_path):
    """Get the git user.email for a repo, falling back to global config."""
    email = run_git_command(repo_path, ["config", "user.email"])
    if email:
        return email
    # fallback to global
    try:
        result = subprocess.run(
            ["git", "config", "--global", "user.email"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    return None


def discover_repos(root_path, max_depth=5):
    """Find git repositories under root_path."""
    repos = []
    root = Path(root_path).resolve()
    if not root.exists():
        return repos

    # Check if root itself is a repo
    if (root / ".git").is_dir():
        repos.append(root)

    for dirpath, dirnames, _ in os.walk(root):
        depth = len(Path(dirpath).relative_to(root).parts)
        if depth >= max_depth:
            del dirnames[:]
            continue

        # Prune common non-repo directories to speed things up
        prune = {
            "node_modules", "vendor", ".venv", "venv", "__pycache__",
            ".tox", "dist", "build", ".git", ".idea", ".vscode", "target",
        }
        dirnames[:] = [d for d in dirnames if d not in prune]

        for d in dirnames:
            p = Path(dirpath) / d / ".git"
            if p.is_dir():
                repos.append(Path(dirpath) / d)

    # Deduplicate and sort
    seen = set()
    unique = []
    for r in repos:
        rp = r.resolve()
        if rp not in seen:
            seen.add(rp)
            unique.append(r)
    return sorted(unique)


def get_commits(repo_path, since, author_email=None):
    """Get commits since a time spec, optionally filtering by author."""
    args = [
        "log",
        f"--since={since}",
        "--format=%h|%s|%ci",
        "--no-merges",
        "--reverse",
    ]
    if author_email:
        args.append(f"--author={author_email}")

    stdout = run_git_command(repo_path, args)
    if not stdout:
        return []

    commits = []
    for line in stdout.splitlines():
        parts = line.split("|", 2)
        if len(parts) != 3:
            continue
        sha, subject, timestamp = parts
        commits.append({
            "sha": sha,
            "subject": subject,
            "timestamp": timestamp,
        })
    return commits


def get_branch(repo_path):
    """Get current branch name or short sha if detached."""
    branch = run_git_command(repo_path, ["rev-parse", "--abbrev-ref", "HEAD"])
    return branch or "unknown"


def get_repo_name(repo_path):
    """Return a clean repo name from path or remote origin."""
    remote = run_git_command(repo_path, ["remote", "get-url", "origin"])
    if remote:
        # Extract name from git@host:org/name.git or https://host/org/name.git
        remote = remote.rstrip("/")
        name = remote.split("/")[-1].replace(".git", "")
        if name:
            return name
    return repo_path.name or repo_path.resolve().name


def format_output(repos_data, since, markdown=False):
    """Render the summary."""
    lines = []
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    header = f"Standup Summary ({now_str}) — activity since {since}"

    if markdown:
        lines.append(f"# {header}\n")
    else:
        lines.append(header)
        lines.append("=" * len(header))
        lines.append("")

    total_commits = sum(len(v["commits"]) for v in repos_data.values())
    active_repos = [r for r, v in repos_data.items() if v["commits"]]

    if total_commits == 0:
        lines.append("No commits found. Either you took a well-deserved break, or try widening the time window with --since.")
        return "\n".join(lines)

    lines.append(f"Active repos: {len(active_repos)} | Total commits: {total_commits}\n")

    for repo_path in sorted(active_repos, key=lambda p: p.name.lower()):
        info = repos_data[repo_path]
        name = info["name"]
        branch = info["branch"]
        commits = info["commits"]

        if markdown:
            lines.append(f"## {name} (`{branch}`)")
        else:
            lines.append(f"• {name} [{branch}]")

        for c in commits:
            sha = c["sha"]
            subject = c["subject"]
            if markdown:
                lines.append(f"- `{sha}` {subject}")
            else:
                lines.append(f"    {sha}  {subject}")
        lines.append("")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Generate a standup summary from recent git commits across repos.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  git-done                          # scan current directory, last 24h
  git-done ~/projects --since "1 week ago"
  git-done --author "dev@example.com" --md
        """,
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Root directory to scan for git repos (default: current directory)",
    )
    parser.add_argument(
        "--since",
        default="24 hours ago",
        help="Git time spec for how far back to look (default: '24 hours ago')",
    )
    parser.add_argument(
        "--author",
        default=None,
        help="Filter by author email (default: your git user.email)",
    )
    parser.add_argument(
        "--depth",
        type=int,
        default=5,
        help="Max directory depth to scan (default: 5)",
    )
    parser.add_argument(
        "--md", "--markdown",
        action="store_true",
        dest="markdown",
        help="Output Markdown formatting",
    )
    parser.add_argument(
        "--all-authors",
        action="store_true",
        help="Include commits from all authors (no author filter)",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="git-done 0.1.0",
    )

    args = parser.parse_args()

    root = Path(args.path).expanduser().resolve()
    if not root.exists():
        print(f"Error: path not found: {root}", file=sys.stderr)
        sys.exit(1)

    repos = discover_repos(root, max_depth=args.depth)
    if not repos:
        print(f"No git repos found under {root}", file=sys.stderr)
        sys.exit(1)

    author = args.author
    if not author and not args.all_authors:
        # Try to infer from the first repo we find
        author = get_current_user_email(repos[0])

    repos_data = {}
    for repo in repos:
        name = get_repo_name(repo)
        branch = get_branch(repo)
        commits = get_commits(repo, args.since, author_email=author)
        repos_data[repo] = {
            "name": name,
            "branch": branch,
            "commits": commits,
        }

    output = format_output(repos_data, args.since, markdown=args.markdown)
    print(output)


if __name__ == "__main__":
    main()
