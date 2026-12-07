# RFID Edge Application Authentication and Dashboard

## Overview

This task involves enhancing the RFID Edge Application with user authentication, secure configuration management, and a dashboard interface for monitoring RFID readers.

## User Story Reference

This task implements enhancements to the RFID Edge Application that extend the functionality described in:
- US-RFID-EDGE-20: Vehicle RFID Tag Reading
- US-RFID-EDGE-21: Fixed Reader Location Configuration
- US-RFID-EDGE-22: Warehouse Reader Configuration

## Backend Tasks

### API Endpoints

1. Create an authentication endpoint for the RFID Edge Application
   - Method: POST `/api/rfid/edge-app/authenticate/`
   - Request Schema:
     ```json
     {
       "username": "string",
       "password": "string",
       "device_id": "string"
     }
     ```
   - Response Schema:
     ```json
     {
       "token": "string",
       "organization_id": "string",
       "expires_at": "datetime"
     }
     ```

2. Create a reader configuration endpoint
   - Method: GET `/api/rfid/edge-app/reader-configs/`
   - Headers: Authorization with token
   - Response Schema:
     ```json
     {
       "readers": [
         {
           "id": "string",
           "device_id": "string",
           "device_name": "string",
           "reader_type": "string",
           "location_id": "string",
           "location_name": "string",
           "ip_address": "string",
           "port": "integer",
           "scan_interval": "float",
           "debounce_time": "float",
           "threshold_time": "float",
           "auth_username": "string",
           "auth_password": "string"
         }
       ],
       "config_version": "string",
       "last_updated": "datetime"
     }
     ```

### Database Changes

1. Add new fields to the RFIDReader model:
   ```python
   # Add to existing model
   config_version = models.CharField(_("Config Version"), max_length=50, default="1.0")
   last_config_pull = models.DateTimeField(_("Last Config Pull"), blank=True, null=True)
   ```

2. Create EdgeAppDevice model to track edge application instances:
   ```python
   class EdgeAppDevice(models.Model):
       id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
       device_id = models.CharField(_("Device ID"), max_length=100, unique=True)
       device_name = models.CharField(_("Device Name"), max_length=100)
       company = models.ForeignKey("company.Company", on_delete=models.CASCADE)
       last_seen = models.DateTimeField(_("Last Seen"), blank=True, null=True)
       is_active = models.BooleanField(_("Active"), default=True)
       created_at = models.DateTimeField(_("Created At"), auto_now_add=True)
       updated_at = models.DateTimeField(_("Updated At"), auto_now=True)
   ```

### Business Logic

1. Authentication logic:
   ```python
   def authenticate_edge_app(username, password, device_id):
       # Authenticate user with Django auth system
       user = authenticate(username=username, password=password)
       
       if not user or not user.is_active:
           return None
           
       # Get or create edge app device
       edge_device, created = EdgeAppDevice.objects.get_or_create(
           device_id=device_id,
           defaults={
               'device_name': f"Edge App - {device_id[:8]}",
               'company': user.company
           }
       )
       
       # Update last seen
       edge_device.last_seen = timezone.now()
       edge_device.save()
       
       # Generate token with organization ID
       token = create_token_with_org_id(user, edge_device)
       
       return {
           'token': token,
           'organization_id': str(user.company.id),
           'expires_at': timezone.now() + timedelta(days=1)
       }
   ```

2. Reader configuration retrieval logic:
   ```python
   def get_reader_configs(organization_id):
       # Get all active readers for the organization
       readers = RFIDReader.objects.filter(
           company_id=organization_id,
           is_active=True
       ).select_related('reader_type', 'location')
       
       # Format reader configs
       reader_configs = []
       for reader in readers:
           reader_configs.append({
               'id': str(reader.id),
               'device_id': reader.device_id,
               'device_name': reader.device_name,
               'reader_type': reader.reader_type.code,
               'location_id': str(reader.location.id) if reader.location else None,
               'location_name': reader.location.name if reader.location else None,
               'ip_address': reader.ip_address,
               'port': reader.port,
               'scan_interval': reader.scan_interval,
               'debounce_time': reader.debounce_time,
               'threshold_time': reader.threshold_time,
               'auth_username': reader.auth_username,
               'auth_password': reader.auth_password
           })
       
       # Generate config version based on timestamp
       config_version = timezone.now().strftime("%Y%m%d%H%M%S")
       
       return {
           'readers': reader_configs,
           'config_version': config_version,
           'last_updated': timezone.now().isoformat()
       }
   ```

### Dependencies & Assumptions

- Requires existing Django authentication system
- Assumes RFID readers are already configured in the backend
- Requires secure token generation and validation mechanism
- Sensitive reader configuration data must be encrypted in transit

## Frontend Tasks

### UI Components

1. Create Login Screen
   - Username and password input fields
   - Login button
   - Error message display
   - Remember device option

2. Create Dashboard Layout
   - Header with organization name and logout button
   - Sidebar with navigation options
   - Main content area for reader display
   - Status bar showing connection status

3. Create Reader Dashboard
   - Table/grid view of all connected readers
   - Status indicators (online/offline)
   - Real-time tag reading display
   - Config pull button
   - Last config update timestamp

4. Create Reader Detail View
   - Reader information display
   - Configuration settings
   - Real-time tag reading stream
   - Historical reading chart

### API Calls

1. Implement authentication API call
   ```javascript
   async function authenticateUser(username, password) {
     const deviceId = getOrGenerateDeviceId();
     const response = await fetch('/api/rfid/edge-app/authenticate/', {
       method: 'POST',
       headers: { 'Content-Type': 'application/json' },
       body: JSON.stringify({ username, password, device_id: deviceId })
     });
     
     if (!response.ok) {
       throw new Error('Authentication failed');
     }
     
     const authData = await response.json();
     storeAuthData(authData);
     return authData;
   }
   ```

2. Implement config retrieval API call
   ```javascript
   async function fetchReaderConfigs() {
     const authData = getStoredAuthData();
     
     if (!authData || !authData.token) {
       throw new Error('Not authenticated');
     }
     
     const response = await fetch('/api/rfid/edge-app/reader-configs/', {
       headers: {
         'Authorization': `Bearer ${authData.token}`,
         'Content-Type': 'application/json'
       }
     });
     
     if (!response.ok) {
       throw new Error('Failed to fetch reader configurations');
     }
     
     const configData = await response.json();
     storeEncryptedConfigs(configData);
     return configData;
   }
   ```

### User Flows

1. Authentication Flow
   - User opens web interface
   - If not authenticated, show login screen
   - User enters credentials and submits
   - Validate credentials with backend
   - On success, store token and redirect to dashboard
   - On failure, show error message

2. Dashboard Initialization Flow
   - Check for valid authentication token
   - Fetch reader configurations from backend
   - Store configurations securely
   - Initialize reader connections
   - Display reader status on dashboard

3. Config Pull Flow
   - User clicks "Pull Config" button
   - Show loading indicator
   - Fetch latest configurations from backend
   - Update stored configurations
   - Reconnect readers with new configurations
   - Update UI with new status
   - Show success/failure notification

4. Automatic Config Poll Flow
   - Set up hourly timer for config polling
   - When timer triggers, fetch latest configurations
   - Compare with current configurations
   - If changes detected, update and reconnect readers
   - Update last poll timestamp

5. Reader Monitoring Flow
   - For each connected reader, establish data stream
   - Process incoming tag readings
   - Update UI in real-time with latest readings
   - Log reading events for troubleshooting

### Security Considerations

1. Implement secure storage for authentication tokens
   - Use browser's localStorage with encryption
   - Set appropriate token expiration

2. Implement secure storage for reader configurations
   - Encrypt sensitive data before storing
   - Use a derived key from authentication token

3. Implement secure communication
   - Use HTTPS for all API calls
   - Include authentication token in all requests
   - Validate server certificates

4. Implement session management
   - Handle token expiration gracefully
   - Provide automatic re-authentication when possible
   - Clear sensitive data on logout