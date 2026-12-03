# Optimizations of the lab workflow

This file records how we made the lab runs of unit 01 (Build Systems)
faster and cheaper. The skill is `.agent/skills/iximiuz-lab`. The raw
numbers are in `metrics/runners.csv`.

## How we measure

- `scripts/runner-metrics.py` reads the saved transcripts of the Haiku
  runners (subagents). For each runner, it gives the messages, the tokens
  in (input, cache write, cache read), the tokens out, a cost index and
  the wall time.
- Cost index = input + 1.25 × cache write + 0.1 × cache read + 5 × output.
  The unit is one input token. The ratios are the price ratios of
  Anthropic models, so the index does not depend on the dollar price. With
  `--usd-per-mtok`, the script also gives USD.
- `--main` adds the orchestrator (the main session). The user decided to
  compare only the Haiku runners.
- Block wall time comes from the `term.py steps` report (one line for each
  block, with its time).

## Results

Haiku runners, all 5 items of unit 01, in clean playgrounds:

| Item | Round 2: cost index | Round 2: wall time | Round 3: cost index | Round 3: wall time | Round 3: runners |
|---|---|---|---|---|---|
| 01_01 | 76,736 | 98 s | 62,905 | 66 s | 1 |
| 01_02 | 50,497 | 93 s | 43,154 | 69 s | 1 |
| 01_03 | 73,979 | 38 s | 0 | 7 s | 0 |
| 01_04 | 37,744 | 23 s | 0 | 7 s | 0 |
| 01_05 | 47,166 | 20 s | 0 | 2 s | 0 |
| **Total** | **286,122** | **272 s** | **106,059** | **151 s** | **2** |

Round 3 against round 2: runner cost −63%, recorded wall time −44%. The time table mixes runner
elapsed time and direct terminal time. It excludes Jenkins and playground
startup.

For reference, round 1 (before the optimizations) used 2 runners for each
item, with 6–17 messages each. 01_01 and 01_02 took 372–399 s each, mostly
in waits on a server that already ran.

## What we changed

| Fix | What | Effect |
|---|---|---|
| Server ready stop | `term.py wait` stops at a server ready line (`has taken the stage`, `Server started on port`, ...). Before, it waited for a prompt that a foreground server never gives back, until a 120–182 s timeout | Ruby server block: 121–182 s → 8 s |
| `term.py steps` | One call runs all blocks of a part: paste, wait, checks, report. Before, each block needed `run`, `wait` and a check read, each a model turn | Runner messages: 6–17 → 3–4 |
| Slim brief | `brief.py` gives the runner only its own blocks and one command | Brief: about 450 words → about 200 words + the expected output |
| Expected output in the brief | `blocks.py` saves the `text` blocks after each `sh` block as `NN.expect`. The runner compares with them and does not read the README | Runner model time and tokens go down |
| Two terminals | A run terminal runs the blocks. A check terminal sends `curl localhost:4444` while a foreground server runs, so the report shows the real reply. The last server keeps running | Real reply checks at about 3 s for each server |
| Faster polling | Poll every 0.5 s (was 1.5 s first, then 3 s). An end marker (`__END_<token>__`) makes sure that an old prompt does not count. Stable-screen test: 1.5 s (was 3 s) | About 1–2 s less for each block |
| Fewer check reads | Read the API checks only after a server block and after the last block | About 1 s less for each block |
| No runner for short parts | For 1–2 blocks, the orchestrator runs `term.py steps` itself. A Haiku runner costs about 36k cost-index units just to start | 01_03, 01_04, 01_05: runner cost → 0 |
| `jenkins-ui.py` | One call for each Jenkins UI step: `open`, `freestyle`, `shell`, `pipeline`, `multibranch`, `build`, `wait-build`, `close`. Each one checks its result (`config.xml`, the console) | About 8–12 browser calls → 1 call of 12–21 s |
| `replay.py` | Replays the code blocks of a README offline, in a temporary clone, and compares the code with the item branch | Finds README errors before the lab (it found the 01_05 Step 1 error) |
| `blocks.py` lists | Finds `sh` blocks inside numbered lists | 01_03 Step 8.3 was missed before |
| One item per session | The skill tells the user to start a new session for each item | A long session made each orchestrator turn read 150–200k cached tokens |

## RICE scores

Score = Reach × Impact × Confidence ÷ Effort. Reach = items of 5.
Impact: 3 large, 2 medium, 1 low, 0.5 minimal. Effort in work sessions.

First scoring (after round 1):

| Fix | R | I | C | E | Score | Status |
|---|---|---|---|---|---|---|
| `term.py steps` | 5 | 2 | 90% | 0.5 | 18 | done |
| One item per session | 5 | 3 | 80% | 1 | 12 | done (skill) |
| Slim brief | 5 | 0.5 | 70% | 0.2 | 8.8 | done |
| Offline replay | 5 | 1 | 80% | 0.5 | 8 | done |
| Work during the `pollSCM` wait | 1 | 1 | 90% | 0.2 | 4.5 | done (skill) |
| `jenkins-ui.py` | 3 | 2 | 70% | 1 | 4.2 | done |
| Cache `apt` + gems | 2 | 0.5 | 30% | 1 | 0.3 | skipped: each playground is new |

Second scoring (after round 2):

| Fix | R | I | C | E | Score | Status |
|---|---|---|---|---|---|---|
| No runner for 1–2 blocks | 3 | 2 | 70% | 0.2 | 21 | done |
| Fewer check reads | 5 | 0.5 | 80% | 0.2 | 10 | done |
| Faster polling | 2 | 1 | 90% | 0.2 | 9 | done |
| Stable-screen test 1.5 s | 3 | 0.5 | 60% | 0.1 | 9 | done |
| One runner for the whole item | 3 | 2 | 70% | 0.5 | 8.4 | not needed (covered by "no runner") |
| Expected output in the brief | 5 | 1 | 70% | 0.5 | 7 | done |
| Scratch branch for Part C pushes | 2 | 1 | 80% | 0.5 | 3.2 | open (needs a branch rule) |

## Where the time goes now

01_01 (66 s) and 01_02 (69 s):

- Real work, about 50–55 s: `apt-get` + gems (18–22 s), `go build`
  (12–16 s), the ARM64 cross-compile (12 s), Ruby servers (about 6–8 s
  each).
- The runner model time, about 10–15 s: read the brief and write the
  report.

01_03 to 01_05 (about 60 s for each item): mostly the Jenkins steps
(open + sign-in about 13 s, a job form about 10–12 s, a build about
15–20 s).

## Open items

- **Part C pushes:** 01_04 Part C (a push to test `pollSCM`) and 01_05
  Part C (break and repair the test) need new commits. A scratch branch
  for validation pushes (RICE 3.2) would allow them.
- **01_01 Step 3 expected output:** Round 4 adds the local `curl` response
  to the README and explains the public URL in the App tab.
- **Orchestrator cost:** not measured in round 3, by the user's decision.
  In the long session it was about 89% of the total cost index. One item
  per session is the fix.

## Round 4 proposal

An optimization round uses the same items and records the same scopes.
First replay the code offline. Then run each item in a clean playground,
verify the lab checks, and record the terminal and Jenkins times separately.
Compare runner tokens and wall time for the same work. Record the model
change separately from changes to scripts.

| Candidate | R | I | C | E | Score | Evidence |
|---|---:|---:|---:|---:|---:|---|
| Use Luna and record its runner usage | 2 | 2 | 90% | 0.25 | 14.4 | Round 3 used runners only for 01_01 and 01_02 |
| Skip empty replays and use local refs for offline replay | 5 | 0.5 | 100% | 0.25 | 10 | The baseline cloned five times and failed twice with zero eligible blocks |
| Measure Jenkins sign-in, job configuration, and build time separately | 3 | 1 | 80% | 0.5 | 4.8 | The history puts these items near 60 s each |
| Parallelize independent Jenkins wait work | 2 | 1 | 60% | 0.5 | 2.4 | Builds take about 15–20 s. Some operations require the same browser tab |
| Preinstall Ruby packages in the playground image | 2 | 2 | 40% | 1 | 1.6 | Installs take about 18–22 s. The exercise teaches this step |

The measured delays are in external commands and services. A Rust port
would leave those delays in place.

## Round 4 measurements

The original Haiku transcripts confirm 66 s and 69 s of runner elapsed
time for 01_01 and 01_02. Inside those runs, the terminal reports 48 s
and 52 s. The rest includes model work and tool overhead. The logged
Ruby installs take 19 s and 18 s. The baseline Go builds each take 11 s.
The 01_02 ARM64 build takes 10 s.

### Offline replay

Each cell is the median of five trials on this machine, in seconds.
The last row sums the item medians. The local option uses the origin
tracking refs in the project. The default still clones from GitHub
when a README has eligible blocks.

| Item | Before | New default | New local option | Result |
|---|---:|---:|---:|---|
| 01_01 | 1.231 | 0.046 | 0.045 | Skip, live checks needed |
| 01_02 | 1.126 | 0.044 | 0.045 | Skip, live checks needed |
| 01_03 | 1.078 | 1.102 | 0.073 | Branch files match |
| 01_04 | 1.212 | 1.151 | 0.084 | Branch files match |
| 01_05 | 1.712 | 1.792 | 0.647 | Branch files match, Go build and tests pass |
| **Total** | **6.358** | **4.135** | **0.894** | **86% less time with the local option** |

### Luna report benchmark

Luna reviewed archived terminal output with the revised brief and the
README expectations. It ran no terminal or browser steps. The input
column includes the cached input. The Claude cost index applies only to
the Haiku history.

| Item | Luna elapsed | Input tokens | Cached input tokens | Output tokens | Report |
|---|---:|---:|---:|---:|---|
| 01_01 | 6.26 s | 18,161 | 11,520 | 81 | 12 blocks ok, 3 final checks |
| 01_02 | 6.12 s | 18,327 | 11,520 | 125 | 10 blocks ok, 7 final checks |

Both reports grouped the check changes. Both copied the complete final
check line. A full live run is still pending. The live Jenkins commands
now report elapsed time by operation on stderr. The recorded playground
results remain from Round 3.

## Round 5 live measurements

Luna used `scripts/phase.py` to batch consecutive lab commands and
record their timestamps. Each item used a fresh playground. Both rounds
used the existing GitHub branches and skipped steps that require remote
pushes. All 13 live checks passed in both rounds.

| Item | Round 4 elapsed | Round 5 elapsed | Round 5 checks |
|---|---:|---:|---:|
| 01_01 | 216.7 s | 105.2 s | 3/3 |
| 01_02 | 129.6 s | 85.9 s | 7/7 |
| 01_03 | 194.7 s | 130.6 s | 1/1 |
| 01_04 | 148.3 s | 117.7 s | 1/1 |
| 01_05 | 100.8 s | 118.9 s | 1/1 |
| **Total** | **790.1 s** | **558.4 s** | **13/13** |

Elapsed time runs from playground creation to final verification for
each item. Round 4 included an interruption and handoff for 01_01.
Across 01_02–01_05, elapsed time fell 21%, from 573.4 s to 453.2 s.
Round 5 took 12 min 34 s from the first playground start to the last
verification, including the gaps between items.

The 01_05 check passed, but a polling command treated the tasks array
as an object. The command timed out after 20.1 s. A direct query
confirmed status 40 and the final check passed. The reported elapsed
time includes the failed poll and recovery.

## Round 6 live measurements

We prepared all five item plans and command blocks before launch. A
trial script started the next item after the shared check confirmed the
current playground and its expected check count. The same 13 checks
passed. The live scope again excluded steps that require remote pushes.

| Metric | Round 5 | Round 6 |
|---|---:|---:|
| Live span, first playground start to last verification | 12 min 34 s | 13 min 11 s |
| Time between items | 195.8 s | 31.6 s |
| Recorded recovery pauses | — | 396.9 s |
| Final command to check confirmation, median | — | 2.0 s |
| Live checks | 13/13 | 13/13 |

Round 6 cut time between items by 84%. The live span increased by 37 s.
Jenkins readiness and browser fetch errors paused the script. The script
resumed the active playgrounds and verified each one. The recovery
pauses include diagnosis and edits before each resume.

The trial also took about 11 minutes to prepare before the first
successful launch. The live span excludes that preparation and the
initial startup attempt. The trial launcher and timing log are under
`/tmp/devops-round6-live`. The shared check is
`.agent/skills/iximiuz-lab/scripts/wait-checks.py`.

## Round 7 live measurements

The launcher waited for the Jenkins tab through short browser calls.
The Jenkins helper retried transient build-result reads without issuing
a second build request. During 01_03, the New Item form was slow to
appear. The launcher resumed the same playground after 44.6 s. We added
a bounded wait for the form field before the remaining items ran.

| Item | Round 7 elapsed | Checks |
|---|---:|---:|
| 01_01 | 60.8 s | 3/3 |
| 01_02 | 72.3 s | 7/7 |
| 01_03 | 121.2 s | 1/1 |
| 01_04 | 97.1 s | 1/1 |
| 01_05 | 62.0 s | 1/1 |

From the first playground start to the final check, Round 7 took
441.1 s, 44% less than Round 6. This includes 27.9 s between items
and the 44.6 s recovery pause. The measured span was 21.1 s above the
seven-minute target. Subtracting the pause gives 396.6 s, or 6 min 37 s.
The same remote push exercises remained outside the live scope.
Raw timings are in `/tmp/devops-round7-live/timing.jsonl`.

## Round 8 live measurements

The Jenkins helper waited for readiness and checked build completion
every two seconds. The trial launcher started the 01_04 Pipeline
build before configuring Multibranch. All 13 live checks passed.
The scope still excluded exercises that require remote pushes.

| Metric | Round 7 | Round 8 |
|---|---:|---:|
| First playground start to final check | 441.1 s | 441.2 s |
| Successful Jenkins operations in 01_04 | 77.7 s | 57.6 s |
| Recorded recovery pause | 44.6 s | 63.2 s |
| Live span excluding the recovery pause | 396.6 s | 377.9 s |

The jobs and builds in 01_04 succeeded. A duplicate Multibranch
creation command then stopped the launcher. We removed the duplicate
command and resumed at the terminal check on the same playground.
The 377.9 s figure still includes the failed command. The corrected
fresh-start sequence has yet to run from start to finish. The
automatic job-creation retry was available but did not run.

Raw timings are in `/tmp/devops-round8-live/timing.jsonl`.

## Round 10 live measurements

We stopped the embedded browser trial after 01_02 passed and 01_03
started. Round 10 restored the standalone terminal and Jenkins tabs.
The five fresh playgrounds passed all 13 checks. The scope still
excluded exercises that require remote pushes.

| Item | Elapsed from playground start | Checks |
|---|---:|---:|
| 01_01 | 61.9 s | 3/3 |
| 01_02 | 68.3 s | 7/7 |
| 01_03 | 74.0 s | 1/1 |
| 01_04 | 72.1 s | 1/1 |
| 01_05 | 63.1 s | 1/1 |

The live span was 438.5 s from the first playground start to the final
check. The launcher took 445 s including initial cleanup. A stale
prior-play ID stopped 01_04 before cleanup. The launcher resumed after
61.3 s. Subtracting the pause gives 377.3 s. The corrected 01_04
sequence created the Multibranch job once and verified all three builds.

Raw timings are in `/tmp/devops-round10-live/timing.jsonl`.

## Round 11 live measurements

The runner now reads each prior play ID from that item's API record. It
uses that ID for cleanup and checks that the new play has a different ID.
This removes the stale hard-coded ID that stopped 01_04 in Round 10.
The runner cleaned up every prior play and completed all five items
without an abort or resume. All 13 checks passed.

| Item | Elapsed from play start | Checks | Prior-play cleanup |
|---|---:|---:|---:|
| 01_01 | 70.7 s | 3/3 | 2.4 s |
| 01_02 | 72.8 s | 7/7 | 1.0 s |
| 01_03 | 71.1 s | 1/1 | 2.9 s |
| 01_04 | 71.8 s | 1/1 | 2.2 s |
| 01_05 | 63.1 s | 1/1 | 2.5 s |

The first play start to final check took 374.5 s (6 min 15 s). The
launcher took 381 s (6 min 21 s), including initial setup. The launcher
recorded no recovery pause. Raw timings are in
`/tmp/devops-round11-live/timing.jsonl`.

## Round 13 after rollback

The run used the standalone Jenkins and terminal tabs. All five items
passed all 13 checks. The first play started at 03:21:10 UTC. The final
check passed at about 03:33:00 UTC. The full span was about 11 min 50 s,
so this run did not meet the nine-minute target.

The runner did not save a full timing log. The terminal output logs are
in `metrics/round13-live/`.

## Round 14 with automatic handoffs

The standalone launcher passed all 13 checks across five fresh playgrounds.
It took 369.5 s from the first play to the final check and 377.9 s including
setup and cleanup. The launcher recorded each result before closing its
playground to stay within the site limit. Earlier attempts stopped during
playground cleanup, Jenkins tab selection, or launcher setup.

The launcher is in `metrics/round14-live/round14.py`.

## 02_01 Deploy Artifact live measurements

On 2026-12-03, the old playground was destroyed and a fresh playground
ran the tutorial. The cold Unit 01 build took 21.569 s. The time from
playground creation to the final Jenkins build result was 278.0 s.
This includes setup, the target reboot, the benchmark, and the final build.

The benchmark alternated the two Deploy stages on the same playground
with a warm Go cache. Both stages used `target-ssh` and strict host key
checking. The optimized stage reused the SSH connection for the copy and
restart.

| Jenkins timing | Baseline mean | Optimized mean | Reduction |
|---|---:|---:|---:|
| Deploy stage | 0.910 s | 0.595 s | 34.6% |
| Full pipeline | 2.569 s | 2.170 s | 15.5% |

Each mean uses two builds. All four builds passed. The stage from the
updated README also passed in build 6. It ran in the lab's inline Pipeline
configuration and checked out the Unit 01 branch. Each run confirmed a
new service process, a matching binary checksum, and an HTTP response.
The boot ID changed and the service returned after reboot. The lab lists
zero automated tasks.

[Build timings](metrics/02_01-live/builds.jsonl) ·
[Service and reboot output](metrics/02_01-live/run.log)

### 02_01 single-deploy rerun

Only 33.1 s of the initial 278.0 s was Jenkins build execution. The first
build started 90.9 s after playground creation. Another 78.4 s passed
between that build and the first timed redeploy. Those intervals included
manual setup, the demo, the reboot, and benchmark preparation.

The rerun queued the seed job before it configured SSH and systemd. It
enabled the service before the binary arrived. One Jenkins run checked
out the app, tested it, built it, copied the artifact, and started the
service. The runner confirmed that the app returned after a target reboot.

| Milestone | Time from playground creation |
|---|---:|
| Seed job queued | 22.1 s |
| SSH and systemd ready | 31.3 s |
| Build and deploy queued | 32.2 s |
| Deploy verified | 59.6 s |
| Reboot verified | 67.0 s |

This test session was 75.9% shorter than the first session. It used a
single deploy and skipped the separate manual copy and benchmark builds.
Its 67.0 s elapsed time was within the 62.4–72.5 s range for Unit 01 in
Round 14. The fast path uses the same Deploy stage as the manual walkthrough.

Run the fast path from the repository root in a signed-in Misu session.

```sh
python3 metrics/02_01-fast/run.py
```

Add `--replace` to destroy an active 02_01 playground before the run.

[Timing log](metrics/02_01-fast/events.jsonl) ·
[Jenkins log](metrics/02_01-fast/jenkins.log) ·
[Reboot check](metrics/02_01-fast/reboot.log)
