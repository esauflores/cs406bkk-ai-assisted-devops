<!-- Source: https://labs.iximiuz.com/tutorials/your-first-build-pipeline-cs406bkk26-d6a13106 -->

# Your First Build Pipeline

by  [Maksym Prokopov](https://labs.iximiuz.com/a/maksym-prokopov) · on

[CI/CD](https://labs.iximiuz.com/tutorials?category=ci-cd)

Create a Jenkins Freestyle job that pulls your Go app from GitHub, builds it, and runs it — and see what's \*missing\* from that setup that motivates pipeline-as-code in the next tutorial.

> **How to watch this tutorial:** code along or just watch — both fine. Trying to do both is the worst mode (split attention). Pick one. This URL replays at home.

Open Jenkins tab and sign in with username `admin` and password `admin`.

> **Note:** the playground bakes in a default admin password (`admin`/`admin`) via JCasC. In a real Jenkins install you'd read a one-shot bootstrap secret from `/var/lib/jenkins/secrets/initialAdminPassword`; we skip that step here so the lab is reproducible.

## Create a Jenkins Job to build the application

1. **New Item** → name it `myapp-build` → choose **Freestyle project** → OK.
2. **Source Code Management** → **Git**. Paste your GitHub repository URL from the previous exercise. Set the branch specifier to `*/main` (or `*/master`, whichever your repo uses).
3. Leave everything else default for now. **Save**, then press **Build Now** from the job page.

At this point the job doesn't actually build anything — it just checks the source code out of git. Confirm that by looking at the **Console Output** of the build: you'll see a `git clone` happen and then the build ends. The build step is the next thing we're going to add.

> **Hint: Where does Jenkins store application source files?**
>
> It turns out Jenkins creates a folder for every build, you can navigate to `/var/lib/jenkins/workspace` folder and check the job you've just created!

> **✓ Checkpoint** — you created a Freestyle job called `myapp-build`, pointed it at your repo, and ran "Build Now." The source code is now under `/var/lib/jenkins/workspace/myapp-build/`. The build doesn't actually build anything yet — it only checked out the source. That's fine. We're about to add the build step.

### Add the build step

A Freestyle job needs two things to actually build your Go code: a Go toolchain on the build machine, and a shell command that invokes the compiler. We configure them in two separate sections of the job:

1. **Configure** the job again (left sidebar of the job page).
2. **Environment** section → tick **Set up Go programming language tools** → pick version `1.27.3` from the dropdown. (This is the same Go toolchain JCasC already pre-declared on this Jenkins instance — the playground image already contains it, so no toolchain download is needed at build time.)
3. **Build Steps** section → **Add build step** → **Execute shell**. In the command box, type:

   ```
   cd app
   go build -o main main.go
   ```
4. **Save**. Then **Build Now** again. Watch the Console Output: you'll see Jenkins download Go (first build only), `cd` into the workspace, and run your `go build`.

After a successful build, the binary lives at `/var/lib/jenkins/workspace/myapp-build/app/main`. Open the jenkins terminal and run it:

```
/var/lib/jenkins/workspace/myapp-build/app/main
```

> **Hint: How does Jenkins understand if a step was successful?**
>
> Jenkins reads the **exit code** of the last command. `0` means success, anything else means failure — the whole build is marked red. You can inspect the last exit code yourself with:
>
> ```
> echo $?
> ```
>
> This is the same convention every Unix shell uses. There's nothing magic here — Jenkins is just reading what the shell already told it.

If everything went fine, the App tab should show JSON output from your application.

**Check** `verify_port`: Waiting for application to run...

> **✓ Checkpoint** — the build step runs `go build`, produces `/var/lib/jenkins/workspace/myapp-build/main`, and the running process serves JSON on port 4444. You have a complete build-to-run loop inside Jenkins.

> **Ask the agent:** *"I just created a Freestyle Jenkins job that pulls from git, builds a Go binary, and runs it. The job configuration is stored inside Jenkins itself at `/var/lib/jenkins/jobs/myapp-build/config.xml`, not in my application repo. What are three concrete problems with this approach? How would 'pipeline as code' solve each of them?"*  
> Read the agent's answer and compare it to the hints in the Discussion section below. Does the agent identify the same issues the tutorial will hint at? What does it say that the tutorial doesn't?

## Continuous Integration — close the loop

The whole point of CI is that **a change in git triggers a rebuild without you doing extra work**. Let's walk that loop manually first so you can feel it.

1. Edit `app/main.go` — change the `Description: "World"` field to your own name. Commit and push:

   ```
   git commit -am "set description to my name"
   git push
   ```
2. Stop the running app: **Ctrl+C** in the terminal where `./main` is still serving.
3. Back in Jenkins, click **Build Now**. Watch the Console Output — `git pull` shows your new commit hash, then `go build` re-runs.
4. Re-run the binary and refresh the App tab. The JSON now contains your name.

This is "manual CI" — every push, you click Build Now. Jenkins can do this automatically (poll the repo, or accept a webhook from GitHub) — we'll wire that up in the next tutorial.

## Discussion

Before reading the hints, talk through these with your neighbor (or on paper) for two minutes:

- What's the benefit of having Continuous Integration in the first place?
- What are the downsides of *this specific* Freestyle setup? Think about: who can change the build steps, where the recipe lives, how to recreate this job on a second Jenkins.

> **Hint: Hints**
>
> **Benefits.** Every commit gets built and (next tutorial) tested — broken code is caught seconds after the push, not days later in QA. The build environment is shared, so "it works on my machine" stops being an excuse.
>
> **Downsides of this Freestyle setup specifically.**
>
> - The job config lives inside Jenkins (at `/var/lib/jenkins/jobs/myapp-build/config.xml`) — not in your repo. If this Jenkins is destroyed, your job goes with it.
> - No history of who changed the build steps or why. Any teammate with Jenkins access can quietly edit them mid-pipeline.
> - Recreating this job on a second Jenkins is a click-through, not a `git clone`. Pipeline-as-code (next tutorial) fixes all three.

> **✓ Checkpoint** — you have a working Freestyle build that pulls from git, compiles your Go app, and produces a runnable binary. You've also seen the discussion's punchline: the *recipe* for building your app lives inside Jenkins, not in your repo. That's the gap the next tutorial closes.

## Deepen your understanding

Ask your agent to explain one concept from this tutorial you're least sure about. Then, in 2–3 sentences, explain it in your own words — keep this as a personal learning note and bring unresolved questions to class.

Candidates:

- Where exactly does Jenkins store the job configuration you just created, and why does that matter for reproducibility?
- What does `echo $?` print, and how does Jenkins use exit codes to decide whether a step succeeded or failed?
- If the Jenkins server were destroyed tomorrow, how much of what you built in this tutorial could you rebuild from your application repository alone? (Honest answer: the source code, yes. The job configuration, no — that's the problem pipeline-as-code solves next.)
