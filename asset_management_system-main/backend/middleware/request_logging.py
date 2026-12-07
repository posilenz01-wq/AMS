"""
Request Logging Middleware for debugging frontend-backend communication issues.
This middleware logs all incoming requests with detailed information.
"""

import json
import logging
import time
from django.utils.deprecation import MiddlewareMixin
from django.http import HttpRequest, HttpResponse

# Configure logger for request tracking
logger = logging.getLogger('request_tracker')

class RequestLoggingMiddleware(MiddlewareMixin):
    """
    Middleware to log all incoming HTTP requests with detailed information.
    This helps track whether requests from frontend are reaching the backend.
    """
    
    def process_request(self, request: HttpRequest):
        """Log incoming request details"""
        request._start_time = time.time()
        
        # Extract request details
        method = request.method
        path = request.path
        query_params = dict(request.GET)
        headers = dict(request.headers)
        
        # Get client IP
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        
        # Log basic request info
        logger.info(f"🔵 INCOMING REQUEST: {method} {path}")
        logger.info(f"   Client IP: {ip}")
        logger.info(f"   User-Agent: {headers.get('User-Agent', 'Unknown')}")
        logger.info(f"   Content-Type: {headers.get('Content-Type', 'Not specified')}")
        logger.info(f"   Origin: {headers.get('Origin', 'Not specified')}")
        logger.info(f"   Referer: {headers.get('Referer', 'Not specified')}")
        
        # Log authentication headers
        auth_header = headers.get('Authorization', 'Not provided')
        if auth_header != 'Not provided':
            logger.info(f"   Authorization: {auth_header[:20]}..." if len(auth_header) > 20 else f"   Authorization: {auth_header}")
        else:
            logger.info(f"   Authorization: {auth_header}")
        
        # Log company context
        company_id = headers.get('X-Company-Id', 'Not provided')
        logger.info(f"   X-Company-ID: {company_id}")
        
        # Log query parameters
        if query_params:
            logger.info(f"   Query Params: {json.dumps(query_params, indent=2)}")
        
        # Log request body for POST/PUT/PATCH requests
        if method in ['POST', 'PUT', 'PATCH']:
            try:
                content_type = headers.get('Content-Type', '')
                if 'application/json' in content_type:
                    body = request.body.decode('utf-8')
                    if body:
                        # Parse and log JSON body (truncate if too long)
                        try:
                            json_body = json.loads(body)
                            body_str = json.dumps(json_body, indent=2)
                            if len(body_str) > 1000:
                                body_str = body_str[:1000] + "... (truncated)"
                            logger.info(f"   Request Body: {body_str}")
                        except json.JSONDecodeError:
                            logger.info(f"   Request Body (raw): {body[:500]}..." if len(body) > 500 else f"   Request Body (raw): {body}")
                elif 'multipart/form-data' in content_type:
                    logger.info(f"   Request Body: [MULTIPART FORM DATA - {len(request.body)} bytes]")
                else:
                    body = request.body.decode('utf-8') if request.body else ''
                    if body:
                        logger.info(f"   Request Body: {body[:500]}..." if len(body) > 500 else f"   Request Body: {body}")
            except Exception as e:
                logger.warning(f"   Could not decode request body: {str(e)}")
        
        # Log all headers for debugging CORS issues
        logger.debug("   All Headers:")
        for key, value in headers.items():
            logger.debug(f"     {key}: {value}")
        
        return None
    
    def process_response(self, request: HttpRequest, response: HttpResponse):
        """Log response details"""
        if hasattr(request, '_start_time'):
            duration = time.time() - request._start_time
            
            method = request.method
            path = request.path
            status_code = response.status_code
            
            # Determine log level based on status code
            if status_code >= 500:
                log_level = logging.ERROR
                emoji = "🔴"
            elif status_code >= 400:
                log_level = logging.WARNING
                emoji = "🟡"
            else:
                log_level = logging.INFO
                emoji = "🟢"
            
            logger.log(log_level, f"{emoji} RESPONSE: {method} {path} -> {status_code} ({duration:.3f}s)")
            
            # Log response headers for CORS debugging
            response_headers = dict(response.items())
            cors_headers = {k: v for k, v in response_headers.items() 
                          if k.lower().startswith('access-control-')}
            if cors_headers:
                logger.info(f"   CORS Headers: {json.dumps(cors_headers, indent=2)}")
            
            # Log response content for errors
            if status_code >= 400:
                try:
                    content = response.content.decode('utf-8')
                    if content:
                        logger.warning(f"   Error Response: {content[:500]}..." if len(content) > 500 else f"   Error Response: {content}")
                except:
                    logger.warning(f"   Error Response: [Could not decode response content]")
        
        return response
    
    def process_exception(self, request: HttpRequest, exception):
        """Log exceptions"""
        method = request.method
        path = request.path
        
        logger.error(f"🔴 EXCEPTION: {method} {path}")
        logger.error(f"   Exception Type: {type(exception).__name__}")
        logger.error(f"   Exception Message: {str(exception)}")
        
        return None