"""
Token utility functions for the core app.
"""

import jwt
import datetime
from django.conf import settings


def create_token_with_org_id(user, device_id=None):
    """
    Create a JWT token with user and organization information.
    
    Args:
        user: The user to create a token for
        device_id: Optional device ID to include in the token
        
    Returns:
        str: The JWT token
    """
    # Set token expiration to 24 hours from now
    expiration = datetime.datetime.utcnow() + datetime.timedelta(hours=24)
    
    # Create payload
    payload = {
        'user_id': str(user.id),
        'username': user.username,
        'email': user.email,
        'organization_id': str(user.company.id),
        'exp': expiration
    }
    
    # Add device ID if provided
    if device_id:
        payload['device_id'] = device_id
    
    # Generate token
    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm='HS256'
    )
    
    return token


def create_app_token(user, device_id, platform):
    """
    Mint a self-contained device credential for the ws/notifications/ app_token
    auth path (see apps.core.middleware.ws_auth.JWTWebSocketAuthMiddleware).

    Carries `platform` so the WS layer knows, straight from the token and with
    no DB read, whether this connection is a registered device (and which
    kind) rather than a plain browser tab — see
    apps.notifications.transport.reshape_for_platform.

    Deliberately carries no exp claim: unlike a session access token, this is
    meant to be stored by the mobile client and reused indefinitely, until the
    device re-registers (e.g. reinstall, token rotation) rather than on a timer.
    """
    payload = {
        'sub': user.auth0_user_id,
        'user_id': str(user.id),
        'company_id': str(user.company_id) if user.company_id else None,
        'device_id': device_id,
        'platform': platform,
        'token_type': 'app_token',
    }

    return jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')


def verify_token(token):
    """
    Verify a JWT token and return the payload.
    
    Args:
        token: The JWT token to verify
        
    Returns:
        dict: The token payload if valid
        
    Raises:
        jwt.InvalidTokenError: If the token is invalid
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=['HS256']
        )
        return payload
    except jwt.InvalidTokenError:
        raise