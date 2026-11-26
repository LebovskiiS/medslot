# Medslot

Online appointment booking for outpatient clinics. Patients find a doctor, pick a free slot and get a reminder the day before. Reception staff see the day's schedule, look patients up when they call, and mark visits as seen or no-show. Clinic managers get load and no-show reports.

All data in this repository and in `seed_demo` is synthetic.

## Stack

- Python 3.12, Django 5.2
- PostgreSQL in production, SQLite for local development and tests
- Medpay for card payments (signed webhooks), an SMS gateway for text reminders

## Layout

| App | What it does |
| --- | --- |
| `accounts` | Patient sign-up and profile, login, clinic switcher for staff |
| `clinics` | Clinics, specialties, doctors, staff memberships, doctor search |
| `appointments` | Slots, booking and cancelling, reception dashboard, patient search, reports, JSON API for the embeddable widget |
| `billing` | Payments and the Medpay webhook |
| `notifications` | Reminder emails and SMS, signed one-click cancel links |
| `core` | Shared decorators, template tags, test factories, ops commands (`backup_db`, `seed_demo`) |

Settings live in `config/settings/`: `base.py` (shared), `dev.py`, `test.py`, `prod.py`. `manage.py` uses `dev` by default and `test` for `manage.py test`; production sets `DJANGO_SETTINGS_MODULE=config.settings.prod` (see `.env.example`).

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python manage.py migrate
DEMO_PASSWORD=choose-something python manage.py seed_demo --password "$DEMO_PASSWORD"
python manage.py runserver
```

`seed_demo` creates three clinics, twelve doctors with two weeks of slots, 40 patients (`patient000` ... `patient039`) and one reception account per clinic (`front-<clinic-slug>`).

## Tests and checks

```bash
python manage.py test
ruff check .
semgrep scan --config .semgrep.yml --metrics=off
```

CI (`.github/workflows/ci.yml`) runs ruff, `manage.py check`, the migration check and the test suite on every push and pull request. The Semgrep job runs too but is non-blocking for now.

## Scheduled jobs

| Command | Schedule | Notes |
| --- | --- | --- |
| `send_reminders` | hourly | Emails (and texts, if `SMS_API_URL` is set) patients whose visit is 23-25 hours away |
| `backup_db` | nightly, on the DB host | `pg_dump` to `BACKUP_DIR` |
