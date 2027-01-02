#!/usr/bin/env python3
"""Watch this computer's Claude Code sessions and report when their work changes.

  watch.py list [--self ID]   print every live session now
  watch.py wait [--self ID]   block until something happens, print it, exit
  watch.py record [--self ID] keep running and save events, printing nothing
  watch.py unread             print the saved events not handled yet
  watch.py ack --upto N       mark saved events up to number N as handled

Events, one JSON object per line:
  finished  a turn ended (also covers turns that ended while nobody watched)
  running   a request has been running for --running-after seconds
  long      the same request is still running after --long-after seconds
  waiting   the session reports a status other than busy or idle
  stopped   the session's process ended in the middle of a turn

It only reads ~/.claude/sessions/<pid>.json, and writes only to the state
folder (default ~/.secretary). Those status files are internal to Claude Code
and may change, so it exits with code 3 when it cannot make sense of them.

`record` numbers events and saves them in events.jsonl, keeping the newest
--max-events. Only `record` writes that file and only `ack` writes
events.cursor, each by replacing the whole file, so an event saved while
someone reads the others is neither lost nor marked as handled.
"""
import argparse
import fcntl
import json
import os
import sys
import time
from pathlib import Path

CONFIG = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    return True


def snapshot(me):
    """Return {id: session}. Copies named fields only: the files also hold tokens."""
    files = list((CONFIG / "sessions").glob("*.json"))
    found, unreadable = {}, 0
    for path in files:
        try:
            raw = json.loads(path.read_text())
            pid, status = int(raw["pid"]), raw["status"]
            sid = raw.get("hostSessionId") or raw["sessionId"]
            since = int(raw["statusUpdatedAt"]) // 1000
        except FileNotFoundError:
            continue
        except (OSError, ValueError, KeyError, TypeError):
            unreadable += 1  # perhaps caught in the middle of a write
            continue
        if me in (sid, raw["sessionId"]) or not alive(pid):
            continue
        item = {
            "id": sid,
            "name": raw.get("name") or "(untitled)",
            "cwd": raw.get("cwd") or "",
            "status": status,
            "since": since,
            "prompted": int(raw.get("promptedAt") or 0) // 1000,
        }
        if sid not in found or found[sid]["since"] < since:
            found[sid] = item
    return found, bool(files) and unreadable == len(files)


def compare(old, new, now, args):
    """Return events between two snapshots; carries `told` marks into `new`."""
    events = []

    def add(kind, item):
        events.append({
            "event": kind,
            "project": os.path.basename(item["cwd"].rstrip("/")),
            "at": time.strftime("%Y-%m-%d %H:%M", time.localtime(
                now if kind in ("running", "long", "stopped") else item["since"])),
            **{k: item[k] for k in ("id", "name", "cwd")},
        })

    for sid, item in new.items():
        before = old.get(sid)
        status = item["status"]
        if status == "idle":
            # A new session that has never been prompted has nothing to report.
            if before is None:
                changed = item["prompted"] > 0 and item["since"] >= args.started
            else:
                changed = item["since"] > before["since"]
            if changed:
                add("finished", item)
            continue
        same_turn = (before is not None and before["status"] != "idle"
                     and before["prompted"] == item["prompted"])
        told = list(before.get("told", [])) if same_turn else []
        if status != "busy":
            if status not in told:
                add("waiting", item)
                told.append(status)
        else:
            ran = now - (item["prompted"] or item["since"])
            if ran >= args.long_after and "long" not in told:
                add("long", item)
                told += ["running", "long"]
            elif ran >= args.running_after and "running" not in told:
                add("running", item)
                told.append("running")
        item["told"] = told
    for sid, item in old.items():
        if sid not in new and item["status"] != "idle":
            add("stopped", item)
    return events


def save(path, sessions):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"sessions": sessions}, ensure_ascii=False))
    tmp.replace(path)


def load(path):
    try:
        return json.loads(path.read_text())["sessions"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def read_events(folder):
    """Return (saved events, number of the last handled event)."""
    try:
        handled = int((folder / "events.cursor").read_text())
    except (FileNotFoundError, ValueError):
        handled = 0
    events, n = [], handled
    try:
        for line in (folder / "events.jsonl").read_text().splitlines():
            try:
                event = json.loads(line)
                # Lines collected from `wait` have no number; continue the count.
                n = event["n"] = int(event.get("n", n + 1))
                events.append(event)
            except (ValueError, AttributeError, TypeError):
                continue
    except FileNotFoundError:
        pass
    return events, handled


def append_events(folder, new, limit):
    events, handled = read_events(folder)
    n = max(handled, events[-1]["n"] if events else 0)
    events += [{"n": n + i, **event} for i, event in enumerate(new, 1)]
    tmp = folder / "events.tmp"
    tmp.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n"
                           for e in events[-limit:]))
    tmp.replace(folder / "events.jsonl")


def unread(args):
    """Print one line per session, newest first, then the number to `ack`."""
    events, handled = read_events(Path(args.state_dir).expanduser())
    fresh = [e for e in events if e["n"] > handled]
    sessions = {}
    for e in fresh:
        seen = sessions.pop(e["id"], {"events": []})["events"]
        sessions[e["id"]] = {
            **{k: e[k] for k in ("id", "project", "name", "cwd")},
            "events": seen + [f"{e['at']} {e['event']}"],
        }
    for item in reversed(list(sessions.values())):
        item["count"] = len(item["events"])
        item["events"] = item["events"][-5:]
        print(json.dumps(item, ensure_ascii=False))
    print(json.dumps({
        "upto": fresh[-1]["n"] if fresh else handled,
        "unread": len(fresh),
        "dropped": max(0, fresh[0]["n"] - handled - 1) if fresh else 0,
    }))
    return 0


def ack(args):
    folder = Path(args.state_dir).expanduser()
    events, handled = read_events(folder)
    last = max(handled, events[-1]["n"] if events else 0)
    if args.upto is None or not 0 <= args.upto <= last:
        print(f"--upto must be a number from `unread`, at most {last}.", file=sys.stderr)
        return 2
    tmp = folder / "cursor.tmp"
    tmp.write_text(str(max(handled, args.upto)))
    tmp.replace(folder / "events.cursor")
    return 0


def broken():
    print("Cannot read Claude Code's session status files; the format may have "
          "changed. Fall back to list_sessions.", file=sys.stderr)
    return 3


def watch(args):
    """Run `wait` or `record`; they differ only in what happens to the events."""
    recording = args.command == "record"
    settle = 0 if recording else args.settle
    folder = Path(args.state_dir).expanduser()
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock = open(folder / "watch.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("Another watcher is already running.", file=sys.stderr)
        return 4
    state = folder / "state.json"
    old = load(state)
    args.started = int(state.stat().st_mtime) if old is not None else int(time.time())
    if old is None:
        old, bad = snapshot(args.self_id)
        if bad:
            return broken()
        save(state, old)
    if recording:
        append_events(folder, [], args.max_events)  # number any lines that have none

    failures, first_seen = 0, None
    while True:
        taken = time.time()
        new, bad = snapshot(args.self_id)
        failures = failures + 1 if bad else 0
        if failures >= 5:
            return broken()
        if not bad:
            events = compare(old, new, time.time(), args)
            if not events:
                first_seen = None
            elif first_seen is None:
                first_seen = time.time()
            # Wait briefly so that events close together arrive as one batch.
            if events and time.time() - first_seen >= settle:
                if recording:
                    # Events first: a crash in between repeats them, never loses them.
                    append_events(folder, events, args.max_events)
                    save(state, new)
                    old, first_seen, args.started = new, None, int(taken)
                    time.sleep(args.interval)
                    continue
                for event in events:
                    print(json.dumps(event, ensure_ascii=False))
                sys.stdout.flush()
                save(state, new)
                return 0
        time.sleep(args.interval)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["list", "wait", "record", "unread", "ack"])
    p.add_argument("--self", dest="self_id", default="", help="session id to leave out")
    p.add_argument("--state-dir", default="~/.secretary")
    p.add_argument("--interval", type=float, default=2)
    p.add_argument("--settle", type=float, default=15)
    p.add_argument("--running-after", type=float, default=120)
    p.add_argument("--long-after", type=float, default=900)
    p.add_argument("--max-events", type=int, default=2000)
    p.add_argument("--upto", type=int, help="for ack: the number `unread` printed")
    args = p.parse_args()
    if args.max_events < 1:
        p.error("--max-events must be at least 1")
    if args.command in ("wait", "record"):
        return watch(args)
    if args.command == "unread":
        return unread(args)
    if args.command == "ack":
        return ack(args)
    sessions, bad = snapshot(args.self_id)
    if bad:
        return broken()
    for item in sorted(sessions.values(), key=lambda s: -s["since"]):
        print(json.dumps(item, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
