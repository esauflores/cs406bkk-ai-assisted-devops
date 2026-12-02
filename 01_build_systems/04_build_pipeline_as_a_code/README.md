# Build Pipeline As a Code (tutorial)

The original text is in [description.md](description.md). This file gives
the same steps for our repository.

- Status: tested on 2026-12-02. Check `verify_port` passed. The poll
  trigger and the Multibranch job work.
- Page: https://labs.iximiuz.com/tutorials/build-pipeline-as-a-code-cs406bkk26-ac868d14
- Checks: 1 (`verify_port`: the app runs on port 4444)
- Repository: https://github.com/esauflores/cs406bkk-ai-assisted-devops
- Branch: `01_build_systems/04_build_pipeline_as_a_code`. It has `main.go`,
  `app.rb`, `Jenkinsfile` and this `README.md` at the root.

In the previous tutorial, the build steps were in the Jenkins job
configuration. In this tutorial, the build steps are in a `Jenkinsfile` in
the repository. You still make the Jenkins jobs by hand in the web UI.

Our repository is different from the description:

- `main` holds the notes and has no code. The jobs use the item branch,
  not `*/main`.
- The build step is `go build -o main main.go`, so the binary always has
  the name `main`.
- In this playground, the job workspace is
  `/var/lib/jenkins/jobs/JOB/workspace`. The path
  `/var/lib/jenkins/workspace/JOB` in the description does not exist.

## Part A: Write the Jenkinsfile

### Step 1: Add the Jenkinsfile

Make the file `Jenkinsfile` at the root of the branch:

```sh
cd ~/Projects/ai-assisted-devops-2026-work
cat > Jenkinsfile <<'EOF'
pipeline {
    agent any

    tools {
        go "1.27.3"
    }

    stages {
        stage('Build') {
            steps {
                sh "go build -o main main.go"
            }
        }
    }
}
EOF
git add Jenkinsfile
git commit -m "Add a Jenkinsfile that builds the app"
git push
```

A declarative pipeline has three blocks:

- `agent`: where the pipeline runs. `any` means any Jenkins agent.
- `tools`: the tools for the build. The playground declares Go `1.27.3`
  with JCasC (**Manage Jenkins** > **Tools**). The Go files are in
  `/usr/local/go`.
- `stages`: what the pipeline does, in order.

Push the file before the next step. Jenkins reads the `Jenkinsfile` from
GitHub, not from your computer.

## Part B: Make the Pipeline job

### Step 2: Sign in to Jenkins

1. Open the **Jenkins** tab of the playground.
2. Sign in with the user name `admin` and the password `admin`.

### Step 3: Make the job

1. Click **New Item**.
2. Type the name `myapp-build-pipeline`.
3. Select **Pipeline**, then click **OK**.
4. In **Pipeline** > **Definition**, select **Pipeline script from SCM**.
5. In **SCM**, select **Git**.
6. In **Repository URL**, type
   `https://github.com/esauflores/cs406bkk-ai-assisted-devops.git`.
7. In **Branch Specifier**, type
   `*/01_build_systems/04_build_pipeline_as_a_code`.
8. Keep **Script Path** as `Jenkinsfile`.
9. Click **Save**.

### Step 4: Build

1. Click **Build Now**.
2. Open the **Console Output** of the build.

The output includes:

```text
Checking out Revision ... (refs/remotes/origin/01_build_systems/04_build_pipeline_as_a_code)
Commit message: "Add a Jenkinsfile that builds the app"
+ go build -o main main.go
Finished: SUCCESS
```

### Step 5: Run the binary

The pipeline only builds the app. It does not start the server. Jenkins
stops all the processes of a build when the build ends, so a step such as
`sh "./main &"` does not keep the server running. To run a server for a
long time is a deployment task, not a CI task.

Run the binary in the terminal of the `jenkins` machine:

```sh
/var/lib/jenkins/jobs/myapp-build-pipeline/workspace/main
```

Expected output:

```text
Server started on port 4444
```

Open the **App** tab to see the JSON. Check `verify_port` ("Waiting for
application to run...") turns green.

## Part C: Start builds with a trigger

### Step 6: Poll the repository

Add a `triggers` block, so that Jenkins looks at the repository every
5 minutes and builds when there are new commits:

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
        stage('Build') {
            steps {
                sh "go build -o main main.go"
            }
        }
    }
}
EOF
git commit -am "Poll the repository every 5 minutes"
git push
```

`H/5 * * * *` is cron syntax. `H` spreads the start times of jobs, so two
jobs with the same schedule do not start at the same second.

### Step 7: Register the trigger

Click **Build Now** one time. Jenkins reads a trigger from the
`Jenkinsfile` only during a build. Before that build, the trigger does not
work.

### Step 8: Push a change and wait

Push a small change, for example to `README.md`:

```sh
cd ~/Projects/ai-assisted-devops-2026-work
echo "" >> README.md
git commit -am "Change the README to test the poll trigger"
git push
```

Do not click **Build Now**. In 5 minutes or less, a new build starts by
itself. In the test run, it started about 2.5 minutes after the push. The
build page shows the cause **Started by an SCM change**. To see the polls,
open the job page > **Git Polling Log**.

A GitHub webhook is faster: GitHub tells Jenkins about each push, and the
build starts in about 1 second. The playground cannot get requests from
GitHub, so this tutorial does not use a webhook. The steps are in the
description.

## Part D: Build all branches with a Multibranch Pipeline

### Step 9: Make the Multibranch job

1. Click **New Item**.
2. Type the name `myapp-multibranch`.
3. Select **Multibranch Pipeline**, then click **OK**.
4. In **Branch Sources**, click **Add source** > **Git**.
5. In **Project Repository**, type
   `https://github.com/esauflores/cs406bkk-ai-assisted-devops.git`.
   Keep **Credentials** as `- none -`. The repository is public.
6. Click **Save**.

Jenkins scans the repository ("Branch Indexing"). It makes one sub-job for
each branch that has a `Jenkinsfile` at its root, and builds it. In our
repository, only `01_build_systems/04_build_pipeline_as_a_code` has a
`Jenkinsfile` now. Jenkins shows its name as
`01_build_systems%2F04_build_pipeline_as_a_code`, because a `/` cannot be
in a job name. Later item branches start from this branch, so they also
get a sub-job.

## Discussion

Benefits of a Pipeline job:

- Git shows who changed the build, when and why.
- To go back to an earlier build, revert the commit.
- The build recipe is in the repository, with the source code.
- A pull request review can discuss changes to the build.
- AI agents can help to write a `Jenkinsfile`.

Problems:

- You must learn the Groovy syntax and the available steps. The
  **Pipeline Syntax** link in the job helps you find steps.

## Questions for your agent

- What is the difference between a Freestyle job and a Pipeline job? Why
  is the Pipeline job "infrastructure as code"?
- What does `tools { go "1.27.3" }` do when the pipeline runs?
- Where would you add a stage that runs unit tests before the build?
- What does a Multibranch Pipeline give you that a Pipeline job does not?
- What is the difference between `pipeline { }` (declarative) and
  `node { }` (scripted)?
