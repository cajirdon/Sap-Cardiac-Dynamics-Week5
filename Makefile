PYTHON ?= python3

.PHONY: eval
eval:
	$(PYTHON) -B -m unittest discover -s tests -v
	$(PYTHON) -B evals/replay.py
