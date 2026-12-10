"""Database backup management command (supports SQLite and PostgreSQL pg_dump)."""

import shutil
import subprocess
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone


class Command(BaseCommand):
    help = "Create a timestamped database backup file."

    def add_arguments(self, parser: object) -> None:
        parser.add_argument(
            "--output",
            type=str,
            default="",
            help="Optional output path for the backup file.",
        )

    def handle(self, *args: object, **options: object) -> None:
        db = settings.DATABASES["default"]
        engine = db["ENGINE"]
        out_opt = str(options.get("output") or "").strip()
        ts = timezone.localtime().strftime("%Y%m%d_%H%M%S")

        if "sqlite3" in engine:
            src = Path(str(db["NAME"]))
            if not src.exists():
                raise CommandError(f"SQLite database not found: {src}")
            dest = (
                Path(out_opt)
                if out_opt
                else Path(settings.BASE_DIR) / "backups" / f"db_{ts}.sqlite3"
            )
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            self.stdout.write(self.style.SUCCESS(f"Backup created: {dest}"))
            return

        if "postgresql" in engine:
            dest = (
                Path(out_opt) if out_opt else Path(settings.BASE_DIR) / "backups" / f"db_{ts}.sql"
            )
            dest.parent.mkdir(parents=True, exist_ok=True)
            cmd = [
                "pg_dump",
                "-h",
                str(db.get("HOST") or "localhost"),
                "-p",
                str(db.get("PORT") or "5432"),
                "-U",
                str(db.get("USER") or "postgres"),
                "-f",
                str(dest),
                str(db["NAME"]),
            ]
            env = {"PGPASSWORD": str(db.get("PASSWORD") or "")}
            subprocess.run(cmd, env=env, check=True)
            self.stdout.write(self.style.SUCCESS(f"Postgres backup created: {dest}"))
            return

        raise CommandError(f"Unsupported database engine for backup: {engine}")
