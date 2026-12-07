import django_filters
from django.db import models
from django.utils.translation import gettext_lazy as _
from .models import ClientOrganization, ClientAdminUser, AdminUser
from .enums import ProvisioningStatus


from datetime import timedelta
from django.utils import timezone

class ClientOrganizationFilter(django_filters.FilterSet):
    """
    Filter class for ClientOrganization model with comprehensive filtering options.
    """
    
    # Text search filters
    name = django_filters.CharFilter(
        field_name='name',
        lookup_expr='icontains',
        label=_('Organization Name')
    )
    
    slug = django_filters.CharFilter(
        field_name='slug',
        lookup_expr='icontains',
        label=_('Slug')
    )
    
    description = django_filters.CharFilter(
        field_name='description',
        lookup_expr='icontains',
        label=_('Description')
    )
    
    # Auth0 filters
    organization_id = django_filters.CharFilter(
        field_name='organization_id',
        lookup_expr='exact',
        label=_('Auth0 Organization ID')
    )
    
    # SSO filters
    sso_enabled = django_filters.BooleanFilter(
        field_name='sso_enabled',
        label=_('SSO Enabled')
    )
    
    sso_provider = django_filters.CharFilter(
        field_name='sso_provider',
        lookup_expr='icontains',
        label=_('SSO Provider')
    )
    
    # Provisioning status filters
    provisioning_status = django_filters.ChoiceFilter(
        field_name='provisioning_status',
        choices=ProvisioningStatus.choices,
        label=_('Provisioning Status')
    )
    
    provisioning_status__in = django_filters.MultipleChoiceFilter(
        field_name='provisioning_status',
        choices=ProvisioningStatus.choices,
        label=_('Provisioning Status (Multiple)')
    )
    
    # Date range filters for provisioning
    provisioning_started_at = django_filters.DateTimeFilter(
        field_name='provisioning_started_at',
        label=_('Provisioning Started At')
    )

    provisioning_started = django_filters.DateTimeFromToRangeFilter(
        field_name='provisioning_started_at',
        label=_('Provisioning Started Range')
    )

    provisioning_completed_at = django_filters.DateTimeFilter(
        field_name='provisioning_completed_at',
        label=_('Provisioning Completed At')
    )

    provisioning_completed = django_filters.DateTimeFromToRangeFilter(
        field_name='provisioning_completed_at',
        label=_('Provisioning Completed Range')
    )
    
    # Contact information filters
    contact_name = django_filters.CharFilter(
        field_name='contact_name',
        lookup_expr='icontains',
        label=_('Contact Name')
    )
    
    contact_email = django_filters.CharFilter(
        field_name='contact_email',
        lookup_expr='icontains',
        label=_('Contact Email')
    )
    
    # Subscription filters
    subscription_plan = django_filters.CharFilter(
        field_name='subscription_plan',
        lookup_expr='icontains',
        label=_('Subscription Plan')
    )
    
    subscription_active = django_filters.BooleanFilter(
        method='filter_subscription_active',
        label=_('Active Subscription')
    )
    
    subscription_expires_in_days = django_filters.NumberFilter(
        method='filter_subscription_expires_in_days',
        label=_('Subscription Expires Within Days')
    )
    
    # Migration lock filters
    migration_locked = django_filters.BooleanFilter(
        field_name='migration_locked',
        label=_('Migration Locked')
    )
    
    migration_lock_expired = django_filters.BooleanFilter(
        method='filter_migration_lock_expired',
        label=_('Migration Lock Expired')
    )
    
    # Status filters
    is_active = django_filters.BooleanFilter(
        field_name='is_active',
        label=_('Active')
    )
    
    # Date range filters for creation/updates
    created_at = django_filters.DateTimeFilter(
        field_name='created_at',
        label=_('Created After')
    )
    
    updated_at = django_filters.DateTimeFilter(
        field_name='updated_at',
        label=_('Updated After')
    )

    # Creator filters
    created_by = django_filters.ModelChoiceFilter(
        field_name='created_by',
        queryset=None,  # Will be set in __init__
        label=_('Created By')
    )
    
    # Profile-based filters (JSON field)
    has_logo = django_filters.BooleanFilter(
        method='filter_has_logo',
        label=_('Has Logo')
    )
    
    currency_code = django_filters.CharFilter(
        method='filter_currency_code',
        label=_('Currency Code')
    )
    
    # Infrastructure provider filters
    has_infra_provider = django_filters.BooleanFilter(
        method='filter_has_infra_provider',
        label=_('Has Infrastructure Provider')
    )
    
    infra_provider_type = django_filters.CharFilter(
        method='filter_infra_provider_type',
        label=_('Infrastructure Provider Type')
    )
    
    class Meta:
        model = ClientOrganization
        fields = []  # We define all fields explicitly above
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set the queryset for created_by field
        self.filters['created_by'].queryset = AdminUser.objects.filter(is_active=True)
    
    def filter_subscription_active(self, queryset, name, value):
        """Filter organizations with active subscriptions."""
        
        if value is True:
            return queryset.filter(
                subscription_start_date__lte=timezone.now().date(),
                subscription_end_date__gte=timezone.now().date()
            )
        elif value is False:
            return queryset.exclude(
                subscription_start_date__lte=timezone.now().date(),
                subscription_end_date__gte=timezone.now().date()
            )
        return queryset
    
    def filter_subscription_expires_in_days(self, queryset, name, value):
        """Filter organizations whose subscription expires within specified days."""
        
        if value is not None:
            target_date = timezone.now().date() + timedelta(days=value)
            return queryset.filter(
                subscription_end_date__lte=target_date,
                subscription_end_date__gte=timezone.now().date()
            )
        return queryset
    
    def filter_migration_lock_expired(self, queryset, name, value):
        """Filter organizations with expired migration locks."""
        
        if value is True:
            return queryset.filter(
                migration_locked=True,
                migration_lock_expires_at__lt=timezone.now()
            )
        elif value is False:
            return queryset.exclude(
                migration_locked=True,
                migration_lock_expires_at__lt=timezone.now()
            )
        return queryset
    
    def filter_has_logo(self, queryset, name, value):
        """Filter organizations that have a logo in their profile."""
        if value is True:
            return queryset.filter(
                profile__logo__isnull=False
            ).exclude(profile__logo='')
        elif value is False:
            return queryset.filter(
                models.Q(profile__logo__isnull=True) | 
                models.Q(profile__logo='') |
                models.Q(profile__isnull=True)
            )
        return queryset
    
    def filter_currency_code(self, queryset, name, value):
        """Filter organizations by currency code in profile."""
        if value:
            return queryset.filter(profile__currency_code__icontains=value)
        return queryset
    
    def filter_has_infra_provider(self, queryset, name, value):
        """Filter organizations that have infrastructure provider configured."""
        if value is True:
            return queryset.filter(infra_provider__isnull=False)
        elif value is False:
            return queryset.filter(infra_provider__isnull=True)
        return queryset
    
    def filter_infra_provider_type(self, queryset, name, value):
        """Filter organizations by infrastructure provider type."""
        if value:
            return queryset.filter(
                infra_provider__provider__icontains=value
            )
        return queryset
    

class ClientAdminUserFilter(django_filters.FilterSet):
    """
    Filter class for ClientAdminUser model with comprehensive filtering options.
    """
    
    # User-related filters
    user = django_filters.ModelChoiceFilter(
        field_name='user',
        queryset=None,  # Will be set in __init__
        label=_('Admin User')
    )
    
    user_email = django_filters.CharFilter(
        field_name='user__email',
        lookup_expr='icontains',
        label=_('User Email')
    )
    
    user_first_name = django_filters.CharFilter(
        field_name='user__first_name',
        lookup_expr='icontains',
        label=_('First Name')
    )
    
    user_last_name = django_filters.CharFilter(
        field_name='user__last_name',
        lookup_expr='icontains',
        label=_('Last Name')
    )
    
    user_username = django_filters.CharFilter(
        field_name='user__username',
        lookup_expr='icontains',
        label=_('Username')
    )
    
    # Organization-related filters
    client_organization = django_filters.ModelChoiceFilter(
        field_name='client_organization',
        queryset=None,  # Will be set in __init__
        label=_('Client Organization')
    )
    
    organization_name = django_filters.CharFilter(
        field_name='client_organization__name',
        lookup_expr='icontains',
        label=_('Organization Name')
    )
    
    organization_slug = django_filters.CharFilter(
        field_name='client_organization__slug',
        lookup_expr='icontains',
        label=_('Organization Slug')
    )
    
    # Multiple organization filter
    organizations = django_filters.ModelMultipleChoiceFilter(
        field_name='client_organization',
        queryset=None,  # Will be set in __init__
        label=_('Organizations (Multiple)')
    )
    
    # Status filters
    is_active = django_filters.BooleanFilter(
        field_name='is_active',
        label=_('Active')
    )
    
    user_is_active = django_filters.BooleanFilter(
        field_name='user__is_active',
        label=_('User Active')
    )
    
    organization_is_active = django_filters.BooleanFilter(
        field_name='client_organization__is_active',
        label=_('Organization Active')
    )
    
    # Organization provisioning status filters
    organization_provisioning_status = django_filters.ChoiceFilter(
        field_name='client_organization__provisioning_status',
        choices=None,  # Will be set in __init__
        label=_('Organization Provisioning Status')
    )
    
    # Date filters
    created_at = django_filters.DateFromToRangeFilter(
        field_name='created_at',
        label=_('Created Date Range')
    )
    
    updated_at = django_filters.DateFromToRangeFilter(
        field_name='updated_at',
        label=_('Updated Date Range')
    )
    
    # Auth0 related filters
    user_has_auth0_id = django_filters.BooleanFilter(
        method='filter_user_has_auth0_id',
        label=_('User Has Auth0 ID')
    )

    
    class Meta:
        model = ClientAdminUser
        fields = []  # We define all fields explicitly above
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Set querysets for model choice filters
        self.filters['user'].queryset = AdminUser.objects.filter(is_active=True).order_by('email')
        self.filters['client_organization'].queryset = ClientOrganization.objects.filter(
            is_active=True
        ).order_by('name')
        self.filters['organizations'].queryset = ClientOrganization.objects.filter(
            is_active=True
        ).order_by('name')
        # Set provisioning status choices
        self.filters['organization_provisioning_status'].extra['choices'] = ProvisioningStatus.choices
    
    def filter_user_has_auth0_id(self, queryset, name, value):
        """Filter users that have Auth0 ID set."""
        if value is True:
            return queryset.filter(
                user__auth0_user_id__isnull=False
            ).exclude(user__auth0_user_id='')
        elif value is False:
            return queryset.filter(
                models.Q(user__auth0_user_id__isnull=True) |
                models.Q(user__auth0_user_id='')
            )
        return queryset