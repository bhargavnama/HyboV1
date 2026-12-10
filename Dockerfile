# ==============================================================================
# HYBO-CityInsideOut - Hugging Face Spaces & Production Dockerfile
# ==============================================================================

FROM python:3.11-slim

# Prevent Python from writing .pyc files and enable unbuffered logging
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HYBO_DATA_DIR=/var/lib/hybo \
    PORT=7860 \
    HOME=/home/user

# Install system dependencies (build-essential, curl for health checks)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user (Required by Hugging Face Spaces with UID 1000)
RUN useradd -m -u 1000 user

WORKDIR /app

# Copy dependency specifications first for layer caching
COPY requirements.txt .

# Install dependencies into Python environment
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY . .

# Ensure proper permissions for non-root user
RUN mkdir -p /app/storage /var/lib/hybo && \
    chown -R user:user /app /var/lib/hybo

USER user

# Hugging Face Spaces default port
EXPOSE 7860

# Health check to ensure service readiness
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:7860/api/health || exit 1

# Launch FastAPI ASGI server via Uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]
