// Pipeline: Jenkins-диспетчер (VM1) -> агент linux-python (VM2) -> сервер розгортання (VM3)
pipeline {
    agent { label 'linux-python' }          // усі етапи виконуються на агенті, не на диспетчері
    options {
        skipDefaultCheckout()
        disableConcurrentBuilds()
        timestamps()
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }
    triggers { pollSCM('H/2 * * * *') }     // перевірка нових комітів кожні ~2 хв
    environment {
        DEPLOY_HOST = '192.168.56.103'      // IP сервера розгортання (VM3)
        DEPLOY_USER = 'deploy'
    }
    stages {
        stage('Checkout') {
            steps { deleteDir(); checkout scm }
        }
        stage('Dependencies') {
            steps { sh 'python3 -m venv .venv && .venv/bin/pip install -q -r requirements-dev.txt' }
        }
        stage('Tests') {
            steps { sh '.venv/bin/python -m pytest -q --junitxml=results.xml' }
            post { always { junit 'results.xml' } }
        }
        stage('Package') {
            steps {
                sh 'mkdir -p dist && tar -czf dist/nature-random.tar.gz app.py catalog.py VERSION requirements.txt templates static'
                archiveArtifacts artifacts: 'dist/nature-random.tar.gz', fingerprint: true
            }
        }
        stage('Deploy') {
            steps {
                sshagent(credentials: ['deploy-ssh']) {
                    sh '''
                        scp -o BatchMode=yes -o StrictHostKeyChecking=accept-new \
                            dist/nature-random.tar.gz $DEPLOY_USER@$DEPLOY_HOST:/opt/nature-random/incoming/$BUILD_NUMBER.tar.gz
                        ssh -o BatchMode=yes $DEPLOY_USER@$DEPLOY_HOST bash -s -- "$BUILD_NUMBER" < scripts/deploy.sh
                    '''
                }
            }
        }
        stage('Smoke test') {
            steps {
                sh 'curl -fsS http://$DEPLOY_HOST/health && curl -fsS http://$DEPLOY_HOST/ | grep -q "Nature Random"'
            }
        }
    }
    post {
        success { echo "Розгорнуто: http://${env.DEPLOY_HOST}/" }
        failure { echo 'Збірка не вдалася — дивіться Console Output' }
    }
}
