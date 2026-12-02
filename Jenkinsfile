pipeline {
    agent any

    tools {
        go "1.27.3"
    }

    stages {
        stage('Build') {
            steps {
                sh "go build -o main main.go"
            }
        }
    }
}
