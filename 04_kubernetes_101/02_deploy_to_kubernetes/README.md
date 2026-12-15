# Create a deployment pipeline for Kubernetes (challenge)

- Status: live validation passed on 2026-12-15. `myapp` build #1 deployed
  Pod `myapp` (image tag `8`, IP `10.42.0.5`); the checks `verify_k8s`,
  `verify_stretch_probes` and `verify_stretch_resources` passed (3/3).
- [Lab page](https://labs.iximiuz.com/challenges/deploy-to-kubernetes-cs406bkk26-8c97102c)
- Core check: `verify_k8s` — Pod `myapp` runs and serves
  `"Name":"Hello"` on `:4444`.
- Stretch checks: `verify_stretch_probes` (liveness and readiness probe on
  port 4444), `verify_stretch_resources` (`requests.memory` and
  `limits.memory`).
- Setup checks: `setup_jenkins_docker`, `setup_jenkins_kubectl`,
  `setup_jenkins_kubernetes_cli`.

The item text is in [description.md](description.md). The playground is
`custom-jenkins-l-127630f8`. It has the machines `jenkins`, `target`,
`docker` and `kubernetes`.

The cluster is k3s on the machine `kubernetes`, version 1.37.3. The
pipeline runs on `jenkins`. It talks to the API at
`https://kubernetes:6443`.

The image is the tag `8` of `esaufloressv/ai-assisted-devops-2026`. The
Docker challenge pushed it, so this pipeline builds no image.

## The way to follow

| Step | Where | What |
|---|---|---|
| 1 | workstation | Write `pod.yaml` and `Jenkinsfile`. |
| 2 | workstation | Commit and push the branch. |
| 3 | lab page | Click **START SOLVING**. |
| 4 | kubernetes | Make the ServiceAccount and the token. |
| 5 | Jenkins (you) | Save the token as the credential `kube-token`. |
| 6 | Jenkins | Seed the job from the branch. |
| 7 | Jenkins | Run the job. |
| 8 | kubernetes | Check the Pod, the probes and the limits. |
| 9 | lab page | Read the check counter. |

## Preparation on the workstation

### Step 1. Write the Pod and the pipeline

```sh
cd ~/Projects/ai-assisted-devops-2026-work
cat > pod.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: myapp
  labels:
    app: myapp
spec:
  containers:
    - name: myapp
      image: docker.io/esaufloressv/ai-assisted-devops-2026:8
      ports:
        - containerPort: 4444
      resources:
        requests:
          memory: "32Mi"
          cpu: "50m"
        limits:
          memory: "128Mi"
          cpu: "200m"
      livenessProbe:
        httpGet:
          path: /
          port: 4444
        initialDelaySeconds: 3
        periodSeconds: 10
      readinessProbe:
        httpGet:
          path: /
          port: 4444
        initialDelaySeconds: 2
        periodSeconds: 5
EOF
cat > Jenkinsfile <<'GROOVY'
pipeline {
    agent any

    stages {
        stage('Deploy') {
            steps {
                withCredentials([string(credentialsId: 'kube-token', variable: 'KUBE_TOKEN')]) {
                    sh '''set +x
                    cat > kubeconfig <<EOF
apiVersion: v1
kind: Config
clusters:
- name: k3s
  cluster:
    server: https://kubernetes:6443
    insecure-skip-tls-verify: true
users:
- name: jenkins-robot
  user:
    token: $KUBE_TOKEN
contexts:
- name: k3s
  context:
    cluster: k3s
    user: jenkins-robot
current-context: k3s
EOF
                    export KUBECONFIG="$PWD/kubeconfig"

                    kubectl delete pod myapp --ignore-not-found --wait=true

                    kubectl apply -f pod.yaml

                    kubectl wait --for=condition=Ready pod/myapp --timeout=180s
                    '''
                }
            }
        }

        stage('Verify') {
            steps {
                withCredentials([string(credentialsId: 'kube-token', variable: 'KUBE_TOKEN')]) {
                    sh '''set +x
                    cat > kubeconfig <<EOF
apiVersion: v1
kind: Config
clusters:
- name: k3s
  cluster:
    server: https://kubernetes:6443
    insecure-skip-tls-verify: true
users:
- name: jenkins-robot
  user:
    token: $KUBE_TOKEN
contexts:
- name: k3s
  context:
    cluster: k3s
    user: jenkins-robot
current-context: k3s
EOF
                    export KUBECONFIG="$PWD/kubeconfig"

                    kubectl get pod myapp -o wide

                    IP=$(kubectl get pod myapp -o jsonpath='{.status.podIP}')
                    echo "pod ip: $IP"

                    kubectl exec myapp -- wget -qO- http://127.0.0.1:4444/

                    rm -f kubeconfig
                    '''
                }
            }
        }
    }
}
GROOVY
```

`withCredentials` puts the token in `KUBE_TOKEN`. The pipeline writes it in
a kubeconfig file in its own workspace and removes the file at the end of
the `Verify` stage.

`set +x` keeps the value out of the console; Jenkins also masks it.

`kubectl delete pod` comes before `kubectl apply`, because most fields of
a running Pod cannot change. This makes a second run safe.

`Verify` enters the Pod and calls the application on the loopback address.
The image is alpine-based, so it has no `curl`; busybox has `wget`.

Done when: `pod.yaml` and `Jenkinsfile` exist in the branch root.

### Step 2. Commit and push the branch

```sh
cd ~/Projects/ai-assisted-devops-2026-work
git add Jenkinsfile pod.yaml PROMPTS.md
git commit -m "Deploy the Pod to the cluster from the Jenkins pipeline"
git push -u origin 04_kubernetes_101/02_deploy_to_kubernetes
```

## In the lab

### Step 3. Start the challenge

Click **START SOLVING** on the lab page. The playground runs for two
hours.

Done when: the page shows the tabs **Jenkins**, `target`, `docker` and
`kubernetes`, and the setup checks pass.

### Step 4. Make the ServiceAccount and the token

Run on **kubernetes**:

```sh
kubectl create serviceaccount jenkins-robot
kubectl create rolebinding jenkins-robot-binding \
    --clusterrole=cluster-admin --serviceaccount=default:jenkins-robot
kubectl create token jenkins-robot --duration=24h | tee ~/token.txt
```

The token is one line of about 950 characters. A new token replaces the
old one; both stay valid until they expire.

Done when: the last command prints a token that starts with `eyJ`.

### Step 5. Save the token in Jenkins (your step)

In the **Jenkins** tab, sign in as `admin` / `admin`. Go to **Manage
Jenkins** → **Credentials** → **System** → **Global** → **Add
Credentials** → **Secret text** → **Next**:

- Secret: the token from Step 4
- ID: `kube-token`
- Description: `k3s serviceaccount token of jenkins-robot`

Done when: the credential list shows `kube-token` of the type
`Secret text`.

Without this credential, the build stops with
`Could not find credentials entry with ID 'kube-token'`.

### Step 6. Seed the job from the branch

Open **seedRemote** → **Build with Parameters**:

- `REPO`: `https://github.com/esauflores/cs406bkk-ai-assisted-devops.git`
- `BRANCH`: `04_kubernetes_101/02_deploy_to_kubernetes`

Done when: the seed build is `SUCCESS`, and the dashboard shows the job
`myapp`.

### Step 7. Run the job

Open `myapp` and click **Build Now**.

Done when: the build is `SUCCESS`, and the console shows:

```text
Masking supported pattern matches of $KUBE_TOKEN
myapp   1/1     Running   0          12s   10.42.0.5   kubernetes
pod ip: 10.42.0.5
{"Name":"Hello","Description":"esauflores","Url":"127.0.0.1:4444"}
Finished: SUCCESS
```

The token shows as a masked value, and the pipeline removes the kubeconfig
file before it ends.

### Step 8. Check the Pod, the probes and the limits

Run on **kubernetes**:

```sh
kubectl get pod myapp -o wide
kubectl get pod myapp -o jsonpath='{.spec.containers[0].livenessProbe.httpGet.port}{"\n"}'
kubectl get pod myapp -o jsonpath='{.spec.containers[0].resources}{"\n"}'
kubectl describe pod myapp | grep -A2 -E "Liveness|Readiness"
```

Done when: the Pod is `Running`, both probes show port `4444`, and the
resources show `32Mi` as a request and `128Mi` as a limit.

### Step 9. Read the check counter

Done when: the header shows **Tasks 3/3**. The challenge changes to
`solved` by itself. It has no **COMPLETE** button.

### Step 10. Clean up the token

```sh
kubectl delete serviceaccount jenkins-robot
kubectl delete rolebinding jenkins-robot-binding
```

The credential in Jenkins stays, but its token stops to work. The
playground destroys the cluster after two hours.

### Step 11. Answer the questions

1. The kubelet pulls the image, not your shell. Which two things must be
   true before the Pod starts?
2. Why does a bare Pod need `delete` and `apply`, but a Deployment does
   not?
3. What does the liveness probe restart, and what does the readiness probe
   remove?
4. What happens on a node that has limits without requests?