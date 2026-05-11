# High-Concurrency Async Django Views

This project demonstrates the performance differences between synchronous and asynchronous Django views when handling I/O-bound tasks.

## Components
- **django_app**: A Django application providing various endpoints.
- **db**: A PostgreSQL database.
- **mock_api**: A FastAPI service simulating slow external APIs.

## Setup and Run

### Prerequisites
- Docker and Docker Compose

### Starting the Project

1. **Clone the repository** (if not already there).
2. **Setup environment**:
   ```bash
   cp .env.example .env
   ```
3. **Start the containers**:
   ```bash
   docker-compose up --build
   ```

### Server Modes

The Django application can run in either WSGI or ASGI mode. You can switch between them by changing the `SERVER_MODE` environment variable in your `.env` file or `docker-compose.yml`.

- **WSGI Mode (Default)**:
  `SERVER_MODE=wsgi`
  Command: `gunicorn core.wsgi:application --bind 0.0.0.0:8000 --workers 4`
- **ASGI Mode**:
  `SERVER_MODE=asgi`
  Command: `gunicorn core.asgi:application -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000 --workers 4`

## Endpoints

- `GET /sync/`: Synchronous baseline (Sequential I/O).
- `GET /naive-async/`: Naive async view (Mixed async ORM + blocking requests).
- `GET /true-async/`: True async view (Concurrent async I/O).
- `GET /sync-error/`: Triggers `SynchronousOnlyOperation`.
- `GET /resilient-async/`: Handles partial failures gracefully.

## Benchmarking

Use a load testing tool like `ab` or `wrk` to benchmark the endpoints.

**Example using `ab`**:
```bash
# Sync View
ab -n 100 -c 10 http://localhost:8000/sync/

# True Async View (ASGI)
ab -n 100 -c 10 http://localhost:8000/true-async/
```

Results and analysis are documented in [benchmarking_report.md](benchmarking_report.md).
