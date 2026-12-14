<!-- Source: https://labs.iximiuz.com/challenges/docker-build-deploy-cs406bkk26-14ac053c -->

# Build and Deploy your application as a Docker Image

by  [Maksym Prokopov](https://labs.iximiuz.com/a/maksym-prokopov) · on

[Linux](https://labs.iximiuz.com/challenges?category=linux)[Containers](https://labs.iximiuz.com/challenges?category=containers)[CI/CD](https://labs.iximiuz.com/challenges?category=ci-cd)

Move your Go app from running natively to running in a container — and ship that container as the artifact. First taste of "build the box, not the binary" and what it costs in image size, layer caching, and registry hops.

[#docker](https://labs.iximiuz.com/challenges?tag=docker)

## Challenge

You already ship a Go binary to a separate machine and run it. This challenge wraps the same app in a container, treats **the image** as the artifact, and goes through a registry on the way.

The pipeline needs to:

1. Build a Docker image from your repo.
2. Push it to your own public Docker Hub repository.
3. On the `docker` VM, pull the image and run a container that exposes port 4444.

**Success criterion.** On the `docker` VM, `http://localhost:4444/` must return a response containing the exact text `"Name":"Hello"`. The check is case-sensitive and requires no spaces around this colon. For example, `{"Name":"Hello"}` passes. The `Description` field is optional.

## SSH connection ready

Wait for playground initialisation to finish. This lab generates a fresh deployment key, authorises it on `docker`, and creates Jenkins credential `target-ssh` (username `laborant`). Use that credential with `withCredentials` in your pipeline; no key generation or credential pasting is needed.

On **jenkins**, check:

```
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes -i ~/.ssh/jenkins laborant@docker whoami
```

Expect `laborant`. Jenkins holds the private key; the destination authorises the public key; host verification identifies the destination. Report failed startup tasks to the instructor. Keep host checking enabled. You still write the build and deployment steps.

## Setup

> **Hint: Login to Jenkins**
>
> Open Jenkins tab and sign in with username `admin` and password `admin`.
>
> > **Note:** the playground bakes in a default admin password (`admin`/`admin`) via JCasC. In a real Jenkins install you'd read a one-shot bootstrap secret from `/var/lib/jenkins/secrets/initialAdminPassword`; we skip that step here so the lab is reproducible.

Connect the existing repository from the previous step:

1. Run **Seed-Remote** job and provide your repository URL.
2. Open the dashboard and navigate to the new job.

## Build the image

- Add a `Dockerfile` to your repo (start simple — single stage on `golang:1.27.3` is fine for the core).
- In Docker Hub, create a public repository named `cs406-app` and a short-lived personal access token with Read & Write permission.
- In Jenkins Credentials, add a Username with password credential named `dockerhub`. Use your Docker Hub username and the token as the password. Keep the token out of Git, screenshots and logs.
- Build and tag the image as `docker.io/<your-docker-id>/cs406-app:<build-number>`, using your username and Jenkins build number. Bind the credential with `withCredentials` for the push stage. In a single-quoted Groovy shell script, disable tracing with `set +x`, use `printf '%s' "$HUB_TOKEN" | docker login --username "$HUB_USER" --password-stdin` with the bound variables, push the exact tagged image, and log out.

## Deploy to the docker VM

- Add a Jenkins stage that connects to `laborant@docker` over SSH using `target-ssh`. The `docker` VM is a deployment target, not a configured Jenkins agent.
- Pull the same fully qualified Docker Hub image and build tag on the destination VM. A public repository allows this pull without your push credential.
- Run the container with `-p 4444:4444` so the app is reachable on the VM's :4444.

**Check** `verify_run`: Waiting for http://localhost:4444/ on the docker VM to return a response containing "Name":"Hello" (case-sensitive, with no spaces around the colon).

---

## Stretch tasks (15 pts total)

Pick any one. The evidence is in your repo (the Dockerfile and Jenkinsfile).

- **Multi-stage build, minimal final image.** Replace the single-stage `golang:1.27.3` image (≈ 800MB) with a multi-stage Dockerfile: build stage on `golang:1.27.3`, final stage on `gcr.io/distroless/static-debian12` or `scratch`. Build the binary with `CGO_ENABLED=0 GOOS=linux go build -o main` — without that, the resulting binary is dynamically linked and won't run on `scratch` or distroless-static. The auto-check passes if the resulting image is **< 50MB** (a static Go binary on `scratch` lands around 10MB).

  **Check** `verify_stretch_size`: Waiting for a running container on :4444 whose image is < 50MB ...
- **HEALTHCHECK directive.** Add `HEALTHCHECK --interval=10s --timeout=2s CMD wget -qO- http://localhost:4444/ || exit 1` (or an equivalent using `curl` if your base has it) to the Dockerfile. The auto-check passes if `docker inspect` reports the running container's `.State.Health.Status` as `healthy`. Explain one orchestrator (k8s, Compose, Swarm, ECS) and what it actually *does* with a HEALTHCHECK signal.

  **Check** `verify_stretch_healthcheck`: Waiting for the running container's HEALTHCHECK to report healthy ...
- **Pin base image by digest, not `:latest` or version tag.** Change `FROM golang:1.27.3` to `FROM golang:1.27.3@sha256:<digest>` (pin both stages if multi-stage). The evidence is your Dockerfile in the repo. Explain one concrete failure mode that the digest pin prevents — and one inconvenience it introduces.

## Submission workflow

Same as the convention established in `introduction-to-builds`:

1. `git checkout main && git pull && git checkout -b challenge/docker-build-deploy`
2. Commit your work — Dockerfile, updated Jenkinsfile — to the branch.
3. Push and open a PR on GitHub from `challenge/docker-build-deploy` into your own `main`.
4. Paste the PR URL into Google Classroom.
5. Merge the PR into `main`.

> **Hint: Stretch verification (optional auto-checks)**
>
> If you went for the size or healthcheck stretches and want them auto-verified, the iximiuz dashboard runs these checks on `docker`:
>
> - **size**: running container's image is < 50MB
> - **healthcheck**: running container's `.State.Health.Status == healthy`
>
> The digest-pin stretch is graded from the **Dockerfile in your repo** (the `@sha256:<digest>` lines) — no auto-check.
