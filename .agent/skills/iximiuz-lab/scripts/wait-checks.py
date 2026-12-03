#!/usr/bin/env python3
"""Wait for the expected playground to pass its final live checks."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab_tab")
    parser.add_argument("play_id")
    parser.add_argument("--timeout", type=float, default=45)
    args = parser.parse_args()
    if not (0 < args.timeout < float("inf")):
        parser.error("--timeout must be a positive finite number")
    script = Path(__file__).with_name("verify-done.js").resolve()
    deadline = time.monotonic() + args.timeout
    last = "no result"
    while (remaining := deadline - time.monotonic()) > 0:
        try:
            proc = subprocess.run(
                ["misu-ai-browser", "eval", f"--tab={args.lab_tab}", f"--file={script}"],
                capture_output=True, text=True, timeout=min(remaining, 10),
            )
            last = proc.stdout.strip() if proc.returncode == 0 else proc.stderr.strip()
            if proc.returncode == 0:
                result = json.loads(last)
                if isinstance(result, str):
                    result = json.loads(result)
                if result["playId"] == args.play_id and result["done"] is True:
                    print(json.dumps(result))
                    return 0
        except (ValueError, TypeError, KeyError, OSError, subprocess.TimeoutExpired) as error:
            last = str(error)
        time.sleep(max(0, min(1, deadline - time.monotonic())))
    print(f"Checks did not pass for {args.play_id}: {last}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
