FROM python:3.11-slim

# Minimal runtime tweaks
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Workdir at project root inside container
WORKDIR /app

# 1) Install only what the FastAPI app actually needs
COPY app/python-exporter/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --default-timeout=300 -r requirements.txt

# 2) Copy JUST the pieces needed at runtime
COPY app/python-exporter/ ./app
COPY model/ ./model
COPY config/ ./config

# 3) Make project importable from /app
ENV PYTHONPATH=/app

# 4) Expose FastAPI port
EXPOSE 8000

# 5) Start FastAPI app
CMD ["uvicorn", "app.app:app", "--host", "0.0.0.0", "--port", "8000"]
