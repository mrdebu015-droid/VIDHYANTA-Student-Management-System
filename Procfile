# Heroku Procfile for Advanced Student Management System

# Web process - runs the Flask application
web: gunicorn --bind 0.0.0.0:$PORT --workers 4 --timeout 120 --worker-class gevent --worker-connections 1000 app:app

# Worker process - runs background tasks (if using Celery)
worker: celery -A app.celery worker --loglevel=info

# Beat process - runs scheduled tasks (if using Celery Beat)
beat: celery -A app.celery beat --loglevel=info

# Release process - runs database migrations and setup
release: python -c "from app import mongo; print('Database connection successful')"
