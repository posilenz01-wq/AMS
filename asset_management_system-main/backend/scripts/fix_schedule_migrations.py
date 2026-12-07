#!/usr/bin/env python
"""
Script to fix schedule app migration issues related to SLA fields and total_active_time.

This script helps resolve the migration error:
'column "sla_business_hours_only" of relation "schedule_schedule" does not exist'

Usage:
    python manage.py shell < scripts/fix_schedule_migrations.py
"""

import os
import sys
import django
from django.db import connection
from django.db.migrations.recorder import MigrationRecorder

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'asset_management_system.settings')
django.setup()

def main():
    """Main function to fix schedule migrations."""
    print("Checking schedule migrations status...")
    
    # Get applied migrations
    recorder = MigrationRecorder(connection)
    applied_migrations = set(
        (app, name) for app, name in recorder.migration_qs.filter(app='schedule').values_list('app', 'name')
    )
    
    # Check if problematic migrations are already applied
    problematic_migrations = [
        ('schedule', '0014_modify_schedule_sla_fields'),
        ('schedule', '0015_modify_activity_total_active_time')
    ]
    
    all_applied = all(migration in applied_migrations for migration in problematic_migrations)
    none_applied = all(migration not in applied_migrations for migration in problematic_migrations)
    
    if all_applied:
        print("The problematic migrations are already applied. No action needed.")
        return
    
    if none_applied:
        print("The problematic migrations haven't been applied yet.")
        print("You can now run migrations normally with:")
        print("python manage.py migrate")
        return
    
    # Some migrations are applied, some are not
    print("Some of the problematic migrations are applied, but not all.")
    print("You need to fake the remaining migrations:")
    
    for migration in problematic_migrations:
        if migration not in applied_migrations:
            app, name = migration
            print(f"python manage.py migrate {app} {name} --fake")
    
    print("\nAfter faking these migrations, you can continue with normal migrations:")
    print("python manage.py migrate")

if __name__ == "__main__":
    main()