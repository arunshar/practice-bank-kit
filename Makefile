.PHONY: help install install-banks lint format types test gates gates-all index index-all check check-all

PYTHON ?= python3
# The bank that gates and index work on. The default is the bank/ folder of this repository.
BANK ?= .
# The time limit in seconds for the tests of one question.
TIMEOUT ?= 60

help:
	@echo "make install        install the package and the development tools"
	@echo "make lint           check the style"
	@echo "make format         fix the style"
	@echo "make types          check the types"
	@echo "make test           run the tests with coverage"
	@echo "make gates          check every question of bank/ and its INDEX.md"
	@echo "make gates-all      check bank/ and every bank in companies/"
	@echo "make gates BANK=companies/google   check one company bank"
	@echo "make gates TIMEOUT=180             allow each question more time on a slow machine"
	@echo "make index          write INDEX.md"
	@echo "make index-all      write the INDEX.md of every bank"
	@echo "make install-banks  also install what the company banks need (numpy)"
	@echo "make check          run lint, types, test and gates"
	@echo "make check-all      run lint, types, test and gates-all"

install:
	$(PYTHON) -m pip install -e ".[dev]"

install-banks:
	$(PYTHON) -m pip install -e ".[dev,banks]"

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
	$(PYTHON) -m practicebank --bank $(BANK) gates --timeout $(TIMEOUT)
	$(PYTHON) -m practicebank --bank $(BANK) index --check

gates-all:
	$(PYTHON) -m practicebank --all-banks gates --timeout $(TIMEOUT)
	$(PYTHON) -m practicebank --all-banks index --check

index:
	$(PYTHON) -m practicebank --bank $(BANK) index

index-all:
	$(PYTHON) -m practicebank --all-banks index

check: lint types test gates

check-all: lint types test gates-all
