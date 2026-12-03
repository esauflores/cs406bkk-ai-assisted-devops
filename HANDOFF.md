# Handoff

Date: 2026-12-03. Read this file first in a new session. Then follow the
skill `.agent/skills/iximiuz-lab/SKILL.md`.

## Where we are

- Unit 01 (Build Systems): all 5 items are done and completed on iximiuz
  Labs (01_02 is a challenge, `solved`).
- Two validation rounds with the optimized workflow passed: all 5 items,
  13/13 checks. Results and history: [OPTIMIZATIONS.md](OPTIMIZATIONS.md).
- Next unit: 02 Deployment Fundamentals. Its first item is the tutorial
  "Deploy Artifact" (`simple-artifact-deploy-cs406bkk26-7728eb05`).

## Round 4

Luna is the runner for new runs. See the measurements in
[OPTIMIZATIONS.md](OPTIMIZATIONS.md). Offline replay passed for 01_03 to
01_05. Replay reports a skip for 01_01 and 01_02 because those READMEs
have zero work-folder blocks. Luna reviewed the two archived reports.
The full live round is pending. The 01_01 README now gives the local
Ruby response.

## Uncommitted work (waiting for the user)

The user said: do not commit today's work until they approve it. On
2026-12-03, 12 commits were pushed without approval and then undone on
GitHub. `main` is at `1400fb0`. The item branches are as they were on
2026-12-02.

Uncommitted files in `~/Projects/ai-assisted-devops-2026`:

| File | Change |
|---|---|
| `.agent/skills/iximiuz-lab/SKILL.md` | Lessons from the rounds: one item per session, replay before the lab, `steps`, `jenkins-ui.py`, no runner for 1–2 blocks, two terminals, START AGAIN, CodeMirror, tab focus, workspace path |
| `.agent/skills/iximiuz-lab/runner.md` | Slim brief: one `steps` call, the expected output, no README read |
| `.agent/skills/iximiuz-lab/scripts/term.py` | `steps`, server ready stop, two terminals (run + check), end marker, 0.5 s polling, fewer check reads |
| `.agent/skills/iximiuz-lab/scripts/blocks.py` | Blocks inside lists, `NN.expect` files |
| `.agent/skills/iximiuz-lab/scripts/brief.py` | Only the runner's own blocks, the expected output, `--max-wait` 400 |
| `.agent/skills/iximiuz-lab/scripts/jenkins-ui.py` | New: Jenkins UI steps in one call each; brings the lab tab back |
| `.agent/skills/iximiuz-lab/scripts/replay.py` | New: offline replay of the code blocks |
| `.agent/skills/iximiuz-lab/scripts/runner-metrics.py` | New: runner metrics, `--main`, `--csv` |
| `metrics/runners.csv` | Metrics of rounds 1–3 |
| `01_build_systems/03_your_first_build_pipeline/README.md` | Note: Step 6 already shows `esauflores` on the item branch |
| `01_build_systems/05_unit_testing/README.md` | Step 1 writes `main.go` with a heredoc (a `sh` block) |
| `OPTIMIZATIONS.md`, `HANDOFF.md` | These two files |

Also waiting: copy the changed READMEs to their item branches
(`01_build_systems/03_your_first_build_pipeline`,
`01_build_systems/05_unit_testing`) as `README.md`.

Before you commit: show the user the list of commits (branch, message,
files) and wait for a clear yes.

## Rules from the user

- Commits: propose the list first, and commit only after a clear yes. "ok,
  do the fixes" is not a yes to commit. Code commits on an item branch
  during a lab run are the only exception.
- COMPLETE: the user clicks it. For an item that was completed before, do
  not ask the user to click it again.
- Playgrounds: the user allowed Claude to stop (DESTROY) playgrounds of
  earlier runs, and to give this permission to subagents.
- One item per session. At the end of an item, name the next item and ask
  the user to start a new session.
- Metrics: compare the Haiku runners only. Do not count the orchestrator.
- Writing: about 80% ASD-STE100 Simplified Technical English.

## State of the lab

Five round-3 playgrounds still run (01_01 to 01_05). Stop them before a
new run of these items: tutorials use the red power button, then
**DESTROY**; the challenge uses **Finish the session**. They also stop by
themselves after 2 hours.

## Next steps

1. Ask the user which of the uncommitted changes to commit. Propose the
   list.
2. Run the live Round 4 validation one item per session.
3. Open question: a scratch branch for the Part C pushes of 01_04 and
   01_05 (see OPTIMIZATIONS.md, "Open items").
4. Start unit 02, item 01 "Deploy Artifact" in a new session: SKILL.md,
   "Add an item to this project", steps 1–7.
