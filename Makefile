.PHONY: help install lint format types test gates index check

PYTHON ?= python3

help:
	@echo "make install  install the package and the development tools"
	@echo "make lint     check the style"
	@echo "make format   fix the style"
	@echo "make types    check the types"
	@echo "make test     run the tests with coverage"
	@echo "make gates    check every question and INDEX.md"
	@echo "make index    write INDEX.md"
	@echo "make check    run lint, types, test and gates"

install:
	$(PYTHON) -m pip install -e ".[dev]"

lint:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .

format:
	$(PYTHON) -m ruff check --fix .
	$(PYTHON) -m ruff format .

types:
	$(PYTHON) -m mypy

test:
	$(PYTHON) -m pytest --cov --cov-report=term-missing

gates:
	$(PYTHON) -m practicebank gates
	$(PYTHON) -m practicebank index --check

index:
	$(PYTHON) -m practicebank index

check: lint types test gates
