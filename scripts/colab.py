"""Run a committed Python script on a fresh Google Colab runtime."""

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import uuid
from contextlib import contextmanager
from pathlib import Path

from competition import experiment_name
from competition.datasets import CONFIG, select_data, short_token


@contextmanager
def defer_interrupts():
    # The CLI must finish registering a newly allocated VM before stop can find it.
    previous = signal.pthread_sigmask(
        signal.SIG_BLOCK, {signal.SIGHUP, signal.SIGINT, signal.SIGTERM}
    )
    try:
        yield
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)


def credentials():
    import hac_core as hac
    from dotenv import dotenv_values

    settings = hac.configure()  # Validate the tracking URI and the credential source together.
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", settings.remote):
        sys.exit("Invalid HAC_RCLONE_REMOTE")
    values = dotenv_values(Path.home() / ".config/hac-core/.env", interpolate=False)
    env = {
        key: os.getenv(key, values.get(key))
        for key in ("MLFLOW_TRACKING_URI", "CF_ACCESS_CLIENT_ID", "CF_ACCESS_CLIENT_SECRET")
    }
    env.update(
        HAC_USER=settings.user,
        HAC_DRIVE_FOLDER_ID=settings.folder_id,
        HAC_RCLONE_REMOTE=settings.remote,
    )
    for key, value in env.items():
        if not value:
            sys.exit(f"Set {key} before using --hac")
    config = subprocess.check_output(
        ["rclone", "config", "show", settings.remote, "--ask-password=false"],
        text=True,
        stderr=subprocess.DEVNULL,
    )
    if "type = drive" not in config.splitlines() or not re.search(
        r"^token = .+", config, re.MULTILINE
    ):
        sys.exit("Configure a Google Drive OAuth remote in rclone")
    return {"env": env, "rclone": config}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gpu", choices=["T4", "L4", "G4", "A100", "H100"])
    parser.add_argument("--auth", choices=["oauth2", "adc"], default="oauth2")
    parser.add_argument("--hac", action="store_true", help="Forward hac-core and Drive credentials")
    parser.add_argument("--data", help="all or comma-separated Kaggle data groups")
    parser.add_argument("script", type=Path)
    parser.add_argument("args", nargs=argparse.REMAINDER)
    args = parser.parse_args()

    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if args.script.is_absolute() or ".." in args.script.parts or args.script.suffix != ".py":
        parser.error("Expected a relative Python script path")
    subprocess.run(["git", "cat-file", "-e", f"{commit}:{args.script.as_posix()}"], check=True)
    archive = subprocess.check_output(
        ["git", "archive", "--format=tar.gz", "--prefix=project/", commit, "--", ":(exclude)references"]
    )
    payload = credentials() if args.hac else {}
    if args.data is not None:
        config = subprocess.check_output(["git", "show", f"{commit}:{CONFIG}"], encoding="utf-8")
        try:
            select_data(config, args.data)
        except ValueError as error:
            parser.error(str(error))
        payload.update(data=args.data, kaggle_token=short_token())
    payload.update(experiment=experiment_name(), commit=commit)
    name = "hac-" + uuid.uuid4().hex[:12]
    cli = ["colab", "--auth", args.auth]
    ssh = [*cli, "ssh", "-s", name]
    with tempfile.TemporaryDirectory() as tmp:
        key = str(Path(tmp) / "key")
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", key], check=True)
        ssh.extend(["-i", key, "--"])
        print(f"session={name} commit={commit}", flush=True)
        gpu = ["--gpu", args.gpu] if args.gpu else []
        try:
            with defer_interrupts():
                subprocess.run([*cli, "new", "-s", name, *gpu], check=True)
            subprocess.run([*ssh, "tar", "xzf", "-"], input=archive, check=True)
            result = subprocess.run(
                [*ssh, "python3", "project/scripts/colab_run.py", str(args.script), *args.args],
                input=json.dumps(payload).encode(),
                check=False,
            )
        finally:
            with defer_interrupts():
                stop = subprocess.run([*cli, "stop", "-s", name], check=False)
            if stop.returncode:
                print(f"Check colab sessions and stop {name} if still running.", file=sys.stderr)
        return result.returncode or stop.returncode


if __name__ == "__main__":
    if sys.platform == "win32":
        sys.exit("Use Google Colab CLI from WSL or Linux.")
    signal.signal(signal.SIGHUP, signal.default_int_handler)
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    sys.exit(main())
