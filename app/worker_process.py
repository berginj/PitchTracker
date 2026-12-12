"""Commands for source and frozen workers; never treat the GUI exe as Python."""

import os
from pathlib import Path
import sys

from app.runtime_paths import resource_root

WORKER_MODULES = {
    "camera_probe": "app.camera_probe_worker",
    "setup_capture": "app.services.capture.setup_worker_main",
    "focus_preview": "app.services.capture.focus_worker",
    "tooling": "app.services.tooling.worker_main",
    "trajectory_fit": "app.trajectory_worker",
    "trajectory_fit_persistent": "app.trajectory_persistent_worker",
    "video_replay": "app.video_replay_worker",
    "detector": "app.detector_worker",
    "pipeline_comparison": "app.pipeline_comparison_worker",
    "health": "app.worker_entrypoint",
}


def source_worker_directory() -> Path | None:
    """Anchor module lookup for source workers that do not use caller-relative files."""
    return None if getattr(sys, "frozen", False) else resource_root()


def source_worker_environment() -> dict[str, str] | None:
    """Locate source modules in the child without changing operator-relative paths."""
    source = source_worker_directory()
    if source is None:
        return None
    environment = dict(os.environ)
    existing = environment.get("PYTHONPATH")
    environment["PYTHONPATH"] = os.pathsep.join((str(source), existing)) if existing else str(source)
    return environment


def worker_command(task: str, *, python_executable: str | None = None) -> list[str]:
    if task not in WORKER_MODULES:
        raise ValueError(f"Unknown worker task: {task}")
    executable = python_executable or sys.executable
    if getattr(sys, "frozen", False) and executable == sys.executable:
        worker = Path(sys.executable).with_name("PitchTrackerWorker.exe")
        if not worker.is_file():
            raise FileNotFoundError(f"Packaged worker missing: {worker}; reinstall the complete application")
        return [str(worker), task]
    command = [executable, "-m", WORKER_MODULES[task]]
    return [*command, "health"] if task == "health" else command
