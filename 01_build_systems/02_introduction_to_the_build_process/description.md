<!-- Source: https://labs.iximiuz.com/challenges/introduction-to-builds-cs406bkk26-ca4c9807 -->

# Introduction to the build process

by  [Maksym Prokopov](https://labs.iximiuz.com/a/maksym-prokopov) · on

[Linux](https://labs.iximiuz.com/challenges?category=linux)

The first challenge allows you to familiarise yourself with the labs environment and playgrounds. The goal is to build a simplest backend application.

[#build](https://labs.iximiuz.com/challenges?tag=build)

## Build and Run Application

In this challenge you need to build and run your first Go application.

Use the following source code

```
package main

import (
    "encoding/json"
    "fmt"
    "log"
    "net/http"
)

type Simple struct {
    Name        string
    Description string
    Url         string
}

func handler(w http.ResponseWriter, r *http.Request) {
    simple := Simple{"Hello", "World", r.Host}

    jsonOutput, _ := json.Marshal(simple)

    w.Header().Set("Content-Type", "application/json")

    fmt.Fprintln(w, string(jsonOutput))
}

func main() {
    fmt.Println("Server started on port 4444")
    http.HandleFunc("/", handler)
    log.Fatal(http.ListenAndServe(":4444", nil))
}
```

**Check** `verify_main`: Waiting for the main.go to be created in app folder...

> **Hint: How to build application**
>
> ```
> cd app
> go build main.go
> ```

> **Hint: How to use the preinstalled compiler**
>
> ```
> export PATH=/usr/local/go/bin:$PATH
> go version
> ```

**Check** `verify_golang`: Checking that Go 1.27.3 is available...

> **Hint: How to build application**
>
> ```
> go build main.go
> ```

**Check** `verify_build`: Waiting for the build to succeed...

## Run the application

After `go build`, you have a `./main` binary in `~/app`. Start it:

```
cd ~/app
./main
```

You should see `Server started on port 4444`. The process **stays in the foreground** — that's expected. Leave this terminal alone; the server has to keep running for the check below to tick.

To see the response, open the App tab in the lab — it should show `{"Name":"Hello","Description":"World",...}`. Or, from a second terminal tab, run `curl localhost:4444`.

If you want your prompt back in the same terminal, start it in the background instead: `./main &`. Stop it later with `kill %1`.

**Check** `verify_run`: Waiting for the run to succeed...

> **Hint: Refresher on how to run application**
>
> ```
> cd ~/app
> ./main
> ```

## Create GitHub repository

This course uses **one repo for everything you build** — your CI/CD pipeline grows in complexity each week, with the same `main` branch carrying through. Start it now:

1. Create a new repository on GitHub (e.g. `harbour-space-cs406bkk26-devops`).
2. Commit `main.go` to `main` and push.

You'll keep adding to this repo for the rest of the course — Jenkinsfile, Dockerfile, Kubernetes manifests, Terraform configs, all in one place.

---

## Submission workflow (course-wide convention — starts next challenge)

Every home challenge **from the next one onwards** is submitted as a Pull Request, not as commits pushed straight to `main`. The workflow:

1. **Branch from `main`**: `git checkout main && git pull && git checkout -b challenge/<name>` (e.g. `challenge/first-deployment-pipeline`).
2. **Work + commit** on the branch: your challenge changes.
3. **Push + open PR** on GitHub from your branch into your own `main`. The PR URL goes into Google Classroom.
4. **Wait for peer review.** Your assigned reviewer leaves comments and, when satisfied, marks the PR **Approved** on GitHub.
5. **Merge to `main`** *only* after approval. The next challenge branches from this new `main`.

> **Why the PR matters.** The next challenge inherits everything in `main` — Dockerfile, Jenkinsfile, manifests, secrets references. If you skip the merge, your next branch starts from the wrong place. The merge graph is also the artifact your final grade reads: a clean `main → challenge/foo → merge → challenge/bar → merge → …` history shows the work happened in the right order.

**For this challenge** (`introduction-to-builds`): a direct commit to `main` is fine. There's nothing for a peer to substantively review on a single `main.go` file, so the Code Review track is **not active** for challenge #1 (see grading below). **From `first-deployment-pipeline` onwards: hard gate** — no PR, no Code Review credit.

---

## Stretch tasks (12 pts total)

Pick the one that interests you; you don't need all three.

**Artifact naming matters.** The iximiuz dashboard auto-ticks each stretch by looking for an **exact filename** under `~/app/`. Build under any other name and the task stays grey. **Don't overwrite `./main`** — the core `verify_build` and `verify_run` checks need the native binary to stay where it is.

- **Cross-compile** → must produce **`~/app/main-arm64`**. Build the same `main.go` for a different OS/arch pair:

  ```
  GOOS=linux GOARCH=arm64 go build -o main-arm64 main.go
  ```

    
  Compare `file ./main-arm64` output against `file ./main`. What changed? What didn't?
- **Strip the binary** → must produce **`~/app/main-stripped`**. Build with `-ldflags='-s -w'` to a new filename:

  ```
  go build -ldflags='-s -w' -o main-stripped main.go
  ```

    
  Run `du -b ./main ./main-stripped` to compare sizes. Why is the difference what it is, and what trade-off did you accept?
- **Add a Ruby version** → must produce **`~/app/app.rb`** (the file must contain the string `sinatra`, e.g. `require 'sinatra'`). Write a Sinatra app that returns the same JSON shape on `:4444`. Install Ruby + the gems, run it. Compare what must be installed to run the Go binary and the Ruby script.

## Code review — not active for this challenge

Code Review is a course-wide track worth 20 pts on every other home challenge. It's **dormant for `introduction-to-builds`** because there isn't enough substance on a single `main.go` to support meaningful peer feedback.

Code Review starts in earnest with `first-deployment-pipeline` (challenge #2), where there's a Jenkinsfile + deploy stage worth critiquing. You'll meet your reviewer pair on the Classroom page that week.

> **Hint: Stretch verification — exactly what the auto-check looks at**
>
> For the curious, here's the exact shell check behind each auto-tick (the path must match, the fingerprint inside the file must match):
>
> - `~/app/main-arm64` — passes if `file ./main-arm64 | grep -q aarch64`
> - `~/app/main-stripped` — passes if `file ./main-stripped | grep -q 'stripped$'`
> - `~/app/app.rb` — passes if `grep -q sinatra ~/app/app.rb`
>
> If the verifier stays grey, run these locally first to see what it sees.
