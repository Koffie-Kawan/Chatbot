# Koffie Kawan AI Service - siap untuk Hugging Face Spaces (Docker SDK, port 7860)
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    PORT=7860 CHROMA_DIR=/tmp/chroma ANONYMIZED_TELEMETRY=False

# HF Spaces menjalankan container sebagai user non-root (uid 1000)
RUN useradd -m -u 1000 app
WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY --chown=app:app app ./app
COPY --chown=app:app knowledge ./knowledge
COPY --chown=app:app models ./models
COPY --chown=app:app data/catalog.json ./data/catalog.json

USER app
EXPOSE 7860
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s CMD python -c "import urllib.request,os;urllib.request.urlopen(f'http://localhost:{os.environ.get(\"PORT\",\"7860\")}/health')"
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
