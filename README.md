# Deploy Artifact (tutorial)

- Status: Live validation passed on 2026-12-03.
- [Lab page](https://labs.iximiuz.com/tutorials/simple-artifact-deploy-cs406bkk26-7728eb05)
- Checks: the lab lists no automated tasks. Verify the HTTP response and service restart.

### Step 1. Build the artifact

Open the **Jenkins** tab. Sign in with the lab credentials `admin` / `admin`.
Run **seedRemote** with **Build with Parameters**. Set `REPO` to the course
repository URL and `BRANCH` to `01_build_systems/05_unit_testing`.
Run the generated **myapp** job. Confirm that the Build stage produces
`/var/lib/jenkins/jobs/myapp/workspace/main`.

### Step 2. Copy and run the artifact

Read the target's Ed25519 host public key from
`/etc/ssh/ssh_host_ed25519_key.pub` on the **target** console. Add it to
`~/.ssh/known_hosts` on **jenkins** as a line with the format
`target ssh-ed25519 PUBLIC_KEY`. Use the lab's existing shell identity for
the manual copy.

Run on **jenkins**.

```sh
scp -o BatchMode=yes -o StrictHostKeyChecking=yes \
    /var/lib/jenkins/jobs/myapp/workspace/main laborant@target:
```

Run `~/main` on **target**. Open the **App** tab to check the JSON response.
Press Ctrl+C in the target terminal before you start the systemd service.

### Step 3. Configure Jenkins SSH access

Check for `target-ssh` under **Manage Jenkins → Credentials → System →
Global credentials**. If the credential exists, reuse it and go to Step 4.
If it is absent, create a key at
`~/.ssh/jenkins` on **jenkins** as shown in the SSH tutorial.
[SSH Public and Private Keys](https://labs.iximiuz.com/tutorials/ssh-public-private-keys-cs406bkk26-76406e15)

On **target**, set the mode of `~/.ssh/authorized_keys` to `600`. Append the
deployment public key on a new line. Keep the existing tunnel key. Check
that the deployment key works from **jenkins**.

```sh
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes -i ~/.ssh/jenkins laborant@target whoami
```

Expect `laborant`. In Jenkins, add an **SSH Username with private key**
credential with ID `target-ssh` and username `laborant`. Enter the deployment
private key in the credential form.

### Step 4. Install the service on target

```sh
sudo tee /etc/systemd/system/main.service >/dev/null <<'UNIT'
[Unit]
Description=My Application Service
After=network.target

[Service]
User=laborant
ExecStart=/home/laborant/main
Restart=on-failure

[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now main.service
systemctl is-enabled main.service
systemctl is-active main.service
curl -fsS http://localhost:4444/
```

Expect `enabled`, `active`, and a JSON response. As `laborant`, run
`sudo -n systemctl restart main.service` to check the permission used by
Jenkins. Record `/proc/sys/kernel/random/boot_id` and reboot **target**.
Confirm that the boot ID changes. Repeat the three service checks.

### Step 5. Run the deployment pipeline

Run **seedRemote** again with the same `REPO`. Set `BRANCH` to
`02_deployment_fundamentals/01_deploy_artifact`. This updates **myapp** to load
the Deploy stage from the branch. The pipeline runs one build of this job
at a time. [Jenkinsfile](https://github.com/esauflores/cs406bkk-ai-assisted-devops/blob/02_deployment_fundamentals/01_deploy_artifact/Jenkinsfile)

The Deploy stage copies the artifact to a temporary file. It then replaces
the installed binary and restarts the service. In this lab, Jenkins uses
`StrictHostKeyChecking=no` to accept a new host key without a prompt.

```groovy
stage('Deploy') {
    steps {
        withCredentials([sshUserPrivateKey(
            credentialsId: 'target-ssh',
            keyFileVariable: 'SSH_KEY',
            usernameVariable: 'SSH_USER'
        )]) {
            sh '''
                set +x
                scp -o StrictHostKeyChecking=no -i "$SSH_KEY" \
                    main "$SSH_USER@target:main.new"
                ssh -o StrictHostKeyChecking=no -i "$SSH_KEY" "$SSH_USER@target" \
                    'mv -f ~/main.new ~/main && sudo -n systemctl restart main.service'
            '''
        }
    }
}
```

Run the pipeline. Expect `SUCCESS`.
Open the **App** tab and confirm the JSON response. If the restart fails,
read `sudo journalctl -u main.service` on **target**.
