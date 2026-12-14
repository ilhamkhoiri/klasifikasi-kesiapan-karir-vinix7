# Dockerfile untuk Deployment Backend Flask + Hybrid Naive Bayes di Hugging Face Spaces (Port 7860)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=7860

WORKDIR /app

# Instal dependensi Python Backend
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r backend/requirements.txt

# Salin kode backend, artefak model (.joblib & .json), dan dataset sampel/template
COPY backend ./backend
COPY dataset ./dataset

# Pastikan folder instance dapat ditulis & latih ulang model agar 100% cocok dengan versi Linux Python di kontainer
RUN mkdir -p /app/backend/instance && chmod -R 777 /app/backend/instance \
    && python -m backend.ml.train_kdd_pipeline

EXPOSE 7860

CMD ["sh", "-c", "gunicorn backend.app:app --bind 0.0.0.0:${PORT:-7860} --workers 2 --timeout 120"]
