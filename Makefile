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
# Build wheel + sdist
# -------------------------
.PHONY: build
build: venv
	$(UV) build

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
# Help
# -------------------------
.PHONY: help
help:
	@echo "Makefile commands:"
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