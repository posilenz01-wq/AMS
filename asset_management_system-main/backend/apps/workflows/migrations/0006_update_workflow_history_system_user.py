from django.db import migrations
import uuid


def update_workflow_history_system_user(apps, schema_editor):
    """
    Update existing WorkflowTransactionHistory records to use the system user
    instead of NULL for the user field.
    """
    pass
    # WorkflowTransactionHistory = apps.get_model('workflows', 'WorkflowTransactionHistory')
    # User = apps.get_model('users', 'User')
    
    # # Get or create the system user
    # system_user_id = "00000000-0000-0000-0000-000000000000"
    # system_user = None
    
    # try:
    #     system_user = User.objects.get(id=uuid.UUID(system_user_id))
    # except User.DoesNotExist:
    #     # If the system user doesn't exist yet, we can't update the records
    #     # This migration should be run after the system user is created
    #     return
    
    # # Update all WorkflowTransactionHistory records with NULL user
    # WorkflowTransactionHistory.objects.filter(user__isnull=True).update(user=system_user)


class Migration(migrations.Migration):

    dependencies = [
        ('workflows', '0005_workflowtriggerconfig_entitystatusconfig'),
    ]

    operations = [
        migrations.RunPython(update_workflow_history_system_user),
    ]
