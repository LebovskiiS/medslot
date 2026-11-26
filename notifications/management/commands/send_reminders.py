from django.core.management.base import BaseCommand

from notifications.reminders import due_for_reminder, send_reminder


class Command(BaseCommand):
    help = "Email (and optionally text) patients whose visit is about 24 hours away. Runs hourly."

    def handle(self, *args, **options):
        sent = 0
        for appointment in due_for_reminder():
            send_reminder(appointment)
            sent += 1
        self.stdout.write(f"Sent {sent} reminder(s).")
