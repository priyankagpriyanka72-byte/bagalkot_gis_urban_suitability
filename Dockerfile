FROM python:3.11-slim

WORKDIR /app

# Install python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files and self-contained GIS datasets
COPY . .

ENV PORT=5000
ENV HOST=0.0.0.0
ENV FLASK_DEBUG=False

EXPOSE 5000

CMD ["sh", "-c", "exec gunicorn wsgi:app --bind 0.0.0.0:${PORT:-5000} --workers 2 --threads 4 --timeout 120"]
