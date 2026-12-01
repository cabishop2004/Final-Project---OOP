# Congress Stock Tracker
# Run from the project root. Every rule uses the tools in requirements-dev.txt.

PYTHON = python3
PACKAGES = congress_tracker tracker.py
STYLE_CHECK = flake8 --count --show-source --statistics
STYLE_FIX = autopep8 --in-place --aggressive --aggressive
TYPE_CHECK = mypy
TEST = $(PYTHON) -m pytest --verbose
COVERAGE = --cov=congress_tracker --cov=tracker --cov-report=term-missing --cov-fail-under=100
DOC_DIR = docs/api
UML_DIR = uml
PLANTUML = java -jar ~/plantuml.jar
UMLFILES = $(wildcard ./uml/*.puml)
IMAGE = congress-tracker

.PHONY: help run check-style fix-style check-types run-test run-whole-program \
	run-test-coverage create-docs create-uml check-all docker-build docker-run \
	docker-test clean

help:
	@echo "run                  start the tracker"
	@echo "check-style          flake8 on source and tests"
	@echo "fix-style            autopep8 on source and tests"
	@echo "check-types          mypy --strict on source and tests"
	@echo "run-test             all tests (unit + whole program)"
	@echo "run-whole-program    only the whole-program tests"
	@echo "run-test-coverage    tests with coverage report (must be 100%)"
	@echo "create-docs          pdoc HTML docs into docs/api"
	@echo "create-uml           PlantUML diagrams into uml/"
	@echo "check-all            style, types and coverage"
	@echo "docker-build         build the Docker image"
	@echo "docker-run           run the tracker in Docker"
	@echo "docker-test          run check-all in Docker"
	@echo "clean                remove generated files"

run:
	$(PYTHON) tracker.py

check-style:
	$(STYLE_CHECK) $(PACKAGES) tests

fix-style:
	$(STYLE_FIX) --recursive $(PACKAGES) tests

check-types:
	$(TYPE_CHECK) $(PACKAGES) tests

run-test:
	$(TEST) tests

run-whole-program:
	$(TEST) tests/test_whole_program.py

run-test-coverage:
	$(TEST) $(COVERAGE) tests

create-docs:
	mkdir -p $(DOC_DIR)
	$(PYTHON) -m pdoc -o $(DOC_DIR) congress_tracker
	rm -f $(DOC_DIR)/.gitignore
	@echo "html docs created and saved in $(DOC_DIR)"

create-uml:
ifeq ($(shell which java), )
	$(error "No java found in $(PATH). Install java to run plantuml")
endif
ifeq ($(wildcard ~/plantuml.jar), )
	@echo "Downloading plantuml.jar in home folder..."
	curl -L -o ~/plantuml.jar https://sourceforge.net/projects/plantuml/files/plantuml.jar/download
	sudo apt install graphviz
endif
	@echo "Creating UML diagrams..."
	@for umlfile in $(UMLFILES); do \
		echo "Processing $$umlfile..."; \
		$(PLANTUML) $$umlfile; \
	done
	@echo "UML diagrams created and saved in $(UML_DIR) folder"

check-all: check-style check-types run-test-coverage

docker-build:
	docker build -t $(IMAGE) .

docker-run: docker-build
	docker run --rm -it $(IMAGE)

docker-test: docker-build
	docker run --rm $(IMAGE) make check-all

clean:
	rm -rf .pytest_cache .mypy_cache .hypothesis .coverage htmlcov
	rm -rf `find . -type d -name __pycache__`
