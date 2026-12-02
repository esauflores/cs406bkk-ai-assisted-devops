<!-- Source: https://labs.iximiuz.com/tutorials/unit-testing-pipeline-cs406bkk26-59131654 -->

# Unit Testing

by  [Maksym Prokopov](https://labs.iximiuz.com/a/maksym-prokopov) · on

[Linux](https://labs.iximiuz.com/tutorials?category=linux)[CI/CD](https://labs.iximiuz.com/tutorials?category=ci-cd)

Add unit tests to the Go app from the previous tutorial, run them locally, then wire a Test stage into the Jenkins pipeline so a failing test fails the build.

[#jenkins](https://labs.iximiuz.com/tutorials?tag=jenkins)[#unit-testing](https://labs.iximiuz.com/tutorials?tag=unit-testing)

> **How to watch this tutorial:** you're welcome to code along, or just watch — both work. Trying to type while deeply following the narrative is the worst mode (split-attention is real). Pick one. This URL replays at home when you do the challenge.

The plan:

1. **Refactor** the app to make its response logic testable (extract `SimpleFactory`).
2. **Write** a unit test against the extracted function.
3. **Run** the test locally and watch it pass.
4. **Extend** the Jenkinsfile with a `Test` stage so every push gets tested before it gets built.

### Login to Jenkins

Open Jenkins tab and sign in with username `admin` and password `admin`.

> **Note:** the playground bakes in a default admin password (`admin`/`admin`) via JCasC. In a real Jenkins install you'd read a one-shot bootstrap secret from `/var/lib/jenkins/secrets/initialAdminPassword`; we skip that step here so the lab is reproducible.

## Setup

Each new playground starts with a fresh Jenkins. Your committed repository carries over; jobs and credentials do not. If `myapp-build-pipeline` is missing, recreate it:

1. Ensure your repository contains the working `main.go` and `Jenkinsfile` from [Build Pipeline as Code](https://labs.iximiuz.com/tutorials/build-pipeline-as-a-code-cs406bkk26-ac868d14).
2. Select **New Item → Pipeline**, name it `myapp-build-pipeline`, and choose **Pipeline script from SCM → Git**. Enter your repository URL, branch `*/main`, script path `Jenkinsfile`. For a private repo, select a Jenkins credential with read access; never put a token in the URL or Jenkinsfile.
3. Save and choose **Build Now**. Confirm a green Build stage before adding tests.
4. For automatic builds after pushes, retain the previous lesson's `pollSCM('H/5 * * * *')` trigger and run once to register it. Without a trigger, choose **Build Now** after each push.
5. In the terminal, clone your repository into a new app directory if needed. Work inside that clone and run `git pull --ff-only` before editing.

If you are continuing in the same playground, reuse the existing job: the `myapp-build-pipeline` (or `myapp-multibranch`) job in Jenkins, pointed at your repo's `main` branch, with a working `Jenkinsfile` that builds `main.go`. Open the Jenkins dashboard and confirm the last green build is the one you just ran — we'll be adding a new stage in front of `Build`, then pushing a new commit to trigger it.

> **✓ Checkpoint** — you're logged into Jenkins as `admin`, your Pipeline (or Multibranch) job from the previous tutorial is visible on the dashboard, and its last build is green. If it's red, fix that first — adding tests on top of a broken build only makes the failure harder to read.

### The plan: extend the pipeline with a Test stage

Now you need to add a testing step. Three moves, in order: refactor the app for testability, write the test, then add a `Test` stage to the Jenkinsfile.

Use either your local development environment, or check out the source code via the IDE tab.

### 1. Refactor for testability

Before we can test anything, we need to give the test *a function to call*. Right now the response is built inline inside `handler`, which means the only way to exercise that logic is to spin up the HTTP server, send a request, and parse the response. That's an integration test — heavy machinery for what should be a one-line check.

Extract the response-building logic into a named function. Keep `Simple` (the struct the handler already encodes to JSON) where it is, and add a small factory next to it:

```
type Simple struct {
    Name        string
    Description string
    Url         string
}

func SimpleFactory(host string) Simple {
    return Simple{"Hello", "World", host}
}

func handler(w http.ResponseWriter, r *http.Request) {
    simple := SimpleFactory(r.Host)
    // ... existing encode/write code
}
```

> **Why this matters.** This isn't a cosmetic rename. The reason `handler` was hard to unit-test wasn't the test framework — it was that the response logic was *tangled* with the HTTP plumbing. Pulling `SimpleFactory` out is the moment "I want to test this" forced a structural change to the code. Remember this beat: **testability is a design pressure, not a tooling problem.** Every time you find yourself unable to write a test for something, ask whether the code wants to be reshaped first.

### 2. Write the test

Create `main_test.go` next to `main.go`:

```
package main

import "testing"

func TestSimpleFactory(t *testing.T) {
    f := SimpleFactory("http://localhost")

    if f.Url != "http://localhost" {
        t.Errorf("feature incorrect, got %s, want: %s ", f.Url, "http://localhost")
    }
}
```

> **Ask the agent:** *"I have this `SimpleFactory` function and this unit test. Is this a good test? What cases does it miss? Name at least three input conditions the test doesn't cover and explain why each might matter."*  
> Before reading the agent's answer, write down your own answer on paper. Then compare. The agent will likely mention empty host, hosts with ports, hosts with special characters, and internationalized hostnames. Which did you catch? Which didn't you?

### 3. Run unit tests locally first

Switch to the Terminal tab.

> **Use the same compiler locally and in CI.** The playground contains Go 1.27.3 at `/usr/local/go`. Jenkins adds it to the build environment when you select `tools { go "1.27.3" }`; your terminal has its own `PATH`. Add the same installation to your shell and check the version before running tests. Local tests give fast feedback; CI repeats them in the build environment.

```
export PATH=/usr/local/go/bin:$PATH
go version
```

Initialize the Go module system inside your application folder:

```
# Only initialise if the repository does not already contain go.mod:
test -f go.mod || go mod init github.com/<yourname>/<yourrepo>
go mod tidy
```

`go mod init` creates `go.mod` (module path and Go version). `go mod tidy` resolves dependencies and records checksums in `go.sum` when needed. This standard-library-only example normally has no `go.sum`; that is expected. Commit `go.mod` and, if generated, `go.sum`.

Run the tests:

```
go test ./...
```

> **✓ Checkpoint** — `go test ./...` shows `ok` (or a pass line for your package). If you see `FAIL: main_test.go: 10: undefined: SimpleFactory`, you forgot the refactor step above — go back and add `SimpleFactory` to `main.go`.

Once you're happy with the result locally, let's add the same step to the pipeline so every push gets tested before it gets built.

Stage `go.mod`, `main_test.go`, the refactored `main.go` and `Jenkinsfile`. Include `go.sum` only if it exists. Do not create an empty checksum file just to satisfy a staging command.

### 4. Jenkins Test stage

```
 stages {
        stage('Test') {
              steps {
                   sh "go test ./..."
              }
          }
          stage('Build') {
              steps {
                // ...
              }
          }
      }
```

> **Discuss before reading on.** Test runs *before* Build in the Jenkinsfile above. What's the consequence if the Test stage fails — does the Build stage still run? Why would a team want it that way? Are there real cases where Build-before-Test would make sense? Spend two minutes on this with your neighbor (or on paper) before checking the next callout.

> **Ask the agent:** *"In a CI/CD pipeline, why does the Test stage typically come before the Build stage? What's the operational consequence of putting them in the other order? Are there any real cases where Build-before-Test makes sense?"*
> Then a follow-up: *"In this Jenkinsfile, if Test fails, what happens to the Build stage? What does Jenkins do with the artifacts from a failed pipeline?"*

Push changes and run the pipeline again. You should see two green stages now: `Test` then `Build`.

**Check** `verify_test_stage`: Waiting for the pipeline to run a Test stage with go.mod + main\_test.go checked in...

### 5. Break the test on purpose

Reading a green pipeline doesn't teach you what a red one feels like. Let's force a failure:

1. Open `main_test.go` and change the assertion to require something it won't get:

   ```
   if f.Url != "http://wrong-host-on-purpose" {
   ```
2. Commit and push: `git commit -am "break the test" && git push`
3. Watch the Jenkins build. The `Test` stage turns red; the `Build` stage never runs.

That's the point of putting `Test` first — a failing test gates everything downstream. The pipeline is now an honest signal: green means "the code compiles **and** its tests pass on a clean machine," and red means "stop, look, don't ship."

Once you've seen it fail, revert the change (`git revert HEAD` or just edit the assertion back), push again, and confirm the pipeline goes green.

> **✓ Checkpoint** — you've watched the same pipeline go red and back to green by changing one line of code. The Jenkinsfile is now a closed-loop quality gate, not just a build script.

## Deepen your understanding

Ask your agent to explain one concept from this tutorial you're least sure about. Then, in 2–3 sentences, explain it in your own words — keep this as a personal learning note and bring unresolved questions to class.

Candidates from today's material:

- Why did we extract `SimpleFactory` out of `handler`? What's the connection between testability and code structure?
- What is Go's module system (`go.mod`, `go.sum`) actually doing? How does it compare to npm's `package.json`/`package-lock.json` or Ruby's `Gemfile`/`Gemfile.lock`?
- What would this same test look like in JavaScript (Jest) or Python (pytest)? Does the pipeline change?
- Why is a failing test supposed to fail the whole pipeline rather than just produce a warning?
