"""Split a README into numbered command blocks.

Usage: python3 blocks.py README.md OUT_DIR
Writes OUT_DIR/01.sh, 02.sh, ... (one per ```sh block, in order) and prints
one line per block: number, the step heading above it, the first command.
"""
import re
import sys
from pathlib import Path

readme, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
step, n = None, 0
pattern = r"^(#{2,3} [^\n]+)$|^```sh\n(.*?)^```"
for m in re.finditer(pattern, readme.read_text(), re.M | re.S):
    if m.group(1):
        step = m.group(1).lstrip("# ")
        continue
    n += 1
    (out / f"{n:02d}.sh").write_text(m.group(2))
    print(f"{n:02d} | {step} | {m.group(2).splitlines()[0]}")
