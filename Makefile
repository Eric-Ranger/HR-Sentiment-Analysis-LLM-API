.PHONY: venv run lint

venv:
	python -m venv .venv && . .venv/bin/activate && pip install -U pip && pip install -r requirements.txt

run:
	python -m hr_insights.cli data.xlsx

lint:
	python -m compileall src
