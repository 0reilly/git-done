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

# Since start of this week (Monday 00:00)
git-done --week

# Markdown for Slack/Notion
git-done --today --md

# Include diff stats (files changed, lines added/removed)
git-done --today --stats

# Pick repos interactively
git-done --today --interactive

# Preview what would be scanned without generating output
git-done --dry-run ~/projects

# JSON output for CI pipelines or dashboards
git-done --today --json

# CSV for spreadsheets or dashboards
git-done --today --format csv

# Jira/Confluence wiki markup
git-done --today --format jira

# Exclude noisy repos
git-done --today --exclude legacy --exclude vendor

# Save to file and copy to clipboard
git-done --today --md --output standup.md --copy

# Scaffold a config file in the current directory
git-done --init
```

## Example Output

```
Standup Summary  •  Tue Apr 21, 09:15  •  since 2025-04-21 09:00:00

Active repos: 3  |  Total commits: 7

• api-service [main]  —  2 commits, 4 files, +153/-22
    a1b2c3d  Add rate-limit middleware  (10:15)
    e4f5g6h  Fix auth token refresh edge case  (11:42)

• web-app [feat/dashboard]  —  3 commits, 12 files, +420/-89
    i7j8k9l  Wire up analytics chart component  (09:30)
    j8k9l0m  Update chart data fetching hook  (14:05)
    k9l0m1n  Fix tooltip positioning on mobile  (15:20)

• infra [master]  —  2 commits, 2 files, +45/-8
    m0n1o2p  Update staging Terraform module  (09:12)
    n1o2p3q  Add CloudWatch alarm for queue depth  (16:48)
```

### Markdown Mode (`--md`)

```markdown
# Standup Summary (2025-04-21 09:15)

*Activity since 2025-04-21 09:00:00*

**Active repos:** 3  |  **Total commits:** 7

## api-service (`main`) — 2 commits, 4 files (+153/-22)
- `a1b2c3d` Add rate-limit middleware — 10:15
- `e4f5g6h` Fix auth token refresh edge case — 11:42
```

## Interactive Mode

```bash
git-done --interactive
# Found 12 repo(s). Toggle with number + Enter, 'a' for all, 'q' to skip.
#   [1] api-service
#   [2] web-app
#   [3] infra
# Toggle [1-12] / [a]ll / [n]one / [d]one: a
#   → All selected
# Toggle [1-12] / [a]ll / [n]one / [d]one: d
```

## Configuration

Create `.git-donerc` in your home directory or any repo root:

```json
{
  "author": "you@company.com",
  "since": "24 hours ago",
  "show_stats": true,
  "max_commits_per_repo": 20,
  "exclude_repos": ["legacy-monolith"],
  "ignore_patterns": ["node_modules", "vendor", ".venv"]
}
```

Environment overrides: `GIT_DONE_AUTHOR`, `GIT_DONE_SINCE`.

## Flags

| Flag | Description |
|------|-------------|
| `--today` | Since 9am today (or Friday 9am if weekend) |
| `--week` | Since start of current week (Monday 00:00) |
| `--stats` | Show files changed and line counts |
| `--format` | Output format: `compact` (default), `markdown`, `json`, `csv`, `jira` |
| `--interactive` / `-i` | Pick repos interactively |
| `--dry-run` | Preview repos that would be scanned |
| `--copy` / `-c` | Copy output to clipboard |
| `--output FILE` / `-o FILE` | Save output to file |
| `--md` | Alias for `--format markdown` |
| `--json` | Alias for `--format json` |
| `--exclude PATTERN` | Exclude repos matching pattern (repeatable) |
| `--quiet` / `-q` | Suppress progress and non-essential messages |
| `--init` | Create a sample `.git-donerc` in the current directory |
| `--group-by-author` / `-g` | Group commits by author (team standup mode) |
| `--since "3 days ago"` | Custom time window start |
| `--until "yesterday"` | Custom time window end |
| `--author "dev@example.com"` | Filter by email |
| `--all-authors` | Include everyone's commits |
| `--grep "fix"` | Filter commits by message regex |
| `--limit 10` / `-n 10` | Max total commits across all repos |
| `--depth 3` | Limit directory recursion |

## Shell Completions

### Bash

Copy `completions/git-done.bash` to your bash completions directory:

```bash
mkdir -p ~/.bash_completion.d
cp completions/git-done.bash ~/.bash_completion.d/git-done
# Add to ~/.bashrc if needed:
# [ -d ~/.bash_completion.d ] && source ~/.bash_completion.d/git-done
```

### Zsh

Copy `completions/_git-done` to a directory in your `$fpath`:

```bash
mkdir -p ~/.zsh/completions
cp completions/_git-done ~/.zsh/completions/
# Ensure ~/.zsh/completions is in $fpath in ~/.zshrc
```

## Pre-commit Hook

An example hook is included in `examples/pre-commit`. It can be used to auto-generate daily summaries or warn when no commits exist before a push.

```bash
# Install the hook locally
cp examples/pre-commit .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
```

## Development

```bash
make install   # pip install -e .
make test      # pytest
make demo      # run against this repo
make lint      # quick syntax check
```

## Built with Sweet CLI

Built with Sweet CLI in 2m 51s, cost $3.22.

## License

MIT
