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
