"""Explicit opt-in to an independently packaged numerical worker architecture."""

import os
from pathlib import Path

from app.worker_process import source_worker_directory, worker_command


def numerical_command() -> tuple[list[str], Path | None]:
    """Resolve the worker command and source-only module search directory."""
    override = os.environ.get("PITCHTRACKER_NUMERICAL_WORKER")
    if override:
        path = Path(override).resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Numerical worker missing: {path}")
        return [str(path)], None
    return worker_command("trajectory_fit_persistent"), source_worker_directory()
