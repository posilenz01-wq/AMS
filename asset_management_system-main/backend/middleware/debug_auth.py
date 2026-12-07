"""
Debug middleware for authentication.
"""
import logging

logger = logging.getLogger('apps')

AUTH_EXCLUDED_PATHS = [

]


class DebugAuthMiddleware:
    """
    Middleware to debug authentication process.
    
    This middleware logs detailed information about requests and responses,
    including authentication headers and status codes. It's useful for
    troubleshooting authentication issues.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Log request details
        logger.info(f"DEBUG AUTH: Request path: {request.path}")
        logger.info(f"DEBUG AUTH: Request method: {request.method}")
        
        # Log authentication headers specifically
        auth_header = request.META.get('HTTP_AUTHORIZATION', 'None')
        logger.info(f"DEBUG AUTH: Authorization header: {auth_header[:20]}..." if len(auth_header) > 20 else auth_header)
        if request.path in AUTH_EXCLUDED_PATHS:
            logger.info(f"Skipping authentication for path: {request.path}")
        else:
            # Extract and validate JWT token if present
            request.jwt_payload = None  # Default to None

            if auth_header.startswith('Bearer '):
                from apps.multi_tenancy.helper import get_token_payload
                try:
                    request.jwt_payload = get_token_payload(request)  # Attach payload to request
                    logger.info(f"{request.path} DEBUG AUTH: JWT validated successfully.")
                except Exception as e:
                    logger.error(f"DEBUG AUTH: JWT validation failed: {e}")
            else:
                logger.info("DEBUG AUTH: No Bearer token found in Authorization header.")
    
        # Process request
        response = self.get_response(request)
        
        # Log response details
        logger.info(f"DEBUG AUTH: Response status: {response.status_code}")
        
        # Log authentication-related response details
        if response.status_code in [401, 403]:
            try:
                content = response.content.decode('utf-8')
                logger.info(f"DEBUG AUTH: Authentication error response: {content}")
            except Exception as e:
                logger.info(f"DEBUG AUTH: Could not decode response content: {e}")
        
        return response
