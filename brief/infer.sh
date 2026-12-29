#!/usr/bin/env bash
set -euo pipefail
mkdir -p output/runtime
get() {
  if [ -f "$2" ] && echo "$3  $2" | sha256sum --check; then return 0; fi
  curl -fsSL --proto '=https' --retry 3 --max-time 240 "$1" -o "$2"
  echo "$3  $2" | sha256sum --check
}
start_model() {
  get https://github.com/ggml-org/llama.cpp/releases/download/b13398/llama-b13398-bin-ubuntu-x64.tar.gz output/cpu.tar.gz 6b81d63288b8548d32cbd6a84ea427ebddd0a0efb54ae5550101e08c03dbef13 || return 1
  tar -xzf output/cpu.tar.gz -C output/runtime --strip-components=1 || return 1
  local hf='https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF/resolve/bb5d59e06d9551d752d08b292a50eb208b07ab1f/qwen2.5-7b-instruct-q4_k_m'
  mkdir -p output/weights
  get "$hf-00001-of-00002.gguf" output/weights/qwen-00001-of-00002.gguf dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db || return 1
  get "$hf-00002-of-00002.gguf" output/weights/qwen-00002-of-00002.gguf 539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a || return 1
  LD_LIBRARY_PATH="$PWD/output/runtime" output/runtime/llama-server -m output/weights/qwen-00001-of-00002.gguf --alias qwen -c 3072 -np 1 --host 127.0.0.1 --port 18753 --no-webui >output/engine.log 2>&1 &
  server=$!
  for i in {1..60}; do
    if curl -sf http://127.0.0.1:18753/health >/dev/null; then return 0; fi
    kill -0 "$server" 2>/dev/null || break
    sleep 1
  done
  tail -15 output/engine.log
  return 1
}
trap 'if [[ -n "${server:-}" ]]; then kill "$server" || true; fi' EXIT
if ! start_model; then echo '::warning::AI 启动失败，保留来源链接并标明降级'; fi
if [[ "${REPUBLISH:-false}" != true ]]; then
  python -m brief.edition
fi
python -m brief.digest
