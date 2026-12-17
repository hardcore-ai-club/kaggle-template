#!/bin/bash
set -euo pipefail
umask 077

experiment="${GITHUB_REPOSITORY##*/}"
[[ "$COMMIT_SHA" =~ ^[0-9a-fA-F]{40}$ && "$experiment" =~ ^[a-zA-Z0-9_.-]+$ &&
    "$experiment" != . && "$experiment" != .. ]]
[[ $(git rev-parse HEAD) == "${COMMIT_SHA,,}" ]]
batch_script="$(realpath -- "$(dirname -- "$0")/lab-run.sh")"
bash "$batch_script" --validate "$PYTHON_SCRIPT" "$ARGS_JSON"
base="$HOME/.local/share/hac-lab"
[[ "$GITHUB_REPOSITORY_ID" =~ ^[0-9]+$ ]]
runs="$base/runs/$GITHUB_REPOSITORY_ID"
mkdir -p -- "$runs"
python3 "$(dirname "$batch_script")/lab-job.py" cleanup || echo "::warning::Skipped cleanup"

run_dir=$(mktemp -d "$runs/run.XXXXXXXX")
printf 'Run directory: %s\n' "$run_dir"
job_name="hac-$GITHUB_REPOSITORY_ID-${run_dir##*.}"
repo="$run_dir/repo"
log="$run_dir/slurm.log"
git clone -q --no-local -- . "$repo"
git -C "$repo" checkout -q --detach "$COMMIT_SHA"

# Never accept a completion marker from the checkout.
[[ ! -e "$repo/outputs/.saved" && ! -L "$repo/outputs/.saved" ]]
[[ ! -L "$repo/data" ]]
mkdir -p -- "$repo/data"
for kind in raw external processed features; do
    target="$base/data/$experiment/$kind"
    mkdir -p -- "$target"
    ln -sT -- "$target" "$repo/data/$kind"
done

sbatch --parsable --job-name="$job_name" --qos=background --gres=gpu:1 \
    --cpus-per-task=12 --mem=32G --export=NIL --chdir="$repo" --output="$log" \
    "$batch_script" "$HOME" "$experiment" "$HAC_USER" "$PYTHON_SCRIPT" "$ARGS_JSON" > "$run_dir/job_id"
job=$(cut -d';' -f1 "$run_dir/job_id")
[[ "$job" =~ ^[0-9]+$ ]]
printf 'Submitted Slurm job %s (%s)\n' "$job" "$job_name" | tee -a "${GITHUB_STEP_SUMMARY:-/dev/null}"
