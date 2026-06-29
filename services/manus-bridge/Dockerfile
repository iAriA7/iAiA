FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MANUS_BRIDGE_BASE_URL=http://localhost:8026

WORKDIR /app

COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src

EXPOSE 8026

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8026"]
