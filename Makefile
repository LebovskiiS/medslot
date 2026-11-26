.PHONY: install run test lint semgrep seed

install:
	pip install -r requirements-dev.txt

run:
	python manage.py migrate
	python manage.py runserver

test:
	python manage.py test

lint:
	ruff check .

semgrep:
	semgrep scan --config .semgrep.yml --metrics=off

seed:
	python manage.py migrate
	python manage.py seed_demo --password "$${DEMO_PASSWORD:?set DEMO_PASSWORD}"
