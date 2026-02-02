#!/bin/bash

# Exit immediately if a command exits with a non-zero status
set -e

# Add the current directory to PYTHONPATH so python can find 'app'
export PYTHONPATH=$PYTHONPATH:$(pwd)

# --- MODE 1: Web Server (FastAPI) ---
if [ "$1" = "web" ]; then
    echo "🚀 Starting Web Server..."
    
    # 1. Run Database Migrations
    # This ensures the DB table structure is up-to-date before the app starts
    echo "Running Database Migrations..."
    alembic upgrade head
    
    # 2. Start Gunicorn with Uvicorn Workers
    # -w 4: Number of workers (2-4 x Number of CPU cores is recommended)
    # -k uvicorn.workers.UvicornWorker: Use Uvicorn for async performance
    # -b 0.0.0.0:8000: Bind to all interfaces on port 8000
    exec gunicorn main:app \
        --workers 4 \
        --worker-class uvicorn.workers.UvicornWorker \
        --bind 0.0.0.0:8000 \
        --access-logfile - \
        --error-logfile -

# --- MODE 2: Background Worker (Celery) ---
elif [ "$1" = "worker" ]; then
    echo "👷 Starting Celery Worker..."
    
    # Start the worker process
    # -A app.tasks.celery_app: Point to the Celery instance
    # --loglevel=info: Show logs
    exec celery -A app.tasks.celery_app worker --loglevel=info

# --- MODE 3: Help / Fallback ---
else
    echo "❌ Error: Unknown mode '$1'"
    echo "Usage: ./scripts/start.sh [web|worker]"
    exit 1
fi