import os

# Production Gunicorn configuration for Bagalkot GIS Portal
# Optimized for cloud deployment (e.g., Render Free Plan with 512 MB RAM limit)

# Listen on 0.0.0.0 and hosting platform's assigned PORT
port = os.environ.get("PORT", "5000")
bind = f"0.0.0.0:{port}"

# 1 worker process to fit comfortably within 512 MB RAM
# Multiple threads handle concurrent requests using shared in-memory spatial indices
workers = int(os.environ.get("WEB_CONCURRENCY", "1"))
threads = int(os.environ.get("GUNICORN_THREADS", "4"))
worker_class = "gthread"

# 120-second timeout to handle large GIS layer GeoJSON streaming
timeout = int(os.environ.get("GUNICORN_TIMEOUT", "120"))
keepalive = 5

# Stream logs directly to stdout/stderr for cloud platform log collection
accesslog = "-"
errorlog = "-"
loglevel = "info"
