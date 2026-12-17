#!/bin/bash
set -euo pipefail

if [[ "${1:-}" != --validate ]]; then
    export HOME="$1" HAC_EXPERIMENT="$2" HAC_USER="$3"
    shift 3
    export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
    export UV_CACHE_DIR="$HOME/.cache/hac-lab/uv" HF_HOME="$HOME/.cache/hac-lab/huggingface"
    export PYTHONUNBUFFERED=1
fi

exec python3 - "$@" <<'PY'
import json
import os
from pathlib import Path
import sys

validate_only = sys.argv[1] == "--validate"
script_arg, args_json = sys.argv[2:] if validate_only else sys.argv[1:]
script = Path(script_arg)
root = Path.cwd()
if script.is_absolute() or script.suffix != ".py" or not script.resolve().is_relative_to(root) or not script.is_file():
    sys.exit("Expected a Python script within the checkout")

try:
    args = json.loads(args_json)
except json.JSONDecodeError:
    sys.exit("Expected a JSON array of strings")
if not isinstance(args, list) or any(not isinstance(arg, str) or "\0" in arg for arg in args):
    sys.exit("Expected a JSON array of strings without NUL bytes")

if not validate_only:
    os.execvp("uv", ["uv", "run", "--locked", "python", "--", str(script), *args])
PY
