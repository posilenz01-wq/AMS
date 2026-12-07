"""
Security headers middleware for Asset Management System.
"""
import logging
logger = logging.getLogger(__name__)

class SecurityHeadersMiddleware:
    """
    Middleware to add security headers to all responses.
    """
    
    def __init__(self, get_response):
        """Initialize the middleware."""
        self.get_response = get_response
        
    def __call__(self, request):
        """Process the request and add security headers to the response."""
        response = self.get_response(request)

        if response is None:
            logger.warning(f"SecurityHeadersMiddleware: No response generated for {request.path}, skipping security headers")
            return response
        
        # Add security headers
        # Allow inline styles, scripts, data URLs, and web workers for Swagger UI and ReDoc
        if request.path.startswith('/swagger/') or request.path.startswith('/redoc/'):
            response['Content-Security-Policy'] = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://cdn.redoc.ly; script-src 'self' 'unsafe-inline' 'unsafe-eval' blob:; worker-src 'self' blob:;"
        else:
            response['Content-Security-Policy'] = "default-src 'self'"
            
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-XSS-Protection'] = '1; mode=block'
        response['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response['X-Frame-Options'] = 'DENY'
        
        return response