# Single-stage build since we only use Python standard library
FROM python:3.12-alpine

# Install only essential runtime dependencies
RUN apk add --no-cache sox lame \
    && rm -rf /var/cache/apk/*

# Create non-root user for security
RUN addgroup -g 1001 -S appuser \
    && adduser -u 1001 -S appuser -G appuser

# Set working directory
WORKDIR /app

# Copy application code
COPY --chown=appuser:appuser app.py .

# Switch to non-root user
USER appuser

# Set optimized environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONOPTIMIZE=2

# Expose port
EXPOSE 8080

# Optimized health check
HEALTHCHECK --interval=60s --timeout=5s --start-period=10s --retries=2 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')" || exit 1

# Run with optimizations
CMD ["python", "-O", "app.py"]
