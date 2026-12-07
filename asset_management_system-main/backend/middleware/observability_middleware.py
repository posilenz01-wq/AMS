"""
Custom observability middleware for enhanced monitoring
"""

import time
import logging
from django.utils.deprecation import MiddlewareMixin
from prometheus_client import Counter, Histogram, Gauge

logger = logging.getLogger(__name__)

# Prometheus metrics
request_count = Counter(
    'django_http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

request_latency = Histogram(
    'django_http_request_duration_seconds',
    'HTTP request latency',
    ['method', 'endpoint']
)

active_requests = Gauge(
    'django_http_requests_active',
    'Number of active HTTP requests',
    ['method', 'endpoint']
)

tenant_request_count = Counter(
    'django_tenant_requests_total',
    'Total requests per tenant',
    ['tenant', 'method', 'endpoint']
)


class ObservabilityMiddleware(MiddlewareMixin):
    """
    Middleware to collect custom metrics and add observability context
    """
    
    def process_request(self, request):
        """
        Called before view processing
        """
        request._observability_start_time = time.time()
        
        # Extract endpoint and method
        endpoint = self._get_endpoint(request)
        method = request.method
        
        # Increment active requests
        active_requests.labels(method=method, endpoint=endpoint).inc()
        
        # Add trace context to logs
        logger.info(
            "Incoming request",
            extra={
                'method': method,
                'path': request.path,
                'endpoint': endpoint,
                'user_agent': request.META.get('HTTP_USER_AGENT', ''),
                'remote_addr': self._get_client_ip(request),
            }
        )
        
        return None
    
    def process_response(self, request, response):
        """
        Called after view processing
        """
        if hasattr(request, '_observability_start_time'):
            # Calculate request duration
            duration = time.time() - request._observability_start_time
            
            # Extract metrics labels
            endpoint = self._get_endpoint(request)
            method = request.method
            status = response.status_code
            
            # Record metrics
            request_count.labels(
                method=method,
                endpoint=endpoint,
                status=status
            ).inc()
            
            request_latency.labels(
                method=method,
                endpoint=endpoint
            ).observe(duration)
            
            active_requests.labels(
                method=method,
                endpoint=endpoint
            ).dec()
            
            # Track tenant-specific metrics if available
            tenant = self._get_tenant(request)
            if tenant:
                tenant_request_count.labels(
                    tenant=tenant,
                    method=method,
                    endpoint=endpoint
                ).inc()
            
            # Log response
            logger.info(
                "Request completed",
                extra={
                    'method': method,
                    'path': request.path,
                    'endpoint': endpoint,
                    'status': status,
                    'duration_seconds': duration,
                    'tenant': tenant,
                }
            )
        
        return response
    
    def process_exception(self, request, exception):
        """
        Called when view raises an exception
        """
        if hasattr(request, '_observability_start_time'):
            endpoint = self._get_endpoint(request)
            method = request.method
            
            # Decrement active requests
            active_requests.labels(
                method=method,
                endpoint=endpoint
            ).dec()
            
            # Log exception
            logger.error(
                "Request failed with exception",
                extra={
                    'method': method,
                    'path': request.path,
                    'endpoint': endpoint,
                    'exception_type': type(exception).__name__,
                    'exception_message': str(exception),
                },
                exc_info=True
            )
        
        return None
    
    def _get_endpoint(self, request):
        """
        Extract endpoint name from request
        """
        if hasattr(request, 'resolver_match') and request.resolver_match:
            return request.resolver_match.view_name or 'unknown'
        return 'unknown'
    
    def _get_client_ip(self, request):
        """
        Get client IP address from request
        """
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '')
    
    def _get_tenant(self, request):
        """
        Extract tenant identifier from request
        """
        # Adjust this based on your tenant identification logic
        if hasattr(request, 'tenant'):
            return getattr(request.tenant, 'schema_name', None)
        return None
