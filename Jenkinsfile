pipeline {
    agent any

    options {
        disableConcurrentBuilds()
    }

    environment {
        IMAGE = "ttl.sh/cs406bkk-exam-esauflores-${BUILD_NUMBER}:2h"
        KUBECONFIG = '/var/lib/jenkins/.kube/config'
    }

    stages {
        stage('Trust hosts') {
            steps {
                sh '''mkdir -p "$HOME/.ssh"

                ssh-keyscan -t ed25519 target docker >> "$HOME/.ssh/known_hosts"
                '''
            }
        }

        stage('Test') {
            steps {
                sh 'docker build -f deploy/docker/Dockerfile --target test -t "$IMAGE-test" .'
            }
        }

        stage('Build Image') {
            steps {
                sh '''set -x
                docker build -f deploy/docker/Dockerfile -t "$IMAGE" .

                docker push "$IMAGE"
                '''
            }
        }

        stage('Deploy target') {
            steps {
                withCredentials([sshUserPrivateKey(
                    credentialsId: 'target-ssh',
                    keyFileVariable: 'SSH_KEY',
                    usernameVariable: 'SSH_USER'
                )]) {
                    sh 'ansible-playbook -i deploy/ansible/hosts.ini --private-key "$SSH_KEY" --user "$SSH_USER" deploy/ansible/playbook.yml'
                }
            }
        }

        stage('Deploy docker') {
            steps {
                withCredentials([sshUserPrivateKey(
                    credentialsId: 'target-ssh',
                    keyFileVariable: 'SSH_KEY',
                    usernameVariable: 'SSH_USER'
                )]) {
                    sh '''set +x
                    SSH="ssh -i $SSH_KEY -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes $SSH_USER@docker"
                    SCP="scp -i $SSH_KEY -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes"

                    $SSH "mkdir -p /home/laborant/myapp-compose"

                    $SCP deploy/docker/compose.yaml $SSH_USER@docker:/home/laborant/myapp-compose/compose.yaml

                    $SSH "docker rm -f myapp || true"

                    $SSH "cd /home/laborant/myapp-compose && IMAGE=$IMAGE docker compose up -d --wait --remove-orphans"
                    '''
                }
            }
        }

        stage('Deploy kubernetes') {
            steps {
                sh '''sed "s#IMAGE_PLACEHOLDER#$IMAGE#" deploy/k8s/deployment.yaml | kubectl apply -f -

                kubectl apply -f deploy/k8s/service.yaml

                kubectl rollout status deployment/myapp --timeout=180s

                kubectl get deploy,svc,pods -l app=myapp
                '''
            }
        }
    }
}
