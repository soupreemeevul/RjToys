import sqlite3
from contextlib import closing

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = "Refresh backup.sqlite3 in the gallery data directory using SQLite's live backup API."

    def handle(self, *args, **options):
        destination = settings.DATA_DIR / "backup.sqlite3"
        connection.ensure_connection()
        with closing(sqlite3.connect(destination)) as snapshot:
            destination.chmod(0o600)
            connection.connection.backup(snapshot)
        self.stdout.write(f"Snapshot ready: {destination}. Copy it off this machine.")
