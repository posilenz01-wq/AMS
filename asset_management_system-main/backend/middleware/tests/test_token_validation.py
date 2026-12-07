import json
import jwt
import pytest
from datetime import datetime, timedelta
from django.conf import settings
from django.test import RequestFactory
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from middleware.token_validation import (
    get_user_from_extended_token,
    TokenValidationMiddleware,
    ExtendedTokenAuthentication
)

User = get_user_model()

@pytest.fixture
def user():
    """Create a test user."""
    return User.objects.create(
        username="testuser",
        email="test@example.com",
        first_name="Test",
        last_name="User",
        is_active=True
    )

@pytest.fixture
def extended_token(user):
    """Create an extended token for the test user."""
    now = datetime.utcnow()
    # Include Auth0 standard claims to match what the /auth0/me/ endpoint would generate
    payload = {
        "id": str(user.id),
        "email": user.email,
        "username": user.username,
        "exp": int((now + timedelta(hours=1)).timestamp()),
        "iat": int(now.timestamp()),
        "iss": f"https://{settings.AUTH0_DOMAIN}/",
        "sub": f"auth0|{user.id}",
        "aud": [f"https://{settings.AUTH0_DOMAIN}/api/v2/", f"https://{settings.AUTH0_DOMAIN}/userinfo"]
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')

@pytest.fixture
def request_factory():
    """Create a request factory."""
    return RequestFactory()

@pytest.mark.django_db
def test_get_user_from_extended_token(user, extended_token, request_factory):
    """Test that get_user_from_extended_token returns the correct user."""
    request = request_factory.get('/')
    request.META['HTTP_AUTHORIZATION'] = f'Bearer {extended_token}'
    
    retrieved_user = get_user_from_extended_token(request)
    
    assert retrieved_user is not None
    assert retrieved_user.id == user.id
    assert retrieved_user.email == user.email

@pytest.mark.django_db
def test_get_user_from_extended_token_invalid_token(user, request_factory):
    """Test that get_user_from_extended_token returns None for invalid tokens."""
    request = request_factory.get('/')
    request.META['HTTP_AUTHORIZATION'] = 'Bearer invalid_token'
    
    retrieved_user = get_user_from_extended_token(request)
    
    assert retrieved_user is None

@pytest.mark.django_db
def test_token_validation_middleware_auth0_me_endpoint(user, extended_token, request_factory):
    """Test that TokenValidationMiddleware doesn't interfere with /auth0/me/ endpoint."""
    request = request_factory.get('/api/users/auth0/me/')
    request.META['HTTP_AUTHORIZATION'] = f'Bearer {extended_token}'
    
    # Mock the get_response function
    def get_response(request):
        return 'response'
    
    middleware = TokenValidationMiddleware(get_response)
    response = middleware(request)
    
    # The middleware should not set request.user for /auth0/me/ endpoint
    assert not hasattr(request, 'user') or not hasattr(request.user, 'id')
    assert response == 'response'

@pytest.mark.django_db
def test_token_validation_middleware_other_endpoint(user, extended_token, request_factory):
    """Test that TokenValidationMiddleware sets user for other endpoints."""
    request = request_factory.get('/api/users/')
    request.META['HTTP_AUTHORIZATION'] = f'Bearer {extended_token}'
    request.user = None
    
    # Mock the get_response function
    def get_response(request):
        return 'response'
    
    middleware = TokenValidationMiddleware(get_response)
    response = middleware(request)
    
    # The middleware should set request.user for other endpoints
    assert hasattr(request, 'user')
    # We need to force evaluation of the SimpleLazyObject
    assert request.user.id == user.id
    assert response == 'response'

@pytest.mark.django_db
def test_extended_token_authentication(user, extended_token):
    """Test that ExtendedTokenAuthentication authenticates correctly."""
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {extended_token}')
    
    auth = ExtendedTokenAuthentication()
    request = RequestFactory().get('/')
    request.META['HTTP_AUTHORIZATION'] = f'Bearer {extended_token}'
    
    user_auth_tuple = auth.authenticate(request)
    
    assert user_auth_tuple is not None
    authenticated_user, _ = user_auth_tuple
    assert authenticated_user.id == user.id