#!/bin/bash

# Wait for DB
until pg_isready -h "$POSTGRES_HOST" -p "$POSTGRES_PORT" -U "$POSTGRES_USER"; do
  echo "Waiting for database..."
  sleep 2
done

echo "Database is ready. Running migrations..."
python manage.py makemigrations reports
python manage.py migrate

echo "Seeding initial data..."
python manage.py shell <<EOF
from reports.models import Report
if Report.objects.count() < 10:
    for i in range(1, 11):
        Report.objects.create(title=f"Report {i}", content=f"Content for report {i}")
    print("Database seeded with 10 records.")
else:
    print("Database already contains data.")
EOF

# Determine server mode from environment variable
if [ "$SERVER_MODE" = "asgi" ]; then
    echo "Starting in ASGI mode (Uvicorn)..."
    exec gunicorn core.asgi:application -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000 --workers 4
else
    echo "Starting in WSGI mode (Gunicorn)..."
    exec gunicorn core.wsgi:application --bind 0.0.0.0:8000 --workers 4
fi
