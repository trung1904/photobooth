"""
WSGI entry point for production deployment.
Use with Gunicorn or other WSGI servers.
"""
from photobooth.app import create_app

app = create_app()

if __name__ == "__main__":
    app.run()

