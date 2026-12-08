#!/usr/bin/env bash
# Stage 13c's probe of Docker inside a Modal Sandbox: starts dockerd, tries three ways to hand the Sandbox's GPU to a
# container (the NVIDIA runtime's --gpus all, a CDI device, the device nodes with the driver's files mounted by hand),
# then checks what competition/train.sh needs between two containers on one Docker host: --network host both ways,
# --ipc=host sharing /dev/shm, and a user bridge. With PROBE_VLLM_IMAGE set it also pulls that image, times the pull,
# and starts it twice without a GPU: with 13b's command (vllm serve after the image) and with train.sh's. Each step
# prints "== step <name>" and "== exit <name> <code>"; the probe itself always exits 0.
set -u
step() {
  local name=$1
  shift
  echo "== step $name"
  timeout "${STEP_TIMEOUT:-300}" bash -c "$*" 2>&1 | tail -n "${STEP_LINES:-40}"
  echo "== exit $name ${PIPESTATUS[0]}"
}
CUDA_IMAGE=nvcr.io/nvidia/cuda:12.8.1-base-ubuntu24.04
MODEL=Qwen/Qwen3-4B-Instruct-2507
FLAGS="--host 0.0.0.0 --port 8000 --dtype auto --enable-auto-tool-choice --tool-call-parser hermes --enable-prefix-caching --return-tokens-as-token-ids --logprobs-mode processed_logprobs --max-model-len 32768"

step sandbox 'uname -r; df -h / /tmp 2>/dev/null | tail -2; cat /proc/version | cut -c1-120; nproc; free -g | head -2; ls -l /dev/nvidia* 2>&1 | head -8; command -v nvidia-smi && nvidia-smi -L'
step driver-files 'ldconfig -p | grep -E "libnvidia-ml|libcuda\.so" | head -4; find / -xdev \( -name "libnvidia-ml.so*" -o -name "libcuda.so*" -o -name nvidia-smi \) 2>/dev/null | head -8; mount | grep -i -E "nvidia|cuda" | head -8'
step toolkit 'nvidia-ctk --version | head -1 && nvidia-ctk runtime configure --runtime=docker && python3 -c "import json; p=\"/etc/docker/daemon.json\"; d=json.load(open(p)); d.setdefault(\"features\", {})[\"cdi\"]=True; json.dump(d, open(p, \"w\"))" && cat /etc/docker/daemon.json'
step dockerd 'dockerd > /tmp/dockerd.log 2>&1 & for i in $(seq 60); do docker info >/dev/null 2>&1 && break; sleep 1; done; docker info 2>&1 | grep -E "Server Version|Storage Driver|Cgroup|Runtimes|Default Runtime|Security Options|Kernel Version|CDI" ; docker info >/dev/null 2>&1 || tail -20 /tmp/dockerd.log'
if ! docker info >/dev/null 2>&1; then
  step dockerd-no-iptables 'pkill dockerd; sleep 2; dockerd --iptables=false --ip6tables=false > /tmp/dockerd2.log 2>&1 & for i in $(seq 60); do docker info >/dev/null 2>&1 && break; sleep 1; done; docker info 2>&1 | grep -E "Server Version|Storage Driver|Runtimes"; docker info >/dev/null 2>&1 || tail -20 /tmp/dockerd2.log'
fi
step hello 'docker run --rm public.ecr.aws/docker/library/busybox:1.37 echo hello from a container'
if [ "${PROBE_GPU:-0}" = 1 ]; then
  step pull-cuda "docker pull -q $CUDA_IMAGE"
  step gpu-runtime "docker run --rm --gpus all $CUDA_IMAGE nvidia-smi -L"
  step gpu-runtime-cuda "docker run --rm --gpus all $CUDA_IMAGE bash -c 'nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader'"
  step gpu-cdi "nvidia-ctk cdi generate --output=/etc/cdi/nvidia.yaml 2>&1 | tail -3; nvidia-ctk cdi list; docker run --rm --device nvidia.com/gpu=all $CUDA_IMAGE nvidia-smi -L"
  step gpu-by-hand 'smi=$(command -v nvidia-smi); ml=$(ldconfig -p | sed -n "s/.*libnvidia-ml.so.1 .* => //p" | head -1); [ -n "$ml" ] || ml=$(find / -xdev -name "libnvidia-ml.so.1" 2>/dev/null | head -1); dev=""; for d in /dev/nvidia*; do [ -c "$d" ] && dev="$dev --device $d"; done; echo "smi=$smi ml=$ml devices:$dev"; docker run --rm $dev -v "$smi:/usr/bin/nvidia-smi:ro" -v "$(dirname "$ml"):/host-nvidia:ro" -e LD_LIBRARY_PATH=/host-nvidia '"$CUDA_IMAGE"' nvidia-smi -L'
fi
step net-host 'docker run -d --name srv --network host public.ecr.aws/docker/library/busybox:1.37 httpd -f -p 18080 -h /etc && sleep 2 && echo "container to container:" && docker run --rm --network host public.ecr.aws/docker/library/busybox:1.37 wget -qO- http://127.0.0.1:18080/hostname && echo "docker host to container:" && curl -fsS -m 5 http://127.0.0.1:18080/hostname; docker rm -f srv >/dev/null'
step net-host-reverse 'python3 -m http.server 18081 --directory /etc >/dev/null 2>&1 & p=$!; sleep 2; echo "container to docker host:"; docker run --rm --network host public.ecr.aws/docker/library/busybox:1.37 wget -qO- http://127.0.0.1:18081/hostname; kill $p'
step ipc-host 'docker run --rm --ipc=host --shm-size=16g public.ecr.aws/docker/library/busybox:1.37 sh -c "echo shared-13c > /dev/shm/probe13c" && docker run --rm --ipc=host public.ecr.aws/docker/library/busybox:1.37 cat /dev/shm/probe13c; ls -l /dev/shm/probe13c; rm -f /dev/shm/probe13c'
step net-bridge 'docker network create probe13c >/dev/null && docker run -d --name srv2 --network probe13c public.ecr.aws/docker/library/busybox:1.37 httpd -f -p 18080 -h /etc >/dev/null && sleep 2 && docker run --rm --network probe13c public.ecr.aws/docker/library/busybox:1.37 wget -qO- http://srv2:18080/hostname; docker rm -f srv2 >/dev/null; docker network rm probe13c >/dev/null'
if [ -n "${PROBE_VLLM_IMAGE:-}" ]; then
  STEP_TIMEOUT=900 step pull-vllm "s=\$(date +%s); docker pull -q $PROBE_VLLM_IMAGE && echo pulled in \$((\$(date +%s) - s)) s; docker image ls --format '{{.Repository}}:{{.Tag}} {{.Size}}' | grep vllm; docker image inspect -f '{{json .Config.Entrypoint}}' $PROBE_VLLM_IMAGE"
  STEP_LINES=6 step vllm-13b-command "docker run --rm $PROBE_VLLM_IMAGE vllm serve $MODEL $FLAGS"
  STEP_LINES=6 STEP_TIMEOUT=240 step vllm-13c-command "docker run --rm $PROBE_VLLM_IMAGE $MODEL $FLAGS"
fi
step dockerd-log 'tail -5 /tmp/dockerd.log'
exit 0
