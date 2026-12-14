pipeline {
    agent any

    triggers {
        pollSCM('H/5 * * * *')   // look at the repository about every 5 minutes
    }

    options {
        disableConcurrentBuilds()
    }

    environment {
        IMAGE = "cs406-app:${BUILD_NUMBER}"
    }

    stages {
        stage('Build Image') {
            steps {
                sh 'docker build -t "$IMAGE" .'
            }
        }

        stage('Ship Image') {
            steps {
                withCredentials([sshUserPrivateKey(
                    credentialsId: 'target-ssh',
                    keyFileVariable: 'SSH_KEY',
                    usernameVariable: 'SSH_USER'
                )]) {
                    sh '''set +x
                    docker save "$IMAGE" -o /tmp/cs406-app.tar
                    scp -i "$SSH_KEY" -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes /tmp/cs406-app.tar "$SSH_USER@docker:/tmp/cs406-app.tar"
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
                    ssh -i "$SSH_KEY" -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes "$SSH_USER@docker" "docker load -i /tmp/cs406-app.tar && docker rm -f cs406-app || true; docker run -d --name cs406-app -p 4444:4444 $IMAGE"
                    '''
                }
            }
        }
    }
}