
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
                sh '''
                    docker build \
                        -t satw05ik/weather-app:${BUILD_NUMBER} \
                        -t satw05ik/weather-app:latest .
                '''
            }
        }

        stage('Push Docker Image') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'dockerhub-credentials',
                    usernameVariable: 'DOCKER_USERNAME',
                    passwordVariable: 'DOCKER_PASSWORD'
                )]) {
                    sh '''
                        echo "$DOCKER_PASSWORD" | docker login \
                            -u "$DOCKER_USERNAME" --password-stdin

                        docker push satw05ik/weather-app:${BUILD_NUMBER}
                        docker push satw05ik/weather-app:latest

                        docker logout
                    '''
                }
            }
        }

        stage('Deploy to Kubernetes') {
            steps {
                sh '''
                    export KUBECONFIG=/var/lib/jenkins/.kube/config

                    kubectl set image deployment/weather-app \
                        weather-app=satw05ik/weather-app:${BUILD_NUMBER}

                    kubectl rollout status deployment/weather-app \
                        --timeout=120s
                '''
            }
        }

        stage('Update Public Website') {
            steps {
                sh '''
                    docker pull satw05ik/weather-app:${BUILD_NUMBER}

                    docker rm -f weather-app-container || true

                    docker run -d \
                        --name weather-app-container \
                        -p 5000:5000 \
                        --restart unless-stopped \
                        satw05ik/weather-app:${BUILD_NUMBER}
                '''
            }
        }
    }
}


