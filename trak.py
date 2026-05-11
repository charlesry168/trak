#!/usr/bin/env python3
"""trak — a minimal CLI time tracker. All data stored in ~/.trak/log.json"""

import json
import sys
import os
import argparse
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional


DATA_DIR = Path(os.environ.get("TRAK_DIR", Path.home() / ".trak"))
LOG_FILE = DATA_DIR / "log.json"
STATE_FILE = DATA_DIR / "state.json"


def ensure_dir():
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_log() -> list[dict]:
    if not LOG_FILE.exists():
        return []
    return json.loads(LOG_FILE.read_text())


def save_log(entries: list[dict]):
    LOG_FILE.write_text(json.dumps(entries, indent=2, default=str))


def load_state() -> dict:
    if not STATE_FILE.exists():
        return {}
    return json.loads(STATE_FILE.read_text())


def save_state(state: dict):
    STATE_FILE.write_text(json.dumps(state, indent=2, default=str))


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_iso(s: str) -> datetime:
    return datetime.fromisoformat(s)


def duration_str(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    if h > 0:
        return f"{h}h {m:02d}m"
    return f"{m}m {s:02d}s"


def cmd_start(args):
    ensure_dir()
    state = load_state()
    if state.get("active"):
        active = state["active"]
        print(f"Already tracking: [{active['project']}] {active.get('note', '')} (started {active['start']})")
        print("Run `trak stop` first.")
        sys.exit(1)

    entry = {
        "project": args.project,
        "note": " ".join(args.note) if args.note else "",
        "start": now_iso(),
    }
    save_state({"active": entry})
    print(f"▶ Started [{args.project}]" + (f" — {entry['note']}" if entry["note"] else ""))


def cmd_stop(args):
    ensure_dir()
    state = load_state()
    active = state.get("active")
    if not active:
        print("Nothing is running. Use `trak start <project>` first.")
        sys.exit(1)

    end = now_iso()
    start_dt = parse_iso(active["start"])
    end_dt = parse_iso(end)
    secs = (end_dt - start_dt).total_seconds()

    entry = {**active, "end": end, "duration_seconds": secs}
    log = load_log()
    log.append(entry)
    save_log(log)
    save_state({})

    print(f"■ Stopped [{active['project']}] — {duration_str(secs)}" + (f" ({active['note']})" if active.get("note") else ""))


def cmd_status(args):
    state = load_state()
    active = state.get("active")
    if not active:
        print("No active timer.")
        return
    start_dt = parse_iso(active["start"])
    elapsed = (datetime.now(timezone.utc) - start_dt).total_seconds()
    print(f"▶ [{active['project']}] running for {duration_str(elapsed)}" + (f" — {active['note']}" if active.get("note") else ""))


def cmd_log(args):
    log = load_log()
    if not log:
        print("No entries yet.")
        return

    # Optional project filter
    if args.project:
        log = [e for e in log if e["project"].lower() == args.project.lower()]

    # Optional date filter
    if args.today:
        today = datetime.now(timezone.utc).date()
        log = [e for e in log if parse_iso(e["start"]).date() == today]
    elif args.week:
        cutoff = datetime.now(timezone.utc) - timedelta(days=7)
        log = [e for e in log if parse_iso(e["start"]) >= cutoff]

    if not log:
        print("No matching entries.")
        return

    total = sum(e["duration_seconds"] for e in log)
    print(f"{'Date':<12} {'Project':<20} {'Duration':<12} Note")
    print("-" * 70)
    for e in log[-50:]:
        date = parse_iso(e["start"]).strftime("%Y-%m-%d")
        dur = duration_str(e["duration_seconds"])
        note = e.get("note", "")[:30]
        print(f"{date:<12} {e['project']:<20} {dur:<12} {note}")
    print("-" * 70)
    print(f"Total: {duration_str(total)} across {len(log)} entries")


def cmd_summary(args):
    log = load_log()
    if not log:
        print("No entries yet.")
        return

    if args.today:
        today = datetime.now(timezone.utc).date()
        log = [e for e in log if parse_iso(e["start"]).date() == today]
    elif args.week:
        cutoff = datetime.now(timezone.utc) - timedelta(days=7)
        log = [e for e in log if parse_iso(e["start"]) >= cutoff]

    by_project: dict[str, float] = {}
    for e in log:
        by_project[e["project"]] = by_project.get(e["project"], 0) + e["duration_seconds"]

    total = sum(by_project.values())
    label = "today" if args.today else ("this week" if args.week else "all time")
    print(f"\nTime summary — {label}")
    print("-" * 40)
    for proj, secs in sorted(by_project.items(), key=lambda x: -x[1]):
        pct = secs / total * 100 if total else 0
        bar = "█" * int(pct / 5)
        print(f"  {proj:<20} {duration_str(secs):>10}  {pct:5.1f}%  {bar}")
    print("-" * 40)
    print(f"  {'TOTAL':<20} {duration_str(total):>10}")


def cmd_delete(args):
    log = load_log()
    if args.last:
        if not log:
            print("No entries to delete.")
            return
        removed = log.pop()
        save_log(log)
        print(f"Deleted: [{removed['project']}] {duration_str(removed['duration_seconds'])}")
    else:
        print("Specify --last to delete the last entry.")


def main():
    parser = argparse.ArgumentParser(
        prog="trak",
        description="Minimal CLI time tracker",
    )
    sub = parser.add_subparsers(dest="cmd")

    p_start = sub.add_parser("start", help="Start timer for a project")
    p_start.add_argument("project", help="Project name")
    p_start.add_argument("note", nargs="*", help="Optional note")

    sub.add_parser("stop", help="Stop the active timer")
    sub.add_parser("status", help="Show active timer")

    p_log = sub.add_parser("log", help="Show time log")
    p_log.add_argument("--project", "-p", help="Filter by project")
    p_log.add_argument("--today", action="store_true")
    p_log.add_argument("--week", action="store_true")

    p_sum = sub.add_parser("summary", help="Show time summary by project")
    p_sum.add_argument("--today", action="store_true")
    p_sum.add_argument("--week", action="store_true")

    p_del = sub.add_parser("delete", help="Delete entries")
    p_del.add_argument("--last", action="store_true", help="Delete last entry")

    args = parser.parse_args()

    dispatch = {
        "start": cmd_start,
        "stop": cmd_stop,
        "status": cmd_status,
        "log": cmd_log,
        "summary": cmd_summary,
        "delete": cmd_delete,
    }

    if args.cmd not in dispatch:
        parser.print_help()
        sys.exit(1)

    dispatch[args.cmd](args)


if __name__ == "__main__":
    main()
