FROM python:3.11-slim

# ffmpeg from Debian repo = LGPL build (no --enable-gpl/--enable-nonfree),
# safe for commercial/closed-source use.
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

ENV STORAGE_DIR=/app/storage
RUN mkdir -p /app/storage

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "10000"]
