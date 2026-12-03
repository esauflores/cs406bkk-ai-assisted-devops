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
                    sh '''
                        set +x
                        scp -o StrictHostKeyChecking=no -i "$SSH_KEY" \
                            main "$SSH_USER@target:main.new"
                        ssh -o StrictHostKeyChecking=no -i "$SSH_KEY" "$SSH_USER@target" \
                            'mv -f ~/main.new ~/main && sudo -n systemctl restart main.service'
                    '''
                }
            }
        }
    }
}
