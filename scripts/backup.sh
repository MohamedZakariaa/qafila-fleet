#!/usr/bin/env bash
set -euo pipefail

# Daily database backup script for Cron
python manage.py backup_db
