# Backend: Evento Python API server (standard library only, no pip dependencies)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    EVENTO_HOST=0.0.0.0 \
    EVENTO_PORT=8000 \
    EVENTO_DATA_DIR=/data

WORKDIR /app
COPY gateway/ ./gateway/
COPY frontend/ ./frontend/
COPY modules/ ./modules/
COPY tests/ ./tests/

VOLUME ["/data"]
EXPOSE 8000

CMD ["python", "gateway/server.py"]
