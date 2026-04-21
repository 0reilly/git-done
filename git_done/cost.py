"""
sweet-cost: Check your Sweet CLI balance and track per-project session costs.

Usage:
    sweet-cost balance              # Show current balance + monthly usage
    sweet-cost start <project>      # Snapshot balance at project start
    sweet-cost end <project>        # Show cost since project start
    sweet-cost history              # Show all tracked project costs
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import ssl
import urllib.request
import urllib.error


def get_config():
    """Read ~/.sweet/config.json"""
    config_path = Path.home() / ".sweet" / "config.json"
    if not config_path.exists():
        print("Error: No Sweet CLI config found. Run `sweet login` first.", file=sys.stderr)
        sys.exit(1)
    try:
        with open(config_path) as f:
            return json.load(f)
    except Exception as e:
        print(f"Error reading config: {e}", file=sys.stderr)
        sys.exit(1)


def get_balance(config):
    """Hit billing relay and return usage data."""
    token = config.get("billing", {}).get("token")
    api_base = config.get("billing", {}).get("apiBase", "https://billing.sweetcli.com")
    if not token:
        print("Error: No billing token found. Run `sweet login` first.", file=sys.stderr)
        sys.exit(1)

    url = f"{api_base}/billing/usage/monthly"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})

    def fetch(ctx=None):
        return urllib.request.urlopen(req, timeout=10, context=ctx)

    try:
        with fetch() as resp:
            return json.loads(resp.read().decode())
    except urllib.error.URLError as e:
        if isinstance(e.reason, ssl.SSLError):
            print("⚠️  SSL certificate verification failed. Retrying without verify...")
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            with fetch(ctx) as resp:
                return json.loads(resp.read().decode())
        print(f"Error fetching balance: {e}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.HTTPError as e:
        print(f"Error fetching balance: HTTP {e.code}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error fetching balance: {e}", file=sys.stderr)
        sys.exit(1)


def get_state_path():
    """Path to local cost-tracking state file."""
    return Path.home() / ".sweet" / "cost-tracking.json"


def read_state():
    """Read cost-tracking state."""
    path = get_state_path()
    if not path.exists():
        return {}
    try:
        with open(path) as f:
            return json.load(f)
    except:
        return {}


def write_state(state):
    """Write cost-tracking state."""
    path = get_state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(state, f, indent=2)


def cmd_balance(args):
    config = get_config()
    data = get_balance(config)
    balance = data.get("current_balance_cents", 0) / 100
    month_cost = data.get("total_cost_dollars", 0)
    prompt_tok = data.get("total_tokens_prompt", 0)
    comp_tok = data.get("total_tokens_completion", 0)

    print(f"Current balance:    ${balance:.2f}")
    print(f"Month-to-date cost: ${month_cost:.2f}")
    print(f"Prompt tokens:      {prompt_tok:,}")
    print(f"Completion tokens:  {comp_tok:,}")


def cmd_start(args):
    config = get_config()
    data = get_balance(config)
    state = read_state()

    project = args.project
    state[project] = {
        "started_at": datetime.now().isoformat(),
        "start_cost_cents": data.get("total_cost_cents", 0),
        "start_balance_cents": data.get("current_balance_cents", 0),
    }
    write_state(state)
    print(f"📌 Snapshotted '{project}' start cost: ${state[project]['start_cost_cents']/100:.2f}")


def cmd_end(args):
    config = get_config()
    data = get_balance(config)
    state = read_state()

    project = args.project
    if project not in state:
        print(f"Error: No start snapshot for '{project}'. Run `sweet-cost start {project}` first.", file=sys.stderr)
        sys.exit(1)

    start = state[project]
    end_cost_cents = data.get("total_cost_cents", 0)
    delta_cents = end_cost_cents - start["start_cost_cents"]
    delta_dollars = delta_cents / 100

    duration = "unknown"
    try:
        started = datetime.fromisoformat(start["started_at"])
        duration = str(datetime.now() - started).split(".")[0]
    except:
        pass

    # Save final record
    state[project]["ended_at"] = datetime.now().isoformat()
    state[project]["end_cost_cents"] = end_cost_cents
    state[project]["delta_cents"] = delta_cents
    state[project]["duration"] = duration
    write_state(state)

    print(f"\n📊 Project: {project}")
    print(f"   Duration:     {duration}")
    print(f"   Cost:         ${delta_dollars:.2f}")
    print(f"\n   Add this to your README:")
    print(f"   Built with Sweet CLI in {duration}, cost ${delta_dollars:.2f}.")


def cmd_history(args):
    state = read_state()
    if not state:
        print("No tracked projects yet.")
        return

    print(f"{'Project':<30} {'Duration':<12} {'Cost':<10}")
    print("-" * 54)
    for project, info in sorted(state.items(), key=lambda x: x[1].get("ended_at", ""), reverse=True):
        duration = info.get("duration", "—")
        cost = info.get("delta_cents", 0) / 100
        print(f"{project:<30} {duration:<12} ${cost:.2f}")


def main():
    parser = argparse.ArgumentParser(description="Track Sweet CLI costs per project")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("balance", help="Show current balance and monthly usage")

    p_start = sub.add_parser("start", help="Snapshot cost at project start")
    p_start.add_argument("project", help="Project name")

    p_end = sub.add_parser("end", help="Show cost since project start")
    p_end.add_argument("project", help="Project name")

    sub.add_parser("history", help="Show tracked project costs")

    args = parser.parse_args()

    cmds = {
        "balance": cmd_balance,
        "start": cmd_start,
        "end": cmd_end,
        "history": cmd_history,
    }
    cmds[args.command](args)


if __name__ == "__main__":
    main()
