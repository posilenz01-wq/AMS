"""
Service for workflow analytics.
"""

import datetime
import statistics
from collections import Counter
from django.db.models import Avg, Min, Max, Count, F, ExpressionWrapper, fields
from django.db.models.functions import TruncDay, TruncWeek, TruncMonth, TruncQuarter, TruncYear
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.workflows.models import WorkflowTemplate
from apps.workflows.models_transaction import (
    WorkflowTransaction,
    ApprovalTask,
    WorkflowStatus,
    ApprovalStatus,
    WorkflowTransactionHistory
)
from apps.workflows.models_analytics import (
    WorkflowAnalytics,
    RejectionReason,
    AnalyticsTimePeriod
)


class WorkflowAnalyticsService:
    """
    Service for analyzing workflow performance and generating analytics data.
    """

    @classmethod
    def calculate_workflow_analytics(cls, workflow_template_id=None, time_period=AnalyticsTimePeriod.DAILY):
        """
        Calculate workflow analytics for the specified template and time period.
        
        Args:
            workflow_template_id: ID of the workflow template to analyze (None for all templates)
            time_period: Time period for aggregation (daily, weekly, monthly, etc.)
            
        Returns:
            List of created/updated WorkflowAnalytics objects
        """
        # Determine date truncation function based on time period
        trunc_func = cls._get_trunc_function(time_period)
        
        # Get date range for the period
        start_date, end_date = cls._get_period_date_range(time_period)
        
        # Query transactions for the specified template and time period
        transactions_query = WorkflowTransaction.objects.filter(
            submission_date__gte=start_date,
            submission_date__lte=end_date
        )
        
        if workflow_template_id:
            transactions_query = transactions_query.filter(workflow_template_id=workflow_template_id)
        
        # Group transactions by template and period
        templates = WorkflowTemplate.objects.all()
        if workflow_template_id:
            templates = templates.filter(id=workflow_template_id)
        
        analytics_objects = []
        
        for template in templates:
            template_transactions = transactions_query.filter(workflow_template=template)
            
            # Skip if no transactions for this template
            if not template_transactions.exists():
                continue
            
            # Calculate metrics
            execution_count = template_transactions.count()
            
            # Calculate completion times for completed transactions
            completed_transactions = template_transactions.filter(
                status__in=[WorkflowStatus.APPROVED, WorkflowStatus.COMPLETED]
            ).exclude(completion_date=None)
            
            completion_times = []
            for transaction in completed_transactions:
                if transaction.completion_date and transaction.submission_date:
                    completion_time = transaction.completion_date - transaction.submission_date
                    completion_times.append(completion_time)
            
            # Calculate approval/rejection rates
            approved_count = template_transactions.filter(
                status__in=[WorkflowStatus.APPROVED, WorkflowStatus.COMPLETED]
            ).count()
            
            rejected_count = template_transactions.filter(
                status=WorkflowStatus.REJECTED
            ).count()
            
            approval_rate = (approved_count / execution_count) if execution_count > 0 else 0
            rejection_rate = (rejected_count / execution_count) if execution_count > 0 else 0
            
            # Calculate SLA compliance
            tasks = ApprovalTask.objects.filter(
                workflow_transaction__in=template_transactions
            )
            
            tasks_with_sla = tasks.exclude(due_date=None)
            sla_compliant_tasks = tasks_with_sla.filter(
                completed_date__lte=F('due_date')
            ) | tasks_with_sla.filter(
                completed_date=None,
                due_date__gte=timezone.now()
            )
            
            sla_compliance_count = sla_compliant_tasks.count()
            sla_breach_count = tasks_with_sla.count() - sla_compliance_count
            sla_compliance_rate = (sla_compliance_count / tasks_with_sla.count()) if tasks_with_sla.count() > 0 else 1.0
            
            # Identify bottlenecks
            bottleneck_level, bottleneck_avg_time = cls._identify_bottleneck(template_transactions)
            
            # Create or update analytics object
            analytics, created = WorkflowAnalytics.objects.update_or_create(
                workflow_template=template,
                time_period=time_period,
                period_start_date=start_date.date(),
                defaults={
                    'period_end_date': end_date.date(),
                    'execution_count': execution_count,
                    'min_completion_time': min(completion_times) if completion_times else None,
                    'max_completion_time': max(completion_times) if completion_times else None,
                    'average_completion_time': (sum(completion_times, datetime.timedelta()) / len(completion_times)) 
                                              if completion_times else None,
                    'median_completion_time': statistics.median(completion_times) if len(completion_times) > 0 else None,
                    'approval_count': approved_count,
                    'rejection_count': rejected_count,
                    'approval_rate': approval_rate,
                    'rejection_rate': rejection_rate,
                    'sla_compliance_count': sla_compliance_count,
                    'sla_breach_count': sla_breach_count,
                    'sla_compliance_rate': sla_compliance_rate,
                    'bottleneck_level': bottleneck_level,
                    'bottleneck_average_time': bottleneck_avg_time
                }
            )
            
            analytics_objects.append(analytics)
            
            # Analyze rejection reasons
            if rejected_count > 0:
                cls._analyze_rejection_reasons(template, time_period, start_date, end_date, template_transactions)
        
        return analytics_objects

    @classmethod
    def _get_trunc_function(cls, time_period):
        """
        Get the appropriate date truncation function for the time period.
        """
        trunc_functions = {
            AnalyticsTimePeriod.DAILY: TruncDay,
            AnalyticsTimePeriod.WEEKLY: TruncWeek,
            AnalyticsTimePeriod.MONTHLY: TruncMonth,
            AnalyticsTimePeriod.QUARTERLY: TruncQuarter,
            AnalyticsTimePeriod.YEARLY: TruncYear
        }
        return trunc_functions.get(time_period, TruncDay)

    @classmethod
    def _get_period_date_range(cls, time_period):
        """
        Get the start and end dates for the specified time period.
        """
        now = timezone.now()
        
        if time_period == AnalyticsTimePeriod.DAILY:
            start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end_date = start_date + datetime.timedelta(days=1) - datetime.timedelta(microseconds=1)
        elif time_period == AnalyticsTimePeriod.WEEKLY:
            # Start from Monday of the current week
            start_date = (now - datetime.timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
            end_date = start_date + datetime.timedelta(days=7) - datetime.timedelta(microseconds=1)
        elif time_period == AnalyticsTimePeriod.MONTHLY:
            start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            # Get the last day of the month
            if now.month == 12:
                end_date = now.replace(year=now.year+1, month=1, day=1) - datetime.timedelta(microseconds=1)
            else:
                end_date = now.replace(month=now.month+1, day=1) - datetime.timedelta(microseconds=1)
        elif time_period == AnalyticsTimePeriod.QUARTERLY:
            quarter = (now.month - 1) // 3 + 1
            start_date = now.replace(month=(quarter-1)*3+1, day=1, hour=0, minute=0, second=0, microsecond=0)
            if quarter == 4:
                end_date = now.replace(year=now.year+1, month=1, day=1) - datetime.timedelta(microseconds=1)
            else:
                end_date = now.replace(month=quarter*3+1, day=1) - datetime.timedelta(microseconds=1)
        elif time_period == AnalyticsTimePeriod.YEARLY:
            start_date = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
            end_date = now.replace(year=now.year+1, month=1, day=1) - datetime.timedelta(microseconds=1)
        else:
            # Default to daily
            start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end_date = start_date + datetime.timedelta(days=1) - datetime.timedelta(microseconds=1)
        
        return start_date, end_date

    @classmethod
    def _identify_bottleneck(cls, transactions):
        """
        Identify the bottleneck level in the workflow.
        
        Returns:
            Tuple of (bottleneck_level, average_time)
        """
        # Get all approval tasks for the transactions
        tasks = ApprovalTask.objects.filter(
            workflow_transaction__in=transactions
        ).exclude(
            completed_date=None
        )
        
        if not tasks.exists():
            return None, None
        
        # Calculate average time per level
        level_times = {}
        
        for task in tasks:
            level = task.approval_level.level
            time_taken = task.completed_date - task.assigned_date
            
            if level not in level_times:
                level_times[level] = []
            
            level_times[level].append(time_taken)
        
        # Calculate average time for each level
        level_avg_times = {}
        for level, times in level_times.items():
            if times:
                level_avg_times[level] = sum(times, datetime.timedelta()) / len(times)
        
        # Find the level with the highest average time
        if level_avg_times:
            bottleneck_level = max(level_avg_times.items(), key=lambda x: x[1])[0]
            bottleneck_avg_time = level_avg_times[bottleneck_level]
            return bottleneck_level, bottleneck_avg_time
        
        return None, None

    @classmethod
    def _analyze_rejection_reasons(cls, template, time_period, start_date, end_date, transactions):
        """
        Analyze rejection reasons for the specified template and time period.
        """
        # Get rejected tasks
        rejected_tasks = ApprovalTask.objects.filter(
            workflow_transaction__in=transactions,
            status=ApprovalStatus.REJECTED
        )
        
        if not rejected_tasks.exists():
            return
        
        # Extract comments from rejected tasks
        rejection_comments = []
        for task in rejected_tasks:
            if task.comments:
                rejection_comments.append(task.comments)
            
            # Also get comments from the ApprovalComment model
            task_comments = task.comments.all() if hasattr(task, 'comments') else []
            for comment in task_comments:
                if comment.comment:
                    rejection_comments.append(comment.comment)
        
        if not rejection_comments:
            return
        
        # Simple categorization based on common terms
        categories = {
            'budget': ['budget', 'cost', 'expense', 'price', 'financial'],
            'documentation': ['document', 'documentation', 'missing', 'incomplete', 'information'],
            'policy': ['policy', 'compliance', 'regulation', 'rule', 'guideline'],
            'technical': ['technical', 'specification', 'requirement', 'compatibility'],
            'approval': ['approval', 'authorize', 'permission', 'consent'],
            'other': []
        }
        
        categorized_comments = {category: 0 for category in categories}
        
        for comment in rejection_comments:
            comment_lower = comment.lower()
            categorized = False
            
            for category, terms in categories.items():
                if category == 'other':
                    continue
                
                for term in terms:
                    if term in comment_lower:
                        categorized_comments[category] += 1
                        categorized = True
                        break
                
                if categorized:
                    break
            
            if not categorized:
                categorized_comments['other'] += 1
        
        # Calculate word frequency for common terms
        words = ' '.join(rejection_comments).lower().split()
        word_freq = Counter(words)
        common_terms = word_freq.most_common(20)
        
        # Create rejection reason objects
        total_rejections = sum(categorized_comments.values())
        
        for category, count in categorized_comments.items():
            if count > 0:
                percentage = (count / total_rejections) * 100
                
                RejectionReason.objects.update_or_create(
                    workflow_template=template,
                    time_period=time_period,
                    period_start_date=start_date.date(),
                    reason_category=category,
                    defaults={
                        'period_end_date': end_date.date(),
                        'reason_count': count,
                        'percentage': percentage,
                        'common_terms': [term for term, freq in common_terms if any(t in term for t in categories[category])]
                    }
                )

    @classmethod
    def get_workflow_analytics(cls, workflow_template_id=None, time_period=None, start_date=None, end_date=None):
        """
        Get workflow analytics for the specified template and time period.
        
        Args:
            workflow_template_id: ID of the workflow template (None for all templates)
            time_period: Time period for aggregation (None for all periods)
            start_date: Start date for filtering
            end_date: End date for filtering
            
        Returns:
            QuerySet of WorkflowAnalytics objects
        """
        analytics = WorkflowAnalytics.objects.all()
        
        if workflow_template_id:
            analytics = analytics.filter(workflow_template_id=workflow_template_id)
        
        if time_period:
            analytics = analytics.filter(time_period=time_period)
        
        if start_date:
            analytics = analytics.filter(period_start_date__gte=start_date)
        
        if end_date:
            analytics = analytics.filter(period_end_date__lte=end_date)
        
        return analytics

    @classmethod
    def get_rejection_reasons(cls, workflow_template_id=None, time_period=None, start_date=None, end_date=None):
        """
        Get rejection reasons for the specified template and time period.
        
        Args:
            workflow_template_id: ID of the workflow template (None for all templates)
            time_period: Time period for aggregation (None for all periods)
            start_date: Start date for filtering
            end_date: End date for filtering
            
        Returns:
            QuerySet of RejectionReason objects
        """
        reasons = RejectionReason.objects.all()
        
        if workflow_template_id:
            reasons = reasons.filter(workflow_template_id=workflow_template_id)
        
        if time_period:
            reasons = reasons.filter(time_period=time_period)
        
        if start_date:
            reasons = reasons.filter(period_start_date__gte=start_date)
        
        if end_date:
            reasons = reasons.filter(period_end_date__lte=end_date)
        
        return reasons

    @classmethod
    def generate_analytics_report(cls, workflow_template_id=None, time_period=None, start_date=None, end_date=None, format='json'):
        """
        Generate a comprehensive analytics report.
        
        Args:
            workflow_template_id: ID of the workflow template (None for all templates)
            time_period: Time period for aggregation (None for all periods)
            start_date: Start date for filtering
            end_date: End date for filtering
            format: Report format ('json', 'csv', 'pdf', 'excel')
            
        Returns:
            Report data in the specified format
        """
        # Get analytics data
        analytics = cls.get_workflow_analytics(
            workflow_template_id=workflow_template_id,
            time_period=time_period,
            start_date=start_date,
            end_date=end_date
        )
        
        # Get rejection reasons
        reasons = cls.get_rejection_reasons(
            workflow_template_id=workflow_template_id,
            time_period=time_period,
            start_date=start_date,
            end_date=end_date
        )
        
        # Prepare report data
        report_data = {
            'analytics': [
                {
                    'workflow_template': analytics_obj.workflow_template.name,
                    'time_period': analytics_obj.get_time_period_display(),
                    'period_start_date': analytics_obj.period_start_date,
                    'period_end_date': analytics_obj.period_end_date,
                    'execution_count': analytics_obj.execution_count,
                    'average_completion_time': analytics_obj.average_completion_time,
                    'approval_rate': analytics_obj.approval_rate,
                    'rejection_rate': analytics_obj.rejection_rate,
                    'sla_compliance_rate': analytics_obj.sla_compliance_rate,
                    'bottleneck_level': analytics_obj.bottleneck_level
                }
                for analytics_obj in analytics
            ],
            'rejection_reasons': [
                {
                    'workflow_template': reason.workflow_template.name,
                    'time_period': reason.get_time_period_display(),
                    'reason_category': reason.reason_category,
                    'reason_count': reason.reason_count,
                    'percentage': reason.percentage,
                    'common_terms': reason.common_terms
                }
                for reason in reasons
            ]
        }
        
        # Return report data in the specified format
        if format == 'json':
            return report_data
        elif format == 'csv':
            # Implementation for CSV format
            # This would typically use Python's csv module
            return cls._generate_csv_report(report_data)
        elif format == 'pdf':
            # Implementation for PDF format
            # This would typically use a PDF generation library
            return cls._generate_pdf_report(report_data)
        elif format == 'excel':
            # Implementation for Excel format
            # This would typically use a library like openpyxl
            return cls._generate_excel_report(report_data)
        else:
            return report_data

    @classmethod
    def _generate_csv_report(cls, report_data):
        """
        Generate a CSV report from the report data.
        """
        # This is a placeholder implementation
        # In a real implementation, this would use Python's csv module
        return "CSV report data"

    @classmethod
    def _generate_pdf_report(cls, report_data):
        """
        Generate a PDF report from the report data.
        """
        # This is a placeholder implementation
        # In a real implementation, this would use a PDF generation library
        return "PDF report data"

    @classmethod
    def _generate_excel_report(cls, report_data):
        """
        Generate an Excel report from the report data.
        """
        # This is a placeholder implementation
        # In a real implementation, this would use a library like openpyxl
        return "Excel report data"