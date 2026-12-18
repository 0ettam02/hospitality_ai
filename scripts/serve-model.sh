#!/usr/bin/env bash
# Start one preinstalled local server. Never resolve a model name on a hub.
set -euo pipefail
fail() { printf '%s\n' "$*" >&2; exit 1; }
[[ $# == 2 || $# == 3 ]] || fail "Uso: bash scripts/serve-model.sh gpu|local|cpu|embedding /percorso/pesi [native|docker]"
mode="$1"
weights="$2"
[[ "$weights" == /* ]] || fail "Usa un percorso locale assoluto."
host=127.0.0.1
port=8001
case "${3:-native}" in
  native) ;;
  docker)
    [[ "$(uname -s)" == Linux ]] || fail "Il bind del bridge richiede Docker Engine su Linux."
    [[ "${DOCKER_HOST:-unix://}" == unix://* ]] || fail "Usa il socket Docker locale."
    [[ "$(docker context inspect --format '{{.Endpoints.docker.Host}}')" == unix://* ]] || fail "Contesto non locale."
    host="$(docker network inspect bridge --format '{{(index .IPAM.Config 0).Gateway}}')"
    [[ "$host" =~ ^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.) ]] || fail "Gateway Docker privato non trovato."
    ;;
  *) fail "Scegli native o docker." ;;
esac
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 TRANSFORMERS_OFFLINE=1
export VLLM_NO_USAGE_STATS=1 VLLM_DO_NOT_TRACK=1 DO_NOT_TRACK=1
case "$mode" in
  cpu)
    [[ -s "$weights" && -f "$weights" && "$weights" == *.gguf ]] || fail "Serve un file GGUF locale."
    command -v llama-server >/dev/null || fail "Installa llama.cpp con llama-server."
    exec llama-server -m "$weights" --alias Qwen/Qwen3-4B-Instruct-2507 --host "$host" --port "$port" -ngl 0 -c 4096
    ;;
  gpu) name=Qwen/Qwen4-35B-A3B ;;
  local) name=Qwen/Qwen3-4B-Instruct-2507 ;;
  embedding) name=Qwen/Qwen3-Embedding-0.6B; port=8002 ;;
  *) fail "Profilo non riconosciuto." ;;
esac
[[ -d "$weights" && -s "$weights/config.json" ]] || fail "Manca config.json nella directory locale dei pesi."
compgen -G "$weights/*.safetensors" >/dev/null || fail "Nessun file safetensors locale."
command -v vllm >/dev/null || fail "Installa una build di vLLM adatta alla GPU in un ambiente separato."
exec vllm serve "$weights" --served-model-name "$name" --host "$host" --port "$port" --max-model-len 4096
