# Auth0 Device Authorization Flow Implementation

## User Story
As an installer user, I want to authenticate with Auth0 using the Device Authorization Flow so that I can securely access the system without directly entering credentials in the installer application.

## Acceptance Criteria
- The installer must use Auth0 Universal Login (same as the web app)
- The installer must implement the Device Authorization Flow (Device Code Flow)
- After login, the installer should receive tokens that include organization information
- The installer should use the tokens to authenticate with the backend API
- The implementation must support multi-organization (Auth0 Organizations)
- The installer should handle errors and timeouts gracefully
- The implementation should securely store and reuse tokens

## Backend Tasks

### Auth0 Configuration
- [ ] Configure Auth0 application settings:
  - Set application type to "Native" or "Regular Web Application"
  - Enable Device Code Flow in Auth0 dashboard
  - Configure allowed callback URLs
  - Enable organization support
  - Set appropriate token lifetime and refresh token settings

### Device Flow Implementation
- [ ] Create a new Python module `device_auth.py` in `rfid-edge-app/src/auth/` with the following functions:
  ```python
  def request_device_code(domain, client_id, audience, scope, organization=None)
  def poll_for_token(domain, client_id, device_code, interval, expires_in)
  def verify_and_decode_jwt(token, domain, audience)
  ```

- [ ] Implement the `request_device_code` function:
  - Make POST request to `https://{domain}/oauth/device/code`
  - Include client_id, audience, scope parameters
  - Add organization parameter if provided
  - Return device code, user code, verification URI, and expiration

- [ ] Implement the `poll_for_token` function:
  - Poll `https://{domain}/oauth/token` endpoint at specified interval
  - Use device_code, client_id, and grant_type="urn:ietf:params:oauth:grant-type:device_code"
  - Handle various response scenarios (authorization_pending, slow_down, expired_token)
  - Return access_token, id_token, refresh_token when successful

- [ ] Implement the `verify_and_decode_jwt` function:
  - Verify token signature using Auth0 public keys
  - Validate token claims (iss, aud, exp)
  - Extract and return user and organization information

### Token Management
- [ ] Create a `TokenManager` class to handle token storage and refresh:
  ```python
  class TokenManager:
      def __init__(self, config_dir)
      def store_tokens(self, tokens)
      def get_tokens(self)
      def refresh_token(self, domain, client_id, refresh_token)
      def is_token_valid(self)
      def get_headers(self)
  ```

- [ ] Implement secure token storage:
  - Use platform-appropriate encryption (similar to existing auth.js)
  - Store tokens in a secure location with appropriate permissions
  - Include refresh token handling for token renewal

### Integration with Installer
- [ ] Modify `app.py` to include the device flow authentication:
  - Add command-line arguments for auth parameters
  - Implement authentication flow in the installer startup
  - Handle authentication errors and provide user feedback

## Frontend Tasks

### User Interface Components
- [ ] Create a device code display screen:
  - Display the user code prominently
  - Show the verification URI
  - Include a QR code linking to the verification URI
  - Add a "Copy to clipboard" button for the verification URI

- [ ] Implement browser auto-launch functionality:
  - Add function to open the verification URI in the default browser
  - Include a "Open in browser" button
  - Provide option to disable auto-launch

- [ ] Create an authentication status screen:
  - Show a progress indicator during polling
  - Display current status (waiting for user, authenticating, etc.)
  - Show countdown timer for code expiration
  - Provide option to cancel authentication

### Error Handling
- [ ] Implement error state UI components:
  - Display meaningful error messages for different failure scenarios
  - Add retry functionality for recoverable errors
  - Provide troubleshooting guidance for common issues

- [ ] Create timeout handling:
  - Show appropriate message when device code expires
  - Provide option to request a new code
  - Include guidance on completing the process more quickly

### Organization Support
- [ ] Add organization selection UI (if organization not provided in config):
  - Create dropdown or input field for organization ID/name
  - Implement organization validation
  - Store selected organization for future use

## Dependencies & Assumptions

### Prerequisites
- Auth0 tenant with Universal Login configured
- Auth0 application configured for Device Flow
- Multi-organization support enabled in Auth0
- Backend API configured as an Auth0 resource server (audience)

### Cross-team Dependencies
- Auth0 administrator must provide application credentials
- Backend API team must ensure JWT validation supports organization claims
- UI/UX team should provide design mockups for the authentication screens

### Technical Requirements
- Python 3.6+ with the following libraries:
  - requests
  - python-jose or pyjwt
  - cryptography
  - qrcode (for QR code generation)
  - webbrowser (for browser auto-launch)

## Security Considerations
- Never store client secrets in the installer
- Use secure storage for tokens with appropriate encryption
- Implement proper token validation and verification
- Use short-lived device codes and implement proper timeout handling
- Follow Auth0 best practices for Device Flow implementation

## Why Device Flow is Better Than Password Flow
Device Flow is superior to Password Flow for this installer application for several reasons:
1. **Security**: The user's credentials are never entered into or stored by the installer application
2. **Consistency**: Uses the same Universal Login experience as the web application
3. **MFA Support**: Automatically supports any MFA configured in Auth0
4. **Organization Support**: Seamlessly integrates with Auth0 Organizations
5. **Compliance**: Better aligns with security best practices and compliance requirements
6. **User Experience**: Provides a more intuitive and secure authentication experience