"""Start one logout token revocation workflow.

Usage:
    backend/.venv/bin/python temporal/starter.py <jti> [expires_at_iso|epoch_seconds]

This starter runs REAL revocation code against the real database once the
worker is running. It does not call the HTTP API. Supply the jti and expiry
from the token payload; never pass the token itself.
"""

import os
import sys


def _relaunch_in_project_venv() -> None:
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    venv_dir = os.path.join(project_root, "backend", ".venv")
    if os.path.realpath(sys.prefix) == os.path.realpath(venv_dir):
        return
    venv_python = os.path.join(venv_dir, "bin", "python")
    if os.path.exists(venv_python):
        os.execv(venv_python, [venv_python, "-B", __file__, *sys.argv[1:]])


try:
    import temporalio  # noqa: F401
except ImportError:
    _relaunch_in_project_venv()
    raise

import asyncio
from datetime import datetime, timezone

from temporalio.client import Client
from temporalio.common import WorkflowIDReusePolicy
from temporalio.envconfig import ClientConfig

from activities import RevocationRequest
from workflows import TASK_QUEUE, LogoutRevocationWorkflow


def parse_expires_at(value: str) -> str:
    """Accept ISO-8601 or the Unix epoch seconds from the JWT exp claim."""
    if value.isdigit():
        parsed = datetime.fromtimestamp(int(value), tz=timezone.utc)
    else:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.isoformat()


async def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit(
            "Usage: backend/.venv/bin/python temporal/starter.py <jti> [expires_at_iso|epoch_seconds]"
        )
    request = RevocationRequest(
        jti=sys.argv[1],
        expires_at=parse_expires_at(sys.argv[2]) if len(sys.argv) > 2 else None,
    )
    config = ClientConfig.load_client_connect_config()
    config.setdefault("target_host", "localhost:7233")
    client = await Client.connect(**config)
    result = await client.execute_workflow(
        LogoutRevocationWorkflow.run,
        request,
        id=f"logout-revocation-{request.jti}",
        task_queue=TASK_QUEUE,
        id_reuse_policy=WorkflowIDReusePolicy.ALLOW_DUPLICATE,
    )
    print(f"Logout revocation finished for jti {request.jti}: {result}")


if __name__ == "__main__":
    asyncio.run(main())
