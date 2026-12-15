# Build and Deploy Artifact (challenge)

- Status: live validation passed on 2026-12-15. `myapp` build #1
  (`5bdc83a`) deployed the binary and the unit; the checks `verify_run` and
  `verify_stretch_systemd` passed (2/2). Build #2 succeeded with no cleanup
  between the runs. The kill test restarted the process: `Restart=on-failure`,
  new PID 2295, user `laborant`.
- [Lab page](https://labs.iximiuz.com/challenges/first-deployment-pipeline-cs406bkk26-37a37aef)
- Core check: `verify_run` — the application answers on `target:4444` with
  `"Name":"Hello"`.
- Optional check: `verify_stretch_systemd` — `myapp.service` is enabled,
  `User=` is not root, and `Restart=on-failure`.
- Setup checks: `lab_ssh_host`, `lab_ssh_jenkins`, `setup_app`,
  `jenkins_tweaks`. The playground runs them at start.

The item text is in [description.md](description.md). The playground is
`custom-jenkins-l-127630f8`. It has the machines `jenkins`, `target`,
`docker` and `kubernetes`.

The playground makes the credential `target-ssh` and authorizes its public
key on `target`. The pipeline needs no secret from you.

## The way to follow

| Step | Where | What |
|---|---|---|
| 1 | workstation | Write `Jenkinsfile`, `myapp.service` and `PROMPTS.md`. |
| 2 | workstation | Commit and push the branch. |
| 3 | lab page | Click **START SOLVING**. |
| 4 | jenkins | Check the SSH access. |
| 5 | Jenkins | Seed the job from the branch. |
| 6 | Jenkins | Run the job. |
| 7 | target | Check the application and the unit. |
| 8 | target | Kill the process and read the journal. |
| 9 | lab page | Read the check counter. |

## Preparation on the workstation

### Step 1. Write the pipeline and the unit

```sh
cd ~/Projects/ai-assisted-devops-2026-work
sed -i 's/return Simple{"Hello", "esauflores", host}/return Simple{"Hello", "World", host}/' main.go
cat > myapp.service <<'EOF'
[Unit]
Description=CS406BKK application
After=network.target

[Service]
User=laborant
WorkingDirectory=/home/laborant/myapp
ExecStart=/home/laborant/myapp/main
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF
cat > Jenkinsfile <<'EOF'
pipeline {
    agent any

    triggers {
        pollSCM('H/5 * * * *')
    }

    options {
        disableConcurrentBuilds()
    }

    tools {
        go "1.27.3"
    }

    stages {
        stage('Test') {
            steps {
                sh 'go test ./...'
            }
        }

        stage('Build') {
            steps {
                sh 'go build -o main main.go'
            }
        }

        stage('Deploy') {
            steps {
                withCredentials([sshUserPrivateKey(
                    credentialsId: 'target-ssh',
                    keyFileVariable: 'SSH_KEY',
                    usernameVariable: 'SSH_USER'
                )]) {
                    sh '''set -x
                    SSH="ssh -i $SSH_KEY -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes $SSH_USER@target"
                    SCP="scp -i $SSH_KEY -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes"

                    $SSH "sudo systemctl stop myapp.service || true"

                    $SSH "mkdir -p /home/laborant/myapp"

                    $SCP main $SSH_USER@target:/home/laborant/myapp/main

                    $SCP myapp.service $SSH_USER@target:/tmp/myapp.service

                    $SSH "sudo install -m 644 /tmp/myapp.service /etc/systemd/system/myapp.service"

                    $SSH "sudo systemctl daemon-reload"
                    '''
                }
            }
        }

        stage('Start') {
            steps {
                withCredentials([sshUserPrivateKey(
                    credentialsId: 'target-ssh',
                    keyFileVariable: 'SSH_KEY',
                    usernameVariable: 'SSH_USER'
                )]) {
                    sh '''set -x
                    SSH="ssh -i $SSH_KEY -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes $SSH_USER@target"

                    $SSH "sudo systemctl enable myapp.service"

                    $SSH "sudo systemctl restart myapp.service"
                    '''
                }
            }
        }

        stage('Verify') {
            steps {
                sh '''set -x
                for i in $(seq 1 10); do
                    if curl -fsS http://target:4444/ | grep -q '"Name":"Hello"'; then
                        echo "the application answers"
                        exit 0
                    fi

                    sleep 2
                done

                echo "the application does not answer"
                exit 1
                '''
            }
        }
    }
}
EOF
```

The description in `main.go` becomes `World`, because the item names that
value. The test reads `Url` only, so it still passes.

`scp` carries the binary and the unit. The pipeline holds the key in
`SSH_KEY`; the repository has no key file.

`Deploy` copies the files. `Start` enables and restarts the unit.
`Verify` calls the application 10 times, 2 seconds apart.

A second run of the pipeline is safe: it stops the unit first, and
`restart` starts the new binary. `start` would keep the old process.

Done when: `Jenkinsfile`, `myapp.service` and `PROMPTS.md` exist in the
branch root.

### Step 2. Commit and push the branch

```sh
cd ~/Projects/ai-assisted-devops-2026-work
git add Jenkinsfile myapp.service PROMPTS.md main.go
git commit -m "Deploy the binary to the target machine with systemd"
git push -u origin 02_deployment_fundamentals/04_build_and_deploy_artifact
```

Done when: `git log --oneline -1` shows the new commit and the push
succeeds.

## In the lab

### Step 3. Start the challenge

Click **START SOLVING** on the lab page. The playground runs for two
hours. All units use the playground `custom-jenkins-l-127630f8`.

Done when: the page shows the tabs **Jenkins**, `target`, `docker` and
`kubernetes`, and the header shows **Tasks 4/6** (the four setup checks).

### Step 4. Check the SSH access

Run on **jenkins**:

```sh
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes \
    -i ~/.ssh/jenkins laborant@target whoami
```

Done when: the output shows `laborant`.

### Step 5. Seed the job from the branch

In the **Jenkins** tab, sign in as `admin` / `admin`. Open **seedRemote** →
**Build with Parameters**:

- `REPO`: `https://github.com/esauflores/cs406bkk-ai-assisted-devops.git`
- `BRANCH`: `02_deployment_fundamentals/04_build_and_deploy_artifact`

Done when: the seed build is `SUCCESS`. The console names the new job.

### Step 6. Run the job

Open the new job and click **Build Now**.

Done when: the build is `SUCCESS`, and the console shows the copied
binary, the copied unit, `Enabled`, and `the application answers`.

### Step 7. Check the application and the unit

Run on **target**:

```sh
curl -s http://localhost:4444/
systemctl is-enabled myapp.service
systemctl show myapp.service -p User -p Restart
```

Done when: the reply is `{"Name":"Hello","Description":"World",...}`,
the unit is `enabled`, `User=laborant` and `Restart=on-failure`.

### Step 8. Kill the process and read the journal

```sh
sudo pkill -9 -f 'myapp/main'
sleep 4
systemctl is-active myapp.service
sudo journalctl -u myapp.service -n 4 --no-pager -o cat
curl -s http://localhost:4444/
```

Done when: the unit is `active` again, the journal shows
`Scheduled restart job` and `Started myapp.service`, and the application
answers.

`systemctl kill --signal=SIGKILL` fails in this playground with
`Failed to send signal SIGKILL to auxiliary processes`. `pkill` does the
same test.

### Step 9. Read the check counter

Look at the header of the lab page.

Done when: the header shows **Tasks 6/6**. The challenge changes to
`solved` by itself. It has no **COMPLETE** button.

### Step 10. Answer the questions

1. What does the pipeline need to know before `scp` can work, and which
   part of that does the playground give you?
2. Why is `restart` correct for a second run, and `start` not?
3. What does the `Verify` stage catch that a successful `scp` does not?
4. Which line would fail on a second run without the `stop` call?