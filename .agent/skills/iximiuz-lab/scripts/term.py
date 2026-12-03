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
                       then print the screen. When a server in the
                       foreground shows its ready line (see READY), print
                       the screen and "server ready", and exit 2, when the
                       screen then stays the same for 3 s:
                       the prompt does not come back while it runs.
                       Exit 1 on timeout.
  steps DIR FIRST LAST LAB_TAB PLAY [SECONDS] [LINES]
                       Run blocks FIRST..LAST of DIR (from blocks.py) in
                       one call: for each block, run it, wait (SECONDS,
                       default 400), read the checks (while a foreground
                       server still runs, and after the last block), stop
                       that server with ctrl+c,
                       and print a short report: the state, the time, the
                       last LINES lines (default 12) and the checks that
                       changed. Use it in place of run + wait + checks.
                       A server in the foreground keeps the run terminal
                       busy; a second (check) terminal sends curl to it.
                       The server stops before the next block (port 4444);
                       the last block's server keeps running.
  read                 Print the screen.
  key KEY              Send a key to the terminal tab (Enter, ctrl+c, ...).
  close                Close the terminal tabs (run and check) and bring the lab page back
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
CHECK = STATE.with_name("iximiuz-term-check")  # the second terminal: curl while a server runs
USE = None  # a tab ID that overrides the run terminal for one call
TOKEN = None  # the end marker of the last block that `run` pasted
PROMPT = re.compile(r"^\S+@\S+:\S*\$\s*$")
# Ready lines of foreground servers in this course (Go, Sinatra/WEBrick, ...).
READY = re.compile(r"has taken the stage|Server started on port|Server#start|[Ll]istening on|Started .*server", re.M)


def browser(*args):
    r = subprocess.run(["misu-ai-browser", *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"misu-ai-browser {args[0]}: {r.stderr.strip() or r.stdout.strip()}")
    return r.stdout.strip()


def tab():
    if USE:
        return USE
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
    CHECK.unlink(missing_ok=True)  # a check tab of an earlier lab is stale
    time.sleep(2)
    print(f"terminal tab {info['tab']}: {origin}/")
    print(screen())


def cmd_run(path):
    cmd_run_text(sys.stdin.read() if path == "-" else Path(path).read_text())


def cmd_run_text(text):
    global TOKEN
    TOKEN = hashlib.md5(f"{time.time()}{text}".encode()).hexdigest()[:8]
    # the end marker shows when the block ends (not for a foreground server)
    text = "clear\n" + with_md5_checks(text).rstrip("\n") + f"\necho __END_\"\"{TOKEN}__"
    js(
        "const ta = document.querySelector('.xterm-helper-textarea'); ta.focus();"
        "const dt = new DataTransfer(); dt.setData('text/plain', " + json.dumps(text) + ");"
        "ta.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true}));"
        "'ok'"
    )
    browser("key", f"--tab={tab()}", "Enter")
    print(f"pasted {len(text.splitlines())} lines")


def wait_for(seconds=120):
    """Return ("prompt" | "ready" | "timeout", screen).

    After `run`, the block ends with an end marker: the prompt counts only
    after the marker shows, so an old prompt on the screen does not count.
    """
    time.sleep(0.3)
    end = time.time() + float(seconds)
    while True:
        s = screen()
        last = s.splitlines()[-1] if s else ""
        done = TOKEN is None or f"__END_{TOKEN}__" in s
        if done and PROMPT.match(last):
            return "prompt", s
        if READY.search(s) and s == (time.sleep(1.5) or screen()):
            # the ready line shows and the screen stays the same, with no prompt
            return "ready", s
        if time.time() > end:
            return "timeout", s
        time.sleep(0.5)


def cmd_wait(seconds=120):
    how, s = wait_for(seconds)
    print(s)
    if how == "ready":
        print("server ready: it runs in the foreground; push ctrl+c to stop it")
        sys.exit(2)
    if how == "timeout":
        sys.exit(f"timeout after {seconds} s: the prompt did not come back")


def checks(lab_tab, play):
    out = browser("eval", f"--tab={lab_tab}",
                  'JSON.stringify((await (await fetch("/api/plays/' + play + '/tasks")).json())'
                  '.map(t => t.name + "=" + t.status))')
    return json.loads(json.loads(out))


def check_tab():
    """The check terminal: a second shell on the same machine (like the + button)."""
    if CHECK.exists():
        return CHECK.read_text().strip()
    origin = re.match(r"https://[^/]+", browser("eval", f"--tab={tab()}", "location.href").strip('"')).group(0)
    # `open` reuses a tab on the same site, so open a blank tab, then go there.
    t = json.loads(browser("open", "about:blank").splitlines()[0])["tab"]
    browser("goto", f"--tab={t}", origin + "/")
    CHECK.write_text(t)
    time.sleep(2)
    return t


def curl_check(url="localhost:4444"):
    """Run curl in the check terminal while the server holds the run terminal."""
    global USE
    USE = check_tab()
    try:
        cmd_run_text(f"curl -s -m 5 -w '\\nHTTP %{{http_code}}\\n' {url}")
        _, s = wait_for(15)
    finally:
        USE = None
    return [l for l in s.splitlines() if l.strip() and not PROMPT.match(l)
            and "curl -s" not in l and "__END_" not in l]


def cmd_steps(block_dir, first, last, lab_tab, play, seconds=400, lines=12):
    """Run blocks FIRST..LAST of BLOCK_DIR; print one short report per block.

    The run terminal runs the blocks. When a block starts a server in the
    foreground, the check terminal sends curl to it. The server stops
    (ctrl+c) before the next block, which may need port 4444; the server of
    the last block keeps running.
    """
    global TOKEN
    before = checks(lab_tab, play)
    print("checks at start: " + " ".join(before))
    t0 = time.time()
    busy = False  # a server holds the run terminal
    for n in range(int(first), int(last) + 1):
        f = Path(block_dir) / f"{n:02d}.sh"
        t = time.time()
        if busy:
            browser("key", f"--tab={tab()}", "ctrl+c")
            TOKEN = None  # after ctrl+c the end marker may not print
            wait_for(15)
            busy = False
        cmd_run(str(f))
        how, s = wait_for(seconds)
        reply = []
        if how == "ready":
            busy = True
            reply = curl_check()
        # read the checks while a foreground server still runs, and after the
        # last block; other blocks report their changes with the next read
        read = how == "ready" or n == int(last)
        now = checks(lab_tab, play) if read else before
        rows = [l for l in s.splitlines() if l.strip() and not PROMPT.match(l) and "__END_" not in l]
        failed = [l for l in rows if l.endswith(": FAILED")]
        state = {"prompt": "done",
                 "ready": "server ready (" + ("keeps running" if n == int(last) else "stops before the next block") + ")",
                 "timeout": f"TIMEOUT after {seconds} s"}[how]
        if failed:
            state += ", FILE FAILED"
        changed = [c for c in now if c not in before]
        print(f"\n== block {n:02d}: {state}, {time.time() - t:.0f} s")
        print("\n".join(rows[-int(lines):]))
        if reply:
            print("curl in the check terminal: " + " | ".join(reply[-3:]))
        if read:
            print("checks changed: " + (" ".join(changed) if changed else "none"))
        before = now
    print(f"\nchecks at end: {' '.join(before)}  (total {time.time() - t0:.0f} s)")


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
    elif c == "steps":
        cmd_steps(*rest)
    elif c == "read":
        print(screen())
    elif c == "close":
        if CHECK.exists():
            browser("close-tab", f"--tab={CHECK.read_text().strip()}")
            CHECK.unlink()
        browser("close-tab", f"--tab={tab()}")
        STATE.unlink()
        if LAB.exists():
            print(browser("open", LAB.read_text().strip()).splitlines()[1])
    elif c == "key":
        browser("key", f"--tab={tab()}", rest[0])
    else:
        sys.exit(__doc__)
