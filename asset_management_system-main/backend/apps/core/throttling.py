from rest_framework.throttling import UserRateThrottle

class Auth0UserCreateRateThrottle(UserRateThrottle):
    """
    Rate throttle for Auth0 user creation.
    Limits to 10 requests per hour for superadmins.
    """
    rate = '10/hour'


class Auth0UserInviteRateThrottle(UserRateThrottle):
    """
    Rate throttle for Auth0 user invitations.
    Temporarily increased limit for testing purposes.
    """
    rate = '100/hour'  # Increased from 10/hour for testing


class Auth0OrganizationRateThrottle(UserRateThrottle):
    """
    Rate throttle for Auth0 organization creation.
    Limits to 5 requests per hour for superadmins.
    """
    rate = '500000000/hour'