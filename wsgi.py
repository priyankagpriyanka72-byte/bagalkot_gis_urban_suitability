import os
import config
from app import app

# Production application callable
application = app

if __name__ == "__main__":
    from waitress import serve
    port = int(os.environ.get("PORT", config.PORT))
    host = os.environ.get("HOST", config.HOST)
    print(f"Starting production WSGI server (Waitress) on http://{host}:{port}")
    serve(app, host=host, port=port, threads=6)
