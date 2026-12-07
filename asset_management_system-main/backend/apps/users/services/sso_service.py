"""
Service for handling SSO user authentication.
"""

import logging
import uuid
from django.contrib.auth import get_user_model
from django.utils import timezone
from apps.users.models import Role, UserRoleAssignment
from middleware.auth0_management import get_auth0_management_client

logger = logging.getLogger('apps')
User = get_user_model()

class SSOService:
    """
    Service for handling SSO user authentication.
    """
    
    @staticmethod
    def is_sso_user(auth0_user_id):
        """
        Check if a user is an SSO user based on their Auth0 user ID.
        
        Args:
            auth0_user_id: The Auth0 user ID to check.
            
        Returns:
            bool: True if the user is an SSO user, False otherwise.
        """
        # Check if the Auth0 user ID contains "waad" text
        return auth0_user_id and "waad" in auth0_user_id
    
    @staticmethod
    def create_sso_user(auth0_user_id, email, first_name, last_name, org_id):
        """
        Create a new SSO user in the local database.
        
        Args:
            auth0_user_id: The Auth0 user ID.
            email: The user's email address.
            first_name: The user's first name.
            last_name: The user's last name.
            company_id: The ID of the company the user belongs to.
            
        Returns:
            User: The created user.
        """
        try:
            # Import here to avoid circular imports
            from apps.company.models import Company
            
            # Find the company
            company = None
            if org_id:
                try:
                    company = Company.objects.get(organization_id=org_id)
                except Company.DoesNotExist:
                    try:
                        # Try to find by organization_id
                        company = Company.objects.get(organization_id=org_id)
                    except Company.DoesNotExist:
                        logger.error(
                            f"Company with ID or organization_id {org_id} not found for SSO user {email}",
                            extra={
                                "auth0_user_id": auth0_user_id,
                                "email": email,
                                "organization_id": org_id,
                                "action": "sso_user_create_company_not_found"
                            }
                        )
            logger.warning(
                f"C121121 {auth0_user_id}, Email: {email}, Org ID: {org_id}",
                extra={
                    "auth0_user_id": auth0_user_id,
                    "email": email,
                    "org_id": org_id,
                    "action": "sso_user_create_attempt"
                }
            )
            # Create the user
            user = User.objects.create(
                username=email,
                email=email,
                first_name=first_name or "",
                last_name=last_name or "",
                auth0_user_id=auth0_user_id,
                is_active=True,
                company=company
            )
            
            # Log user creation
            logger.info(
                f"SSO user created: {email}",
                extra={
                    "auth0_user_id": auth0_user_id,
                    "email": email,
                    "company_id": org_id if company else None,
                    "user_id": str(user.id),
                    "action": "sso_user_create_success"
                }
            )
            
            # Every SSO user must get the system "Member" role (VAMSG-1798).
            # A user left without a role cannot use the application, so make
            # it visible at error level instead of failing silently.
            if not company:
                logger.error(
                    f"SSO user {email} was created without a company, so no role was assigned",
                    extra={
                        "auth0_user_id": auth0_user_id,
                        "email": email,
                        "user_id": str(user.id),
                        "organization_id": org_id,
                        "action": "sso_user_created_without_role",
                    }
                )
            elif not SSOService.assign_member_role(user, company):
                logger.error(
                    f"SSO user {email} was created without a role: the Member role could not be assigned",
                    extra={
                        "auth0_user_id": auth0_user_id,
                        "email": email,
                        "user_id": str(user.id),
                        "company_id": str(company.id),
                        "action": "sso_user_created_without_role",
                    }
                )

            return user
            
        except Exception as e:
            logger.error(
                f"Failed to create SSO user: {str(e)}",
                extra={
                    "auth0_user_id": auth0_user_id,
                    "email": email,
                    "org_id": org_id,
                    "action": "sso_user_create_error",
                    "error": str(e)
                }
            )
            raise
    
    @staticmethod
    def assign_member_role(user, company):
        """
        Assign the default "Member" role to a user.
        
        Args:
            user: The user to assign the role to.
            company: The company the user belongs to.
            
        Returns:
            bool: True if the role was assigned, False otherwise.
        """
        try:
            # Find the system "Member" role for this company (never a custom role)
            member_role = Role.objects.filter(
                company=company,
                is_system_role=True,
                role_type='member'
            ).first()

            if not member_role:
                # Try case-insensitive search by name
                member_role = Role.objects.filter(
                    company=company,
                    is_system_role=True,
                    name__iexact='Member'
                ).first()

            if not member_role:
                logger.error(
                    f"Member role not found for company {company.name}",
                    extra={
                        "user_id": str(user.id),
                        "company_id": str(company.id),
                        "action": "sso_user_role_assignment_role_not_found"
                    }
                )
                return False
            
            # Check if the user already has this role
            if UserRoleAssignment.objects.filter(user=user, role=member_role).exists():
                logger.info(
                    f"User {user.email} already has Member role",
                    extra={
                        "user_id": str(user.id),
                        "role_id": str(member_role.id),
                        "company_id": str(company.id),
                        "action": "sso_user_role_assignment_already_exists"
                    }
                )
                return True
            
            # Assign the role
            UserRoleAssignment.objects.create(
                user=user,
                role=member_role
            )
            
            logger.info(
                f"Assigned Member role to user {user.email}",
                extra={
                    "user_id": str(user.id),
                    "role_id": str(member_role.id),
                    "company_id": str(company.id),
                    "action": "sso_user_role_assignment_success"
                }
            )
            
            return True
            
        except Exception as e:
            logger.error(
                f"Failed to assign Member role to user: {str(e)}",
                extra={
                    "user_id": str(user.id),
                    "company_id": str(company.id) if company else None,
                    "action": "sso_user_role_assignment_error",
                    "error": str(e)
                }
            )
            return False
    
    @staticmethod
    def handle_sso_user(auth0_user_id, payload):
        """
        Handle an SSO user authentication.
        
        This method checks if the user exists in the local database.
        If not, it creates a new user with the information from the Auth0 Management API.
        
        Args:
            auth0_user_id: The Auth0 user ID.
            payload: The decoded JWT payload from Auth0.
            
        Returns:
            User: The user object.
        """
        # Check if this is an SSO user
        if not SSOService.is_sso_user(auth0_user_id):
            return None
        
        # Try to find the user by Auth0 ID
        try:
            user = User.objects.get(auth0_user_id=auth0_user_id)
            logger.info(
                f"SSO user found: {user.email}",
                extra={
                    "auth0_user_id": auth0_user_id,
                    "user_id": str(user.id),
                    "action": "sso_user_found"
                }
            )
            return user
        except User.DoesNotExist:
            # User doesn't exist, get user details from Auth0 Management API
            try:
                # Get Auth0 Management API client
                auth0_client = get_auth0_management_client()
                
                # Get user details from Auth0
                user_details = auth0_client.get_user_by_id(auth0_user_id)
                if not user_details:
                    logger.error(
                        f"Failed to get user details from Auth0 for user ID: {auth0_user_id}",
                        extra={
                            "auth0_user_id": auth0_user_id,
                            "action": "sso_user_create_error_no_details"
                        }
                    )
                    return None
                
                # Extract user details
                email = user_details.get('email')
                if not email:
                    logger.error(
                        "Email not found in Auth0 user details for SSO user",
                        extra={
                            "auth0_user_id": auth0_user_id,
                            "action": "sso_user_create_error_no_email"
                        }
                    )
                    return None
                
                # Extract name details
                first_name = user_details.get('given_name', '')
                last_name = user_details.get('family_name', '')
                
                # If first_name and last_name are not available, try to parse from name
                if not first_name and not last_name and user_details.get('name'):
                    name_parts = user_details.get('name', '').split(' ', 1)
                    first_name = name_parts[0]
                    last_name = name_parts[1] if len(name_parts) > 1 else ''
                
                # Get company ID from token
                org_id = payload.get('org_id')
                logger.warning(
                    f"Creating SSO user with Auth0 ID: {auth0_user_id}, Email: {email}, Org ID: {org_id}",
                    extra={
                        "auth0_user_id": auth0_user_id,
                        "email": email,
                        "org_id": org_id,
                        "action": "sso_user_create_attempt"
                    }
                )
                # Create the user
                return SSOService.create_sso_user(
                    auth0_user_id=auth0_user_id,
                    email=email,
                    first_name=first_name,
                    last_name=last_name,
                    org_id=org_id
                )
                
            except Exception as e:
                logger.error(
                    f"Error getting user details from Auth0: {str(e)}",
                    extra={
                        "auth0_user_id": auth0_user_id,
                        "action": "sso_user_create_error_auth0_api",
                        "error": str(e)
                    }
                )
                return None