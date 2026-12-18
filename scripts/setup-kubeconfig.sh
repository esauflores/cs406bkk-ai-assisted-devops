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
