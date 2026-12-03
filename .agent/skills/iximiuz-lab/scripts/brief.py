"""Fill in runner.md for one run of the Luna runner.

Usage:
  python3 brief.py --readme R --blocks DIR --first 01 --last 05 \
      --play ID --lab-tab ID [--max-wait 400] > brief.md
Run blocks.py on the README first; this script runs it again on the same
DIR, so the list and the files match.
"""
import argparse
import subprocess
import sys
from pathlib import Path

skill = Path(__file__).resolve().parent.parent
a = argparse.ArgumentParser()
for opt in ("--readme", "--blocks", "--first", "--last", "--play", "--lab-tab"):
    a.add_argument(opt, required=True)
a.add_argument("--max-wait", default="400")
o = a.parse_args()

listing = subprocess.run(
    [sys.executable, str(skill / "scripts" / "blocks.py"), o.readme, o.blocks],
    check=True, capture_output=True, text=True,
).stdout.strip()
# only the runner's own blocks
listing = "\n".join(l for l in listing.splitlines()
                    if int(o.first) <= int(l.split(" ", 1)[0]) <= int(o.last))
# the expected output of each block, from the README text blocks
exp = []
for l in listing.splitlines():
    num = l.split(" ", 1)[0]
    f = Path(o.blocks) / f"{num}.expect"
    exp.append(f"--- block {num}:\n" + (f.read_text() if f.exists() else "(no output given: check for errors only)"))
expected = "\n".join(exp)
text = (skill / "runner.md").read_text().split("---\n", 1)[1].lstrip()
values = {
    "{README path}": str(Path(o.readme).resolve()),
    "{first}": o.first, "{last}": o.last, "{play id}": o.play,
    "{project}": str(skill.parent.parent.parent),
    "{output of blocks.py}": listing, "{expected output}": expected, "{block dir}": o.blocks,
    "{lab tab}": o.lab_tab, "{max wait}": o.max_wait,
}
for k, v in values.items():
    text = text.replace(k, v)
left = [w for w in ("{first}", "{play id}", "{block dir}", "{lab tab}") if w in text]
if left:
    sys.exit(f"unfilled: {left}")
print(text)
