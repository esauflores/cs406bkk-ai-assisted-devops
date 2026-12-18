# Final Exam: CI/CD pipeline for a Node.js app

This is the final exam of the course CS406BKK, AI-assisted DevOps
([lab page](https://labs.iximiuz.com/challenges/devops-exam-cs406bkk26-998b838b)).
A Jenkins pipeline tests a small Node.js app, builds a Docker image, and
deploys it to three places: a systemd service (Ansible), a container
(Docker Compose) and a Kubernetes Deployment with a Service.
The result: all 5 checks of the lab are green (5/5, see [Results](#results)).

## Files

```
.
├── AGENTS.md            the step-by-step instructions to solve the exam
├── README.md            this overview
├── Jenkinsfile          the pipeline
├── package.json  package-lock.json
├── .gitignore
├── src/                 index.js  index.test.js
├── deploy/
│   ├── ansible/         hosts.ini  myapp.service  playbook.yml
│   ├── docker/          Dockerfile  compose.yaml
│   └── k8s/             Dockerfile  deployment.yaml  service.yaml
├── scripts/             setup-kubeconfig.sh
└── docs/                img/ (screenshots)  logs/ (log excerpts)
```

## Pipeline stages

1. `Trust hosts`: adds the SSH host keys of `target` and `docker`.
2. `Test`: builds the Dockerfile stage `test`, which runs `node --test`.
3. `Build Image`: builds the image and pushes it to `ttl.sh` (no login, 2 h).
4. `Deploy target`: Ansible installs Node.js 24, the app and the systemd service.
5. `Deploy docker`: Docker Compose starts the container and waits for its healthcheck.
6. `Deploy kubernetes`: kubectl applies the Deployment and the Service, and waits.

## How to solve it again

Follow [AGENTS.md](AGENTS.md). It has every command, from the files to the
5 green checks.

## Results

Solved 2026-12-18, 5/5 checks.

![Lab ready](docs/img/03-lab-ready.png)

Lab ready, 0/5 checks.

![Kubeconfig](docs/img/04-kubeconfig.png)

The kubeconfig script is done.

![Job config](docs/img/05-job-config.png)

The pipeline settings of the Jenkins job.

![Build stages](docs/img/05-build-stages.png)

Stage view: build #3 is green after two failed builds (an empty key and a `ttl.sh` timeout).

![Console](docs/img/05-console.png)

The end of the console of build #3.

![Checks 5/5](docs/img/06-checks.png)

The lab shows 5/5 checks, challenge solved.

- Log excerpt of the build: [docs/logs/console-excerpt.txt](docs/logs/console-excerpt.txt)
- Lab checks: [docs/logs/checks.txt](docs/logs/checks.txt)

## Submission

- Repo: https://github.com/esauflores/cs406bkk-ai-assisted-devops/tree/07_final_exam/01_final_exam
- Commit ID: The commit ID is the tip of this branch (`git rev-parse HEAD`). The pipeline passed on it; the screenshots come from build #3 on commit 24bae6a, which has the same code.
- Pipeline log: [docs/logs/console-excerpt.txt](docs/logs/console-excerpt.txt)
