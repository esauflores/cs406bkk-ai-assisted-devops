pipeline {
    agent any

    triggers {
        pollSCM('H/5 * * * *')   // look at the repository about every 5 minutes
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
    }
}
