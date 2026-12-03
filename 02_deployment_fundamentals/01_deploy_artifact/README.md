# Deploy Artifact (tutorial)

- Status: Live validation passed on 2026-12-03.
- [Lab page](https://labs.iximiuz.com/tutorials/simple-artifact-deploy-cs406bkk26-7728eb05)
- Checks: the lab lists no automated tasks. Verify the HTTP response and service restart.
- [Single-deploy runner and timings](../../OPTIMIZATIONS.md#0201-single-deploy-rerun)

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
Global credentials**. If the credential exists, reuse it and go to the host
key instructions below. If it is absent, create a key at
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

Install the verified host key in
`/var/lib/jenkins/.ssh/known_hosts` on **jenkins**. Give the `jenkins` account
ownership of its `.ssh` directory and `known_hosts` file.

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

### Step 5. Add the Deploy stage

Add the Deploy stage after Build in the `Jenkinsfile`. Add
`options { disableConcurrentBuilds() }` at the pipeline level so runs of this
job use the target one at a time. If the Jenkins job uses a pipeline from
SCM, commit and push the change to its configured branch before you build.

The Deploy stage uses one SSH connection for both commands. It copies the
artifact to a temporary file and then replaces the installed binary.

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
                socket_dir=$(mktemp -d)
                trap 'ssh -S "$socket_dir/ssh" -O exit "$SSH_USER@target" >/dev/null 2>&1 || true; rmdir "$socket_dir"' EXIT
                local_digest=$(sha256sum main | cut -d ' ' -f 1)
                scp -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes -o ControlMaster=auto -o ControlPersist=5 -o ControlPath="$socket_dir/ssh" -i "$SSH_KEY" main "$SSH_USER@target:main.new"
                ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes -o ControlMaster=auto -o ControlPersist=5 -o ControlPath="$socket_dir/ssh" -i "$SSH_KEY" "$SSH_USER@target" 'set -eu
                old_pid=$(systemctl show -p MainPID --value main.service)
                mv -f ~/main.new ~/main
                sudo -n systemctl restart main.service
                new_pid=$(systemctl show -p MainPID --value main.service)
                test "$new_pid" -gt 0
                test "$new_pid" != "$old_pid"
                curl -fsS --retry 3 --retry-connrefused --retry-delay 1 http://localhost:4444/ >&2
                sudo -n sha256sum "/proc/$new_pid/exe" | cut -d " " -f 1' > runtime.digest
                test "$(cat runtime.digest)" = "$local_digest"
                echo "Service restarted and running binary matches the build."
            '''
        }
    }
}
```

Run the pipeline. Expect `SUCCESS` and the message
`Service restarted and running binary matches the build.`
Open the **App** tab and confirm the JSON response. If the restart fails,
read `sudo journalctl -u main.service` on **target**.
