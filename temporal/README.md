# Temporal durable workflows for Shoplytics

## What Temporal does

When a step fails, Temporal retries it. When the process crashes, the workflow resumes from the last saved step instead of starting over. Temporal calls this durable execution, and it is open source (MIT).

## The process

**Logout token revocation** (`POST /api/v1/auth/logout`).

The existing code lives in `backend/app/services/auth_service.py` (`revoke_token`, called by `backend/app/api/endpoints/auth.py`) and in `backend/app/core/dependencies.py` (`_is_revoked`, used by `get_current_user`). A logged-out token stops working only when its `jti` is in `revoked_tokens`.

## Planned activities

Only the token id (`jti`) and the token expiry (`expires_at`, both public JWT claims) travel through the workflow. The token, password hash and secret key never do.

1. `check_token_revoked` — wraps `app.core.dependencies._is_revoked`. It checks whether the `jti` is already in `revoked_tokens`. Retryable failures: database connection drops, transient SQL errors. Retry policy: `RetryPolicy(maximum_attempts=5)`.
2. `revoke_token` — wraps `app.services.auth_service.revoke_token`. It inserts the `jti` into `revoked_tokens`, so logout takes effect immediately. Retryable failures: database connection drops, lock or deadlock timeouts, transient commit failures. Retry policy: `RetryPolicy(maximum_attempts=5)`. The `jti` is the primary key, so a retry cannot insert a duplicate row. The workflow id `logout-revocation-<jti>` is the idempotency key of the workflow itself.

If step 1 finds the `jti` already revoked, the workflow skips step 2 and returns `already_revoked: true`.

## Files

- `temporal/activities.py` — `@activity.defn` wrappers that import the backend functions inside the activity body. It also defines the `RevocationRequest` dataclass.
- `temporal/workflows.py` — `LogoutRevocationWorkflow`, a `@workflow.defn` class. Its `@workflow.run` method calls `workflow.execute_activity` for each step with a 30 second start-to-close timeout and a retry policy of 5 attempts. Keep this file deterministic: no network, file, database or LLM calls here. Those belong in activities.
- `temporal/worker.py` — connects a `Client` with `ClientConfig.load_client_connect_config()`, creates a `Worker` on the `shoplytics-auth` task queue with a `ThreadPoolExecutor` for activities, and runs it.
- `temporal/starter.py` — connects a `Client` and starts the workflow for one `jti`.
- `temporal/server.py` — starts the local Temporal dev server on port 7233 with the Web UI on port 8233 and keeps running until Ctrl+C or SIGTERM. Development only: history stays in memory.
- `temporal/check.py` — isolated retry test. It uses only stand-in activities with the real activity names, starts a local Temporal dev server, runs the real workflow, and asserts completion with exactly two attempts of the retried step.

## Developer commands

Prerequisites: the backend environment from the project README, plus the SDK. The backend manifest `backend/requirements.txt` lists `temporalio==1.37.0; python_version >= "3.11"`.

Install the SDK into the backend virtual environment (from the project root):

```bash
cd backend
.venv/bin/pip install --only-binary=:all: temporalio==1.37.0
cd ..
```

Or install the full manifest from `backend/`: `.venv/bin/pip install -r requirements.txt`.

Run the retry check first. It is the only command that is safe without a database:

```bash
backend/.venv/bin/python -B temporal/check.py
```

Later, with the app dependencies and PostgreSQL available, run three terminals from the project root:

```bash
# Terminal 1: local Temporal dev server and Web UI (Ctrl+C to stop)
backend/.venv/bin/python temporal/server.py

# Terminal 2: worker that runs the activities
backend/.venv/bin/python temporal/worker.py

# Terminal 3: start one workflow
backend/.venv/bin/python temporal/starter.py <jti> [expires_at_iso|epoch_seconds]
```

Open the Temporal Web UI at http://localhost:8233 to inspect the workflow history.

### Real starter effects and idempotency

`starter.py` runs the real activities: it writes the `jti` into the `revoked_tokens` table of the configured `DATABASE_URL`, so a real session stops working. Do not run it against production data. Running the starter again with the same `jti` reuses the workflow id `logout-revocation-<jti>`; the database row has the `jti` as primary key, so the second run returns `already_revoked: true` and changes nothing.

## Status of the application code

The Shoplytics application code is unchanged. The FastAPI endpoint still calls `auth_service.revoke_token` synchronously; nothing runs this workflow until you wire it in. The Temporal integration lives only in this folder, plus the SDK line in `backend/requirements.txt`.

## Learn more

Learn to write your own workflow with Temporal's Python tutorials: https://learn.temporal.io/getting_started/python/
