# Практическая работа № 2. Локальный CI/CD в Ubuntu

HTTP-сервис использует `src/calculator.py` из учебного проекта `ThisIsMikeyS/cicd-demo-app`.
В контейнере он слушает `0.0.0.0:8080`. На хосте Ansible публикует его на `127.0.0.1:18080`.

## Python

```bash
python3 -m unittest discover -s tests -v
python3 -m flake8 src tests
python3 -m coverage run --source=src -m unittest discover -s tests -v
python3 -m coverage xml -o coverage.xml
```

Для офлайн-запуска нужны заранее установленные `flake8` и `coverage` или локальный каталог wheels, путь к которому Jenkins получает из `LAB_WHEELHOUSE`. Список Python-зависимостей находится в `requirements.txt`.

## Jenkins

Создайте задание типа **Pipeline**, выберите **Pipeline script** и вставьте `Jenkinsfile`. Jenkins, Docker Engine и Ansible работают в одной Ubuntu. У пользователя Jenkins должен быть доступ к локальному сокету Docker. В Ansible должна быть установлена коллекция `community.docker`.

| Параметр | Тип | Значение по умолчанию |
| --- | --- | --- |
| `REPO_URL` | String | `file:///var/lib/jenkins/lab2-source.git` |
| `GIT_BRANCH` | String | `master` |
| `RUN_TESTS` | Boolean | `true` |
| `DEPLOY` | Boolean | `false` |
| `APP_PORT` | String | `18080` |

Для `REPO_URL` можно указать URL личного форка, когда сеть доступна. При офлайн-работе задайте URL локального Git-репозитория, доступного Jenkins. Ветка `broken-tests` намеренно ожидает `6` вместо `5` в `test_add`.

## Docker и Ansible

Для сборки без сети в Docker Engine заранее должен быть доступен `python:3.12-slim`.

```bash
image="student-app:manual-$(git rev-parse --short=8 HEAD)"
docker image inspect python:3.12-slim >/dev/null
docker build --network=none --pull=false -t "$image" .
ansible-playbook -i localhost, ansible/deploy.yml --syntax-check
ansible-playbook -i localhost, ansible/deploy.yml \
  -e "app_image=$image app_port=18080"
docker ps --filter 'name=^/student-app$'
curl --fail -i http://127.0.0.1:18080/health
curl --fail 'http://127.0.0.1:18080/add?a=2&b=3'
```

Ожидаемые ответы `{"status":"ok"}` и `{"result":5}`. Неверные или отсутствующие операнды дают HTTP 400.
Ansible использует `connection: local` и сокет `/var/run/docker.sock`. Повторный запуск с тем же тегом и портом должен дать `changed=0` и сохранить ID контейнера и время `StartedAt`.

Для отката примените playbook с прежним локальным тегом из `build-info.txt`. Для остановки учебного контейнера используйте `docker stop student-app`, для удаления после остановки — `docker rm student-app`.
