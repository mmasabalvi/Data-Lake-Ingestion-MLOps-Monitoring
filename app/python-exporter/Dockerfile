FROM python:3.11-slim

WORKDIR /app

COPY app/python-exporter/requirements.txt ./requirements.txt

# Increase timeout to survive your slow network
RUN pip install --no-cache-dir --default-timeout=300 -r requirements.txt

COPY app/python-exporter/ ./app
COPY model/ ./model
COPY config/ ./config

ENV PYTHONPATH="/app"

EXPOSE 8000

CMD ["uvicorn", "app.app:app", "--host", "0.0.0.0", "--port", "8000"]
