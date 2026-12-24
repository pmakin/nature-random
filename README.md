# Nature Random

Навчальний DevOps-проєкт: Flask-застосунок, який показує випадкове фото тварини або природи.
Одна кодова база використовується у двох завданнях:

| Завдання | Що в репозиторії | Звіт |
|---|---|---|
| Docker | `Dockerfile`, `.dockerignore` | [docs/DOCKER.md](docs/DOCKER.md) |
| Jenkins CI/CD | `Jenkinsfile`, `scripts/deploy.sh`, `config/` | [REPORT.md](REPORT.md) |

**Автор:** Турковський Павло Михайлович, група 546а

## Структура

```
nature-random/
├── app.py                 # Flask-застосунок (/, /api/random, /health)
├── catalog.py             # каталог зображень (локальні файли або віддалені фото)
├── templates/index.html   # сторінка
├── static/style.css
├── static/images/         # власні фото (необов'язково)
├── tests/                 # pytest
├── requirements.txt       # Flask, gunicorn
├── requirements-dev.txt   # + pytest
├── VERSION
├── Dockerfile
├── Jenkinsfile
├── scripts/deploy.sh      # розгортання на сервері з відкатом
└── config/                # systemd, nginx, sudoers для сервера розгортання
```

## Локальний запуск

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
.venv/bin/python app.py          # http://localhost:5000
```

## Docker

```bash
docker build -t nature-random:1.0 .
docker run -d --name nature -p 5000:5000 nature-random:1.0
curl http://localhost:5000/health
```

Готовий образ: `docker pull <DOCKERHUB_LOGIN>/nature-random:1.0`

## Маршрути

| Маршрут | Опис |
|---|---|
| `/` | HTML-сторінка з випадковим фото |
| `/api/random` | JSON `{url, title}` |
| `/health` | JSON `{status: "ok", version}` — для healthcheck і smoke-тесту |
