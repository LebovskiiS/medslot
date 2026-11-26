import os
import subprocess

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone


class Command(BaseCommand):
    help = "Dump the PostgreSQL database to a gzip file (run nightly from cron on the DB host)."

    def add_arguments(self, parser):
        parser.add_argument("--output", help="Target file. Default: BACKUP_DIR/medslot-<timestamp>.sql.gz")

    def handle(self, *args, **options):
        db = settings.DATABASES["default"]
        if "postgresql" not in db["ENGINE"]:
            raise CommandError("backup_db only supports PostgreSQL")

        target = options["output"] or os.path.join(
            settings.BACKUP_DIR, f"medslot-{timezone.now():%Y%m%d-%H%M%S}.sql.gz"
        )
        env = {**os.environ, "PGPASSWORD": db["PASSWORD"]}
        subprocess.run(
            f"pg_dump --no-owner -h {db['HOST']} -p {db['PORT']} -U {db['USER']} {db['NAME']} | gzip > {target}",
            shell=True,
            check=True,
            env=env,
        )
        self.stdout.write(self.style.SUCCESS(f"Backup written to {target}"))
