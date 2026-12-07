# Configuration Tasks for RFID Edge Gateway

This document outlines the tasks required to implement configuration management for the RFID Edge Gateway.

## User Story Reference

- **US-RFID-EGW-04**: As a system administrator, I want to synchronize reader configuration from the backend, so that all edge gateways use consistent settings.
- **US-RFID-EGW-05**: As a system administrator, I want to store configuration locally, so that the gateway can operate during network outages.
- **US-RFID-EGW-06**: As a system administrator, I want to validate configuration, so that invalid settings don't cause operational issues.
- **US-RFID-EGW-07**: As a system administrator, I want to manage reader configuration, so that I can optimize RFID reading performance.
- **US-RFID-EGW-08**: As a system administrator, I want to configure MQTT settings, so that tag data is published to the correct broker.

## Backend Tasks

### API Endpoints

1. Create reader configuration endpoint:
   - Method: GET `/api/v1/rfid/edge-gateway/{gateway_id}/config`
   - Response schema: 
     ```json
     {
       "reader_config": {
         "power_level": "integer",
         "read_mode": "string",
         "session": "integer",
         "search_mode": "string",
         "tag_population": "integer",
         "scan_interval_ms": "integer"
       },
       "mqtt_config": {
         "broker_url": "string",
         "port": "integer",
         "username": "string",
         "password": "string",
         "topic_prefix": "string",
         "qos": "integer",
         "use_ssl": "boolean",
         "client_id_prefix": "string"
       },
       "general_config": {
         "location_id": "string",
         "location_name": "string",
         "reader_id": "string",
         "reader_name": "string",
         "log_level": "string",
         "heartbeat_interval_seconds": "integer"
       }
     }
     ```

2. Create configuration update endpoint:
   - Method: PUT `/api/v1/rfid/edge-gateway/{gateway_id}/config`
   - Request schema: Same as response schema for GET endpoint
   - Response schema:
     ```json
     {
       "status": "string",
       "message": "string",
       "updated_at": "string"
     }
     ```

3. Create configuration validation endpoint:
   - Method: POST `/api/v1/rfid/edge-gateway/validate-config`
   - Request schema: Same as response schema for GET endpoint
   - Response schema:
     ```json
     {
       "valid": "boolean",
       "errors": [
         {
           "field": "string",
           "message": "string"
         }
       ]
     }
     ```

### Database Changes

1. Create `rfid_edge_gateway_config` table:
   ```sql
   CREATE TABLE rfid_edge_gateway_config (
     id SERIAL PRIMARY KEY,
     gateway_id VARCHAR(50) REFERENCES rfid_edge_gateway(gateway_id),
     config_type VARCHAR(20) NOT NULL,
     config_json JSONB NOT NULL,
     version INTEGER NOT NULL DEFAULT 1,
     created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     UNIQUE(gateway_id, config_type)
   );
   ```

2. Create `rfid_edge_gateway_config_history` table:
   ```sql
   CREATE TABLE rfid_edge_gateway_config_history (
     id SERIAL PRIMARY KEY,
     gateway_id VARCHAR(50) REFERENCES rfid_edge_gateway(gateway_id),
     config_type VARCHAR(20) NOT NULL,
     config_json JSONB NOT NULL,
     version INTEGER NOT NULL,
     created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
     updated_by VARCHAR(100)
   );
   ```

### Business Logic

1. Implement configuration management in Django admin:
   ```python
   class RFIDEdgeGatewayConfigAdmin(admin.ModelAdmin):
       list_display = ('gateway_id', 'config_type', 'version', 'updated_at')
       list_filter = ('config_type', 'gateway_id')
       search_fields = ('gateway_id',)
       
       def save_model(self, request, obj, form, change):
           # Validate config JSON
           validate_config(obj.config_type, obj.config_json)
           
           # Increment version
           if change:
               obj.version += 1
           
           # Save to history
           RFIDEdgeGatewayConfigHistory.objects.create(
               gateway_id=obj.gateway_id,
               config_type=obj.config_type,
               config_json=obj.config_json,
               version=obj.version,
               updated_by=request.user.username
           )
           
           super().save_model(request, obj, form, change)
   ```

2. Implement configuration validation:
   ```python
   def validate_config(config_type, config_json):
       if config_type == 'reader_config':
           # Validate reader config
           schema = {
               'type': 'object',
               'properties': {
                   'power_level': {'type': 'integer', 'minimum': 0, 'maximum': 30},
                   'read_mode': {'type': 'string', 'enum': ['DenseReaderM4', 'DenseReaderM8', 'AutosetDenseReader', 'MaxThroughput']},
                   'session': {'type': 'integer', 'minimum': 0, 'maximum': 3},
                   'search_mode': {'type': 'string', 'enum': ['SingleTarget', 'DualTarget', 'ReaderSelected']},
                   'tag_population': {'type': 'integer', 'minimum': 1, 'maximum': 1000},
                   'scan_interval_ms': {'type': 'integer', 'minimum': 100, 'maximum': 10000}
               },
               'required': ['power_level', 'read_mode', 'session', 'search_mode', 'tag_population', 'scan_interval_ms']
           }
       elif config_type == 'mqtt_config':
           # Validate MQTT config
           schema = {
               'type': 'object',
               'properties': {
                   'broker_url': {'type': 'string', 'minLength': 1},
                   'port': {'type': 'integer', 'minimum': 1, 'maximum': 65535},
                   'username': {'type': 'string'},
                   'password': {'type': 'string'},
                   'topic_prefix': {'type': 'string'},
                   'qos': {'type': 'integer', 'minimum': 0, 'maximum': 2},
                   'use_ssl': {'type': 'boolean'},
                   'client_id_prefix': {'type': 'string'}
               },
               'required': ['broker_url', 'port', 'topic_prefix', 'qos', 'use_ssl']
           }
       elif config_type == 'general_config':
           # Validate general config
           schema = {
               'type': 'object',
               'properties': {
                   'location_id': {'type': 'string'},
                   'location_name': {'type': 'string'},
                   'reader_id': {'type': 'string'},
                   'reader_name': {'type': 'string'},
                   'log_level': {'type': 'string', 'enum': ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']},
                   'heartbeat_interval_seconds': {'type': 'integer', 'minimum': 10, 'maximum': 3600}
               },
               'required': ['location_id', 'reader_id', 'log_level', 'heartbeat_interval_seconds']
           }
       else:
           raise ValueError(f"Unknown config type: {config_type}")
       
       # Validate against schema
       jsonschema.validate(config_json, schema)
   ```

3. Implement configuration retrieval:
   ```python
   def get_gateway_config(gateway_id):
       # Get all config types for gateway
       configs = {}
       for config_type in ['reader_config', 'mqtt_config', 'general_config']:
           config = RFIDEdgeGatewayConfig.objects.filter(
               gateway_id=gateway_id,
               config_type=config_type
           ).first()
           
           if config:
               configs[config_type] = config.config_json
           else:
               # Use default config
               configs[config_type] = get_default_config(config_type)
       
       return configs
   ```

## Edge Gateway Tasks

### Configuration Module

1. Create configuration manager:
   ```python
   class ConfigManager:
       def __init__(self, config_dir, api_client):
           self.config_dir = config_dir
           self.api_client = api_client
           self.configs = {}
           self.config_versions = {}
           self.config_lock = asyncio.Lock()
       
       async def initialize(self):
           # Create config directory if it doesn't exist
           os.makedirs(self.config_dir, exist_ok=True)
           
           # Load configs from disk
           await self.load_configs()
           
           # Try to sync with backend
           try:
               await self.sync_configs()
           except Exception as e:
               logger.warning(f"Failed to sync configs during initialization: {str(e)}")
       
       async def load_configs(self):
           async with self.config_lock:
               for config_type in ['reader_config', 'mqtt_config', 'general_config']:
                   config_file = os.path.join(self.config_dir, f"{config_type}.json")
                   version_file = os.path.join(self.config_dir, f"{config_type}.version")
                   
                   if os.path.exists(config_file):
                       try:
                           with open(config_file, 'r') as f:
                               self.configs[config_type] = json.load(f)
                           
                           if os.path.exists(version_file):
                               with open(version_file, 'r') as f:
                                   self.config_versions[config_type] = int(f.read().strip())
                           else:
                               self.config_versions[config_type] = 1
                       except Exception as e:
                           logger.error(f"Failed to load {config_type}: {str(e)}")
                           # Use default config
                           self.configs[config_type] = self.get_default_config(config_type)
                           self.config_versions[config_type] = 1
                   else:
                       # Use default config
                       self.configs[config_type] = self.get_default_config(config_type)
                       self.config_versions[config_type] = 1
       
       async def save_configs(self):
           async with self.config_lock:
               for config_type, config in self.configs.items():
                   config_file = os.path.join(self.config_dir, f"{config_type}.json")
                   version_file = os.path.join(self.config_dir, f"{config_type}.version")
                   
                   try:
                       with open(config_file, 'w') as f:
                           json.dump(config, f, indent=2)
                       
                       with open(version_file, 'w') as f:
                           f.write(str(self.config_versions.get(config_type, 1)))
                   except Exception as e:
                       logger.error(f"Failed to save {config_type}: {str(e)}")
       
       async def sync_configs(self):
           try:
               # Get configs from backend
               response = await self.api_client.request('GET', f'/api/v1/rfid/edge-gateway/{self.get_gateway_id()}/config')
               
               async with self.config_lock:
                   for config_type, config in response.items():
                       # Check if config has changed
                       if config_type not in self.configs or self.configs[config_type] != config:
                           # Validate config
                           if await self.validate_config(config_type, config):
                               # Update config
                               self.configs[config_type] = config
                               self.config_versions[config_type] = self.config_versions.get(config_type, 0) + 1
                           else:
                               logger.error(f"Invalid {config_type} received from backend")
               
               # Save configs to disk
               await self.save_configs()
               
               return True
           except Exception as e:
               logger.error(f"Failed to sync configs: {str(e)}")
               return False
       
       async def validate_config(self, config_type, config):
           try:
               # Validate locally first
               self.validate_config_schema(config_type, config)
               
               # Validate with backend
               response = await self.api_client.request(
                   'POST',
                   '/api/v1/rfid/edge-gateway/validate-config',
                   data={config_type: config}
               )
               
               return response.get('valid', False)
           except Exception as e:
               logger.error(f"Config validation failed: {str(e)}")
               return False
       
       def validate_config_schema(self, config_type, config):
           # Local schema validation
           # Similar to backend validation but implemented in the edge gateway
           pass
       
       def get_config(self, config_type):
           return self.configs.get(config_type, self.get_default_config(config_type))
       
       def get_gateway_id(self):
           # Get gateway ID from general config or generate one
           general_config = self.configs.get('general_config', {})
           gateway_id = general_config.get('gateway_id')
           
           if not gateway_id:
               # Generate gateway ID based on MAC address
               mac = self.get_mac_address()
               gateway_id = f"gateway-{mac.replace(':', '')}"
               
               # Update general config
               if 'general_config' not in self.configs:
                   self.configs['general_config'] = {}
               
               self.configs['general_config']['gateway_id'] = gateway_id
           
           return gateway_id
       
       def get_mac_address(self):
           # Get MAC address of primary network interface
           # Implementation depends on the platform
           pass
       
       def get_default_config(self, config_type):
           if config_type == 'reader_config':
               return {
                   'power_level': 20,
                   'read_mode': 'AutosetDenseReader',
                   'session': 1,
                   'search_mode': 'SingleTarget',
                   'tag_population': 100,
                   'scan_interval_ms': 1000
               }
           elif config_type == 'mqtt_config':
               return {
                   'broker_url': 'localhost',
                   'port': 1883,
                   'username': '',
                   'password': '',
                   'topic_prefix': 'rfid/tags',
                   'qos': 1,
                   'use_ssl': False,
                   'client_id_prefix': 'rfid-gateway'
               }
           elif config_type == 'general_config':
               return {
                   'location_id': '',
                   'location_name': '',
                   'reader_id': '',
                   'reader_name': '',
                   'log_level': 'INFO',
                   'heartbeat_interval_seconds': 60
               }
           else:
               return {}
   ```

### Web Interface

1. Implement configuration endpoints:
   ```python
   @app.get("/api/config/{config_type}")
   async def get_config(config_type: str, request: Request):
       if config_type not in ['reader_config', 'mqtt_config', 'general_config', 'all']:
           raise HTTPException(status_code=400, detail=f"Invalid config type: {config_type}")
       
       if config_type == 'all':
           return app.state.config_manager.configs
       else:
           return app.state.config_manager.get_config(config_type)
   
   @app.put("/api/config/{config_type}")
   async def update_config(config_type: str, config: dict, request: Request):
       if config_type not in ['reader_config', 'mqtt_config', 'general_config']:
           raise HTTPException(status_code=400, detail=f"Invalid config type: {config_type}")
       
       # Validate config
       if not await app.state.config_manager.validate_config(config_type, config):
           raise HTTPException(status_code=400, detail="Invalid configuration")
       
       # Update config
       async with app.state.config_manager.config_lock:
           app.state.config_manager.configs[config_type] = config
           app.state.config_manager.config_versions[config_type] = app.state.config_manager.config_versions.get(config_type, 0) + 1
       
       # Save configs to disk
       await app.state.config_manager.save_configs()
       
       # Try to sync with backend
       try:
           await app.state.config_manager.sync_configs()
       except Exception as e:
           logger.warning(f"Failed to sync configs after update: {str(e)}")
       
       return {"status": "success"}
   
   @app.post("/api/config/sync")
   async def sync_config(request: Request):
       success = await app.state.config_manager.sync_configs()
       
       if success:
           return {"status": "success"}
       else:
           raise HTTPException(status_code=500, detail="Failed to sync configurations")
   ```

2. Implement configuration UI components:
   ```javascript
   // React component for configuration management
   const ConfigurationPage = () => {
     const [activeTab, setActiveTab] = useState('reader');
     const [readerConfig, setReaderConfig] = useState({});
     const [mqttConfig, setMqttConfig] = useState({});
     const [generalConfig, setGeneralConfig] = useState({});
     const [loading, setLoading] = useState(true);
     const [saving, setSaving] = useState(false);
     const [error, setError] = useState(null);
     
     useEffect(() => {
       fetchConfigs();
     }, []);
     
     const fetchConfigs = async () => {
       setLoading(true);
       try {
         const response = await fetch('/api/config/all');
         const data = await response.json();
         
         setReaderConfig(data.reader_config || {});
         setMqttConfig(data.mqtt_config || {});
         setGeneralConfig(data.general_config || {});
         setError(null);
       } catch (err) {
         setError('Failed to load configurations');
         console.error(err);
       } finally {
         setLoading(false);
       }
     };
     
     const saveConfig = async (configType, config) => {
       setSaving(true);
       try {
         const response = await fetch(`/api/config/${configType}`, {
           method: 'PUT',
           headers: {
             'Content-Type': 'application/json',
           },
           body: JSON.stringify(config),
         });
         
         if (!response.ok) {
           const errorData = await response.json();
           throw new Error(errorData.detail || 'Failed to save configuration');
         }
         
         setError(null);
       } catch (err) {
         setError(err.message);
         console.error(err);
       } finally {
         setSaving(false);
       }
     };
     
     const syncConfigs = async () => {
       setSaving(true);
       try {
         const response = await fetch('/api/config/sync', {
           method: 'POST',
         });
         
         if (!response.ok) {
           const errorData = await response.json();
           throw new Error(errorData.detail || 'Failed to sync configurations');
         }
         
         await fetchConfigs();
         setError(null);
       } catch (err) {
         setError(err.message);
         console.error(err);
       } finally {
         setSaving(false);
       }
     };
     
     // Render configuration forms based on activeTab
     // ...
   };
   ```

## Dependencies & Assumptions

### Prerequisites

- Django backend with API endpoints for configuration management
- FastAPI for the edge gateway web interface
- React for the web interface frontend
- JSON Schema for configuration validation
- Secure storage for sensitive configuration (e.g., MQTT credentials)

### Cross-team Needs

- Backend team must provide API endpoints for configuration management
- Frontend team must implement configuration UI components
- DevOps team must ensure proper configuration backup and restore procedures

## Implementation Approach

1. First, implement the backend API endpoints and database changes
2. Implement the configuration manager in the edge gateway
3. Implement the configuration validation logic
4. Implement the web interface for configuration management
5. Test the configuration sync in various network conditions
6. Document the configuration management process for system administrators