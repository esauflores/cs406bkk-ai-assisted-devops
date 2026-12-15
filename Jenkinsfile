pipeline {
    agent any

    triggers {
        pollSCM('H/5 * * * *')
    }

    options {
        disableConcurrentBuilds()
    }

    tools {
        go "1.27.3"
    }

    stages {
        stage('Test') {
            steps {
                sh 'go test ./...'
            }
        }

        stage('Build') {
            steps {
                sh 'go build -o main main.go'
            }
        }

        stage('Deploy') {
            steps {
                withCredentials([sshUserPrivateKey(
                    credentialsId: 'target-ssh',
                    keyFileVariable: 'SSH_KEY',
                    usernameVariable: 'SSH_USER'
                )]) {
                    sh '''set -x
                    SSH="ssh -i $SSH_KEY -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes $SSH_USER@target"
                    SCP="scp -i $SSH_KEY -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes"

                    $SSH "sudo systemctl stop myapp.service || true"

                    $SSH "mkdir -p /home/laborant/myapp"

                    $SCP main $SSH_USER@target:/home/laborant/myapp/main

                    $SCP myapp.service $SSH_USER@target:/tmp/myapp.service

                    $SSH "sudo install -m 644 /tmp/myapp.service /etc/systemd/system/myapp.service"

                    $SSH "sudo systemctl daemon-reload"
                    '''
                }
            }
        }

        stage('Start') {
            steps {
                withCredentials([sshUserPrivateKey(
                    credentialsId: 'target-ssh',
                    keyFileVariable: 'SSH_KEY',
                    usernameVariable: 'SSH_USER'
                )]) {
                    sh '''set -x
                    SSH="ssh -i $SSH_KEY -o BatchMode=yes -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes $SSH_USER@target"

                    $SSH "sudo systemctl enable myapp.service"

                    $SSH "sudo systemctl restart myapp.service"
                    '''
                }
            }
        }

        stage('Verify') {
            steps {
                sh '''set -x
                for i in $(seq 1 10); do
                    if curl -fsS http://target:4444/ | grep -q '"Name":"Hello"'; then
                        echo "the application answers"
                        exit 0
                    fi

                    sleep 2
                done

                echo "the application does not answer"
                exit 1
                '''
            }
        }
    }
}
