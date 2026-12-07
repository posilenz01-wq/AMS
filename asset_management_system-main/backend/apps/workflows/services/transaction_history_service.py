"""
Service for accessing workflow transaction history.
"""

import logging
import csv
import io
from datetime import datetime, timedelta
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.db.models import Q, Count, F
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.conf import settings

from apps.workflows.models_transaction import (
    WorkflowTransaction,
    WorkflowTransactionHistory,
    WorkflowStatus
)
from apps.workflows.enums import EntityType

logger = logging.getLogger(__name__)


class TransactionHistoryService:
    """
    Service for accessing workflow transaction history.
    """
    
    @classmethod
    def get_transaction_history(cls, transaction_id, page=1, page_size=20):
        """
        Get the history for a specific workflow transaction.
        
        Args:
            transaction_id: The ID of the workflow transaction.
            page: Page number for pagination.
            page_size: Number of items per page.
            
        Returns:
            dict: A dictionary containing the transaction history and pagination info.
        """
        try:
            transaction = WorkflowTransaction.objects.get(id=transaction_id)
        except WorkflowTransaction.DoesNotExist:
            raise ValidationError(_("Workflow transaction not found."))
        
        # Get the total count
        total_count = WorkflowTransactionHistory.objects.filter(
            workflow_transaction=transaction
        ).count()
        
        # Calculate pagination
        total_pages = (total_count + page_size - 1) // page_size
        start_index = (page - 1) * page_size
        end_index = start_index + page_size
        
        # Get the history entries
        history_entries = WorkflowTransactionHistory.objects.filter(
            workflow_transaction=transaction
        ).order_by('-action_date')[start_index:end_index]
        
        # Build the response
        result = {
            'transaction': {
                'id': transaction.id,
                'transaction_id': transaction.transaction_id,
                'workflow_template': {
                    'id': transaction.workflow_template.id,
                    'name': transaction.workflow_template.name,
                    'entity_type': transaction.workflow_template.entity_type,
                    'entity_type_display': transaction.workflow_template.get_entity_type_display(),
                    'event_type': transaction.workflow_template.event_type,
                    'event_type_display': transaction.workflow_template.get_event_type_display()
                },
                'status': transaction.status,
                'status_display': transaction.get_status_display(),
                'submission_date': transaction.submission_date,
                'completion_date': transaction.completion_date
            },
            'history': [
                {
                    'id': entry.id,
                    'action_type': entry.action_type,
                    'action_date': entry.action_date,
                    'user': {
                        'id': entry.user.id,
                        'username': entry.user.username,
                        'email': entry.user.email,
                        'full_name': f"{entry.user.first_name} {entry.user.last_name}".strip()
                    } if entry.user else None,
                    'approval_level': entry.approval_level,
                    'comments': entry.comments,
                    'metadata': entry.metadata,
                    'ip_address': entry.ip_address,
                    'user_agent': entry.user_agent
                }
                for entry in history_entries
            ],
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total_count': total_count,
                'total_pages': total_pages
            }
        }
        
        return result
    
    @classmethod
    def search_transaction_history(cls, action_type=None, user_id=None, date_from=None, date_to=None, 
                                  workflow_type=None, transaction_id=None, page=1, page_size=20):
        """
        Search across transaction history.
        
        Args:
            action_type: Optional action type filter.
            user_id: Optional user ID filter.
            date_from: Optional start date filter.
            date_to: Optional end date filter.
            workflow_type: Optional workflow type filter.
            transaction_id: Optional transaction ID filter.
            page: Page number for pagination.
            page_size: Number of items per page.
            
        Returns:
            dict: A dictionary containing the search results and pagination info.
        """
        # Build the query
        query = Q()
        
        # Add action type filter if provided
        if action_type:
            query &= Q(action_type=action_type)
        
        # Add user filter if provided
        if user_id:
            query &= Q(user_id=user_id)
        
        # Add date range filter if provided
        if date_from:
            query &= Q(action_date__gte=date_from)
        if date_to:
            query &= Q(action_date__lte=date_to)
        
        # Add workflow type filter if provided
        if workflow_type:
            query &= Q(workflow_transaction__workflow_template__entity_type=workflow_type)
        
        # Add transaction ID filter if provided
        if transaction_id:
            query &= Q(workflow_transaction__transaction_id__icontains=transaction_id)
        
        # Get the total count
        total_count = WorkflowTransactionHistory.objects.filter(query).count()
        
        # Calculate pagination
        total_pages = (total_count + page_size - 1) // page_size
        start_index = (page - 1) * page_size
        end_index = start_index + page_size
        
        # Get the history entries
        history_entries = WorkflowTransactionHistory.objects.filter(query).order_by('-action_date')[start_index:end_index]
        
        # Build the response
        result = {
            'history': [
                {
                    'id': entry.id,
                    'action_type': entry.action_type,
                    'action_type_display': (
                        'transaction_generated'
                        if entry.action_type == 'level_change' and entry.approval_level == 1
                        else f"moved_to_level_{entry.approval_level}"
                        if (
                            entry.action_type == 'level_change'
                            and entry.approval_level is not None
                            and entry.approval_level > 1
                        )
                        else entry.action_type
                    ),
                    'action_date': entry.action_date,
                    'user': {
                        'id': entry.user.id,
                        'username': entry.user.username,
                        'email': entry.user.email,
                        'full_name': f"{entry.user.first_name} {entry.user.last_name}".strip()
                    } if entry.user else None,
                    'approval_level': entry.approval_level,
                    'comments': entry.comments,
                    'metadata': entry.metadata,
                    'ip_address': entry.ip_address,
                    'user_agent': entry.user_agent,
                    'transaction': {
                        'id': entry.workflow_transaction.id,
                        'transaction_id': entry.workflow_transaction.transaction_id,
                        'workflow_template': {
                            'id': entry.workflow_transaction.workflow_template.id,
                            'name': entry.workflow_transaction.workflow_template.name,
                            'entity_type': entry.workflow_transaction.workflow_template.entity_type,
                            'entity_type_display': entry.workflow_transaction.workflow_template.get_entity_type_display(),
                            'event_type': entry.workflow_transaction.workflow_template.event_type,
                            'event_type_display': entry.workflow_transaction.workflow_template.get_event_type_display()
                        },
                        'status': entry.workflow_transaction.status,
                        'status_display': entry.workflow_transaction.get_status_display()
                    }
                }
                for entry in history_entries
            ],
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total_count': total_count,
                'total_pages': total_pages
            }
        }
        
        return result
    
    @classmethod
    def lookup_transaction_by_id(cls, transaction_id_query):
        """
        Look up a workflow transaction by its transaction ID.
        
        Args:
            transaction_id_query: The transaction ID to look up.
            
        Returns:
            dict: A dictionary containing the transaction information.
        """
        try:
            transaction = WorkflowTransaction.objects.get(transaction_id=transaction_id_query)
        except WorkflowTransaction.DoesNotExist:
            # Try a partial match
            transactions = WorkflowTransaction.objects.filter(
                transaction_id__icontains=transaction_id_query
            ).order_by('-submission_date')
            
            if not transactions.exists():
                raise ValidationError(_("No workflow transactions found matching the provided ID."))
            
            # Return the first match
            transaction = transactions.first()
        
        # Build the response
        result = {
            'id': transaction.id,
            'transaction_id': transaction.transaction_id,
            'workflow_template': {
                'id': transaction.workflow_template.id,
                'name': transaction.workflow_template.name,
                'entity_type': transaction.workflow_template.entity_type,
                'entity_type_display': transaction.workflow_template.get_entity_type_display(),
                'event_type': transaction.workflow_template.event_type,
                'event_type_display': transaction.workflow_template.get_event_type_display()
            },
            'initiator': {
                'id': transaction.initiator.id,
                'username': transaction.initiator.username,
                'email': transaction.initiator.email,
                'full_name': f"{transaction.initiator.first_name} {transaction.initiator.last_name}".strip()
            },
            'status': transaction.status,
            'status_display': transaction.get_status_display(),
            'current_approval_level': transaction.current_approval_level,
            'submission_date': transaction.submission_date,
            'completion_date': transaction.completion_date,
            'reference_object_type': transaction.ref_object_type.model if transaction.ref_object_type else None,
            'reference_object_id': str(transaction.ref_object_id) if transaction.ref_object_id else None,
            'ref_object_type': transaction.ref_object_type.model if transaction.ref_object_type else None,
            'ref_object_id': str(transaction.ref_object_id) if transaction.ref_object_id else None,
        }
        
        return result
    
    @classmethod
    def export_transaction_history(cls, transaction_id, export_format='csv'):
        """
        Export the history for a specific workflow transaction.
        
        Args:
            transaction_id: The ID of the workflow transaction.
            export_format: The format to export to (csv, pdf, excel).
            
        Returns:
            HttpResponse: A response containing the exported data.
        """
        try:
            transaction = WorkflowTransaction.objects.get(id=transaction_id)
        except WorkflowTransaction.DoesNotExist:
            raise ValidationError(_("Workflow transaction not found."))
        
        # Get all history entries
        history_entries = WorkflowTransactionHistory.objects.filter(
            workflow_transaction=transaction
        ).order_by('-action_date')
        
        if export_format == 'csv':
            return cls._export_to_csv(transaction, history_entries)
        elif export_format == 'pdf':
            return cls._export_to_pdf(transaction, history_entries)
        elif export_format == 'excel':
            return cls._export_to_excel(transaction, history_entries)
        else:
            raise ValidationError(_("Unsupported export format."))
    
    @classmethod
    def _export_to_csv(cls, transaction, history_entries):
        """
        Export transaction history to CSV.
        
        Args:
            transaction: The workflow transaction.
            history_entries: The history entries to export.
            
        Returns:
            HttpResponse: A response containing the CSV data.
        """
        # Create a CSV file
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write the header
        writer.writerow([
            'Transaction ID',
            'Action Type',
            'Action Date',
            'User',
            'Approval Level',
            'Comments',
            'IP Address'
        ])
        
        # Write the data
        for entry in history_entries:
            writer.writerow([
                transaction.transaction_id,
                entry.action_type,
                entry.action_date.strftime('%Y-%m-%d %H:%M:%S'),
                f"{entry.user.first_name} {entry.user.last_name}".strip() if entry.user else 'System',
                entry.approval_level,
                entry.comments,
                entry.ip_address
            ])
        
        # Create the response
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{transaction.transaction_id}_history.csv"'
        
        return response
    
    @classmethod
    def _export_to_pdf(cls, transaction, history_entries):
        """
        Export transaction history to PDF.
        
        Args:
            transaction: The workflow transaction.
            history_entries: The history entries to export.
            
        Returns:
            HttpResponse: A response containing the PDF data.
        """
        # This is a placeholder implementation
        # In a real implementation, you would use a PDF generation library
        # such as ReportLab or WeasyPrint
        
        # For now, we'll just return a simple HTML response
        html = render_to_string('workflows/transaction_history_pdf.html', {
            'transaction': transaction,
            'history_entries': history_entries,
            'generated_at': timezone.now()
        })
        
        response = HttpResponse(html, content_type='text/html')
        response['Content-Disposition'] = f'attachment; filename="{transaction.transaction_id}_history.html"'
        
        return response
    
    @classmethod
    def _export_to_excel(cls, transaction, history_entries):
        """
        Export transaction history to Excel.
        
        Args:
            transaction: The workflow transaction.
            history_entries: The history entries to export.
            
        Returns:
            HttpResponse: A response containing the Excel data.
        """
        # This is a placeholder implementation
        # In a real implementation, you would use a library like openpyxl
        # to generate an Excel file
        
        # For now, we'll just return a CSV file
        return cls._export_to_csv(transaction, history_entries)
    
    @classmethod
    def get_audit_trail(cls, transaction_id, page=1, page_size=20):
        """
        Get the audit trail for a specific workflow transaction.
        
        Args:
            transaction_id: The ID of the workflow transaction.
            page: Page number for pagination.
            page_size: Number of items per page.
            
        Returns:
            dict: A dictionary containing the audit trail and pagination info.
        """
        # This is a placeholder implementation
        # In a real implementation, you would have a separate model for audit trail entries
        # For now, we'll just return the transaction history
        
        return cls.get_transaction_history(transaction_id, page, page_size)
    
    @classmethod
    def generate_compliance_report(cls, start_date=None, end_date=None, workflow_type=None):
        """
        Generate a compliance report for workflow transactions.
        
        Args:
            start_date: Optional start date filter.
            end_date: Optional end date filter.
            workflow_type: Optional workflow type filter.
            
        Returns:
            dict: A dictionary containing the compliance report data.
        """
        # Build the query
        query = Q()
        
        # Add date range filter if provided
        if start_date:
            query &= Q(submission_date__gte=start_date)
        else:
            # Default to the last 30 days
            start_date = timezone.now() - timedelta(days=30)
            query &= Q(submission_date__gte=start_date)
            
        if end_date:
            query &= Q(submission_date__lte=end_date)
        else:
            # Default to now
            end_date = timezone.now()
            query &= Q(submission_date__lte=end_date)
        
        # Add workflow type filter if provided
        if workflow_type:
            query &= Q(workflow_template__entity_type=workflow_type)
        
        # Get the transactions
        transactions = WorkflowTransaction.objects.filter(query)
        
        # Calculate statistics
        total_transactions = transactions.count()
        approved_transactions = transactions.filter(status=WorkflowStatus.APPROVED).count()
        rejected_transactions = transactions.filter(status=WorkflowStatus.REJECTED).count()
        pending_transactions = transactions.filter(
            status__in=[WorkflowStatus.PENDING, WorkflowStatus.IN_PROGRESS]
        ).count()
        
        # Calculate approval rate
        approval_rate = 0
        if total_transactions > 0:
            completed_transactions = approved_transactions + rejected_transactions
            if completed_transactions > 0:
                approval_rate = (approved_transactions / completed_transactions) * 100
        
        # Calculate average processing time
        avg_processing_time = None
        completed_transactions = transactions.filter(
            status__in=[WorkflowStatus.APPROVED, WorkflowStatus.REJECTED],
            completion_date__isnull=False
        )
        
        if completed_transactions.exists():
            # Calculate the average time between submission and completion
            total_seconds = 0
            count = 0
            
            for transaction in completed_transactions:
                if transaction.submission_date and transaction.completion_date:
                    delta = transaction.completion_date - transaction.submission_date
                    total_seconds += delta.total_seconds()
                    count += 1
            
            if count > 0:
                avg_seconds = total_seconds / count
                avg_processing_time = timedelta(seconds=avg_seconds)
        
        # Calculate SLA compliance rate
        sla_compliant_count = 0
        sla_total_count = 0
        
        for transaction in completed_transactions:
            if transaction.estimated_completion_date:
                sla_total_count += 1
                if transaction.completion_date <= transaction.estimated_completion_date:
                    sla_compliant_count += 1
        
        sla_compliance_rate = 0
        if sla_total_count > 0:
            sla_compliance_rate = (sla_compliant_count / sla_total_count) * 100
        
        # Build the response
        result = {
            'report_period': {
                'start_date': start_date,
                'end_date': end_date
            },
            'workflow_type': workflow_type,
            'workflow_type_display': EntityType(workflow_type).label if workflow_type in EntityType.values else None,
            'statistics': {
                'total_transactions': total_transactions,
                'approved_transactions': approved_transactions,
                'rejected_transactions': rejected_transactions,
                'pending_transactions': pending_transactions,
                'approval_rate': approval_rate,
                'avg_processing_time': avg_processing_time,
                'sla_compliance_rate': sla_compliance_rate
            },
            'transactions_by_status': {
                'approved': approved_transactions,
                'rejected': rejected_transactions,
                'pending': pending_transactions
            },
            'generated_at': timezone.now()
        }
        
        return result