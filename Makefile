PYTHON ?= venv/bin/python

# Some macOS wheels bundle OpenMP with scikit-learn instead of installing it globally.
# Scope the library path to these commands. No shell profile changes are needed.
ifeq ($(shell uname -s),Darwin)
SKLEARN_OMP := $(wildcard venv/lib/python*/site-packages/sklearn/.dylibs/libomp.dylib)
ifneq ($(SKLEARN_OMP),)
export DYLD_LIBRARY_PATH := $(abspath $(dir $(firstword $(SKLEARN_OMP))))$(if $(DYLD_LIBRARY_PATH),:$(DYLD_LIBRARY_PATH))
endif
endif

.PHONY: uplift test
uplift:
	$(PYTHON) -m src.uplift

test:
	$(PYTHON) -m unittest discover -s tests -v

.PHONY: snapshot app
snapshot:
	$(PYTHON) -m src.snapshot

app:
	$(PYTHON) -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.headless true

.PHONY: data warehouse verify
data:
	$(PYTHON) -m src.data --download

warehouse: data
	test -f warehouse/profiles.yml || cp warehouse/profiles.example.yml warehouse/profiles.yml
	.venv/bin/python -m src.warehouse
	.venv/bin/dbt build --project-dir warehouse --profiles-dir warehouse --target local

verify: warehouse
	$(PYTHON) -m src.experiment
	$(PYTHON) -m src.snapshot --check
	$(PYTHON) -m unittest discover -s tests -v
