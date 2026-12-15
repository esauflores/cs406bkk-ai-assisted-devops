<!-- Source: https://labs.iximiuz.com/challenges/first-deployment-pipeline-cs406bkk26-37a37aef -->

# Build and Deploy Artifact

by  [Maksym Prokopov](https://labs.iximiuz.com/a/maksym-prokopov) · on

[Linux](https://labs.iximiuz.com/challenges?category=linux)[CI/CD](https://labs.iximiuz.com/challenges?category=ci-cd)

Extend your Jenkins build pipeline to ship the binary to a separate machine and run it there. First taste of artifact + deployment as two distinct concerns — and of all the small things that have to go right between "I built it" and "it's serving traffic."

[#runtime-enforcement](https://labs.iximiuz.com/challenges?tag=runtime-enforcement)[#jenkins](https://labs.iximiuz.com/challenges?tag=jenkins)

## Challenge

You already have a Jenkins job that **builds** `main` from the previous tutorial. This challenge adds the missing half — **shipping** the binary to a different machine and **running** it there.

The pipeline needs to:

1. Build `main` (you've done this).
2. Copy the binary to the `target` machine.
3. Start it under `systemd` so it stays running after the SSH session that started it goes away.

**Success criterion.** The core task is complete when `curl http://<target>:4444/` from any machine on the network returns the expected JSON shape (`"Name":"Hello"`, `"Description":"World"`). The dashboard auto-checks this against `target` for you.

A minimal systemd unit (any user, any restart policy) is enough for the core. The quality bar — non-root user, `Restart=on-failure` — is a separate Stretch task below.

## SSH connection ready

Wait for playground initialisation to finish. This lab generates a fresh deployment key, authorises it on `target`, and creates Jenkins credential `target-ssh` (username `laborant`). Use that credential with `withCredentials` in your pipeline; no key generation or credential pasting is needed.

On **jenkins**, check:

```
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes -i ~/.ssh/jenkins laborant@target whoami
```

Expect `laborant`. Jenkins holds the private key; the destination authorises the public key; host verification identifies the destination. Report failed startup tasks to the instructor. Keep host checking enabled. You still write the build and deployment steps.

## Setup

> **Hint: Login to Jenkins**
>
> Open Jenkins tab and sign in with username `admin` and password `admin`.
>
> > **Note:** the playground bakes in a default admin password (`admin`/`admin`) via JCasC. In a real Jenkins install you'd read a one-shot bootstrap secret from `/var/lib/jenkins/secrets/initialAdminPassword`; we skip that step here so the lab is reproducible.

Connect the existing repository from the previous step:

1. Run **Seed-Remote** job and provide your repository URL.
2. Open the dashboard and navigate to the new job.
3. Run the job — you should already have a green build from the previous tutorial.

*Seed Remote Job*

> **Hint: Hint — shipping the binary**
>
> Use the simplest possible copy command `scp` to deliver your artifact. Use the provided **Jenkins credential `target-ssh`**, bound with `withCredentials`. Never commit a private key to the repo.

**Check** `verify_run`: Waiting for the app on target:4444 to return the expected JSON shape...

---

## Stretch tasks (15 pts total)

Pick any one. The evidence is in your repo (the Jenkinsfile / systemd unit / pipeline output) plus your `PROMPTS.md` — what you asked the agent, what you decided, what you pushed back on.

- **Production-quality systemd unit.** Beyond a minimal "it starts" unit (the core), harden `/etc/systemd/system/myapp.service` so it runs as a **non-root** user (e.g. a dedicated `myapp` user) with `Restart=on-failure`. Kill the process by hand on `target` and confirm via `journalctl -u myapp` that systemd brought it back. The auto-check looks for `myapp.service` enabled, `User=` non-root, `Restart=on-failure`.
- **Idempotent deploy.** Run the pipeline twice back-to-back without manual cleanup on `target`. The second run must not fail on a port-already-in-use, a half-copied binary, or a dangling old process. In `PROMPTS.md`, surface the question you asked yourself or the agent to spot the non-idempotent line — and the one-line fix that made it safe to re-run.
- **Post-deploy health-check gate.** The deploy stage doesn't just `ssh target './main &'` and exit — after starting the app it polls `curl -fsS http://target:4444/` until it returns the expected JSON shape (or fails the build after N retries). A green pipeline must mean *the app is actually serving traffic*, not just *the binary copied successfully*. In `PROMPTS.md`, surface one real-world failure mode this catches — and what makes a "succeeded" pipeline lie to you without it.

## Submission workflow

Same as the convention established in `introduction-to-builds`:

1. `git checkout main && git pull && git checkout -b challenge/first-deployment-pipeline`
2. Commit your work — Jenkinsfile, systemd unit, `PROMPTS.md` — to the branch.
3. Push and open a PR on GitHub from `challenge/first-deployment-pipeline` into your own `main`.
4. Paste the PR URL into Google Classroom.
5. Merge the PR into `main`.

If you used the iximiuz `verify_stretch_systemd` hook, include a screenshot of the green tick in your PR description.

> **Hint: Stretch verification (optional auto-check)**
>
> If you went for the systemd stretch and want it auto-verified, the iximiuz dashboard runs this check on `target`:
>
> - `myapp.service` is enabled
> - `User=` is set and non-root
> - `Restart=on-failure`
>
> The other two stretches (idempotent deploy, post-deploy health-check) are graded from the **repo artifact** (your Jenkinsfile) plus your `PROMPTS.md` — no auto-check.
