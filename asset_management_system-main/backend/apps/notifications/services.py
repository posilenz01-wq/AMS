"""
Service for notifications.
"""

import logging
import json
from django.utils import timezone
from django.template import Template, Context
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Q

from apps.notifications.models import (
    Notification,
    NotificationPreference,
    NotificationTemplate,
    NotificationType,
    NotificationChannel,
    NotificationFrequency,
    NotificationStatus
)
from apps.workflows.models_transaction import (
    WorkflowTransaction,
    ApprovalTask,
    WorkflowStatus,
    ApprovalStatus
)

logger = logging.getLogger(__name__)
User = get_user_model()


class NotificationService:
    """
    Service for managing notifications.
    """

    @classmethod
    def create_notification(cls, user, notification_type, context_data, workflow_transaction=None, approval_task=None):
        """
        Create a notification for a user.
        
        Args:
            user: User to notify
            notification_type: Type of notification
            context_data: Dictionary of context data for the notification template
            workflow_transaction: Related workflow transaction (optional)
            approval_task: Related approval task (optional)
            
        Returns:
            Dictionary of created notifications by channel
        """
        # Check if user has preferences for this notification type
        preferences = NotificationPreference.objects.filter(
            user=user,
            notification_type=notification_type,
        ).first()

        # If a preference exists and is disabled, treat it as an explicit opt-out.
        if preferences and not preferences.enabled:
            return {}
        
        # If no preferences found, use default channels
        channels = preferences.channels if preferences else [NotificationChannel.IN_APP, NotificationChannel.EMAIL]
        
        # Get notification template
        template = NotificationTemplate.objects.filter(notification_type=notification_type).first()
        
        if not template:
            # Create a default template if none exists
            template = cls._create_default_template(notification_type)
        
        # Render notification content
        title = cls._render_template(template.title_template, context_data)
        message = cls._render_template(template.message_template, context_data)
        
        created_notifications = {}
        
        # Create notifications for each channel
        for channel in channels:
            notification = Notification.objects.create(
                user=user,
                notification_type=notification_type,
                title=title,
                message=message,
                workflow_transaction=workflow_transaction,
                approval_task=approval_task,
                channel=channel,
                metadata=context_data
            )

            created_notifications[channel] = notification

            # For in-app notifications, always mark as delivered so they appear in the UI
            # Real-time push is emitted by the Notification post_save signal on transaction commit.
            if channel == NotificationChannel.IN_APP:
                notification.mark_as_delivered()
            # For other channels, dispatch async — ops action is never blocked by notification sending
            elif not preferences or preferences.frequency == NotificationFrequency.IMMEDIATE:
                from apps.notifications.tasks import send_notification_async
                from apps.multi_tenancy.tenant_context import get_current_tenant_id
                client_org_id = get_current_tenant_id()
                if client_org_id:
                    send_notification_async.delay(str(notification.id), str(client_org_id))
                else:
                    cls.send_notification(notification)
        
        return created_notifications

    @classmethod
    def send_notification(cls, notification:Notification, raise_exceptions=False):
        """
        Send a notification through the appropriate channel.
        
        Args:
            notification: Notification object to send
            raise_exceptions: Whether to raise exceptions on failure         
            
        Returns:
            Boolean indicating success
        """
        if notification.status != NotificationStatus.PENDING:
            logger.warning(f"Notification {notification.id} is not in pending status")
            return False
        
        try:
            if notification.channel == NotificationChannel.IN_APP:
                # In-app notifications don't need to be sent, just marked as sent and delivered
                success = True
            elif notification.channel == NotificationChannel.EMAIL:
                success = cls._send_email_notification(notification)
            elif notification.channel == NotificationChannel.SMS:
                success = cls._send_sms_notification(notification)
            elif notification.channel == NotificationChannel.PUSH:
                success = cls._send_push_notification(notification)
            else:
                logger.error(f"Unknown notification channel: {notification.channel}")
                success = False
            
            if success:
                notification.mark_as_sent()
                
                # For in-app notifications, also mark as delivered so they appear in the UI
                if notification.channel == NotificationChannel.IN_APP:
                    notification.mark_as_delivered()
            else:
                notification.mark_as_failed()
            
            return success
        
        except Exception as e:
            logger.exception(f"Error sending notification {notification.id}: {str(e)}", exc_info=True)
            notification.mark_as_failed()

            if raise_exceptions:
                raise
            
            return False

    @classmethod
    def _send_email_notification(cls, notification):
        """
        Send an email notification.
        
        Args:
            notification: Notification object to send
            
        Returns:
            Boolean indicating success
        """
        from apps.core.email_backends.manager import MailManager

        try:
            template = NotificationTemplate.objects.filter(
                notification_type=notification.notification_type
            ).first()

            if not template or not template.email_subject_template or not template.email_body_template:
                subject = notification.title
                html_body = notification.message
                text_body = notification.message
            else:
                subject = cls._render_template(template.email_subject_template, notification.metadata)
                html_body = cls._render_template(template.email_body_template, notification.metadata)
                text_body = notification.message

            return MailManager.send(
                to=notification.user.email,
                subject=subject,
                html_body=html_body,
                text_body=text_body,
            )

        except Exception as e:
            logger.exception(f"Error sending email notification: {str(e)}")
            return False

    @classmethod
    def _send_sms_notification(cls, notification):
        """
        Send an SMS notification.
        
        Args:
            notification: Notification object to send
            
        Returns:
            Boolean indicating success
        """
        # This is a placeholder implementation
        # In a real implementation, this would use an SMS gateway
        logger.info(f"SMS notification would be sent to {notification.user.username}: {notification.message}")
        return True

    @classmethod
    def _send_push_notification(cls, notification):
        """
        Send a push notification.
        
        Args:
            notification: Notification object to send
            
        Returns:
            Boolean indicating success
        """
        # This is a placeholder implementation
        # In a real implementation, this would use a push notification service
        logger.info(f"Push notification would be sent to {notification.user.username}: {notification.message}")
        return True

    @classmethod
    def _render_template(cls, template_string, context_data):
        """
        Render a template string with context data.
        
        Args:
            template_string: Template string with {{variable}} placeholders
            context_data: Dictionary of context data
            
        Returns:
            Rendered string
        """
        try:
            template = Template(template_string)
            context = Context(context_data)
            return template.render(context)
        except Exception as e:
            logger.exception(f"Error rendering template: {str(e)}")
            return template_string

    @classmethod
    def _create_default_template(cls, notification_type):
        """
        Create a default notification template.
        
        Args:
            notification_type: Type of notification
            
        Returns:
            NotificationTemplate object
        """
        templates = {
            NotificationType.TASK_ASSIGNMENT: {
                'title': 'New Approval Task: {{workflow_transaction.workflow_template.name}}',
                'message': 'You have been assigned a new approval task for {{workflow_transaction.workflow_template.name}}.',
                'email_subject': 'New Approval Task: {{workflow_transaction.workflow_template.name}}',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>You have been assigned a new approval task for {{workflow_transaction.workflow_template.name}}.</p>
                    <p>Transaction ID: {{workflow_transaction.transaction_id}}</p>
                    <p>Please review and take action as soon as possible.</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'New approval task for {{workflow_transaction.workflow_template.name}}. Please review and take action.',
                'push': 'New approval task: {{workflow_transaction.workflow_template.name}}'
            },
            NotificationType.TASK_ASSIGNMENT_SSO: {
                'title': 'New Approval Task: {{workflow_transaction.workflow_template.name}}',
                'message': 'You have been assigned a new approval task for {{workflow_transaction.workflow_template.name}}.',
                'email_subject': 'Action Required: {{workflow_transaction.workflow_template.name}}',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>You have been assigned a new approval task for <strong>{{workflow_transaction.workflow_template.name}}</strong>.</p>
                    <p><strong>Transaction ID:</strong> {{workflow_transaction.transaction_id}}</p>
                    <p>Take action directly from this email:</p>
                    <p>
                      <a href="{{email_action.approve_url}}"
                         style="background-color:#28a745;color:white;padding:12px 24px;text-decoration:none;border-radius:4px;display:inline-block;margin-right:8px;">
                        Approve
                      </a>
                      <a href="{{email_action.decline_url}}"
                         style="background-color:#dc3545;color:white;padding:12px 24px;text-decoration:none;border-radius:4px;display:inline-block;">
                        Decline
                      </a>
                    </p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'New approval task for {{workflow_transaction.workflow_template.name}}. Please review and take action.',
                'push': 'New approval task: {{workflow_transaction.workflow_template.name}}'
            },
            NotificationType.TASK_REMINDER: {
                'title': 'Reminder: Pending Approval Task',
                'message': 'You have a pending approval task for {{workflow_transaction.workflow_template.name}} that requires your attention.',
                'email_subject': 'Reminder: Pending Approval Task',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>This is a reminder that you have a pending approval task for {{workflow_transaction.workflow_template.name}}.</p>
                    <p>Transaction ID: {{workflow_transaction.transaction_id}}</p>
                    <p>Please review and take action as soon as possible.</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'Reminder: Pending approval task for {{workflow_transaction.workflow_template.name}}.',
                'push': 'Reminder: Pending approval task'
            },
            NotificationType.WORKFLOW_APPROVAL: {
                'title': 'Workflow Approved: {{workflow_transaction.workflow_template.name}}',
                'message': 'Your workflow request for {{workflow_transaction.workflow_template.name}} has been approved.',
                'email_subject': 'Workflow Approved: {{workflow_transaction.workflow_template.name}}',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>Your workflow request for {{workflow_transaction.workflow_template.name}} has been approved.</p>
                    <p>Transaction ID: {{workflow_transaction.transaction_id}}</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'Your workflow request for {{workflow_transaction.workflow_template.name}} has been approved.',
                'push': 'Workflow approved: {{workflow_transaction.workflow_template.name}}'
            },
            NotificationType.WORKFLOW_REJECTION: {
                'title': 'Workflow Rejected: {{workflow_transaction.workflow_template.name}}',
                'message': 'Your workflow request for {{workflow_transaction.workflow_template.name}} has been rejected.',
                'email_subject': 'Workflow Rejected: {{workflow_transaction.workflow_template.name}}',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>Your workflow request for {{workflow_transaction.workflow_template.name}} has been rejected.</p>
                    <p>Transaction ID: {{workflow_transaction.transaction_id}}</p>
                    <p>Reason: {{rejection_reason}}</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'Your workflow request for {{workflow_transaction.workflow_template.name}} has been rejected.',
                'push': 'Workflow rejected: {{workflow_transaction.workflow_template.name}}'
            },
            NotificationType.WORKFLOW_COMPLETION: {
                'title': 'Workflow Completed: {{workflow_transaction.workflow_template.name}}',
                'message': 'Your workflow request for {{workflow_transaction.workflow_template.name}} has been completed successfully.',
                'email_subject': 'Workflow Completed: {{workflow_transaction.workflow_template.name}}',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>Your workflow request for <strong>{{workflow_transaction.workflow_template.name}}</strong> has been completed successfully.</p>
                    <p><strong>Transaction ID:</strong> {{workflow_transaction.transaction_id}}</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'Your workflow request for {{workflow_transaction.workflow_template.name}} has been completed.',
                'push': 'Workflow completed: {{workflow_transaction.workflow_template.name}}'
            },
            NotificationType.WORKFLOW_CANCELLATION: {
                'title': 'Workflow Cancelled: {{workflow_transaction.workflow_template.name}}',
                'message': 'Your workflow request for {{workflow_transaction.workflow_template.name}} has been cancelled.',
                'email_subject': 'Workflow Cancelled: {{workflow_transaction.workflow_template.name}}',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>Your workflow request for <strong>{{workflow_transaction.workflow_template.name}}</strong> has been cancelled.</p>
                    <p><strong>Transaction ID:</strong> {{workflow_transaction.transaction_id}}</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'Your workflow request for {{workflow_transaction.workflow_template.name}} has been cancelled.',
                'push': 'Workflow cancelled: {{workflow_transaction.workflow_template.name}}'
            },
            # Schedule-specific notification templates
            NotificationType.SCHEDULE_ACTIVITY_GENERATED: {
                'title': 'New Activity Generated: {{activity.activity_type.name}}',
                'message': 'A new {{activity.activity_type.name}} activity has been generated for {{activity.asset.asset_name}} due on {{activity.due_date}}.',
                'email_subject': 'New Activity Generated: {{activity.activity_type.name}}',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>A new activity has been generated from a schedule:</p>
                    <p>Activity Type: {{activity.activity_type.name}}</p>
                    <p>Asset: {{activity.asset.asset_name}}</p>
                    <p>Due Date: {{activity.due_date}}</p>
                    <p>Please review and take action as needed.</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'New {{activity.activity_type.name}} activity generated for {{activity.asset.asset_name}} due on {{activity.due_date}}.',
                'push': 'New {{activity.activity_type.name}} activity'
            },
            NotificationType.SCHEDULE_ACTIVITY_DUE: {
                'title': 'Activity Due Today: {{activity.activity_type.name}}',
                'message': 'You have a {{activity.activity_type.name}} activity due today for {{activity.asset.asset_name}}.',
                'email_subject': 'Activity Due Today: {{activity.activity_type.name}}',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>You have an activity that is due today:</p>
                    <p>Activity Type: {{activity.activity_type.name}}</p>
                    <p>Asset: {{activity.asset.asset_name}}</p>
                    <p>Due Date: {{activity.due_date}}</p>
                    <p>Please complete this activity as soon as possible.</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'Activity {{activity.activity_type.name}} for {{activity.asset.asset_name}} is due today.',
                'push': 'Activity due today: {{activity.activity_type.name}}'
            },
            NotificationType.SCHEDULE_ACTIVITY_OVERDUE: {
                'title': 'Activity Overdue: {{activity.activity_type.name}}',
                'message': 'You have an overdue {{activity.activity_type.name}} activity for {{activity.asset.asset_name}} that was due on {{activity.due_date}}.',
                'email_subject': 'Activity Overdue: {{activity.activity_type.name}}',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>You have an activity that is overdue:</p>
                    <p>Activity Type: {{activity.activity_type.name}}</p>
                    <p>Asset: {{activity.asset.asset_name}}</p>
                    <p>Due Date: {{activity.due_date}}</p>
                    <p>Please complete this activity as soon as possible.</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'OVERDUE: Activity {{activity.activity_type.name}} for {{activity.asset.asset_name}} was due on {{activity.due_date}}.',
                'push': 'Overdue activity: {{activity.activity_type.name}}'
            },
            NotificationType.ONE_OFF_ACTIVITY_CREATED: {
                'title': 'New One-Off Activity Created: {{activity.activity_type.name}}',
                'message': 'A new one-off {{activity.activity_type.name}} activity has been created for {{activity.asset.asset_name}} due on {{activity.due_date}}.',
                'email_subject': 'New One-Off Activity Created: {{activity.activity_type.name}}',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>A new one-off activity has been created:</p>
                    <p>Activity Type: {{activity.activity_type.name}}</p>
                    <p>Asset: {{activity.asset.asset_name}}</p>
                    <p>Due Date: {{activity.due_date}}</p>
                    <p>Please review and take action as needed.</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'New one-off {{activity.activity_type.name}} activity created for {{activity.asset.asset_name}} due on {{activity.due_date}}.',
                'push': 'New one-off {{activity.activity_type.name}} activity'
            },
            # RFID-specific notification templates
            NotificationType.UNAUTHORIZED_ASSET_MOVEMENT: {
                'title': 'Unauthorized Movement Detected: {{asset.asset_name}}',
                'message': 'Your asset {{asset.asset_name}} was scanned at {{reader.name}} ({{reader.location}}) without an authorized transfer or activity.',
                'email_subject': 'Unauthorized Movement Detected: {{asset.asset_name}}',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>An unauthorized movement was detected for an asset assigned to you:</p>
                    <p><strong>Asset:</strong> {{asset.asset_name}}</p>
                    <p><strong>Reader:</strong> {{reader.name}}</p>
                    <p><strong>Location:</strong> {{reader.location}}</p>
                    <p><strong>Scanned At:</strong> {{scanned_at}}</p>
                    <p>Please verify whether this movement was authorized.</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'Unauthorized movement detected for asset {{asset.asset_name}} at {{reader.name}}.',
                'push': 'Unauthorized movement: {{asset.asset_name}}'
            },
            NotificationType.VEHICLE_MOVEMENT_CHECKOUT: {
                'title': 'Vehicle Checked Out: {{vehicle.name}}',
                'message': 'Vehicle {{vehicle.name}} has been checked out.',
                'email_subject': 'Vehicle Checked Out: {{vehicle.name}}',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>Vehicle <strong>{{vehicle.name}}</strong> has been checked out.</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'Vehicle {{vehicle.name}} has been checked out.',
                'push': 'Vehicle checked out: {{vehicle.name}}'
            },
            NotificationType.VEHICLE_MOVEMENT_CHECKIN: {
                'title': 'Vehicle Checked In: {{vehicle.name}}',
                'message': 'Vehicle {{vehicle.name}} has been checked in.',
                'email_subject': 'Vehicle Checked In: {{vehicle.name}}',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>Vehicle <strong>{{vehicle.name}}</strong> has been checked in.</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'Vehicle {{vehicle.name}} has been checked in.',
                'push': 'Vehicle checked in: {{vehicle.name}}'
            },
            NotificationType.TRANSFER_STATUS_UPDATE: {
                'title': 'Transfer {{transfer.id}} Status Updated',
                'message': 'Transfer {{transfer.id}} status updated from {{previous_status}} to {{new_status}}.',
                'email_subject': 'Transfer {{transfer.id}} Status Updated',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>Your transfer request status has changed:</p>
                    <p><strong>Transfer:</strong> {{transfer.id}}</p>
                    <p><strong>Previous Status:</strong> {{previous_status}}</p>
                    <p><strong>New Status:</strong> {{new_status}}</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'Transfer {{transfer.id}} status updated from {{previous_status}} to {{new_status}}.',
                'push': 'Transfer status updated: {{previous_status}} to {{new_status}}'
            },
            NotificationType.DOCUMENT_DOWNLOAD: {
                'title': 'Document Ready for Download: {{document.title}}',
                'message': 'Your requested document "{{document.title}}" is ready for download. Click here to download',
                'email_subject': 'Document Ready for Download: {{document.title}}',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>Your requested document is ready for download:</p>
                    <p><strong>Document:</strong> {{document.title}}</p>
                    <p><strong>File Size:</strong> {{document.file_size_display}}</p>
                    <p><strong>File Type:</strong> {{document.mime_type}}</p>
                    <p>Click the link below to download the document (link expires in {{expiry_hours}} hours):</p>
                    <p><a href="{{document.download_url}}" target="_blank" rel="noopener" style="background-color: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px;">Download Document</a></p>
                    <p>If the button doesn't work, copy and paste this URL into your browser:</p>
                    <p>{{document.download_url}}</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'Document {{document.title}} ready for download. Check your email for the download link.',
                'push': 'Document ready: {{document.title}}'
            },
            NotificationType.REPORT_DOWNLOAD: {
                'title': 'Report Ready for Download: {{report.title}}',
                'message': 'Your requested report "{{report.title}}" is ready for download. Click here to download',
                'email_subject': 'Report Ready for Download: {{report.title}}',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>Your requested report has been generated and is ready for download:</p>
                    <p><strong>Report:</strong> {{report.title}}</p>
                    <p><strong>Report Type:</strong> {{report.report_type}}</p>
                    <p><strong>Generated:</strong> {{report.generated_at}}</p>
                    <p><strong>File Size:</strong> {{report.file_size_display}}</p>
                    <p>Click the link below to download the report (link expires in {{expiry_hours}} hours):</p>
                    <p><a href="{{report.download_url}}" target="_blank" rel="noopener" style="background-color: #28a745; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px;">Download Report</a></p>
                    <p>If the button doesn't work, copy and paste this URL into your browser:</p>
                    <p>{{report.download_url}}</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'Report {{report.title}} ready for download. Check your email for the download link.',
                'push': 'Report ready: {{report.title}}'
            },
            NotificationType.REPORT_GENERATION_FAILED: {
                'title': 'Report Generation Failed: {{report.title}}',
                'message': 'Your requested report "{{report.title}}" failed to generate. Please try again or contact support if the issue persists.',
                'email_subject': 'Report Generation Failed: {{report.title}}',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>We encountered an issue while generating your requested report:</p>
                    <p><strong>Report:</strong> {{report.title}}</p>
                    <p><strong>Report Type:</strong> {{report.report_type}}</p>
                    <p><strong>Request Time:</strong> {{report.requested_at}}</p>
                    <p><strong>Error:</strong> {{error.message}}</p>
                    <p style="color: #dc3545; background-color: #f8d7da; padding: 10px; border-radius: 4px; border: 1px solid #f5c6cb;">
                        <strong>What happened:</strong> The report generation process encountered an error and could not complete successfully.
                    </p>
                    <p><strong>Next Steps:</strong></p>
                    <ul>
                        <li>Try generating the report again in a few minutes</li>
                        <li>Check if your filter criteria are valid</li>
                        <li>Reduce the date range if generating a large report</li>
                        <li>Contact support if the issue persists</li>
                    </ul>
                    <p>If you continue to experience issues, please contact our support team with the following details:</p>
                    <p><strong>Error Reference:</strong> {{error.reference_id}}</p>
                    <p><strong>Request ID:</strong> {{request.id}}</p>
                    <p>We apologize for the inconvenience.</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'Report generation failed for "{{report.title}}". Please try again or contact support.',
                'push': 'Report generation failed: {{report.title}}'
            },
            NotificationType.AUDIT_ASSIGNMENT: {
                'title': 'Audit Assigned: {{audit.name}}',
                'message': 'You have been assigned as auditor for "{{audit.name}}", due between {{audit.start_date}} and {{audit.end_date}}.',
                'email_subject': 'Audit Assigned: {{audit.name}}',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>You have been assigned as auditor for the following audit:</p>
                    <p><strong>Audit:</strong> {{audit.name}}</p>
                    <p><strong>Start Date:</strong> {{audit.start_date}}</p>
                    <p><strong>End Date:</strong> {{audit.end_date}}</p>
                    <p>Please complete it via Audit &rarr; Pending Audits before the end date.</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'You have been assigned audit "{{audit.name}}", due by {{audit.end_date}}.',
                'push': 'Audit assigned: {{audit.name}}'
            },
            NotificationType.AUDIT_REVERIFICATION: {
                'title': 'Audit Re-verification Assigned: {{audit.name}}',
                'message': 'You have been assigned as re-verifier for "{{audit.name}}", due between {{audit.start_date}} and {{audit.end_date}}.',
                'email_subject': 'Audit Re-verification Assigned: {{audit.name}}',
                'email_body': '''
                    <p>Dear {{user.first_name}},</p>
                    <p>You have been assigned as re-verifier for the following audit:</p>
                    <p><strong>Audit:</strong> {{audit.name}}</p>
                    <p><strong>Start Date:</strong> {{audit.start_date}}</p>
                    <p><strong>End Date:</strong> {{audit.end_date}}</p>
                    <p>Please review it via Audit &rarr; Pending Audits before the end date.</p>
                    <p>Thank you,<br>Asset Management System</p>
                ''',
                'sms': 'You have been assigned to re-verify audit "{{audit.name}}", due by {{audit.end_date}}.',
                'push': 'Audit re-verification assigned: {{audit.name}}'
            },

        }
        
        # Use default template if specific one not found
        template_data = templates.get(notification_type, {
            'title': 'Notification: {{workflow_transaction.workflow_template.name}}',
            'message': 'You have a notification related to {{workflow_transaction.workflow_template.name}}.',
            'email_subject': 'Notification: {{workflow_transaction.workflow_template.name}}',
            'email_body': '''
                <p>Dear {{user.first_name}},</p>
                <p>You have a notification related to {{workflow_transaction.workflow_template.name}}.</p>
                <p>Transaction ID: {{workflow_transaction.transaction_id}}</p>
                <p>Thank you,<br>Asset Management System</p>
            ''',
            'sms': 'Notification for {{workflow_transaction.workflow_template.name}}.',
            'push': 'Notification: {{workflow_transaction.workflow_template.name}}'
        })
        
        return NotificationTemplate.objects.create(
            notification_type=notification_type,
            title_template=template_data.get('title', ''),
            message_template=template_data.get('message', ''),
            email_subject_template=template_data.get('email_subject', ''),
            email_body_template=template_data.get('email_body', ''),
            sms_template=template_data.get('sms', ''),
            push_template=template_data.get('push', '')
        )

    @classmethod
    def get_user_notifications(cls, user, status=None, notification_type=None, limit=None, offset=None):
        """
        Get notifications for a user.
        
        Args:
            user: User to get notifications for
            status: Filter by notification status (optional)
            notification_type: Filter by notification type (optional)
            limit: Maximum number of notifications to return (optional)
            offset: Offset for pagination (optional)
            
        Returns:
            QuerySet of Notification objects
        """
        notifications = Notification.objects.filter(user=user)
        
        if status:
            notifications = notifications.filter(status=status)
        
        if notification_type:
            notifications = notifications.filter(notification_type=notification_type)
        
        # Apply pagination
        if offset is not None:
            notifications = notifications[offset:]
        
        if limit is not None:
            notifications = notifications[:limit]
        
        return notifications

    @classmethod
    def mark_notifications_as_read(cls, user, notification_ids=None):
        """
        Mark notifications as read.

        Args:
            user: User who owns the notifications
            notification_ids: List of notification IDs to mark as read (None for all)

        Returns:
            Number of notifications marked as read
        """
        from django.utils import timezone
        now = timezone.now()

        # Promote any notifications stuck in PENDING or SENT to DELIVERED
        # (edge case: create_notification normally does this synchronously, but send_notification
        # goes PENDING→SENT→DELIVERED and could have crashed between the two steps)
        stale_qs = Notification.objects.filter(
            user=user,
            status__in=[NotificationStatus.PENDING, NotificationStatus.SENT]
        )
        if notification_ids:
            stale_qs = stale_qs.filter(id__in=notification_ids)
        stale_qs.update(status=NotificationStatus.DELIVERED, delivered_date=now)

        # Mark all delivered notifications as read
        notifications = Notification.objects.filter(
            user=user,
            status=NotificationStatus.DELIVERED
        )
        if notification_ids:
            notifications = notifications.filter(id__in=notification_ids)

        count = notifications.update(status=NotificationStatus.READ, read_date=now)
        return count

    @classmethod
    def get_user_preferences(cls, user):
        """
        Get notification preferences for a user.
        
        Args:
            user: User to get preferences for
            
        Returns:
            Dictionary of notification preferences by type
        """
        preferences = NotificationPreference.objects.filter(user=user)
        
        # Create default preferences for missing types
        existing_types = set(pref.notification_type for pref in preferences)
        missing_types = set(NotificationType.choices) - existing_types
        
        for notification_type, _ in missing_types:
            try:
                # Use get_or_create to avoid race conditions
                NotificationPreference.objects.get_or_create(
                    user=user,
                    notification_type=notification_type,
                    defaults={
                        'channels': [NotificationChannel.IN_APP, NotificationChannel.EMAIL],
                        'frequency': NotificationFrequency.IMMEDIATE,
                        'enabled': True
                    }
                )
            except Exception as e:
                # Log the error but continue processing other notification types
                logger.error(f"Error creating notification preference for {notification_type}: {str(e)}")
        
        # Refresh preferences
        preferences = NotificationPreference.objects.filter(user=user)
        
        return {pref.notification_type: pref for pref in preferences}

    @classmethod
    def update_user_preferences(cls, user, preferences_data):
        """
        Update notification preferences for a user.
        
        Args:
            user: User to update preferences for
            preferences_data: Dictionary of preference data by notification type
            
        Returns:
            Dictionary of updated preferences by type
        """
        updated_preferences = {}
        
        for notification_type, pref_data in preferences_data.items():
            preference, created = NotificationPreference.objects.update_or_create(
                user=user,
                notification_type=notification_type,
                defaults={
                    'channels': pref_data.get('channels', [NotificationChannel.IN_APP]),
                    'frequency': pref_data.get('frequency', NotificationFrequency.IMMEDIATE),
                    'enabled': pref_data.get('enabled', True)
                }
            )
            
            updated_preferences[notification_type] = preference
        
        return updated_preferences

    @classmethod
    def process_task_assignments(cls):
        """
        Process new task assignments and send notifications.
        
        Returns:
            Number of notifications sent
        """
        # Get pending approval tasks without notifications
        pending_tasks = ApprovalTask.objects.filter(
            status=ApprovalStatus.PENDING,
            is_current=True
        ).exclude(
            id__in=Notification.objects.filter(
                notification_type=NotificationType.TASK_ASSIGNMENT
            ).values_list('approval_task_id', flat=True)
        )
        
        count = 0
        
        for task in pending_tasks:
            # Determine the user to notify
            if task.assigned_to_user:
                user = task.assigned_to_user
            elif task.assigned_to_role:
                # Get users with this role (assigned_to_role holds the role ID)
                from apps.workflows.services.approval_task_service import ApprovalTaskService
                users = ApprovalTaskService.get_role_users(task.assigned_to_role)
                
                if not users.exists():
                    logger.warning(f"No users found with role {task.assigned_to_role} for task {task.id}")
                    continue
                
                # For role-based assignments, notify all users with the role
                for user in users:
                    cls._notify_task_assignment(task, user)
                    count += 1
                
                continue
            else:
                logger.warning(f"Task {task.id} has no assigned user or role")
                continue
            
            cls._notify_task_assignment(task, user)
            count += 1
        
        return count

    @classmethod
    def _notify_task_assignment(cls, task, user):
        """
        Send a task assignment notification to a user.
        
        Args:
            task: ApprovalTask object
            user: User to notify
            
        Returns:
            Dictionary of created notifications by channel
        """
        context_data = {
            'user': {
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'email': user.email
            },
            'workflow_transaction': {
                'transaction_id': str(task.workflow_transaction.transaction_id),
                'workflow_template': {
                    'name': task.workflow_transaction.workflow_template.name
                }
            },
            'approval_task': {
                'id': str(task.id),
                'level': task.approval_level.level,
                'assigned_date': task.assigned_date.isoformat() if task.assigned_date else None,
                'due_date': task.due_date.isoformat() if task.due_date else None
            }
        }
        from apps.company.models import Company

        # For SSO-enabled organisations, embed approve/decline action URLs in the email
        company: Company = getattr(user, 'company', None)
        if company and company.sso_enabled:
            from apps.workflows.services.email_approval_token_service import encode_email_action_token
            base_url = getattr(settings, 'FRONTEND_BASE_URL').rstrip('/')   # by default, string is returned
            context_data['email_action'] = {
                'approve_url': f"{base_url}/workflow-approval/{encode_email_action_token(task.id, 'approve')}",
                'decline_url': f"{base_url}/workflow-approval/{encode_email_action_token(task.id, 'decline')}",
            }
            notification_type = NotificationType.TASK_ASSIGNMENT_SSO
        else:
            notification_type = NotificationType.TASK_ASSIGNMENT

        return cls.create_notification(
            user=user,
            notification_type=notification_type,
            context_data=context_data,
            workflow_transaction=task.workflow_transaction,
            approval_task=task
        )

    @classmethod
    def process_task_reminders(cls):
        """
        Process task reminders and send notifications.
        
        Returns:
            Number of notifications sent
        """
        # Get pending approval tasks with due dates
        pending_tasks = ApprovalTask.objects.filter(
            status=ApprovalStatus.PENDING,
            is_current=True
        ).exclude(due_date=None)
        
        count = 0
        now = timezone.now()
        
        for task in pending_tasks:
            # Check if reminder is needed
            if task.due_date <= now:
                # Task is overdue
                reminder_needed = True
            elif task.approval_level.reminder_sla_value and task.approval_level.reminder_sla_unit:
                # Calculate reminder time based on SLA
                from apps.workflows.services.reminder_sla_service import ReminderSLAService
                reminder_time = ReminderSLAService.calculate_reminder_time(
                    task.approval_level.reminder_sla_value,
                    task.approval_level.reminder_sla_unit,
                    task.due_date
                )
                
                reminder_needed = now >= reminder_time
            else:
                # No reminder configuration
                reminder_needed = False
            
            if reminder_needed:
                # Check if reminder has already been sent
                existing_reminder = Notification.objects.filter(
                    notification_type=NotificationType.TASK_REMINDER,
                    approval_task=task
                ).exists()
                
                if not existing_reminder:
                    # Determine the user to notify
                    if task.assigned_to_user:
                        user = task.assigned_to_user
                    elif task.assigned_to_role:
                        # Get users with this role (assigned_to_role holds the role ID)
                        from apps.workflows.services.approval_task_service import ApprovalTaskService
                        users = ApprovalTaskService.get_role_users(task.assigned_to_role)
                        
                        if not users.exists():
                            logger.warning(f"No users found with role {task.assigned_to_role} for task {task.id}")
                            continue
                        
                        # For role-based assignments, notify all users with the role
                        for user in users:
                            cls._notify_task_reminder(task, user)
                            count += 1
                        
                        continue
                    else:
                        logger.warning(f"Task {task.id} has no assigned user or role")
                        continue
                    
                    cls._notify_task_reminder(task, user)
                    count += 1
        
        return count

    @classmethod
    def _notify_task_reminder(cls, task, user):
        """
        Send a task reminder notification to a user.
        
        Args:
            task: ApprovalTask object
            user: User to notify
            
        Returns:
            Dictionary of created notifications by channel
        """
        context_data = {
            'user': {
                'username': user.username,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'email': user.email
            },
            'workflow_transaction': {
                'transaction_id': str(task.workflow_transaction.transaction_id),
                'workflow_template': {
                    'name': task.workflow_transaction.workflow_template.name
                }
            },
            'approval_task': {
                'id': str(task.id),
                'level': task.approval_level.level,
                'assigned_date': task.assigned_date.isoformat() if task.assigned_date else None,
                'due_date': task.due_date.isoformat() if task.due_date else None
            }
        }
        
        return cls.create_notification(
            user=user,
            notification_type=NotificationType.TASK_REMINDER,
            context_data=context_data,
            workflow_transaction=task.workflow_transaction,
            approval_task=task
        )

    @classmethod
    def notify_workflow_status_change(cls, workflow_transaction, status_change_type, user=None, comments=None):
        """
        Send a notification for a workflow status change.
        
        Args:
            workflow_transaction: WorkflowTransaction object
            status_change_type: Type of status change (approval, rejection, etc.)
            user: User who performed the action (optional)
            comments: Comments related to the status change (optional)
            
        Returns:
            Dictionary of created notifications by channel
        """
        # Determine notification type based on status change
        if status_change_type == 'approval':
            notification_type = NotificationType.WORKFLOW_APPROVAL
        elif status_change_type == 'rejection':
            notification_type = NotificationType.WORKFLOW_REJECTION
        elif status_change_type == 'completion':
            notification_type = NotificationType.WORKFLOW_COMPLETION
        elif status_change_type == 'cancellation':
            notification_type = NotificationType.WORKFLOW_CANCELLATION
        else:
            logger.warning(f"Unknown status change type: {status_change_type}")
            return {}
        
        # Notify the workflow initiator
        initiator = workflow_transaction.initiator
        
        context_data = {
            'user': {
                'username': initiator.username,
                'first_name': initiator.first_name,
                'last_name': initiator.last_name,
                'email': initiator.email
            },
            'workflow_transaction': {
                'transaction_id': str(workflow_transaction.transaction_id),
                'workflow_template': {
                    'name': workflow_transaction.workflow_template.name
                },
                'status': workflow_transaction.status
            },
            'action_user': {
                'username': user.username if user else '',
                'first_name': user.first_name if user else '',
                'last_name': user.last_name if user else '',
                'email': user.email if user else ''
            } if user else {},
            'rejection_reason': comments if status_change_type == 'rejection' else ''
        }
        
        return cls.create_notification(
            user=initiator,
            notification_type=notification_type,
            context_data=context_data,
            workflow_transaction=workflow_transaction
        )