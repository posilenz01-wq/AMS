"""
Models for notifications.
"""

from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model

from apps.core.models import BaseModel
from apps.core.managers import CompanyManager


class NotificationType(models.TextChoices):
    """
    Types of notifications.
    """
    TASK_ASSIGNMENT = 'task_assignment', _('Task Assignment')
    TASK_ASSIGNMENT_SSO = 'task_assignment_sso', _('Task Assignment')
    TASK_REMINDER = 'task_reminder', _('Task Reminder')
    TASK_ESCALATION = 'task_escalation', _('Task Escalation')
    TASK_COMPLETION = 'task_completion', _('Task Completion')
    WORKFLOW_APPROVAL = 'workflow_approval', _('Workflow Approval')
    WORKFLOW_REJECTION = 'workflow_rejection', _('Workflow Rejection')
    WORKFLOW_COMPLETION = 'workflow_completion', _('Workflow Completion')
    WORKFLOW_CANCELLATION = 'workflow_cancellation', _('Workflow Cancellation')
    COMMENT_ADDED = 'comment_added', _('Comment Added')
    SLA_BREACH = 'sla_breach', _('SLA Breach')
    DELEGATION = 'delegation', _('Delegation')
    TRANSFER_STATUS_UPDATE = 'transfer_status_update', _('Transfer Status Update')
    
    # Schedule-specific notification types
    SCHEDULE_ACTIVITY_GENERATED = 'schedule_activity_generated', _('Schedule Activity Generated')
    SCHEDULE_ACTIVITY_DUE = 'schedule_activity_due', _('Schedule Activity Due')
    SCHEDULE_ACTIVITY_OVERDUE = 'schedule_activity_overdue', _('Schedule Activity Overdue')
    ONE_OFF_ACTIVITY_CREATED = 'one_off_activity_created', _('One-Off Activity Created')

    # RFID-specific notification types
    UNAUTHORIZED_ASSET_MOVEMENT = 'unauthorized_asset_movement', _('Unauthorized Asset Movement')
    VEHICLE_MOVEMENT_CHECKOUT = 'vehicle_movement_checkout', _('Vehicle Movement Checkout')
    VEHICLE_MOVEMENT_CHECKIN = 'vehicle_movement_checkin', _('Vehicle Movement Checkin')

    # Notification type for Document/Report Downloads
    DOCUMENT_DOWNLOAD = 'document_download', _('Document Download')
    REPORT_DOWNLOAD = 'report_download', _('Report Download')
    REPORT_GENERATION_FAILED = 'report_generation_failed', _('Report Generation Failed')

    # Audit-specific notification types
    AUDIT_ASSIGNMENT = 'audit_assignment', _('Audit Assignment')
    AUDIT_REVERIFICATION = 'audit_reverification', _('Audit Re-verification')

    CUSTOM = 'custom', _('Custom')


class NotificationChannel(models.TextChoices):
    """
    Channels for delivering notifications.
    """
    IN_APP = 'in_app', _('In-App')
    EMAIL = 'email', _('Email')
    SMS = 'sms', _('SMS')
    PUSH = 'push', _('Push Notification')


class NotificationFrequency(models.TextChoices):
    """
    Frequency options for notifications.
    """
    IMMEDIATE = 'immediate', _('Immediate')
    HOURLY = 'hourly', _('Hourly Digest')
    DAILY = 'daily', _('Daily Digest')
    WEEKLY = 'weekly', _('Weekly Digest')


class NotificationStatus(models.TextChoices):
    """
    Status options for notifications.
    """
    PENDING = 'pending', _('Pending')
    SENT = 'sent', _('Sent')
    DELIVERED = 'delivered', _('Delivered')
    READ = 'read', _('Read')
    FAILED = 'failed', _('Failed')


class NotificationPreference(BaseModel):
    """
    Model for user notification preferences.
    
    This model allows users to configure how they receive different types of notifications.
    """
    # Override created_by and updated_by to use custom related_name
    created_by = models.ForeignKey(
        get_user_model(),
        on_delete=models.SET_NULL,
        related_name='notification_app_preference_created',
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        get_user_model(),
        on_delete=models.SET_NULL,
        related_name='notification_app_preference_updated',
        blank=True,
        null=True,
    )
    company = models.ForeignKey(
        'company.Company',
        on_delete=models.CASCADE,
        related_name='notification_preferences',
        verbose_name=_("Company"),
        null=True,
        blank=True,
    )
    user = models.ForeignKey(
        get_user_model(),
        on_delete=models.CASCADE,
        related_name='notification_app_preferences'  # Changed to avoid clash with users.NotificationPreference
    )
    notification_type = models.CharField(
        max_length=50,
        choices=NotificationType.choices
    )
    channels = models.JSONField(
        default=list,
        help_text=_("List of enabled channels for this notification type")
    )
    frequency = models.CharField(
        max_length=20,
        choices=NotificationFrequency.choices,
        default=NotificationFrequency.IMMEDIATE
    )
    enabled = models.BooleanField(default=True)

    objects = CompanyManager()
    
    class Meta:
        verbose_name = _('Notification Preference')
        verbose_name_plural = _('Notification Preferences')
        app_label = 'notifications'  # Added app_label

        indexes = [
            models.Index(fields=['user', 'notification_type'], name='idx_user_notification_type'),
            models.Index(fields=['company'], name='idx_company'),
            models.Index(fields=['company', 'user'], name='idx_company_user'),
        ]

        # Add unique constraint for user + company
        unique_together = [['user', 'company', 'notification_type']]

    def __str__(self):
        return f"{self.user.username} - {self.get_notification_type_display()}"


class Notification(BaseModel):
    """
    Model for notifications.
    
    This model represents a notification that needs to be sent to a user.
    """
    # Override created_by and updated_by to use custom related_name
    created_by = models.ForeignKey(
        get_user_model(),
        on_delete=models.SET_NULL,
        related_name='notification_app_notification_created',
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        get_user_model(),
        on_delete=models.SET_NULL,
        related_name='notification_app_notification_updated',
        blank=True,
        null=True,
    )
    company = models.ForeignKey(
        'company.Company',
        on_delete=models.CASCADE,
        related_name='company_notifications',
        verbose_name=_("Company"),
        null=True,
        blank=True,
    )
    user = models.ForeignKey(
        get_user_model(),
        on_delete=models.CASCADE,
        related_name='notification_app_items'  # Changed to avoid clash with workflows.Notification
    )
    notification_type = models.CharField(
        max_length=50,
        choices=NotificationType.choices
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    # Foreign keys to workflow models
    workflow_transaction = models.ForeignKey(
        'workflows.WorkflowTransaction',  # Updated to use string reference
        on_delete=models.CASCADE,
        related_name='notification_items',  # Changed from 'notifications' to avoid clash
        null=True,
        blank=True
    )
    approval_task = models.ForeignKey(
        'workflows.ApprovalTask',  # Updated to use string reference
        on_delete=models.CASCADE,
        related_name='notification_items',  # Changed from 'notifications' to avoid clash
        null=True,
        blank=True
    )
    status = models.CharField(
        max_length=20,
        choices=NotificationStatus.choices,
        default=NotificationStatus.PENDING
    )
    channel = models.CharField(
        max_length=20,
        choices=NotificationChannel.choices,
        default=NotificationChannel.IN_APP
    )
    created_date = models.DateTimeField(auto_now_add=True)
    sent_date = models.DateTimeField(null=True, blank=True)
    delivered_date = models.DateTimeField(null=True, blank=True)
    read_date = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(
        null=True,
        blank=True,
        help_text=_("Additional data related to the notification")
    )

    objects = CompanyManager()
    
    class Meta:
        verbose_name = _('Notification')
        verbose_name_plural = _('Notifications')
        ordering = ['-created_date']
        app_label = 'notifications'  # Added app_label
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['notification_type']),
            models.Index(fields=['created_date']),
            models.Index(fields=['company'], name='idx_notification_company'),
            models.Index(fields=['company', 'user'], name='idx_notification_company_user'),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.title} ({self.get_status_display()})"
    
    def mark_as_sent(self):
        """
        Mark the notification as sent.
        """
        from django.utils import timezone
        self.status = NotificationStatus.SENT
        self.sent_date = timezone.now()
        self.save(update_fields=['status', 'sent_date'])
    
    def mark_as_delivered(self):
        """
        Mark the notification as delivered.
        """
        from django.utils import timezone
        self.status = NotificationStatus.DELIVERED
        self.delivered_date = timezone.now()
        self.save(update_fields=['status', 'delivered_date'])
    
    def mark_as_read(self):
        """
        Mark the notification as read.
        """
        from django.utils import timezone
        self.status = NotificationStatus.READ
        self.read_date = timezone.now()
        self.save(update_fields=['status', 'read_date'])
    
    def mark_as_failed(self):
        """
        Mark the notification as failed.
        """
        self.status = NotificationStatus.FAILED
        self.save(update_fields=['status'])


class NotificationTemplate(BaseModel):
    """
    Model for notification templates.
    
    This model defines templates for different types of notifications.
    """
    # Override created_by and updated_by to use custom related_name
    created_by = models.ForeignKey(
        get_user_model(),
        on_delete=models.SET_NULL,
        related_name='notification_app_template_created',
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        get_user_model(),
        on_delete=models.SET_NULL,
        related_name='notification_app_template_updated',
        blank=True,
        null=True,
    )
    company = models.ForeignKey(
        'company.Company',
        on_delete=models.CASCADE,
        related_name='company_notification_templates',
        verbose_name=_("Company"),
        null=True,
        blank=True,
    )
    notification_type = models.CharField(
        max_length=50,
        choices=NotificationType.choices
    )
    title_template = models.CharField(
        max_length=200,
        help_text=_("Template for notification title. Use {{variable}} for placeholders.")
    )
    message_template = models.TextField(
        help_text=_("Template for notification message. Use {{variable}} for placeholders.")
    )
    email_subject_template = models.CharField(
        max_length=200,
        help_text=_("Template for email subject. Use {{variable}} for placeholders."),
        blank=True
    )
    email_body_template = models.TextField(
        help_text=_("Template for email body. Use {{variable}} for placeholders."),
        blank=True
    )
    sms_template = models.CharField(
        max_length=500,
        help_text=_("Template for SMS. Use {{variable}} for placeholders."),
        blank=True
    )
    push_template = models.CharField(
        max_length=500,
        help_text=_("Template for push notifications. Use {{variable}} for placeholders."),
        blank=True
    )

    objects = CompanyManager()
    
    class Meta:
        verbose_name = _('Notification Template')
        verbose_name_plural = _('Notification Templates')
        app_label = 'notifications'  # Added app_label

        indexes = [
            models.Index(fields=['notification_type']),
            models.Index(fields=['company'], name='idx_template_company'),
            models.Index(fields=['company', 'notification_type'], name='idx_template_company_type'),
        ]

        # Add unique constraint for notification_type + company
        unique_together = [['notification_type', 'company']]

    
    def __str__(self):
        return f"{self.get_notification_type_display()} Template"
    
    @classmethod
    def get_delete_hashing_fields(cls):
        """
        Return the fields to be used to additionaly hash when a notification template is deleted.
        This ensures that the same uniqueness will not be violated after deletion.
        """
        return ['notification_type']