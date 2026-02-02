# Use an official Python runtime as a parent image
FROM python:3.10-slim

# Set environment variables
# PYTHONDONTWRITEBYTECODE: Prevents Python from writing pyc files to disc
# PYTHONUNBUFFERED: Ensures logs are flushed immediately to the stream
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Set work directory
WORKDIR /app

# Install system dependencies
# libpq-dev: Required for psycopg2 (Postgres driver)
# gcc: Required to compile some Python packages
# curl: Useful for healthchecks
RUN apt-get update && apt-get install -y \
    libpq-dev \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire project
COPY . .

# Ensure the entrypoint script is executable
RUN chmod +x scripts/start.sh

# Create necessary directories for persistence
RUN mkdir -p logs uploads

# Expose the port the app runs on
EXPOSE 8000

# The entrypoint is handled by the start script (web vs worker)
CMD ["./scripts/start.sh"]