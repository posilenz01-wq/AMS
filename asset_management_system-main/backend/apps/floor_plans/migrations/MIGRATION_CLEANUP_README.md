# Floor Plans Migration Cleanup

## Overview
This document explains the migration cleanup process for the floor_plans app after removing unused models and adding company foreign key fields.

## Background
The floor_plans app had two models that were no longer needed:
- `FloorPlanPermission` - Permission management functionality was moved elsewhere
- `FloorPlanAccessLog` - Access logging functionality was moved elsewhere

Additionally, all floor plan models needed company foreign key fields to support multi-tenancy through Django's CompanyManager.

## Migration Files Created

### 0003_add_company_fields_and_cleanup.py
**Purpose**: Remove unused models and add company foreign key fields

**Operations**:
1. **Remove FloorPlanPermission model**:
   - Removes all associated indexes
   - Removes unique constraints
   - Deletes the model

2. **Remove FloorPlanAccessLog model**:
   - Removes all associated indexes
   - Deletes the model

3. **Add company foreign key fields** to:
   - `FloorPlanPolygon`
   - `FloorPlanAssetPosition`
   - `AssetMislocationEvent`
   - `MislocationHighlightingRule`
   - All corresponding historical models

4. **Add indexes** for new company fields for better query performance

**Note**: Company fields are initially nullable to allow for data migration.

### 0004_populate_company_fields.py
**Purpose**: Data migration to populate company fields for existing records

**Operations**:
1. **FloorPlanPolygon**: Gets company from related `floor_plan.company`
2. **FloorPlanAssetPosition**: Gets company from related `floor_plan.company`
3. **AssetMislocationEvent**: Gets company from related `asset.company`
4. **MislocationHighlightingRule**: Left as null (requires manual assignment)

**Reversible**: Includes reverse migration to clear company fields if needed.

### 0005_make_company_fields_required.py
**Purpose**: Make company fields non-nullable after data population

**Operations**:
- Alters all company foreign key fields to remove `null=True`
- Ensures referential integrity for multi-tenancy

## Migration Execution Order

1. **0003_add_company_fields_and_cleanup.py**
   - Removes unused models
   - Adds nullable company fields

2. **0004_populate_company_fields.py**
   - Populates company fields with existing data
   - Ensures no records are left with null company values

3. **0005_make_company_fields_required.py**
   - Makes company fields required
   - Enforces referential integrity

## Manual Steps Required

### Before Running Migrations
1. **Backup your database** - These migrations modify schema and data
2. **Verify no code references** to `FloorPlanPermission` or `FloorPlanAccessLog`
3. **Check for custom migrations** that might reference these models

### After Running Migrations
1. **Assign companies to MislocationHighlightingRule records**:
   ```python
   # In Django shell
   from apps.floor_plans.models import MislocationHighlightingRule
   from apps.master.models import Company
   
   default_company = Company.objects.first()  # or specific company
   MislocationHighlightingRule.objects.filter(company__isnull=True).update(
       company=default_company
   )
   ```

2. **Verify data integrity**:
   ```python
   # Check that all records have company assignments
   from apps.floor_plans.models import *
   
   assert FloorPlanPolygon.objects.filter(company__isnull=True).count() == 0
   assert FloorPlanAssetPosition.objects.filter(company__isnull=True).count() == 0
   assert AssetMislocationEvent.objects.filter(company__isnull=True).count() == 0
   assert MislocationHighlightingRule.objects.filter(company__isnull=True).count() == 0
   ```

## Docker Environment
Since you're running in Docker, execute migrations with:

```bash
# Apply migrations
docker-compose exec backend python manage.py migrate floor_plans

# Or if using a different container name
docker exec -it <container_name> python manage.py migrate floor_plans
```

## Rollback Plan
If issues occur, you can rollback:

```bash
# Rollback to before cleanup
docker-compose exec backend python manage.py migrate floor_plans 0002

# This will:
# 1. Restore FloorPlanPermission and FloorPlanAccessLog models
# 2. Remove company fields from all models
# 3. Restore original schema
```

## Testing
After migration, verify:
1. All floor plan functionality works correctly
2. Company filtering works through CompanyManager
3. No references to deleted models remain
4. API endpoints return proper data

## Files Modified
- **Models**: All company foreign keys added, unused models removed
- **Serializers**: Cleaned up imports and references
- **Views**: Removed unused imports
- **Migrations**: Three new migration files created

## Benefits
1. **Cleaner codebase**: Removed unused models and references
2. **Multi-tenancy support**: Proper company foreign key relationships
3. **Better performance**: Indexes on company fields
4. **Data integrity**: Non-nullable company fields ensure consistency