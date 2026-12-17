.PHONY: test build deploy dev-web replay
PYTHON := $(if $(wildcard .venv/Scripts/python.exe),.venv/Scripts/python.exe,$(if $(wildcard .venv/bin/python),.venv/bin/python,python3))
test:
	$(PYTHON) -m pytest -q
replay:
	$(PYTHON) -m scripts.replay
build:
	sam build
	npm --prefix web run build
deploy: build
	sam deploy
dev-web:
	npm --prefix web run dev

.PHONY: local connect-bot
local:
	$(PYTHON) -m scripts.local
connect-bot:
	$(PYTHON) -m scripts.bot_setup

.PHONY: telegram
telegram:
	$(PYTHON) -m scripts.telegram_local
