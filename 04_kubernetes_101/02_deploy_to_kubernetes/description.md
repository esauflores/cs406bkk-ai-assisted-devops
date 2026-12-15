<!-- Source: https://labs.iximiuz.com/challenges/deploy-to-kubernetes-cs406bkk26-8c97102c -->

# Create a deployment pipeline for Kubernetes

by  [Maksym Prokopov](https://labs.iximiuz.com/a/maksym-prokopov) · on

[Kubernetes](https://labs.iximiuz.com/challenges?category=kubernetes)[CI/CD](https://labs.iximiuz.com/challenges?category=ci-cd)

Move your container from a single Docker host into a Kubernetes cluster. The Pod is your unit of deployment now — and the way kubectl talks to the cluster, how images get pulled by the kubelet (not your shell), and what "running" means in K8s are all new mental models worth slowing down for.

## Challenge

You've got a container image on `ttl.sh` from the previous challenge. Now take it into a Kubernetes cluster — your Jenkins pipeline deploys a Pod named **`myapp`** that pulls the image from `ttl.sh` and serves :4444.

The pipeline needs to:

1. Build + push the image (you've done this).
2. Authenticate to the cluster API at `https://kubernetes:6443` from the Jenkins job.
3. Apply a Pod manifest (`kind: Pod`, `metadata.name: myapp`) that runs the image.

**Success criterion.** The core task is complete when `kubectl get pod myapp` shows `Running` and the Pod serves a JSON object with `"Name": "Hello"` on `:4444`. The dashboard auto-checks this from inside the cluster against the Pod IP.

## Setup

> **Hint: Login to Jenkins**
>
> Open Jenkins tab and sign in with username `admin` and password `admin`.
>
> > **Note:** the playground bakes in a default admin password (`admin`/`admin`) via JCasC. In a real Jenkins install you'd read a one-shot bootstrap secret from `/var/lib/jenkins/secrets/initialAdminPassword`; we skip that step here so the lab is reproducible.

### Authenticate Jenkins to the cluster

To call the Kubernetes API from a pipeline, Jenkins needs a token. Create a ServiceAccount in the cluster, bind it to `cluster-admin`, and save the token in Jenkins Credentials.

Switch to the kubernetes tab and run:

```
kubectl create serviceaccount jenkins-robot
# ServiceAccount exists, but with no permissions yet.
kubectl create rolebinding jenkins-robot-binding --clusterrole=cluster-admin --serviceaccount=default:jenkins-robot
# Now it can call the API — get the bearer token:
kubectl create token jenkins-robot
```

Copy the token into Jenkins Credentials (Manage Jenkins → Credentials → Secret text), then reference its ID in the pipeline's `withKubeConfig` block. The playground installs the Kubernetes CLI plugin during setup. Use Jenkins’ Pipeline Syntax snippet generator to configure the step: <https://plugins.jenkins.io/kubernetes-cli/>.

> **Hint: Hint — generate the Pod manifest**
>
> You don't have to write the manifest by hand. `kubectl` will print one for you:
>
> ```
> kubectl run --image=ttl.sh/<your-name>:2h myapp --dry-run=client -o=yaml > pod.yaml
> ```
>
> Then apply it with `kubectl apply -f pod.yaml`.

**Check** `verify_k8s`: Waiting for Pod myapp to run and serve JSON with "Name": "Hello" ...

---

## Stretch tasks (15 pts total)

Pick any one. The evidence is in your repo (the K8s manifest).

- **Liveness + readiness probes.** Add `livenessProbe.httpGet` and `readinessProbe.httpGet` to the Pod spec, both targeting `:4444`. The auto-check passes when both `httpGet` probes are present on port 4444. Explain one thing each probe controls that the other doesn't — they're not redundant.
- **Resource requests + limits.** Set `resources.requests.memory` and `resources.limits.memory` (CPU optional but encouraged) on the container. Auto-check looks for both memory fields populated. Explain one thing that goes wrong on a real cluster if you set neither — and one different thing that goes wrong if you only set limits without requests.
- **Add a Service in front of the Pod.** Create a `kind: Service` (ClusterIP is fine) that selects `myapp` and targets port 4444. The core check still hits the Pod IP directly, so this is graded from the **Service manifest in your repo**. Surface one concrete reason Pod IPs are a bad target for clients, and what the Service buys you.

## Submission workflow

Same as the convention established in `introduction-to-builds`:

1. `git checkout main && git pull && git checkout -b challenge/deploy-to-kubernetes`
2. Commit your work — Pod manifest, updated Jenkinsfile — to the branch.
3. Push and open a PR on GitHub from `challenge/deploy-to-kubernetes` into your own `main`.
4. Paste the PR URL into Google Classroom.
5. Merge the PR into `main`.

> **Hint: Stretch verification (optional auto-checks)**
>
> If you went for probes or resources and want them auto-verified, the iximiuz dashboard runs these checks on the `kubernetes` machine:
>
> - **probes**: Pod `myapp` has `livenessProbe.httpGet` and `readinessProbe.httpGet`, both with a non-empty `.port`
> - **resources**: Pod `myapp` has both `resources.requests.memory` and `resources.limits.memory` set
>
> The Service stretch is graded from the **Service manifest in your repo** — no auto-check.
