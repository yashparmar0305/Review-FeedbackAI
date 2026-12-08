"""Run ReviewIQ's API and Celery worker in one small Render web service."""

import os
import signal
import subprocess
import sys
import time


worker = subprocess.Popen(
    [
        sys.executable,
        "-m",
        "celery",
        "-A",
        "workers.celery_app:celery_app",
        "worker",
        "--loglevel=info",
        "--pool=solo",
    ],
    cwd="/app",
)
api = subprocess.Popen(
    [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        "0.0.0.0",
        "--port",
        os.getenv("PORT", "10000"),
    ],
    cwd="/app",
)


def stop_children(*_args):
    for process in (api, worker):
        if process.poll() is None:
            process.terminate()
    for process in (api, worker):
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()


signal.signal(signal.SIGTERM, stop_children)
signal.signal(signal.SIGINT, stop_children)

try:
    while True:
        for name, process in (("API", api), ("Celery worker", worker)):
            exit_code = process.poll()
            if exit_code is not None:
                stop_children()
                raise SystemExit(f"{name} exited unexpectedly with status {exit_code}")
        time.sleep(2)
finally:
    stop_children()
