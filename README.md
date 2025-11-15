# Quantum Widgets Processing Service

## How to Run

1. Install Docker and Docker Compose v2.
2. From the project root, run:
   ```bash
   docker compose up --build
   ```
3. The following services start simultaneously:
   - `api_srv` on `http://localhost:8000`
   - `worker_srv` Celery worker
   - `redis_srv` on `localhost:6379`
   - `postgres_srv` on `localhost:5432`

Environment variables (`POSTGRES_URL`, `REDIS_URL`) are defined inside `docker-compose.yml`. Adjust them there or export overrides before running Compose.

Stop the stack with `Ctrl+C`. Remove containers and volumes with `docker compose down -v` if needed.

## API Summary

- `POST /widgets`
  - required header `X-User-ID`
  - optional header `X-Priority-Request: true|false`
  - body contains `name` and `complexity_score`
  - returns `202` with `{ "widget_id": <id>, "status": "pending" }`
  - validation errors or missing headers return `400`
  - rate-limit violations return `429`

Rate limiting is user-specific:
- Regular requests: 5 per minute.
- Priority requests: bypass regular limit but only 2 per hour.

Priority requests must include `X-Priority-Request: true`. All counting is stored in Redis with simple TTL-based keys.

## Processing Rules

Once a widget is accepted:
1. Celery randomly sleeps 5–15 seconds to mimic heavy work.
2. Outcome logic:
   - Any name containing a 3+ character palindrome (case- and punctuation-insensitive) always succeeds.
   - If no palindrome exists and the complexity score is prime, there is a 15% chance of failure.
   - Otherwise the widget succeeds 80% of the time.
3. The worker updates the widget’s status in PostgreSQL to `success` or `failed`.

Celery retries transient failures up to three times with backoff. Database sessions are wrapped in a context manager so commits/rollbacks are handled automatically.