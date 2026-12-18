pipeline {
    agent any

    options {
        skipDefaultCheckout()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
        timeout(time: 15, unit: 'MINUTES')
    }

    parameters {
        string(name: 'REPO_URL', defaultValue: 'https://github.com/deni31formax-bot/cicd-demo-app.git', trim: true,
               description: 'Git repository URL')
        string(name: 'GIT_BRANCH', defaultValue: 'master', trim: true, description: 'Git branch')
        booleanParam(name: 'RUN_TESTS', defaultValue: true, description: 'Run unit tests and coverage')
        booleanParam(name: 'DEPLOY', defaultValue: false, description: 'Deploy on localhost')
        string(name: 'APP_PORT', defaultValue: '18080', trim: true, description: 'Local port 1024-65535')
    }

    stages {
        stage('Checkout') {
            steps {
                deleteDir()
                sh '''
                    test -n "$REPO_URL" && test -n "$GIT_BRANCH" || {
                        echo 'REPO_URL and GIT_BRANCH must be nonempty.' >&2
                        exit 2
                    }
                    git check-ref-format "refs/heads/$GIT_BRANCH"
                    git init -q
                    GIT_TERMINAL_PROMPT=0 git fetch --no-tags --depth=1 -- \\
                        "$REPO_URL" "refs/heads/$GIT_BRANCH"
                    git checkout --detach FETCH_HEAD
                '''
                script {
                    env.GIT_SHA = sh(script: 'git rev-parse HEAD', returnStdout: true).trim()
                    env.IMAGE_TAG = "student-app:${env.BUILD_NUMBER}-${env.GIT_SHA.take(8)}"
                }
                echo "SHA=${env.GIT_SHA}, branch=${params.GIT_BRANCH}, build=${env.BUILD_NUMBER}"
            }
        }

        stage('Validate') {
            steps {
                script {
                    if (!params.REPO_URL?.trim() || !params.GIT_BRANCH?.trim()) {
                        error('REPO_URL and GIT_BRANCH must be nonempty.')
                    }
                    if (!(params.APP_PORT ==~ /[0-9]{4,5}/) ||
                        !(params.APP_PORT.toInteger() in 1024..65535)) {
                        error('APP_PORT must be an integer from 1024 to 65535.')
                    }
                    if (params.DEPLOY && !params.RUN_TESTS) {
                        error('DEPLOY=true requires RUN_TESTS=true.')
                    }
                    env.APP_BIND_PORT = params.APP_PORT.toInteger().toString()
                }
                sh '''
                    for file in README.md requirements.txt Dockerfile .dockerignore Jenkinsfile \\
                        src/calculator.py src/http_app.py tests/test_calculator.py \\
                        tests/test_http_app.py ansible/deploy.yml; do
                        if [ ! -f "$file" ]; then
                            echo "Missing required file: $file" >&2
                            exit 2
                        fi
                    done
                '''
            }
        }

        stage('Lint') {
            steps {
                sh '''
                    python3 -m venv --system-site-packages --without-pip .venv
                    if ! .venv/bin/python -c 'import flake8, coverage'; then
                        test -n "${LAB_WHEELHOUSE:-}" || {
                            echo 'Install flake8 and coverage or set LAB_WHEELHOUSE.' >&2
                            exit 2
                        }
                        python3 -m venv --system-site-packages .venv
                        .venv/bin/python -m pip install --no-index \\
                            --find-links "$LAB_WHEELHOUSE" -r requirements.txt
                    fi
                    if .venv/bin/python -m flake8 src tests > lint-report.txt 2>&1; then
                        echo 'flake8 passed' >> lint-report.txt
                        cat lint-report.txt
                    else
                        status=$?
                        cat lint-report.txt
                        exit "$status"
                    fi
                '''
            }
        }

        stage('Test') {
            when { expression { params.RUN_TESTS } }
            steps {
                sh '''
                    status=0
                    .venv/bin/python -m coverage run --source=src \\
                        -m unittest discover -s tests -v > test-report.txt 2>&1 || status=$?
                    cat test-report.txt
                    if [ -f .coverage ]; then
                        .venv/bin/python -m coverage xml -o coverage.xml
                    fi
                    exit "$status"
                '''
            }
        }

        stage('Build Image') {
            steps {
                sh '''
                    docker image inspect python:3.12-slim > /dev/null || {
                        echo 'Required base image python:3.12-slim is missing locally.' >&2
                        exit 2
                    }
                    docker build --network=none --pull=false --tag "$IMAGE_TAG" .
                    printf 'SHA=%s\\nBRANCH=%s\\nBUILD_NUMBER=%s\\nIMAGE=%s\\n' \\
                        "$GIT_SHA" "$GIT_BRANCH" "$BUILD_NUMBER" "$IMAGE_TAG" > build-info.txt
                    cat build-info.txt
                '''
            }
        }

        stage('Deploy') {
            when { expression { params.DEPLOY } }
            steps {
                sh '''
                    ansible-playbook -i localhost, ansible/deploy.yml --syntax-check
                    ansible-playbook -i localhost, ansible/deploy.yml \\
                        -e "app_image=$IMAGE_TAG app_port=$APP_BIND_PORT"
                '''
            }
        }

        stage('Verify') {
            when { expression { params.DEPLOY } }
            steps {
                sh '''
                    curl --fail --silent --show-error --noproxy '*' --max-time 5 \\
                        "http://127.0.0.1:$APP_BIND_PORT/health" -o health-response.json
                    cat health-response.json
                    echo
                    python3 -c 'import json; d=json.load(open("health-response.json")); assert d == {"status": "ok"}, d'
                '''
            }
        }
    }

    post {
        always {
            echo "Pipeline result: ${currentBuild.currentResult}"
            archiveArtifacts artifacts: 'build-info.txt,coverage.xml,*-report.txt,health-response.json',
                             allowEmptyArchive: true
        }
    }
}
