export PYTHONPATH := $(CURDIR)/apps/api
export NEXT_TELEMETRY_DISABLED := 1
export API_INTERNAL ?= http://127.0.0.1:8000
.PHONY: setup init dev api worker web test lint format types lock backup e2e
setup:
	uv sync
	npm --prefix apps/web install
	$(MAKE) init
init:
	uv run alembic upgrade head
	uv run python -m app.services.seed
dev: init
	uv run python scripts/dev.py
api:
	uv run uvicorn app.main:app --no-access-log
worker:
	uv run python -m app.workers.runner
web:
	npm --prefix apps/web run dev
types:
	uv run python scripts/export_types.py
test:
	uv run pytest -q
	npm --prefix apps/web test
lint:
	uv run ruff check apps/api scripts
	npm --prefix apps/web run check
	npm --prefix apps/web run lint
format:
	uv run ruff format apps/api scripts
	npm --prefix apps/web run format
lock:
	uv lock
	npm --prefix apps/web install --package-lock-only
backup:
	uv run python scripts/database.py backup backups/hotel-$$(date +%Y%m%d-%H%M%S).db
e2e:
	npm --prefix apps/web run e2e
.PHONY: proof
proof:
	uv run python scripts/proof.py
.PHONY: verify-offline
verify-offline:
	bash scripts/verify_cached.sh
.PHONY: types-offline demo-offline
types-offline:
	bash scripts/verify_cached.sh types
demo-offline:
	bash scripts/verify_cached.sh demo
.PHONY: doctor start verify-stack probe probe-ollama
doctor:
	bash scripts/local.sh doctor
start:
	bash scripts/local.sh start
verify-stack:
	bash scripts/local.sh verify
probe:
	uv run python -m app.agents.probe
probe-ollama:
	bash scripts/verify_cached.sh ollama
.PHONY: package
package:
	python3 scripts/package_source.py
