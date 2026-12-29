"""Local Temporal dev server with the Web UI for Shoplytics.

Development only: workflow history stays in memory and is lost on stop.
Run it from the project root:
    backend/.venv/bin/python temporal/server.py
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
import signal
from datetime import timedelta

from temporalio.testing import WorkflowEnvironment

DEV_SERVER_VERSION = "v1.10.1"


async def main() -> None:
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)

    env = await WorkflowEnvironment.start_local(
        dev_server_download_version=DEV_SERVER_VERSION,
        dev_server_startup_timeout=timedelta(minutes=1),
        port=7233,
        ui=True,
        ui_port=8233,
    )
    try:
        print("Temporal dev server is running. Development only: history stays in memory.")
        print("Web UI: http://localhost:8233")
        print("Press Ctrl+C to stop.")
        await stop.wait()
    finally:
        await env.shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
