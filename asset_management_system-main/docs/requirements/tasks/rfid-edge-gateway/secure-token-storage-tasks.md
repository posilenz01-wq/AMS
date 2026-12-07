# Secure Token Storage Tasks for RFID Edge Gateway

This document outlines the tasks required to implement secure token storage using Windows Data Protection API (DPAPI) for the RFID Edge Application.

## User Story Reference

- **US-RFID-EGW-06**: As a system administrator, I want the edge gateway to securely store authentication tokens using Windows DPAPI, so that tokens remain protected even if the application files are accessed.
- **US-RFID-EGW-07**: As a system administrator, I want the edge gateway to automatically retrieve stored tokens after application restart, so that continuous authentication is maintained.
- **US-RFID-EGW-08**: As a system administrator, I want the edge gateway to securely manage tokens for API calls, so that all communications with the backend remain authenticated.

## Backend Tasks

No backend changes are required for this implementation as the secure storage is handled entirely on the client side.

## Edge Gateway Tasks

### Token Security Module

1. Create Windows DPAPI encryption/decryption utilities:
   ```python
   import win32security
   import win32crypt
   import base64
   import logging

   logger = logging.getLogger(__name__)

   class DPAPITokenEncryption:
       """Token encryption using Windows Data Protection API (DPAPI)."""
       
       @staticmethod
       def encrypt_token(token_data):
           """
           Encrypt token data using Windows DPAPI.
           
           Args:
               token_data (str): Token data to encrypt
               
           Returns:
               str: Base64-encoded encrypted data
           """
           try:
               if not token_data:
                   return None
                   
               # Convert string to bytes if needed
               if isinstance(token_data, str):
                   token_bytes = token_data.encode('utf-8')
               else:
                   token_bytes = token_data
                   
               # Encrypt using DPAPI
               encrypted_data = win32crypt.CryptProtectData(
                   token_bytes,
                   "RFID Edge App Token",  # Optional description
                   None,                   # Optional entropy
                   None,                   # Reserved
                   None,                   # UI prompt
                   0                       # Flags
               )
               
               # Convert to base64 for storage
               return base64.b64encode(encrypted_data).decode('utf-8')
           except Exception as e:
               logger.error(f"Failed to encrypt token: {str(e)}")
               return None
       
       @staticmethod
       def decrypt_token(encrypted_token):
           """
           Decrypt token data using Windows DPAPI.
           
           Args:
               encrypted_token (str): Base64-encoded encrypted token data
               
           Returns:
               str: Decrypted token data
           """
           try:
               if not encrypted_token:
                   return None
                   
               # Decode base64
               encrypted_data = base64.b64decode(encrypted_token)
               
               # Decrypt using DPAPI
               decrypted_data, _ = win32crypt.CryptUnprotectData(
                   encrypted_data,
                   None,                   # Optional entropy
                   None,                   # Reserved
                   None,                   # UI prompt
                   0                       # Flags
               )
               
               # Convert bytes to string
               return decrypted_data.decode('utf-8')
           except Exception as e:
               logger.error(f"Failed to decrypt token: {str(e)}")
               return None
   ```

2. Implement secure token storage location:
   ```python
   import os
   import json
   from pathlib import Path
   import logging

   logger = logging.getLogger(__name__)

   class SecureTokenStorage:
       """Secure token storage using Windows DPAPI and user-specific locations."""
       
       def __init__(self, app_name="RFID-Edge-App"):
           """
           Initialize secure token storage.
           
           Args:
               app_name (str): Application name for storage directory
           """
           self.app_name = app_name
           self.token_file = self._get_token_storage_path()
           
       def _get_token_storage_path(self):
           """
           Get path to store encrypted token.
           
           Returns:
               Path: Path object for token storage
           """
           try:
               # Use LocalAppData for Windows
               app_data = os.environ.get('LOCALAPPDATA')
               if not app_data:
                   # Fallback to user home directory
                   app_data = os.path.expanduser("~")
                   
               token_dir = Path(app_data) / self.app_name / "secure"
               token_dir.mkdir(parents=True, exist_ok=True)
               return token_dir / "auth_token.dat"
           except Exception as e:
               logger.error(f"Failed to get token storage path: {str(e)}")
               # Fallback to current directory
               return Path("./auth_token.dat")
       
       def save_token_data(self, token_data):
           """
           Save encrypted token data to file.
           
           Args:
               token_data (str): Encrypted token data
               
           Returns:
               bool: True if successful, False otherwise
           """
           try:
               with open(self.token_file, 'w') as f:
                   f.write(token_data)
               return True
           except Exception as e:
               logger.error(f"Failed to save token data: {str(e)}")
               return False
       
       def load_token_data(self):
           """
           Load encrypted token data from file.
           
           Returns:
               str: Encrypted token data or None if not found
           """
           try:
               if not self.token_file.exists():
                   return None
                   
               with open(self.token_file, 'r') as f:
                   return f.read()
           except Exception as e:
               logger.error(f"Failed to load token data: {str(e)}")
               return None
   ```

3. Create enhanced token manager with DPAPI integration:
   ```python
   import json
   import time
   from datetime import datetime, timedelta
   import logging

   logger = logging.getLogger(__name__)

   class SecureTokenManager:
       """Manages secure storage and retrieval of authentication tokens."""
       
       def __init__(self, auth_client=None):
           """
           Initialize token manager.
           
           Args:
               auth_client: Authentication client for token refresh
           """
           self.auth_client = auth_client
           self.dpapi = DPAPITokenEncryption()
           self.storage = SecureTokenStorage()
           self._access_token = None
           self._refresh_token = None
           self._token_expiry = 0
           
       def initialize(self):
           """
           Initialize token manager by loading tokens from secure storage.
           
           Returns:
               bool: True if tokens were loaded successfully, False otherwise
           """
           try:
               # Load encrypted token data
               encrypted_data = self.storage.load_token_data()
               if not encrypted_data:
                   logger.info("No stored token data found")
                   return False
                   
               # Decrypt token data
               decrypted_data = self.dpapi.decrypt_token(encrypted_data)
               if not decrypted_data:
                   logger.error("Failed to decrypt token data")
                   return False
                   
               # Parse token data
               token_data = json.loads(decrypted_data)
               
               # Extract tokens
               self._access_token = token_data.get("access_token")
               self._refresh_token = token_data.get("refresh_token")
               self._token_expiry = token_data.get("expires_at", 0)
               
               # Check if token is expired
               if time.time() > self._token_expiry:
                   logger.info("Stored token is expired")
                   return False
                   
               logger.info("Successfully loaded tokens from secure storage")
               return True
           except Exception as e:
               logger.error(f"Error initializing token manager: {str(e)}")
               return False
       
       def store_tokens(self, token_data):
           """
           Store tokens securely.
           
           Args:
               token_data (dict): Token data from authentication response
               
           Returns:
               bool: True if successful, False otherwise
           """
           try:
               if not token_data:
                   return False
                   
               # Extract tokens
               access_token = token_data.get("access_token")
               refresh_token = token_data.get("refresh_token")
               expires_in = token_data.get("expires_in", 86400)
               
               if not access_token:
                   return False
                   
               # Cache tokens in memory
               self._access_token = access_token
               self._refresh_token = refresh_token
               self._token_expiry = time.time() + expires_in
               
               # Prepare token storage data
               token_storage = {
                   "access_token": access_token,
                   "refresh_token": refresh_token,
                   "expires_at": self._token_expiry
               }
               
               # Encrypt token data
               encrypted_data = self.dpapi.encrypt_token(json.dumps(token_storage))
               if not encrypted_data:
                   logger.error("Failed to encrypt token data")
                   return False
                   
               # Save encrypted data
               return self.storage.save_token_data(encrypted_data)
           except Exception as e:
               logger.error(f"Error storing tokens: {str(e)}")
               return False
       
       def get_access_token(self):
           """
           Get the current access token, refreshing if needed.
           
           Returns:
               str: Access token or None if not available
           """
           # Check if token exists and is not expired
           if self._access_token and time.time() < self._token_expiry:
               return self._access_token
               
           # If we have an auth client, try to refresh the token
           if self.auth_client:
               try:
                   token_data = self.auth_client.get_token()
                   if token_data:
                       self.store_tokens(token_data)
                       return self._access_token
               except Exception as e:
                   logger.error(f"Failed to refresh token: {str(e)}")
           
           return None
       
       def clear_tokens(self):
           """
           Clear all stored tokens.
           
           Returns:
               bool: True if successful, False otherwise
           """
           try:
               self._access_token = None
               self._refresh_token = None
               self._token_expiry = 0
               
               # Remove token file if it exists
               token_file = self.storage._get_token_storage_path()
               if token_file.exists():
                   token_file.unlink()
               return True
           except Exception as e:
               logger.error(f"Error clearing tokens: {str(e)}")
               return False
   ```

### API Client Integration

1. Update API client to use secure token manager:
   ```python
   class SecureAPIClient:
       """API client with secure token management."""
       
       def __init__(self, base_url, token_manager):
           """
           Initialize secure API client.
           
           Args:
               base_url (str): Base URL for API requests
               token_manager (SecureTokenManager): Token manager instance
           """
           self.base_url = base_url
           self.token_manager = token_manager
           
       async def request(self, method, endpoint, data=None, params=None):
           """
           Make authenticated API request.
           
           Args:
               method (str): HTTP method (GET, POST, etc.)
               endpoint (str): API endpoint
               data (dict): Request data
               params (dict): Query parameters
               
           Returns:
               dict: Response data
               
           Raises:
               APIError: If request fails
           """
           url = f"{self.base_url}{endpoint}"
           
           # Get access token
           access_token = self.token_manager.get_access_token()
           if not access_token:
               raise AuthenticationError("No access token available")
               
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
                   else:
                       # Handle error
                       error_data = await response.text()
                       logger.error(f"API request failed: {error_data}")
                       raise APIError(f"API request failed: {response.status} - {error_data}")
   ```

### Web Server Integration

1. Update the RFID readers endpoint to use secure token manager:
   ```python
   @app.get("/api/rfid/readers")
   async def get_readers(
       user: Dict[str, Any] = Depends(get_current_user)
   ):
       """Get RFID readers configuration."""
       try:
           # Get token from secure token manager
           access_token = app.state.token_manager.get_access_token()
           
           if not access_token:
               logger.error("No access token available")
               raise HTTPException(
                   status_code=status.HTTP_401_UNAUTHORIZED,
                   detail="Authentication required"
               )
           
           # Construct the API URL
           api_url = f"http://localhost:8000/api/v1/rfid/readers/"
           
           # Make API request with token
           response = requests.get(
               api_url,
               headers={"Authorization": f"Bearer {access_token}"}
           )
           
           # Check if response is OK
           if response.status_code != 200:
               logger.error(f"Failed to fetch readers: {response.text}")
               raise HTTPException(
                   status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                   detail=f"Failed to fetch readers: {response.text}"
               )
           
           # Parse response
           readers_data = response.json()
           
           # Store readers data in file storage
           config_storage.save_readers_config(readers_data)
           
           return readers_data
       except Exception as e:
           logger.error(f"Error fetching readers: {e}")
           
           # Try to get readers from file storage
           readers_data = config_storage.load_readers_config()
           if readers_data:
               logger.info("Using readers configuration from file storage")
               return readers_data
           
           raise HTTPException(
               status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
               detail=f"Failed to fetch readers: {str(e)}"
           )
   ```

2. Update authentication endpoints to use secure token manager:
   ```python
   @app.post("/api/auth/token")
   async def token(request: TokenRequest):
       """Get token from device code."""
       try:
           # Check if device code data exists
           if not app.state.device_code_data:
               raise HTTPException(
                   status_code=status.HTTP_400_BAD_REQUEST,
                   detail="No device code available"
               )
           
           # Check if device code matches
           if request.device_code != app.state.device_code_data.get("device_code"):
               raise HTTPException(
                   status_code=status.HTTP_400_BAD_REQUEST,
                   detail="Invalid device code"
               )
           
           # Call Auth0 to get a token
           auth0_url = f"https://{auth_config['domain']}/oauth/token"
           payload = {
               "client_id": request.client_id,
               "device_code": request.device_code,
               "grant_type": "urn:ietf:params:oauth:grant-type:device_code"
           }
           
           response = requests.post(auth0_url, json=payload)
           response_data = response.json()
           
           # Check if the token is ready
           if response.status_code == 200:
               # Store token data in app state for backward compatibility
               app.state.token_data = response_data
               
               # Store tokens securely using DPAPI
               app.state.token_manager.store_tokens(response_data)
               
               return response_data
           else:
               # Return error from Auth0
               raise HTTPException(
                   status_code=status.HTTP_400_BAD_REQUEST,
                   detail=response_data.get("error_description", "Failed to get token")
               )
       except HTTPException as e:
           raise e
       except Exception as e:
           logger.error(f"Error getting token: {e}")
           raise HTTPException(
               status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
               detail=f"Failed to get token: {str(e)}"
           )
   ```

3. Initialize secure token manager in web server:
   ```python
   def __init__(self, ...):
       # Existing initialization code
       
       # Add secure token manager
       self.token_manager = SecureTokenManager()
       
       # Try to load tokens on startup
       self.token_manager.initialize()
       
       # Make token manager available to app state
       self.app.state.token_manager = self.token_manager
   ```

## Dependencies & Assumptions

### Prerequisites

- Windows operating system for DPAPI support
- Python for Windows Extensions (pywin32) package installed
- Auth0 account with Device Flow application configured
- FastAPI for the edge gateway web interface
- aiohttp for async HTTP requests

### Cross-team Needs

- DevOps team must ensure pywin32 is included in the installation package
- Security team must review and approve the token storage implementation
- QA team must test token persistence across application restarts

## Implementation Approach

1. First, add pywin32 to the project dependencies
2. Implement the DPAPI encryption/decryption utilities
3. Create the secure token storage class
4. Implement the enhanced token manager with DPAPI integration
5. Update the API client to use the secure token manager
6. Modify the web server to initialize and use the secure token manager
7. Update authentication endpoints to store tokens securely
8. Update API endpoints to use tokens from the secure token manager
9. Test token persistence across application restarts
10. Test token security by attempting to access the token file directly
11. Document the secure token storage implementation for system administrators