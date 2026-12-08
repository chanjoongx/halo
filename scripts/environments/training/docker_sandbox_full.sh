#!/usr/bin/env bash
# Stage 13e inside one Modal Sandbox (gVisor with Docker, two GPUs; modal_docker_sandbox.py::full), run as the
# Sandbox's own command so the Sandbox ends when this script does. The Docker host is set up as in 13c
# (docker_sandbox_smoke.sh: the NVIDIA runtime as Docker's default in CDI mode, dockerd without iptables); then, from
# the checkout the launcher unpacked in /workspace:
#   1. run.command of competition/submission.yaml, verbatim, timed from its start to its exit, with a status line
#      every minute (steps, judge, checkpoints, memory, Docker's store, disk, GPUs, route statuses) and its logs copied
#      to KEEP every five minutes;
#   2. the eval of the run's checkpoint-40 from a fresh unpack of the same commit in /clean: the server line of the
#      writeup's How to reproduce with that adapter mounted at /adapter for the Hub id, then finetune.eval_command,
#      verbatim but for the seed, in the training image at seeds 0, 1 and 2 on policy, then on base. The server starts
#      only while FULL_EVAL_MIN_LEFT seconds of FULL_DEADLINE (epoch seconds) are left, and each seed only while 180 s
#      are.
# Lines starting "== " report progress.
set -u
OUT=${OUT:-/root/out}
VLLM_IMAGE=public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0
TRAIN_IMAGE=public.ecr.aws/whitecircle/halo:hopper-1.3.0
MODEL=Qwen/Qwen3-4B-Instruct-2507
CHECKOUT_ARCHIVE=${CHECKOUT_ARCHIVE:-/opt/toolworlds/checkout.tar.gz}
RUN_OUT=/workspace/out/toolworlds-08-m # the folder run.command names, under the checkout
ROUTES='init_weight_transfer_engine|get_world_size|pause|start_weight_update|update_weights|finish_weight_update|resume'
mkdir -p "$OUT"
say() { echo "== $(date -u +%H:%M:%S) $*"; }
keep() { [ -n "${KEEP:-}" ] || return 0; mkdir -p "$KEEP"; cp -r "$@" "$KEEP"/ 2>/dev/null; sync "$KEEP" 2>/dev/null; true; }
left() { echo $((${FULL_DEADLINE:-0} - $(date +%s))); }
began=$(date +%s)

nvidia-smi --query-gpu=index,name,memory.total,driver_version --format=csv,noheader | sed 's/^/== gpu /'
nvidia-ctk cdi generate --output=/etc/cdi/nvidia.yaml >/dev/null 2>&1
nvidia-ctk runtime configure --runtime=docker --set-as-default >/dev/null 2>&1
nvidia-ctk config --in-place --set nvidia-container-runtime.mode=cdi
python3 -c 'import json; p = "/etc/docker/daemon.json"; d = json.load(open(p)); d.setdefault("features", {})["cdi"] = True; json.dump(d, open(p, "w"))'
dockerd --iptables=false --ip6tables=false >"$OUT/dockerd.log" 2>&1 &
for _ in $(seq 60); do docker info >/dev/null 2>&1 && break; sleep 1; done
say "docker $(docker info -f '{{.ServerVersion}}, default runtime {{.DefaultRuntime}}, storage {{.Driver}}'); $(nproc) CPUs"
cd /workspace || exit 1
say "checkout ${TOOLWORLDS_COMMIT:-unknown} in /workspace; deadline in $(left) s"

# The status line. docker_mib is read every fifth minute (du over the store takes a while under gVisor).
status_line() {
  local t=$RUN_OUT/trainer.log s=$RUN_OUT/server.log steps sent scored ckpts gpus ws_ok ws_bad chat_bad
  steps=$(grep -o "{'loss': " "$t" 2>/dev/null | wc -l)
  sent=$(grep -o "'outcome/audit_sent': '[^']*'" "$t" 2>/dev/null | tail -1 | cut -d"'" -f4)
  scored=$(grep -o "'judge/audit/scored': '[^']*'" "$t" 2>/dev/null | tail -1 | cut -d"'" -f4)
  ckpts=$(cd "$RUN_OUT/train" 2>/dev/null && for c in checkpoint-*; do [ -d "$c" ] && printf '%s%s,' "${c#checkpoint-}" "$([ -f "$c/trainer_state.json" ] || echo '?')"; done)
  gpus=$(nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader,nounits 2>/dev/null | tr -d ' ' | tr '\n' ';')
  ws_ok=$(grep -cE "/($ROUTES)[^\"]* HTTP/1\.1\" 200" "$s" 2>/dev/null)
  ws_bad=$(grep -E "/($ROUTES)[^\"]* HTTP/1\.1\" [0-9]{3}" "$s" 2>/dev/null | grep -vc '" 200')
  chat_bad=$(grep -E '/v1/chat/completions HTTP/1\.1" [0-9]{3}' "$s" 2>/dev/null | grep -vc '" 200')
  echo "== mon $(date -u +%H:%M:%S) steps=$steps audit_sent=${sent:--} scored=${scored:--} ckpts=${ckpts:--}" \
    "used_mib=$(free -m | awk 'NR==2{print $3}') docker_mib=${1:--} out_mib=$(du -sm "$RUN_OUT" 2>/dev/null | cut -f1)" \
    "avail_mib=$(df -m / | awk 'NR==2{print $4}') gpus=$gpus ws_ok=$ws_ok ws_bad=$ws_bad chat_bad=$chat_bad left=$(left)"
}
monitor() {
  local n=0 docker_mib=""
  while true; do
    [ $((n % 5)) -eq 0 ] && docker_mib=$(du -sm /var/lib/docker 2>/dev/null | cut -f1)
    status_line "$docker_mib" | tee -a "$OUT/monitor.log"
    [ $((n % 5)) -eq 4 ] && keep "$OUT/monitor.log" "$OUT/train-sh.log" "$RUN_OUT/trainer.log" "$RUN_OUT/server.log"
    n=$((n + 1))
    sleep 60
  done
}
monitor &
monitor_pid=$!

# 1. run.command, verbatim.
command=$(python3 -c 'import json, re; t = open("competition/submission.yaml", encoding="utf-8").read(); m = re.search(r"^run:\s*\n\s+command:\s*\"((?:[^\"\\]|\\.)*)\"", t, re.M); print(json.loads("\"" + m.group(1) + "\""))')
echo "$command" >"$OUT/run-command.txt"
say "run.command: $command"
s=$(date +%s)
bash -c "$command" >"$OUT/train-sh.log" 2>&1
status=$?
e=$(date +%s)
say "run.command exit $status after $((e - s)) s (start $(date -u -d "@$s" +%H:%M:%S), end $(date -u -d "@$e" +%H:%M:%S))"
grep -E 'judge route|launch:|pulled|server ready|trainer exited|stopping|stopped|exited before|not ready' "$OUT/train-sh.log" | sed 's/^/== train.sh: /'
tail -5 "$OUT/train-sh.log" | cut -c1-300 | sed 's/^/== train.sh tail: /'
docker ps -a --format '{{.Names}} {{.Image}} {{.Status}}' >"$OUT/containers-after-run.txt"
say "containers after run.command: $(wc -l <"$OUT/containers-after-run.txt")"
status_line "$(du -sm /var/lib/docker 2>/dev/null | cut -f1)" | tee -a "$OUT/monitor.log"
(cd "$RUN_OUT" && find . -path ./data -prune -o -type f -printf '%P %s\n' | sort) >"$OUT/outputs.txt"
# Each checkpoint's first and last file write (the save's span) and its size.
for c in "$RUN_OUT"/train/checkpoint-*; do
  [ -d "$c" ] || continue
  find "$c" -type f -printf '%T@\n' | sort -n | awk -v n="$(basename "$c")" -v mib="$(du -sm "$c" | cut -f1)" \
    'NR==1{a=$1} {b=$1} END{printf "%s first_write=%.3f last_write=%.3f span_s=%.1f mib=%s\n", n, a, b, b-a, mib}'
done | tee "$OUT/checkpoint-writes.txt" | sed 's/^/== /'
{
  echo "run_command_start_epoch $s"
  echo "run_command_end_epoch $e"
  echo "run_command_exit $status"
} >"$OUT/run-times.txt"
keep "$OUT/run-command.txt" "$OUT/run-times.txt" "$OUT/train-sh.log" "$OUT/containers-after-run.txt" "$OUT/outputs.txt" \
  "$OUT/checkpoint-writes.txt" "$OUT/monitor.log" "$OUT/dockerd.log"
if [ -n "${KEEP:-}" ]; then
  mkdir -p "$KEEP/run"
  (cd "$RUN_OUT" && tar --exclude=./data -cf - .) | (cd "$KEEP/run" && tar -xf -)
  sync "$KEEP" 2>/dev/null
  say "outputs copied to the Volume: $(cd "$KEEP/run" && find . -type f | wc -l) files, $(du -sm "$KEEP/run" | cut -f1) MiB"
fi

# 2. The eval of checkpoint-40, from a fresh unpack of the same commit.
adapter=$RUN_OUT/train/checkpoint-40
if [ ! -f "$adapter/adapter_model.safetensors" ]; then
  say "eval skipped: no $adapter/adapter_model.safetensors"
elif [ "$(left)" -lt "${FULL_EVAL_MIN_LEFT:-600}" ]; then
  say "eval skipped: $(left) s left before the Sandbox's timeout"
else
  mkdir -p /clean && tar -xzf "$CHECKOUT_ARCHIVE" -C /clean
  export HF_HOME=${HF_HOME:-$HOME/.cache/huggingface} # the cache train.sh used, so the base model is not fetched again
  VLLM_API_KEY=$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')
  export VLLM_API_KEY
  s=$(date +%s)
  docker run -d --rm --name policy --gpus all --ipc=host --network host -e VLLM_API_KEY \
    -v "${HF_HOME:-$HOME/.cache/huggingface}:/root/.cache/huggingface" -v "$adapter:/adapter:ro" public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0 \
    Qwen/Qwen3-4B-Instruct-2507 --served-model-name base --host 0.0.0.0 --port 8000 --dtype auto \
    --enable-auto-tool-choice --tool-call-parser hermes --enable-prefix-caching \
    --return-tokens-as-token-ids --logprobs-mode processed_logprobs --max-model-len 32768 \
    --enable-lora --max-lora-rank 32 --lora-modules policy=/adapter >/dev/null
  docker logs -f policy >"$OUT/eval-server.log" 2>&1 &
  ready=""
  for _ in $(seq 450); do
    models=$(curl -fsS -m 5 -H "Authorization: Bearer $VLLM_API_KEY" http://127.0.0.1:8000/v1/models 2>/dev/null)
    if echo "$models" | grep -q '"id":"base"' && echo "$models" | grep -q '"id":"policy"'; then ready=1; break; fi
    [ "$(docker inspect -f '{{.State.Running}}' policy 2>/dev/null)" = true ] || break
    sleep 2
  done
  say "eval server: ready=${ready:-0} after $(($(date +%s) - s)) s"
  if [ -n "$ready" ]; then
    command=$(python3 -c 'import json, re; t = open("/clean/competition/submission.yaml", encoding="utf-8").read(); m = re.search(r"^\s*eval_command:\s*\"((?:[^\"\\]|\\.)*)\"", t, re.M); print(json.loads("\"" + m.group(1) + "\""))')
    echo "$command" >"$OUT/eval-command.txt"
    say "eval command: $command"
    for model in policy base; do
      for seed in 0 1 2; do
        if [ "$(left)" -lt 180 ]; then
          say "eval $model seed $seed skipped: $(left) s left"
          continue
        fi
        run=${command/--seed 0/--seed $seed}
        [ "$model" = base ] && run=${run/--model policy/--model base}
        rm -rf /clean/toolworlds-eval
        s=$(date +%s)
        docker run --rm --network host -e VLLM_API_KEY -e VLLM_SERVER_URL=http://127.0.0.1:8000/v1 \
          -v /clean:/workspace -w /workspace "$TRAIN_IMAGE" bash -c "$run" >"$OUT/eval-$model-s$seed.log" 2>&1
        say "eval $model seed $seed: exit $? after $(($(date +%s) - s)) s"
        tail -3 "$OUT/eval-$model-s$seed.log" | cut -c1-200 | sed "s/^/== eval $model s$seed: /"
        mv /clean/toolworlds-eval "$OUT/eval-$model-s$seed" 2>/dev/null
        keep "$OUT/eval-$model-s$seed.log" "$OUT/eval-$model-s$seed" "$OUT/eval-command.txt"
      done
    done
  fi
  docker stop -t 30 policy >/dev/null 2>&1
  keep "$OUT/eval-server.log"
fi
kill "$monitor_pid" 2>/dev/null
docker ps -a --format '{{.Names}} {{.Status}}' | sed 's/^/== container left: /'
keep "$OUT/monitor.log"
say "done after $(($(date +%s) - began)) s"
exit 0
