POETRY ?= poetry

.PHONY: install run example lint format format-check typecheck test coverage ci

install:
	$(POETRY) install

run:
	$(POETRY) run log-analyzer --config config.json

example:
	$(POETRY) run log-analyzer --config examples/config.json

lint:
	$(POETRY) run ruff check .

format:
	$(POETRY) run black .
	$(POETRY) run isort .

format-check:
	$(POETRY) run black --check .
	$(POETRY) run isort --check-only .

typecheck:
	$(POETRY) run mypy

test:
	$(POETRY) run pytest

coverage:
	$(POETRY) run pytest --cov=log_analyzer --cov-report=term-missing

ci: lint format-check typecheck test
