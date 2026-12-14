# Build and Deploy your application as a Docker Image (challenge)

- Status: live validation passed on 2026-12-14. Jenkins build #1
  (`myapp`, commit `e8872bc`) passed all three checks.
- [Lab page](https://labs.iximiuz.com/challenges/docker-build-deploy-cs406bkk26-14ac053c)
- Checks: `verify_run` (the application answers on `docker:4444`),
  `verify_stretch_size` (the image is smaller than 50 MB),
  `verify_stretch_healthcheck` (the container reports `healthy`).

The item text is in [description.md](description.md). The playground is
`custom-jenkins-l-127630f8`. It has the machines `jenkins` and `docker`.

The item sends the image through Docker Hub. This project does not use a
registry: the image goes from **jenkins** to **docker** over SSH. The
three checks read the running container, so they do not need a registry.

The pipeline has three stages:

1. **Build Image**: `docker build` on **jenkins**.
2. **Ship Image**: `docker save` to a tar file, then `scp` to **docker**.
3. **Deploy**: `docker load`, then `docker run -p 4444:4444`.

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
        IMAGE = "cs406-app:${BUILD_NUMBER}"
    }

    stages {
        stage('Build Image') {
            steps {
                sh 'docker build -t "$IMAGE" .'
            }
        }

        stage('Ship Image') {
            steps {
                withCredentials([sshUserPrivateKey(
                    credentialsId: 'target-ssh',
                    keyFileVariable: 'SSH_KEY',
                    usernameVariable: 'SSH_USER'
                )]) {
                    sh '''set +x
                    docker save "$IMAGE" -o /tmp/cs406-app.tar
                    scp -i "$SSH_KEY" -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes /tmp/cs406-app.tar "$SSH_USER@docker:/tmp/cs406-app.tar"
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
                    ssh -i "$SSH_KEY" -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes "$SSH_USER@docker" "docker load -i /tmp/cs406-app.tar && docker rm -f cs406-app || true; docker run -d --name cs406-app -p 4444:4444 $IMAGE"
                    '''
                }
            }
        }
    }
}
EOF
```

Jenkins holds `target-ssh`. The item makes `target-ssh` in the
playground startup. `docker rm -f` removes the old container, so a
second build also works. The empty `docker build` cache keeps the image
small.

### Step 3. Commit and push the branch

```sh
cd ~/Projects/ai-assisted-devops-2026-work
git add Dockerfile Jenkinsfile
git commit -m "Add the Docker build and ship pipeline"
git push -u origin 03_docker_101/02_docker_build_deploy
```

Jenkins clones this branch, so push it before the first build.

## In the lab

### Step 4. Start the challenge

Click **START SOLVING** on the lab page. A playground runs for 2 hours.
All units use the playground `custom-jenkins-l-127630f8`.

### Step 5. Check the machines

Run on **jenkins**:

```sh
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes \
    -i ~/.ssh/jenkins laborant@docker whoami
docker version
```

Expect `laborant` and a Docker client and server version. A failed
startup task is a report to the instructor.

### Step 6. Seed the job and build

In the **Jenkins** tab, run **seedRemote** with **Build with
Parameters**:

- `REPO`: `https://github.com/esauflores/cs406bkk-ai-assisted-devops.git`
- `BRANCH`: `03_docker_101/02_docker_build_deploy`

Open the new **myapp** job and click **Build Now**. Expect `SUCCESS` in
the three stages. Read the console for `docker load` on **docker**.

### Step 7. Verify the container

Run on **docker**:

```sh
curl -fsS http://localhost:4444/
docker inspect --format '{{.State.Health.Status}}' cs406-app
docker images cs406-app --format '{{.Repository}}:{{.Tag}} {{.Size}}'
```

Expect a response that contains `"Name":"Hello"`, the status
`healthy`, and an image size below 50 MB. The three checks read the
container, so the counter in the lab header gives `Tasks 3/3` and the
challenge changes to `solved` by itself. It has no **COMPLETE** button.

### Step 8. Answer the questions

1. Pick one orchestrator (k8s, Compose, Swarm, ECS). What does it do
   with a HEALTHCHECK signal?
2. Optional third stretch, a digest pin: which failure does it prevent,
   and which inconvenience does it add?

## Submission

The item gives the branch `challenge/docker-build-deploy` and a pull
request into `main`. This project uses the item folder as the branch
name. Use `03_docker_101/02_docker_build_deploy`. Send the pull request
URL to Google Classroom.