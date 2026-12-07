#!/usr/bin/env bash
# `vllm` in the one-node smoke's image (modal_one_node_toolworlds.py): the server of Halo's vLLM image, run from that
# image's files copied into the training image, with the vLLM image's environment and none of the training image's.
# It passes on only the variables competition/train.sh sets for the server, and the Hub cache and token.
set -euo pipefail
site=/opt/vllm-venv/lib/python3.12/site-packages
keep=()
for name in CUDA_VISIBLE_DEVICES HF_HOME HF_TOKEN HF_HUB_OFFLINE VLLM_SERVER_DEV_MODE $(compgen -e | grep '^NCCL_' || true); do
  if [ -n "${!name+x}" ]; then keep+=("$name=${!name}"); fi
done
# From /, as in the image: python -c puts the working directory first on sys.path, and the checkout's own halo package
# would shadow the image's pickle shim (/opt/nccl_compat/halo), which hands vLLM its own ncclUniqueId type.
cd /
exec env -i HOME=/root \
  PATH=/usr/local/cuda-13.0/bin:/usr/local/nvidia/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
  LD_LIBRARY_PATH=/usr/local/nvidia/lib64:/usr/local/cuda-13.0/lib64:/usr/local/nvidia/lib \
  CUDA_HOME=/usr/local/cuda-13.0 CUDA_VERSION=13.0.2 NVIDIA_DRIVER_CAPABILITIES=compute,utility \
  NVIDIA_VISIBLE_DEVICES=all PYTHONPATH=/opt/vllm_patches:/opt/nccl_compat "TORCH_CUDA_ARCH_LIST=7.5 8.0 8.6 8.9 9.0 10.0 12.0" \
  VLLM_ENABLE_CUDA_COMPATIBILITY=0 VLLM_ENFORCE_STRICT_TOOL_CALLING=0 VLLM_USAGE_SOURCE=production-docker-image \
  VLLM_NCCL_SO_PATH="$site/nvidia/nccl/lib/libnccl.so.2" "${keep[@]}" \
  /opt/vllm-venv/bin/python3 -c 'import sys; from vllm.entrypoints.cli.main import main; sys.argv[0] = "vllm"; sys.exit(main())' "$@"
