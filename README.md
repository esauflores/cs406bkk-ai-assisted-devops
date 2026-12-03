# SSH Public and Private Keys (tutorial)

- Status. Live validation passed on 2026-12-03. The lab lists 0 automated checks.
- [Lab page](https://labs.iximiuz.com/tutorials/ssh-public-private-keys-cs406bkk26-76406e15)
- Checks. Verify the host fingerprint, explicit key login, and SSH agent login.

### Step 1. Generate the client key

On **source**, generate an Ed25519 key for this lab. The prompt on this
machine shows `laborant@jenkins`.

```sh
mkdir -p -m 700 ~/.ssh
test -f ~/.ssh/mykey || ssh-keygen -t ed25519 -N '' -f ~/.ssh/mykey
chmod 600 ~/.ssh/mykey
cat ~/.ssh/mykey.pub
```

Copy the complete public key line. Keep the private key on **source**.

### Step 2. Authorize the public key on the target

On **target**, replace `PASTE_PUBLIC_KEY_HERE` with the public key from
Step 1. Append it on its own line to preserve the existing tunnel key.

```sh
mkdir -p ~/.ssh
chmod 700 ~/.ssh
touch ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
key='PASTE_PUBLIC_KEY_HERE'
grep -qxF "$key" ~/.ssh/authorized_keys || printf '\n%s\n' "$key" >> ~/.ssh/authorized_keys
```

### Step 3. Verify the target host key

Read the host public key and fingerprint from the **target** console.

```sh
cat /etc/ssh/ssh_host_ed25519_key.pub
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

On **source**, replace `PASTE_HOST_KEY_DATA_HERE` with the second field of
the host public key. Add the host key to `known_hosts`.

```sh
host_line='target ssh-ed25519 PASTE_HOST_KEY_DATA_HERE'
touch ~/.ssh/known_hosts
chmod 600 ~/.ssh/known_hosts
grep -qxF "$host_line" ~/.ssh/known_hosts || printf '%s\n' "$host_line" >> ~/.ssh/known_hosts
ssh-keygen -F target -f ~/.ssh/known_hosts | ssh-keygen -lf -
```

Confirm that the fingerprint matches the one from the **target** console.

### Step 4. Test both login methods

On **source**, connect with the private key. Expect `laborant` and `target`
on separate lines.

```sh
ssh -F /dev/null -o BatchMode=yes -o StrictHostKeyChecking=yes \
    -o IdentitiesOnly=yes -i ~/.ssh/mykey laborant@target 'id -un; hostname'
```

Start an SSH agent in a subshell and add the same key. The agent supplies
the key, and the subshell stops the agent when the check ends.

```sh
(
    set -e
    eval "$(ssh-agent -s)"
    trap 'ssh-agent -k >/dev/null' EXIT
    ssh-add ~/.ssh/mykey
    ssh-add -l
    ssh -F /dev/null -o BatchMode=yes -o StrictHostKeyChecking=yes \
        -o IdentityFile=none laborant@target 'id -un; hostname'
)
```

Expect `laborant` and `target` again. Use this key setup as the basis for
the deployment credential in [02 01](https://github.com/esauflores/cs406bkk-ai-assisted-devops/blob/02_deployment_fundamentals/01_deploy_artifact/README.md).
