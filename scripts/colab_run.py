"""Bootstrap the experiment inside the temporary Colab VM."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path


def install_rclone(directory):
    release = "rclone-v1.76.1-linux-amd64"
    archive = directory / "rclone.zip"
    url = f"https://downloads.rclone.org/v1.76.1/{release}.zip"
    subprocess.run(["curl", "-fsSL", "--max-time", "180", "-o", archive, url], check=True)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != (
        "76e009a1d5d9325eeec3f9e0f6140c48f7b06a8cc66cec4d8ce8f1024ffa6c31"
    ):
        sys.exit("rclone checksum mismatch")
    with zipfile.ZipFile(archive) as package:
        binary = directory / "rclone"
        binary.write_bytes(package.read(f"{release}/rclone"))
        binary.chmod(0o700)


def main():
    payload = json.load(sys.stdin)
    os.chdir(Path(__file__).resolve().parents[1])
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "uv"], check=True)
    subprocess.run(["uv", "sync", "--locked"], check=True)
    env = dict(os.environ, HAC_EXPERIMENT=payload["experiment"], HAC_COMMIT=payload["commit"])
    env.pop("KAGGLE_API_TOKEN", None)
    if "data" in payload:
        subprocess.run(
            [".venv/bin/python", "scripts/download_data.py", "--only", payload["data"]],
            env=dict(env, KAGGLE_API_TOKEN=payload.pop("kaggle_token")),
            check=True,
        )
    with tempfile.TemporaryDirectory() as tmp:
        if "rclone" in payload:
            install_rclone(Path(tmp))
            config = Path(tmp) / "rclone.conf"
            config.touch(mode=0o600)
            config.write_text(payload["rclone"], encoding="utf-8")
            env.update(payload["env"], RCLONE_CONFIG=str(config), PATH=tmp + ":" + env["PATH"])
        return subprocess.run(
            [".venv/bin/python", "-u", "--", *sys.argv[1:]], env=env, check=False
        ).returncode


if __name__ == "__main__":
    sys.exit(main())
