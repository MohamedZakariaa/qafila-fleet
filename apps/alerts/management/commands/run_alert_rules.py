"""Cron-friendly management command to evaluate alert rules across active tenants."""

from django.core.management.base import BaseCommand

from apps.alerts.services import run_alerts_for_company
from apps.tenants.models import Company


class Command(BaseCommand):
    help = "Run daily alert rules engine across all active tenant companies."

    def handle(self, *args: object, **options: object) -> None:
        total = 0
        for company in Company.objects.filter(is_active=True):
            created = run_alerts_for_company(company)
            total += created
            self.stdout.write(f"{company.slug}: {created} new alert(s)")
        self.stdout.write(self.style.SUCCESS(f"Done. Total new alerts: {total}"))
