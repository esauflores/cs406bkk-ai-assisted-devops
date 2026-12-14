pipeline {
    agent any

    triggers {
        pollSCM('H/5 * * * *')   // look at the repository about every 5 minutes
    }

    options {
        disableConcurrentBuilds()
    }

    environment {
        DOCKER_ID = 'esaufloressv'
        IMAGE_TAG = "${DOCKER_ID}/cs406-app:${BUILD_NUMBER}"
    }

    stages {
        stage('Build Image') {
            steps {
                sh 'docker build -t "$IMAGE_TAG" .'
            }
        }

        stage('Push Image') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'dockerhub',
                    usernameVariable: 'HUB_USER',
                    passwordVariable: 'HUB_TOKEN'
                )]) {
                    sh '''set +x
                    printf '%s' "$HUB_TOKEN" | docker login --username "$HUB_USER" --password-stdin
                    docker push docker.io/"$IMAGE_TAG"
                    docker logout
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
                    ssh -i "$SSH_KEY" -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes "$SSH_USER@docker" "docker rm -f cs406-app || true; docker pull docker.io/$IMAGE_TAG; docker run -d --name cs406-app -p 4444:4444 docker.io/$IMAGE_TAG"
                    '''
                }
            }
        }
    }
}