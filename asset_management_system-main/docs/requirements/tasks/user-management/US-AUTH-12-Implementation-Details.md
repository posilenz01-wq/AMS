# Auth0UserMeView Implementation Details

## Overview
This document provides specific implementation details for optimizing the `Auth0UserMeView` class to fix the "No user found" and "Not a valid auth0 token" errors while maintaining the working parts of the code.

## Current Flow Analysis
The current implementation has several potential failure points:

1. Complex token validation logic with multiple fallback mechanisms
2. Overly complex user lookup with multiple nested try/except blocks
3. Redundant error handling that may be causing confusion

## Implementation Tasks

### 1. Simplify Token Validation Logic

```python
# Current complex validation (lines 1149-1196):
if not request.auth:
    # Try to manually validate the token if it's in the headers
    if auth_header.startswith('Bearer '):
        token = auth_header.split(' ')[1]
        try:
            from asset_management_system.middleware.auth0 import validate_jwt, get_auth0_user_from_request
            # Try to validate the token
            payload = validate_jwt(token)
            # Try to get the user from the token
            user = get_auth0_user_from_request(request)
            if user:
                # If we got a user, use it for the request
                request.user = user
                # Create a simple object to hold the payload
                class Auth:
                    def __init__(self, payload):
                        self.payload = payload
                request.auth = Auth(payload)
                logger.info(
                    "Manually validated token and got user",
                    extra={
                        "user_id": user.id,
                        "email": user.email,
                        "auth0_user_id": payload.get('sub')
                    }
                )
            else:
                return Response(
                    {"error": "No user found for the provided token"},
                    status=status.HTTP_401_UNAUTHORIZED
                )
        except Exception as e:
            logger.error(
                f"Failed to manually validate token: {str(e)}",
                extra={
                    "error": str(e),
                    "error_type": type(e).__name__
                }
            )
            return Response(
                {"error": f"Invalid authentication token: {str(e)}"},
                status=status.HTTP_401_UNAUTHORIZED
            )
    else:
        return Response(
            {"error": "No authentication token provided"},
            status=status.HTTP_401_UNAUTHORIZED
        )
```

**Simplified approach:**
```python
# Simplified token validation:
if not request.auth:
    # Extract token from header
    auth_header = request.headers.get('Authorization', '') or request.META.get('HTTP_AUTHORIZATION', '')
    if not auth_header.startswith('Bearer '):
        return Response(
            {"error": "No valid authentication token provided"},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    token = auth_header.split(' ')[1]
    try:
        # Validate the token
        from asset_management_system.middleware.auth0 import validate_jwt
        payload = validate_jwt(token)
        
        # Create a simple auth object
        class Auth:
            def __init__(self, payload):
                self.payload = payload
        request.auth = Auth(payload)
    except Exception as e:
        return Response(
            {"error": "Not a valid auth0 token"},
            status=status.HTTP_401_UNAUTHORIZED
        )
```

### 2. Streamline User Lookup Logic

```python
# Current complex user lookup (lines 1220-1322):
try:
    # First try to find user by Auth0 ID
    try:
        user = User.objects.get(auth0_user_id=auth0_user_id)
    except User.DoesNotExist:
        # If not found by Auth0 ID, try to find by email
        if email:
            try:
                user = User.objects.get(email=email)
                # Update the user's Auth0 ID
                user.auth0_user_id = auth0_user_id
            except User.DoesNotExist:
                # User not found by email either, this might be a user accepting an invitation
                # Get user profile from Auth0 to get their email
                logger.info(
                    f"User with Auth0 ID {auth0_user_id} not found in local database, retrieving profile from Auth0",
                    extra={
                        "auth0_user_id": auth0_user_id,
                        "org_id": org_id,
                        "action": "auth0_user_profile_retrieval"
                    }
                )
                
                try:
                    # Get Auth0 management client
                    auth0_client = get_auth0_management_client()
                    
                    # Get user profile from Auth0
                    auth0_profile = auth0_client.get_user_by_id(auth0_user_id)
                    
                    # Extract email from Auth0 profile
                    user_email = auth0_profile.get('email')
                    
                    if not user_email:
                        raise User.DoesNotExist("User profile from Auth0 does not contain email")
                    
                    # Try to find user by email (might be an invited user)
                    try:
                        user = User.objects.get(email=user_email)
                        
                        # Update user with Auth0 ID and mark as active
                        user.auth0_user_id = auth0_user_id
                        user.is_active = True
                        user.last_login = timezone.now()
                        user.invitation_accepted_at = timezone.now()
                        
                        # Update company if org_id is available
                        if org_id:
                            from asset_management_system.apps.assets.models import Company
                            try:
                                company = Company.objects.filter(organization_id=org_id).first()
                                if company:
                                    user.company = company
                            except Exception as e:
                                logger.warning(
                                    f"Error finding company with organization_id={org_id}: {str(e)}",
                                    extra={
                                        "auth0_user_id": auth0_user_id,
                                        "org_id": org_id,
                                        "email": user_email,
                                        "action": "auth0_user_company_update_error"
                                    }
                                )
                        
                        user.save()
                        
                        logger.info(
                            f"User {user_email} found by email and updated with Auth0 ID {auth0_user_id}",
                            extra={
                                "auth0_user_id": auth0_user_id,
                                "org_id": org_id,
                                "email": user_email,
                                "action": "auth0_user_update_success"
                            }
                        )
                    except User.DoesNotExist:
                        # User not found by email either, raise DoesNotExist to trigger the exception handler
                        logger.warning(
                            f"User with email {user_email} from Auth0 profile not found in local database",
                            extra={
                                "auth0_user_id": auth0_user_id,
                                "org_id": org_id,
                                "email": user_email,
                                "action": "auth0_user_not_found"
                            }
                        )
                        raise User.DoesNotExist(f"User with email {user_email} not found in local database")
                except Exception as e:
                    if isinstance(e, User.DoesNotExist):
                        raise
                    logger.error(
                        f"Error retrieving user profile from Auth0: {str(e)}",
                        extra={
                            "auth0_user_id": auth0_user_id,
                            "org_id": org_id,
                            "action": "auth0_user_profile_retrieval_error",
                            "error": str(e)
                        }
                    )
                    raise User.DoesNotExist(f"Error retrieving user profile from Auth0: {str(e)}")
        else:
            # If no email in token, raise DoesNotExist to trigger the exception handler
            raise User.DoesNotExist("User not found by Auth0 ID and no email in token")
```

**Simplified approach:**
```python
# Simplified user lookup:
auth0_user_id = request.auth.payload.get('sub')
email = request.auth.payload.get('email')
org_id = request.auth.payload.get('org_id')

if not auth0_user_id:
    return Response(
        {"error": "Auth0 user ID not found in token"},
        status=status.HTTP_400_BAD_REQUEST
    )

try:
    # Try to find user by Auth0 ID first
    try:
        user = User.objects.get(auth0_user_id=auth0_user_id)
    except User.DoesNotExist:
        # If not found by Auth0 ID and email is available, try by email
        if email:
            try:
                user = User.objects.get(email=email)
                # Update the user's Auth0 ID
                user.auth0_user_id = auth0_user_id
                user.save()
            except User.DoesNotExist:
                return Response(
                    {"error": "No user found for the provided token"},
                    status=status.HTTP_404_NOT_FOUND
                )
        else:
            return Response(
                {"error": "No user found for the provided token"},
                status=status.HTTP_404_NOT_FOUND
            )
            
    # Update company if org_id is available
    if org_id and not user.company:
        from asset_management_system.apps.assets.models import Company
        company = Company.objects.filter(organization_id=org_id).first()
        if company:
            user.company = company
            user.save()
            
    # Get user roles and permissions (keep this part as is since it's working)
    roles, permissions = self.get_user_roles_and_permissions(user)
    
    # Rest of the code to generate token with roles and permissions...
```

### 3. Simplify Error Handling

The current implementation has multiple nested try/except blocks with detailed logging. We should simplify this to focus on the core functionality:

```python
# Simplified error handling approach:
try:
    # Main token validation and user lookup logic here
    
    # Generate and return token with roles and permissions
    return Response({
        "user": user_data,
        "access_token": access_token,
        "expires_in": 3600,
        "expires_at": int(access_token_exp.timestamp()),
        "issued_at": int(now.timestamp()),
        "token_type": "Bearer"
    })
    
except User.DoesNotExist:
    return Response(
        {"error": "No user found for the provided token"},
        status=status.HTTP_404_NOT_FOUND
    )
    
except Exception as e:
    return Response(
        {"error": "Not a valid auth0 token"},
        status=status.HTTP_401_UNAUTHORIZED
    )
```

## Testing Approach

1. Test with valid Auth0 tokens to ensure the simplified flow works correctly
2. Verify that users with valid tokens can authenticate successfully
3. Confirm that roles and permissions are correctly returned
4. Test with invalid tokens to ensure proper error messages are returned

## Implementation Notes

- Keep the `get_user_roles_and_permissions` method unchanged as it's working correctly
- Maintain the JWT token generation logic as it's working correctly
- Focus changes on simplifying the token validation and user lookup processes