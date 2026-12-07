# Auth0 Device Authorization Flow Configuration Guide

This guide provides step-by-step instructions for configuring Auth0 to support the Device Authorization Flow for the RFID Edge Application installer.

## Overview

The Device Authorization Flow (also known as Device Code Flow) is designed for devices that have limited input capabilities or lack a browser. It allows users to authenticate on a separate device with better input capabilities, such as a smartphone or computer.

This flow is ideal for the RFID Edge Application installer because:

1. It provides a secure authentication method without requiring users to enter credentials directly in the installer
2. It leverages the same Universal Login experience as the web application
3. It supports multi-factor authentication (MFA) and Auth0 Organizations
4. It follows security best practices by not storing sensitive credentials in the installer

## Prerequisites

- Admin access to your Auth0 tenant
- An existing Auth0 application for your web application
- Auth0 Organizations configured (if using multi-organization support)

## Step 1: Create a Native Application in Auth0

1. Log in to the [Auth0 Dashboard](https://manage.auth0.com/)
2. Navigate to **Applications > Applications**
3. Click the **Create Application** button
4. Enter a name for your application (e.g., "RFID Edge Installer")
5. Select **Native** as the application type
6. Click **Create**

## Step 2: Configure Application Settings

After creating the application, configure the following settings:

1. In the application settings, scroll to the **Application URIs** section
2. Add the following to **Allowed Callback URLs**:
   - `https://YOUR_AUTH0_DOMAIN/oauth/device/success`
   - `http://localhost`
3. Add the following to **Allowed Logout URLs**:
   - `http://localhost`
4. Scroll to the **Advanced Settings** section and click on the **Grant Types** tab
5. Ensure the following grant types are enabled:
   - Device Code
   - Refresh Token
6. Click **Save Changes**

## Step 3: Configure API Permissions

1. Navigate to **Applications > APIs**
2. Select your API (or create one if it doesn't exist)
3. Go to the **Machine to Machine Applications** tab
4. Find your newly created Native application and toggle the switch to authorize it
5. Select the required permissions (scopes) for your application
6. Click **Update** or **Save Changes**

## Step 4: Enable Organization Support (if using multi-tenant)

If you're using Auth0 Organizations for multi-tenancy:

1. Navigate to **Organizations**
2. Select the organization you want to configure
3. Go to the **Settings** tab
4. Scroll to the **Organization Applications** section
5. Enable your Native application for this organization
6. Repeat for each organization that should have access to the installer

## Step 5: Configure Token Settings

1. Navigate to **Actions > Flows**
2. Select the **Login** flow
3. Add a custom action to include organization information in the tokens:

```javascript
exports.onExecutePostLogin = async (event, api) => {
  // If user belongs to an organization, add it to the tokens
  if (event.organization) {
    // Add organization ID to access token
    api.accessToken.setCustomClaim('org_id', event.organization.id);
    
    // Add organization name to ID token
    api.idToken.setCustomClaim('org_name', event.organization.name);
  }
};
```

4. Deploy the action and ensure it's enabled in your Login flow

## Step 6: Test the Configuration

Before integrating with your application, test the Device Flow configuration:

1. Use the Auth0 Device Authorization Flow endpoint directly:

```bash
curl --request POST \
  --url https://YOUR_AUTH0_DOMAIN/oauth/device/code \
  --header 'content-type: application/json' \
  --data '{
    "client_id": "YOUR_CLIENT_ID",
    "audience": "YOUR_API_IDENTIFIER",
    "scope": "openid profile email offline_access"
  }'
```

2. You should receive a response with `device_code`, `user_code`, `verification_uri`, and other fields
3. Open the `verification_uri` in a browser and enter the `user_code`
4. Complete the authentication process
5. Poll the token endpoint as described in the Device Flow specification to verify you can obtain tokens

## Step 7: Configure Branding (Optional)

To provide a consistent user experience:

1. Navigate to **Branding > Universal Login**
2. Customize the login page to match your application's branding
3. Add specific instructions for device authentication in the login page template

## Step 8: Security Recommendations

For enhanced security:

1. Navigate to **Actions > Flows > Login**
2. Add additional security checks for device flow authentication:
   - Implement IP-based rate limiting
   - Add anomaly detection for suspicious device authorizations
   - Consider requiring MFA for device authorization

3. Configure appropriate token lifetimes:
   - Navigate to **Actions > Flows > Login**
   - Add a custom action to set token lifetimes:

```javascript
exports.onExecutePostLogin = async (event, api) => {
  // Set access token lifetime to 1 hour for device flow
  if (event.transaction.protocol === 'oauth2-device-code') {
    api.accessToken.setCustomClaim('exp', Math.floor(Date.now() / 1000) + 3600);
  }
};
```

## Step 9: Organization-Specific Configuration

For organization-specific device flow:

1. When requesting a device code, include the `organization` parameter:

```bash
curl --request POST \
  --url https://YOUR_AUTH0_DOMAIN/oauth/device/code \
  --header 'content-type: application/json' \
  --data '{
    "client_id": "YOUR_CLIENT_ID",
    "audience": "YOUR_API_IDENTIFIER",
    "scope": "openid profile email offline_access",
    "organization": "org_ORGANIZATION_ID"
  }'
```

2. This will direct the user to the organization-specific login page

## Step 10: Refresh Token Configuration

To enable long-term authentication:

1. Navigate to **Applications > APIs > Your API > Settings**
2. Enable **Allow Offline Access**
3. Configure appropriate **Token Expiration** and **Refresh Token Expiration**
4. For enhanced security, enable **Refresh Token Rotation**

## Troubleshooting

### Common Issues and Solutions

1. **"unauthorized_client" error when requesting device code**
   - Ensure the Device Code grant type is enabled for your application

2. **"invalid_grant" error when polling for token**
   - The user hasn't completed authentication yet, continue polling
   - The device code may have expired, request a new one

3. **Organization not included in token claims**
   - Verify the custom action to include organization info is properly configured
   - Check that the user is a member of the organization

4. **"access_denied" error**
   - The user denied the authorization request
   - Verify the application has the necessary permissions

## Integration with RFID Edge Installer

After configuring Auth0, integrate with the RFID Edge Installer using the provided Python implementation:

```python
from auth0_device_flow import DeviceFlowAuthClient

# Configuration
config = {
    "domain": "your-tenant.auth0.com",
    "client_id": "YOUR_CLIENT_ID",
    "audience": "YOUR_API_IDENTIFIER",
    "scope": "openid profile email offline_access",
    "organization": "org_ORGANIZATION_ID"  # Optional
}

# Create client and authenticate
auth_client = DeviceFlowAuthClient(config)
success = auth_client.authenticate()

if success:
    # Use the token for API requests
    headers = auth_client.get_headers()
    # Make API requests with headers
```

## Conclusion

Following this configuration guide will enable your Auth0 tenant to support the Device Authorization Flow for the RFID Edge Application installer. This provides a secure, user-friendly authentication experience that leverages your existing Auth0 infrastructure and maintains consistency with your web application's authentication flow.