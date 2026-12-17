"""Exercise the local pipeline or, with --track, MLflow and Google Drive."""

import argparse
import os
import random
import tomllib
from pathlib import Path
from statistics import fmean
from tempfile import mkdtemp

from competition import experiment_name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config", type=Path, default=Path(__file__).with_name("config.toml")
    )
    parser.add_argument("--track", action="store_true")
    args = parser.parse_args()
    config = tomllib.loads(args.config.read_text(encoding="utf-8"))

    name = Path(__file__).resolve().parent.name
    if not args.track:
        run(config, name)
        return

    import hac_core as hac
    import mlflow

    tags = {}
    if commit := os.getenv("HAC_COMMIT"):  # Colab receives a Git archive without .git.
        tags = {"hac.git.commit": commit, "mlflow.source.git.commit": commit}
    if job := os.getenv("SLURM_JOB_ID"):
        tags["slurm.job_id"] = job
    with hac.start_run(experiment_name(), run_name=name, tags=tags) as active_run:
        print(f"run_id={active_run.info.run_id}", flush=True)
        mlflow.log_params(config)
        mae, path = run(config, name)
        mlflow.log_metric("mae", mae)
        hac.save_artifact(path)
    outputs = Path.cwd() / "outputs"
    if job and list(outputs.iterdir()) == [path.parent]:
        (outputs / ".saved").touch()


def run(config, name):
    rng = random.Random(config["seed"])
    train, valid = [[rng.random() for _ in range(config["samples"])] for _ in range(2)]
    prediction = fmean(train)
    mae = fmean(abs(y - prediction) for y in valid)

    outputs = Path.cwd() / "outputs"
    outputs.mkdir(exist_ok=True)
    path = Path(mkdtemp(prefix=f"{name}-", dir=outputs)) / "predictions.csv"
    path.write_text("prediction\n" + f"{prediction}\n" * len(valid), encoding="utf-8")
    print(f"mae={mae:.6f} predictions={path}", flush=True)
    return mae, path


if __name__ == "__main__":
    main()
