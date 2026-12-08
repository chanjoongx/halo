#!/usr/bin/env bash
# Stage 13c, Parts 3 and 4, inside one Modal Sandbox (gVisor with Docker, two GPUs; modal_docker_sandbox.py::smoke).
# Docker's NVIDIA runtime is made the default and switched to CDI mode, the one way a container reached the GPU under
# gVisor (Part 2), and dockerd runs without iptables, which gVisor refuses; then, from the checkout in /workspace:
#   1. bash competition/train.sh <out>/smoke --max_steps=2 --save_steps=1, unchanged, in its Docker mode;
#   2. 13b's server command (vllm serve after the image) on the real image with a GPU, to see how it fails;
#   3. the eval server with the documented launch line (the base model as base, the adapter by its Hub id as policy),
#      with --network host for -p 8000:8000 (Docker's bridge does not work here) and HF_TOKEN while the repo is private,
#      then finetune.eval_command from competition/submission.yaml, verbatim, in the training image: on policy, then
#      with --model base, seed 0, each timed with grading.
# Step 3 starts only while at least SMOKE_PART4_MIN_LEFT seconds of SMOKE_DEADLINE (epoch seconds) are left. Outputs go
# to OUT and are copied to KEEP after each step; lines starting "== " report progress.
set -u
OUT=${OUT:-/root/out}
VLLM_IMAGE=public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0
TRAIN_IMAGE=public.ecr.aws/whitecircle/halo:hopper-1.3.0
MODEL=Qwen/Qwen3-4B-Instruct-2507
ADAPTER_ID=chanjoongx/toolworlds-qwen3-4b-lora
mkdir -p "$OUT"
say() { echo "== $(date -u +%H:%M:%S) $*"; }
keep() { [ -n "${KEEP:-}" ] && mkdir -p "$KEEP" && cp -r "$@" "$KEEP"/ 2>/dev/null && sync "$KEEP" 2>/dev/null; true; }
began=$(date +%s)

nvidia-smi --query-gpu=index,name,memory.total,driver_version --format=csv,noheader | sed 's/^/== gpu /'
nvidia-ctk cdi generate --output=/etc/cdi/nvidia.yaml >/dev/null 2>&1
nvidia-ctk runtime configure --runtime=docker --set-as-default >/dev/null 2>&1
nvidia-ctk config --in-place --set nvidia-container-runtime.mode=cdi
python3 -c 'import json; p = "/etc/docker/daemon.json"; d = json.load(open(p)); d.setdefault("features", {})["cdi"] = True; json.dump(d, open(p, "w"))'
dockerd --iptables=false --ip6tables=false >"$OUT/dockerd.log" 2>&1 &
for _ in $(seq 60); do docker info >/dev/null 2>&1 && break; sleep 1; done
say "docker $(docker info -f '{{.ServerVersion}}, default runtime {{.DefaultRuntime}}, storage {{.Driver}}')"
(while true; do echo "== sample $(date -u +%H:%M:%S) $(free -m | awk 'NR==2{print "used_mib=" $3}') docker_mib=$(du -sm /var/lib/docker 2>/dev/null | cut -f1)"; sleep 60; done) &
sampler=$!

mkdir -p /workspace && tar -xzf /opt/toolworlds/checkout.tar.gz -C /workspace && cd /workspace || exit 1
say "checkout ${TOOLWORLDS_COMMIT:-unknown} in /workspace"
export HF_HOME=/root/hf
mkdir -p "$HF_HOME"

# 1. Part 3: the training command in its Docker mode.
s=$(date +%s)
bash competition/train.sh "$OUT/smoke" --max_steps=2 --save_steps=1 >"$OUT/train-sh.log" 2>&1
status=$?
say "train.sh exit $status after $(($(date +%s) - s)) s"
grep -E 'pulled|server ready|trainer exited|stopping|stopped|judge route' "$OUT/train-sh.log" | sed 's/^/== train.sh: /'
docker ps -a --format '{{.Names}} {{.Image}} {{.Status}}' >"$OUT/containers-after-train.txt"
say "containers after train.sh: $(wc -l <"$OUT/containers-after-train.txt")"
(cd "$OUT/smoke" && find . -path ./train/completions -prune -o -type f -printf '%P %s\n' | sort) >"$OUT/outputs.txt"
keep "$OUT/train-sh.log" "$OUT/outputs.txt" "$OUT/containers-after-train.txt" "$OUT/smoke/server.log" "$OUT/smoke/trainer.log"

# 2. 13b's server command on the real image, with a GPU.
timeout 240 docker run --rm --name vllm-13b --network host --gpus all -e CUDA_VISIBLE_DEVICES=0 "$VLLM_IMAGE" \
  vllm serve "$MODEL" --host 0.0.0.0 --port 8000 --dtype auto --max-model-len 32768 >"$OUT/vllm-13b-command.log" 2>&1
say "13b's server command: exit $?; last lines:"
docker rm -f vllm-13b >/dev/null 2>&1
tail -4 "$OUT/vllm-13b-command.log" | cut -c1-300 | sed 's/^/== 13b: /'
keep "$OUT/vllm-13b-command.log"

# 3. Part 4: the organizers' eval path.
left=$((${SMOKE_DEADLINE:-0} - $(date +%s)))
if [ "$left" -lt "${SMOKE_PART4_MIN_LEFT:-720}" ]; then
  say "part 4 skipped: $left s left before the Sandbox's timeout"
else
  VLLM_API_KEY=$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')
  export VLLM_API_KEY
  s=$(date +%s)
  docker run -d --rm --name policy --gpus all --ipc=host --network host -e VLLM_API_KEY -e HF_TOKEN \
    -v "$HF_HOME:/root/.cache/huggingface" \
    "$VLLM_IMAGE" \
    "$MODEL" --served-model-name base --host 0.0.0.0 --port 8000 --dtype auto \
    --enable-auto-tool-choice --tool-call-parser hermes --enable-prefix-caching \
    --return-tokens-as-token-ids --logprobs-mode processed_logprobs --max-model-len 32768 \
    --enable-lora --max-lora-rank 32 --lora-modules "policy=$ADAPTER_ID" >/dev/null
  docker logs -f policy >"$OUT/eval-server.log" 2>&1 &
  ready=""
  for _ in $(seq 450); do
    models=$(curl -fsS -m 5 -H "Authorization: Bearer $VLLM_API_KEY" http://127.0.0.1:8000/v1/models 2>/dev/null)
    if echo "$models" | grep -q '"id":"base"' && echo "$models" | grep -q '"id":"policy"'; then ready=1; break; fi
    [ "$(docker inspect -f '{{.State.Running}}' policy 2>/dev/null)" = true ] || break
    sleep 2
  done
  say "eval server: ready=${ready:-0} after $(($(date +%s) - s)) s; without the key /v1/models answers $(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/v1/models)"
  if [ -n "$ready" ]; then
    command=$(python3 -c 'import json, re; t = open("competition/submission.yaml", encoding="utf-8").read(); m = re.search(r"^\s*eval_command:\s*\"((?:[^\"\\]|\\.)*)\"", t, re.M); print(json.loads("\"" + m.group(1) + "\""))')
    echo "$command" >"$OUT/eval-command.txt"
    say "eval command: $command"
    for model in policy base; do
      run=$command
      [ "$model" = base ] && run=${command/--model policy/--model base}
      rm -rf toolworlds-eval
      s=$(date +%s)
      docker run --rm --network host -e VLLM_API_KEY -e VLLM_SERVER_URL=http://127.0.0.1:8000/v1 \
        -v /workspace:/workspace -w /workspace -v "$HF_HOME:/root/.cache/huggingface" \
        "$TRAIN_IMAGE" bash -c "$run" >"$OUT/eval-$model-s0.log" 2>&1
      say "eval $model seed 0: exit $? after $(($(date +%s) - s)) s"
      tail -3 "$OUT/eval-$model-s0.log" | cut -c1-200 | sed "s/^/== eval $model: /"
      mv toolworlds-eval "$OUT/eval-$model-s0" 2>/dev/null
      keep "$OUT/eval-$model-s0.log" "$OUT/eval-$model-s0" "$OUT/eval-command.txt"
    done
  fi
  docker stop -t 30 policy >/dev/null 2>&1
  keep "$OUT/eval-server.log"
fi
docker ps -a --format '{{.Names}} {{.Status}}' | sed 's/^/== container left: /'
kill "$sampler" 2>/dev/null
say "done after $(($(date +%s) - began)) s"
exit 0
