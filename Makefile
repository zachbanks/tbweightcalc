# ================================
# TBWeightCalc Makefile
# ================================

PACKAGE = tbweightcalc
DIST_DIR = dist
UV       = uv

# -------------------------
# Create / update .venv with dev deps (uv.lock)
# -------------------------
.PHONY: venv
venv:
	$(UV) sync --locked

# -------------------------
# Editable install via pipx (for global tbcalc)
# -------------------------
.PHONY: dev
dev:
	pipx uninstall $(PACKAGE) || true
	pipx install -e .

# -------------------------
# Run tests with pytest (in .venv)
# -------------------------
.PHONY: test
test: venv
	$(UV) run --locked pytest -vv

# -------------------------
# Lint, format check and strict type check (baseline: .basedpyright/)
# -------------------------
.PHONY: lint
lint: venv
	$(UV) run --locked ruff check .
	$(UV) run --locked ruff format --check .

.PHONY: format
format: venv
	$(UV) run --locked ruff format .

.PHONY: typecheck
typecheck: venv
	$(UV) run --locked basedpyright

# Everything CI runs
.PHONY: check
check: lint typecheck test

# Shortcut alias
.PHONY: pytest
pytest: test

# -------------------------
# Build wheel + sdist, with the web app inside (needs pnpm)
# -------------------------
.PHONY: build
build: venv
	./scripts/build_dist.sh

# Install the built wheel in a clean environment and smoke test `tbcalc serve`
.PHONY: smoke-wheel
smoke-wheel: build
	./scripts/smoke_wheel.sh

# -------------------------
# Install built wheel via pipx
# -------------------------
.PHONY: install
install: build
	pipx uninstall $(PACKAGE) || true
	pipx install $(DIST_DIR)/*.whl

# -------------------------
# Uninstall from pipx
# -------------------------
.PHONY: uninstall
uninstall:
	pipx uninstall $(PACKAGE) || true

# -------------------------
# Clean build artifacts
# -------------------------
.PHONY: clean
clean:
	rm -rf $(DIST_DIR) build *.egg-info tbweightcalc/webapp

# -------------------------
# Full rebuild + pipx install (packaged mode)
# -------------------------
.PHONY: reinstall
reinstall: clean install

# -------------------------
# Reinstall editable via pipx
# -------------------------
.PHONY: redevedit
redevedit:
	pipx uninstall $(PACKAGE) || true
	pipx install -e .

.PHONY: run
run: 
	python -m tbweightcalc.cli

# -------------------------
# Web app + API (uv + pnpm)
# -------------------------
.PHONY: web
web:
	./scripts/dev.sh

.PHONY: serve
serve:
	uv sync --quiet
	cd web && pnpm install --frozen-lockfile && pnpm build
	DATA_DIR=.data WEB_DIST=web/dist uv run uvicorn tbweightcalc.api:create_app --factory --host 0.0.0.0 --port 8000

.PHONY: web-check
web-check:
	cd web && pnpm install --frozen-lockfile && pnpm lint && pnpm typecheck && pnpm test && pnpm test:e2e && pnpm test:e2e:pwa

.PHONY: openapi
openapi:
	uv run python -c "import json; from tbweightcalc.api import create_app; \
	open('web/openapi.json', 'w').write(json.dumps(create_app().openapi(), indent=2) + '\n')"
	cd web && pnpm gen:api

# -------------------------
# Docker image (see compose.yaml)
# -------------------------
DOCKER_IMAGE ?= tbweightcalc:local
SMOKE_PORT   ?= 18000

.PHONY: docker-build
docker-build:
	docker build -t $(DOCKER_IMAGE) .

.PHONY: docker-smoke
docker-smoke: docker-build
	docker rm -f tbcalc-smoke >/dev/null 2>&1 || true
	docker run -d --name tbcalc-smoke -p $(SMOKE_PORT):8000 \
		--read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges:true $(DOCKER_IMAGE)
	./scripts/smoke_test.sh http://127.0.0.1:$(SMOKE_PORT); status=$$?; \
	docker rm -f tbcalc-smoke >/dev/null; exit $$status

# Cut a release: make release VERSION=1.0.0-beta.6
.PHONY: release
release:
	@test -n "$(VERSION)" || { echo "usage: make release VERSION=X.Y.Z[-beta.N]"; exit 2; }
	./scripts/release.sh $(VERSION)

# -------------------------
# Help
# -------------------------
.PHONY: help
help:
	@echo "Makefile commands:"
	@echo "  make web        - Run the API + web app with live reload (http://localhost:5173)"
	@echo "  make serve      - Build the web app and serve it from the API (http://localhost:8000)"
	@echo "  make web-check  - Web lint, type check, unit tests and Playwright tests"
	@echo "  make docker-build - Build the Docker image ($(DOCKER_IMAGE))"
	@echo "  make docker-smoke - Build, run and smoke test the Docker image"
	@echo "  make release VERSION=X.Y.Z-beta.N - Bump, merge to main, tag (publishes the image)"
	@echo "  make venv       - Create/update .venv with dev deps (uv sync)"
	@echo "  make dev        - Install package in editable mode via pipx (global tbcalc)"
	@echo "  make test       - Run pytest in .venv"
	@echo "  make pytest     - Alias for make test"
	@echo "  make lint       - ruff lint + format check"
	@echo "  make format     - ruff format"
	@echo "  make typecheck  - basedpyright (strict, with baseline)"
	@echo "  make check      - lint + typecheck + test (what CI runs)"
	@echo "  make build      - Build wheel + sdist (dist/)"
	@echo "  make install    - Install built wheel via pipx"
	@echo "  make uninstall  - Uninstall tbweightcalc from pipx"
	@echo "  make clean      - Remove build artifacts"
	@echo "  make reinstall  - Clean, build, and install wheel via pipx"
	@echo "  make redevedit  - Reinstall editable version via pipx"
	@echo "  make run        - Runs python -m tbweightcalc.cli directly"