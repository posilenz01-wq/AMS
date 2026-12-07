# """
# Service for workflow audit trail.
# """

# import logging
# import json
# from datetime import datetime, timedelta
# from django.db.models import Q
# from django.utils import timezone
# from django.http import HttpRequest
# from django.utils.translation import gettext_lazy as _

# from apps.workflows.models_transaction import (
#     WorkflowTransactionHistory,
#     WorkflowTransaction,
#     ApprovalTask
# )

# logger = logging.getLogger(__name__)


# class AuditTrailService:
#     """
#     Service for managing workflow audit trail.
#     """

#     @classmethod
#     def record_audit_event(cls, workflow_transaction, action_type, user, approval_level=None, 
#                           comments=None, metadata=None, request=None):
#         """
#         Record an audit event for a workflow transaction.
        
#         Args:
#             workflow_transaction: WorkflowTransaction object
#             action_type: Type of action (submission, approval, rejection, etc.)
#             user: User who performed the action
#             approval_level: Level at which action occurred (optional)
#             comments: Comments related to the action (optional)
#             metadata: Additional contextual information (optional)
#             request: HTTP request object (optional, for IP and user agent)
            
#         Returns:
#             Created WorkflowTransactionHistory object
#         """
#         try:
#             # Extract IP address and user agent from request if provided
#             ip_address = None
#             user_agent = None
            
#             if request and isinstance(request, HttpRequest):
#                 ip_address = cls._get_client_ip(request)
#                 user_agent = request.META.get('HTTP_USER_AGENT', '')
            
#             # Create audit record
#             audit_record = WorkflowTransactionHistory.objects.create(
#                 workflow_transaction=workflow_transaction,
#                 action_type=action_type,
#                 user=user,
#                 approval_level=approval_level.level if approval_level else None,
#                 comments=comments or '',
#                 metadata=metadata or {},
#                 ip_address=ip_address,
#                 user_agent=user_agent
#             )
            
#             logger.info(f"Audit event recorded: {action_type} for transaction {workflow_transaction.transaction_id}")
            
#             return audit_record
        
#         except Exception as e:
#             logger.exception(f"Error recording audit event: {str(e)}")
#             # Still create a basic record even if there's an error
#             return WorkflowTransactionHistory.objects.create(
#                 workflow_transaction=workflow_transaction,
#                 action_type=action_type,
#                 user=user,
#                 comments=f"Error recording full audit details: {str(e)}"
#             )

#     @classmethod
#     def _get_client_ip(cls, request):
#         """
#         Get the client IP address from a request.
        
#         Args:
#             request: HTTP request object
            
#         Returns:
#             IP address string
#         """
#         x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
#         if x_forwarded_for:
#             ip = x_forwarded_for.split(',')[0]
#         else:
#             ip = request.META.get('REMOTE_ADDR')
#         return ip

#     @classmethod
#     def get_entity_audit_trail(cls, entity_type, entity_id, start_date=None, end_date=None, 
#                               action_types=None, user_id=None, limit=None, offset=None):
#         """
#         Get audit trail for a specific entity.
        
#         Args:
#             entity_type: Type of entity (workflow_transaction, approval_task)
#             entity_id: ID of the entity
#             start_date: Start date for filtering (optional)
#             end_date: End date for filtering (optional)
#             action_types: List of action types to filter by (optional)
#             user_id: User ID to filter by (optional)
#             limit: Maximum number of records to return (optional)
#             offset: Offset for pagination (optional)
            
#         Returns:
#             QuerySet of WorkflowTransactionHistory objects
#         """
#         if entity_type == 'workflow_transaction':
#             audit_trail = WorkflowTransactionHistory.objects.filter(
#                 workflow_transaction_id=entity_id
#             )
#         elif entity_type == 'approval_task':
#             # For approval tasks, we need to get the workflow transaction first
#             try:
#                 task = ApprovalTask.objects.get(id=entity_id)
#                 audit_trail = WorkflowTransactionHistory.objects.filter(
#                     workflow_transaction=task.workflow_transaction,
#                     approval_level=task.approval_level.level
#                 )
#             except ApprovalTask.DoesNotExist:
#                 return WorkflowTransactionHistory.objects.none()
#         else:
#             return WorkflowTransactionHistory.objects.none()
        
#         # Apply filters
#         if start_date:
#             audit_trail = audit_trail.filter(action_date__gte=start_date)
        
#         if end_date:
#             audit_trail = audit_trail.filter(action_date__lte=end_date)
        
#         if action_types:
#             audit_trail = audit_trail.filter(action_type__in=action_types)
        
#         if user_id:
#             audit_trail = audit_trail.filter(user_id=user_id)
        
#         # Apply pagination
#         if offset is not None:
#             audit_trail = audit_trail[offset:]
        
#         if limit is not None:
#             audit_trail = audit_trail[:limit]
        
#         return audit_trail

#     @classmethod
#     def search_audit_trail(cls, search_term=None, entity_type=None, start_date=None, end_date=None,
#                           action_types=None, user_id=None, ip_address=None, limit=None, offset=None):
#         """
#         Search across all audit records.
        
#         Args:
#             search_term: Term to search for in comments and metadata (optional)
#             entity_type: Type of entity to filter by (optional)
#             start_date: Start date for filtering (optional)
#             end_date: End date for filtering (optional)
#             action_types: List of action types to filter by (optional)
#             user_id: User ID to filter by (optional)
#             ip_address: IP address to filter by (optional)
#             limit: Maximum number of records to return (optional)
#             offset: Offset for pagination (optional)
            
#         Returns:
#             QuerySet of WorkflowTransactionHistory objects
#         """
#         audit_trail = WorkflowTransactionHistory.objects.all()
        
#         # Apply search term
#         if search_term:
#             audit_trail = audit_trail.filter(
#                 Q(comments__icontains=search_term) |
#                 Q(action_type__icontains=search_term) |
#                 Q(metadata__icontains=search_term) |
#                 Q(workflow_transaction__transaction_id__icontains=search_term)
#             )
        
#         # Apply entity type filter
#         if entity_type:
#             if entity_type == 'workflow_transaction':
#                 # Already filtered by workflow_transaction
#                 pass
#             elif entity_type == 'approval_task':
#                 # Filter by records with approval_level not null
#                 audit_trail = audit_trail.exclude(approval_level=None)
#             else:
#                 # Unknown entity type
#                 return WorkflowTransactionHistory.objects.none()
        
#         # Apply date filters
#         if start_date:
#             audit_trail = audit_trail.filter(action_date__gte=start_date)
        
#         if end_date:
#             audit_trail = audit_trail.filter(action_date__lte=end_date)
        
#         # Apply action type filter
#         if action_types:
#             audit_trail = audit_trail.filter(action_type__in=action_types)
        
#         # Apply user filter
#         if user_id:
#             audit_trail = audit_trail.filter(user_id=user_id)
        
#         # Apply IP address filter
#         if ip_address:
#             audit_trail = audit_trail.filter(ip_address=ip_address)
        
#         # Apply pagination
#         if offset is not None:
#             audit_trail = audit_trail[offset:]
        
#         if limit is not None:
#             audit_trail = audit_trail[:limit]
        
#         return audit_trail

#     @classmethod
#     def generate_compliance_report(cls, report_type, start_date=None, end_date=None, 
#                                   workflow_template_id=None, format='json'):
#         """
#         Generate a compliance report from audit trail data.
        
#         Args:
#             report_type: Type of compliance report (activity, approval, rejection, etc.)
#             start_date: Start date for report period (optional)
#             end_date: End date for report period (optional)
#             workflow_template_id: ID of workflow template to filter by (optional)
#             format: Report format (json, csv, pdf, excel)
            
#         Returns:
#             Report data in the specified format
#         """
#         # Set default date range if not provided
#         if not end_date:
#             end_date = timezone.now()
        
#         if not start_date:
#             # Default to 30 days before end date
#             start_date = end_date - timedelta(days=30)
        
#         # Get transactions for the specified template
#         transactions = WorkflowTransaction.objects.all()
        
#         if workflow_template_id:
#             transactions = transactions.filter(workflow_template_id=workflow_template_id)
        
#         transaction_ids = transactions.values_list('id', flat=True)
        
#         # Get audit records for these transactions
#         audit_records = WorkflowTransactionHistory.objects.filter(
#             workflow_transaction_id__in=transaction_ids,
#             action_date__gte=start_date,
#             action_date__lte=end_date
#         )
        
#         # Generate report based on type
#         if report_type == 'activity':
#             report_data = cls._generate_activity_report(audit_records)
#         elif report_type == 'approval':
#             report_data = cls._generate_approval_report(audit_records)
#         elif report_type == 'rejection':
#             report_data = cls._generate_rejection_report(audit_records)
#         elif report_type == 'sla':
#             report_data = cls._generate_sla_report(audit_records, transactions)
#         else:
#             report_data = cls._generate_general_report(audit_records)
        
#         # Format report
#         if format == 'json':
#             return report_data
#         elif format == 'csv':
#             return cls._format_report_as_csv(report_data)
#         elif format == 'pdf':
#             return cls._format_report_as_pdf(report_data)
#         elif format == 'excel':
#             return cls._format_report_as_excel(report_data)
#         else:
#             return report_data

#     @classmethod
#     def _generate_activity_report(cls, audit_records):
#         """
#         Generate an activity report from audit records.
        
#         Args:
#             audit_records: QuerySet of WorkflowTransactionHistory objects
            
#         Returns:
#             Report data dictionary
#         """
#         # Group records by action type
#         action_counts = {}
#         for record in audit_records:
#             action_type = record.action_type
#             if action_type not in action_counts:
#                 action_counts[action_type] = 0
#             action_counts[action_type] += 1
        
#         # Group records by user
#         user_activity = {}
#         for record in audit_records:
#             user_id = record.user_id
#             user_name = f"{record.user.first_name} {record.user.last_name}" if record.user else "Unknown"
            
#             if user_id not in user_activity:
#                 user_activity[user_id] = {
#                     'user_name': user_name,
#                     'total_actions': 0,
#                     'actions': {}
#                 }
            
#             user_activity[user_id]['total_actions'] += 1
            
#             action_type = record.action_type
#             if action_type not in user_activity[user_id]['actions']:
#                 user_activity[user_id]['actions'][action_type] = 0
            
#             user_activity[user_id]['actions'][action_type] += 1
        
#         # Group records by date
#         date_activity = {}
#         for record in audit_records:
#             date_str = record.action_date.date().isoformat()
            
#             if date_str not in date_activity:
#                 date_activity[date_str] = 0
            
#             date_activity[date_str] += 1
        
#         return {
#             'total_records': audit_records.count(),
#             'action_counts': action_counts,
#             'user_activity': user_activity,
#             'date_activity': date_activity
#         }

#     @classmethod
#     def _generate_approval_report(cls, audit_records):
#         """
#         Generate an approval report from audit records.
        
#         Args:
#             audit_records: QuerySet of WorkflowTransactionHistory objects
            
#         Returns:
#             Report data dictionary
#         """
#         # Filter for approval actions
#         approval_records = audit_records.filter(action_type='approval')
        
#         # Group by workflow template
#         template_approvals = {}
#         for record in approval_records:
#             template_id = record.workflow_transaction.workflow_template_id
#             template_name = record.workflow_transaction.workflow_template.name
            
#             if template_id not in template_approvals:
#                 template_approvals[template_id] = {
#                     'template_name': template_name,
#                     'approval_count': 0,
#                     'level_counts': {}
#                 }
            
#             template_approvals[template_id]['approval_count'] += 1
            
#             level = record.approval_level
#             if level is not None:
#                 if level not in template_approvals[template_id]['level_counts']:
#                     template_approvals[template_id]['level_counts'][level] = 0
                
#                 template_approvals[template_id]['level_counts'][level] += 1
        
#         # Calculate approval times
#         approval_times = []
#         for record in approval_records:
#             # Find the task assignment record
#             assignment_record = audit_records.filter(
#                 workflow_transaction=record.workflow_transaction,
#                 approval_level=record.approval_level,
#                 action_type='task_assignment'
#             ).order_by('action_date').first()
            
#             if assignment_record:
#                 approval_time = record.action_date - assignment_record.action_date
#                 approval_times.append(approval_time.total_seconds())
        
#         # Calculate statistics
#         avg_approval_time = sum(approval_times) / len(approval_times) if approval_times else 0
        
#         return {
#             'total_approvals': approval_records.count(),
#             'template_approvals': template_approvals,
#             'average_approval_time_seconds': avg_approval_time
#         }

#     @classmethod
#     def _generate_rejection_report(cls, audit_records):
#         """
#         Generate a rejection report from audit records.
        
#         Args:
#             audit_records: QuerySet of WorkflowTransactionHistory objects
            
#         Returns:
#             Report data dictionary
#         """
#         # Filter for rejection actions
#         rejection_records = audit_records.filter(action_type='rejection')
        
#         # Group by workflow template
#         template_rejections = {}
#         for record in rejection_records:
#             template_id = record.workflow_transaction.workflow_template_id
#             template_name = record.workflow_transaction.workflow_template.name
            
#             if template_id not in template_rejections:
#                 template_rejections[template_id] = {
#                     'template_name': template_name,
#                     'rejection_count': 0,
#                     'level_counts': {},
#                     'common_reasons': {}
#                 }
            
#             template_rejections[template_id]['rejection_count'] += 1
            
#             level = record.approval_level
#             if level is not None:
#                 if level not in template_rejections[template_id]['level_counts']:
#                     template_rejections[template_id]['level_counts'][level] = 0
                
#                 template_rejections[template_id]['level_counts'][level] += 1
            
#             # Extract rejection reasons from comments
#             if record.comments:
#                 # Simple word frequency analysis
#                 words = record.comments.lower().split()
#                 for word in words:
#                     if len(word) > 3:  # Ignore short words
#                         if word not in template_rejections[template_id]['common_reasons']:
#                             template_rejections[template_id]['common_reasons'][word] = 0
                        
#                         template_rejections[template_id]['common_reasons'][word] += 1
        
#         # Sort common reasons by frequency
#         for template_id in template_rejections:
#             common_reasons = template_rejections[template_id]['common_reasons']
#             template_rejections[template_id]['common_reasons'] = dict(
#                 sorted(common_reasons.items(), key=lambda x: x[1], reverse=True)[:10]
#             )
        
#         return {
#             'total_rejections': rejection_records.count(),
#             'template_rejections': template_rejections
#         }

#     @classmethod
#     def _generate_sla_report(cls, audit_records, transactions):
#         """
#         Generate an SLA compliance report.
        
#         Args:
#             audit_records: QuerySet of WorkflowTransactionHistory objects
#             transactions: QuerySet of WorkflowTransaction objects
            
#         Returns:
#             Report data dictionary
#         """
#         # Get completed transactions
#         completed_transactions = transactions.filter(
#             status__in=['approved', 'completed', 'rejected']
#         )
        
#         # Calculate SLA compliance
#         sla_data = {
#             'total_transactions': completed_transactions.count(),
#             'sla_compliant': 0,
#             'sla_breached': 0,
#             'template_compliance': {}
#         }
        
#         for transaction in completed_transactions:
#             # Check if transaction had an estimated completion date
#             if transaction.estimated_completion_date:
#                 is_compliant = transaction.completion_date <= transaction.estimated_completion_date
                
#                 if is_compliant:
#                     sla_data['sla_compliant'] += 1
#                 else:
#                     sla_data['sla_breached'] += 1
                
#                 # Group by template
#                 template_id = transaction.workflow_template_id
#                 template_name = transaction.workflow_template.name
                
#                 if template_id not in sla_data['template_compliance']:
#                     sla_data['template_compliance'][template_id] = {
#                         'template_name': template_name,
#                         'total': 0,
#                         'compliant': 0,
#                         'breached': 0,
#                         'compliance_rate': 0
#                     }
                
#                 sla_data['template_compliance'][template_id]['total'] += 1
                
#                 if is_compliant:
#                     sla_data['template_compliance'][template_id]['compliant'] += 1
#                 else:
#                     sla_data['template_compliance'][template_id]['breached'] += 1
        
#         # Calculate compliance rates
#         if sla_data['total_transactions'] > 0:
#             for template_id in sla_data['template_compliance']:
#                 template_data = sla_data['template_compliance'][template_id]
#                 if template_data['total'] > 0:
#                     template_data['compliance_rate'] = (template_data['compliant'] / template_data['total']) * 100
        
#         return sla_data

#     @classmethod
#     def _generate_general_report(cls, audit_records):
#         """
#         Generate a general audit report.
        
#         Args:
#             audit_records: QuerySet of WorkflowTransactionHistory objects
            
#         Returns:
#             Report data dictionary
#         """
#         return {
#             'total_records': audit_records.count(),
#             'records': [
#                 {
#                     'id': record.id,
#                     'transaction_id': record.workflow_transaction.transaction_id,
#                     'action_type': record.action_type,
#                     'action_date': record.action_date.isoformat(),
#                     'user': f"{record.user.first_name} {record.user.last_name}" if record.user else "Unknown",
#                     'approval_level': record.approval_level,
#                     'comments': record.comments,
#                     'ip_address': record.ip_address,
#                     'user_agent': record.user_agent
#                 }
#                 for record in audit_records
#             ]
#         }

#     @classmethod
#     def _format_report_as_csv(cls, report_data):
#         """
#         Format report data as CSV.
        
#         Args:
#             report_data: Report data dictionary
            
#         Returns:
#             CSV string
#         """
#         # This is a placeholder implementation
#         # In a real implementation, this would use Python's csv module
#         return "CSV report data"

#     @classmethod
#     def _format_report_as_pdf(cls, report_data):
#         """
#         Format report data as PDF.
        
#         Args:
#             report_data: Report data dictionary
            
#         Returns:
#             PDF data
#         """
#         # This is a placeholder implementation
#         # In a real implementation, this would use a PDF generation library
#         return "PDF report data"

#     @classmethod
#     def _format_report_as_excel(cls, report_data):
#         """
#         Format report data as Excel.
        
#         Args:
#             report_data: Report data dictionary
            
#         Returns:
#             Excel data
#         """
#         # This is a placeholder implementation
#         # In a real implementation, this would use a library like openpyxl
#         return "Excel report data"

#     @classmethod
#     def get_audit_access_log(cls, start_date=None, end_date=None, user_id=None, limit=None, offset=None):
#         """
#         Get log of audit trail access.
        
#         Args:
#             start_date: Start date for filtering (optional)
#             end_date: End date for filtering (optional)
#             user_id: User ID to filter by (optional)
#             limit: Maximum number of records to return (optional)
#             offset: Offset for pagination (optional)
            
#         Returns:
#             QuerySet of WorkflowTransactionHistory objects for audit access
#         """
#         # Filter for audit access actions
#         audit_access_records = WorkflowTransactionHistory.objects.filter(
#             action_type='audit_access'
#         )
        
#         # Apply date filters
#         if start_date:
#             audit_access_records = audit_access_records.filter(action_date__gte=start_date)
        
#         if end_date:
#             audit_access_records = audit_access_records.filter(action_date__lte=end_date)
        
#         # Apply user filter
#         if user_id:
#             audit_access_records = audit_access_records.filter(user_id=user_id)
        
#         # Apply pagination
#         if offset is not None:
#             audit_access_records = audit_access_records[offset:]
        
#         if limit is not None:
#             audit_access_records = audit_access_records[:limit]
        
#         return audit_access_records

#     @classmethod
#     def record_audit_access(cls, user, search_criteria, results_count, request=None):
#         """
#         Record an audit access event.
        
#         Args:
#             user: User who accessed the audit trail
#             search_criteria: Search criteria used
#             results_count: Number of results returned
#             request: HTTP request object (optional, for IP and user agent)
            
#         Returns:
#             Created WorkflowTransactionHistory object
#         """
#         try:
#             # Extract IP address and user agent from request if provided
#             ip_address = None
#             user_agent = None
            
#             if request and isinstance(request, HttpRequest):
#                 ip_address = cls._get_client_ip(request)
#                 user_agent = request.META.get('HTTP_USER_AGENT', '')
            
#             # Create a special audit record for audit access
#             # We use a dummy transaction for this purpose
#             dummy_transaction = WorkflowTransaction.objects.first()
            
#             if not dummy_transaction:
#                 logger.warning("No workflow transaction found for audit access record")
#                 return None
            
#             metadata = {
#                 'search_criteria': search_criteria,
#                 'results_count': results_count
#             }
            
#             audit_record = WorkflowTransactionHistory.objects.create(
#                 workflow_transaction=dummy_transaction,
#                 action_type='audit_access',
#                 user=user,
#                 comments=f"Audit trail accessed with {results_count} results",
#                 metadata=metadata,
#                 ip_address=ip_address,
#                 user_agent=user_agent
#             )
            
#             logger.info(f"Audit access recorded for user {user.username}")
            
#             return audit_record
        
#         except Exception as e:
#             logger.exception(f"Error recording audit access: {str(e)}")
#             return None