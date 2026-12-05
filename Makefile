# ================================
# TBWeightCalc Makefile
# ================================

PACKAGE = tbweightcalc
DIST_DIR = dist
VENV_DIR = .venv
PYTHON   = $(VENV_DIR)/bin/python

# Internal helper: ensure venv exists
$(PYTHON):
	python3 -m venv $(VENV_DIR)
	$(PYTHON) -m pip install --upgrade pip setuptools wheel

# -------------------------
# Create / update venv + dev deps
# -------------------------
.PHONY: venv
venv: $(PYTHON)
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -e .
	$(PYTHON) -m pip install pytest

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
	$(PYTHON) -m pytest -vv

# Shortcut alias
.PHONY: pytest
pytest: test

# -------------------------
# Build wheel + sdist
# -------------------------
.PHONY: build
build: venv
	$(PYTHON) -m build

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
	rm -rf $(DIST_DIR) build *.egg-info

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
	WEB_DIST=web/dist uv run uvicorn tbweightcalc.api:create_app --factory --host 0.0.0.0 --port 8000

.PHONY: web-check
web-check:
	cd web && pnpm install --frozen-lockfile && pnpm lint && pnpm typecheck && pnpm test && pnpm test:e2e

.PHONY: openapi
openapi:
	uv run python -c "import json; from tbweightcalc.api import create_app; \
	open('web/openapi.json', 'w').write(json.dumps(create_app().openapi(), indent=2) + '\n')"
	cd web && pnpm gen:api

# -------------------------
# Help
# -------------------------
.PHONY: help
help:
	@echo "Makefile commands:"
	@echo "  make web        - Run the API + web app with live reload (http://localhost:5173)"
	@echo "  make serve      - Build the web app and serve it from the API (http://localhost:8000)"
	@echo "  make web-check  - Web lint, type check, unit tests and Playwright tests"
	@echo "  make venv       - Create .venv and install dev deps (editable + pytest)"
	@echo "  make dev        - Install package in editable mode via pipx (global tbcalc)"
	@echo "  make test       - Run pytest in .venv"
	@echo "  make pytest     - Alias for make test"
	@echo "  make build      - Build wheel + sdist (dist/)"
	@echo "  make install    - Install built wheel via pipx"
	@echo "  make uninstall  - Uninstall tbweightcalc from pipx"
	@echo "  make clean      - Remove build artifacts"
	@echo "  make reinstall  - Clean, build, and install wheel via pipx"
	@echo "  make redevedit  - Reinstall editable version via pipx"
	@echo "  make run        - Runs python -m tbweightcalc.cli directly"
