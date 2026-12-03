#!/usr/bin/env python3
"""Run all five live lab items in one uninterrupted, timestamped process."""
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / ".agent/skills/iximiuz-lab/scripts"
LOGDIR = Path(__file__).resolve().parent
EVENTS = LOGDIR / "events.jsonl"
COMMANDS = LOGDIR / "commands.log"
LAST_EXIT = 0
ITEMS = {
    "01_01": ("tutorial", "introduction-to-build-pipelines-cs406bkk26-1927ae7c", 1, 12),
    "01_02": ("challenge", "introduction-to-builds-cs406bkk26-ca4c9807", 1, 10),
    "01_03": ("tutorial", "your-first-build-pipeline-cs406bkk26-d6a13106", None, None),
    "01_04": ("tutorial", "build-pipeline-as-a-code-cs406bkk26-ac868d14", 2, 2),
    "01_05": ("tutorial", "unit-testing-pipeline-cs406bkk26-59131654", 6, 6),
}
BRANCHES = {
    "01_03": "01_build_systems/03_your_first_build_pipeline",
    "01_04": "01_build_systems/04_build_pipeline_as_a_code",
    "01_05": "01_build_systems/05_unit_testing",
}


def now():
    return datetime.now(timezone.utc).isoformat()


def event(**data):
    with EVENTS.open("a") as f:
        f.write(json.dumps({"at": now(), **data}) + "\n")
        f.flush()


def run(label, args, timeout=600, check=True, redact_args=False):
    global LAST_EXIT
    start = time.monotonic()
    event(kind="step_start", label=label, command=("<redacted>" if redact_args else list(map(str, args))))
    p = subprocess.run(list(map(str, args)), cwd=ROOT, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       timeout=timeout)
    elapsed = round(time.monotonic() - start, 3)
    LAST_EXIT = p.returncode
    with COMMANDS.open("a") as f:
        f.write(f"\n[{now()}] {label} ({elapsed}s, exit {p.returncode})\n")
        f.write(p.stdout)
        f.flush()
    print(f"{label}: {elapsed:.1f}s, exit {p.returncode}", flush=True)
    event(kind="step_end", label=label, elapsed_s=elapsed, exit_code=p.returncode)
    if check and p.returncode:
        raise RuntimeError(f"{label} failed; see {COMMANDS}")
    return p.stdout


def browser(*args, check=True):
    return run("browser/" + str(args[0]), ["misu-ai-browser", *args], timeout=60, check=check)


def active_tab():
    raw = browser("tabs")
    match = re.search(r'^\* \{"id":"([A-F0-9]+)"', raw, re.M)
    if not match:
        match = re.search(r'\{"id":"([A-F0-9]+)"', raw)
    if not match:
        raise RuntimeError("Cannot find the active Misu tab")
    return match.group(1)


def eval_json(tab, code):
    raw = browser("eval", f"--tab={tab}", code).strip()
    val = json.loads(raw)
    return json.loads(val) if isinstance(val, str) else val


def open_item(item, kind, slug):
    tab = active_tab()
    url = f"https://labs.iximiuz.com/{kind}s/{slug}"
    browser("goto", f"--tab={tab}", url)
    deadline = time.monotonic() + 25
    snap = ""
    while time.monotonic() < deadline:
        snap = browser("snapshot", f"--tab={tab}", check=False)
        if item.split("_")[-1] in snap or "START AGAIN" in snap or "START TUTORIAL" in snap or "START SOLVING" in snap or "SOLVE AGAIN" in snap:
            break
        time.sleep(.5)
    before = eval_json(tab, 'JSON.stringify((await (await fetch("/api/plays")).json()).filter(p => p.tutorialName === ' + json.dumps(slug) + ' || p.challengeName === ' + json.dumps(slug) + ').map(p => ({id:p.id,createdAt:p.createdAt,running:p.running,active:p.active})))')
    latest = max(before, key=lambda p: p["createdAt"], default=None)
    finish = re.search(r'^\[(\d+)\] button "Finish the session"', snap, re.M)
    if finish:
        browser("click", f"--tab={tab}", finish.group(1))
        time.sleep(.5)
        snap = browser("snapshot", f"--tab={tab}", check=False)
    elif latest and (latest.get("active") or latest.get("running")):
        # Stop the previous lab through its visible power control and confirm DESTROY.
        power = eval_json(tab, 'JSON.stringify(document.querySelector("button:has(svg.text-red-600)")?.getAttribute("data-misu-ref")||"")')
        if not power:
            raise RuntimeError(f"Active prior play has no visible power control for {item}")
        browser("click", f"--tab={tab}", power)
        deadline = time.monotonic() + 10
        destroy_num = None
        while time.monotonic() < deadline:
            snap = browser("snapshot", f"--tab={tab}", check=False)
            m = re.search(r'^\[(\d+)\] button "DESTROY"', snap, re.M)
            if m:
                destroy_num = m.group(1)
                break
            time.sleep(.25)
        if not destroy_num:
            raise RuntimeError(f"Destroy confirmation did not appear for {item}")
        browser("click", f"--tab={tab}", destroy_num)
        deadline = time.monotonic() + 35
        while time.monotonic() < deadline:
            current = eval_json(tab, 'JSON.stringify((await (await fetch("/api/plays")).json()).find(p => p.id === ' + json.dumps(latest["id"]) + '))')
            if not current or current.get("destroyed") is True or current.get("active") is False or current.get("running") is False:
                break
            time.sleep(.5)
        else:
            raise RuntimeError(f"Prior play did not stop for {item}: {latest['id']}")
        event(kind="prior_play_destroyed", item=item, play_id=latest["id"], stopped_at=now())
        snap = browser("snapshot", f"--tab={tab}", check=False)
    btn = re.search(r'^\[(\d+)\] button "(START AGAIN|START TUTORIAL|START SOLVING|SOLVE AGAIN)"', snap, re.M)
    if not btn:
        raise RuntimeError(f"Start control missing for {item}: {snap[-700:]}")
    event(kind="item_start", item=item, page_tab=tab, url=url, prior_plays=before)
    browser("click", f"--tab={tab}", btn.group(1))
    deadline = time.monotonic() + 40
    play = None
    while time.monotonic() < deadline:
        found = eval_json(tab, 'JSON.stringify((await (await fetch("/api/plays")).json()).filter(p => p.tutorialName === ' + json.dumps(slug) + ' || p.challengeName === ' + json.dumps(slug) + ').sort((a,b)=>b.createdAt.localeCompare(a.createdAt)).slice(0,1).map(p=>({id:p.id,createdAt:p.createdAt,running:p.running})))')
        if found:
            prior = {p["id"] for p in before}
            if found[0]["id"] not in prior:
                play = found[0]
                break
        time.sleep(.5)
    if not play:
        raise RuntimeError(f"No active play appeared for {item}")
    event(kind="play_ready", item=item, play_id=play["id"], play_created_at=play["createdAt"])
    return tab, play["id"], play["createdAt"]


def terminal(tab, play, first, last, item):
    # Select the correct terminal panel. Jenkins may have been active after setup.
    label = "developer" if item in ("01_01", "01_02") else "jenkins"
    snap = browser("snapshot", f"--tab={tab}", check=False)
    terminal_button = re.search(r'^\[(\d+)\] (?:button|clickable) "' + label + r'"', snap, re.M)
    if terminal_button:
        browser("click", f"--tab={tab}", terminal_button.group(1))
    # Wait for the authenticated shell iframe, not only a stale iframe element.
    deadline = time.monotonic() + 35
    while time.monotonic() < deadline:
        src = eval_json(tab, 'JSON.stringify([...document.querySelectorAll("iframe")].map(f=>f.src).find(s=>s.includes("-shell."))||"")')
        if src and ".auth/login?token=" in src:
            break
        time.sleep(.5)
    if not src or ".auth/login?token=" not in src:
        raise RuntimeError(f"Authenticated terminal iframe did not load for {item}")
    run(f"{item}/terminal-open", [sys.executable, SKILL / "term.py", "open"], timeout=40)
    run(f"{item}/terminal-blocks-{first}-{last}", [sys.executable, SKILL / "term.py", "steps", f"/tmp/r14-blocks/{item}", first, last, tab, play, 400], timeout=470)
    return


def verify(tab, play, item):
    run(f"{item}/verify", [sys.executable, SKILL / "wait-checks.py", tab, play, "--timeout", 50], timeout=60)


def close_terminal(item):
    run(f"{item}/terminal-close", [sys.executable, SKILL / "term.py", "close"], timeout=30, check=False)


def stop_play(tab, play, item):
    """Destroy a verified playground through its visible UI and log the stop time."""
    start = time.monotonic()
    latest = eval_json(tab, 'JSON.stringify((await (await fetch("/api/plays")).json()).find(p=>p.id===' + json.dumps(play) + '))')
    if not latest or latest.get("destroyed") is True:
        return
    snap = browser("snapshot", f"--tab={tab}", check=False)
    finish = re.search(r'^\[(\d+)\] button "Finish the session"', snap, re.M)
    if finish:
        browser("click", f"--tab={tab}", finish.group(1))
    else:
        power = eval_json(tab, 'JSON.stringify(document.querySelector("button:has(svg.text-red-600)")?.getAttribute("data-misu-ref")||"")')
        if not power:
            raise RuntimeError(f"No visible power control to stop verified play {play}")
        browser("click", f"--tab={tab}", power)
        deadline = time.monotonic() + 10
        destroy_num = None
        while time.monotonic() < deadline:
            snap = browser("snapshot", f"--tab={tab}", check=False)
            m = re.search(r'^\[(\d+)\] button "DESTROY"', snap, re.M)
            if m:
                destroy_num = m.group(1)
                break
            time.sleep(.25)
        if not destroy_num:
            raise RuntimeError(f"No DESTROY confirmation to stop verified play {play}")
        browser("click", f"--tab={tab}", destroy_num)
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline:
        current = eval_json(tab, 'JSON.stringify((await (await fetch("/api/plays")).json()).find(p=>p.id===' + json.dumps(play) + '))')
        if not current or current.get("destroyed") is True or current.get("active") is False or current.get("running") is False:
            elapsed = round(time.monotonic() - start, 3)
            event(kind="play_cleanup", item=item, play_id=play, elapsed_s=elapsed, stopped_at=now())
            print(f"{item}/stop-play: {elapsed:.1f}s", flush=True)
            return
        time.sleep(.5)
    raise RuntimeError(f"Verified play did not stop: {play}")


def item_01(item, kind, slug, first, last):
    tab, play, created = open_item(item, kind, slug)
    event(kind="item_clock_start", item=item, play_id=play, started_at=created)
    terminal(tab, play, first, last, item)
    verify(tab, play, item)
    close_terminal(item)
    stop_play(tab, play, item)
    event(kind="item_verified", item=item, play_id=play, counter="see command log", verified_at=now())


def jenkins(item, cmd, *args, timeout=360, check=True):
    if cmd == "open":
        return open_jenkins(item)
    last = ""
    for attempt in range(1, 4):
        last = run(f"{item}/jenkins-{cmd}-try-{attempt}", [sys.executable, SKILL / "jenkins-ui.py", cmd, *args], timeout=timeout, check=False)
        if LAST_EXIT == 0 or cmd == "close":
            return last
        if attempt < 3:
            time.sleep(1.5)
    if check:
        raise RuntimeError(f"{item}/jenkins-{cmd} failed after 3 bounded attempts; see {COMMANDS}")
    return last


def open_jenkins(item):
    """Open the visible Jenkins panel, then seed the helper's documented tab state."""
    tab = active_tab()
    snap = ""
    deadline = time.monotonic() + 50
    pattern = re.compile(r'^\[(\d+)\] button "Jenkins"', re.M)
    while time.monotonic() < deadline:
        snap = browser("snapshot", f"--tab={tab}", check=False)
        m = pattern.search(snap)
        if m:
            browser("click", f"--tab={tab}", m.group(1))
            break
        time.sleep(.5)
    else:
        raise RuntimeError(f"Visible Jenkins panel did not load for {item}")

    origin = ""
    deadline = time.monotonic() + 60
    js = ('const s=[...document.querySelectorAll("iframe")].map(f=>f.src).find(s=>/-[0-9a-f]+\\.node/.test(s)&&!s.includes("-shell."))||"";'
          'JSON.stringify(s?new URL(s).origin:"")')
    while time.monotonic() < deadline:
        origin = eval_json(tab, js)
        if origin:
            break
        time.sleep(.5)
    if not origin:
        raise RuntimeError(f"Jenkins iframe origin did not load for {item}")
    lab_url = eval_json(tab, "JSON.stringify(location.href)")
    opened = browser("open", origin + "/")
    mt = re.search(r'"tab"\s*:\s*"([A-F0-9]+)"', opened)
    if not mt:
        raise RuntimeError(f"Jenkins browser tab did not open for {item}")
    jtab = mt.group(1)
    state = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "iximiuz-jenkins"
    state.write_text(f"{jtab} {origin} {lab_url}")
    deadline = time.monotonic() + 50
    logged_in = False
    while time.monotonic() < deadline:
        snap = browser("snapshot", f"--tab={jtab}", check=False)
        if "Sign in" in snap:
            run(f"{item}/jenkins-login", ["misu-ai-browser", "form", f"--tab={jtab}", "1=admin", "2=admin", "--submit=4"], timeout=20, redact_args=True)
            time.sleep(.5)
        elif "New Item" in snap:
            logged_in = True
            break
        time.sleep(.5)
    if not logged_in:
        raise RuntimeError(f"Jenkins sign-in or dashboard did not load for {item}")
    event(kind="jenkins_ready", item=item, tab_id=jtab, origin=origin, ready_at=now())
    print(f"{item}/jenkins-open: visible panel ready", flush=True)
    return jtab


def item_03():
    item, kind, slug = "01_03", *ITEMS["01_03"][:2]
    tab, play, created = open_item(item, kind, slug)
    event(kind="item_clock_start", item=item, play_id=play, started_at=created)
    jenkins(item, "open")
    jenkins(item, "freestyle", "myapp-build", BRANCHES[item])
    jenkins(item, "build", "myapp-build")
    terminal(tab, play, 1, 1, item)
    jenkins(item, "shell", "myapp-build", "go build -o main main.go")
    jenkins(item, "build", "myapp-build")
    run(f"{item}/terminal-block-4", [sys.executable, SKILL / "term.py", "steps", f"/tmp/r14-blocks/{item}", 4, 4, tab, play, 400], timeout=470)
    verify(tab, play, item)
    jenkins(item, "close", check=False)
    close_terminal(item)
    stop_play(tab, play, item)
    event(kind="item_verified", item=item, play_id=play, verified_at=now())


def item_04():
    item = "01_04"
    kind, slug, first, last = ITEMS[item]
    tab, play, created = open_item(item, kind, slug)
    event(kind="item_clock_start", item=item, play_id=play, started_at=created)
    jenkins(item, "open")
    jenkins(item, "pipeline", "myapp-build-pipeline", BRANCHES[item])
    jenkins(item, "start-build", "myapp-build-pipeline", "1")
    jenkins(item, "multibranch", "myapp-multibranch", timeout=300)
    jenkins(item, "wait-build", "myapp-build-pipeline", "1", "330", timeout=350)
    terminal(tab, play, first, last, item)
    jenkins(item, "wait-build", "myapp-multibranch/job/01_build_systems%252F04_build_pipeline_as_a_code", "1", "330", timeout=350)
    jenkins(item, "wait-build", "myapp-multibranch/job/01_build_systems%252F05_unit_testing", "1", "330", timeout=350)
    verify(tab, play, item)
    jenkins(item, "close", check=False)
    close_terminal(item)
    stop_play(tab, play, item)
    event(kind="item_verified", item=item, play_id=play, verified_at=now())


def item_05():
    item = "01_05"
    kind, slug, first, last = ITEMS[item]
    tab, play, created = open_item(item, kind, slug)
    event(kind="item_clock_start", item=item, play_id=play, started_at=created)
    jenkins(item, "open")
    # 01_05 has a new Jenkins instance, so make the known pipeline job first.
    jenkins(item, "pipeline", "myapp-build-pipeline", BRANCHES[item])
    jenkins(item, "build", "myapp-build-pipeline")
    terminal(tab, play, first, last, item)
    verify(tab, play, item)
    jenkins(item, "close", check=False)
    close_terminal(item)
    stop_play(tab, play, item)
    event(kind="item_verified", item=item, play_id=play, verified_at=now())


def main():
    LOGDIR.mkdir(parents=True, exist_ok=True)
    wall_start = time.monotonic()
    event(kind="round_start", round=14, items=list(ITEMS))
    # Split each README once before the live run.
    readmes = {
        "01_01": "01_build_systems/01_understanding_build_fundamentals/README.md",
        "01_02": "01_build_systems/02_introduction_to_the_build_process/README.md",
        "01_03": "01_build_systems/03_your_first_build_pipeline/README.md",
        "01_04": "01_build_systems/04_build_pipeline_as_a_code/README.md",
        "01_05": "01_build_systems/05_unit_testing/README.md",
    }
    for item, path in readmes.items():
        run(f"prepare/{item}/blocks", [sys.executable, SKILL / "blocks.py", ROOT / path, f"/tmp/r14-blocks/{item}"])
    item_01("01_01", *ITEMS["01_01"][:2], 1, 12)
    item_01("01_02", *ITEMS["01_02"][:2], 1, 10)
    item_03()
    item_04()
    item_05()
    elapsed = round(time.monotonic() - wall_start, 3)
    event(kind="round_end", round=14, elapsed_s=elapsed, finished_at=now())
    print(f"ROUND14_DONE elapsed={elapsed:.1f}s", flush=True)


def preflight():
    expected = {"01_01": (12, 1, 12), "01_02": (10, 1, 10), "01_03": (4, 1, 4),
                "01_04": (4, 2, 2), "01_05": (8, 6, 6)}
    for item, (count, first, last) in expected.items():
        folder = Path(f"/tmp/r14-blocks/{item}")
        blocks = sorted(folder.glob("[0-9][0-9].sh"))
        if len(blocks) != count or not (folder / f"{first:02d}.sh").exists() or not (folder / f"{last:02d}.sh").exists():
            raise RuntimeError(f"{item} block plan mismatch: found {len(blocks)} blocks")
    if len(ITEMS["01_04"]) != 4 or len(ITEMS["01_05"]) != 4:
        raise RuntimeError("01_04 or 01_05 item tuple is invalid")
    if len(BRANCHES) != 3 or ITEMS["01_03"][2:] != (None, None):
        raise RuntimeError("Jenkins branch or 01_03 block plan is invalid")
    print("PREFLIGHT_OK items=5 checks=13 ranges=01_01:1-12,01_02:1-10,01_03:1+4,01_04:2,01_05:6")


if __name__ == "__main__":
    try:
        if len(sys.argv) == 2 and sys.argv[1] == "--preflight":
            preflight()
        else:
            main()
    except Exception as exc:
        event(kind="round_abort", error=str(exc), traceback=repr(exc))
        print(f"ROUND14_ABORT {exc}", file=sys.stderr, flush=True)
        raise
