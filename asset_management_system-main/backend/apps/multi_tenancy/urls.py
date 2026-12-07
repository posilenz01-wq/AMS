from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.multi_tenancy.views_email_config import (
    EmailProviderSelectView,
    SMTPConfigView,
    MailchimpConfigView,
    SendGridConfigView,
    EmailConfigTestView,
    SmtpOAuth2MicrosoftConfigView,
    SmtpOAuth2MicrosoftStatusView,
    SmtpOAuth2MicrosoftAuthUrlView,
    SmtpOAuth2MicrosoftCallbackView,
    MicrosoftGraphConfigView,
)
from apps.multi_tenancy.views_storage_config import (
    StorageCorsConfigView,
    StorageCorsApplyView,
)
from apps.multi_tenancy.views_environment_config import (
    InfraInfoView,
    EnvironmentCheckView,
    InfraStatusView,
)
from apps.multi_tenancy.views import (
    ClientOrganizationViewSet,
    ConnectionConfigurationViewSet,
    ProvisioningStepViewSet,
    ClientAdminUserViewSet,
    AuditLogViewSet,
    dashboard_metrics,
    recent_activities,
    test_tenant_context,
    connection_cache_metrics,
    reset_connection_cache_metrics,
    invalidate_connection_cache,
    AdminUserView,
    AdminUserProfileView,
    Auth0UserMeView,
    Auth0UserTokenView,
    Auth0OrganizationWithAdminView,
    Auth0OrganizationListView,
    Auth0AdminUsersListView,
    Auth0OrganizationDeleteView,
    Auth0OrganizationEditView,
    GenericWebhookView,
    WebhookTaskStatusAPIView
)

# Create a router and register our viewsets with it
router = DefaultRouter()
router.register(r'client-organizations', ClientOrganizationViewSet)
router.register(r'connection-configurations', ConnectionConfigurationViewSet)
router.register(r'provisioning-steps', ProvisioningStepViewSet)
router.register(r'client-admin-users', ClientAdminUserViewSet)
router.register(r'audit-logs', AuditLogViewSet)

# The API URLs are now determined automatically by the router
urlpatterns = [

    # User endpoints
    path('', AdminUserView.as_view({'get':'list', 'post':'create'}), name='user-list'),
    path('<uuid:user_id>/', AdminUserView.as_view({'get':'retrieve', 'put':'update', 'patch':'partial_update', 'delete':'destroy'}), name='user-detail'),
    path('me/', AdminUserProfileView.as_view({'get':'retrieve', 'put':'update', 'patch':'partial_update'}), name='user-profile'),

    # Auth0 endpoints
    path('auth0/me/', Auth0UserMeView.as_view(), name='auth0-user-me'),
    path('auth0/token/', Auth0UserTokenView.as_view(), name='auth0-user-token'),
    
    path('auth0/organizations/create-with-admin/', Auth0OrganizationWithAdminView.as_view(), name='auth0-organization-create-with-admin'),
    path('auth0/organizations/list/', Auth0OrganizationListView.as_view({'get':'list'}), name='auth0-organization-list'),
    path('auth0/organizations/admin-users/', Auth0AdminUsersListView.as_view({'get': 'list'}), name='auth0-admin-users-list'),
    path('auth0/organizations/edit/<str:pk>/', Auth0OrganizationEditView.as_view({'patch':'partial_update'}), name='auth0-organization-detail'),
    path('auth0/organizations/view/<str:pk>/', Auth0OrganizationListView.as_view({'get':'retrieve'}), name='auth0-organization-detail'),
    path('auth0/organizations/delete/<str:pk>/', Auth0OrganizationDeleteView.as_view(), name='auth0-organization-delete'),

    # Generic Webhook endpoint
    path('webhook/', GenericWebhookView.as_view(), name='generic-webhook'),
    path('webhook/task/<str:task_id>/', WebhookTaskStatusAPIView.as_view(), name='webhook_task_status'),

    path('', include(router.urls)),
    path('dashboard/metrics/', dashboard_metrics, name='dashboard-metrics'),
    path('dashboard/recent-activities/', recent_activities, name='recent-activities'),
    path('test/tenant-context/', test_tenant_context, name='test-tenant-context'),
    path('connection-cache/metrics/', connection_cache_metrics, name='connection-cache-metrics'),
    path('connection-cache/reset-metrics/', reset_connection_cache_metrics, name='reset-connection-cache-metrics'),
    path('connection-cache/invalidate/', invalidate_connection_cache, name='invalidate-connection-cache'),

    path("",include("apps.core.core_urls"), name="core-apis"),

    # Email provider configuration
    path("email-config/provider/", EmailProviderSelectView.as_view(), name="email-config-provider"),
    path("email-config/smtp/", SMTPConfigView.as_view(), name="email-config-smtp"),
    path("email-config/mailchimp/", MailchimpConfigView.as_view(), name="email-config-mailchimp"),
    path("email-config/sendgrid/", SendGridConfigView.as_view(), name="email-config-sendgrid"),
    path("email-config/test/", EmailConfigTestView.as_view(), name="email-config-test"),

    # SMTP OAuth2 Microsoft
    path("email-config/smtp-oauth2-microsoft/", SmtpOAuth2MicrosoftConfigView.as_view(), name="email-config-smtp-oauth2-microsoft"),
    path("email-config/smtp-oauth2-microsoft/status/", SmtpOAuth2MicrosoftStatusView.as_view(), name="email-config-smtp-oauth2-microsoft-status"),
    path("email-config/smtp-oauth2-microsoft/auth-url/", SmtpOAuth2MicrosoftAuthUrlView.as_view(), name="email-config-smtp-oauth2-microsoft-auth-url"),
    path("email-config/smtp-oauth2-microsoft/callback/", SmtpOAuth2MicrosoftCallbackView.as_view(), name="email-config-smtp-oauth2-microsoft-callback"),

    # Microsoft Graph API
    path("email-config/microsoft-graph/", MicrosoftGraphConfigView.as_view(), name="email-config-microsoft-graph"),

    # Storage configuration (global CORS allowed-origins list)
    path("storage-config/cors/", StorageCorsConfigView.as_view(), name="storage-config-cors"),
    path("storage-config/cors/apply/", StorageCorsApplyView.as_view(), name="storage-config-cors-apply"),

    # Environment / infrastructure
    path("environment/info/", InfraInfoView.as_view(), name="environment-info"),
    path("environment/check/", EnvironmentCheckView.as_view(), name="environment-check"),
    path("environment/infra-status/", InfraStatusView.as_view(), name="environment-infra-status"),

]