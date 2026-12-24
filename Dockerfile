# Образ Flask-застосунку Nature Random
FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Непривілейований користувач для запуску застосунку
RUN groupadd --system web && useradd --system --gid web web

# Спершу залежності — шар кешується, поки requirements.txt не змінено
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Код застосунку
COPY app.py catalog.py VERSION ./
COPY templates/ templates/
COPY static/ static/

USER web
EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=2)"]

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]
