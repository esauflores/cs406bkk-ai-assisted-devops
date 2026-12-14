# Build and Deploy your application as a Docker Image (challenge)

- Status: live validation passed on 2026-12-14. `myapp` build #6 (commit
  `5a792ad`) pushed tag `6` to `esaufloressv/ai-assisted-devops-2026`
  and passed all three checks.
- [Lab page](https://labs.iximiuz.com/challenges/docker-build-deploy-cs406bkk26-14ac053c)
- Checks: `verify_run` (the application answers on `docker:4444`),
  `verify_stretch_size` (the image is smaller than 50 MB),
  `verify_stretch_healthcheck` (the container reports `healthy`).

The item text is in [description.md](description.md). The playground is
`custom-jenkins-l-127630f8`. It has the machines `jenkins` and `docker`.

All items use one public Docker Hub repository:
`docker.io/esaufloressv/ai-assisted-devops-2026`. The tag is the Jenkins
build number, so the tags of different items stay apart.

## The way to follow

Do the steps in this order. Steps 3 and 4 are yours, because they use a
secret.

| Step | Where | What |
|---|---|---|
| 1 | workstation | Write `Dockerfile`. |
| 2 | workstation | Write `Jenkinsfile`. |
| 3 | Docker Hub (you) | Make the token. |
| 4 | Jenkins (you) | Add the credential `dockerhub`. |
| 5 | workstation | Commit and push the branch. |
| 6 | lab page | Click **START SOLVING**. |
| 7 | jenkins terminal | Check the SSH key and Docker. |
| 8 | Jenkins | Run **seedRemote**, then **myapp**. |
| 9 | docker terminal | Check the response, the health and the size. |

The pipeline reads the branch, so push it at Step 5. Jenkins never uses
files on your disk.

## Preparation on the workstation

### Step 1. Write the Dockerfile

```sh
cd ~/Projects/ai-assisted-devops-2026-work
cat > Dockerfile <<'EOF'
FROM golang:1.27.3 AS build

WORKDIR /src

COPY go.mod ./
COPY main.go ./

RUN CGO_ENABLED=0 GOOS=linux go build -o /out/main main.go

FROM alpine:3.20

RUN addgroup -S app && adduser -S -G app app

COPY --from=build /out/main /usr/local/bin/main

USER app

EXPOSE 4444

HEALTHCHECK --interval=10s --timeout=2s --start-period=5s \
  CMD wget -qO- http://localhost:4444/ || exit 1

ENTRYPOINT ["/usr/local/bin/main"]
EOF
```

One blank line separates each group of instructions.

- Stage 1 makes a static binary. `CGO_ENABLED=0` is necessary: without
  it, the binary needs libraries that a minimal base image does not have.
- Stage 2 is `alpine:3.20`. Its busybox `wget` runs the health check.
- The image is about 15 MB. This satisfies the two stretch checks.

Done when: `Dockerfile` exists in the branch root.

### Step 2. Write the Jenkinsfile

```sh
cd ~/Projects/ai-assisted-devops-2026-work
cat > Jenkinsfile <<'EOF'
pipeline {
    agent any

    triggers {
        pollSCM('H/5 * * * *')
    }

    options {
        disableConcurrentBuilds()
    }

    environment {
        DOCKER_ID = 'esaufloressv'
        IMAGE = "docker.io/${DOCKER_ID}/ai-assisted-devops-2026:${BUILD_NUMBER}"
    }

    stages {
        stage('Build Image') {
            steps {
                sh 'docker build -t "$IMAGE" .'
            }
        }

        stage('Push Image') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'dockerhub',
                    usernameVariable: 'HUB_USER',
                    passwordVariable: 'HUB_TOKEN'
                )]) {
                    sh '''set +x
                    printf '%s' "$HUB_TOKEN" | docker login --username "$HUB_USER" --password-stdin

                    docker push "$IMAGE"

                    docker logout
                    '''
                }
            }
        }

        stage('Deploy') {
            steps {
                withCredentials([sshUserPrivateKey(
                    credentialsId: 'target-ssh',
                    keyFileVariable: 'SSH_KEY',
                    usernameVariable: 'SSH_USER'
                )]) {
                    sh '''set +x
                    ssh -i "$SSH_KEY" -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes "$SSH_USER@docker" "docker rm -f cs406-app || true"

                    ssh -i "$SSH_KEY" -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes "$SSH_USER@docker" "docker pull $IMAGE"

                    ssh -i "$SSH_KEY" -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes "$SSH_USER@docker" "docker run -d --name cs406-app -p 4444:4444 $IMAGE"
                    '''
                }
            }
        }
    }
}
EOF
```

The three stages:

1. **Build Image**: one tag, the full registry name.
2. **Push Image**: `docker login`, `docker push`, `docker logout`.
   `set +x` keeps the token out of the console.
3. **Deploy**: three `ssh` calls, one for each action: remove, pull, run.
   A failed pull stops the stage before the run.

The image is public, so the pull needs no credential. Jenkins holds
`target-ssh`; the item makes it at startup.

Done when: `Jenkinsfile` exists in the branch root.

### Step 3. Make the token (your step)

Keep the token out of Git, screenshots and logs.

1. In Docker Hub, open the public repository `ai-assisted-devops-2026`.
   Create it again only if it is absent.
2. Open **Account settings** → **Personal access tokens** →
   **Generate new token**. Permission: **Read & Write**.
3. Copy the token for Step 4.

A push changes the repository, so the token needs write permission.
A Read-only token fails with `denied: requested access to the resource
is denied`.

### Step 4. Add the credential `dockerhub` (your step)

In the **Jenkins** tab, sign in as `admin` / `admin`. Go to **Manage
Jenkins** → **Credentials** → **Add Credentials** → **Username with
password** → **Next**:

- Username: `esaufloressv`
- Password: the token from Step 3
- ID: `dockerhub`

Done when: the credential list shows `dockerhub`.

Read the list before a run. Without the credential, the Push Image stage
stops with `Could not find credentials entry with ID 'dockerhub'`.

### Step 5. Commit and push the branch

```sh
cd ~/Projects/ai-assisted-devops-2026-work
git add Dockerfile Jenkinsfile
git commit -m "Push the image to the course repository on Docker Hub"
git push -u origin 03_docker_101/02_docker_build_deploy
```

Done when: `git log --oneline -1` and the push show the new commit.

## In the lab

### Step 6. Start the challenge

Click **START SOLVING** on the lab page. A playground runs for 2 hours.
All units use the playground `custom-jenkins-l-127630f8`.

Done when: the page shows the tabs **Jenkins**, **jenkins** and
**docker**.

### Step 7. Check the machines

Run on **jenkins**:

```sh
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes \
    -i ~/.ssh/jenkins laborant@docker whoami
docker version
```

Done when: the output shows `laborant` and a Docker client and server
version. A failed startup task is a report to the instructor.

### Step 8. Seed the job and build

In the **Jenkins** tab, run **seedRemote** with **Build with
Parameters**:

- `REPO`: `https://github.com/esauflores/cs406bkk-ai-assisted-devops.git`
- `BRANCH`: `03_docker_101/02_docker_build_deploy`

Then open the new **myapp** job and click **Build Now**.

Done when: the build is `SUCCESS`. The console shows `Login Succeeded`,
the pushed layers, one digest, and that same digest on the pull.

### Step 9. Verify the container

Run on **docker**:

```sh
curl -fsS http://localhost:4444/
docker inspect --format '{{.State.Health.Status}}' cs406-app
docker images --format '{{.Repository}}:{{.Tag}} {{.Size}}' | head
```

Done when: the response contains `"Name":"Hello"`, the health status is
`healthy`, the image is below 50 MB, and the lab header shows
**Tasks 3/3**. The challenge changes to `solved` by itself. It has no
**COMPLETE** button.

### Step 10. Answer the questions

1. Pick one orchestrator (k8s, Compose, Swarm, ECS). What does it do
   with a HEALTHCHECK signal?
2. Optional third stretch, a digest pin: which failure does it prevent,
   and which inconvenience does it add?

## Submission

The item gives the branch `challenge/docker-build-deploy` and a pull
request into `main`. This project uses the item folder as the branch
name: `03_docker_101/02_docker_build_deploy`. Send the pull request URL
to Google Classroom.