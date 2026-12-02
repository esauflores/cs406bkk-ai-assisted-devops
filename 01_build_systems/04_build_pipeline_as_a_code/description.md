<!-- Source: https://labs.iximiuz.com/tutorials/build-pipeline-as-a-code-cs406bkk26-ac868d14 -->

# Build Pipeline As a Code

by  [Maksym Prokopov](https://labs.iximiuz.com/a/maksym-prokopov) · on

[CI/CD](https://labs.iximiuz.com/tutorials?category=ci-cd)

Having a pipeline as code brings huge benefits to continuous integration. Learn how to automate build steps and let Jenkins download and run it from the repository alongside the application.

> **How to watch this tutorial:** code along or just watch — both fine. Split-attention is real; pick one. This URL replays at home.

## Login to Jenkins

Open Jenkins tab and sign in with username `admin` and password `admin`.

> **Note:** the playground bakes in a default admin password (`admin`/`admin`) via JCasC. In a real Jenkins install you'd read a one-shot bootstrap secret from `/var/lib/jenkins/secrets/initialAdminPassword`; we skip that step here so the lab is reproducible.

## Discussion

What is the benefit of having Continuous Integration?

What are downsides of Freestyle project?

> **Hint: Hints**
>
> When the build is broken, no control who and when something had changed.
> No easy way to rollback.

## Jenkins Pipeline Job

1. Create the `Jenkinsfile` at the root of your challenge repo — the same one from yesterday's `introduction-to-builds` challenge.

Try to inspect "Pipeline syntax" and come up with your own code to build application.

*Pipeline Syntax*

- it should select tool "go 1.27.3"
- have a stage "Build" with at least one shell step executing "go build main.go"

> **Hint: Pipeline code**
>
> Jenkinsfile
>
> ```
> pipeline {
>     agent any
>
>     tools {
>        go "1.27.3"
>     }
>
>     stages {
>         stage('Build') {
>             steps {
>                 sh "go build main.go"
>             }
>         }
>     }
> }
> ```

> **Three blocks to remember.** Every declarative Jenkins pipeline has the same skeleton: `agent { ... }` (where it runs), `tools { ... }` (what's installed for the build), `stages { ... }` (what it does, in order). Spot the three in the snippet above — every other pipeline you read this week follows the same shape.

> **Where does `1.27.3` come from?** The playground pre-declares Go 1.27.3 as an available tool via JCasC (`Manage Jenkins → Tools` in the UI). On a fresh Jenkins, you'd add the toolchain there first; here it's already configured for you. The image contains Go at `/usr/local/go`; the `tools` block adds that installation to the build environment. This avoids depending on update-centre metadata or downloading a compiler during the first build.

> **Ask the agent:** *"Explain this Jenkinsfile to me line by line, as if I have never seen Jenkins. What does `agent any` mean, and what happens if I wrote `agent { docker { image 'golang:1.27.3' } }` instead? What does the `tools` block do, and when would I need it vs. not? What's the difference between `sh` and `bat` steps, and why is `sh` fine for this playground?"*

Commit the file and push to `main`:

```
git add Jenkinsfile
git commit -m "Add Jenkinsfile"
git push
```

Jenkins is about to pull this from git — if it's only on your laptop, the next step can't see it.

> **✓ Checkpoint** — the `Jenkinsfile` is committed to the root of your repo. The build recipe now travels with the source. If Jenkins is destroyed tomorrow, you could recreate this build on a different CI tool by rewriting this one file — or more likely, by letting a coding agent translate it.

2. Create Pipeline job with name "myapp-build-pipeline".
   Definition -> Pipeline script from SCM, put repository url.
   Change branch specifier to `*/main`.
3. Run "Build now".

### Run the binary — by hand

The build only **builds** — it doesn't start the server, and that's intentional. Long-lived services outlive builds; keeping a process alive across pipeline runs is a *deployment* concern (week-2 territory), not a CI concern. If you tried adding `sh "./main &"` as a pipeline step, Jenkins would kill the process the moment the build ends — that's the boundary you're feeling.

Open the jenkins terminal tab and run:

```
/var/lib/jenkins/workspace/myapp-build-pipeline/main
```

Then switch to App tab to see the JSON response. The verify-task below fires when something is listening on port 4444.

**Check** `verify_port`: Waiting for application to run...

> **✓ Checkpoint** — "Build now" on the Pipeline job runs through your Jenkinsfile and produces a working binary. The code in your repo is the full description of your build. Take five seconds to feel how different this is from yesterday's Freestyle job where the config lived in `config.xml` inside Jenkins.

## Discussion

What are the benefits of job of pipeline type?

What are the downsides?

> **Hint: Benefits**
>
> Control over who changed the build process, when, and why.
> Rollback is easy — just revert the commit.
> The recipe for how to build the application travels along with the sources.
> A PR review on the Jenkinsfile generates discussion around the build process itself.
> AI agents can help you write the Jenkinsfile — declarative DSLs with public docs are squarely in their wheelhouse.

> **Hint: Downsides**
>
> Here comes the complexity: a developer needs to learn Groovy and understand how to compose steps and discover what's available.
>
> Jenkins provides a "Pipeline syntax" button to simplify build-step discovery.

## Job Triggers

A Jenkinsfile can describe how the pipeline gets started, not just what it does. Three common triggers:

- **Manual** — the default. A human clicks "Build now."
- **Periodic / poll SCM** — Jenkins checks the repo on a schedule and builds if there are new commits.
- **Externally triggered (webhook)** — GitHub (or your git host) POSTs to Jenkins on each push, and Jenkins builds immediately.

### Periodic poll-SCM example

Update your `Jenkinsfile` — add a `triggers` block at the top of `pipeline { ... }`:

```
pipeline {
    agent any

    triggers {
        pollSCM('H/5 * * * *')   // check the repo every ~5 min
    }

    tools { go "1.27.3" }

    stages {
        stage('Build') {
            steps { sh "go build main.go" }
        }
    }
}
```

`H/5 * * * *` is cron syntax with a Jenkins twist — `H` means "spread the load across executors," so two jobs both written `H/5 * * * *` won't fire at the same exact second.

Commit, push, and click **Build Now** once more so Jenkins parses the updated Jenkinsfile and registers the trigger. (Triggers declared inside a Jenkinsfile only activate *after* Jenkins has seen them in a build — this catches everyone the first time.)

Now push any small change to your repo — edit `README.md`, commit, push. Within ~5 minutes Jenkins will kick off a build with nobody clicking anything. Confirm via the job page → **Git Polling Log** in the left sidebar.

> **✓ Checkpoint** — the build now reacts to git. The "human clicks Build Now" loop has been replaced by "the system polls and responds." Webhooks (next section) collapse the 5-minute window to ~1 second.

> **Ask the agent:** *"My Jenkinsfile uses `pollSCM('H/5 * * * *')`. What does the `H` actually do? Why is `H/5` better than `*/5`? When would I prefer `pollSCM` vs a webhook? What's the latency vs reliability tradeoff?"*

### External GitHub webhook (production-grade)

For real projects you don't want to poll — you want GitHub to push events to Jenkins on every commit. The shape:

1. In Jenkins: `Manage Jenkins → System → GitHub` and add a server config (or use the `github` plugin's defaults).
2. In GitHub: `Settings → Webhooks → Add webhook`, payload URL `https://<your-jenkins>/github-webhook/`, content type `application/json`, events: `push` (and optionally `pull_request`).
3. In your Jenkinsfile, replace `pollSCM(...)` with `triggers { githubPush() }`.

The playground isn't reachable from GitHub's network, so we can't demo this end-to-end here — but the shape above is what you'd ship in a real project. We'll come back to webhook delivery in the GitHub Actions tutorial in week 3, where the equivalent is just `on: push`.

## Production shape: Multibranch Pipeline

The Pipeline job you built reads **one** branch (`*/main`) of **one** repo. In real teams this is rare — most projects want Jenkins to discover every branch automatically *and* build pull requests *before* they merge, so the reviewer sees a green/red CI badge next to the diff.

The production answer is the **Multibranch Pipeline** job type. Same Jenkinsfile, same Groovy DSL — but the job is configured against the repo *root*, not a specific branch. Jenkins indexes the repo on a schedule (or via webhook) and spins up a sub-job per branch and per open PR.

### Try it

1. In Jenkins: **New Item** → name it `myapp-multibranch` → choose **Multibranch Pipeline** → OK.
2. Under **Branch Sources**, click **Add source** → **Git** → paste your repo URL. Leave **Credentials** as `- none -` — your repo is public, no auth needed.
3. Save.

Jenkins runs an **Initial Branch Indexing** scan, discovers every branch that has a `Jenkinsfile` at its root, and spins up a sub-job per branch. Open the job page — you should see a sub-job for `main`, plus one for any other branches you've pushed that already have a `Jenkinsfile`.

This is the shape your course-wide submission convention is built around: `main` is the trunk, each challenge ships as a PR from `challenge/<name>`, and CI gates the merge. To go further and have Jenkins build *open PRs* (not just branches) and post status back to GitHub, swap the **Git** source for **GitHub** in the same dialog — public-repo scanning still works without credentials, just at lower API rate limits.

In week 3 the GitHub Actions equivalent of all of this is two lines: `on: push` and `on: pull_request`.

> **Ask the agent:** *"Compare 'Pipeline' and 'Multibranch Pipeline' job types in Jenkins. What changes in my Jenkinsfile if I move from one to the other? What does the Multibranch job need that the simple Pipeline job doesn't — GitHub credentials, webhook config, anything else? How does the PR-build flow work end-to-end: when does Jenkins notice a new PR, and what does it post back to GitHub?"*

## Deepen your understanding

Ask your agent to explain one concept from this tutorial you're least sure about. Then, in 2–3 sentences, explain it in your own words — keep this as a personal learning note and bring unresolved questions to class.

Candidates:

- What's the operational difference between a Freestyle job and a Pipeline job, and why is the Pipeline approach considered "infrastructure as code"?
- What does the `tools { go "1.27.3" }` block actually DO when the pipeline runs? Where is Go installed, and how does Jenkins make it available to the build?
- If I wanted this same pipeline to also run unit tests before building, where would I add a stage, and what would be in it?
- What does a **Multibranch Pipeline** job give you that the plain Pipeline job doesn't? Why is the production answer to "build PRs before they merge" Multibranch + GitHub source rather than a more elaborate Jenkinsfile?
- What's the difference between `pipeline { }` (declarative) and `node { }` (scripted) in Jenkins, and when would each be appropriate? (This one is advanced — the agent's answer will be rich.)
