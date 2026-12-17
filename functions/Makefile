ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..)
build-Telegram build-Advisor build-Scheduler build-Dashboard:
	uv run --python 3.12 python "$(ROOT)/scripts/package_lambda.py" "$(ARTIFACTS_DIR)" "$(subst build-,,$@)"
