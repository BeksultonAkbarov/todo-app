pipeline {
    agent any

    stages {
        stage('Pull latest image') {
            steps {
                sh 'docker pull beksulton/todo-app:latest'
            }
        }
        stage('Deploy') {
            steps {
                sh 'docker compose -f docker-compose.prod.yml up -d'
            }
        }
    }
}
