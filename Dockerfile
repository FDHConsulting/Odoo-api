# 🌿 Odoo API - FastAPI Microservice (Modular Architecture)
FROM python:3.11-slim

WORKDIR /app

# Build arguments for metadata
ARG VERSION=${VERSION:-3.0.0}

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy modular application code
COPY core/ ./core/
COPY models/ ./models/
COPY routers/ ./routers/
COPY main.py .

# Create non-root user
RUN useradd -m -u 1000 apiuser && chown -R apiuser:apiuser /app
USER apiuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8005/health || exit 1

# Expose port
EXPOSE 8005

# OCI Image Labels (metadata)
LABEL org.opencontainers.image.title="Localia Odoo API v3" \
      org.opencontainers.image.description="FastAPI microservice for Odoo ERP - Modular architecture with dynamic router loading" \
      org.opencontainers.image.name="localia.love/odoo-api" \
      org.opencontainers.image.version="$VERSION" \
      org.opencontainers.image.vendor="localia.love" \
      org.opencontainers.image.url="https://localia.love" \
      org.opencontainers.image.documentation="https://docs.localia.love/odoo-api" \
      org.opencontainers.image.source="https://github.com/localia/odoo-api"

# Run the application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8005"]
