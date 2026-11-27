# Lightweight, zero-dependency image for k8s-pulse live Kubernetes demo
FROM python:3.11-alpine

# Build-time version argument (build v1.0 and v2.0 from this single Dockerfile)
ARG APP_VERSION=v1.0
ENV APP_VERSION=${APP_VERSION}
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Copy application code
COPY server.py /app/server.py

# Document container HTTP port
EXPOSE 8080

# Use exec form so Python runs as PID 1 and receives SIGTERM directly
# during Kubernetes zero-downtime rolling updates
CMD ["python", "server.py"]
