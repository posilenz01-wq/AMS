# Auth0 Device Flow Integration Guide for RFID Edge Application

This guide provides step-by-step instructions for integrating the Auth0 Device Authorization Flow implementation into the RFID Edge Application installer.

## Overview

The RFID Edge Application installer needs to authenticate users securely without directly handling credentials. The Auth0 Device Authorization Flow provides a secure method for authentication that:

1. Uses the same Universal Login experience as the web application
2. Supports multi-factor authentication (MFA)
3. Works with Auth0 Organizations for multi-tenancy
4. Provides a better user experience by allowing authentication on a separate device

This guide will walk you through the process of integrating the provided `DeviceFlowAuthClient` class into the RFID Edge Application installer.

## Prerequisites

Before starting the integration, ensure you have:

1. Completed the Auth0 configuration as described in the [Auth0 Device Flow Configuration Guide](./auth0_device_flow_configuration_guide.md)
2. The `DeviceFlowAuthClient` implementation from [auth0_device_flow_implementation.py](./auth0_device_flow_implementation.py)
3. Access to the RFID Edge Application codebase
4. Python 3.6+ with the required dependencies installed

## Step 1: Install Required Dependencies

Add the following dependencies to the `requirements.txt` file:

```
requests>=2.25.0
python-jose>=3.3.0
cryptography>=3.4.0
qrcode>=7.3.0
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

## Step 2: Add the Device Flow Implementation

1. Copy the `DeviceFlowAuthClient` class from `auth0_device_flow_implementation.py` to a new file in the RFID Edge Application:

```bash
cp auth0_device_flow_implementation.py rfid-edge-app/src/auth/device_auth.py
```

2. Update imports if necessary to match the project structure

## Step 3: Modify the Installer Configuration

Update the configuration handling in the installer to include Auth0 Device Flow settings:

1. Open `rfid-edge-app/src/config/settings.py` and add the following Auth0 configuration:

```python
# Auth0 Device Flow Configuration
AUTH0_CONFIG = {
    "domain": os.environ.get("AUTH0_DOMAIN", ""),
    "client_id": os.environ.get("AUTH0_CLIENT_ID", ""),
    "audience": os.environ.get("AUTH0_AUDIENCE", ""),
    "scope": os.environ.get("AUTH0_SCOPE", "openid profile email offline_access"),
    "organization": os.environ.get("AUTH0_ORGANIZATION", None),
    "config_dir": os.path.join(CONFIG_DIR, "auth")
}
```

2. Update the `.env.example` file to include these new environment variables:

```
# Auth0 Configuration
AUTH0_DOMAIN=your-tenant.auth0.com
AUTH0_CLIENT_ID=your-client-id
AUTH0_AUDIENCE=your-api-identifier
AUTH0_SCOPE=openid profile email offline_access
AUTH0_ORGANIZATION=org_id  # Optional
```

## Step 4: Integrate with the Authentication Flow

Modify the existing authentication logic to use the Device Flow client:

1. Open `rfid-edge-app/src/auth/client.py` and add imports for the Device Flow client:

```python
from .device_auth import DeviceFlowAuthClient
```

2. Add a new method to the `AuthClient` class to support Device Flow authentication:

```python
def authenticate_with_device_flow(self) -> bool:
    """
    Authenticate using the Device Authorization Flow.
    
    Returns:
        bool: True if authentication was successful, False otherwise
    """
    # Create Device Flow client with our configuration
    device_flow_config = {
        "domain": self.domain,
        "client_id": self.client_id,
        "audience": self.audience,
        "scope": "openid profile email offline_access",
        "organization": self.config.get("organization"),
        "config_dir": os.path.dirname(self.token_cache_file)
    }
    
    device_client = DeviceFlowAuthClient(device_flow_config)
    
    # Perform authentication
    success = device_client.authenticate()
    
    if success and device_client.tokens:
        # Copy tokens to our token storage
        self.token_data = {
            "access_token": device_client.tokens.get("access_token"),
            "id_token": device_client.tokens.get("id_token"),
            "refresh_token": device_client.tokens.get("refresh_token"),
            "expires_at": device_client.tokens.get("expires_at")
        }
        self.save_token_to_cache()
        return True
    
    return False
```

## Step 5: Update the Main Application

Modify the main application to use the Device Flow authentication when running as an installer:

1. Open `rfid-edge-app/app.py` and add the following imports:

```python
import argparse
from src.auth.device_auth import DeviceFlowAuthClient
from src.config.settings import AUTH0_CONFIG
```

2. Add command-line arguments for Auth0 configuration:

```python
def parse_args():
    parser = argparse.ArgumentParser(description="RFID Edge Application")
    # Existing arguments...
    
    # Auth0 Device Flow arguments
    parser.add_argument("--auth0-domain", help="Auth0 domain")
    parser.add_argument("--auth0-client-id", help="Auth0 client ID")
    parser.add_argument("--auth0-audience", help="Auth0 API identifier")
    parser.add_argument("--auth0-organization", help="Auth0 organization ID")
    parser.add_argument("--auth0-scope", help="Auth0 scopes")
    
    return parser.parse_args()
```

3. Update the main function to handle Device Flow authentication:

```python
def main():
    args = parse_args()
    
    # Update Auth0 config with command-line arguments if provided
    if args.auth0_domain:
        AUTH0_CONFIG["domain"] = args.auth0_domain
    if args.auth0_client_id:
        AUTH0_CONFIG["client_id"] = args.auth0_client_id
    if args.auth0_audience:
        AUTH0_CONFIG["audience"] = args.auth0_audience
    if args.auth0_organization:
        AUTH0_CONFIG["organization"] = args.auth0_organization
    if args.auth0_scope:
        AUTH0_CONFIG["scope"] = args.auth0_scope
    
    # Check if we're running as an installer
    if args.installer:
        # Authenticate using Device Flow
        auth_client = DeviceFlowAuthClient(AUTH0_CONFIG)
        if not auth_client.authenticate():
            print("Authentication failed. Exiting.")
            return 1
        
        # Get the token for API requests
        token = auth_client.get_token()
        if not token:
            print("Failed to get access token. Exiting.")
            return 1
        
        # Continue with installation using the token
        headers = auth_client.get_headers()
        # ... installation code ...
    
    # Existing application code...
```

## Step 6: Update the Installer Script

Modify the installer script to include the Auth0 configuration:

1. Open `rfid-edge-app/packaging/installer.nsi` and add a section for Auth0 configuration:

```nsis
; Auth0 Configuration Section
Section "Configure Auth0" SEC03
  ; Create Auth0 configuration file
  CreateDirectory "$INSTDIR\config\auth"
  FileOpen $0 "$INSTDIR\config\auth\auth0.conf" w
  FileWrite $0 "AUTH0_DOMAIN=$AUTH0_DOMAIN$\r$\n"
  FileWrite $0 "AUTH0_CLIENT_ID=$AUTH0_CLIENT_ID$\r$\n"
  FileWrite $0 "AUTH0_AUDIENCE=$AUTH0_AUDIENCE$\r$\n"
  FileWrite $0 "AUTH0_SCOPE=openid profile email offline_access$\r$\n"
  FileWrite $0 "AUTH0_ORGANIZATION=$AUTH0_ORGANIZATION$\r$\n"
  FileClose $0
SectionEnd
```

2. Add variables for Auth0 configuration:

```nsis
; Auth0 Configuration
Var AUTH0_DOMAIN
Var AUTH0_CLIENT_ID
Var AUTH0_AUDIENCE
Var AUTH0_ORGANIZATION
```

3. Add a page to collect Auth0 configuration:

```nsis
; Auth0 Configuration Page
Page custom AuthConfigPage AuthConfigPageLeave

Function AuthConfigPage
  !insertmacro MUI_HEADER_TEXT "Auth0 Configuration" "Configure Auth0 settings for authentication"
  
  nsDialogs::Create 1018
  Pop $0
  
  ${NSD_CreateLabel} 0 0 100% 12u "Auth0 Domain:"
  Pop $0
  
  ${NSD_CreateText} 0 13u 100% 12u ""
  Pop $AUTH0_DOMAIN
  
  ${NSD_CreateLabel} 0 30u 100% 12u "Auth0 Client ID:"
  Pop $0
  
  ${NSD_CreateText} 0 43u 100% 12u ""
  Pop $AUTH0_CLIENT_ID
  
  ${NSD_CreateLabel} 0 60u 100% 12u "Auth0 Audience:"
  Pop $0
  
  ${NSD_CreateText} 0 73u 100% 12u ""
  Pop $AUTH0_AUDIENCE
  
  ${NSD_CreateLabel} 0 90u 100% 12u "Auth0 Organization ID (optional):"
  Pop $0
  
  ${NSD_CreateText} 0 103u 100% 12u ""
  Pop $AUTH0_ORGANIZATION
  
  nsDialogs::Show
FunctionEnd

Function AuthConfigPageLeave
  ${NSD_GetText} $AUTH0_DOMAIN $AUTH0_DOMAIN
  ${NSD_GetText} $AUTH0_CLIENT_ID $AUTH0_CLIENT_ID
  ${NSD_GetText} $AUTH0_AUDIENCE $AUTH0_AUDIENCE
  ${NSD_GetText} $AUTH0_ORGANIZATION $AUTH0_ORGANIZATION
FunctionEnd
```

## Step 7: Create a Startup Script with Auth0 Configuration

Create a startup script that passes the Auth0 configuration to the application:

1. Create a new file `rfid-edge-app/scripts/start-with-auth.bat` for Windows:

```batch
@echo off
cd %~dp0\..
python app.py --installer --auth0-domain %1 --auth0-client-id %2 --auth0-audience %3 --auth0-organization %4
```

2. Create a new file `rfid-edge-app/scripts/start-with-auth.sh` for Linux/macOS:

```bash
#!/bin/bash
cd "$(dirname "$0")/.."
python app.py --installer --auth0-domain "$1" --auth0-client-id "$2" --auth0-audience "$3" --auth0-organization "$4"
```

3. Make the script executable:

```bash
chmod +x rfid-edge-app/scripts/start-with-auth.sh
```

## Step 8: Update the Packaging Script

Update the packaging script to include the Auth0 Device Flow implementation:

1. Open `rfid-edge-app/packaging/build.py` and add the Auth0 Device Flow module to the included files:

```python
# Add Auth0 Device Flow module to included files
additional_modules = [
    # Existing modules...
    "src/auth/device_auth.py",
]
```

2. Add the required dependencies to the package:

```python
# Add required dependencies
required_packages = [
    # Existing packages...
    "requests",
    "python-jose",
    "cryptography",
    "qrcode",
]
```

## Step 9: Test the Integration

Test the Device Flow integration:

1. Build the application with the updated code:

```bash
python packaging/build.py
```

2. Run the installer with Auth0 configuration:

```bash
./scripts/start-with-auth.sh "your-tenant.auth0.com" "your-client-id" "your-api-identifier" "your-org-id"
```

3. Verify that the Device Flow authentication works correctly:
   - The application should display a device code and verification URI
   - You should be able to authenticate using the Universal Login
   - After authentication, the application should receive valid tokens
   - The tokens should include organization information

## Step 10: Update Documentation

Update the application documentation to include information about the Auth0 Device Flow:

1. Update the README.md file to mention the new authentication method
2. Add a section to the user guide explaining how to authenticate using the Device Flow
3. Update the developer documentation with information about the Auth0 integration

## Troubleshooting

### Common Integration Issues

1. **Missing dependencies**
   - Ensure all required packages are installed
   - Check that the packages are included in the installer build

2. **Configuration errors**
   - Verify that the Auth0 configuration is correctly passed to the application
   - Check environment variables and command-line arguments

3. **Authentication failures**
   - Verify that the Auth0 application is correctly configured for Device Flow
   - Check that the client ID and audience are correct
   - Ensure the organization ID is valid (if using organizations)

4. **Token storage issues**
   - Check file permissions for the token storage directory
   - Verify that the encryption/decryption is working correctly

## Security Considerations

When integrating the Auth0 Device Flow, keep these security considerations in mind:

1. **Never store client secrets in the installer**
   - The Device Flow is designed to work without client secrets
   - Use only the client ID, which is public information

2. **Secure token storage**
   - Ensure tokens are stored securely with appropriate encryption
   - Use platform-specific secure storage when available

3. **Token validation**
   - Always verify tokens before using them
   - Check token expiration and signature

4. **Error handling**
   - Provide clear error messages without exposing sensitive information
   - Implement proper timeout handling for the Device Flow

5. **Refresh token security**
   - Store refresh tokens securely
   - Implement token rotation if supported by your Auth0 configuration

## Conclusion

By following this integration guide, you have successfully added Auth0 Device Authorization Flow to the RFID Edge Application installer. This provides a secure, user-friendly authentication experience that leverages your existing Auth0 infrastructure and maintains consistency with your web application's authentication flow.