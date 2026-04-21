# git-done

Generate standup summaries from your recent git activity across all repositories. No more `cd`-ing into five directories to remember what you did today.

## Installation

```bash
pip install git-done
# or clone and symlink
git clone https://github.com/yourname/git-done.git
cd git-done && pip install -e .
```

Requires Python 3.9+ and `git`.

## Quick Start

```bash
# Last 24 hours, current directory, your commits only
git-done

# Since 9am today (or last workday if it's the weekend)
git-done --today

# Markdown for Slack/Notion
git-done --today --md

# Include diff stats (files changed, lines added/removed)
git-done --today --stats

# Scan a specific directory
git-done ~/projects --today --stats
```

## Example Output

```
Standup Summary  •  Tue Apr 21, 09:15  •  since 2025-04-21 09:00:00

Active repos: 3  |  Total commits: 7

• api-service [main]  —  2 commits, 4 files, +153/-22
    a1b2c3d  Add rate-limit middleware
    e4f5g6h  Fix auth token refresh edge case

• web-app [feat/dashboard]  —  3 commits, 12 files, +420/-89
    i7j8k9l  Wire up analytics chart component
    j8k9l0m  Update chart data fetching hook
    k9l0m1n  Fix tooltip positioning on mobile

• infra [master]  —  2 commits, 2 files, +45/-8
    m0n1o2p  Update staging Terraform module
    n1o2p3q  Add CloudWatch alarm for queue depth
```

### Markdown Mode (`--md`)

```markdown
# Standup Summary (2025-04-21 09:15)

*Activity since 2025-04-21 09:00:00*

**Active repos:** 3  |  **Total commits:** 7

## api-service (`main`) — 2 commits, 4 files (+153/-22)
- `a1b2c3d` Add rate-limit middleware
- `e4f5g6h` Fix auth token refresh edge case
```

## Configuration

Create `.git-donerc` in your home directory or any repo root:

```json
{
  "author": "you@company.com",
  "since": "24 hours ago",
  "show_stats": true,
  "max_commits_per_repo": 20,
  "exclude_repos": ["legacy-monolith"]
}
```

Environment overrides: `GIT_DONE_AUTHOR`, `GIT_DONE_SINCE`.

## Flags

| Flag | Description |
|------|-------------|
| `--today` | Since 9am today (or Friday 9am if weekend) |
| `--stats` | Show files changed and line counts |
| `--md` | Markdown output |
| `--since "3 days ago"` | Custom time window |
| `--author "dev@example.com"` | Filter by email |
| `--all-authors` | Include everyone's commits |
| `--depth 3` | Limit directory recursion |

## Built with Sweet CLI

Built with Sweet CLI in {DURATION}, cost ${COST}.

## License

MIT
