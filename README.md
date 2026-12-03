# Deploy with Ansible (tutorial)

- Status. Live validation passed on 2026-12-03.
- [Lab page](https://labs.iximiuz.com/tutorials/deploy-with-ansible-cs406bkk26-8585fb30)
- Checks. `lab_ssh_host` and `lab_ssh_jenkins` initialize SSH. `verify_run` checks the application.

### Step 1. Verify the provisioned SSH connection

On **jenkins**, check Ansible and SSH. The lab supplies the deployment key
and the Jenkins credential `target-ssh`.

```sh
ansible-playbook --version
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes \
    -i ~/.ssh/jenkins laborant@target whoami
```

Expect an Ansible version and `laborant`.

### Step 2. Deploy twice with Ansible

On **jenkins**, clone the course branch and build the application.

```sh
git clone --branch 02_deployment_fundamentals/03_deploy_with_ansible \
    https://github.com/esauflores/cs406bkk-ai-assisted-devops.git ansible-app
cd ansible-app
/usr/local/go/bin/go build -o main main.go
ansible-playbook -i hosts.ini --private-key "$HOME/.ssh/jenkins" --user laborant playbook.yml
ansible-playbook -i hosts.ini --private-key "$HOME/.ssh/jenkins" --user laborant playbook.yml
```

The first run installs the artifact and service. The second run must
report `changed=0`. The handler restarts the service when the artifact or
unit file changes. The inventory keeps strict host verification. Each
caller supplies its key as a command option.

### Step 3. Verify the service after a reboot

On **target**, record the boot ID and verify the service before you reboot.

```sh
cat /proc/sys/kernel/random/boot_id
systemctl is-enabled main.service
systemctl is-active main.service
curl -fsS http://localhost:4444/
```

Run `sudo reboot` on **target**. After the terminal reconnects, repeat the
checks. Expect a different boot ID, `enabled`, `active`, and the JSON response.

### Step 4. Deploy from Jenkins

In Jenkins, run **seedRemote** with the course repository URL and branch
`02_deployment_fundamentals/03_deploy_with_ansible`. Run **myapp** twice.
Its `Jenkinsfile` binds `target-ssh` and passes the key to Ansible.

Expect `SUCCESS` and a `PLAY RECAP` in both builds. The second build must
report `changed=0`. Confirm the JSON response in the **App** tab and check
that `verify_run` passes.
