"""Database restore management command (supports SQLite and PostgreSQL psql)."""

import shutil
import subprocess
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connections


class Command(BaseCommand):
    help = "Restore the database from a backup file."

    def add_arguments(self, parser: object) -> None:
        parser.add_argument("backup_path", type=str, help="Path to the backup file.")

    def handle(self, *args: object, **options: object) -> None:
        src = Path(str(options["backup_path"]))
        if not src.exists():
            raise CommandError(f"Backup file not found: {src}")

        db = settings.DATABASES["default"]
        engine = db["ENGINE"]

        if "sqlite3" in engine:
            dest = Path(str(db["NAME"]))
            connections.close_all()
            shutil.copy2(src, dest)
            self.stdout.write(self.style.SUCCESS(f"Database restored from: {src}"))
            return

        if "postgresql" in engine:
            cmd = [
                "psql",
                "-h",
                str(db.get("HOST") or "localhost"),
                "-p",
                str(db.get("PORT") or "5432"),
                "-U",
                str(db.get("USER") or "postgres"),
                "-d",
                str(db["NAME"]),
                "-f",
                str(src),
            ]
            env = {"PGPASSWORD": str(db.get("PASSWORD") or "")}
            subprocess.run(cmd, env=env, check=True)
            self.stdout.write(self.style.SUCCESS(f"Postgres restored from: {src}"))
            return

        raise CommandError(f"Unsupported database engine for restore: {engine}")
