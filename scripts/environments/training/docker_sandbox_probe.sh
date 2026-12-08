#!/usr/bin/env bash
# Stage 13c's probe of Docker inside a Modal Sandbox: starts dockerd (without iptables when it cannot set its NAT
# chain), tries the ways to hand the Sandbox's GPU to a container (the NVIDIA runtime's --gpus all, a CDI device, the
# NVIDIA runtime in CDI mode with and without --gpus all, the device nodes with the driver's files mounted by hand) and
# checks CUDA in a container, then checks what competition/train.sh needs between two containers on one Docker host:
# --network host both ways and --ipc=host sharing /dev/shm, and whether Docker's bridge works at all. Every container
# but the bridge step's runs with --network host. With PROBE_VLLM_IMAGE set it also pulls that image, times the pull,
# and starts it with 13b's command (vllm serve after the image) and with train.sh's, without a GPU; with PROBE_TRAIN_IMAGE
# set it pulls that one too, and reads the Sandbox's memory before and after each pull. Each step prints
# "== step <name>" and "== exit <name> <code>"; the probe itself always exits 0.
set -u
step() {
  local name=$1
  shift
  echo "== step $name"
  timeout "${STEP_TIMEOUT:-300}" bash -c "$*" 2>&1 | tail -n "${STEP_LINES:-40}"
  echo "== exit $name ${PIPESTATUS[0]}"
}
export CUDA_IMAGE=nvcr.io/nvidia/cuda:12.8.1-base-ubuntu24.04
export BUSYBOX=public.ecr.aws/docker/library/busybox:1.37
export PYTHON_IMAGE=public.ecr.aws/docker/library/python:3.12-slim
export MODEL=Qwen/Qwen3-4B-Instruct-2507
export FLAGS="--host 0.0.0.0 --port 8000 --dtype auto --enable-auto-tool-choice --tool-call-parser hermes --enable-prefix-caching --return-tokens-as-token-ids --logprobs-mode processed_logprobs --max-model-len 32768"
# cuInit, a context and a 1 GiB allocation through the driver API; prints each call's CUresult (0 is success).
export CUDA_CHECK='import ctypes; c = ctypes.CDLL("libcuda.so.1"); n = ctypes.c_int(); d = ctypes.c_int(); x = ctypes.c_void_p(); p = ctypes.c_uint64(); print("cuInit", c.cuInit(0), "count", c.cuDeviceGetCount(ctypes.byref(n)), n.value, "ctx", c.cuCtxCreate_v2(ctypes.byref(x), 0, 0), "alloc_1GiB", c.cuMemAlloc_v2(ctypes.byref(p), 1 << 30))'
H="--network host"
export H

step sandbox 'uname -r; df -h / | tail -1; nproc; free -g | sed -n 2p; ls -l /dev/nvidia* 2>&1 | head -8; nvidia-smi -L'
step toolkit 'nvidia-ctk --version | head -1 && nvidia-ctk runtime configure --runtime=docker && python3 -c "import json; p=\"/etc/docker/daemon.json\"; d=json.load(open(p)); d.setdefault(\"features\", {})[\"cdi\"]=True; json.dump(d, open(p, \"w\"))" && nvidia-ctk cdi generate --output=/etc/cdi/nvidia.yaml 2>&1 | tail -1 && nvidia-ctk cdi list'
step dockerd 'dockerd > /tmp/dockerd.log 2>&1 & for i in $(seq 30); do docker info >/dev/null 2>&1 && break; sleep 1; done; docker info >/dev/null 2>&1 || { grep -o "failed to start daemon.*" /tmp/dockerd.log | cut -c1-200; exit 1; }'
if ! docker info >/dev/null 2>&1; then
  step dockerd-no-iptables 'dockerd --iptables=false --ip6tables=false > /tmp/dockerd.log 2>&1 & for i in $(seq 60); do docker info >/dev/null 2>&1 && break; sleep 1; done; docker info 2>&1 | grep -E "Server Version|Storage Driver|Runtimes|Default Runtime"'
fi
step hello 'docker run --rm $H $BUSYBOX echo hello from a container'
step net-bridge 'docker run --rm $BUSYBOX echo hello over the default bridge'
step net-host 'docker run -d --name srv $H $BUSYBOX httpd -f -p 18080 -h /etc >/dev/null && sleep 2 && a=$(docker run --rm $H $BUSYBOX wget -qO- http://127.0.0.1:18080/hostname) && echo "container to container: $a" && b=$(curl -fsS -m 5 http://127.0.0.1:18080/hostname) && echo "docker host to container: $b"; s=$?; docker rm -f srv >/dev/null; exit $s'
step net-host-reverse 'python3 -m http.server 18081 --directory /etc >/dev/null 2>&1 & p=$!; sleep 2; a=$(docker run --rm $H $BUSYBOX wget -qO- http://127.0.0.1:18081/hostname) && echo "container to docker host: $a"; s=$?; kill $p; exit $s'
step ipc-host 'docker run --rm $H --ipc=host --shm-size=16g $BUSYBOX sh -c "echo shared-13c > /dev/shm/probe13c" && a=$(docker run --rm $H --ipc=host $BUSYBOX cat /dev/shm/probe13c) && echo "second container reads: $a" && ls -l /dev/shm/probe13c && rm /dev/shm/probe13c'
if [ "${PROBE_GPU:-0}" = 1 ]; then
  step pull 'docker pull -q $CUDA_IMAGE && docker pull -q $PYTHON_IMAGE'
  step gpu-runtime 'docker run --rm $H --gpus all $CUDA_IMAGE nvidia-smi -L'
  step gpu-cdi 'docker run --rm $H --device nvidia.com/gpu=all $CUDA_IMAGE nvidia-smi -L'
  step gpu-cdi-cuda 'docker run --rm $H --device nvidia.com/gpu=all $PYTHON_IMAGE python -c "$CUDA_CHECK"'
  step gpu-by-hand 'ml=$(ldconfig -p | sed -n "s/.*libnvidia-ml.so.1 .* => //p" | head -1); dev=""; for d in /dev/nvidia*; do [ -c "$d" ] && dev="$dev --device $d"; done; docker run --rm $H $dev -v /usr/bin/nvidia-smi:/usr/bin/nvidia-smi:ro -v "$(dirname "$ml"):/host-nvidia:ro" -e LD_LIBRARY_PATH=/host-nvidia $CUDA_IMAGE nvidia-smi -L'
  step runtime-cdi-mode 'nvidia-ctk config --in-place --set nvidia-container-runtime.mode=cdi && grep -n "mode" /etc/nvidia-container-runtime/config.toml | head -3 && docker run --rm $H --runtime nvidia -e NVIDIA_VISIBLE_DEVICES=nvidia.com/gpu=all $CUDA_IMAGE nvidia-smi -L'
  step runtime-cdi-mode-gpus-all 'docker run --rm $H --runtime nvidia --gpus all $CUDA_IMAGE nvidia-smi -L'
  step runtime-cdi-mode-gpus-all-cuda 'docker run --rm $H --runtime nvidia --gpus all $PYTHON_IMAGE python -c "$CUDA_CHECK"'
fi
MEMORY='free -m | sed -n 2p; echo "cgroup memory.current $(cat /sys/fs/cgroup/memory.current 2>/dev/null || cat /sys/fs/cgroup/memory/memory.usage_in_bytes 2>/dev/null)"; du -sh /var/lib/docker 2>/dev/null; df -h / | tail -1'
if [ -n "${PROBE_VLLM_IMAGE:-}" ]; then
  # Used and cached memory and the size of Docker's folder every 15 s while the images come in, printed at once.
  (while true; do echo "== sample $(date -u +%H:%M:%S) $(free -m | awk 'NR==2{print "used_mib=" $3 " cache_mib=" $6}') docker_mib=$(du -sm /var/lib/docker 2>/dev/null | cut -f1)"; sleep 15; done) &
  step memory-before "$MEMORY"
  STEP_TIMEOUT=900 step pull-vllm 's=$(date +%s); docker pull -q $PROBE_VLLM_IMAGE && echo "pulled in $(($(date +%s) - s)) s" && docker image inspect -f "{{.Size}} bytes, entrypoint {{json .Config.Entrypoint}}" $PROBE_VLLM_IMAGE'
  STEP_LINES=4 step vllm-13b-command 'docker run --rm $H $PROBE_VLLM_IMAGE vllm serve $MODEL $FLAGS'
  STEP_LINES=4 STEP_TIMEOUT=240 step vllm-13c-command 'docker run --rm $H $PROBE_VLLM_IMAGE $MODEL $FLAGS'
  step memory-after-vllm "$MEMORY"
fi
if [ -n "${PROBE_TRAIN_IMAGE:-}" ]; then
  STEP_TIMEOUT=900 step pull-train 's=$(date +%s); docker pull -q $PROBE_TRAIN_IMAGE && echo "pulled in $(($(date +%s) - s)) s" && docker image inspect -f "{{.Size}} bytes" $PROBE_TRAIN_IMAGE'
  step memory-after-train "$MEMORY"
  step drop-caches 'sync; echo 3 > /proc/sys/vm/drop_caches 2>&1; sleep 2; '"$MEMORY"
fi
exit 0
