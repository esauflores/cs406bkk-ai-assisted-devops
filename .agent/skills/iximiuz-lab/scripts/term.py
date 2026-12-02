"""Drive the playground terminal as text: paste whole blocks, read the screen.

The lab page shows the terminal in a cross-origin iframe, which page scripts
cannot reach. `open` loads that terminal as its own Brave tab; there, a
script can paste into xterm and read its rows as text.

Usage (python3 term.py CMD ...):
  open                 On the lab page (current tab): open its terminal as a
                       tab and save the tab ID. Open the lab's terminal tab
                       in the page first, so its iframe has signed in.
  run FILE|-           Paste the block in one paste, then press Enter.
                       After each heredoc (cat > F <<'EOF'), it adds
                       `echo 'MD5  F' | md5sum -c -`: the screen then shows
                       `F: OK`, or `F: FAILED` when the file differs.
  wait [SECONDS]       Wait until the prompt comes back (default 120 s),
                       then print the screen. Exit 1 on timeout (a server
                       in the foreground never gives the prompt back).
  read                 Print the screen.
  key KEY              Send a key to the terminal tab (Enter, ctrl+c, ...).
  close                Close the terminal tab and bring the lab page back
                       to the front, so the user can see it and click
                       COMPLETE. Run it at the end of every test.

Each `run` starts with `clear`, so the screen shows only that block.
The screen holds about 40 rows; longer output shows only its end.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

STATE = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "iximiuz-term-tab"
LAB = STATE.with_name("iximiuz-lab-url")
PROMPT = re.compile(r"^\S+@\S+:\S*\$\s*$")


def browser(*args):
    r = subprocess.run(["misu-ai-browser", *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"misu-ai-browser {args[0]}: {r.stderr.strip() or r.stdout.strip()}")
    return r.stdout.strip()


def tab():
    if not STATE.exists():
        sys.exit("no terminal tab: run `term.py open` on the lab page first")
    return STATE.read_text().strip()


def js(code):
    out = browser("eval", f"--tab={tab()}", code)
    return json.loads(out) if out.startswith('"') else out


def screen():
    return js('document.querySelector(".xterm-rows").innerText.trimEnd()')


def with_md5_checks(text):
    out, name, body = [], None, []
    for line in text.splitlines():
        out.append(line)
        m = re.search(r"cat > (\S+) <<'EOF'$", line)
        if name is None and m:
            name, body = m.group(1), []
        elif name is not None:
            if line == "EOF":
                digest = hashlib.md5("".join(l + "\n" for l in body).encode()).hexdigest()
                out.append(f"echo '{digest}  {name}' | md5sum -c -")
                name = None
            else:
                body.append(line)
    return "\n".join(out)


def cmd_open():
    src = browser("eval", 'JSON.stringify([...document.querySelectorAll("iframe")]'
                  '.map(f => f.src).find(s => s.includes("-shell.")) || "")')
    src = json.loads(json.loads(src))
    if not src:
        sys.exit("no terminal iframe on this page: open the lab's terminal tab first")
    origin = re.match(r"https://[^/]+", src).group(0)
    LAB.write_text(json.loads(browser("eval", "location.href")))
    info = json.loads(browser("open", origin + "/").splitlines()[0])
    STATE.write_text(info["tab"])
    time.sleep(2)
    print(f"terminal tab {info['tab']}: {origin}/")
    print(screen())


def cmd_run(path):
    text = sys.stdin.read() if path == "-" else Path(path).read_text()
    text = "clear\n" + with_md5_checks(text).rstrip("\n")
    js(
        "const ta = document.querySelector('.xterm-helper-textarea'); ta.focus();"
        "const dt = new DataTransfer(); dt.setData('text/plain', " + json.dumps(text) + ");"
        "ta.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true}));"
        "'ok'"
    )
    browser("key", f"--tab={tab()}", "Enter")
    print(f"pasted {len(text.splitlines())} lines")


def cmd_wait(seconds=120):
    time.sleep(1.5)
    end = time.time() + float(seconds)
    while True:
        s = screen()
        last = s.splitlines()[-1] if s else ""
        if PROMPT.match(last):
            print(s)
            return
        if time.time() > end:
            print(s)
            sys.exit(f"timeout after {seconds} s: the prompt did not come back")
        time.sleep(3)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    c, rest = sys.argv[1], sys.argv[2:]
    if c == "open":
        cmd_open()
    elif c == "run":
        cmd_run(rest[0] if rest else "-")
    elif c == "wait":
        cmd_wait(*rest)
    elif c == "read":
        print(screen())
    elif c == "close":
        browser("close-tab", f"--tab={tab()}")
        STATE.unlink()
        if LAB.exists():
            print(browser("open", LAB.read_text().strip()).splitlines()[1])
    elif c == "key":
        browser("key", f"--tab={tab()}", rest[0])
    else:
        sys.exit(__doc__)
