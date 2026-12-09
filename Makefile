PYTHON ?= python3
VENV := .venv
BIN := $(VENV)/bin
SPECTRAL := npx --yes @stoplight/spectral-cli@6

.PHONY: setup test lint demo serve contracts clean

setup:
	$(PYTHON) -m venv $(VENV)
	$(BIN)/pip install -e ".[dev]"

test:
	$(BIN)/pytest -q

lint:
	$(BIN)/ruff check .
	$(BIN)/ruff format --check .

demo:
	rm -rf .aiad
	-$(BIN)/aiad migrate examples/tickets/TCK-101.yaml --approve
	-$(BIN)/aiad migrate examples/tickets/TCK-102.yaml --approve
	-$(BIN)/aiad migrate examples/tickets/TCK-103.yaml --approve

serve:
	$(BIN)/aiad serve --http

contracts:
	mkdir -p build
	$(BIN)/aiad spec examples/source-exports/orders-api.json > build/orders-api.json
	$(SPECTRAL) lint build/orders-api.json --ruleset templates/governance/spectral-ruleset.yaml --fail-severity error

clean:
	rm -rf .aiad build .pytest_cache .ruff_cache
