import logging
from typing import Dict, Any, Optional
from apps.multi_tenancy.tasks import process_webhook_async

logger = logging.getLogger(__name__)

from typing import Dict, Any, Callable, Optional
import logging

logger = logging.getLogger(__name__)


class WebhookRegistry:
    """
    Registry to map webhook methods to their handlers
    """
    _handlers: Dict[str, Dict[str, Any]] = {}
    
    @classmethod
    def register(cls, method: str, handler: Callable, async_task: bool = False):
        """
        Register a webhook handler
        
        Args:
            method: Unique method identifier
            handler: Function/callable to handle the webhook
            async_task: Whether to process as Celery task
        """
        cls._handlers[method] = {
            'handler': handler,
            'async': async_task
        }
        logger.info(f"Registered webhook handler: {method} (async={async_task})")
    
    @classmethod
    def get_handler(cls, method: str) -> Optional[Dict[str, Any]]:
        """Get handler configuration for a method"""
        return cls._handlers.get(method)
    
    @classmethod
    def list_handlers(cls) -> Dict[str, Dict[str, Any]]:
        """List all registered handlers"""
        return cls._handlers.copy()


class WebhookService:
    """
    Service to route webhooks to appropriate handlers (Celery tasks or sync functions)
    """
    
    @staticmethod
    def process_webhook(webhook_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process webhook by routing to registered handler
        
        Args:
            webhook_data: Dict containing method, data, args, kwargs
            
        Returns:
            Dict with processing result
        """
        method = webhook_data['method']
        handler_config = WebhookRegistry.get_handler(method)
        
        if not handler_config:
            logger.warning(f"No handler registered for method: {method}")
            return {
                'message': f'No handler found for method: {method}',
                'result': None
            }
        
        handler = handler_config['handler']
        is_async = handler_config.get('async', False)
        
        # Prepare arguments
        data = webhook_data.get('data', {})
        args = webhook_data.get('args', [])
        kwargs = webhook_data.get('kwargs', {})
        
        if is_async:
            # Execute as Celery task
            task = process_webhook_async.delay(method, data, args, kwargs)
            logger.info(f"Webhook {method} queued as async task: {task.id}")
            return {
                'message': 'Webhook queued for async processing',
                'task_id': str(task.id)
            }
        else:
            # Execute synchronously
            try:
                result = handler(data=data, args=args, kwargs=kwargs)
                logger.info(f"Webhook {method} processed synchronously")
                return {
                    'message': 'Webhook processed successfully',
                    'result': result
                }
            except Exception as e:
                logger.error(f"Error processing webhook {method}: {str(e)}")
                raise


# =================================================
# Webhook Handlers
# =================================================

def handle_user_registration(data: dict, args: list, kwargs: dict):
    """Example sync handler for user registration"""
    logger.info(f"Processing user registration: {data}")
    # Your business logic here
    return {
        'status': 'registered',
        'data': data
    }


def handle_payment_notification(data: dict, args: list, kwargs: dict):
    """Example async handler for payment notifications"""
    logger.info(f"Processing payment notification: {data}")
    # Your business logic here
    # This will be executed as a Celery task
    return {
        'status': 'payment_processed',
        'transaction_id': data.get('transaction_id')
    }


def handle_email_webhook(data: dict, args: list, kwargs: dict):
    """Example handler for email webhooks"""
    logger.info(f"Processing email webhook with args: {args}, kwargs: {kwargs}")
    # Your business logic here
    return {
        'status': 'email_processed',
        'data': data
    }
