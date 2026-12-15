# PROMPTS: Create a deployment pipeline for Kubernetes

## Questions I asked the agent

- "The cluster is k3s on one machine, and Jenkins is on another machine. How
  does the pipeline talk to the API at `https://kubernetes:6443`?" — Answer:
  a ServiceAccount token in a Secret text credential, placed in a kubeconfig
  file that the pipeline writes in its own workspace.
- "The manifest is a bare Pod. What does the pipeline do when the manifest
  changes?" — Answer: a bare Pod cannot change most of its fields. The
  pipeline deletes the Pod and applies the file again.

## Decisions

- **Chosen stretch: probes.** `livenessProbe` and `readinessProbe` both call
  `GET /` on port 4444. Liveness restarts a stuck process. Readiness removes
  the Pod from the endpoints of a Service until the application answers. They
  are not redundant: a slow start needs the second one, and a deadlock needs
  the first.
- **Second stretch, for free: resource requests and limits.** Requests make
  the scheduler place the Pod where 50m of CPU and 32Mi of memory exist.
  Limits stop one Pod from taking the node. Limits without requests is the
  bad case: the Pod asks for nothing, the node is overbooked, and the Pod is
  killed first when memory is short.
- **The image comes from the Docker challenge**, tag `8`. The pipeline of this
  item does not build an image: the item says the build is done. This keeps
  the pipeline free of the Docker Hub token.
- **Two stages.** `Deploy` writes the kubeconfig, removes the old Pod, applies
  the manifest and waits for `Ready`. `Verify` enters the Pod and calls the
  application. A running Pod is not the same as a serving application.

## What I pushed back on

- The agent proposed a `Deployment` instead of a Pod. The item names a Pod,
  and the auto-check reads the Pod `myapp`. The next lesson covers
  `Deployment`.
- The agent proposed `insecure-skip-tls-verify` with a copy of the cluster
  certificate instead. The certificate copy adds one more secret and one more
  step; the playground network is private.
- The agent proposed to keep the Docker build and push stages in this
  pipeline. They need the Docker Hub credential, and the item already has the
  image.