#!/usr/bin/env python3
"""Measure Claude Code runners or one Codex runner.

Usage:
  python3 runner-metrics.py [--session DIR] [--match TEXT] [--main] [--usd-per-mtok P] [--csv FILE]
  python3 runner-metrics.py --codex-json FILE

--main adds a row for the session itself (the orchestrator).

DIR is the session folder, for example
~/.claude/projects/-home-esauflores-Projects/<session id>. The default is
the newest session folder that has a `subagents` folder.

For each subagent (agent-*.jsonl with its .meta.json), it prints:
  description, model, messages, tokens in (input, cache write, cache read),
  tokens out, cost index, wall time.

Cost index = input + 1.25 * cache write + 0.1 * cache read + 5 * output,
in "input-token units": the price ratios of Anthropic models. With
--usd-per-mtok (the model's input price in USD for 1M tokens), it also
gives USD. With --csv, it appends the rows to FILE.
"""
import argparse, csv, glob, json, os
from datetime import datetime

W = {"input_tokens": 1, "cache_creation_input_tokens": 1.25,
     "cache_read_input_tokens": 0.1, "output_tokens": 5}


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def measure(path):
    msgs, times = {}, []
    for line in open(path):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("timestamp"):
            times.append(ts(d["timestamp"]))
        m = d.get("message")
        if isinstance(m, dict) and "usage" in m:
            msgs[m.get("id") or len(msgs)] = (m.get("model"), m["usage"])  # last record of a message wins
    t = {k: sum(u.get(k, 0) or 0 for _, u in msgs.values()) for k in W}
    model = next((mo for mo, _ in msgs.values() if mo), "?")
    wall = (max(times) - min(times)).total_seconds() if times else 0
    return model, len(msgs), t, wall


def codex_usage(path):
    usage = None
    with open(path) as stream:
        for line in stream:
            event = json.loads(line)
            if event["type"] == "turn.completed":
                usage = event["usage"]
            elif event["type"] == "turn.failed":
                raise ValueError("Codex reported a failed turn")
    if usage is None:
        raise ValueError("Codex log has no completed turn")
    return usage


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--session")
    a.add_argument("--match", default="", help="only descriptions that contain this text")
    a.add_argument("--usd-per-mtok", type=float)
    a.add_argument("--csv")
    a.add_argument("--codex-json", help="read the usage from one codex exec --json run")
    a.add_argument("--main", action="store_true",
                   help="also measure the session itself (the orchestrator)")
    o = a.parse_args()
    if o.codex_json:
        if o.session or o.match or o.main or o.csv or o.usd_per_mtok is not None:
            a.error("--codex-json takes only the Codex log file")
        try:
            print(json.dumps(codex_usage(o.codex_json), sort_keys=True))
        except (OSError, ValueError, KeyError) as error:
            a.error(str(error))
        return
    if not o.session:
        root = os.path.expanduser("~/.claude/projects")
        dirs = glob.glob(f"{root}/*/*/subagents")
        o.session = os.path.dirname(max(dirs, key=os.path.getmtime))
    rows = []
    files = sorted(glob.glob(f"{o.session}/subagents/agent-*.jsonl"), key=os.path.getmtime)
    if o.main and os.path.exists(o.session + ".jsonl"):
        files.append(o.session + ".jsonl")
    for f in files:
        meta = {}
        mf = f[:-6] + ".meta.json"
        if os.path.exists(mf):
            meta = json.load(open(mf))
        if f == o.session + ".jsonl":
            desc = "orchestrator (this session)"
        else:
            desc = meta.get("description", os.path.basename(f))
            if o.match not in desc:
                continue
        model, n, t, wall = measure(f)
        idx = sum(W[k] * t[k] for k in W)
        rows.append({"description": desc, "model": model, "messages": n,
                     "in": t["input_tokens"], "cache_write": t["cache_creation_input_tokens"],
                     "cache_read": t["cache_read_input_tokens"], "out": t["output_tokens"],
                     "cost_index": round(idx),
                     "usd": round(idx * o.usd_per_mtok / 1e6, 4) if o.usd_per_mtok else "",
                     "wall_s": round(wall)})
    cols = ["description", "model", "messages", "in", "cache_write", "cache_read",
            "out", "cost_index", "usd", "wall_s"]
    if rows:
        tot = {c: sum(r[c] for r in rows) for c in cols[2:] if c != "usd"}
        tot.update(description="TOTAL", model="", usd=round(sum(r["usd"] or 0 for r in rows), 4) if o.usd_per_mtok else "")
        w = [max(len(str(c)), *(len(str(r[c])) for r in rows + [tot])) for c in cols]
        line = lambda r: "  ".join(str(r[c]).ljust(x) if i < 2 else str(r[c]).rjust(x) for i, (c, x) in enumerate(zip(cols, w)))
        print(line({c: c for c in cols}))
        for r in rows + [tot]:
            print(line(r))
    if o.csv and rows:
        new = not os.path.exists(o.csv)
        with open(o.csv, "a", newline="") as fh:
            wr = csv.DictWriter(fh, fieldnames=["session"] + cols)
            if new:
                wr.writeheader()
            for r in rows:
                wr.writerow({"session": os.path.basename(o.session), **r})


if __name__ == "__main__":
    main()
