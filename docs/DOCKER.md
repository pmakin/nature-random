# Звіт: Docker — образ Flask-застосунку з випадковим фото тварини/природи

**Виконав:** Турковський П. М., група 546а
**Образ на Docker Hub:** https://hub.docker.com/r/pmakin1/nature-random

## 1. Завдання

Використовуючи матеріали лекції 2 з Docker, створити Docker-образ з Python Flask-застосунком, який показує випадкове зображення тварини або природи, та опублікувати його на Docker Hub.

## 2. Застосунок

- `app.py` — Flask-застосунок. На кожен запит `/` вибирає випадкове зображення і рендерить шаблон `templates/index.html`. Додатково: `/api/random` (JSON) і `/health` (для HEALTHCHECK).
- `catalog.py` — якщо в `static/images/` є фото, застосунок бере їх (образ не залежить від інтернету); інакше — віддалений каталог тематичних фото (лисиця, сова, олень, ліс, гори, водоспад…).
- `requirements.txt` — Flask і gunicorn (production WSGI-сервер замість вбудованого dev-сервера Flask).

## 3. Dockerfile

| Інструкція | Призначення |
|---|---|
| `FROM python:3.12-slim` | легкий базовий образ з Python |
| `WORKDIR /app` | робочий каталог у контейнері |
| `ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1` | без .pyc, логи одразу в stdout |
| `RUN groupadd … useradd …` + `USER web` | застосунок працює не від root |
| `COPY requirements.txt` → `RUN pip install` | окремий шар залежностей кешується між збірками |
| `COPY app.py catalog.py VERSION templates static` | код застосунку |
| `EXPOSE 5000` | документує порт |
| `HEALTHCHECK` | Docker перевіряє `/health` кожні 30 с |
| `CMD ["gunicorn", …]` | запуск gunicorn з 2 воркерами |

`.dockerignore` виключає `.git`, тести, документацію та файли Jenkins, щоб вони не потрапляли в контекст збірки та образ.

## 4. Збірка і запуск

```bash
docker build -t nature-random:1.0 .
docker images nature-random
docker run -d --name nature -p 5000:5000 nature-random:1.0
docker ps                      # STATUS: Up … (healthy)
curl http://localhost:5000/health
docker logs nature
```

![Збірка образу](screenshots/d01-build.png)

![Запущений контейнер (docker ps, healthy)](screenshots/d02-ps.png)

![Застосунок у браузері — фото 1](screenshots/d03-browser-1.png)

![Застосунок у браузері — після оновлення, інше фото](screenshots/d04-browser-2.png)

## 5. Публікація на Docker Hub

```bash
docker login
docker tag nature-random:1.0 pmakin1/nature-random:1.0
docker tag nature-random:1.0 pmakin1/nature-random:latest
docker push pmakin1/nature-random:1.0
docker push pmakin1/nature-random:latest
```

Перевірка, що образ працює з Docker Hub на «чистій» машині:

```bash
docker rm -f nature
docker rmi nature-random:1.0 pmakin1/nature-random:1.0
docker run -d --name nature -p 5000:5000 pmakin1/nature-random:1.0
```

![docker push](screenshots/d05-push.png)

![Сторінка репозиторію на Docker Hub](screenshots/d06-dockerhub.png)

## 6. Висновки

Створено Docker-образ Flask-застосунку, що показує випадкове фото тварини або природи. Образ побудовано на `python:3.12-slim`, залежності винесено в окремий кешований шар, застосунок запускається через gunicorn від непривілейованого користувача, стан контейнера контролюється HEALTHCHECK. Образ опубліковано на Docker Hub і перевірено запуском з реєстру.
