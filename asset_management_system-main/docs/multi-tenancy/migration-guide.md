# Migration Guide - Multi-Tenant Database Operations

## Table of Contents

1. [Migration Strategy Overview](#migration-strategy-overview)
2. [Single Tenant Migrations](#single-tenant-migrations)
3. [Multi-Tenant Migrations](#multi-tenant-migrations)
4. [Migration Safety & Best Practices](#migration-safety--best-practices)
5. [Rollback Procedures](#rollback-procedures)
6. [Advanced Migration Scenarios](#advanced-migration-scenarios)

---

## Migration Strategy Overview

### Database Architecture

The multi-tenant system uses a **database-per-tenant** architecture:

- **Admin Database**: Contains tenant metadata, admin users, provisioning state
- **Tenant Databases**: One per client organization, contains business data

### Migration Types

1. **Admin Migrations**: Applied to the central admin database
2. **Tenant Migrations**: Applied to each individual tenant database
3. **Mixed Migrations**: Require coordination between admin and tenant databases

### Migration Flow

```mermaid
graph TB
    Dev[Developer Creates Migration] --> AdminDB[Admin Database Migration]
    AdminDB --> TenantMigrations[Tenant Database Migrations]
    TenantMigrations --> MultiTenant[Multi-Tenant Migration Command]
    MultiTenant --> Validation[Validate & Test]
    Validation --> Production[Production Deployment]
```

---

## Single Tenant Migrations

### 1. Creating Tenant-Specific Migrations

#### Standard Django Migration
```bash
# Create migration for tenant-specific app
python manage.py ams_makemigrations --tenant <tenant-uuid>  assets --name add_asset_warranty_field

# This creates: apps/assets/migrations/0005_add_asset_warranty_field.py
```

#### Migration File Example
```python
# apps/assets/migrations/0005_add_asset_warranty_field.py
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [
        ('assets', '0004_asset_barcode_field'),
    ]

    operations = [
        migrations.AddField(
            model_name='asset',
            name='warranty_expiry_date',
            field=models.DateField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='asset',
            name='warranty_provider',
            field=models.CharField(max_length=100, blank=True),
        ),
    ]
```

### 2. Applying to Specific Tenant

```bash
# Apply migration to specific tenant
python manage.py ams_migrate --tenant <tenant-uuid>

# Apply specific migration
python manage.py ams_migrate --tenant <tenant-uuid> assets 0005

# Check migration status for tenant
python manage.py ams_showmigrations --tenant <tenant-uuid>
```

### 3. Testing Single Tenant Migration

```python
# Test migration on development tenant
from apps.multi_tenancy.tenant_context import tenant_context
from django.core.management import call_command

def test_tenant_migration():
    test_tenant_id = "your-test-tenant-uuid"
    
    with tenant_context(test_tenant_id):
        # Apply migration
        call_command('migrate', 'assets', '0005')
        
        # Verify schema changes
        from django.db import connection
        cursor = connection.cursor()
        cursor.execute("SELECT column_name FROM information_schema.columns WHERE table_name='assets_asset'")
        columns = [row[0] for row in cursor.fetchall()]
        
        assert 'warranty_expiry_date' in columns
        assert 'warranty_provider' in columns
        
        print("✅ Migration applied successfully")
```

---

## Multi-Tenant Migrations

### 1. Mass Migration Command

#### Apply to All Active Tenants
```bash
# Run migrations on all active tenants
python manage.py ams_migrate_tenants

```

#### Migration Output Example
```
Starting multi-tenant migrations...
📊 Found 15 active tenants

🏢 Migrating tenant: acme-corp (550e8400-e29b-41d4-a716-446655440000)
  ✅ Acquiring migration lock (timeout: 20 minutes)
  🔄 Running migrations for assets app
  ✅ Applied assets.0005_add_asset_warranty_field
  🔓 Released migration lock
  ⏱️  Completed in 45 seconds

🏢 Migrating tenant: techstartup (660e8400-e29b-41d4-a716-446655440000)
  ✅ Acquiring migration lock
  🔄 Running migrations for assets app  
  ✅ Applied assets.0005_add_asset_warranty_field
  🔓 Released migration lock
  ⏱️  Completed in 32 seconds

📈 Migration Summary:
  - Total tenants processed: 15
  - Successful migrations: 15
  - Failed migrations: 0
  - Total time: 8m 45s
```

### 2. Migration Locking Mechanism

#### How Locks Work
- Each tenant has a migration lock to prevent concurrent migrations
- Locks have configurable timeout (default: 20 minutes)
- Expired locks are automatically released
- Failed migrations release locks immediately

#### Lock Management
```python
# Manual lock management (emergency use)
from apps.multi_tenancy.models import ClientOrganization

# Check lock status
tenant = ClientOrganization.objects.get(slug='acme-corp')
print(f"Migration locked: {tenant.is_migration_locked()}")

# Force lock release (use with caution)
tenant.release_migration_lock()

# Acquire lock manually
success = tenant.acquire_migration_lock(timeout_minutes=30)
```

---

## Migration Safety & Best Practices

### 1. Pre-Migration Checklist

#### Development Environment
- [ ] Migration tested on development tenant
- [ ] Schema changes validated
- [ ] Data integrity verified
- [ ] Performance impact assessed
- [ ] Rollback plan prepared

#### Staging Environment  
- [ ] Full tenant dataset migrated successfully
- [ ] Application functionality tested
- [ ] API endpoints verified
- [ ] Background tasks working
- [ ] Performance benchmarks met

#### Production Readiness
- [ ] Backup strategy confirmed
- [ ] Downtime window scheduled
- [ ] Rollback procedure tested
- [ ] Team communication plan ready
- [ ] Monitoring alerts configured

### 2. Safe Migration Patterns

#### Backward Compatible Changes
```python
# ✅ Good - Backward compatible
class Migration(migrations.Migration):
    operations = [
        # Add nullable field
        migrations.AddField(
            model_name='asset',
            name='warranty_expiry_date',
            field=models.DateField(blank=True, null=True),
        ),
        # Add new table
        migrations.CreateModel(
            name='AssetWarranty',
            fields=[
                ('id', models.AutoField(primary_key=True)),
                ('asset', models.ForeignKey('Asset', on_delete=models.CASCADE)),
                ('provider', models.CharField(max_length=100)),
            ],
        ),
    ]
```

#### Risky Migration Patterns
```python
# ❌ Dangerous - Not backward compatible
class Migration(migrations.Migration):
    operations = [
        # Removing field (data loss)
        migrations.RemoveField(
            model_name='asset',
            name='old_field',
        ),
        # Making field non-nullable without default
        migrations.AlterField(
            model_name='asset', 
            name='required_field',
            field=models.CharField(max_length=100, null=False),
        ),
    ]
```

### 3. Data Migration Best Practices

#### Large Data Migrations
```python
# Use batch processing for large datasets
from django.db import migrations
from django.db.models import Q

def migrate_asset_data(apps, schema_editor):
    Asset = apps.get_model('assets', 'Asset')
    
    batch_size = 1000
    total_processed = 0
    
    while True:
        # Process in batches to avoid memory issues
        assets = Asset.objects.filter(
            migrated=False
        )[:batch_size]
        
        if not assets:
            break
            
        asset_ids = []
        for asset in assets:
            # Transform data
            asset.new_field = transform_old_data(asset.old_field)
            asset.migrated = True
            asset_ids.append(asset.id)
        
        # Bulk update for performance
        Asset.objects.bulk_update(assets, ['new_field', 'migrated'])
        total_processed += len(assets)
        
        print(f"Processed {total_processed} assets...")

class Migration(migrations.Migration):
    operations = [
        migrations.RunPython(migrate_asset_data, reverse_code=migrations.RunPython.noop),
    ]
```

### 4. Migration Monitoring

#### Real-time Monitoring
```python
# Management command to monitor migrations
class Command(BaseCommand):
    def handle(self, *args, **options):
        active_tenants = ClientOrganization.objects.filter(
            migration_locked=True
        ).select_related('infra_provider')
        
        for tenant in active_tenants:
            lock_duration = timezone.now() - tenant.migration_locked_at
            
            self.stdout.write(
                f"🔒 {tenant.name}: Migration running for {lock_duration}"
            )
            
            if lock_duration.total_seconds() > 1800:  # 30 minutes
                self.stdout.write(
                    self.style.ERROR(f"⚠️  Long running migration: {tenant.name}")
                )
```

---

## Rollback Procedures

### 1. Single Tenant Rollback

#### Immediate Rollback
```bash
# Rollback to previous migration
python manage.py ams_migrate --tenant <uuid> assets 0004

# Rollback to specific migration by name
python manage.py ams_migrate --tenant <uuid> assets zero  # Complete rollback

# Check current migration status
python manage.py ams_showmigrations --tenant <uuid>
```

#### Data-Safe Rollback
```python
# Create rollback migration for data preservation
class Migration(migrations.Migration):
    dependencies = [
        ('assets', '0005_add_asset_warranty_field'),
    ]

    operations = [
        # Copy data before removing field
        migrations.RunPython(
            code=copy_warranty_data_to_backup_table,
            reverse_code=restore_warranty_data_from_backup
        ),
        
        # Remove field safely
        migrations.RemoveField(
            model_name='asset',
            name='warranty_expiry_date',
        ),
    ]
```

### 2. Multi-Tenant Rollback

#### Emergency Rollback
```bash
# Rollback all tenants to specific migration
python manage.py ams_rollback_tenants --to-migration assets.0004

# Rollback with confirmation prompts
python manage.py ams_rollback_tenants --interactive --to-migration assets.0004

# Rollback specific tenants only
python manage.py ams_rollback_tenants \
    --tenant-ids uuid1,uuid2 \
    --to-migration assets.0004
```

#### Selective Rollback
```python
# Rollback script with validation
def safe_tenant_rollback():
    failed_tenants = []
    
    target_migration = 'assets.0004'
    tenants_to_rollback = ClientOrganization.objects.filter(
        provisioning_status='completed',
        is_active=True
    )
    
    for tenant in tenants_to_rollback:
        try:
            with tenant_context(tenant.id):
                # Validate rollback safety
                if not can_safely_rollback(target_migration):
                    print(f"⚠️  Skipping {tenant.name}: Not safe to rollback")
                    continue
                
                # Perform rollback
                call_command('migrate', 'assets', '0004')
                print(f"✅ Rolled back {tenant.name}")
                
        except Exception as e:
            failed_tenants.append((tenant.name, str(e)))
            print(f"❌ Failed to rollback {tenant.name}: {e}")
    
    return failed_tenants
```

### 3. Database Restoration

#### Point-in-Time Recovery
```bash
# Restore tenant database from backup
python manage.py restore_tenant_db \
    --tenant-id <uuid> \
    --backup-timestamp "2023-10-28 14:30:00" \
    --confirm-data-loss

# Verify restoration
python manage.py verify_tenant_db --tenant-id <uuid>

# Update tenant migration state
python manage.py reset_migration_state \
    --tenant-id <uuid> \
    --to-migration assets.0004
```

---

## Advanced Migration Scenarios


### 1. Schema Evolution Migrations

#### Scenario: Major Model Restructuring
```python
# Multi-phase migration for breaking changes

# Phase 1: Add new fields (backward compatible)
class Migration(migrations.Migration):
    operations = [
        migrations.AddField(
            model_name='asset',
            name='asset_metadata',
            field=models.JSONField(default=dict),
        ),
        migrations.AddField(
            model_name='asset',
            name='migration_phase',
            field=models.IntegerField(default=0),
        ),
    ]

# Phase 2: Migrate data (deployed separately)
class Migration(migrations.Migration):
    def migrate_to_new_structure(apps, schema_editor):
        Asset = apps.get_model('assets', 'Asset')
        
        for asset in Asset.objects.filter(migration_phase=0):
            # Transform old structure to new
            asset.asset_metadata = {
                'old_category': asset.category,
                'old_status': asset.status,
                'migrated_at': timezone.now().isoformat()
            }
            asset.migration_phase = 1
            asset.save()
    
    operations = [
        migrations.RunPython(migrate_to_new_structure),
    ]

# Phase 3: Remove old fields (final deployment)
class Migration(migrations.Migration):
    operations = [
        migrations.RemoveField(model_name='asset', name='category'),
        migrations.RemoveField(model_name='asset', name='status'),
        migrations.RemoveField(model_name='asset', name='migration_phase'),
    ]
```

---

## Migration Command Reference

### Core Commands

```bash
# Create migrations
python manage.py ams_makemigrations [app_label]

# Apply migrations to single tenant
python manage.py ams_migrate --tenant <uuid> [app_label] [migration_name]

# Apply migrations to all tenants
python manage.py ams_migrate_tenants [--parallel] [--app app_label]

# Show migration status
python manage.py ams_showmigrations --tenant <uuid>

# Permission sync after migrations
python manage.py ams_permission_sync --tenant <uuid>
```

---

*For implementation examples and code patterns, see the [Developer Guide](./developer-guide.md).*