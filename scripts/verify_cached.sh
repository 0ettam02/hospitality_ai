#!/usr/bin/env bash
# Explicitly opt in to trusted, already installed test dependencies. Never used by the app.
set -euo pipefail
cd "$(dirname "$0")/.."
python="${PYTHON_312:-$HOME/.local/share/uv/python/cpython-3.12-macos-aarch64-none/bin/python}"
if [[ ! -x "$python" ]]; then
    python="$(command -v python3.12 || true)"
fi
if [[ -z "$python" ]]; then
    echo "Imposta PYTHON_312 con il percorso di Python 3.12" >&2
    exit 1
fi
root="${UV_CACHE_DIR:-$HOME/.cache/uv}/archive-v0"
export PYTHONPATH="$PWD/apps/api${PYTHONPATH:+:$PYTHONPATH}"
# Only add package directories required by the offline ASGI tests.
for package in fastapi pydantic pydantic_core pydantic_settings annotated_types annotated_doc \
    typing_extensions.py typing_inspection dotenv httpx httpcore certifi idna h11 starlette \
    anyio sniffio click; do
    for entry in "$root"/*/"$package"; do
        if [[ -e "$entry" ]]; then
            PYTHONPATH="$PYTHONPATH:$(dirname "$entry")"
        fi
    done
done
if [[ "${1:-}" == "types" ]]; then
    exec "$python" scripts/export_types.py
fi
if [[ "${1:-}" == "ollama" ]]; then
    export AI_PROVIDER=local AI_BASE_URL=http://127.0.0.1:11434/v1 AI_LIGHT_MODEL=qwen3:14b
    export EMBEDDING_BASE_URL=
    exec "$python" -m app.agents.probe
fi
if [[ -z "${LIBSODIUM:-}" ]]; then
    for lib in "$root"/*/cv2/.dylibs/libsodium.*.dylib; do
        if [[ -f "$lib" ]]; then
            export LIBSODIUM="$lib"
            break
        fi
    done
fi
if [[ -z "${LIBSODIUM:-}" ]]; then
    echo "Imposta LIBSODIUM con il percorso di una libreria libsodium attendibile" >&2
    exit 1
fi
if [[ "${1:-}" == "demo" ]]; then
    exec "$python" scripts/demo_offline.py
fi
export AI_PROVIDER=demo APP_ENV=development COOKIE_SECURE=false LEARNING_ENABLED=true LEARNING_AUTO_PROMOTION=false
echo "Test offline · SQLite nativo, SQL della revisione 001, nodi sequenziali e libsodium"
"$python" scripts/offline_check.py
"$python" -m unittest discover -s apps/api/tests -p test_bootstrap.py -v
PROOF_ADAPTERS=offline "$python" scripts/proof.py
