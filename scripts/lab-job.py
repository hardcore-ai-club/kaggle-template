"""Inspect this repository's Slurm jobs without holding a runner while they run."""

import os
import pwd
import re
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

owner = pwd.getpwuid(os.getuid()).pw_name
repo_id = os.environ["GITHUB_REPOSITORY_ID"]
if not re.fullmatch("[0-9]+", repo_id):
    sys.exit("Invalid repository ID")
runs = Path.home() / ".local/share/hac-lab/runs" / repo_id
prefix = f"hac-{repo_id}-"


def submitted_id(marker):
    if marker.parent.is_symlink() or marker.is_symlink() or not marker.is_file():
        return None
    raw = marker.read_text()
    if not raw:
        return ""
    job = raw.strip().split(";")[0]
    return job if re.fullmatch("[1-9][0-9]*", job) else None


def records(*command):
    output = subprocess.check_output(command, text=True, timeout=15)
    rows = [line.split("|", 2) for line in output.splitlines()]
    counts = Counter(name for _, name, _ in rows)
    for job, name, details in rows:
        if not re.fullmatch(prefix + "[a-zA-Z0-9]{8}", name):
            continue
        folder = runs / ("run." + name[len(prefix) :])
        marker = folder / "job_id"
        expected = submitted_id(marker)
        # sbatch may have been interrupted after Slurm accepted the job.
        if (
            expected == ""
            and command[0] == "squeue"
            and counts[name] == 1
            and re.fullmatch("[1-9][0-9]*", job)
        ):
            marker.write_text(job + "\n")
            expected = job
        if expected == job:
            yield job, name, details


def accounting(ids):
    return records(
        "sacct",
        "-X",
        "-nP",
        "-u",
        owner,
        "-j",
        ",".join(ids),
        "-o",
        "JobIDRaw,JobName%64,State%40,ExitCode,Elapsed",
    )


def cleanup():
    # Only Slurm can confirm that the checkout is no longer in use.
    ids = list(filter(None, map(submitted_id, runs.glob("run.*/job_id"))))
    for start in range(0, len(ids), 200):
        for job, name, details in accounting(ids[start : start + 200]):
            folder = runs / ("run." + name[len(prefix) :])
            if not details.startswith("COMPLETED|0:0|"):
                continue
            repo = folder / "repo"
            out = repo / "outputs"
            saved = out / ".saved"
            if repo.is_symlink() or out.is_symlink():
                continue
            if out.exists() and not (
                (saved.is_file() and not saved.is_symlink())
                or (out.is_dir() and not any(out.iterdir()))
            ):
                continue
            if repo.is_dir():
                shutil.rmtree(repo)
            elif time.time() - folder.stat().st_mtime > 7 * 86400:
                shutil.rmtree(folder)


def main(action, job_id=""):
    if action == "cleanup":
        return cleanup()
    if action not in ("list", "status", "logs", "cancel"):
        sys.exit("Unknown action")
    if action != "list" and not re.fullmatch("[1-9][0-9]*", job_id):
        sys.exit("A numeric Slurm job ID is required")

    active = list(records("squeue", "-h", "-u", owner, "-o", "%i|%j|%T|%M|%R"))
    if action == "list":
        print("JobID|Name|State|Elapsed|Reason/Node")
        for row in active:
            print(*row, sep="|")
        cleanup()
        return

    match = next((row for row in active if row[0] == job_id), None)
    if not match and action != "cancel":
        match = next((row for row in accounting([job_id]) if row[0] == job_id), None)
    if not match:
        sys.exit("No matching job in this repository (cancel requires an active job)")
    job, name, details = match
    print(job, name, details, sep="|", flush=True)
    if action == "cancel":
        subprocess.run(["scancel", "--user", owner, "--name", name, job], check=True)
        print("Cancellation requested. Check status for the final state.")
    elif action == "logs":
        folder = runs / ("run." + name[len(prefix) :])
        log = folder / "slurm.log"
        if folder.is_symlink() or log.is_symlink() or not log.is_file():
            sys.exit("Log unavailable (pending or expired)")
        with log.open("rb") as stream:
            stream.seek(max(0, log.stat().st_size - 65536))
            for line in stream.read().decode(errors="replace").splitlines()[-200:]:
                print("[slurm]", line)


if __name__ == "__main__":
    main(*sys.argv[1:])
