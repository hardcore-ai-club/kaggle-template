"""Reclaim completed checkouts before the next submission for this repository."""

import os
import pwd
import re
import shutil
import subprocess
import time
from pathlib import Path


def cleanup(folder):
    repo = folder / "repo"
    out = repo / "outputs"
    saved = out / ".saved"
    if repo.is_symlink() or out.is_symlink():
        return
    if out.exists() and not (
        (saved.is_file() and not saved.is_symlink())
        or (out.is_dir() and not any(out.iterdir()))
    ):
        return
    if repo.is_dir():
        shutil.rmtree(repo)
    elif time.time() - folder.stat().st_mtime > 7 * 86400:
        shutil.rmtree(folder)


def main():
    repo_id = os.environ["GITHUB_REPOSITORY_ID"]
    if not re.fullmatch("[0-9]+", repo_id):
        raise SystemExit("Invalid repository ID")
    runs = Path.home() / ".local/share/hac-lab/runs" / repo_id
    jobs = {}
    for marker in runs.glob("run.*/job_id"):
        folder = marker.parent
        if folder.is_symlink() or marker.is_symlink() or not marker.is_file():
            continue
        job = marker.read_text().strip().split(";")[0]
        if re.fullmatch("[1-9][0-9]*", job) and re.fullmatch(
            r"run\.[a-zA-Z0-9]{8}", folder.name
        ):
            jobs[job, f"hac-{repo_id}-{folder.suffix[1:]}"] = folder

    ids = [job for job, _ in jobs]
    owner = pwd.getpwuid(os.getuid()).pw_name
    for start in range(0, len(ids), 200):
        output = subprocess.check_output(
            [
                "sacct",
                "-X",
                "-nP",
                "-u",
                owner,
                "-j",
                ",".join(ids[start : start + 200]),
                "-o",
                "JobIDRaw,JobName%64,State%40,ExitCode",
            ],
            text=True,
            timeout=15,
        )
        for line in output.splitlines():
            job, name, state, code = line.split("|")
            if state == "COMPLETED" and code == "0:0" and (job, name) in jobs:
                cleanup(jobs[job, name])


if __name__ == "__main__":
    main()
