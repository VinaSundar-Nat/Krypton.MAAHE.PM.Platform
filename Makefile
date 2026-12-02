.PHONY: help sync sync-all lint format typecheck test test-aws test-eval check up down

help:  ## List targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-12s %s\n", $$1, $$2}'

sync:  ## Install core + dev group
	uv sync

sync-all:  ## Install every dependency group
	uv sync --all-groups

lint:  ## Ruff lint + format check
	uv run ruff check .
	uv run ruff format --check .

format:  ## Apply ruff formatting and autofixes
	uv run ruff check --fix .
	uv run ruff format .

typecheck:  ## mypy (strict) on src/
	uv run mypy

test:  ## Offline tests (default; no AWS, no model calls)
	uv run pytest -m "not aws_integration and not eval"

test-aws:  ## Opt-in live AWS tests (dev profile + isolated resources)
	uv run --all-groups pytest -m aws_integration

test-eval:  ## Opt-in model-calling eval suites (synthetic/anonymised data only, D3)
	uv run --all-groups pytest -m eval

check: lint typecheck test  ## Everything CI runs offline

up:  ## Start local services (127.0.0.1 only)
	docker compose up -d

down:  ## Stop local services
	docker compose down
