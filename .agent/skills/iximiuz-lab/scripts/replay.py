#!/usr/bin/env python3
"""Replay the code blocks of an item README offline, before the lab.

Usage:
  python3 replay.py [--local] README ITEM_BRANCH PREVIOUS_BRANCH [FILE ...]

It clones the repository into a temporary folder, starts from
PREVIOUS_BRANCH (the branch of the item before), and runs every `sh` block
of README that starts with `cd ~/Projects/ai-assisted-devops-2026-work`
(the blocks that change the code), in order. `git push` does nothing.
Then it compares FILE ... (default: main.go app.rb Jenkinsfile go.mod
main_test.go) with ITEM_BRANCH, and runs `go build` and `go test` when
there is a go.mod.

Output: one line for each block (ok / error with its last lines), then
"same" or a diff for each file. Exit 1 when a block fails or a file
differs. Lab blocks (Jenkins paths, sudo, servers) are skipped.
With no eligible blocks, report a skip before cloning. With --local,
use the project's existing origin tracking refs. Fetch first if they
must match the latest remote state.
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = "https://github.com/esauflores/cs406bkk-ai-assisted-devops.git"
WORK = "cd ~/Projects/ai-assisted-devops-2026-work"
FILES = ["main.go", "app.rb", "Jenkinsfile", "go.mod", "main_test.go"]


def sh(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True, text=True,
                          executable="/bin/bash")


def eligible_blocks(readme):
    blocks = re.findall(r"^([ \t]*)```sh\n(.*?)^\1```", readme.read_text(), re.M | re.S)
    for ind, body in blocks:
        body = "".join(l[len(ind):] for l in body.splitlines(keepends=True))
        if body.splitlines()[:1] == [WORK]:
            yield body


def git(repo, *args, check=True):
    result = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True)
    if check and result.returncode:
        sys.exit(result.stderr.strip() or f"git {args[0]} failed")
    return result


def replay(repo, blocks, item, prev, files):
    git(repo, "rev-parse", "--verify", f"refs/remotes/origin/{item}^{{commit}}")
    git(repo, "switch", "-q", "-c", "replay", f"refs/remotes/origin/{prev}")
    git(repo, "config", "user.email", "replay@localhost")
    git(repo, "config", "user.name", "replay")
    bad = False
    for n, body in enumerate(blocks, 1):
        script = body.replace(WORK, "true", 1)
        script = re.sub(r"^git push.*$", "true", script, flags=re.M)
        r = sh("set -e\n" + script, repo)
        first = body.splitlines()[1] if len(body.splitlines()) > 1 else ""
        if r.returncode:
            bad = True
            tail = (r.stdout + r.stderr).strip().splitlines()[-4:]
            print(f"block {n}: error ({first})\n  " + "\n  ".join(tail))
        else:
            print(f"block {n}: ok ({first})")
    for f in files:
        if not (repo / f).exists() and git(repo, "cat-file", "-e",
                                          f"origin/{item}:{f}", check=False).returncode:
            continue
        out = git(repo, "diff", f"refs/remotes/origin/{item}", "--", f).stdout.strip()
        if out:
            bad = True
            print(f"{f}: differs from {item}\n{out}")
        else:
            print(f"{f}: same")
    if (repo / "go.mod").exists():
        for c in ("go build -o /dev/null .", "go test ./..."):
            r = sh(c, repo)
            print(f"{c}: {'ok' if r.returncode == 0 else 'FAIL'}")
            bad |= r.returncode != 0
    return int(bad)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true")
    parser.add_argument("readme", type=Path)
    parser.add_argument("item")
    parser.add_argument("previous")
    parser.add_argument("files", nargs="*")
    args = parser.parse_args()
    blocks = list(eligible_blocks(args.readme))
    if not blocks:
        print("SKIP: no block starts with the work folder cd")
        return 0
    with tempfile.TemporaryDirectory(prefix="replay-") as tmp:
        repo = Path(tmp)
        if args.local:
            root = git(args.readme.resolve().parent, "rev-parse", "--show-toplevel").stdout.strip()
            refs = [f"refs/remotes/origin/{branch}"
                    for branch in dict.fromkeys((args.item, args.previous))]
            git(repo, "init", "-q")
            git(repo, "fetch", "-q", "--no-tags", "--", root, *(f"{ref}:{ref}" for ref in refs))
        else:
            git(repo, "clone", "-q", REPO, ".")
        return replay(repo, blocks, args.item, args.previous, args.files or FILES)


if __name__ == "__main__":
    sys.exit(main())
