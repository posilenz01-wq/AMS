"""
URL patterns for the users API.
"""

from django.urls import path, include
from .views import (
    UserView,
    UserProfileView,
    UserHistoryView,
    UserPasswordResetView,
    UserPasswordChangeView,
    Auth0UserCreateView,
    Auth0UserInviteView,
    Auth0UserMeView,
    Auth0UserDeleteView,
    UserDropdownListView,
    UserAppAccessDropdownListView,
    RetryUserInviteView,
    ResendUserInvitationView,
    ResetUserPasswordView,
    DeviceRegistrationView,
)
from .views_auth import Auth0UserTokenView
from .views_invitation import validate_invitation, setup_password
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

urlpatterns = [
    # Authentication endpoints
    path('auth/login/', TokenObtainPairView.as_view(), name='token-obtain-pair'),
    path('auth/refresh-token/', TokenRefreshView.as_view(), name='token-refresh'),
    path('auth/password-reset/', UserPasswordResetView.as_view(), name='password-reset'),
    path('auth/password-change/', UserPasswordChangeView.as_view(), name='password-change'),

    # Device registration for the app_token WS credential — POST to register,
    # DELETE (by device_id) to de-register.
    path('devices/', DeviceRegistrationView.as_view(), name='device-registration'),
    path('devices/<str:device_id>/', DeviceRegistrationView.as_view(), name='device-registration-detail'),

    # User endpoints
    path('', UserView.as_view({'get':'list', 'post':'create'}), name='user-list'),
    path('dropdown/', UserDropdownListView.as_view(), name='user-dropdown-list'),
    path('dropdown/app-access/', UserAppAccessDropdownListView.as_view(), name='user-dropdown-app-access-list'),
    path('<uuid:user_id>/', UserView.as_view({'get':'retrieve', 'put':'update', 'patch':'partial_update', 'delete':'destroy'}), name='user-detail'),
    path('<uuid:user_id>/roles/', UserView.as_view({'get':'get_user_roles'}), name='user-roles'),
    path('<uuid:user_id>/permissions/', UserView.as_view({'get':'get_user_permissions'}), name='user-permissions'),
    path('me/', UserProfileView.as_view({'get':'retrieve', 'put':'update', 'patch':'partial_update'}), name='user-profile'),
    path('history/', UserHistoryView.as_view(), name="user-history"),
    
    # Auth0 endpoints
    path('auth0/me/', Auth0UserMeView.as_view(), name='auth0-user-me'),
    path('auth0/token/', Auth0UserTokenView.as_view(), name='auth0-user-token'),
    path('auth0/create/', Auth0UserCreateView.as_view(), name='auth0-user-create'),
    path('auth0/user/<uuid:user_id>/delete/', Auth0UserDeleteView.as_view(), name='auth0-user-delete'),
    path('auth0/invite/', Auth0UserInviteView.as_view(), name='auth0-user-invite'),
    path('<uuid:user_id>/retry-invite/', RetryUserInviteView.as_view(), name='user-retry-invite'),
    path('<uuid:user_id>/resend-invitation/', ResendUserInvitationView.as_view(), name='user-resend-invitation'),
    path('<uuid:user_id>/reset-password/', ResetUserPasswordView.as_view(), name='user-reset-password'),

    # Custom invitation flow endpoints
    path('auth0/validate-invitation/', validate_invitation, name='validate-invitation'),
    path('auth0/setup-password/', setup_password, name='setup-password'),
    
    # Role and permission endpoints
    path('', include('apps.users.urls_roles')),
]