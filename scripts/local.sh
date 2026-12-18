#!/usr/bin/env bash
# Requires only a local Linux Docker Engine, Compose and a POSIX host with Bash.
set -euo pipefail
cd "$(dirname "$0")/.."
export NEXT_TELEMETRY_DISABLED=1
unset COMPOSE_FILE COMPOSE_ENV_FILES COMPOSE_PROFILES COMPOSE_PROJECT_NAME
api_image=hospitality-ai-api:local
web_image=hospitality-ai-web:local

fail() { printf '%s\n' "$*" >&2; exit 1; }
app() { docker compose -p hospitality_local -f docker-compose.yml "$@"; }

doctor() {
  printf 'Host %s %s\n' "$(uname -s)" "$(uname -m)"
  df -h . | tail -1
  if [[ -r /proc/meminfo ]]; then grep '^MemTotal:' /proc/meminfo; fi
  if command -v nvidia-smi >/dev/null 2>&1; then
    nvidia-smi --query-gpu=name,memory.total --format=csv || echo "VRAM non rilevata"
  else
    echo "VRAM da verificare sulla workstation. Per la demo basta la CPU."
  fi
  command -v docker >/dev/null || fail "Manca Docker Engine con il plugin Compose. Leggi docs/WORKSTATION.md."
  local endpoint version major minor
  endpoint="$(docker context inspect --format '{{.Endpoints.docker.Host}}')" || fail "Contesto Docker non disponibile"
  [[ "$endpoint" == unix://* && "${DOCKER_HOST:-unix://}" == unix://* ]] || fail "Usa un motore Docker locale su socket Unix"
  version="$(docker compose version --short)" || fail "Plugin Docker Compose assente"
  IFS=. read -r major minor _ <<< "${version#v}"
  [[ "$major" =~ ^[0-9]+$ && "$minor" =~ ^[0-9]+$ ]] || fail "Versione Compose non riconosciuta"
  (( major > 2 || (major == 2 && minor >= 24) )) || fail "Aggiorna Compose almeno alla versione 2.24"
  [[ "$(docker info --format '{{.OSType}}')" == linux ]] || fail "Avvia il motore con container Linux"
  app config --quiet
  echo "Motore locale e configurazione Compose $version disponibili"
}

save_lock() {
  local image="$1" path="$2" dest="$3" tmp
  [[ ! -e "$dest" ]] || return 0
  tmp="$(mktemp "$dest.XXXXXX")"
  if docker run --pull=never --rm --network none "$image" cat "$path" > "$tmp" && [[ -s "$tmp" ]]; then
    chmod 644 "$tmp"
    mv -n "$tmp" "$dest"
  else
    rm -f "$tmp"
    fail "Impossibile estrarre $dest dalla build"
  fi
}

build_images() {
  app build init web
  save_lock "$api_image" /srv/uv.lock uv.lock
  save_lock "$web_image" /srv/package-lock.json apps/web/package-lock.json
}

verify() (
  local project web_id
  project="hos_check_$(date +%s)_$$_${RANDOM}"
  sandbox() {
    docker compose -p "$project" --env-file .env.example -f docker-compose.yml \
      -f infrastructure/acceptance.yml "$@"
  }
  sandbox config --quiet
  # Only this random project owns the disposable verification volume.
  [[ -z "$(docker volume ls -q --filter "name=^${project}_verification$")" ]] || fail "Volume già esistente"
  trap 'sandbox down --volumes' EXIT
  sandbox up -d --no-build --pull never
  if [[ "${1:-}" == browser ]]; then
    sandbox exec -T worker python apps/api/tests/acceptance.py status
    web_id="$(sandbox ps -q web)"
    [[ -n "$web_id" ]] || fail "Container frontend non disponibile"
    docker run --pull=never --rm --network "container:$web_id" --shm-size=1g \
      --mount "type=volume,source=${project}_verification,target=/data,readonly" \
      hospitality-ai-browser:local
    return
  fi
  sandbox exec -T worker python apps/api/tests/acceptance.py teach
  sandbox restart api worker web
  sandbox exec -T worker python apps/api/tests/acceptance.py restart
  echo "Collaudo demo superato con riavvio e rollback."
)

status() {
  app exec -T worker python apps/api/tests/acceptance.py status
  app exec -T worker python -c 'from app.core.config import cfg
from app.agents.probe import probe
if cfg.ai_provider != "demo":
    print(probe())
else:
    print("Demo deterministica. Nessuna inferenza neurale eseguita.")'
}

launch() {
  app up -d --no-build --pull never
  status
  echo "Console http://localhost:3000 · Account iniziale admin@hotel.test"
  echo "Per leggere la password generata esegui bash scripts/local.sh password"
}

case "${1:-start}" in
  doctor) doctor ;;
  start) doctor; build_images; verify; launch ;;
  verify) doctor; build_images; verify ;;
  browser)
    doctor
    build_images
    docker build -f infrastructure/browser.Dockerfile -t hospitality-ai-browser:local .
    verify browser
    ;;
  offline) doctor; verify; launch ;;
  status) doctor; status ;;
  model) doctor; app exec -T worker python -m app.agents.probe ;;
  password) doctor; app exec -T worker cat /srv/data/initial-password ;;
  stop) doctor; app down ;;
  *) fail "Usa start, doctor, verify, browser, offline, status, model, password o stop" ;;
esac
