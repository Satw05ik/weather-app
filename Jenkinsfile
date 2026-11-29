
pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                echo 'Weather App source code checked out'
            }
        }

        stage('Build Docker Image') {
            steps {
                sh 'docker build -t weather-app:latest .'
            }
        }
    }
}
