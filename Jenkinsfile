pipeline {
    agent any

    triggers {
        pollSCM('H/5 * * * *')   // look at the repository about every 5 minutes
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
                sh "go test ./..."
            }
        }
        stage('Build') {
            steps {
                sh "go build -o main main.go"
            }
        }

        stage('Deploy') {
            steps {
                withCredentials([sshUserPrivateKey(
                    credentialsId: 'target-ssh',
                    keyFileVariable: 'SSH_KEY',
                    usernameVariable: 'SSH_USER'
                )]) {
                    sh 'ansible-playbook -i hosts.ini --private-key "$SSH_KEY" --user "$SSH_USER" playbook.yml'
                }
            }
        }
    }
}
