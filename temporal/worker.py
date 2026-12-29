"""Temporal worker for the Shoplytics logout token revocation workflow.

Run it from the project root after temporal/server.py:
    backend/.venv/bin/python temporal/worker.py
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

from temporalio.client import Client
from temporalio.envconfig import ClientConfig
from temporalio.worker import Worker

import activities
from workflows import TASK_QUEUE, LogoutRevocationWorkflow

ACTIVITY_WORKERS = 4


async def main() -> None:
    config = ClientConfig.load_client_connect_config()
    config.setdefault("target_host", "localhost:7233")
    client = await Client.connect(**config)
    print(f"Worker started on task queue {TASK_QUEUE!r}.")
    with ThreadPoolExecutor(max_workers=ACTIVITY_WORKERS) as executor:
        worker = Worker(
            client,
            task_queue=TASK_QUEUE,
            workflows=[LogoutRevocationWorkflow],
            activities=[activities.check_token_revoked, activities.revoke_token],
            activity_executor=executor,
        )
        await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
