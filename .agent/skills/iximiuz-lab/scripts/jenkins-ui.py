#!/usr/bin/env python3
"""Do the Jenkins UI steps of an item README in one call each.

The course makes jobs by hand in the Jenkins web UI. This script clicks
through the same UI pages with misu-ai-browser, so the user can watch,
and checks the result of each step.

Usage (python3 jenkins-ui.py CMD ...):
  open                     On the lab page (current tab): click its
                           Jenkins tab, open Jenkins as its own Brave tab
                           and sign in as admin/admin. The lab tab stays
                           current.
  freestyle JOB BRANCH     New Freestyle job: Git, the course repository,
                           Branch Specifier */BRANCH. Save.
  shell JOB COMMAND        Freestyle job: tick "Set up Go programming
                           language tools", add an Execute shell step with
                           COMMAND, save, and check config.xml.
  pipeline JOB BRANCH      New Pipeline job: Pipeline script from SCM, Git,
                           the course repository, */BRANCH, Jenkinsfile.
  multibranch JOB          New Multibranch Pipeline job with a Git source
                           (the course repository). Save; print the
                           sub-jobs after the branch indexing.
  build JOB [GREP]         Click Build Now, wait for the build, print the
                           number, the result, the cause and the console
                           lines that match GREP (a regex; default: the
                           checkout, commit, `+ ` and Finished lines).
  wait-build JOB N [SEC]   Wait (default 330 s) for build N to start by
                           itself (for example from pollSCM) and finish.
  start-build JOB N        Start build N without waiting for its result.
                           If build N exists, leave it running.
  close                    Close the Jenkins tab.

State: $XDG_RUNTIME_DIR/iximiuz-jenkins (the tab ID and the base URL).
Commands other than close report their elapsed time on stderr.
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

REPO = "https://github.com/esauflores/cs406bkk-ai-assisted-devops.git"
STATE = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "iximiuz-jenkins"
CONSOLE = r"Checking out Revision|Commit message|^\+ |Stage \"|Finished:|^ok |FAIL"


def mb(*args, check=True):
    r = subprocess.run(["misu-ai-browser", *args], capture_output=True, text=True)
    if check and r.returncode:
        sys.exit(f"misu-ai-browser {args[0]}: {r.stderr.strip() or r.stdout.strip()}")
    return r.stdout.strip()


def state():
    if not STATE.exists():
        sys.exit("no Jenkins tab: run `jenkins-ui.py open` on the lab page first")
    tab, url = STATE.read_text().split()[:2]
    return tab, url


def back_to_lab():
    """misu-ai-browser makes the last tab used the current one: go back to the lab."""
    parts = STATE.read_text().split() if STATE.exists() else []
    if len(parts) > 2:
        mb("open", parts[2], check=False)


def j(*args, check=True):
    tab, _ = state()
    return mb(args[0], f"--tab={tab}", *args[1:], check=check)


def ev(code):
    out = j("eval", code)
    v = json.loads(out) if out.startswith('"') else out
    try:
        return json.loads(v) if isinstance(v, str) and v[:1] in "[{" else v
    except ValueError:
        return v


def goto(path):
    _, url = state()
    j("goto", url + path)
    j("snapshot")  # wait until the page is ready before a fill


def control(pattern, wait=0):
    """Number of the first snapshot control whose line matches pattern."""
    deadline = time.monotonic() + wait
    while True:
        for line in j("snapshot").splitlines():
            m = re.match(r"\[(\d+)\] (.*)", line)
            if m and re.search(pattern, m.group(2)):
                return m.group(1)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            sys.exit(f"no control matches {pattern!r}")
        time.sleep(min(0.5, remaining))


def new_item(name, kind_text, kind_value):
    goto("/view/all/newJob")
    j("fill", name, control(r'textbox\(text\) "Enter an item name"', wait=8))
    j("click", f"text:{kind_text}")
    got = ev('JSON.stringify({name: document.querySelector("#name").value,'
             ' kind: [...document.querySelectorAll("input[type=radio]")]'
             '.filter(r => r.checked).map(r => r.value)})')
    if got["name"] != name or not any(v.endswith(kind_value) for v in got["kind"]):
        sys.exit(f"New Item form is wrong: {got}")
    j("click", "#ok-button")
    time.sleep(2)


def save():
    j("click", "text:Save")
    time.sleep(1)


def config(job):
    return ev(f'await (await fetch("/job/{job}/config.xml")).text()')


def cmd_open():
    lab = json.loads(mb("eval", "location.href"))
    n = None
    for line in mb("snapshot").splitlines():
        m = re.match(r'\[(\d+)\] button "Jenkins"', line)
        if m:
            n = m.group(1)
    if not n:
        sys.exit("no Jenkins tab button on the current page: open the lab page first")
    mb("click", n)
    iframe = ('JSON.stringify([...document.querySelectorAll("iframe")]'
              '.map(f => f.src).find(s => /-[0-9a-f]+\\.node/.test(s)'
              ' && !s.includes("-shell.")) || "")')
    deadline = time.monotonic() + 15
    src = ""
    while not src and time.monotonic() < deadline:
        src = json.loads(json.loads(mb("eval", iframe)))
        if not src:
            time.sleep(0.5)
    if not src:
        sys.exit("no Jenkins iframe on the lab page")
    url = re.match(r"https://[^/]+", src).group(0)
    tab = json.loads(mb("open", url + "/").splitlines()[0])["tab"]
    STATE.write_text(f"{tab} {url} {lab}")
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        snapshot = j("snapshot")
        if "Sign in" in snapshot:
            j("form", "1=admin", "2=admin", "--submit=4")
            break
        if "New Item" in snapshot:
            break
        time.sleep(0.5)
    else:
        sys.exit("Jenkins dashboard or sign-in form did not appear")
    print(f"Jenkins tab {tab}: {url}/ (signed in as admin)")


def cmd_freestyle(job, branch):
    new_item(job, "Freestyle project", "FreeStyleProject")
    j("click", 'label[for="radio-block-1"]')  # Source Code Management > Git
    time.sleep(1)
    j("fill", REPO, control(r'textbox\(text\) "_\.url"'))
    j("fill", f"*/{branch}", control(r'textbox\(text\) "_\.name" value="\*/master"'))
    save()
    c = config(job)
    ok = REPO in c and f"*/{branch}" in c
    print(f"{job}: Freestyle job, Git {'and branch saved' if ok else 'NOT saved: check the form'}")
    sys.exit(0 if ok else 1)


def cmd_shell(job, command):
    goto(f"/job/{job}/configure")
    if "<goVersion>" not in config(job):
        j("click", control(r'checkbox "Set up Go programming language tools"'))
    j("click", control(r'button "Add build step"'))
    j("click", control(r'button "Execute shell"'))
    time.sleep(1)
    j("click", ".CodeMirror")  # setValue() is not saved: type the text
    j("type", command)
    save()
    c = config(job)
    got = re.findall(r"<command>([\s\S]*?)</command>", c)
    go = re.findall(r"<goVersion>(.*?)</goVersion>", c)
    print(f"{job}: Go {go}, shell commands {got}")
    sys.exit(0 if command in got else 1)


def cmd_pipeline(job, branch):
    new_item(job, "Pipeline", "WorkflowJob")
    j("select", control(r'select "" value="Pipeline script"'), "Pipeline script from SCM")
    j("select", control(r'select "" value="None" options=\["None","Git"\]'), "Git")
    j("fill", REPO, control(r'textbox\(text\) "_\.url"'))
    j("fill", f"*/{branch}", control(r'textbox\(text\) "_\.name"'))
    save()
    c = config(job)
    ok = REPO in c and f"*/{branch}" in c and "<scriptPath>Jenkinsfile</scriptPath>" in c
    print(f"{job}: Pipeline job from SCM {'saved' if ok else 'NOT saved: check the form'}")
    sys.exit(0 if ok else 1)


def cmd_multibranch(job):
    new_item(job, "Multibranch Pipeline", "WorkflowMultiBranchProject")
    j("click", control(r'button "Add source"'))
    j("click", control(r'button "Git"'))
    time.sleep(1)
    j("fill", REPO, control(r'textbox\(text\) "_\.remote"'))
    save()
    for _ in range(36):
        time.sleep(5)
        jobs = ev(f'JSON.stringify((await (await fetch("/job/{job}/api/json?tree=jobs[name,color]")).json()).jobs)')
        if jobs:
            break
    print(f"{job}: sub-jobs {[x['name'] + ' ' + x['color'] for x in jobs or []]}")
    sys.exit(0 if jobs else 1)


def read_build(code):
    """Retry a transient read without issuing another build request."""
    for attempt in range(3):
        try:
            return ev(code)
        except SystemExit as error:
            if attempt == 2 or not re.search(r"Failed to fetch|Jenkins HTTP 5\d\d", str(error)):
                raise
            time.sleep(1)


def last(job):
    return read_build(
        f'JSON.stringify(await fetch("/job/{job}/lastBuild/api/json?tree=number,result,building,'
        'actions[causes[shortDescription]]").then(r => {'
        'if (r.status === 404) return {};'
        'if (!r.ok) throw Error("Jenkins HTTP " + r.status);'
        'return r.json(); }))'
    )


def report(job, b, grep):
    causes = [c["shortDescription"] for a in b.get("actions", []) for c in (a or {}).get("causes", [])]
    print(f"{job} #{b['number']}: {b['result']} ({'; '.join(causes)})")
    text = read_build(
        f'await fetch("/job/{job}/{b["number"]}/consoleText").then(r => {{'
        'if (!r.ok) throw Error("Jenkins HTTP " + r.status);'
        'return r.text(); })'
    )
    print("\n".join(l for l in text.splitlines() if re.search(grep, l)))
    sys.exit(0 if b["result"] == "SUCCESS" else 1)


def wait_build(job, n, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        b = last(job)
        if b.get("number", 0) >= n and not b.get("building"):
            return b
        time.sleep(max(0, min(2, end - time.monotonic())))
    sys.exit(f"{job}: no finished build #{n} after {seconds} s")


def start_build(job):
    goto(f"/job/{job}/")
    j("click", "text:Build Now")


def cmd_start_build(job, expected):
    n = int(expected)
    previous = last(job).get("number", 0)
    if n < 1 or previous not in (n - 1, n):
        sys.exit(f"{job}: expected build #{n}, last build is #{previous}")
    if previous == n - 1:
        start_build(job)
    print(f"{job}: build #{n} requested or already present")


def cmd_build(job, grep=CONSOLE):
    n = last(job).get("number", 0) + 1
    start_build(job)
    report(job, wait_build(job, n, 300), grep)


def cmd_wait_build(job, n, seconds="330"):
    report(job, wait_build(job, int(n), float(seconds)), CONSOLE)


if __name__ == "__main__":
    cmds = {"open": cmd_open, "freestyle": cmd_freestyle, "shell": cmd_shell,
            "pipeline": cmd_pipeline, "multibranch": cmd_multibranch,
            "build": cmd_build, "start-build": cmd_start_build, "wait-build": cmd_wait_build}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds | {"close": 0}:
        sys.exit(__doc__)
    if sys.argv[1] == "close":
        j("close-tab", check=False)
        STATE.unlink(missing_ok=True)
    else:
        command = sys.argv[1]
        start = time.monotonic()
        try:
            cmds[command](*sys.argv[2:])
        finally:
            print(f"Jenkins {command}: {time.monotonic() - start:.2f} s", file=sys.stderr)
            back_to_lab()
