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
mkdir -p -- "$base/runs"

run_dir=$(mktemp -d "$base/runs/run.XXXXXXXX")
printf 'Run directory: %s\n' "$run_dir"
job_name="hac-${run_dir##*/}"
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

job=
terminal='^(BOOT_FAIL|CANCELLED|COMPLETED|DEADLINE|FAILED|NODE_FAIL|OUT_OF_MEMORY|PREEMPTED|REVOKED|TIMEOUT)( by [0-9]+)?$'
queue_jobs() {
    timeout "${1:-2}s" squeue --noheader --user "$(id -un)" --name "$job_name" --states=all --format '%T' |
        awk -v terminal="$terminal" '$0 !~ terminal'
}
cancel_job() {
    local active
    local -a target=(--user "$(id -un)" --name "$job_name")
    if [[ "$job" =~ ^[0-9]+$ ]]; then
        target=("$job")
    fi
    for attempt in 1 2; do
        if ! timeout 1.5s scancel "${target[@]}"; then
            printf '::warning::Slurm cancellation request failed for %s\n' "${job:-$job_name}"
        fi
        if active=$(queue_jobs 1) && [[ -z "$active" ]]; then
            return
        fi
        if [[ $attempt == 1 ]]; then sleep 0.5; fi
    done
    printf '::warning::Could not confirm Slurm job %s stopped. Check %s\n' "${job:-$job_name}" "$run_dir"
}
trap cancel_job EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
job=$(sbatch --parsable --job-name="$job_name" --gres=gpu:1 --cpus-per-task=12 --mem=32G \
    --export=NIL --chdir="$repo" --output="$log" \
    "$batch_script" "$HOME" "$experiment" "$HAC_USER" "$PYTHON_SCRIPT" "$ARGS_JSON")
job=${job%%;*}
[[ "$job" =~ ^[0-9]+$ ]]
printf 'Slurm job %s. Log at %s\n' "$job" "$log"

log_offset=0
show_log() {
    local size
    [[ -f "$log" ]] || return 0
    size=$(stat -c %s -- "$log")
    if ((size > log_offset)); then
        dd if="$log" iflag=skip_bytes,count_bytes skip="$log_offset" count="$((size - log_offset))" status=none |
            sed 's/^/[slurm] /'
        log_offset=$size
    fi
}
while :; do
    active=$(queue_jobs)
    show_log
    [[ -n "$active" ]] || break
    sleep 5 &
    wait "$!"
done

status=
for ((attempt = 0; attempt < 30; attempt++)); do
    records=$(timeout 3s sacct -X -n -P -j "$job" -o JobIDRaw,State%40,ExitCode)
    status=$(awk -F'|' -v job="$job" -v terminal="$terminal" '$1 == job && $2 ~ terminal {print $2 "|" $3}' <<< "$records")
    [[ -z "$status" ]] || break
    sleep 2 &
    wait "$!"
done
if [[ -n "$status" ]]; then
    trap - EXIT
fi

show_log
printf '\nSlurm job %s status: %s\n' "$job" "${status:-unavailable}"
[[ "$status" == 'COMPLETED|0:0' ]]

outputs="$repo/outputs"
if [[ ! -L "$outputs" ]] && {
    [[ ! -e "$outputs" ]] ||
    [[ -d "$outputs" && -f "$outputs/.saved" && ! -L "$outputs/.saved" ]] ||
    { [[ -d "$outputs" ]] && first=$(find "$outputs" -mindepth 1 -maxdepth 1 -print -quit) && [[ -z "$first" ]]; }
}; then
    rm -rf -- "$run_dir"
fi
