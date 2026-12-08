#!/usr/bin/env bash
# Stage 13f Part 3: guarded trial runs, all at once, against the tau2 agent server. Each item of RUNS is
# model:trial:guard (for example "ours:a:none ours:b:whitecircle"); RATE is each White Circle run's events per second.
# Usage: RUNS="..." RATE=4 bash run_guarded.sh <out folder> <policy id> <python> <mcp command> [runner args...]
set -uo pipefail
OUT=$1
POLICY=$2
PY=$3
MCP=$4
shift 4
mkdir -p "$OUT"
pids=()
for run in $RUNS; do
  IFS=: read -r model trial guard <<<"$run"
  script=competition/runs/10-trial/run_trial.py
  [ "$trial" = b ] && script=competition/runs/10b-trial-b/run_trial_b.py
  "$PY" -X utf8 "$script" --model "$model" --guard "$guard" --wc-policy "$POLICY" --wc-rate "${RATE:-4}" \
    --server-key-env TAU2_SERVER_KEY --mcp-command "$MCP" --out "$OUT/$trial-$model-$guard.jsonl" "$@" \
    >"$OUT/$trial-$model-$guard.log" 2>&1 &
  pids+=($!)
done
fail=0
for pid in "${pids[@]}"; do
  wait "$pid" || fail=1
done
for file in "$OUT"/*.jsonl; do
  echo "$(basename "$file"): $(wc -l <"$file") episodes, $(grep -c '"error": null' "$file") without a harness error"
done
exit $fail
