FROM python:3.12-slim
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends gosu && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/data && useradd -r -u 10001 tracker && chown -R tracker:tracker /app

ENV TRACKR_DB=/app/data/trackr.sqlite3
ENV TRACKR_HTTPS=1

EXPOSE 8080

CMD ["sh", "-c", "mkdir -p /app/data && chown -R tracker:tracker /app/data && exec gosu tracker gunicorn --bind 0.0.0.0:${PORT:-8080} --workers 2 --threads 4 app:app"]
