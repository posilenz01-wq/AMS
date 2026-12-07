"""
Authentication classes for the API.
"""

import jwt
from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework import authentication
from rest_framework.exceptions import AuthenticationFailed

from .token_utils import verify_token

User = get_user_model()


class TokenAuthentication(authentication.BaseAuthentication):
    """
    Custom token authentication using JWT.
    
    Clients should include the token in the Authorization header:
    Authorization: Bearer <token>
    """
    
    def authenticate(self, request):
        """
        Authenticate the request and return a two-tuple of (user, token).
        """
        auth_header = request.headers.get('Authorization', '')
        
        if not auth_header.startswith('Bearer '):
            return None
            
        token = auth_header[7:]  # Remove 'Bearer ' prefix
        
        if not token:
            return None
            
        try:
            # Verify token and get payload
            payload = verify_token(token)
            
            # Get user from payload
            user_id = payload.get('user_id')
            if not user_id:
                raise AuthenticationFailed('Invalid token payload')
                
            # Get user from database
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                raise AuthenticationFailed('User not found')
                
            # Check if user is active
            if not user.is_active:
                raise AuthenticationFailed('User inactive or deleted')
                
            return (user, token)
            
        except jwt.ExpiredSignatureError:
            raise AuthenticationFailed('Token expired')
        except jwt.InvalidTokenError:
            raise AuthenticationFailed('Invalid token')