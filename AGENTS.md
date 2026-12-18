# AGENTS.md: solve the Final Exam

## Rules for the agent

- Do the steps in order. Do not skip a step.
- Run each command exactly as it is written. Change only `YOUR_NAME`, `YOUR_USER` and `YOUR_REPO`.
- Never put a token or a key in a file of the repo.
- You may open the Jenkins Credentials pages and make the credential `target-ssh`. Never print or save the private key.
- Do not push to a repo that is not the user's.
- Save the screenshots in `docs/img`.
- If a step has no fix in this file, stop and report.

- Status: Tested on 2026-12-18: 5/5 checks (build #3 on commit 24bae6a).
- [Lab page](https://labs.iximiuz.com/challenges/devops-exam-cs406bkk26-998b838b)
- The exam text is in [description.md](description.md).

The playground has the machines `jenkins`, `target`, `docker` and
`kubernetes`. The Jenkins login is `admin` / `admin`.

| Check | It turns green when |
|---|---|
| `verify_target` | the systemd service `myapp` on `target` answers on port 4444 |
| `verify_docker` | the container `myapp` on `docker` answers on port 4444 |
| `verify_kubernetes` | a pod with the label `app=myapp` runs |
| `verify_kubernetes_deployment` | the Deployment `myapp` has `readyReplicas >= 1` |
| `verify_kubernetes_service` | the Service `myapp` sends requests to the app on port 4444 |

## What the pipeline does

1. `Trust hosts`: adds the SSH host keys of `target` and `docker`.
2. `Test`: builds the Dockerfile stage `test`, which runs `node --test`.
3. `Build Image`: builds the image and pushes it to `ttl.sh` (no login, 2 h).
4. `Deploy target`: Ansible installs Node.js 24, the app and the systemd service.
5. `Deploy docker`: Docker Compose starts the container and waits for its healthcheck.
6. `Deploy kubernetes`: kubectl applies the Deployment and the Service, and waits.

## Step 1. Make the files

Do Step 1 and Step 2 on your own machine. You need git, and Node.js 24 or Docker.
The app port is 4444 in all files, because `src/index.js` listens on 4444
and the checks call this port.

```sh
mkdir -p ~/final-exam/src ~/final-exam/deploy/docker ~/final-exam/deploy/ansible ~/final-exam/deploy/k8s ~/final-exam/scripts

cd ~/final-exam
```

The app, the unit test and the package file:

```sh
cat > .gitignore <<'EOF'
node_modules/
EOF

cat > src/index.js <<'EOF'
const express = require('express')
const app = express()
const port = 4444

function Sample(host) {
  return { name: "Hello", description: "World", url: host }
}

app.get('/', (req, res) => {
  res.json(Sample(req.headers.host))
})

var server = app.listen(port, () => {
  console.log(`Listening on port ${port}`)
})

process.on('SIGINT', () => {
  console.log('Stopping ...');
  server.close(() => {
    console.log('Stopped');
  });
});

module.exports = {
  Sample,
  server
};
EOF

cat > src/index.test.js <<'EOF'
const test = require('node:test');
const assert = require('assert/strict');
const { Sample, server } = require('./index');
test('Sample test',
     () => assert.equal(Sample("localhost").url,
                       "localhost"));
server.close();
EOF

cat > package.json <<'EOF'
{
  "name": "myapp",
  "version": "1.0.0",
  "main": "src/index.js",
  "scripts": {
    "test": "node --test"
  },
  "dependencies": {
    "express": "^5"
  }
}
EOF
```

The images, the systemd unit and the Compose file:

```sh
cat > deploy/docker/Dockerfile <<'EOF'
FROM node:24-alpine AS test
WORKDIR /usr/app
COPY package*.json ./
RUN npm ci
COPY src/ ./src/
RUN node --test

FROM node:24-alpine
WORKDIR /usr/app
COPY package*.json ./
RUN npm ci --omit=dev
# Copying src from the test stage makes the test stage run on every build
COPY --from=test /usr/app/src ./src
USER node
EXPOSE 4444
CMD ["node","src/index.js"]
EOF

cat > deploy/k8s/Dockerfile <<'EOF'
# Copy of ../docker/Dockerfile for the k8s folder. Build from the repo root: docker build -f deploy/k8s/Dockerfile .
FROM node:24-alpine AS test
WORKDIR /usr/app
COPY package*.json ./
RUN npm ci
COPY src/ ./src/
RUN node --test

FROM node:24-alpine
WORKDIR /usr/app
COPY package*.json ./
RUN npm ci --omit=dev
# Copying src from the test stage makes the test stage run on every build
COPY --from=test /usr/app/src ./src
USER node
EXPOSE 4444
CMD ["node","src/index.js"]
EOF

cat > deploy/ansible/myapp.service <<'EOF'
[Unit]
Description=Exam NodeJS app
After=network.target

[Service]
User=laborant
WorkingDirectory=/home/laborant/myapp
ExecStart=/usr/bin/node /home/laborant/myapp/index.js
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF

cat > deploy/docker/compose.yaml <<'EOF'
services:
  myapp:
    image: ${IMAGE}
    container_name: myapp
    restart: unless-stopped
    ports:
      - "4444:4444"
    healthcheck:
      test: ["CMD", "wget", "-qO-", "http://localhost:4444/"]
      interval: 5s
      timeout: 3s
      retries: 10
      start_period: 5s
EOF
```

The Ansible inventory and playbook:

```sh
cat > deploy/ansible/hosts.ini <<'EOF'
[targets]
target ansible_user=laborant
EOF

cat > deploy/ansible/playbook.yml <<'EOF'
- name: Deploy myapp as a systemd service
  hosts: targets
  become: true
  tasks:
    - name: Read the Node.js version
      ansible.builtin.command: node -v
      register: node_version
      changed_when: false
      failed_when: false

    - name: Install Node.js 24  # noqa: command-instead-of-module
      ansible.builtin.shell: >
        curl -fsSL https://deb.nodesource.com/setup_24.x -o /tmp/nodesource_setup.sh
        && bash /tmp/nodesource_setup.sh
        && apt-get install -y nodejs
      when: not (node_version.stdout | default('')).startswith('v24')
      changed_when: true

    - name: Make the app directory
      ansible.builtin.file:
        path: /home/laborant/myapp
        state: directory
        owner: laborant
        group: laborant
        mode: '0755'

    - name: Copy the app files
      ansible.builtin.copy:
        src: "{{ playbook_dir }}/../../{{ item.src }}"
        dest: /home/laborant/myapp/{{ item.dest }}
        owner: laborant
        group: laborant
        mode: '0644'
      loop:
        - { src: src/index.js, dest: index.js }
        - { src: package.json, dest: package.json }
        - { src: package-lock.json, dest: package-lock.json }
      notify: Restart myapp.service

    - name: Install the dependencies
      become: false
      ansible.builtin.command:
        cmd: npm ci --omit=dev
        chdir: /home/laborant/myapp
      changed_when: true

    - name: Install the service unit
      ansible.builtin.copy:
        src: myapp.service
        dest: /etc/systemd/system/myapp.service
        mode: '0644'
      notify: Restart myapp.service

    - name: Start and enable the service
      ansible.builtin.systemd:
        name: myapp.service
        daemon_reload: true
        enabled: true
        state: started

    - name: Restart the service now if a file changed
      ansible.builtin.meta: flush_handlers

    - name: Wait until the app answers
      ansible.builtin.uri:
        url: http://localhost:4444/
        return_content: true
      register: result
      until: result.status == 200 and '"name":"Hello"' in result.content
      retries: 10
      delay: 2

  handlers:
    - name: Restart myapp.service
      ansible.builtin.systemd:
        name: myapp.service
        state: restarted
EOF
```

The kubeconfig script. You run it once on `jenkins` in Step 4:

```sh
cat > scripts/setup-kubeconfig.sh <<'EOF'
#!/usr/bin/env bash
# Run once on the jenkins machine as laborant.
# Writes /var/lib/jenkins/.kube/config for the user jenkins.
# The token lasts 24 h. Run the script again to get a new token.
set -euo pipefail
set +x

KUBE="ssh -o StrictHostKeyChecking=accept-new laborant@kubernetes"
CONFIG=/var/lib/jenkins/.kube/config

$KUBE 'kubectl get serviceaccount jenkins-robot >/dev/null 2>&1 || kubectl create serviceaccount jenkins-robot'

$KUBE 'kubectl get rolebinding jenkins-robot-binding >/dev/null 2>&1 || kubectl create rolebinding jenkins-robot-binding --clusterrole=cluster-admin --serviceaccount=default:jenkins-robot'

TOKEN=$($KUBE 'kubectl create token jenkins-robot --duration=24h')

if [ -z "$TOKEN" ]; then
    echo "no token" >&2
    exit 1
fi

sudo -u jenkins mkdir -p /var/lib/jenkins/.kube

sudo -u jenkins kubectl config --kubeconfig="$CONFIG" set-cluster k3s --server=https://kubernetes:6443 --insecure-skip-tls-verify=true

sudo -u jenkins kubectl config --kubeconfig="$CONFIG" set-credentials jenkins-robot --token="$TOKEN"

sudo -u jenkins kubectl config --kubeconfig="$CONFIG" set-context k3s --cluster=k3s --user=jenkins-robot --namespace=default

sudo -u jenkins kubectl config --kubeconfig="$CONFIG" use-context k3s

sudo -u jenkins chmod 600 "$CONFIG"

# The RoleBinding gives rights in the namespace default only, so test with pods, not nodes.
sudo -u jenkins env KUBECONFIG="$CONFIG" kubectl get pods

echo "kubeconfig ok: $CONFIG"
EOF

chmod +x scripts/setup-kubeconfig.sh
```

The Kubernetes files:

```sh
cat > deploy/k8s/deployment.yaml <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: myapp
  labels:
    app: myapp
spec:
  replicas: 1
  selector:
    matchLabels:
      app: myapp
  template:
    metadata:
      labels:
        app: myapp
    spec:
      containers:
      - name: myapp
        image: IMAGE_PLACEHOLDER
        ports:
        - containerPort: 4444
        readinessProbe:
          httpGet:
            path: /
            port: 4444
        resources:
          requests:
            cpu: 50m
            memory: 64Mi
          limits:
            cpu: 200m
            memory: 128Mi
EOF

cat > deploy/k8s/service.yaml <<'EOF'
apiVersion: v1
kind: Service
metadata:
  name: myapp
  labels:
    app: myapp
spec:
  type: ClusterIP
  selector:
    app: myapp
  ports:
  - name: app
    port: 4444
    targetPort: 4444
EOF
```

The pipeline:

```sh
cat > Jenkinsfile <<'EOF'
pipeline {
    agent any

    options {
        disableConcurrentBuilds()
    }

    environment {
        IMAGE = "ttl.sh/cs406bkk-exam-esauflores-${BUILD_NUMBER}:2h"
        KUBECONFIG = '/var/lib/jenkins/.kube/config'
    }

    stages {
        stage('Trust hosts') {
            steps {
                sh '''mkdir -p "$HOME/.ssh"

                ssh-keyscan -t ed25519 target docker >> "$HOME/.ssh/known_hosts"
                '''
            }
        }

        stage('Test') {
            steps {
                sh 'docker build -f deploy/docker/Dockerfile --target test -t "$IMAGE-test" .'
            }
        }

        stage('Build Image') {
            steps {
                sh '''set -x
                docker build -f deploy/docker/Dockerfile -t "$IMAGE" .

                docker push "$IMAGE"
                '''
            }
        }

        stage('Deploy target') {
            steps {
                withCredentials([sshUserPrivateKey(
                    credentialsId: 'target-ssh',
                    keyFileVariable: 'SSH_KEY',
                    usernameVariable: 'SSH_USER'
                )]) {
                    sh 'ansible-playbook -i deploy/ansible/hosts.ini --private-key "$SSH_KEY" --user "$SSH_USER" deploy/ansible/playbook.yml'
                }
            }
        }

        stage('Deploy docker') {
            steps {
                withCredentials([sshUserPrivateKey(
                    credentialsId: 'target-ssh',
                    keyFileVariable: 'SSH_KEY',
                    usernameVariable: 'SSH_USER'
                )]) {
                    sh '''set +x
                    SSH="ssh -i $SSH_KEY -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes $SSH_USER@docker"
                    SCP="scp -i $SSH_KEY -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes"

                    $SSH "mkdir -p /home/laborant/myapp-compose"

                    $SCP deploy/docker/compose.yaml $SSH_USER@docker:/home/laborant/myapp-compose/compose.yaml

                    $SSH "docker rm -f myapp || true"

                    $SSH "cd /home/laborant/myapp-compose && IMAGE=$IMAGE docker compose up -d --wait --remove-orphans"
                    '''
                }
            }
        }

        stage('Deploy kubernetes') {
            steps {
                sh '''sed "s#IMAGE_PLACEHOLDER#$IMAGE#" deploy/k8s/deployment.yaml | kubectl apply -f -

                kubectl apply -f deploy/k8s/service.yaml

                kubectl rollout status deployment/myapp --timeout=180s

                kubectl get deploy,svc,pods -l app=myapp
                '''
            }
        }
    }
}
EOF
```

The image name on `ttl.sh` is public. Replace `esauflores` with your own
name. Use lowercase letters, digits and `-` only. Change `YOUR_NAME` in this command:

```sh
sed -i.bak 's/esauflores/YOUR_NAME/' Jenkinsfile && rm Jenkinsfile.bak
```

Done when: `ls . src deploy deploy/docker deploy/ansible deploy/k8s scripts`
shows 2 files (`Jenkinsfile` and `package.json`) and 3 folders (`deploy`,
`scripts`, `src`) in `.`, 2 files in `src`, 3 folders (`ansible`, `docker`,
`k8s`) in `deploy`, 2 files in `deploy/docker`, 3 in `deploy/ansible`,
3 in `deploy/k8s` and 1 in `scripts`. `.` can also show `AGENTS.md`,
`README.md` and `docs`.

## Step 2. Push the repo to GitHub

`npm install` makes `package-lock.json`. It needs Node.js 24, so
`node -v` must show `v24`. If you do not have Node.js 24, use the
second command instead of `npm install` and `npm test`:

```sh
npm install

npm test
```

```sh
docker run --rm -e HOME=/tmp -u "$(id -u):$(id -g)" -v "$PWD":/app -w /app node:24-alpine sh -c 'npm install && npm test'
```

On GitHub, make an empty public repo. Replace `YOUR_USER` and `YOUR_REPO`
with your values, then run the commands:

```sh
git init -b 07_final_exam/01_final_exam

git add -A

git commit -m "Add the final exam pipeline"

git remote add origin https://github.com/YOUR_USER/YOUR_REPO.git

git push -u origin 07_final_exam/01_final_exam
```

Done when: `npm test` shows `pass 1`, and GitHub shows the branch
`07_final_exam/01_final_exam` with `package-lock.json`.

## Step 3. Start the challenge and check the tools

1. Open the lab page and click **START SOLVING**.
2. Wait until the page shows the tabs `jenkins`, `target`, `docker` and
   `kubernetes`.
3. Run these commands in the **jenkins** terminal. If ssh asks
   `Are you sure you want to continue connecting`, type `yes`.

```sh
ansible-playbook --version

ssh laborant@docker 'docker compose version'

kubectl version --client
```

Done when: the first command shows a version of `ansible-playbook`, the
second shows `Docker Compose version v2...`, and the third shows
`Client Version`. If a tool is missing, see
[If it fails](#if-it-fails).

4. Open the **Jenkins** tab and sign in as `admin` / `admin`.
5. Go to **Manage Jenkins** > **Credentials**. Find the credential
   `target-ssh`. If it exists, go to Step 4.

If `target-ssh` is missing, make it:

1. In the **jenkins** terminal, show the private key. The command uses
   `~/.ssh/jenkins` if it exists, else `~/.ssh/id_ed25519`:

```sh
if [ -f ~/.ssh/jenkins ]; then cat ~/.ssh/jenkins; else cat ~/.ssh/id_ed25519; fi
```

2. Go to **Manage Jenkins** > **Credentials** > **System** >
   **Global credentials (unrestricted)** > **Add Credentials**.
3. Set **Kind** to **SSH Username with private key**.
4. Set **ID** to `target-ssh` and **Username** to `laborant`.
5. In **Private Key**, select **Enter directly** and click **Add**. Paste
   all lines of the key, from `-----BEGIN` to `-----END ...-----`.
   Type or paste the key into the form field. Check that the field is not
   empty before you click **Create**.
6. Click **Create**.

Done when: the credential list shows `target-ssh`.

## Step 4. Make the kubeconfig file (once)

Run this in the **jenkins** terminal as `laborant`. Change `YOUR_USER`
and `YOUR_REPO`:

```sh
git clone -b 07_final_exam/01_final_exam https://github.com/YOUR_USER/YOUR_REPO.git ~/exam

bash ~/exam/scripts/setup-kubeconfig.sh
```

If `git clone` fails, run `mkdir -p ~/exam/scripts && cd ~/exam`, paste the
heredoc of `scripts/setup-kubeconfig.sh` from Step 1 into the terminal, then run
`bash scripts/setup-kubeconfig.sh`. The file is then in `~/exam/scripts`.

The script does these things:

1. On `kubernetes`, it makes the ServiceAccount `jenkins-robot` and its
   RoleBinding, if they do not exist.
2. It gets a token for `jenkins-robot`. The token lasts 24 h.
3. It writes `/var/lib/jenkins/.kube/config` for the user `jenkins`
   (mode 600).
4. It runs `kubectl get pods` as `jenkins` with this file.

The script does not show the token. A token or a key never goes into a
file of the repo.

Done when: the last line is `kubeconfig ok: /var/lib/jenkins/.kube/config`.

## Step 5. Make the Jenkins job and run it

1. On the Jenkins dashboard, click **New Item**.
2. Type the name `exam`. Select **Pipeline**. Click **OK**.
3. In **Pipeline**, set **Definition** to **Pipeline script from SCM**.
4. Set **SCM** to **Git**.
5. Set **Repository URL** to `https://github.com/YOUR_USER/YOUR_REPO.git`.
6. Set **Branch Specifier** to `*/07_final_exam/01_final_exam`.
7. Set **Script Path** to `Jenkinsfile`. Click **Save**.
8. Click **Build Now**. Open the build and click **Console Output**.

Done when: the console output shows these lines:

- In `PLAY RECAP`, the line of `target` shows `failed=0`.
- A line shows `Container myapp` and `Healthy`.
- `deployment "myapp" successfully rolled out`
- `Finished: SUCCESS`

## Step 6. Read the 5 checks

Look at the checks on the lab page. A check can need one or two minutes.

Done when: all 5 checks are green.

## Submission

1. The repo link: `https://github.com/YOUR_USER/YOUR_REPO`.
2. The commit ID. Get it on your machine:

```sh
cd ~/final-exam

git rev-parse HEAD
```

3. The pipeline run log: the **Console Output** of the build.
4. A screenshot of the 5 green checks.

Save screenshots in docs/img and short log excerpts in docs/logs, and show them in README.md.
Make the folders first, in `~/final-exam`: `mkdir -p docs/img docs/logs`.

Before you send, remove all secrets (tokens and keys) from the text.
Deadline: 11:59 Bangkok time.

## If it fails

**`Host key verification failed`** (also in Ansible as `UNREACHABLE`)

The stage `Trust hosts` must be the first stage. Make sure that the
Jenkinsfile has it, then build again.

**`Permission denied (publickey)`** from ssh in Step 3 or Step 4

Load the key of `jenkins` into an agent, then run the command again:

```sh
eval "$(ssh-agent -s)" && ssh-add ~/.ssh/jenkins
```

**`docker push` ... `timeout awaiting response headers`**

`ttl.sh` is slow. Click **Build Now** again.

**`Load key ... error in libcrypto` or `Permission denied (publickey)`**

The key of `target-ssh` is empty or broken. Delete `target-ssh`, make it again with the full key (Step 3), then build again.

**`ansible-playbook: command not found`**

Run in the **jenkins** terminal, then build again:

```sh
sudo apt-get update && sudo apt-get install -y ansible
```

**`docker: 'compose' is not a docker command`**

Install the Compose plugin for `laborant` on **docker**. Run in the
**docker** terminal, then build again:

```sh
mkdir -p ~/.docker/cli-plugins

curl -fsSL "https://github.com/docker/compose/releases/latest/download/docker-compose-linux-$(uname -m)" -o ~/.docker/cli-plugins/docker-compose

chmod +x ~/.docker/cli-plugins/docker-compose

docker compose version
```

**`the server has asked for the client to provide credentials`** (401)

The token expired (after 24 h), or the kubeconfig file is missing. Run
`bash ~/exam/scripts/setup-kubeconfig.sh` again on **jenkins**, then build again.

**`verify_kubernetes_service` stays grey**

Run on **kubernetes**:

```sh
kubectl get svc myapp

kubectl get endpoints myapp
```

The Service must show `4444/TCP`, and the endpoints must show a pod IP
with `:4444`. If the check still stays grey, add the port 80. The tested
run had the ports 80 and 4444. Run on your machine, then build again:

```sh
cd ~/final-exam

cat >> deploy/k8s/service.yaml <<'EOF'
  - name: http
    port: 80
    targetPort: 4444
EOF

git commit -am "Add port 80 to the Service"

git push
```
