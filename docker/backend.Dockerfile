FROM python:3.11-slim

WORKDIR /app

COPY backend/requirements.txt /app/requirements.txt
# Install only core requirements in Docker; MetaTrader5 is Windows-only and kept out of container builds
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY backend /app/backend
WORKDIR /app/backend

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
