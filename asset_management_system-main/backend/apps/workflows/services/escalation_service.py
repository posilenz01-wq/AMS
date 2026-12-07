"""
Service for managing approval escalations.
"""

import logging
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.workflows.models import ApprovalEscalation, EscalationTrigger, SLATimeUnit

logger = logging.getLogger(__name__)


class EscalationService:
    """
    Service for managing approval escalations.
    """
    
    # Cache timeout in seconds (1 hour)
    CACHE_TIMEOUT = 3600
    
    @classmethod
    def get_escalations_for_approval_level(cls, approval_level):
        """
        Get escalations for an approval level.
        
        Args:
            approval_level: The approval level to get escalations for.
            
        Returns:
            list: A list of escalations.
        """
        return list(ApprovalEscalation.objects.filter(approval_level=approval_level))
    
    @classmethod
    def get_escalation_by_trigger(cls, approval_level, trigger):
        """
        Get an escalation for an approval level by trigger.
        
        Args:
            approval_level: The approval level to get the escalation for.
            trigger: The escalation trigger.
            
        Returns:
            ApprovalEscalation: The escalation, or None if not found.
        """
        try:
            return ApprovalEscalation.objects.get(
                approval_level=approval_level,
                escalation_trigger=trigger
            )
        except ApprovalEscalation.DoesNotExist:
            return None
    
    @classmethod
    def calculate_escalation_due_date(cls, escalation, start_date):
        """
        Calculate the escalation due date based on the escalation's SLA settings.
        
        Args:
            escalation: The ApprovalEscalation instance.
            start_date: The start date for the SLA calculation.
            
        Returns:
            datetime: The calculated escalation due date, or None if no SLA is configured.
        """
        if not escalation.escalation_sla_value or not escalation.escalation_sla_unit:
            return None
        
        # Convert start_date to timezone-aware if it's not
        if timezone.is_naive(start_date):
            start_date = timezone.make_aware(start_date)
        
        # Calculate the due date based on the SLA unit
        if escalation.escalation_sla_unit == SLATimeUnit.MINUTES:
            return start_date + timezone.timedelta(minutes=escalation.escalation_sla_value)
        elif escalation.escalation_sla_unit == SLATimeUnit.HOURS:
            return start_date + timezone.timedelta(hours=escalation.escalation_sla_value)
        elif escalation.escalation_sla_unit == SLATimeUnit.DAYS:
            return start_date + timezone.timedelta(days=escalation.escalation_sla_value)
        
        return None
    
    @classmethod
    def is_escalation_due(cls, escalation, start_date, current_time=None):
        """
        Check if an escalation is due based on the escalation's SLA settings.
        
        Args:
            escalation: The ApprovalEscalation instance.
            start_date: The start date for the SLA calculation.
            current_time: The current time to check against (defaults to now).
            
        Returns:
            bool: True if the escalation is due, False otherwise.
        """
        if not current_time:
            current_time = timezone.now()
            
        # Convert current_time to timezone-aware if it's not
        if timezone.is_naive(current_time):
            current_time = timezone.make_aware(current_time)
            
        due_date = cls.calculate_escalation_due_date(escalation, start_date)
        
        if not due_date:
            return False
            
        return current_time >= due_date
    
    @classmethod
    def get_time_until_escalation(cls, escalation, start_date, current_time=None):
        """
        Get the time remaining until an escalation is due.
        
        Args:
            escalation: The ApprovalEscalation instance.
            start_date: The start date for the SLA calculation.
            current_time: The current time to check against (defaults to now).
            
        Returns:
            timedelta: The time remaining until the escalation is due, or None if no SLA is configured.
        """
        if not current_time:
            current_time = timezone.now()
            
        # Convert current_time to timezone-aware if it's not
        if timezone.is_naive(current_time):
            current_time = timezone.make_aware(current_time)
            
        due_date = cls.calculate_escalation_due_date(escalation, start_date)
        
        if not due_date:
            return None
            
        if current_time >= due_date:
            return timezone.timedelta(0)
            
        return due_date - current_time
    
    @classmethod
    def format_time_until_escalation(cls, time_delta):
        """
        Format a timedelta into a human-readable string.
        
        Args:
            time_delta: The timedelta to format.
            
        Returns:
            str: A human-readable string representing the time delta.
        """
        if not time_delta:
            return _("No escalation scheduled")
            
        if time_delta.total_seconds() <= 0:
            return _("Escalation is due")
            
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
    def get_pending_escalations(cls, current_time=None):
        """
        Get all pending escalations that are due.
        
        Args:
            current_time: The current time to check against (defaults to now).
            
        Returns:
            list: A list of dictionaries containing escalation information.
        """
        # This is a placeholder method that would be implemented when we have
        # a model for tracking approval requests and their status
        # For now, we'll return an empty list
        return []
    
    @classmethod
    def validate_escalation_configuration(cls, escalation):
        """
        Validate the escalation configuration.
        
        Args:
            escalation: The ApprovalEscalation instance to validate.
            
        Returns:
            tuple: (is_valid, error_message)
        """
        # Check if at least one escalation target is specified
        if not escalation.escalate_to_user and not escalation.escalate_to_role and not escalation.escalate_to_reporting_level:
            return False, _("At least one escalation target (user, role, or reporting level) must be specified.")
            
        # Validate SLA configuration for SLA breach trigger
        if escalation.escalation_trigger == EscalationTrigger.SLA_BREACH:
            if not escalation.escalation_sla_value or not escalation.escalation_sla_unit:
                return False, _("SLA value and unit are required for SLA Breach escalation trigger.")
                
            # Validate the SLA value based on the unit
            if escalation.escalation_sla_unit == SLATimeUnit.MINUTES:
                if escalation.escalation_sla_value < 5 or escalation.escalation_sla_value > 1440:  # 1 day in minutes
                    return False, _("Escalation SLA value for minutes must be between 5 and 1440.")
            elif escalation.escalation_sla_unit == SLATimeUnit.HOURS:
                if escalation.escalation_sla_value < 1 or escalation.escalation_sla_value > 72:  # 3 days in hours
                    return False, _("Escalation SLA value for hours must be between 1 and 72.")
            elif escalation.escalation_sla_unit == SLATimeUnit.DAYS:
                if escalation.escalation_sla_value < 1 or escalation.escalation_sla_value > 30:  # 1 month in days
                    return False, _("Escalation SLA value for days must be between 1 and 30.")
                    
        return True, None
    
    @classmethod
    def get_escalation_display_text(cls, escalation):
        """
        Get a human-readable display text for the escalation configuration.
        
        Args:
            escalation: The ApprovalEscalation instance.
            
        Returns:
            str: A human-readable string representing the escalation configuration.
        """
        trigger_display = escalation.get_escalation_trigger_display()
        
        targets = []
        if escalation.escalate_to_user:
            targets.append(f"User: {escalation.escalate_to_user}")
        if escalation.escalate_to_role:
            targets.append(f"Role: {escalation.escalate_to_role}")
        if escalation.escalate_to_reporting_level:
            targets.append(f"Reporting Level: {escalation.escalate_to_reporting_level}")
            
        target_text = ", ".join(targets) if targets else "No target specified"
        
        if escalation.escalation_trigger == EscalationTrigger.SLA_BREACH and escalation.escalation_sla_value and escalation.escalation_sla_unit:
            sla_text = f"{escalation.escalation_sla_value} {escalation.get_escalation_sla_unit_display()}"
            return f"{trigger_display} after {sla_text} to {target_text}"
            
        return f"{trigger_display} to {target_text}"
    
    @classmethod
    def create_escalation(cls, approval_level, trigger, escalate_to_user=None, escalate_to_role=None, escalate_to_reporting_level=None, sla_value=None, sla_unit=None, notification_template=None):
        """
        Create a new escalation.
        
        Args:
            approval_level: The approval level to create the escalation for.
            trigger: The escalation trigger.
            escalate_to_user: Optional user to escalate to.
            escalate_to_role: Optional role to escalate to.
            escalate_to_reporting_level: Optional reporting level to escalate to.
            sla_value: Optional SLA value.
            sla_unit: Optional SLA unit.
            notification_template: Optional notification template.
            
        Returns:
            tuple: (escalation, error_message)
        """
        # Check if an escalation with the same trigger already exists
        existing_escalation = cls.get_escalation_by_trigger(approval_level, trigger)
        if existing_escalation:
            return None, _("An escalation with this trigger already exists for this approval level.")
            
        # Create the escalation
        escalation = ApprovalEscalation(
            approval_level=approval_level,
            escalation_trigger=trigger,
            escalate_to_user=escalate_to_user,
            escalate_to_role=escalate_to_role,
            escalate_to_reporting_level=escalate_to_reporting_level,
            escalation_sla_value=sla_value,
            escalation_sla_unit=sla_unit,
            notification_template=notification_template or ""
        )
        
        # Validate the escalation
        is_valid, error_message = cls.validate_escalation_configuration(escalation)
        if not is_valid:
            return None, error_message
            
        # Save the escalation
        escalation.save()
        
        return escalation, None