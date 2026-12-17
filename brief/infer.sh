#!/usr/bin/env bash
set -euo pipefail
mkdir -p output/runtime
get() {
  curl -fsSL --proto '=https' --retry 3 --max-time 240 "$1" -o "$2"
  echo "$3  $2" | sha256sum --check
}
start_model() {
  get https://github.com/ggml-org/llama.cpp/releases/download/b13398/llama-b13398-bin-ubuntu-x64.tar.gz output/cpu.tar.gz 6b81d63288b8548d32cbd6a84ea427ebddd0a0efb54ae5550101e08c03dbef13 || return 1
  tar -xzf output/cpu.tar.gz -C output/runtime --strip-components=1 || return 1
  get https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/91cad51170dc346986eccefdc2dd33a9da36ead9/qwen2.5-1.5b-instruct-q4_k_m.gguf output/qwen.gguf 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e || return 1
  LD_LIBRARY_PATH="$PWD/output/runtime" output/runtime/llama-server -m output/qwen.gguf --alias qwen -c 3072 -np 1 --host 127.0.0.1 --port 18753 --no-webui >output/engine.log 2>&1 &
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
python -m brief.edition
