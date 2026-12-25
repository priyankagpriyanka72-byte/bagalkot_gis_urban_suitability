FROM python:3.11-slim

RUN useradd -m -u 1000 user
WORKDIR /app

# Install python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files, self-contained GIS datasets and pre-computed cache
COPY --chown=user:user . .

USER user

ENV PORT=10000
ENV HOST=0.0.0.0
ENV FLASK_DEBUG=False

EXPOSE 10000 7860 5000

CMD ["sh", "-c", "exec gunicorn wsgi:app --config gunicorn.conf.py"]
