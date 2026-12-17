"""Select reproducible Kaggle inputs and obtain a temporary OAuth token."""

import re
import subprocess
import tomllib

CONFIG = "configs/datasets.toml"


def select_data(config, only):
    sources = tomllib.loads(config)
    selected = {}
    for dest, source in sources.items():
        if dest == "raw":
            pattern = r"[\w-]+"
        elif re.fullmatch(r"(external|processed|features)/[\w-]+", dest):
            pattern = r"[\w-]+/[\w-]+/versions/[1-9][0-9]*"
        else:
            raise ValueError(f"Invalid destination in {CONFIG}: {dest}")
        if not isinstance(source, str) or not re.fullmatch(pattern, source):
            raise ValueError(f"Invalid Kaggle source for {dest} in {CONFIG}")
        if only == "all" or dest.split("/")[0] in only.split(","):
            selected[dest] = source
    if only != "all" and set(only.split(",")) - {d.split("/")[0] for d in selected}:
        raise ValueError(f"Unknown or unconfigured data group in {CONFIG}")
    if not selected:
        raise ValueError(f"No datasets configured in {CONFIG}")
    return selected


def short_token():
    result = subprocess.run(
        ["kaggle", "auth", "print-access-token", "--expiration", "6h"],
        check=False,
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
    )
    token = result.stdout.strip()
    if result.returncode or len(token.split()) != 1:
        raise SystemExit("Could not issue a short-lived Kaggle OAuth token")
    return token
