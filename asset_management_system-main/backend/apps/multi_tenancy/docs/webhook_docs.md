# Django Generic Webhook System

A flexible, generic webhook endpoint system for Django that supports multiple webhook types and can route to either synchronous handlers or asynchronous Celery tasks.

## Features

- ✅ Single endpoint for all webhooks
- ✅ Two webhook formats supported (query param & payload-based)
- ✅ Automatic routing to sync or async handlers
- ✅ Celery integration for async processing
- ✅ Simple handler registration system
- ✅ Comprehensive error handling and logging
- ✅ CSRF exempt for external webhook sources

## Installation

1. Add the webhook app to your Django project
2. Install Celery if using async handlers:
   ```bash
   pip install celery redis
   ```

## Webhook Types

### Type 1: Query Parameter Based

Method is specified in the URL query parameter, and the entire request body is treated as data.

**Endpoint:** `/webhook?handler=<method_name>`

**Example Request:**
```bash
POST /webhook?handler=user_registration
Content-Type: application/json

{
    "email": "user@example.com",
    "name": "John Doe",
    "phone": "+1234567890"
}
```

**Example Response:**
```json
{
    "status": "success",
    "message": "Webhook processed successfully",
    "task_id": null,
    "result": {
        "status": "registered",
        "data": {
            "email": "user@example.com",
            "name": "John Doe",
            "phone": "+1234567890"
        }
    }
}
```

### Type 2: Payload Based

Method and parameters are specified in the request body.

**Endpoint:** `/webhook`

**Example Request (Simple):**
```bash
POST /webhook
Content-Type: application/json

{
    "handler": "payment_notification",
    "data": {
        "transaction_id": "TXN123456",
        "amount": 100.00,
        "currency": "USD"
    }
}
```

**Example Request (With Args & Kwargs):**
```bash
POST /webhook
Content-Type: application/json

{
    "handler": "email_webhook",
    "args": ["welcome_email", "user@example.com"],
    "kwargs": {
        "template_id": 123,
        "priority": "high",
        "send_at": "2025-10-17T10:00:00Z"
    }
}
```

**Example Response (Async):**
```json
{
    "status": "success",
    "message": "Webhook queued for async processing",
    "task_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "result": null
}
```

## Creating Webhook Handlers

### 1. Define Your Handler Function

Create a new handler in `webhook_handlers.py`:

```python
import logging

logger = logging.getLogger(__name__)

def handle_order_created(data: dict, args: list, kwargs: dict):
    """
    Handle order creation webhook
    
    Args:
        data: Main webhook data payload
        args: Additional positional arguments
        kwargs: Additional keyword arguments
    
    Returns:
        dict: Processing result
    """
    logger.info(f"Processing order: {data.get('order_id')}")
    
    order_id = data.get('order_id')
    customer_email = data.get('customer_email')
    items = data.get('items', [])
    
    # Your business logic here
    # - Save to database
    # - Send notifications
    # - Update inventory
    # etc.
    
    return {
        'status': 'order_processed',
        'order_id': order_id,
        'items_count': len(items)
    }
```

### 2. Register Your Handler

Add registration in `apps.py`:

```python
    
    def ready(self):
        from apps.multi_tenancy.services.webhook import (
            WebhookRegistry,
            
            #  Webhook handlers to register
            handle_user_registration,
            handle_payment_notification,
            handle_email_webhook
            )
        
        # Register sync handlers
        WebhookRegistry.register('user_registration', handle_user_registration, async_task=False)
        WebhookRegistry.register('email_webhook', handle_email_webhook, async_task=False)
        
        # Register async handlers (Celery tasks)
        WebhookRegistry.register('payment_notification', handle_payment_notification, async_task=True)
```

## Synchronous vs Asynchronous Handlers

### Synchronous Handlers
- Execute immediately in the request/response cycle
- Return results directly
- Best for: Quick operations, immediate validation, real-time responses

```python
WebhookRegistry.register('user_login', handle_user_login, async_task=False)
```

### Asynchronous Handlers (Celery)
- Queued for background processing
- Return task ID immediately
- Best for: Long-running operations, external API calls, heavy processing

```python
WebhookRegistry.register('payment_notification', handle_payment, async_task=True)
```

## Complete Examples

### Example 1: User Registration (Sync)

**Handler:**
```python
def handle_user_registration(data: dict, args: list, kwargs: dict):
    from django.contrib.auth.models import User
    
    email = data.get('email')
    name = data.get('name')
    
    # Create user
    user = User.objects.create_user(
        username=email,
        email=email,
        first_name=name
    )
    
    return {
        'status': 'success',
        'user_id': user.id,
        'email': user.email
    }
```

**Registration:**
```python
WebhookRegistry.register('user_registration', handle_user_registration, async_task=False)
```

**Request:**
```bash
curl -X POST http://localhost:8000/admin-portal/api/v1/webhook?handler=user_registration \
  -H "Content-Type: application/json" \
  -d '{
    "email": "john@example.com",
    "name": "John Doe"
  }'
```

### Example 2: Payment Processing (Async)

**Handler:**
```python
def handle_payment_notification(data: dict, args: list, kwargs: dict):
    import time
    from .models import Payment
    
    transaction_id = data.get('transaction_id')
    amount = data.get('amount')
    
    # Simulate external API call
    time.sleep(5)
    
    # Save payment
    payment = Payment.objects.create(
        transaction_id=transaction_id,
        amount=amount,
        status='completed'
    )
    
    # Send confirmation email
    # send_email(...)
    
    return {
        'status': 'payment_processed',
        'payment_id': payment.id,
        'transaction_id': transaction_id
    }
```

**Registration:**
```python
WebhookRegistry.register('payment_notification', handle_payment_notification, async_task=True)
```

**Request:**
```bash
curl -X POST http://localhost:8000/admin-portal/api/v1/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "handler": "payment_notification",
    "data": {
        "transaction_id": "TXN789012",
        "amount": 250.00,
        "currency": "USD",
        "customer_id": "CUST123"
    },
    "kwargs": {
        "priority": "high"
    }
  }'
```

### Example 3: Email Webhook with Args/Kwargs

**Handler:**
```python
def handle_email_webhook(data: dict, args: list, kwargs: dict):
    email_type = args[0] if args else kwargs.get('email_type')
    recipient = args[1] if len(args) > 1 else kwargs.get('recipient')
    template_id = kwargs.get('template_id')
    
    # Process email
    result = send_templated_email(
        email_type=email_type,
        recipient=recipient,
        template_id=template_id,
        data=data
    )
    
    return {
        'status': 'email_sent',
        'recipient': recipient,
        'message_id': result.message_id
    }
```

**Registration:**
```python
WebhookRegistry.register('email_webhook', handle_email_webhook, async_task=True)
```

**Request:**
```bash
curl -X POST http://localhost:8000/admin-portal/api/v1/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "handler": "email_webhook",
    "args": ["welcome", "user@example.com"],
    "kwargs": {
        "template_id": 456,
        "priority": "high"
    },
    "data": {
        "user_name": "Jane Smith",
        "verification_code": "ABC123"
    }
  }'
```

## Error Handling

### Invalid JSON
```json
{
    "error": "Invalid JSON payload"
}
```

### Missing Method
```json
{
    "error": "handler is required either in query param or payload"
}
```

### No Handler Found
```json
{
    "status": "success",
    "message": "No handler found for method: unknown_method",
    "task_id": null,
    "result": null
}
```

### Internal Error
```json
{
    "error": "Internal server error",
    "detail": "Error message details"
}
```

## Testing

### Using cURL

```bash
# Type 1: Query param
curl -X POST "http://localhost:8000/admin-portal/api/v1/webhook?handler=user_registration" \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "name": "Test User"}'

# Type 2: Payload based
curl -X POST "http://localhost:8000/admin-portal/api/v1/webhook" \
  -H "Content-Type: application/json" \
  -d '{
    "handler": "payment_notification",
    "data": {"transaction_id": "TXN123", "amount": 100}
  }'
```

### Using Python Requests

```python
import requests

# Type 1
response = requests.post(
    'http://localhost:8000/admin-portal/api/v1/webhook',
    params={'handler': 'user_registration'},
    json={
        'email': 'test@example.com',
        'name': 'Test User'
    }
)

# Type 2
response = requests.post(
    'http://localhost:8000/admin-portal/api/v1/webhook',
    json={
        'handler': 'payment_notification',
        'data': {
            'transaction_id': 'TXN123',
            'amount': 100.00
        }
    }
)

print(response.json())
```

## Best Practices

1. **Use Async for Heavy Operations**: Any operation that takes >1 second should be async
2. **Validate Input**: Always validate webhook data in your handlers
3. **Idempotency**: Design handlers to be idempotent (safe to retry)
4. **Logging**: Log all webhook events for debugging and audit trails
5. **Error Handling**: Wrap business logic in try-except blocks
6. **Return Meaningful Results**: Provide clear success/error indicators
7. **Security**: Add authentication/signature verification in production

## Advanced Configuration

### Adding Authentication

```python
# views.py
class GenericWebhookView(View):
    def post(self, request, *args, **kwargs):
        # Verify webhook signature
        signature = request.headers.get('X-Webhook-Signature')
        if not self.verify_signature(request.body, signature):
            return JsonResponse({'error': 'Invalid signature'}, status=401)
        
        # Continue with normal processing...
```

### Rate Limiting

```python
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page

@method_decorator(ratelimit(key='ip', rate='100/h'), name='dispatch')
class GenericWebhookView(View):
    # ...
```

### Monitoring Task Status

```python
from celery.result import AsyncResult

task_id = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
result = AsyncResult(task_id)

print(result.state)  # PENDING, SUCCESS, FAILURE, etc.
print(result.result)  # Task return value
```

## Troubleshooting

**Webhook not found:**
- Check handler is registered in `apps.py`
- Verify `handler` matches registered name exactly

**Celery tasks not executing:**
- Ensure Celery worker is running: `celery -A myproject worker -l info`
- Check Redis/RabbitMQ is running
- Verify Celery configuration in settings

**JSON parsing errors:**
- Ensure `Content-Type: application/json` header is set
- Validate JSON syntax

## License

MIT License