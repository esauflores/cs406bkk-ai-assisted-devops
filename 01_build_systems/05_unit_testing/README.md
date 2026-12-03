# Unit Testing (tutorial)

The original text is in [description.md](description.md). This file gives
the same steps for our repository.

- Status: tested on 2026-12-02. Check `verify_test_stage` passed. The
  pipeline went red with a broken test and green after the revert.
- Page: https://labs.iximiuz.com/tutorials/unit-testing-pipeline-cs406bkk26-59131654
- Checks: 1 (`verify_test_stage`: the pipeline runs a `Test` stage, with
  `go.mod` and `main_test.go` in the repository)
- Repository: https://github.com/esauflores/cs406bkk-ai-assisted-devops
- Branch: `01_build_systems/05_unit_testing`. It has `main.go`,
  `main_test.go`, `go.mod`, `app.rb`, `Jenkinsfile` and this `README.md`
  at the root.

In this tutorial, you add a unit test to the Go app and a `Test` stage to
the pipeline. When a test fails, the pipeline stops, and the `Build` stage
does not run.

Our repository is different from the description:

- The job uses the item branch, not `*/main`.
- `SimpleFactory` returns `"esauflores"` as `Description` (from 01_03), not
  `"World"`. The test checks only `Url`.
- In this playground, the job workspace is
  `/var/lib/jenkins/jobs/JOB/workspace`. The check reads the files from
  `/var/lib/jenkins/workspace/JOB`, the path in the description. Step 7
  makes a link from that path to the real workspace.

## Part A: Change the code

Do these steps in the work folder, on the item branch.

### Step 1: Refactor for testability

The response logic is inside `handler`, mixed with the HTTP code. To test
it, you must start a server and send a request. Move the logic into its own
function, so that a test can call it directly.

In `main.go`, add `SimpleFactory` and use it in `handler`. This command
writes the full file. Only the `SimpleFactory` function and the first line
of `handler` change:

```sh
cd ~/Projects/ai-assisted-devops-2026-work
cat > main.go <<'EOF'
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

func SimpleFactory(host string) Simple {
    return Simple{"Hello", "esauflores", host}
}

func handler(w http.ResponseWriter, r *http.Request) {
    simple := SimpleFactory(r.Host)

    jsonOutput, _ := json.Marshal(simple)

    w.Header().Set("Content-Type", "application/json")

    fmt.Fprintln(w, string(jsonOutput))
}

func main() {
    fmt.Println("Server started on port 4444")
    http.HandleFunc("/", handler)
    log.Fatal(http.ListenAndServe(":4444", nil))
}
EOF
```

When you cannot write a test for some code, change the shape of the code
first. Testability is a design pressure, not a tool problem.

### Step 2: Write the test

Make the file `main_test.go` next to `main.go`:

```sh
cd ~/Projects/ai-assisted-devops-2026-work
cat > main_test.go <<'EOF'
package main

import "testing"

func TestSimpleFactory(t *testing.T) {
    f := SimpleFactory("http://localhost")

    if f.Url != "http://localhost" {
        t.Errorf("feature incorrect, got %s, want: %s ", f.Url, "http://localhost")
    }
}
EOF
```

### Step 3: Make a Go module and run the test

```sh
cd ~/Projects/ai-assisted-devops-2026-work
test -f go.mod || go mod init github.com/esauflores/cs406bkk-ai-assisted-devops
go mod edit -go=1.27.3
go mod tidy
go test ./...
```

Expected output:

```text
ok  	github.com/esauflores/cs406bkk-ai-assisted-devops	0.002s
```

- `go mod init` makes `go.mod`, with the module path and the Go version.
- `go mod edit -go=1.27.3` sets the Go version to the version in Jenkins.
  Without it, `go mod init` writes the version of your local Go.
- `go mod tidy` finds the dependencies. This app uses only the standard
  library, so there is no `go.sum`.

If the test cannot find `SimpleFactory`, do Step 1 first.

### Step 4: Add a Test stage

Add a `Test` stage before the `Build` stage in the `Jenkinsfile`:

```sh
cd ~/Projects/ai-assisted-devops-2026-work
cat > Jenkinsfile <<'EOF'
pipeline {
    agent any

    triggers {
        pollSCM('H/5 * * * *')   // look at the repository about every 5 minutes
    }

    tools {
        go "1.27.3"
    }

    stages {
        stage('Test') {
            steps {
                sh "go test ./..."
            }
        }
        stage('Build') {
            steps {
                sh "go build -o main main.go"
            }
        }
    }
}
EOF
```

### Step 5: Commit and push

```sh
cd ~/Projects/ai-assisted-devops-2026-work
git add main.go main_test.go go.mod Jenkinsfile
git commit -m "Extract SimpleFactory, test it, and run the tests before the build"
git push
```

Add `go.sum` only if it exists.

## Part B: Run the pipeline

### Step 6: Make the Pipeline job

Each new playground has a new, empty Jenkins. The repository stays, but the
jobs do not. Make the job again:

1. Open the **Jenkins** tab. Sign in with `admin` / `admin`.
2. Click **New Item**. Type the name `myapp-build-pipeline`. Select
   **Pipeline**, then click **OK**.
3. In **Pipeline** > **Definition**, select **Pipeline script from SCM**.
4. In **SCM**, select **Git**.
5. In **Repository URL**, type
   `https://github.com/esauflores/cs406bkk-ai-assisted-devops.git`.
6. In **Branch Specifier**, type `*/01_build_systems/05_unit_testing`.
7. Keep **Script Path** as `Jenkinsfile`. Click **Save**.

### Step 7: Build

Click **Build Now**. The build shows two green stages: `Test`, then `Build`.
This first build also registers the `pollSCM` trigger, so later pushes
start builds by themselves. The console output includes:

```text
[Pipeline] { (Test)
+ go test ./...
ok  	github.com/esauflores/cs406bkk-ai-assisted-devops	0.002s
[Pipeline] { (Build)
+ go build -o main main.go
Finished: SUCCESS
```

Then make the workspace path that the check reads. Run this in the
terminal of the `jenkins` machine. The files belong to the `jenkins` user,
so use `sudo -u jenkins`:

```sh
sudo -u jenkins mkdir -p /var/lib/jenkins/workspace
sudo -u jenkins ln -sfn /var/lib/jenkins/jobs/myapp-build-pipeline/workspace /var/lib/jenkins/workspace/myapp-build-pipeline
sudo -u jenkins ls /var/lib/jenkins/workspace/myapp-build-pipeline/
```

Expected output: `Jenkinsfile  README.md  app.rb  go.mod  main  main.go
main_test.go`.

Check `verify_test_stage` turns green in about 10 seconds.

## Part C: See a red pipeline

### Step 8: Break the test on purpose

Change the expected value in `main_test.go`, then push:

```sh
cd ~/Projects/ai-assisted-devops-2026-work
sed -i 's|if f.Url != "http://localhost"|if f.Url != "http://wrong-host-on-purpose"|' main_test.go
git commit -am "Break the test on purpose"
git push
```

Click **Build Now** (or wait 5 minutes or less for the poll). The `Test`
stage goes red, and the `Build` stage does not run:

```text
--- FAIL: TestSimpleFactory (0.00s)
    main_test.go:9: feature incorrect, got http://localhost, want: http://localhost
FAIL
Stage "Build" skipped due to earlier failure(s)
Finished: FAILURE
```

The message says `want: http://localhost`, because the text of the message
has the old value. Only the `if` line changed. A better test keeps the
expected value in one variable and uses it in the `if` and in the
message.

### Step 9: Repair the test

```sh
cd ~/Projects/ai-assisted-devops-2026-work
git revert --no-edit HEAD
git push
```

Build again. The pipeline is green again.

A pipeline with a test stage first is a quality gate:

- Green: the code compiles, and its tests pass on a clean machine.
- Red: stop and look. Do not ship.

## Questions for your agent

- Is this a good test? Name three inputs that it does not test, and why
  each one is important.
- Why does the `Test` stage come before the `Build` stage? When can
  "Build before Test" be correct?
- If the `Test` stage fails, what happens to the `Build` stage?
- What do `go.mod` and `go.sum` do? Compare them with `package.json` and
  `package-lock.json`, or `Gemfile` and `Gemfile.lock`.
- Why must a failed test fail the whole pipeline, and not only give a
  warning?
