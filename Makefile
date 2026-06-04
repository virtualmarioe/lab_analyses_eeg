# EEG Research Platform — the single source of truth for common commands.
# Docs/README reference these targets instead of duplicating raw commands.
# All Python runs go through `conda run -n $(ENV)` so no manual activation is
# needed and the same commands work in CI / scripts.

ENV ?= eeg
RUN  = conda run -n $(ENV)
VALIDATE_DIR ?= results/environment_validation

.PHONY: help env env-dev validate validate-offline test compare sysinfo clean

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN{FS=":.*?## "}{printf "  %-16s %s\n", $$1, $$2}'

env:  ## Create the minimal validation env from environment/environment.yml
	mamba env create -f environment/environment.yml

env-dev:  ## Layer interactive/BIDS extras on top of the base env
	mamba env update -f environment/environment-dev.yml

validate:  ## Run validation in conda (synthetic + real-data smoke probe)
	$(RUN) python scripts/validate_environment.py --label conda \
		--output-dir $(VALIDATE_DIR)/conda --real-data

validate-offline:  ## Run validation with the synthetic probe only (no downloads)
	$(RUN) python scripts/validate_environment.py --label conda \
		--output-dir $(VALIDATE_DIR)/conda

test:  ## Run the test suite (includes the comparison positive control)
	$(RUN) pytest -q

compare:  ## Compare conda vs neurodesk validation outputs
	$(RUN) python scripts/compare_validation.py \
		$(VALIDATE_DIR)/conda $(VALIDATE_DIR)/neurodesk

sysinfo:  ## Print MNE system info for the active env
	$(RUN) python -c "import mne; mne.sys_info()"

clean:  ## Remove Python caches
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	rm -rf .pytest_cache .ruff_cache
