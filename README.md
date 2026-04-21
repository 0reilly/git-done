# git-done

A zero-dependency CLI that generates standup summaries from your recent git activity across repositories.

## Why?

Every developer does standups. Nobody enjoys manually `cd`-ing into five repos to remember what they did today. `git-done` scans a directory tree, finds every git repo, pulls your commits since yesterday (or any time window), and prints a clean Markdown summary you can paste into Slack, Linear, or your standup doc.

## Installation

```bash
git clone https://github.com/yourname/git-done.git
cd git-done
pip install -e .
# or just symlink the script
ln -s $(pwd)/git-done ~/bin/git-done
```

Requires Python 3.8+ and `git`.

## Usage

```bash
# Default: last 24 hours, current directory, your git email
git-done

# Scan a specific folder
git-done ~/projects

# Widen the window
git-done --since "3 days ago"

# Markdown output for Slack/Notion
git-done --md

# Include everyone (not just you)
git-done --all-authors

# Custom author
git-done --author "dev@example.com"
```

## Example Output

```markdown
# Standup Summary (2025-01-15 09:00) — activity since 24 hours ago

Active repos: 3 | Total commits: 7

## api-service (`main`)
- `a1b2c3d` Add rate-limit middleware
- `e4f5g6h` Fix auth token refresh edge case

## web-app (`feat/dashboard`)
- `i7j8k9l` Wire up analytics chart component

## infra (`master`)
- `m0n1o2p` Update staging Terraform module
```

## Built with Sweet CLI

Built with Sweet CLI in ~5 minutes. Cost was not independently metered for this build.

## License

MIT
