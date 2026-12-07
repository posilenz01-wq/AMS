"""
Signals for the schedule app.
"""
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

from apps.schedule.models import UserGroup, UserGroupMember, CostTemplate, CostTemplateItem


@receiver(post_save, sender=UserGroup)
def user_group_created_or_updated(sender, instance, created, **kwargs):
    """
    Signal handler for when a user group is created or updated.
    This can be used to trigger any necessary actions when a user group changes.
    """
    # For future implementation: 
    # - Notify users when they are added to a group
    # - Update related schedules if needed
    pass


@receiver(post_delete, sender=UserGroup)
def user_group_deleted(sender, instance, **kwargs):
    """
    Signal handler for when a user group is deleted.
    This can be used to trigger any necessary cleanup actions.
    """
    # For future implementation:
    # - Notify users when a group they were in is deleted
    # - Update related schedules if needed
    pass


@receiver(post_save, sender=UserGroupMember)
def user_group_member_added(sender, instance, created, **kwargs):
    """
    Signal handler for when a user is added to a group.
    """
    if created:
        # For future implementation:
        # - Notify the user that they've been added to a group
        pass


@receiver(post_save, sender=CostTemplate)
def cost_template_created_or_updated(sender, instance, created, **kwargs):
    """
    Signal handler for when a cost template is created or updated.
    This can be used to trigger any necessary actions when a cost template changes.
    """
    # For future implementation: 
    # - Notify relevant users about the new/updated template
    # - Update related schedules if needed
    pass


@receiver(post_delete, sender=CostTemplate)
def cost_template_deleted(sender, instance, **kwargs):
    """
    Signal handler for when a cost template is deleted.
    This can be used to trigger any necessary cleanup actions.
    """
    # For future implementation:
    # - Notify relevant users about the deleted template
    # - Update related schedules if needed
    pass