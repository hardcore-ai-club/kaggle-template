"""Shared code for this competition."""

import os
import subprocess
from pathlib import Path


def experiment_name() -> str:
    """Use the repository name even when the local checkout was renamed."""
    if name := os.getenv("HAC_EXPERIMENT"):
        return name
    origin = subprocess.run(
        ["git", "remote", "get-url", "origin"], capture_output=True, text=True, check=False
    ).stdout.strip()
    return Path(origin.rstrip("/")).name.removesuffix(".git") or Path.cwd().name
