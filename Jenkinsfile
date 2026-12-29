pipeline {
    agent any

    options {
        skipDefaultCheckout(true)
        disableConcurrentBuilds()
        timeout(time: 25, unit: 'MINUTES')
        timestamps()
    }

    triggers {
        pollSCM('H/2 * * * *')
    }

    environment {
        IMAGE_REPO = 'royalkenway/task-manager'
        AZURE_GROUP = 'rg-cloud-devops'
        AZURE_APP = 'royalkenway-task-manager'
        APP_URL = 'https://royalkenway-task-manager.azurewebsites.net'
        AZURE_CLI_IMAGE = 'mcr.microsoft.com/azure-cli:2.74.0-azurelinux3.0'
    }

    stages {
        stage('Source Code Checkout') {
            steps {
                deleteDir()
                script {
                    def revision = checkout scm
                    env.IMAGE_TAG = "jenkins-${env.BUILD_NUMBER}-${revision.GIT_COMMIT.take(12)}"
                    env.FULL_IMAGE = "${env.IMAGE_REPO}:${env.IMAGE_TAG}"
                    env.DEPLOY_MODE = readFile('deployment-mode.txt').trim()
                    if (!(env.DEPLOY_MODE in ['jenkins', 'github'])) {
                        error('deployment-mode.txt must contain jenkins or github')
                    }
                    echo "Image: ${env.FULL_IMAGE}; deployment mode: ${env.DEPLOY_MODE}"
                }
            }
        }

        stage('Dependency Installation') {
            steps {
                sh '''
                    python3 -m venv .venv
                    .venv/bin/python -m pip install -r requirements-dev.txt
                '''
            }
        }

        stage('Build') {
            steps {
                sh '.venv/bin/python -m compileall -q app.py tests'
            }
        }

        stage('Testing') {
            steps {
                sh '.venv/bin/python -m pytest -v --junitxml=test-results.xml'
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'test-results.xml'
                }
            }
        }

        stage('Docker Build') {
            steps {
                sh 'docker build --platform linux/amd64 --build-arg APP_VERSION="$IMAGE_TAG" -t "$FULL_IMAGE" .'
            }
        }

        stage('Image Publishing') {
            when { expression { env.DEPLOY_MODE == 'jenkins' } }
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub-credentials', usernameVariable: 'DH_USER', passwordVariable: 'DH_TOKEN')]) {
                    sh '''
                        set +x
                        export DOCKER_CONFIG=$(mktemp -d)
                        trap 'rm -rf "$DOCKER_CONFIG"' EXIT
                        printf '%s' "$DH_TOKEN" | docker login --username "$DH_USER" --password-stdin
                        docker push "$FULL_IMAGE"
                    '''
                }
            }
        }

        stage('Deployment') {
            when { expression { env.DEPLOY_MODE == 'jenkins' } }
            steps {
                withCredentials([string(credentialsId: 'azure-deploy-credentials', variable: 'AZURE_CREDS')]) {
                    sh '''
                        set +x
                        export AZURE_CLIENT_ID=$(python3 -c 'import json,os; print(json.loads(os.environ["AZURE_CREDS"])["clientId"])')
                        export AZURE_CLIENT_SECRET=$(python3 -c 'import json,os; print(json.loads(os.environ["AZURE_CREDS"])["clientSecret"])')
                        export AZURE_TENANT_ID=$(python3 -c 'import json,os; print(json.loads(os.environ["AZURE_CREDS"])["tenantId"])')
                        export AZURE_SUBSCRIPTION_ID=$(python3 -c 'import json,os; print(json.loads(os.environ["AZURE_CREDS"])["subscriptionId"])')
                        docker run --rm \
                            -e AZURE_CLIENT_ID -e AZURE_CLIENT_SECRET -e AZURE_TENANT_ID \
                            -e AZURE_SUBSCRIPTION_ID -e AZURE_GROUP -e AZURE_APP -e FULL_IMAGE \
                            --entrypoint /bin/bash "$AZURE_CLI_IMAGE" -c '
                                set -euo pipefail
                                az login --service-principal --username "$AZURE_CLIENT_ID" --password="$AZURE_CLIENT_SECRET" --tenant "$AZURE_TENANT_ID" --output none
                                az webapp config container set --resource-group "$AZURE_GROUP" --name "$AZURE_APP" --subscription "$AZURE_SUBSCRIPTION_ID" --docker-custom-image-name "$FULL_IMAGE" --output none
                                az webapp restart --resource-group "$AZURE_GROUP" --name "$AZURE_APP" --subscription "$AZURE_SUBSCRIPTION_ID" --output none
                                echo "Azure deployment requested for $FULL_IMAGE"
                            '
                    '''
                }
            }
        }

        stage('Verification') {
            when { expression { env.DEPLOY_MODE == 'jenkins' } }
            steps {
                sh '''
                    .venv/bin/python - <<'PY'
import json
import os
import time
from urllib.request import urlopen

url = os.environ['APP_URL']
expected = os.environ['IMAGE_TAG']
for attempt in range(1, 31):
    try:
        with urlopen(url + '/health?release=' + expected, timeout=10) as response:
            health = json.load(response)
        with urlopen(url + '/version?release=' + expected, timeout=10) as response:
            version = json.load(response)
        print(f'Attempt {attempt}: health={health}, version={version}', flush=True)
        if health.get('status') == 'healthy' and version.get('version') == expected:
            print('DEPLOYMENT VERIFIED: ' + expected)
            break
    except Exception as exc:
        print(f'Attempt {attempt}: {exc}', flush=True)
    if attempt < 30:
        time.sleep(10)
else:
    raise SystemExit('Azure did not return the expected healthy release')
PY
                '''
            }
        }
    }

    post {
        success { echo 'Pipeline completed successfully.' }
        failure { echo 'Pipeline failed. Inspect the failed stage and console output.' }
    }
}
