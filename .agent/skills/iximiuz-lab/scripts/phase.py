#!/usr/bin/env python3
"""Run consecutive lab steps and append timing records to a JSONL log.

Usage:
  python3 phase.py LOG ITEM PHASE STEP COMMAND [ARG ...] [::: STEP COMMAND ...]

Each step receives its arguments directly. The phase stops at the first
failed command. Run checks that signal failure with a nonzero exit code.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import time


def parse_steps(argv):
    steps = [[]]
    for arg in argv:
        if arg == ":::":
            steps.append([])
        else:
            steps[-1].append(arg)
    if any(len(step) < 2 for step in steps):
        raise ValueError("each step needs a name and command")
    return steps


def record(log, item, phase, step, started, elapsed, status):
    entry = {
        "item": item,
        "phase": phase,
        "step": step,
        "started_at": started.isoformat(),
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": round(elapsed, 3),
        "exit_code": status,
    }
    log.write(json.dumps(entry) + "\n")
    log.flush()
    print(f"{item} {phase}/{step}: {elapsed:.2f} s (exit {status})", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("item")
    parser.add_argument("phase")
    parser.add_argument("commands", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    try:
        steps = parse_steps(args.commands)
    except ValueError as error:
        parser.error(str(error))

    with args.log.open("a", encoding="utf-8") as log:
        for step, *command in steps:
            started = datetime.now(timezone.utc)
            start = time.monotonic()
            try:
                status = subprocess.run(command).returncode
            except OSError as error:
                print(f"{step}: {error}", flush=True)
                status = 127
            record(log, args.item, args.phase, step, started, time.monotonic() - start, status)
            if status:
                return status if status > 0 else 128 - status
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
