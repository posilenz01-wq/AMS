# RFID Migrations

## Migration Issue Resolution

### Problem

The RFIDTransaction table was deleted from the database, but the migration history still shows that the table exists. Additionally, the LiveTransferDetails table was not created properly. When running migrations, Django tries to modify tables that don't exist, causing errors.

Specifically, the `0002_livetransferdetails_and_more.py` migration tries to:
1. Create the LiveTransferDetails table
2. Remove an index from the RFIDTransaction table
3. Remove fields from the RFIDTransaction table
4. Add new fields to the RFIDTransaction table
5. Alter existing fields in the RFIDTransaction table
6. Add new indexes to the RFIDTransaction table

But since the tables don't exist, these operations fail.

### Solution

We've created two new migrations to fix these issues:

1. `0003_recreate_rfidtransaction.py` - Creates the RFIDTransaction model from scratch with all the fields from the current model definition and adds all the necessary indexes.

2. `0004_create_livetransferdetails.py` - Creates the LiveTransferDetails model from scratch with all the fields from the current model definition and adds all the necessary indexes.

These migrations are designed to run after `0002_livetransferdetails_and_more.py` and will fix the issues by recreating the tables.

### How to Apply the Fix

#### For Local Development

Run the following command to apply the migrations:

```bash
python manage.py ams_migrate_tenants
```

#### For Docker Environment

The solution involves a multi-step process:

1. First, fake the problematic migration to mark it as applied without actually running it:

```bash
docker-compose -f docker-compose.admin.yml exec backend python manage.py ams_migrate_tenants rfid 0002_livetransferdetails_and_more --fake
```

2. Then run the normal migration command to apply our new migrations:

```bash
docker-compose -f docker-compose.admin.yml exec backend python manage.py ams_migrate_tenants
```

If you encounter issues with the migration, you can also try using the `--fake-initial` option:

```bash
docker-compose -f docker-compose.admin.yml exec backend python manage.py ams_migrate_tenants --fake-initial
```

### Technical Details

The migrations use Django's standard `CreateModel` operation to create the models from scratch with all the fields from the current model definitions. They then add all the necessary indexes using the `AddIndex` operation.

This approach ensures that the tables are created with the correct schema, even if the migration history shows that the tables already exist.

## Future Considerations

If you encounter similar issues in the future, consider:

1. Using Django's `--fake` option to fake migrations that have already been applied but the tables don't exist
2. Creating custom migrations like these to recreate tables that have been deleted
3. Ensuring that database backups are taken before making significant changes to the database schema
4. Using Django's `sqlmigrate` command to see the SQL that will be executed for a migration before applying it:
   ```bash
   docker-compose -f docker-compose.admin.yml exec backend python manage.py sqlmigrate rfid 0004_create_livetransferdetails
   ```