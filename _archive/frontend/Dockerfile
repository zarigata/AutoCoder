FROM python:3.11-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies for demo backend
RUN pip install --upgrade pip && \
    pip install fastapi uvicorn httpx pydantic

# Copy frontend files
COPY . /app/

# Expose port
EXPOSE 8000

# Run demo backend
CMD ["python", "demo_backend.py"]
