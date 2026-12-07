# Authentication Tasks for RFID Edge Gateway - Auth0 Device Flow

This document outlines the tasks required to implement Auth0 Device Flow authentication for the RFID Edge Gateway.

## User Story Reference

- **US-RFID-EGW-06**: As a system administrator, I want the edge gateway to authenticate with Auth0 using Device Flow, so that it can securely communicate with the backend system without requiring a full browser experience.
- **US-RFID-EGW-07**: As a system administrator, I want to easily authorize the edge gateway using a secondary device, so that I can authenticate headless or input-constrained devices.
- **US-RFID-EGW-08**: As a system administrator, I want the edge gateway to manage authentication tokens, so that it can maintain secure communication even during temporary network outages.
- **US-RFID-EGW-09**: As a system administrator, I want to monitor authentication status, so that I can troubleshoot connectivity issues.

## Backend Tasks

### API Endpoints

1. Create Auth0 Device Flow configuration endpoint:
   - Method: GET `/api/v1/rfid/edge-gateway/auth-config`
   - Response schema: 
     ```json
     {
       "auth0_domain": "string",
       "client_id": "string",
       "audience": "string",
       "scope": "string",
       "verification_uri": "string"
     }
     ```

2. Create device activation verification endpoint:
   - Method: GET `/api/v1/rfid/edge-gateway/device-activation-status`
   - Request parameters:
     - `device_code`: The device code received from Auth0
   - Response schema:
     ```json
     {
       "status": "string", // "pending", "complete", "expired"
       "access_token": "string", // Only provided when status is "complete"
       "refresh_token": "string", // Only provided when status is "complete"
       "expires_in": "integer"
     }
     ```

3. Create token refresh endpoint:
   - Method: POST `/api/v1/rfid/edge-gateway/refresh-token`
   - Request schema:
     ```json
     {
       "refresh_token": "string"
     }
     ```
   - Response schema:
     ```json
     {
       "access_token": "string",
       "refresh_token": "string",
       "expires_in": "integer"
     }
     ```

### Database Changes

1. Update `rfid_edge_gateway_auth_config` table to support Device Flow:
   ```sql
   ALTER TABLE rfid_edge_gateway_auth_config
   ADD COLUMN auth_type VARCHAR(20) DEFAULT 'device_flow',
   ADD COLUMN scope VARCHAR(255) DEFAULT 'openid profile offline_access',
   ADD COLUMN verification_uri VARCHAR(255);
   ```

2. Create `rfid_edge_gateway_device_codes` table:
   ```sql
   CREATE TABLE rfid_edge_gateway_device_codes (
     id SERIAL PRIMARY KEY,
     gateway_id VARCHAR(50) REFERENCES rfid_edge_gateway(gateway_id),
     device_code VARCHAR(100) NOT NULL,
     user_code VARCHAR(20) NOT NULL,
     verification_uri VARCHAR(255) NOT NULL,
     verification_uri_complete VARCHAR(255) NOT NULL,
     expires_at TIMESTAMP NOT NULL,
     status VARCHAR(20) DEFAULT 'pending',
     created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
   );
   ```

### Business Logic

1. Implement Auth0 Device Flow configuration in Django admin:
   ```python
   # Create Auth0 native application in Auth0 dashboard with Device Code grant enabled
   # Store client_id and audience in Django admin
   # Associate with gateway_id
   ```

2. Implement device code request handler:
   ```python
   def request_device_code(gateway_id):
       # Get Auth0 config for gateway
       auth_config = RFIDEdgeGatewayAuthConfig.objects.get(gateway_id=gateway_id)
       
       # Request device code from Auth0
       url = f"https://{auth_config.auth0_domain}/oauth/device/code"
       payload = {
           "client_id": auth_config.client_id,
           "scope": auth_config.scope,
           "audience": auth_config.audience
       }
       
       response = requests.post(url, data=payload)
       data = response.json()
       
       # Store device code in database
       device_code = RFIDEdgeGatewayDeviceCode.objects.create(
           gateway_id=gateway_id,
           device_code=data['device_code'],
           user_code=data['user_code'],
           verification_uri=data['verification_uri'],
           verification_uri_complete=data['verification_uri_complete'],
           expires_at=timezone.now() + timedelta(seconds=data['expires_in']),
       )
       
       # Return data to edge gateway
       return {
           "device_code": data['device_code'],
           "user_code": data['user_code'],
           "verification_uri": data['verification_uri'],
           "verification_uri_complete": data['verification_uri_complete'],
           "expires_in": data['expires_in'],
           "interval": data.get('interval', 5)
       }
   ```

3. Implement token polling handler:
   ```python
   def check_device_activation(device_code):
       # Get device code from database
       device_code_obj = RFIDEdgeGatewayDeviceCode.objects.get(device_code=device_code)
       
       # Check if expired
       if device_code_obj.expires_at < timezone.now():
           device_code_obj.status = 'expired'
           device_code_obj.save()
           return {"status": "expired"}
       
       # Check if already activated
       if device_code_obj.status == 'complete':
           # Return stored tokens
           return {
               "status": "complete",
               "access_token": device_code_obj.access_token,
               "refresh_token": device_code_obj.refresh_token,
               "expires_in": device_code_obj.expires_in
           }
       
       # Poll Auth0 for token
       auth_config = RFIDEdgeGatewayAuthConfig.objects.get(gateway_id=device_code_obj.gateway_id)
       url = f"https://{auth_config.auth0_domain}/oauth/token"
       payload = {
           "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
           "device_code": device_code,
           "client_id": auth_config.client_id
       }
       
       response = requests.post(url, data=payload)
       
       if response.status_code == 200:
           # Device has been authorized
           data = response.json()
           device_code_obj.status = 'complete'
           device_code_obj.access_token = data['access_token']
           device_code_obj.refresh_token = data['refresh_token']
           device_code_obj.expires_in = data['expires_in']
           device_code_obj.save()
           
           return {
               "status": "complete",
               "access_token": data['access_token'],
               "refresh_token": data['refresh_token'],
               "expires_in": data['expires_in']
           }
       elif response.status_code == 403:
           # Authorization pending
           error_data = response.json()
           if error_data.get('error') == 'authorization_pending':
               return {"status": "pending"}
           elif error_data.get('error') == 'expired_token':
               device_code_obj.status = 'expired'
               device_code_obj.save()
               return {"status": "expired"}
       
       # Default to pending
       return {"status": "pending"}
   ```

4. Implement token refresh handler:
   ```python
   def refresh_token(refresh_token):
       # Find gateway associated with this refresh token
       device_code_obj = RFIDEdgeGatewayDeviceCode.objects.get(refresh_token=refresh_token)
       auth_config = RFIDEdgeGatewayAuthConfig.objects.get(gateway_id=device_code_obj.gateway_id)
       
       # Request new tokens from Auth0
       url = f"https://{auth_config.auth0_domain}/oauth/token"
       payload = {
           "grant_type": "refresh_token",
           "refresh_token": refresh_token,
           "client_id": auth_config.client_id
       }
       
       response = requests.post(url, data=payload)
       data = response.json()
       
       # Update stored tokens
       device_code_obj.access_token = data['access_token']
       device_code_obj.refresh_token = data['refresh_token']
       device_code_obj.expires_in = data['expires_in']
       device_code_obj.save()
       
       return {
           "access_token": data['access_token'],
           "refresh_token": data['refresh_token'],
           "expires_in": data['expires_in']
       }
   ```

## Edge Gateway Tasks

### Authentication Module

1. Create Auth0 Device Flow client:
   ```python
   class Auth0DeviceFlowClient:
       def __init__(self, config):
           self.domain = config['auth0_domain']
           self.client_id = config['client_id']
           self.audience = config['audience']
           self.scope = config.get('scope', 'openid profile offline_access')
           self.verification_uri = config.get('verification_uri')
           self.device_code = None
           self.user_code = None
           self.verification_uri_complete = None
           self.interval = 5
           self.expires_at = None
           self.access_token = None
           self.refresh_token = None
           self.token_expiry = None
       
       async def request_device_code(self):
           """Request a device code from Auth0"""
           url = f"https://{self.domain}/oauth/device/code"
           payload = {
               "client_id": self.client_id,
               "scope": self.scope,
               "audience": self.audience
           }
           
           async with aiohttp.ClientSession() as session:
               async with session.post(url, data=payload) as response:
                   if response.status == 200:
                       data = await response.json()
                       self.device_code = data['device_code']
                       self.user_code = data['user_code']
                       self.verification_uri = data['verification_uri']
                       self.verification_uri_complete = data['verification_uri_complete']
                       self.interval = data.get('interval', 5)
                       self.expires_at = datetime.now() + timedelta(seconds=data['expires_in'])
                       
                       return {
                           "device_code": self.device_code,
                           "user_code": self.user_code,
                           "verification_uri": self.verification_uri,
                           "verification_uri_complete": self.verification_uri_complete,
                           "expires_in": data['expires_in'],
                           "interval": self.interval
                       }
                   else:
                       error_data = await response.text()
                       logger.error(f"Failed to get device code: {error_data}")
                       raise AuthenticationError(f"Failed to get device code: {response.status}")
       
       async def poll_for_token(self):
           """Poll Auth0 for token using device code"""
           if not self.device_code:
               raise AuthenticationError("No device code available")
           
           url = f"https://{self.domain}/oauth/token"
           payload = {
               "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
               "device_code": self.device_code,
               "client_id": self.client_id
           }
           
           async with aiohttp.ClientSession() as session:
               async with session.post(url, data=payload) as response:
                   if response.status == 200:
                       data = await response.json()
                       self.access_token = data['access_token']
                       self.refresh_token = data.get('refresh_token')
                       self.token_expiry = datetime.now() + timedelta(seconds=data['expires_in'])
                       
                       return {
                           "access_token": self.access_token,
                           "refresh_token": self.refresh_token,
                           "expires_in": data['expires_in']
                       }
                   elif response.status == 403:
                       data = await response.json()
                       error = data.get('error')
                       
                       if error == 'authorization_pending':
                           return {"status": "pending"}
                       elif error == 'slow_down':
                           self.interval += 1
                           return {"status": "slow_down", "interval": self.interval}
                       elif error == 'expired_token':
                           return {"status": "expired"}
                       elif error == 'access_denied':
                           return {"status": "denied"}
                   
                   error_data = await response.text()
                   logger.error(f"Token polling failed: {error_data}")
                   return {"status": "error", "error": error_data}
       
       async def refresh_access_token(self):
           """Refresh the access token using the refresh token"""
           if not self.refresh_token:
               raise AuthenticationError("No refresh token available")
           
           url = f"https://{self.domain}/oauth/token"
           payload = {
               "grant_type": "refresh_token",
               "refresh_token": self.refresh_token,
               "client_id": self.client_id
           }
           
           async with aiohttp.ClientSession() as session:
               async with session.post(url, data=payload) as response:
                   if response.status == 200:
                       data = await response.json()
                       self.access_token = data['access_token']
                       if 'refresh_token' in data:
                           self.refresh_token = data['refresh_token']
                       self.token_expiry = datetime.now() + timedelta(seconds=data['expires_in'])
                       
                       return {
                           "access_token": self.access_token,
                           "refresh_token": self.refresh_token,
                           "expires_in": data['expires_in']
                       }
                   else:
                       error_data = await response.text()
                       logger.error(f"Failed to refresh token: {error_data}")
                       raise AuthenticationError(f"Failed to refresh token: {response.status}")
   ```

2. Implement token management:
   ```python
   class TokenManager:
       def __init__(self, auth_client, storage):
           self.auth_client = auth_client
           self.storage = storage
           self.refresh_window = 300  # 5 minutes before expiry
       
       async def initialize(self):
           """Initialize token manager from storage"""
           # Try to load tokens from storage
           access_token = await self.storage.get('access_token')
           refresh_token = await self.storage.get('refresh_token')
           token_expiry = await self.storage.get('token_expiry')
           
           if access_token and refresh_token and token_expiry:
               expiry_time = datetime.fromisoformat(token_expiry)
               self.auth_client.access_token = access_token
               self.auth_client.refresh_token = refresh_token
               self.auth_client.token_expiry = expiry_time
       
       async def get_token(self):
           """Get a valid access token, refreshing if necessary"""
           now = datetime.now()
           
           # If we have a valid token that's not near expiry
           if (self.auth_client.access_token and 
               self.auth_client.token_expiry and 
               (self.auth_client.token_expiry - now).total_seconds() > self.refresh_window):
               return self.auth_client.access_token
           
           # If we have a refresh token, use it
           if self.auth_client.refresh_token:
               try:
                   result = await self.auth_client.refresh_access_token()
                   # Store updated tokens
                   await self.storage.set('access_token', self.auth_client.access_token)
                   await self.storage.set('refresh_token', self.auth_client.refresh_token)
                   await self.storage.set('token_expiry', self.auth_client.token_expiry.isoformat())
                   return self.auth_client.access_token
               except Exception as e:
                   logger.error(f"Failed to refresh token: {str(e)}")
                   # If refresh fails, we need to re-authenticate
           
           # We need to start device flow authentication
           return None
       
       async def start_device_flow(self):
           """Start the device flow authentication process"""
           result = await self.auth_client.request_device_code()
           return result
       
       async def check_authorization(self):
           """Check if the device has been authorized"""
           if not self.auth_client.device_code:
               return {"status": "no_device_code"}
           
           result = await self.auth_client.poll_for_token()
           
           if result.get("status") == "pending" or result.get("status") == "slow_down":
               return result
           
           if "access_token" in result:
               # Store tokens
               await self.storage.set('access_token', self.auth_client.access_token)
               await self.storage.set('refresh_token', self.auth_client.refresh_token)
               await self.storage.set('token_expiry', self.auth_client.token_expiry.isoformat())
           
           return result
   ```

3. Implement secure API client:
   ```python
   class SecureAPIClient:
       def __init__(self, base_url, token_manager):
           self.base_url = base_url
           self.token_manager = token_manager
       
       async def request(self, method, endpoint, data=None, params=None):
           """Make a secure API request with authentication"""
           url = f"{self.base_url}{endpoint}"
           
           # Get access token
           access_token = await self.token_manager.get_token()
           if not access_token:
               raise AuthenticationError("Not authenticated")
           
           headers = {
               "Authorization": f"Bearer {access_token}",
               "Content-Type": "application/json"
           }
           
           async with aiohttp.ClientSession() as session:
               async with session.request(method, url, json=data, params=params, headers=headers) as response:
                   if response.status in (200, 201, 204):
                       if response.status != 204:  # No content
                           return await response.json()
                       return None
                   elif response.status == 401:
                       # Token might be invalid, try to refresh
                       access_token = await self.token_manager.get_token(force_refresh=True)
                       if not access_token:
                           raise AuthenticationError("Authentication failed")
                       
                       # Retry with new token
                       headers["Authorization"] = f"Bearer {access_token}"
                       async with session.request(method, url, json=data, params=params, headers=headers) as retry_response:
                           if retry_response.status in (200, 201, 204):
                               if retry_response.status != 204:
                                   return await retry_response.json()
                               return None
                           else:
                               error_data = await retry_response.text()
                               logger.error(f"API request failed after token refresh: {error_data}")
                               raise APIError(f"API request failed: {retry_response.status} - {error_data}")
                   else:
                       error_data = await response.text()
                       logger.error(f"API request failed: {error_data}")
                       raise APIError(f"API request failed: {response.status} - {error_data}")
   ```

### Configuration Management

1. Implement authentication configuration storage:
   ```python
   class AuthConfigStorage:
       def __init__(self, config_file):
           self.config_file = config_file
           self.config = {}
           self.load()
       
       def load(self):
           """Load configuration from file"""
           try:
               if os.path.exists(self.config_file):
                   with open(self.config_file, 'r') as f:
                       self.config = json.load(f)
           except Exception as e:
               logger.error(f"Failed to load auth config: {str(e)}")
       
       def save(self):
           """Save configuration to file"""
           try:
               os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
               with open(self.config_file, 'w') as f:
                   json.dump(self.config, f)
           except Exception as e:
               logger.error(f"Failed to save auth config: {str(e)}")
       
       async def get(self, key, default=None):
           """Get a configuration value"""
           return self.config.get(key, default)
       
       async def set(self, key, value):
           """Set a configuration value"""
           self.config[key] = value
           self.save()
       
       async def update(self, config):
           """Update multiple configuration values"""
           self.config.update(config)
           self.save()
   ```

### Web Interface

1. Implement device activation page:
   ```python
   @app.get("/auth/device")
   async def device_activation_page(request: Request):
       """Render the device activation page"""
       # Check if we're already authenticated
       token = await app.state.token_manager.get_token()
       if token:
           return templates.TemplateResponse("auth/already_authenticated.html", {
               "request": request,
               "token_expiry": app.state.auth_client.token_expiry
           })
       
       # Start device flow if not already started
       if not app.state.auth_client.device_code:
           try:
               result = await app.state.token_manager.start_device_flow()
           except Exception as e:
               return templates.TemplateResponse("auth/error.html", {
                   "request": request,
                   "error": str(e)
               })
       
       return templates.TemplateResponse("auth/device_activation.html", {
           "request": request,
           "user_code": app.state.auth_client.user_code,
           "verification_uri": app.state.auth_client.verification_uri,
           "verification_uri_complete": app.state.auth_client.verification_uri_complete,
           "expires_at": app.state.auth_client.expires_at
       })
   ```

2. Implement authentication status API:
   ```python
   @app.get("/api/auth/status")
   async def auth_status(request: Request):
       """Get the current authentication status"""
       try:
           # Check if we have a valid token
           token = await app.state.token_manager.get_token()
           if token:
               expiry_time = app.state.auth_client.token_expiry
               now = datetime.now()
               expires_in = (expiry_time - now).total_seconds()
               
               return {
                   "authenticated": True,
                   "expires_in": max(0, int(expires_in)),
                   "status": "valid" if expires_in > app.state.token_manager.refresh_window else "expiring_soon"
               }
           
           # Check if device flow is in progress
           if app.state.auth_client.device_code:
               return {
                   "authenticated": False,
                   "status": "awaiting_authorization",
                   "user_code": app.state.auth_client.user_code,
                   "verification_uri": app.state.auth_client.verification_uri,
                   "expires_in": max(0, int((app.state.auth_client.expires_at - datetime.now()).total_seconds()))
               }
           
           return {
               "authenticated": False,
               "status": "not_authenticated"
           }
       except Exception as e:
           logger.error(f"Error checking auth status: {str(e)}")
           return {
               "authenticated": False,
               "status": "error",
               "error": str(e)
           }
   ```

3. Implement device authorization polling endpoint:
   ```python
   @app.get("/api/auth/device/poll")
   async def poll_device_authorization(request: Request):
       """Poll for device authorization status"""
       if not app.state.auth_client.device_code:
           return {"status": "no_device_code"}
       
       result = await app.state.token_manager.check_authorization()
       return result
   ```

## Dependencies & Assumptions

### Prerequisites

- Auth0 account with a Native application configured for Device Flow
- Device Flow enabled in the Auth0 application settings
- Grant types must include "Device Code" and "Refresh Token"
- FastAPI for the edge gateway web interface
- aiohttp for async HTTP requests
- Jinja2 templates for rendering the device activation page

### Cross-team Needs

- Backend team must provide Auth0 client credentials
- DevOps team must ensure network connectivity to Auth0 servers
- UI/UX team must provide design for the device activation page
- Security team must review and approve the authentication implementation

## Implementation Approach

1. First, create the Auth0 Native application in the Auth0 dashboard
   - Enable Device Code grant type
   - Enable Refresh Token grant type
   - Configure allowed scopes (openid, profile, offline_access)

2. Implement the backend API endpoints and database changes
   - Create/update database tables
   - Implement device code request handler
   - Implement token polling handler
   - Implement token refresh handler

3. Implement the edge gateway authentication module
   - Create Auth0 Device Flow client
   - Implement token management
   - Implement secure API client
   - Implement configuration storage

4. Implement the web interface
   - Create device activation page template
   - Implement authentication status API
   - Implement device authorization polling endpoint

5. Test the authentication flow
   - Test device code generation
   - Test user authorization on secondary device
   - Test token acquisition
   - Test token refresh
   - Test error handling (network issues, expired tokens, etc.)

6. Document the authentication process for system administrators
   - Create user guide for device activation
   - Document troubleshooting steps