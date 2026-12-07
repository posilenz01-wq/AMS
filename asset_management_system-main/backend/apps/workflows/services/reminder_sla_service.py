"""
Service for managing reminder SLAs for approval levels.
"""

import logging
from datetime import datetime, timedelta
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.workflows.models import (ApprovalLevel, SLATimeUnit)

logger = logging.getLogger(__name__)


class ReminderSLAService:
    """
    Service for managing reminder SLAs for approval levels.
    """
    
    # Cache timeout in seconds (1 hour)
    CACHE_TIMEOUT = 3600
    
    @classmethod
    def calculate_reminder_due_date(cls, approval_level:ApprovalLevel, start_date):
        """
        Calculate the reminder due date based on the approval level's SLA settings.
        
        Args:
            approval_level: The ApprovalLevel instance.
            start_date: The start date for the SLA calculation.
            
        Returns:
            datetime: The calculated reminder due date, or None if no SLA is configured.
        """
        if not approval_level.reminder_sla_value or not approval_level.reminder_sla_unit:
            return None
        
        # Convert start_date to timezone-aware if it's not
        if timezone.is_naive(start_date):
            start_date = timezone.make_aware(start_date)
        
        # Calculate the due date based on the SLA unit
        if approval_level.reminder_sla_unit == SLATimeUnit.MINUTES:
            return start_date + timedelta(minutes=approval_level.reminder_sla_value)
        elif approval_level.reminder_sla_unit == SLATimeUnit.HOURS:
            return start_date + timedelta(hours=approval_level.reminder_sla_value)
        elif approval_level.reminder_sla_unit == SLATimeUnit.DAYS:
            return start_date + timedelta(days=approval_level.reminder_sla_value)
        
        return None
    
    @classmethod
    def is_reminder_due(cls, approval_level, start_date, current_time=None):
        """
        Check if a reminder is due based on the approval level's SLA settings.
        
        Args:
            approval_level: The ApprovalLevel instance.
            start_date: The start date for the SLA calculation.
            current_time: The current time to check against (defaults to now).
            
        Returns:
            bool: True if the reminder is due, False otherwise.
        """
        if not current_time:
            current_time = timezone.now()
            
        # Convert current_time to timezone-aware if it's not
        if timezone.is_naive(current_time):
            current_time = timezone.make_aware(current_time)
            
        due_date = cls.calculate_reminder_due_date(approval_level, start_date)
        
        if not due_date:
            return False
            
        return current_time >= due_date
    
    @classmethod
    def get_time_until_reminder(cls, approval_level, start_date, current_time=None):
        """
        Get the time remaining until a reminder is due.
        
        Args:
            approval_level: The ApprovalLevel instance.
            start_date: The start date for the SLA calculation.
            current_time: The current time to check against (defaults to now).
            
        Returns:
            timedelta: The time remaining until the reminder is due, or None if no SLA is configured.
        """
        if not current_time:
            current_time = timezone.now()
            
        # Convert current_time to timezone-aware if it's not
        if timezone.is_naive(current_time):
            current_time = timezone.make_aware(current_time)
            
        due_date = cls.calculate_reminder_due_date(approval_level, start_date)
        
        if not due_date:
            return None
            
        if current_time >= due_date:
            return timedelta(0)
            
        return due_date - current_time
    
    @classmethod
    def format_time_until_reminder(cls, time_delta):
        """
        Format a timedelta into a human-readable string.
        
        Args:
            time_delta: The timedelta to format.
            
        Returns:
            str: A human-readable string representing the time delta.
        """
        if not time_delta:
            return _("No reminder scheduled")
            
        if time_delta.total_seconds() <= 0:
            return _("Reminder is due")
            
        days = time_delta.days
        hours, remainder = divmod(time_delta.seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        
        parts = []
        
        if days > 0:
            parts.append(f"{days} {'day' if days == 1 else 'days'}")
        if hours > 0:
            parts.append(f"{hours} {'hour' if hours == 1 else 'hours'}")
        if minutes > 0:
            parts.append(f"{minutes} {'minute' if minutes == 1 else 'minutes'}")
        if seconds > 0 and not parts:  # Only show seconds if no larger units
            parts.append(f"{seconds} {'second' if seconds == 1 else 'seconds'}")
            
        if not parts:
            return _("Less than a second")
            
        return ", ".join(parts)
    
    @classmethod
    def get_pending_reminders(cls, current_time=None):
        """
        Get all pending reminders that are due.
        
        Args:
            current_time: The current time to check against (defaults to now).
            
        Returns:
            list: A list of dictionaries containing reminder information.
        """
        # This is a placeholder method that would be implemented when we have
        # a model for tracking approval requests and their status
        # For now, we'll return an empty list
        return []
    
    @classmethod
    def validate_sla_configuration(cls, approval_level:ApprovalLevel):
        """
        Validate the SLA configuration for an approval level.
        
        Args:
            approval_level: The ApprovalLevel instance to validate.
            
        Returns:
            tuple: (is_valid, error_message)
        """
        # Both fields must be either set or not set
        if bool(approval_level.reminder_sla_value) != bool(approval_level.reminder_sla_unit):
            return False, _("Both reminder SLA value and unit must be set, or neither.")
            
        # If SLA is not configured, it's valid
        if not approval_level.reminder_sla_value or not approval_level.reminder_sla_unit:
            return True, None
            
        # Validate the SLA value based on the unit
        if approval_level.reminder_sla_unit == SLATimeUnit.MINUTES:
            if approval_level.reminder_sla_value < 5 or approval_level.reminder_sla_value > 1440:  # 1 day in minutes
                return False, _("Reminder SLA value for minutes must be between 5 and 1440.")
        elif approval_level.reminder_sla_unit == SLATimeUnit.HOURS:
            if approval_level.reminder_sla_value < 1 or approval_level.reminder_sla_value > 72:  # 3 days in hours
                return False, _("Reminder SLA value for hours must be between 1 and 72.")
        elif approval_level.reminder_sla_unit == SLATimeUnit.DAYS:
            if approval_level.reminder_sla_value < 1 or approval_level.reminder_sla_value > 30:  # 1 month in days
                return False, _("Reminder SLA value for days must be between 1 and 30.")
                
        return True, None
    
    @classmethod
    def get_sla_display_text(cls, approval_level:ApprovalLevel):
        """
        Get a human-readable display text for the SLA configuration.
        
        Args:
            approval_level: The ApprovalLevel instance.
            
        Returns:
            str: A human-readable string representing the SLA configuration.
        """
        if not approval_level.reminder_sla_value or not approval_level.reminder_sla_unit:
            return _("No reminder configured")
            
        value = approval_level.reminder_sla_value
        
        if approval_level.reminder_sla_unit == SLATimeUnit.MINUTES:
            unit_text = _("minute") if value == 1 else _("minutes")
        elif approval_level.reminder_sla_unit == SLATimeUnit.HOURS:
            unit_text = _("hour") if value == 1 else _("hours")
        elif approval_level.reminder_sla_unit == SLATimeUnit.DAYS:
            unit_text = _("day") if value == 1 else _("days")
        else:
            return _("Invalid reminder configuration")
            
        return f"{value} {unit_text}"