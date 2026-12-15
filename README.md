# AI Assisted DevOps 2026 (CS406BKK)

Step-by-step notes for the tutorials and challenges of the iximiuz Labs
training.

- Training program: https://labs.iximiuz.com/trainings/ai-assisted-devops-2026-cs406bkk-c0563494/program
- Dates: 2026-11-29 to 2026-12-18
- Playground for all units: `custom-jenkins-l-127630f8` (one machine, `jenkins`)

## Layout

Each unit has a folder. Each tutorial or challenge has a subfolder in its
unit folder, with two files:

- `description.md`: the text of the item page, as Markdown. Each automatic
  check shows as a **Check** line.
- `README.md`: the steps as terminal commands, written from the description.

The skill [`.agent/skills/iximiuz-lab`](.agent/skills/iximiuz-lab/SKILL.md)
tells an agent how to add an item, how to drive the lab and Jenkins, and how
to use the iximiuz Labs API.

## Branches

- `main`: these notes and the skill. It has no app code.
- One branch for each item, with the same name as the item folder, for
  example `01_build_systems/03_your_first_build_pipeline`. It has the app
  code from the lab at the root (`main.go`, `app.rb`) and a copy of the
  item `README.md`. Each item branch starts from the branch of the item
  before it. The Jenkins jobs build these branches.

Two local folders hold the two kinds of branch:

- `~/Projects/ai-assisted-devops-2026`: always on `main`.
- `~/Projects/ai-assisted-devops-2026-work`: a git worktree on the branch of
  the current item.

## How to use the notes

1. Open the item page and click **START TUTORIAL** or **START SOLVING**.
2. Open the terminal tab of the playground.
3. Copy each command block of the README into the terminal, in the given
   order.
4. Look at the **Tasks** counter in the page header. Each check turns green
   when you do its step.
5. When all checks pass, click **COMPLETE**.

The playground stops after 2 hours. To get more time, hover over the timer
in the page header.

### How to create a file in the terminal

Use a heredoc. The shell writes all the lines between the two `EOF` markers
into the file:

```sh
cat > hello.txt <<'EOF'
first line
second line
EOF
```

Keep the quotes around `'EOF'`. They stop the shell from changing `$`,
backticks and `\` in the file text.

You can also use the **IDE** tab. It is a code editor for the same machine.

## Contents

| Unit | Item | Type | Branch | Status |
|---|---|---|---|---|
| 01 Build Systems | [01 Understanding Build Fundamentals](01_build_systems/01_understanding_build_fundamentals/README.md) | Tutorial | [branch](https://github.com/esauflores/cs406bkk-ai-assisted-devops/tree/01_build_systems/01_understanding_build_fundamentals) | Completed (3/3 checks) |
| 01 Build Systems | [02 Introduction to the build process](01_build_systems/02_introduction_to_the_build_process/README.md) | Challenge | [branch](https://github.com/esauflores/cs406bkk-ai-assisted-devops/tree/01_build_systems/02_introduction_to_the_build_process) | Solved (7/7 checks) |
| 01 Build Systems | [03 Your First Build Pipeline](01_build_systems/03_your_first_build_pipeline/README.md) | Tutorial | [branch](https://github.com/esauflores/cs406bkk-ai-assisted-devops/tree/01_build_systems/03_your_first_build_pipeline) | Tested (1/1 check); COMPLETE is for the user |
| 01 Build Systems | [04 Build Pipeline As a Code](01_build_systems/04_build_pipeline_as_a_code/README.md) | Tutorial | [branch](https://github.com/esauflores/cs406bkk-ai-assisted-devops/tree/01_build_systems/04_build_pipeline_as_a_code) | Tested (1/1 check); COMPLETE is for the user |
| 01 Build Systems | [05 Unit Testing](01_build_systems/05_unit_testing/README.md) | Tutorial | [branch](https://github.com/esauflores/cs406bkk-ai-assisted-devops/tree/01_build_systems/05_unit_testing) | Tested (1/1 check); COMPLETE is for the user |
| 02 Deployment Fundamentals | [01 Deploy Artifact](02_deployment_fundamentals/01_deploy_artifact/README.md) | Tutorial | [branch](https://github.com/esauflores/cs406bkk-ai-assisted-devops/tree/02_deployment_fundamentals/01_deploy_artifact) | Live validation passed (2026-12-03) |
| 02 Deployment Fundamentals | [02 SSH Public and Private Keys](02_deployment_fundamentals/02_ssh_public_and_private_keys/README.md) | Tutorial | [branch](https://github.com/esauflores/cs406bkk-ai-assisted-devops/tree/02_deployment_fundamentals/02_ssh_public_and_private_keys) | Live validation passed (2026-12-03) |
| 02 Deployment Fundamentals | [03 Deploy with Ansible](02_deployment_fundamentals/03_deploy_with_ansible/README.md) | Tutorial | [branch](https://github.com/esauflores/cs406bkk-ai-assisted-devops/tree/02_deployment_fundamentals/03_deploy_with_ansible) | Live validation passed (2026-12-03) |
| 02 Deployment Fundamentals | [04 Build and Deploy Artifact](02_deployment_fundamentals/04_build_and_deploy_artifact/README.md) | Challenge | [branch](https://github.com/esauflores/cs406bkk-ai-assisted-devops/tree/02_deployment_fundamentals/04_build_and_deploy_artifact) | Solved (2/2 checks), 2026-12-15 |
| 03 Docker 101 | [02 Build and Deploy as a Docker Image](03_docker_101/02_docker_build_deploy/README.md) | Challenge | [branch](https://github.com/esauflores/cs406bkk-ai-assisted-devops/tree/03_docker_101/02_docker_build_deploy) | Solved (3/3 checks) |
| 04 Kubernetes 101 | [02 Create a deployment pipeline for Kubernetes](04_kubernetes_101/02_deploy_to_kubernetes/README.md) | Challenge | [branch](https://github.com/esauflores/cs406bkk-ai-assisted-devops/tree/04_kubernetes_101/02_deploy_to_kubernetes) | Solved (3/3 checks), 2026-12-15 |
| 05 Cloud. AWS. Serverless. | [02 Serverless - AWS Lambda](05_cloud_aws_serverless/02_aws_serverless/README.md) | Tutorial | [branch](https://github.com/esauflores/cs406bkk-ai-assisted-devops/tree/05_cloud_aws_serverless/02_aws_serverless) | Skipped: no AWS account |
| 06 Observability | [01 Introduction to Observability](06_observability/01_monitoring_with_grafana_prometheus/README.md) | Tutorial | [branch](https://github.com/esauflores/cs406bkk-ai-assisted-devops/tree/06_observability/01_monitoring_with_grafana_prometheus) | Live validation passed (2026-12-15); COMPLETE is for the user |
