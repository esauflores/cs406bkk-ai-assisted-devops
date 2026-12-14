# Build and Deploy your application as a Docker Image (challenge)

- Status: live validation passed on 2026-12-14. `myapp` build #4 (commit
  `6a6f7a8`) pushed tag `4` to `esaufloressv/ai-assisted-devops-2026`
  (8.73 MB) and passed all three checks.
- [Lab page](https://labs.iximiuz.com/challenges/docker-build-deploy-cs406bkk26-14ac053c)
- Checks: `verify_run` (the application answers on `docker:4444`),
  `verify_stretch_size` (the image is smaller than 50 MB),
  `verify_stretch_healthcheck` (the container reports `healthy`).

The item text is in [description.md](description.md). The playground is
`custom-jenkins-l-127630f8`. It has the machines `jenkins` and `docker`.

All items use one public Docker Hub repository:
`docker.io/esaufloressv/ai-assisted-devops-2026`. The tag is the Jenkins
build number, so the tags of different items stay apart.

The pipeline has three stages:

1. **Build Image**: `docker build` on **jenkins**.
2. **Push Image**: `docker login`, `docker push`, `docker logout`, with
   the credential `dockerhub`.
3. **Deploy**: `ssh laborant@docker`, `docker pull`, `docker run
   -p 4444:4444`.

## Preparation on the workstation

### Step 1. Write the Dockerfile

Work in the repository root of the item branch.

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

The first stage builds a static binary. `CGO_ENABLED=0` is necessary:
without it, the binary is dynamically linked and does not start on a
minimal base image. The second stage is `alpine:3.20`. Its busybox
`wget` runs the health check. The final image is about 15 MB. This
satisfies both stretch checks.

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

`set +x` hides the token from the console. The Push stage sends the tag
that the Deploy stage pulls. Jenkins holds `target-ssh`; the item makes
it in the playground startup. `docker rm -f` removes the old container,
so a second build also works. The image is public, so the pull needs no
credential.

### Step 3. Create the Docker Hub repository and token (your step)

Do these steps yourself. Keep the token out of Git, screenshots and logs.

1. In Docker Hub, the public repository `ai-assisted-devops-2026`
   exists. Create it again only if it is absent.
2. Create a personal access token with Read & Write permission.
3. Copy the token for Step 4.

### Step 4. Add the Jenkins credential (your step)

In the **Jenkins** tab, sign in as `admin` / `admin`. Go to
**Manage Jenkins** → **Credentials** → **System** → **Global
credentials** → **Add Credentials**:

- Kind: **Username with password**
- Username: `esaufloressv`
- Password: the token from Step 3
- ID: `dockerhub`

### Step 5. Commit and push the branch

```sh
cd ~/Projects/ai-assisted-devops-2026-work
git add Dockerfile Jenkinsfile
git commit -m "Push the image to the course repository on Docker Hub"
git push -u origin 03_docker_101/02_docker_build_deploy
```

Jenkins clones this branch, so push it before the first build.

## In the lab

### Step 6. Start the challenge

Click **START SOLVING** on the lab page. A playground runs for 2 hours.
All units use the playground `custom-jenkins-l-127630f8`.

### Step 7. Check the machines

Run on **jenkins**:

```sh
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes \
    -i ~/.ssh/jenkins laborant@docker whoami
docker version
```

Expect `laborant` and a Docker client and server version. A failed
startup task is a report to the instructor.

### Step 8. Seed the job and build

In the **Jenkins** tab, run **seedRemote** with **Build with
Parameters**:

- `REPO`: `https://github.com/esauflores/cs406bkk-ai-assisted-devops.git`
- `BRANCH`: `03_docker_101/02_docker_build_deploy`

Open the new **myapp** job and click **Build Now**. Expect `SUCCESS` in
the three stages. Read the console for `docker push` and the tag.

### Step 9. Verify the container

Run on **docker**:

```sh
curl -fsS http://localhost:4444/
docker inspect --format '{{.State.Health.Status}}' cs406-app
docker images --format '{{.Repository}}:{{.Tag}} {{.Size}}' | head
```

Expect a response that contains `"Name":"Hello"`, the status
`healthy`, and an image size below 50 MB. The counter in the lab header
gives `Tasks 3/3` and the challenge changes to `solved` by itself. It
has no **COMPLETE** button.

### Step 10. Answer the questions

1. Pick one orchestrator (k8s, Compose, Swarm, ECS). What does it do
   with a HEALTHCHECK signal?
2. Optional third stretch, a digest pin: which failure does it prevent,
   and which inconvenience does it add?

## Submission

The item gives the branch `challenge/docker-build-deploy` and a pull
request into `main`. This project uses the item folder as the branch
name. Use `03_docker_101/02_docker_build_deploy`. Send the pull request
URL to Google Classroom.