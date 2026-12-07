# Authentication Tasks for RFID Edge Gateway

This document outlines the tasks required to implement Auth0 Machine-to-Machine (M2M) authentication for the RFID Edge Gateway.

## User Story Reference

- **US-RFID-EGW-01**: As a system administrator, I want the edge gateway to authenticate with Auth0 M2M, so that it can securely communicate with the backend system.
- **US-RFID-EGW-02**: As a system administrator, I want the edge gateway to manage authentication tokens, so that it can maintain secure communication even during temporary network outages.
- **US-RFID-EGW-03**: As a system administrator, I want the edge gateway to secure API communication, so that data transmitted to the backend is protected.
- **US-RFID-EGW-04**: As a system administrator, I want to configure authentication settings, so that I can adapt to different deployment environments.
- **US-RFID-EGW-05**: As a system administrator, I want to monitor authentication status, so that I can troubleshoot connectivity issues.

## Backend Tasks

### API Endpoints

1. Create Auth0 M2M client configuration endpoint:
   - Method: GET `/api/v1/rfid/edge-gateway/auth-config`
   - Response schema: 
     ```json
     {
       "auth0_domain": "string",
       "client_id": "string",
       "client_secret": "string",
       "audience": "string",
       "grant_type": "string",
       "token_refresh_window_seconds": "integer"
     }
     ```

2. Create edge gateway registration endpoint:
   - Method: POST `/api/v1/rfid/edge-gateway/register`
   - Request schema:
     ```json
     {
       "gateway_id": "string",
       "location_id": "string",
       "name": "string",
       "version": "string",
       "mac_address": "string"
     }
     ```
   - Response schema:
     ```json
     {
       "gateway_id": "string",
       "status": "string",
       "auth_config": {
         "auth0_domain": "string",
         "client_id": "string",
         "client_secret": "string",
         "audience": "string"
       }
     }
     ```

### Database Changes

1. Create `rfid_edge_gateway` table:
   ```sql
   CREATE TABLE rfid_edge_gateway (
     id SERIAL PRIMARY KEY,
     gateway_id VARCHAR(50) UNIQUE NOT NULL,
     location_id INTEGER REFERENCES location(id),
     name VARCHAR(100) NOT NULL,
     version VARCHAR(20),
     mac_address VARCHAR(20),
     status VARCHAR(20) DEFAULT 'active',
     last_seen TIMESTAMP,
     created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
   );
   ```

2. Create `rfid_edge_gateway_auth_config` table:
   ```sql
   CREATE TABLE rfid_edge_gateway_auth_config (
     id SERIAL PRIMARY KEY,
     gateway_id VARCHAR(50) REFERENCES rfid_edge_gateway(gateway_id),
     auth0_domain VARCHAR(100) NOT NULL,
     client_id VARCHAR(100) NOT NULL,
     client_secret VARCHAR(100) NOT NULL,
     audience VARCHAR(100) NOT NULL,
     grant_type VARCHAR(50) DEFAULT 'client_credentials',
     token_refresh_window_seconds INTEGER DEFAULT 300,
     created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
   );
   ```

### Business Logic

1. Implement Auth0 M2M client registration in Django admin:
   ```python
   # Create Auth0 application and API in Auth0 dashboard
   # Store client_id, client_secret, and audience in Django admin
   # Associate with gateway_id
   ```

2. Implement gateway registration logic:
   ```python
   def register_gateway(gateway_data):
       # Check if gateway exists
       gateway = RFIDEdgeGateway.objects.filter(gateway_id=gateway_data['gateway_id']).first()
       
       if gateway:
           # Update existing gateway
           gateway.name = gateway_data['name']
           gateway.version = gateway_data['version']
           gateway.mac_address = gateway_data['mac_address']
           gateway.last_seen = timezone.now()
           gateway.save()
       else:
           # Create new gateway
           gateway = RFIDEdgeGateway.objects.create(
               gateway_id=gateway_data['gateway_id'],
               location_id=gateway_data['location_id'],
               name=gateway_data['name'],
               version=gateway_data['version'],
               mac_address=gateway_data['mac_address']
           )
           
           # Create default auth config
           auth_config = get_default_auth_config()
           RFIDEdgeGatewayAuthConfig.objects.create(
               gateway_id=gateway.gateway_id,
               **auth_config
           )
       
       # Return gateway with auth config
       return {
           'gateway_id': gateway.gateway_id,
           'status': gateway.status,
           'auth_config': get_auth_config_for_gateway(gateway.gateway_id)
       }
   ```

## Edge Gateway Tasks

### Authentication Module

1. Create Auth0 authentication client:
   ```python
   class Auth0Client:
       def __init__(self, config):
           self.domain = config['auth0_domain']
           self.client_id = config['client_id']
           self.client_secret = config['client_secret']
           self.audience = config['audience']
           self.grant_type = config.get('grant_type', 'client_credentials')
           self.token = None
           self.token_expiry = None
           self.refresh_window = config.get('token_refresh_window_seconds', 300)
       
       async def get_token(self):
           # Check if token exists and is not near expiry
           if self.token and self.token_expiry and (self.token_expiry - datetime.now()).total_seconds() > self.refresh_window:
               return self.token
           
           # Get new token
           url = f"https://{self.domain}/oauth/token"
           payload = {
               "client_id": self.client_id,
               "client_secret": self.client_secret,
               "audience": self.audience,
               "grant_type": self.grant_type
           }
           
           async with aiohttp.ClientSession() as session:
               async with session.post(url, json=payload) as response:
                   if response.status == 200:
                       data = await response.json()
                       self.token = data['access_token']
                       # Calculate expiry time (token expiry - refresh window)
                       self.token_expiry = datetime.now() + timedelta(seconds=data['expires_in'])
                       return self.token
                   else:
                       # Handle error
                       error_data = await response.text()
                       logger.error(f"Failed to get Auth0 token: {error_data}")
                       raise AuthenticationError(f"Failed to get Auth0 token: {response.status}")
   ```

2. Implement token management:
   ```python
   class TokenManager:
       def __init__(self, auth_client, storage):
           self.auth_client = auth_client
           self.storage = storage
           self.token = None
           self.token_expiry = None
       
       async def initialize(self):
           # Try to load token from storage
           stored_token = await self.storage.get('auth_token')
           stored_expiry = await self.storage.get('auth_token_expiry')
           
           if stored_token and stored_expiry:
               expiry_time = datetime.fromisoformat(stored_expiry)
               if expiry_time > datetime.now():
                   self.token = stored_token
                   self.token_expiry = expiry_time
       
       async def get_token(self):
           # If no token or near expiry, get new token
           if not self.token or not self.token_expiry or (self.token_expiry - datetime.now()).total_seconds() < self.auth_client.refresh_window:
               try:
                   self.token = await self.auth_client.get_token()
                   # Store token in persistent storage
                   await self.storage.set('auth_token', self.token)
                   await self.storage.set('auth_token_expiry', self.token_expiry.isoformat())
               except Exception as e:
                   logger.error(f"Failed to refresh token: {str(e)}")
                   # If we have an existing token, use it even if near expiry
                   if not self.token:
                       raise
           
           return self.token
   ```

3. Implement secure API client:
   ```python
   class SecureAPIClient:
       def __init__(self, base_url, token_manager):
           self.base_url = base_url
           self.token_manager = token_manager
       
       async def request(self, method, endpoint, data=None, params=None):
           url = f"{self.base_url}{endpoint}"
           headers = {
               "Authorization": f"Bearer {await self.token_manager.get_token()}",
               "Content-Type": "application/json"
           }
           
           async with aiohttp.ClientSession() as session:
               async with session.request(method, url, json=data, params=params, headers=headers) as response:
                   if response.status in (200, 201, 204):
                       if response.status != 204:  # No content
                           return await response.json()
                       return None
                   else:
                       # Handle error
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
           try:
               if os.path.exists(self.config_file):
                   with open(self.config_file, 'r') as f:
                       self.config = json.load(f)
           except Exception as e:
               logger.error(f"Failed to load auth config: {str(e)}")
       
       def save(self):
           try:
               os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
               with open(self.config_file, 'w') as f:
                   json.dump(self.config, f)
           except Exception as e:
               logger.error(f"Failed to save auth config: {str(e)}")
       
       def get(self, key, default=None):
           return self.config.get(key, default)
       
       def set(self, key, value):
           self.config[key] = value
           self.save()
       
       def update(self, config):
           self.config.update(config)
           self.save()
   ```

### Web Interface

1. Implement authentication status endpoint:
   ```python
   @app.get("/api/auth/status")
   async def auth_status(request: Request):
       try:
           # Get token without forcing refresh
           token = app.state.token_manager.token
           token_expiry = app.state.token_manager.token_expiry
           
           if token and token_expiry:
               expiry_time = token_expiry
               now = datetime.now()
               expires_in = (expiry_time - now).total_seconds()
               
               return {
                   "authenticated": True,
                   "expires_in": max(0, int(expires_in)),
                   "status": "valid" if expires_in > app.state.auth_client.refresh_window else "expiring_soon"
               }
           else:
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

2. Implement authentication settings page:
   ```python
   @app.get("/api/auth/config")
   async def get_auth_config(request: Request):
       # Mask sensitive information
       config = app.state.auth_config.config.copy()
       if "client_secret" in config:
           config["client_secret"] = "********"
       return config
   
   @app.post("/api/auth/config")
   async def update_auth_config(request: Request, config: dict):
       # Validate config
       required_fields = ["auth0_domain", "client_id", "client_secret", "audience"]
       for field in required_fields:
           if field not in config:
               raise HTTPException(status_code=400, detail=f"Missing required field: {field}")
       
       # Update config
       app.state.auth_config.update(config)
       
       # Reinitialize auth client
       app.state.auth_client = Auth0Client(config)
       app.state.token_manager = TokenManager(app.state.auth_client, app.state.auth_config)
       await app.state.token_manager.initialize()
       
       return {"status": "success"}
   ```

## Dependencies & Assumptions

### Prerequisites

- Auth0 account with M2M application and API configured
- Django backend with Auth0 integration
- FastAPI for the edge gateway web interface
- aiohttp for async HTTP requests
- Redis for token caching (optional)

### Cross-team Needs

- Backend team must provide Auth0 M2M client credentials
- DevOps team must ensure network connectivity to Auth0 servers
- Security team must review and approve the authentication implementation

## Implementation Approach

1. First, implement the backend API endpoints and database changes
2. Create the Auth0 M2M application and API in the Auth0 dashboard
3. Implement the edge gateway authentication module
4. Implement the token management and secure API client
5. Implement the web interface for authentication status and configuration
6. Test the authentication flow in various network conditions
7. Document the authentication process for system administrators