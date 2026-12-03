# Your First Build Pipeline (tutorial)

The original text is in [description.md](description.md). This file gives
the same steps for our repository.

- Status: tested on 2026-12-02. Check `verify_port` passed. The manual CI
  loop (Part C) works.
- Page: https://labs.iximiuz.com/tutorials/your-first-build-pipeline-cs406bkk26-d6a13106
- Checks: 1 (`verify_port`: the app runs on port 4444)
- Repository: https://github.com/esauflores/cs406bkk-ai-assisted-devops
- Branch: `01_build_systems/03_your_first_build_pipeline`. It has
  `main.go`, `app.rb` and this `README.md` at the root.

In this tutorial, you make a Jenkins **Freestyle** job by hand in the
Jenkins web UI. There is no Jenkinsfile. The job:

1. Clones the repository.
2. Builds the Go app with `go build`.

Then you run the binary that Jenkins made.

Our repository is different from the description in two ways:

- `main` holds the notes and has no code. The code is on the task branch,
  so the job uses that branch, not `*/main`.
- The code is at the root of the branch, not in `app/`. So the build step
  has no `cd app`.

The playground is also different from the description: the job workspace is
`/var/lib/jenkins/jobs/myapp-build/workspace`. The path
`/var/lib/jenkins/workspace/myapp-build` in the description does not exist.

## Part A: Make the job

### Step 1: Sign in to Jenkins

1. Open the **Jenkins** tab of the playground.
2. Sign in with the user name `admin` and the password `admin`.

The playground sets this password with JCasC (Jenkins Configuration as
Code). A real Jenkins makes a one-time password in
`/var/lib/jenkins/secrets/initialAdminPassword`.

### Step 2: Make a Freestyle job

1. Click **New Item**.
2. Type the name `myapp-build`.
3. Select **Freestyle project**, then click **OK**.
4. In **Source Code Management**, select **Git**.
5. In **Repository URL**, type
   `https://github.com/esauflores/cs406bkk-ai-assisted-devops.git`.
6. In **Branch Specifier**, type
   `*/01_build_systems/03_your_first_build_pipeline`.
7. Click **Save**.

### Step 3: Run the job

1. On the job page, click **Build Now**.
2. Click the build number (`#1`), then **Console Output**.

The output shows `Checking out Revision ...
(refs/remotes/origin/01_build_systems/03_your_first_build_pipeline)`, then
`Finished: SUCCESS`. The job does
not build anything yet. It only gets the source code.

Look at the files in the terminal of the `jenkins` machine:

```sh
ls -l /var/lib/jenkins/jobs/myapp-build/workspace
```

Expected output: `README.md`, `app.rb` and `main.go`.

## Part B: Add the build step

### Step 4: Add Go and a shell step

1. On the job page, click **Configure**.
2. In **Environment**, select **Set up Go programming language tools**.
   The version `1.27.3` is already selected. It is the only version.
3. In **Build Steps**, click **Add build step**, then
   **Execute shell**. Type this command:

   ```text
   go build -o main main.go
   ```

4. Click **Save**.

### Step 5: Build

1. Click **Build Now**.
2. Open the **Console Output** of the new build.

The output ends with:

```text
+ go build -o main main.go
Finished: SUCCESS
```

 The binary is at
`/var/lib/jenkins/jobs/myapp-build/workspace/main`.

Jenkins uses the exit code of the last command. `0` is success. Any other
value is a failure, and the build shows red. To see the exit code of the
last command in a shell, run `echo $?`.

### Step 6: Run the binary

Run the binary that Jenkins made, in the terminal of the `jenkins` machine:

```sh
/var/lib/jenkins/jobs/myapp-build/workspace/main
```

Expected output:

```text
Server started on port 4444
```

The server runs in the foreground. Open the **App** tab. It shows:

```text
{"Name":"Hello","Description":"World","Url":"..."}
```

The item branch already has the Part C change. When you build from it,
the App tab shows `"Description":"esauflores"` already in this step.

Check `verify_port` ("Waiting for application to run...") turns green.

## Part C: Close the CI loop by hand

### Step 7: Change the code and push

In your clone of the repository, on the branch
`01_build_systems/03_your_first_build_pipeline`, change
`Description` from `"World"` to your name in `main.go`:

```sh
cd ~/Projects/ai-assisted-devops-2026-work
sed -i 's/"Hello", "World"/"Hello", "esauflores"/' main.go
git commit -am "Set the description to my name"
git push
```

### Step 8: Build and run again

1. In the terminal where the server runs, push `Ctrl+C` to stop it.
2. In Jenkins, click **Build Now**. The **Console Output** shows the new
   commit (`Commit message: "Set the description to my name"`), then
   `go build` again.
3. Run the binary again:

   ```sh
   /var/lib/jenkins/jobs/myapp-build/workspace/main
   ```

4. Open the **App** tab again. It shows:

   ```text
   {"Name":"Hello","Description":"esauflores","Url":"..."}
   ```

This is "manual CI": after each push, you click **Build Now**. The next
tutorial makes Jenkins start the build itself.

## Discussion

Benefits of CI:

- Jenkins builds every commit. A broken change shows a short time after
  the push.
- All builds use the same environment, not the environment of one
  developer.

Problems with this Freestyle job:

- The job configuration is in Jenkins, at
  `/var/lib/jenkins/jobs/myapp-build/config.xml`, not in the repository.
  If the Jenkins server is lost, the job is lost.
- There is no history of who changed the build steps, or why.
- To make the same job on a second Jenkins, you must click through the UI
  again.

Pipeline as code (the next tutorial) solves these three problems.

## Questions for your agent

- Where does Jenkins keep the job configuration, and why is that important
  for reproducibility?
- What does `echo $?` print? How does Jenkins use exit codes to decide if a
  step failed?
- If the Jenkins server is lost, what can you make again from the
  repository only?
