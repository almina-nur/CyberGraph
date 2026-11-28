FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd -r cybergraph \
    && useradd -r -g cybergraph cybergraph

COPY backend/ ./backend/
COPY src/ ./src/

ENV PYTHONPATH=/app/src
USER cybergraph

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s \
  CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health', timeout=4).close()"]

CMD ["uvicorn", "backend.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
