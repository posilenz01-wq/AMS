"""
Models for workflow analytics.
"""

from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import BaseModel
from apps.workflows.models import WorkflowTemplate


class AnalyticsTimePeriod(models.TextChoices):
    """
    Time periods for analytics data.
    """
    DAILY = 'daily', _('Daily')
    WEEKLY = 'weekly', _('Weekly')
    MONTHLY = 'monthly', _('Monthly')
    QUARTERLY = 'quarterly', _('Quarterly')
    YEARLY = 'yearly', _('Yearly')


class WorkflowAnalytics(BaseModel):
    """
    Model for storing workflow analytics data.
    
    This model stores aggregated analytics data for workflow templates
    over different time periods.
    """
    workflow_template = models.ForeignKey(
        WorkflowTemplate,
        on_delete=models.CASCADE,
        related_name='analytics'
    )
    time_period = models.CharField(
        max_length=20,
        choices=AnalyticsTimePeriod.choices,
        default=AnalyticsTimePeriod.DAILY
    )
    period_start_date = models.DateField()
    period_end_date = models.DateField()
    execution_count = models.PositiveIntegerField(default=0)
    min_completion_time = models.DurationField(null=True, blank=True)
    max_completion_time = models.DurationField(null=True, blank=True)
    average_completion_time = models.DurationField(null=True, blank=True)
    median_completion_time = models.DurationField(null=True, blank=True)
    approval_count = models.PositiveIntegerField(default=0)
    rejection_count = models.PositiveIntegerField(default=0)
    approval_rate = models.FloatField(default=0.0)
    rejection_rate = models.FloatField(default=0.0)
    sla_compliance_count = models.PositiveIntegerField(default=0)
    sla_breach_count = models.PositiveIntegerField(default=0)
    sla_compliance_rate = models.FloatField(default=0.0)
    bottleneck_level = models.PositiveIntegerField(null=True, blank=True)
    bottleneck_average_time = models.DurationField(null=True, blank=True)
    
    class Meta:
        verbose_name = _('Workflow Analytics')
        verbose_name_plural = _('Workflow Analytics')
        unique_together = ('workflow_template', 'time_period', 'period_start_date')
        ordering = ['workflow_template', 'time_period', '-period_start_date']
        indexes = [
            models.Index(fields=['workflow_template', 'time_period']),
            models.Index(fields=['period_start_date', 'period_end_date']),
        ]
    
    def __str__(self):
        return f"{self.workflow_template.name} - {self.get_time_period_display()} ({self.period_start_date} to {self.period_end_date})"


class RejectionReason(BaseModel):
    """
    Model for categorizing and tracking rejection reasons.
    """
    workflow_template = models.ForeignKey(
        WorkflowTemplate,
        on_delete=models.CASCADE,
        related_name='rejection_reasons'
    )
    time_period = models.CharField(
        max_length=20,
        choices=AnalyticsTimePeriod.choices,
        default=AnalyticsTimePeriod.MONTHLY
    )
    period_start_date = models.DateField()
    period_end_date = models.DateField()
    reason_category = models.CharField(max_length=100)
    reason_count = models.PositiveIntegerField(default=0)
    percentage = models.FloatField(default=0.0)
    common_terms = models.JSONField(default=list)
    
    class Meta:
        verbose_name = _('Rejection Reason')
        verbose_name_plural = _('Rejection Reasons')
        ordering = ['workflow_template', 'time_period', '-period_start_date', '-reason_count']
        indexes = [
            models.Index(fields=['workflow_template', 'time_period']),
            models.Index(fields=['reason_category']),
        ]
    
    def __str__(self):
        return f"{self.workflow_template.name} - {self.reason_category} ({self.reason_count})"