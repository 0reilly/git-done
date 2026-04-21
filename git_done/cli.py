#!/usr/bin/env python3
"""
git-done: Generate standup summaries from recent git activity.

Usage:
    git-done [options] [PATH]

Examples:
    git-done                    # last 24h, current dir, auto-detect author
    git-done --today            # since 9am today (or since last workday if weekend)
    git-done ~/projects --md    # markdown output for Slack/Notion
    git-done --stats            # include diff stats (files, lines changed)
"""

import argparse
import json
import concurrent.futures
import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

from git_done.config import load_config, DEFAULT_CONFIG
from git_done.diff import get_repo_summary
from git_done.utils import copy_to_clipboard, write_file, get_week_start, format_relative_time


def run_git(repo_path, args):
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
    email = run_git(repo_path, ["config", "user.email"])
    if email:
        return email
    try:
        result = subprocess.run(
            ["git", "config", "--global", "user.email"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    return None


def discover_repos(root_path, max_depth=5, ignore_patterns=None):
    """Find git repositories under root_path."""
    repos = []
    root = Path(root_path).resolve()
    if not root.exists():
        return repos

    if ignore_patterns is None:
        ignore_patterns = []

    if (root / ".git").is_dir():
        repos.append(root)

    for dirpath, dirnames, _ in os.walk(root):
        depth = len(Path(dirpath).relative_to(root).parts)
        if depth >= max_depth:
            del dirnames[:]
            continue

        dirnames[:] = [d for d in dirnames if d not in ignore_patterns]

        for d in dirnames:
            p = Path(dirpath) / d / ".git"
            if p.is_dir():
                repos.append(Path(dirpath) / d)

    seen = set()
    unique = []
    for r in repos:
        rp = r.resolve()
        if rp not in seen:
            seen.add(rp)
            unique.append(r)
    return sorted(unique, key=lambda p: p.name.lower())


def get_commits(repo_path, since, author_email=None, max_commits=20, include_author=False, until=None, grep=None):
    """Get commits since a time spec, optionally filtering by author, until, or message grep."""
    fmt = "%h|%s|%ci"
    if include_author:
        fmt = "%h|%s|%ci|%ae"
    args = [
        "log",
        f"--since={since}",
        f"--format={fmt}",
        "--no-merges",
        "--reverse",
    ]
    if author_email:
        args.append(f"--author={author_email}")
    if until:
        args.append(f"--until={until}")
    if grep:
        args.append(f"--grep={grep}")

    stdout = run_git(repo_path, args)
    if not stdout:
        return []

    commits = []
    for line in stdout.splitlines()[:max_commits]:
        parts = line.split("|", 3)
        if len(parts) < 3:
            continue
        commit = {"sha": parts[0], "subject": parts[1], "timestamp": parts[2]}
        if include_author and len(parts) >= 4:
            commit["author"] = parts[3]
        commits.append(commit)
    return commits


def get_branch(repo_path):
    branch = run_git(repo_path, ["rev-parse", "--abbrev-ref", "HEAD"])
    return branch or "unknown"


def has_uncommitted_changes(repo_path):
    """Return True if the repo has uncommitted changes (staged or unstaged)."""
    status = run_git(repo_path, ["status", "--porcelain"])
    return bool(status and status.strip())


def get_repo_name(repo_path):
    remote = run_git(repo_path, ["remote", "get-url", "origin"])
    if remote:
        name = remote.rstrip("/").split("/")[-1].replace(".git", "")
        if name:
            return name
    return repo_path.name or repo_path.resolve().name


def get_default_since_today():
    """Return 'since' string for today: 9am today, or end of last workday if weekend/holiday."""
    now = datetime.now()
    weekday = now.weekday()  # 0=Mon, 6=Sun

    if weekday in (5, 6):  # Sat/Sun -> since Friday 9am
        days_back = weekday - 4
        since_dt = now - timedelta(days=days_back)
        since_dt = since_dt.replace(hour=9, minute=0, second=0, microsecond=0)
    elif weekday == 0 and now.hour < 9:  # Monday before 9am -> since Friday
        since_dt = (now - timedelta(days=3)).replace(hour=9, minute=0)
    elif now.hour < 9:
        since_dt = (now - timedelta(days=1)).replace(hour=9, minute=0)
    else:
        since_dt = now.replace(hour=9, minute=0, second=0, microsecond=0)

    return since_dt.strftime("%Y-%m-%d %H:%M:%S")


def format_compact(repos_data, since):
    """Terminal-friendly compact output."""
    lines = []
    now_str = datetime.now().strftime("%a %b %d, %H:%M")
    lines.append(f"Standup Summary  •  {now_str}  •  since {since}")
    lines.append("")

    total_commits = sum(len(v["commits"]) for v in repos_data.values())
    active = {r: v for r, v in repos_data.items() if v["commits"]}

    if total_commits == 0:
        lines.append("No commits found. Take a break, or widen the window with --since.")
        return "\n".join(lines)

    lines.append(f"Active repos: {len(active)}  |  Total commits: {total_commits}\n")

    for repo_path, info in active.items():
        name = info["name"]
        branch = info["branch"]
        commits = info["commits"]
        stats = info.get("stats")

        if stats:
            lines.append(
                f"• {name} [{branch}]  —  "
                f"{stats['commits']} commits, "
                f"{stats['files']} files, "
                f"+{stats['insertions']}/-{stats['deletions']}"
            )
        else:
            lines.append(f"• {name} [{branch}]  —  {len(commits)} commits")

        for c in commits:
            rel = format_relative_time(c.get("timestamp", ""))
            suffix = f"  ({rel})" if rel else ""
            lines.append(f"    {c['sha']}  {c['subject']}{suffix}")
        lines.append("")

    dirty = [v for v in repos_data.values() if not v["commits"] and v.get("dirty")]
    if dirty:
        lines.append("Uncommitted changes:")
        for info in dirty:
            lines.append(f"  • {info['name']} [{info['branch']}]  —  working tree dirty")
        lines.append("")

    return "\n".join(lines)


def format_markdown(repos_data, since):
    """Markdown output for Slack/Notion."""
    lines = []
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines.append(f"# Standup Summary ({now_str})\n")
    lines.append(f"*Activity since {since}*\n")

    total_commits = sum(len(v["commits"]) for v in repos_data.values())
    active = {r: v for r, v in repos_data.items() if v["commits"]}

    if total_commits == 0:
        lines.append("No commits found. Either you took a well-deserved break, or try widening the time window with `--since`.\n")
        return "\n".join(lines)

    lines.append(f"**Active repos:** {len(active)}  |  **Total commits:** {total_commits}\n")

    for repo_path, info in active.items():
        name = info["name"]
        branch = info["branch"]
        commits = info["commits"]
        stats = info.get("stats")

        stat_line = ""
        if stats:
            stat_line = f" — {stats['commits']} commits, {stats['files']} files (+{stats['insertions']}/-{stats['deletions']})"

        lines.append(f"## {name} (`{branch}`){stat_line}")
        for c in commits:
            rel = format_relative_time(c.get("timestamp", ""))
            suffix = f" — {rel}" if rel else ""
            lines.append(f"- `{c['sha']}` {c['subject']}{suffix}")
        lines.append("")

    dirty = [v for v in repos_data.values() if not v["commits"] and v.get("dirty")]
    if dirty:
        lines.append("### Repos with uncommitted changes\n")
        for info in dirty:
            lines.append(f"- **{info['name']}** (`{info['branch']}`)")
        lines.append("")

    return "\n".join(lines)


def _limit_commits_globally(repos_data, limit):
    """Trim repos_data to the most recent `limit` commits across all repos."""
    if not limit:
        return repos_data
    all_commits = []
    for repo_path, info in repos_data.items():
        for c in info["commits"]:
            all_commits.append((c.get("timestamp", ""), repo_path, c))
    all_commits.sort(key=lambda x: x[0], reverse=True)
    kept = set()
    for _, repo_path, c in all_commits[:limit]:
        kept.add((id(repo_path), c["sha"]))
    for repo_path, info in repos_data.items():
        info["commits"] = [
            c for c in info["commits"]
            if (id(repo_path), c["sha"]) in kept
        ]
    return repos_data


def _collect_by_author(repos_data):
    """Group commits across repos by author email."""
    from collections import defaultdict
    authors = defaultdict(list)
    for repo_path, info in repos_data.items():
        for c in info["commits"]:
            authors[c.get("author", "unknown")].append({
                "sha": c["sha"],
                "subject": c["subject"],
                "timestamp": c.get("timestamp", ""),
                "repo": info["name"],
                "branch": info["branch"],
            })
    return authors


def format_compact_by_author(repos_data, since):
    """Terminal-friendly output grouped by author."""
    lines = []
    now_str = datetime.now().strftime("%a %b %d, %H:%M")
    lines.append(f"Team Standup  •  {now_str}  •  since {since}")
    lines.append("")

    authors = _collect_by_author(repos_data)
    if not authors:
        lines.append("No commits found. Widening the window with --since.")
        return "\n".join(lines)

    total_commits = sum(len(v) for v in authors.values())
    lines.append(f"Active authors: {len(authors)}  |  Total commits: {total_commits}\n")

    for author, commits in sorted(authors.items(), key=lambda x: -len(x[1])):
        name = author.split("@")[0] if "@" in author else author
        lines.append(f"• {name} ({author})  —  {len(commits)} commits")
        for c in commits:
            rel = format_relative_time(c.get("timestamp", ""))
            suffix = f"  ({rel})" if rel else ""
            lines.append(f"    {c['sha']}  {c['subject']}  [{c['repo']}/{c['branch']}]{suffix}")
        lines.append("")

    return "\n".join(lines)


def format_markdown_by_author(repos_data, since):
    """Markdown output grouped by author."""
    lines = []
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines.append(f"# Team Standup ({now_str})\n")
    lines.append(f"*Activity since {since}*\n")

    authors = _collect_by_author(repos_data)
    if not authors:
        lines.append("No commits found. Either everyone took a break, or try widening the time window with `--since`.\n")
        return "\n".join(lines)

    total_commits = sum(len(v) for v in authors.values())
    lines.append(f"**Active authors:** {len(authors)}  |  **Total commits:** {total_commits}\n")

    for author, commits in sorted(authors.items(), key=lambda x: -len(x[1])):
        name = author.split("@")[0] if "@" in author else author
        lines.append(f"## {name} ({author}) — {len(commits)} commits")
        for c in commits:
            rel = format_relative_time(c.get("timestamp", ""))
            suffix = f" — {rel}" if rel else ""
            lines.append(f"- `{c['sha']}` {c['subject']} (`{c['repo']}/{c['branch']}`){suffix}")
        lines.append("")

    return "\n".join(lines)


def format_json(repos_data, since):
    """JSON output for programmatic consumption."""
    active = {r: v for r, v in repos_data.items() if v["commits"]}
    result = {
        "generated_at": datetime.now().isoformat(),
        "since": since,
        "active_repos": len(active),
        "total_commits": sum(len(v["commits"]) for v in repos_data.values()),
        "repos": [],
    }
    for repo_path, info in active.items():
        repo_obj = {
            "name": info["name"],
            "branch": info["branch"],
            "path": str(repo_path),
            "commits": info["commits"],
        }
        if info.get("stats"):
            repo_obj["stats"] = info["stats"]
        result["repos"].append(repo_obj)
    return json.dumps(result, indent=2)


def format_csv(repos_data, since):
    """CSV output for spreadsheets or dashboards."""
    lines = ["repo,branch,sha,subject,author,timestamp"]
    for repo_path, info in repos_data.items():
        for c in info["commits"]:
            author = c.get("author", "")
            ts = c.get("timestamp", "").replace(",", "")
            subject = c["subject"].replace(",", " ")
            lines.append(f'{info["name"]},{info["branch"]},{c["sha"]},"{subject}",{author},{ts}')
    return "\n".join(lines)


def format_jira(repos_data, since):
    """Jira/Confluence wiki markup output."""
    lines = []
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines.append(f"h2. Standup Summary ({now_str})")
    lines.append("")
    lines.append(f"*Activity since {since}*")
    lines.append("")

    active = {r: v for r, v in repos_data.items() if v["commits"]}
    total_commits = sum(len(v["commits"]) for v in repos_data.values())

    if total_commits == 0:
        lines.append("No commits found.")
        return "\n".join(lines)

    lines.append(f"*Active repos:* {len(active)} | *Total commits:* {total_commits}")
    lines.append("")

    for repo_path, info in active.items():
        name = info["name"]
        branch = info["branch"]
        commits = info["commits"]
        stats = info.get("stats")

        stat_line = ""
        if stats:
            stat_line = f" — {stats['commits']} commits, {stats['files']} files (+{stats['insertions']}/-{stats['deletions']})"

        lines.append(f"h3. {name} ({branch}){stat_line}")
        for c in commits:
            rel = format_relative_time(c.get("timestamp", ""))
            suffix = f" — {rel}" if rel else ""
            lines.append(f"- {c['sha']} {c['subject']}{suffix}")
        lines.append("")

    return "\n".join(lines)


def _progress(msg):
    """Print a progress message to stderr so it doesn't pollute stdout output."""
    print(msg, file=sys.stderr, end="", flush=True)


def interactive_select(repos):
    """Prompt user to select repos interactively. Returns list of selected repos."""
    print(f"\nFound {len(repos)} repo(s). Toggle with number + Enter, 'a' for all, 'q' to skip.\n")
    for i, repo in enumerate(repos, 1):
        print(f"  [{i}] {repo.name}")
    print()

    selected = set(range(len(repos)))
    while True:
        choice = input("Toggle [1-{}] / [a]ll / [n]one / [d]one: ".format(len(repos))).strip().lower()
        if choice == "a":
            selected = set(range(len(repos)))
            print("  → All selected")
        elif choice == "n":
            selected = set()
            print("  → None selected")
        elif choice == "d" or choice == "":
            break
        elif choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(repos):
                if idx in selected:
                    selected.discard(idx)
                    print(f"  → {repos[idx].name} deselected")
                else:
                    selected.add(idx)
                    print(f"  → {repos[idx].name} selected")
            else:
                print("  → Invalid number")
        else:
            print("  → Unknown command")

    return [repos[i] for i in sorted(selected)]


def main():
    defaults = load_config()

    parser = argparse.ArgumentParser(
        description="Generate standup summaries from recent git activity across repos.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  git-done                          # last 24h, current dir
  git-done --today                  # since 9am today (or Friday if weekend)
  git-done --week                   # since Monday
  git-done ~/projects --md          # markdown for Slack
  git-done --stats                  # include files/lines changed
  git-done --interactive            # pick repos interactively
  git-done --since "3 days ago" --author "dev@example.com"
        """,
    )
    parser.add_argument("path", nargs="?", default=".", help="Root directory to scan")
    parser.add_argument("--since", default=defaults["since"], help="Git time spec (default: '24 hours ago')")
    parser.add_argument("--until", default=None, help="Git time spec for end of range (default: now)")
    parser.add_argument("--today", action="store_true", help="Since 9am today (or last workday)")
    parser.add_argument("--week", action="store_true", help="Since start of this week (Monday)")
    parser.add_argument("--author", default=defaults["author"], help="Filter by author email (default: auto-detect)")
    parser.add_argument("--depth", type=int, default=defaults["depth"], help="Max scan depth (default: 5)")
    parser.add_argument("--md", "--markdown", action="store_true", dest="markdown", help="Markdown output")
    parser.add_argument("--stats", action="store_true", help="Show files changed and line counts")
    parser.add_argument("--all-authors", action="store_true", help="Include all authors")
    parser.add_argument("--interactive", "-i", action="store_true", help="Interactively select repos")
    parser.add_argument("--dry-run", action="store_true", help="List repos that would be scanned and exit")
    parser.add_argument("--copy", "-c", action="store_true", help="Copy output to clipboard")
    parser.add_argument("--output", "-o", type=Path, help="Write output to file")
    parser.add_argument("--json", action="store_true", help="JSON output")
    parser.add_argument("--exclude", action="append", default=[], help="Exclude repo names matching pattern (can repeat)")
    parser.add_argument("--version", action="version", version="git-done 0.2.11")
    parser.add_argument("--no-stats", action="store_true", help="Hide diff stats (overrides config)")
    parser.add_argument("--quiet", "-q", action="store_true", help="Suppress progress and non-essential messages")
    parser.add_argument("--init", action="store_true", help="Create a sample .git-donerc in the current directory and exit")
    parser.add_argument("--group-by-author", "-g", action="store_true", help="Group commits by author (team standup mode)")
    parser.add_argument("--format", choices=["compact", "markdown", "json", "csv", "jira"], default="compact", help="Output format (default: compact)")
    parser.add_argument("--grep", default=None, help="Filter commits by message regex (git --grep)")
    parser.add_argument("--max-commits", type=int, default=None, help="Max commits per repo (overrides config)")
    parser.add_argument("--limit", "-n", type=int, default=None, help="Max total commits across all repos (most recent first)")

    args = parser.parse_args()

    if args.init:
        rc = Path.cwd() / ".git-donerc"
        if rc.exists():
            print(f"{rc} already exists. Remove it first if you want to regenerate.")
            sys.exit(0)
        sample = json.dumps(DEFAULT_CONFIG, indent=2)
        rc.write_text(sample)
        print(f"Created {rc}")
        sys.exit(0)

    root = Path(args.path).expanduser().resolve()
    if not root.exists():
        print(f"Error: path not found: {root}", file=sys.stderr)
        sys.exit(1)

    since = args.since
    if args.today:
        since = get_default_since_today()
    elif args.week:
        since = get_week_start()

    repos = discover_repos(root, max_depth=args.depth, ignore_patterns=defaults.get("ignore_patterns"))
    if args.exclude:
        repos = [r for r in repos if not any(pat.lower() in r.name.lower() for pat in args.exclude)]
    if not repos:
        print(f"No git repos found under {root}", file=sys.stderr)
        sys.exit(1)

    if args.dry_run:
        print(f"Would scan {len(repos)} repo(s) since {since}:")
        for repo in repos:
            print(f"  • {repo.name}")
        sys.exit(0)

    if args.interactive:
        repos = interactive_select(repos)
        if not repos:
            print("No repos selected. Exiting.")
            sys.exit(0)

    author = args.author
    if not author and not args.all_authors:
        author = get_current_user_email(repos[0])

    show_stats = args.stats or (defaults.get("show_stats", True) and not args.no_stats)

    group_by_author = args.group_by_author
    if group_by_author and not args.all_authors:
        author = None  # need all commits to group properly

    def _scan_repo(repo):
        """Scan a single repo; used by ThreadPoolExecutor."""
        try:
            name = get_repo_name(repo)
            branch = get_branch(repo)
            commits = get_commits(
                repo, since,
                author_email=author,
                max_commits=args.max_commits or defaults.get("max_commits_per_repo", 20),
                include_author=group_by_author,
                until=args.until,
                grep=args.grep,
            )
            stats = None
            dirty = False
            if show_stats and commits:
                stats = get_repo_summary(repo, since, author_email=author)
            if not commits:
                dirty = has_uncommitted_changes(repo)
            return repo, {
                "name": name,
                "branch": branch,
                "commits": commits,
                "stats": stats,
                "dirty": dirty,
            }
        except Exception:
            return repo, {"name": repo.name, "branch": "unknown", "commits": [], "stats": None, "dirty": False}

    repos_data = {}
    use_threads = len(repos) > 3
    if use_threads:
        if len(repos) > 5 and not args.quiet:
            _progress(f"Scanning {len(repos)} repos ")
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, len(repos))) as executor:
            results = list(executor.map(_scan_repo, repos))
            if len(repos) > 5 and not args.quiet:
                _progress("." * len(repos))
            for repo, data in results:
                repos_data[repo] = data
        if len(repos) > 5 and not args.quiet:
            _progress(" done\n")
    else:
        for repo in repos:
            repo, data = _scan_repo(repo)
            repos_data[repo] = data

    fmt = args.format
    if args.markdown:
        fmt = "markdown"
    elif args.json:
        fmt = "json"

    if args.limit:
        repos_data = _limit_commits_globally(repos_data, args.limit)

    if group_by_author:
        if fmt == "markdown":
            output = format_markdown_by_author(repos_data, since)
        else:
            output = format_compact_by_author(repos_data, since)
    elif fmt == "json":
        output = format_json(repos_data, since)
    elif fmt == "markdown":
        output = format_markdown(repos_data, since)
    elif fmt == "csv":
        output = format_csv(repos_data, since)
    elif fmt == "jira":
        output = format_jira(repos_data, since)
    else:
        output = format_compact(repos_data, since)

    # Output
    if args.output:
        write_file(args.output, output)
        if not args.quiet:
            print(f"Saved to {args.output}")
    else:
        print(output)

    if args.copy and not args.quiet:
        if copy_to_clipboard(output):
            print("\n📋 Copied to clipboard.")
        else:
            print("\n⚠️  Could not copy to clipboard (install xclip on Linux).", file=sys.stderr)


if __name__ == "__main__":
    main()
