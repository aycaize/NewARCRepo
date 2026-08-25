# ARC Prize 2026 — ARC-AGI-3 local dev workflow.
#
# Five commands cover the whole loop:
#   make setup        # one-time: venv + arc-agi + clone framework
#   make play-local   # fast inner loop: run agent/my_agent.py on a real game
#   make pull-sample  # fetch the official Stochastic Goose sample for reference
#   make submit       # build notebook from agent/my_agent.py + push to Kaggle
#   make status       # tail the latest Kaggle run

PYTHON          ?= python3.12
VENV            := .venv
VENV_PY         := $(VENV)/bin/python
VENV_PIP        := $(VENV)/bin/pip
# Read the project-local token at recipe time and expose it as KAGGLE_API_TOKEN
# (the only env var the modern Kaggle CLI honours for token auth).
KAGGLE          := KAGGLE_API_TOKEN=$$(cat .kaggle/access_token) $(VENV)/bin/kaggle
FRAMEWORK_REPO  := https://github.com/arcprize/ARC-AGI-3-Agents.git
FRAMEWORK_DIR   := vendor/ARC-AGI-3-Agents
COMP_SLUG       := arc-prize-2026-arc-agi-3
GAME            ?=
STEPS           ?= 200
DUCK_DIR        := vendor/duck-harness/ARC3-Inference
DUCK_UV         := $(abspath $(VENV)/bin/uv)
DUCK_USERNAME   ?= $(shell $(VENV_PY) -c "import json; print(json.load(open('notebooks/kernel-metadata.json'))['id'].split('/')[0])")
DUCK_RUN_NAME   ?= duck-v44
DUCK_LOG_DIR    ?= $(abspath logs/v44/duck-dry-run)

.PHONY: help setup play-local pull-sample notebook submit status verify-local duck-setup duck-package duck-push duck-status rag-analyze clean _check-kaggle

_check-kaggle:
	@if [ ! -s .kaggle/access_token ]; then \
	    echo "ERROR: .kaggle/access_token is missing or empty."; \
	    echo "       Generate a token at https://www.kaggle.com/settings (API → Create New Token)"; \
	    echo "       and save it as a one-line file at: $(PWD)/.kaggle/access_token"; \
	    exit 1; \
	fi

help:
	@awk 'BEGIN{FS=":.*##"} /^[a-zA-Z_-]+:.*##/ {printf "  %-15s %s\n",$$1,$$2}' $(MAKEFILE_LIST)
	@echo ""
	@echo "Vars: PYTHON=$(PYTHON)  GAME=$(GAME)  STEPS=$(STEPS)"

setup: ## One-time install: venv, arc-agi, kaggle CLI, clone framework
	$(PYTHON) -m venv $(VENV)
	$(VENV_PIP) install --upgrade pip
	$(VENV_PIP) install "arc-agi>=0.9.6" "kaggle>=2.2" python-dotenv pandas pyarrow
	@if [ ! -d "$(FRAMEWORK_DIR)/.git" ]; then \
	    mkdir -p vendor && git clone --depth 1 $(FRAMEWORK_REPO) $(FRAMEWORK_DIR); \
	else \
	    git -C $(FRAMEWORK_DIR) pull --ff-only; \
	fi
	@# Slim agents/__init__.py so we don't need langgraph/langsmith/smolagents/etc.
	@# (Same trick the official Stochastic Goose sample uses on Kaggle.)
	@$(VENV_PY) scripts/slim_framework.py
	@echo ""
	@echo "Setup complete. Try:  make play-local"

play-local: ## Run agent/my_agent.py against ALL games (or GAME=ls20 for a single one)
	$(VENV_PY) scripts/play_local.py $(if $(GAME),--game $(GAME)) --max-steps $(STEPS)

verify-local: ## Quick smoke test: 50 steps on ls20 + vc33 only
	$(VENV_PY) scripts/play_local.py --game ls20,vc33 --max-steps 50

list-games: ## Show all available games
	$(VENV_PY) scripts/play_local.py --list

pull-sample: _check-kaggle ## Download the official Stochastic Goose sample notebook for reference
	mkdir -p reference/stochastic-goose
	$(KAGGLE) kernels pull inversion/arc3-sample-submission-stochastic-goose \
	    -p reference/stochastic-goose -m
	@echo "Open reference/stochastic-goose/*.ipynb for the canonical pattern."

notebook: ## Splice agent/my_agent.py into notebooks/submission.ipynb
	$(VENV_PY) scripts/build_notebook.py

submit: notebook _check-kaggle ## Build notebook and push to Kaggle (one-line submission)
	@grep -q REPLACE_WITH_YOUR_USERNAME notebooks/kernel-metadata.json && { \
	    echo "ERROR: edit notebooks/kernel-metadata.json and replace REPLACE_WITH_YOUR_USERNAME"; \
	    exit 1; } || true
	$(KAGGLE) kernels push -p notebooks/
	@echo ""
	@echo "Pushed. Track it with:  make status"

status: _check-kaggle ## Show the status of your most recent Kaggle kernel run
	@KERNEL_ID=$$(python3 -c "import json; print(json.load(open('notebooks/kernel-metadata.json'))['id'])"); \
	$(KAGGLE) kernels status $$KERNEL_ID

duck-setup: ## Install the published Duck/TAAF base dependencies (no model download)
	@test -f "$(DUCK_DIR)/Makefile" || { \
		echo "ERROR: vendor/duck-harness is missing."; \
		echo "       Clone https://github.com/Tufalabs/duck-harness there first."; \
		exit 1; \
	}
	@test -x "$(DUCK_UV)" || $(VENV_PIP) install uv
	cd "$(DUCK_DIR)" && "$(DUCK_UV)" sync --locked

duck-package: _check-kaggle ## Build v44 Duck Kaggle bundles locally; upload nothing
	@test -x "$(DUCK_DIR)/.venv/bin/python" || { echo "ERROR: run 'make duck-setup' first."; exit 1; }
	PATH="$(abspath $(DUCK_DIR)/.venv/bin):$$PATH" \
	KAGGLE_API_TOKEN=$$(cat .kaggle/access_token) \
	MPLCONFIGDIR="$(abspath logs/v44/matplotlib-cache)" \
	$(MAKE) -C "$(DUCK_DIR)" kaggle-duck \
		UV="$(DUCK_UV)" KAGGLE_USERNAME="$(DUCK_USERNAME)" \
		RUN_NAME="$(DUCK_RUN_NAME)" KAGGLE_KERNEL_SLUG="$(DUCK_RUN_NAME)" \
		KAGGLE_DATASET_REF="$(DUCK_USERNAME)/taaf-$(DUCK_RUN_NAME)-source" \
		KAGGLE_MAKE_SHARE_VERSION=true KAGGLE_DRY_RUN=true \
		EXPERIMENTS_DIR="$(DUCK_LOG_DIR)"

duck-push: _check-kaggle ## Upload private v44 Duck source dataset and Kaggle notebook
	@test -x "$(DUCK_DIR)/.venv/bin/python" || { echo "ERROR: run 'make duck-setup' first."; exit 1; }
	PATH="$(abspath $(DUCK_DIR)/.venv/bin):$$PATH" \
	KAGGLE_API_TOKEN=$$(cat .kaggle/access_token) \
	MPLCONFIGDIR="$(abspath logs/v44/matplotlib-cache)" \
	$(MAKE) -C "$(DUCK_DIR)" kaggle-duck \
		UV="$(DUCK_UV)" KAGGLE_USERNAME="$(DUCK_USERNAME)" \
		RUN_NAME="$(DUCK_RUN_NAME)" KAGGLE_KERNEL_SLUG="$(DUCK_RUN_NAME)" \
		KAGGLE_DATASET_REF="$(DUCK_USERNAME)/taaf-$(DUCK_RUN_NAME)-source" \
		KAGGLE_MAKE_SHARE_VERSION=true KAGGLE_DRY_RUN=false \
		EXPERIMENTS_DIR="$(DUCK_LOG_DIR)"

duck-status: _check-kaggle ## Show the v44 Duck Kaggle notebook status
	KAGGLE_API_TOKEN=$$(cat .kaggle/access_token) \
	$(VENV)/bin/kaggle kernels status "$(DUCK_USERNAME)/$(DUCK_RUN_NAME)"

rag-analyze: ## Run v43 analysis and export the v44 success-memory corpus
	$(VENV_PY) scripts/analyze_rag_retrieval.py \
		--success-corpus "$(DUCK_DIR)/inference/agent/rag_success_memory.json"

clean: ## Remove generated artefacts (venv, downloaded games, vendored repos)
	rm -rf $(VENV) vendor environment_files recordings notebooks/submission.ipynb \
	       reference logs.log __pycache__ .pytest_cache
