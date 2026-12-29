"""Isolated retry check for the logout token revocation workflow.

This runs ONLY stand-in activities against a local Temporal dev server.
No real database call, HTTP API or backend function runs.

Run it from the project root:
    backend/.venv/bin/python -B temporal/check.py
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
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from temporalio import activity
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

from activities import RevocationRequest
from workflows import TASK_QUEUE, LogoutRevocationWorkflow

DEV_SERVER_VERSION = "v1.10.1"


async def main() -> None:
    attempts = {"check_token_revoked": 0, "revoke_token": 0}

    @activity.defn(name="check_token_revoked")
    async def stand_in_check_token_revoked(jti: str) -> bool:
        attempts["check_token_revoked"] += 1
        return False

    @activity.defn(name="revoke_token")
    async def stand_in_revoke_token(request: RevocationRequest) -> bool:
        attempts["revoke_token"] += 1
        if attempts["revoke_token"] == 1:
            raise RuntimeError("simulated transient failure")
        return True

    async with await WorkflowEnvironment.start_local(
        dev_server_download_version=DEV_SERVER_VERSION,
        dev_server_startup_timeout=timedelta(minutes=1),
    ) as env:
        with ThreadPoolExecutor(max_workers=2) as executor:
            worker = Worker(
                env.client,
                task_queue=TASK_QUEUE,
                workflows=[LogoutRevocationWorkflow],
                activities=[stand_in_check_token_revoked, stand_in_revoke_token],
                activity_executor=executor,
            )
            async with worker:
                result = await env.client.execute_workflow(
                    LogoutRevocationWorkflow.run,
                    RevocationRequest(jti="00000000-0000-4000-8000-000000000001"),
                    id="logout-revocation-check",
                    task_queue=TASK_QUEUE,
                )

    assert result == {"already_revoked": False, "revoked": True}, result
    assert attempts["check_token_revoked"] == 1, attempts
    assert attempts["revoke_token"] == 2, attempts
    print("Workflow completed: True")
    print(f"check_token_revoked attempts: {attempts['check_token_revoked']}")
    print(f"revoke_token attempts: {attempts['revoke_token']}")
    print("Status: PASSED")


if __name__ == "__main__":
    asyncio.run(main())
