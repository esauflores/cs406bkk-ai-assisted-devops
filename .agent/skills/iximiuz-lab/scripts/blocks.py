"""Split a README into numbered command blocks.

Usage: python3 blocks.py README.md OUT_DIR
Writes OUT_DIR/01.sh, 02.sh, ... (one per ```sh block, in order, also
indented blocks in lists) and prints one line per block: number, the step
heading above it, the first command. When ```text blocks follow a sh block
(before the next sh block or heading), it also writes NN.expect with their
text: the output that the README expects.
"""
import re
import sys
from pathlib import Path

readme, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
# A fenced block may be indented (inside a list item); its indent is removed.
pattern = r"^(#{2,3} [^\n]+)$|^([ \t]*)```(sh|text)\n(.*?)^\2```"
step, n, expect, cur = None, 0, [], False  # cur: a sh block of this step is open


def dedent(ind, text):
    return "".join(l[len(ind):] if l.startswith(ind) else l
                   for l in text.splitlines(keepends=True))


def flush():
    if cur and expect:
        (out / f"{n:02d}.expect").write_text("\n".join(expect))


for m in re.finditer(pattern, readme.read_text(), re.M | re.S):
    if m.group(1):
        flush()
        expect, cur = [], False
        step = m.group(1).lstrip("# ")
        continue
    body = dedent(m.group(2), m.group(4))
    if m.group(3) == "text":
        if cur:
            expect.append(body.rstrip("\n"))
        continue
    flush()
    expect, cur = [], True
    n += 1
    (out / f"{n:02d}.sh").write_text(body)
    print(f"{n:02d} | {step} | {body.splitlines()[0]}")
flush()
