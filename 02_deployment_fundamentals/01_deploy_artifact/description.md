<!-- Source: https://labs.iximiuz.com/tutorials/simple-artifact-deploy-cs406bkk26-7728eb05 -->

# Deploy Artifact

by  [Maksym Prokopov](https://labs.iximiuz.com/a/maksym-prokopov) · on

[Linux](https://labs.iximiuz.com/tutorials?category=linux)[CI/CD](https://labs.iximiuz.com/tutorials?category=ci-cd)

In this tutorial we learn how to deliver the artifact to the target environment and execute it so it can survive the reboot

[#runtime-enforcement](https://labs.iximiuz.com/tutorials?tag=runtime-enforcement)[#jenkins](https://labs.iximiuz.com/tutorials?tag=jenkins)

> **How to watch this tutorial:** code along or just watch — pick one.

By the end of this tutorial you'll be able to:

- Deliver a built artifact between machines with `scp`
- Configure a Jenkins SSH credential and bind it in a pipeline with `withCredentials`
- Pre-trust a host with `ssh-keyscan` in CI/CD (and explain why `StrictHostKeyChecking=no` is the lazy variant)
- Run a binary as a systemd service that survives reboot and restarts on each redeploy

### The plan

1. Connect the existing build pipeline.
2. Add a deploy stage that `scp`s the artifact to the target machine.
3. Wire SSH credentials into Jenkins so the deploy step can authenticate.
4. Pre-trust the target's fingerprint so the pipeline doesn't hang.
5. Run the artifact under `systemd` so it survives reboot.

> **Hint: Login to Jenkins**
>
> Open Jenkins tab and sign in with username `admin` and password `admin`.
>
> > **Note:** the playground bakes in a default admin password (`admin`/`admin`) via JCasC. In a real Jenkins install you'd read a one-shot bootstrap secret from `/var/lib/jenkins/secrets/initialAdminPassword`; we skip that step here so the lab is reproducible.

> **Hint: Connect your Jenkins Pipeline**
>
> ## Jenkins Pipeline Setup
>
> Connect the existing repository from the previous step.
>
> 1. Run Seed-Remote job and put your repository url.
> 2. Open the dashboard and navigate to the new job.
> 3. Run the job you've created on the previous step.

*Seed Remote Job*

## Deployment Pipeline

Now we have the pipeline that produces the artifact, but we want to deliver the artifact to the target runtime environment and run it.

How? Let's build it.

The simplest delivery ever is using copy command via ssh, namely `scp` - secure copy.

```
scp main laborant@target:
```

Find it on target machine and run it.

Check App tab for the output.

> **✓ Checkpoint** — you've manually `scp`'d the binary from Jenkins to target and run it. This is the shape of "deploy an artifact" at its simplest. The rest of this tutorial is about automating the scp step inside Jenkins and making the running service survive reboot.

### Deploy Stage

When happy with the result, the deployment stage should be as simple as

```
stage('Deploy') {
    steps {
        sh 'scp main laborant@target:~'
    }
}
```

Add this stage to your `Jenkinsfile`, commit, and push. Watch the build run — and fail. Open the console log. You'll see something like:

```
scp: Permission denied (publickey).
```

That's the symptom: Jenkins has no SSH key pair of its own, so it can't authenticate to `target`. The next step is to fix that — but the *how* (asymmetric crypto, public vs. private halves, `authorized_keys`, fingerprints) is its own topic.

> **🔀 Side track — do the SSH tutorial now.** Complete [SSH Public And Private Keys](https://labs.iximiuz.com/tutorials/ssh-public-private-keys-cs406bkk26-76406e15) before continuing here. Two adjustments for this deploy context:
>
> - Name the key `~/.ssh/jenkins` instead of `~/.ssh/mykey` (we'll refer to it that way from here on).
> - On `target`, the playground pre-bakes `~/.ssh/authorized_keys` as mode 0400 to protect the iximiuz tunnel key. `chmod 600 ~/.ssh/authorized_keys` first, then `printf '\n' >> ~/.ssh/authorized_keys` before appending the complete public key. Preserve the existing tunnel key; without the newline the two keys can join into one invalid line.
>
> Come back when `ssh -i ~/.ssh/jenkins laborant@target "echo connected"` works from the jenkins machine.

> **✓ Checkpoint** — you have a working key pair: private at `~/.ssh/jenkins` on jenkins, public appended to `~/.ssh/authorized_keys` on target. SSH between the machines works at the shell level. Next, we teach Jenkins to use that key.

### Add the SSH key to Jenkins credentials

Jenkins needs the private key in its own credential store so the pipeline can use it. Open **Manage Jenkins → Credentials → System → Global credentials → Add Credentials**, then fill in:

- **Kind:** SSH Username with private key
- **ID:** `target-ssh` (this is how the pipeline will refer to it — keep it stable)
- **Username:** `laborant`
- **Private Key:** *Enter directly* → paste the contents of `~/.ssh/jenkins` from the jenkins machine. Get it with:

  ```
  cat ~/.ssh/jenkins
  ```

*Insert private key as credentials*

### Bind the credential in the pipeline

`withCredentials` exposes a stored credential to the shell as environment variables — for an SSH key, you get a path to a temp file holding the private key, plus the username. Update the Deploy stage:

```
stage('Deploy') {
    steps {
        withCredentials([sshUserPrivateKey(
            credentialsId: 'target-ssh',
            keyFileVariable: 'SSH_KEY',
            usernameVariable: 'SSH_USER'
        )]) {
            sh 'scp -i $SSH_KEY main $SSH_USER@target:~'
        }
    }
}
```

> **Why single quotes around the `sh` body?** Groovy interpolates `${VAR}` inside double-quoted strings at pipeline-parse time, which can leak the credential path into the build log. Single quotes pass the string to the shell unchanged, so `$SSH_KEY` is resolved at run-time and stays masked.

Commit and push. The pipeline will still fail — but for a different reason. Read the log.

### Pre-trust the target's fingerprint

The log now shows the build hanging or failing with something like `Host key verification failed`. SSH refuses to connect to a host whose fingerprint it doesn't recognize — in an interactive shell you'd type "yes" once; a non-interactive pipeline has no one to ask.

We need to teach the jenkins machine to recognize `target` before the deploy stage runs. There are two ways.

> **Hint: Another tldr tip**
>
> ```
> tldr ssh-keyscan
> ```

The preferred way is `ssh-keyscan` — it fetches the host's public key non-interactively and appends it to `known_hosts`:

```
mkdir -p ~/.ssh
ssh-keyscan -H target >> ~/.ssh/known_hosts
```

Add this as a step inside the Deploy stage (before the `scp`) so the pipeline pre-trusts `target` on every run.

> **Hint: Another solution is to disable fingerprint check**
>
> Adding `-o StrictHostKeyChecking=no` will skip fingerprint check. Though, for our labs environments it can be fine, it's not advised to use in production.

## Check the deployed artifact

The pipeline now succeeds. Switch to App tab to confirm `main` responds.

But there's a problem: nothing is *running* `main` on `target` automatically — you started it manually earlier. After a reboot, or if `main` crashes, the App tab goes dark. The next step is to make the binary a managed service.

> **Ask the agent:** *"My Jenkins pipeline uses `scp -i $SSH_KEY` with `-o StrictHostKeyChecking=no` to skip fingerprint verification. Why is this convenient but dangerous? What's the attacker scenario where this becomes exploitable? Why is `ssh-keyscan` in a pipeline step better?"*

## Run the artifact under systemd

`systemd` is Linux's service manager — give it a unit file and it'll start your binary on boot, restart it on crash, and capture its logs into `journalctl`.

### systemd unit file (one-time setup on target)

On the **target** machine, save the following to `/etc/systemd/system/main.service`:

```
[Unit]
Description=My Application Service
After=network.target

[Service]
ExecStart=/home/laborant/main
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

Then register and start it:

```
sudo systemctl daemon-reload
sudo systemctl enable --now main.service
sudo systemctl status main.service
```

> **Ask the agent:** *"Explain what `Restart=on-failure` does in this systemd unit file. How does systemd decide whether to retry? Is there a backoff? What's the difference between `Restart=on-failure`, `Restart=always`, and `Restart=on-abnormal`?"*

### Useful systemctl commands

```
sudo systemctl start main.service    # start
sudo systemctl stop main.service     # stop
sudo systemctl status main.service   # status
sudo journalctl -u main.service      # logs
```

### Restart the service on every redeploy

systemd doesn't watch the binary path for changes. After Jenkins `scp`s a new `main`, the running service is still the **old** one — your changes won't take effect until you restart it. Add an `ssh` step to the Deploy stage so the pipeline restarts the service after delivering the binary:

```
stage('Deploy') {
    steps {
        withCredentials([sshUserPrivateKey(
            credentialsId: 'target-ssh',
            keyFileVariable: 'SSH_KEY',
            usernameVariable: 'SSH_USER'
        )]) {
            sh '''
                scp -i $SSH_KEY main $SSH_USER@target:~
                ssh -i $SSH_KEY $SSH_USER@target 'sudo systemctl restart main.service'
            '''
        }
    }
}
```

> **✓ Checkpoint** — your service runs under systemd on `target`, survives `sudo systemctl stop`/`start`, comes back after a reboot because of `enable`, **and** picks up the new binary after every pipeline run because the Deploy stage restarts it.

### Stretch: deliver the unit file from the pipeline

Right now, `main.service` is a one-time manual step on `target`. Could the pipeline deliver it instead? Sketch the approach: where would the unit file live in the repo, how would Jenkins copy it across, when would you `daemon-reload`, and what happens if the unit file already exists with different contents? You don't have to build this — just describe what would change.

## Deepen your understanding

Ask your agent to explain one concept from this tutorial you're least sure about.

Candidates:

- What exactly does `systemctl enable --now` do, and how is it different from just `start`?
- Why is `After=network.target` needed in the systemd unit? What would go wrong without it?
- What's the difference between a systemd user service and a system service? When would each be appropriate?
- What does `withCredentials` actually do under the hood — where does `$SSH_KEY` live during the stage, what happens to it after, and why is binding a temp file path safer than putting the private key directly in an environment variable?
