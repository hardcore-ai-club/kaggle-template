"""Download configured Kaggle inputs without replacing existing data."""

import argparse
import os
import tempfile
from pathlib import Path

from competition.datasets import CONFIG, select_data, short_token


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", default="all", help="all or comma-separated data groups")
    args = parser.parse_args()
    sources = select_data(Path(CONFIG).read_text(encoding="utf-8"), args.only)

    for dest, source in sources.items():
        target = Path("data", dest).resolve()
        marker = target / ".hac-source"
        if marker.is_file() and marker.read_text(encoding="utf-8") == source:
            print(f"Reusing data/{dest}")
            continue
        if target.exists() and any(target.iterdir()):
            raise SystemExit(f"Refusing to overwrite data/{dest}. Check the source and version.")
        if not os.getenv("KAGGLE_API_TOKEN"):
            os.environ["KAGGLE_API_TOKEN"] = short_token()
        import kagglehub

        download = kagglehub.competition_download if dest == "raw" else kagglehub.dataset_download
        print(f"Preparing data/{dest}", flush=True)
        target.parent.mkdir(parents=True, exist_ok=True)
        # Publish only complete downloads, including on the shared Slurm volume.
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            staged = Path(tmp) / "download"
            download(source, output_dir=str(staged))
            with (staged / marker.name).open("x", encoding="utf-8") as receipt:
                receipt.write(source)
            if os.name == "nt" and target.exists():
                target.rmdir()
            staged.rename(target)


if __name__ == "__main__":
    main()
