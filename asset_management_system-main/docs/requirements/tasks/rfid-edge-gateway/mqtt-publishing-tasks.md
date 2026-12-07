# MQTT Publishing Tasks for RFID Edge Gateway

This document outlines the tasks required to implement MQTT publishing for the RFID Edge Gateway.

## User Story Reference

- **US-RFID-EGW-10**: As a system administrator, I want to connect to an MQTT broker, so that I can publish tag data to a central message queue.
- **US-RFID-EGW-11**: As a system administrator, I want to publish tag data, so that other systems can process and analyze the data.
- **US-RFID-EGW-12**: As a system administrator, I want to handle offline operation, so that tag data is not lost during network outages.
- **US-RFID-EGW-13**: As a system administrator, I want to implement message batching, so that I can optimize network usage.
- **US-RFID-EGW-14**: As a system administrator, I want to manage MQTT topics, so that I can organize tag data by reader and location.
- **US-RFID-EGW-15**: As a system administrator, I want to configure Quality of Service, so that I can balance reliability and performance.

## Edge Gateway Tasks

### MQTT Client Implementation

1. Create MQTT client wrapper:
   ```python
   class MQTTClient:
       def __init__(self, config, storage_manager):
           self.config = config
           self.storage_manager = storage_manager
           self.client = None
           self.connected = False
           self.last_error = None
           self.last_connection_attempt = None
           self.connection_lock = asyncio.Lock()
           self.message_queue = asyncio.Queue()
           self.publishing_task = None
           self.publishing = False
           self.offline_storage_path = "offline_messages"
       
       async def initialize(self):
           # Create offline storage directory
           await self.storage_manager.create_directory(self.offline_storage_path)
           
           # Start publishing task
           await self.start_publishing()
           
           # Try to connect
           await self.connect()
           
           # Process any stored offline messages
           await self.process_offline_messages()
       
       async def connect(self):
           async with self.connection_lock:
               if self.connected:
                   return True
               
               try:
                   # Record connection attempt time
                   self.last_connection_attempt = datetime.now()
                   
                   # Get MQTT config
                   broker_url = self.config.get('broker_url', 'localhost')
                   port = self.config.get('port', 1883)
                   username = self.config.get('username', '')
                   password = self.config.get('password', '')
                   client_id_prefix = self.config.get('client_id_prefix', 'rfid-gateway')
                   use_ssl = self.config.get('use_ssl', False)
                   
                   # Generate unique client ID
                   client_id = f"{client_id_prefix}-{uuid.uuid4().hex[:8]}"
                   
                   # Create MQTT client
                   self.client = mqtt.Client(client_id=client_id)
                   
                   # Set up callbacks
                   self.client.on_connect = self._on_connect
                   self.client.on_disconnect = self._on_disconnect
                   self.client.on_publish = self._on_publish
                   
                   # Set up authentication if provided
                   if username and password:
                       self.client.username_pw_set(username, password)
                   
                   # Set up SSL if enabled
                   if use_ssl:
                       self.client.tls_set()
                   
                   # Connect to broker
                   self.client.connect_async(broker_url, port)
                   
                   # Start the loop
                   self.client.loop_start()
                   
                   # Wait for connection or timeout
                   for _ in range(10):
                       if self.connected:
                           break
                       await asyncio.sleep(0.5)
                   
                   if not self.connected:
                       self.last_error = "Connection timeout"
                       logger.error(self.last_error)
                       self.client.loop_stop()
                       return False
                   
                   logger.info(f"Connected to MQTT broker at {broker_url}:{port}")
                   return True
               except Exception as e:
                   self.last_error = f"Exception during connect: {str(e)}"
                   logger.error(self.last_error)
                   return False
       
       async def disconnect(self):
           async with self.connection_lock:
               if not self.connected or not self.client:
                   return True
               
               try:
                   self.client.loop_stop()
                   self.client.disconnect()
                   self.connected = False
                   logger.info("Disconnected from MQTT broker")
                   return True
               except Exception as e:
                   self.last_error = f"Exception during disconnect: {str(e)}"
                   logger.error(self.last_error)
                   return False
       
       def _on_connect(self, client, userdata, flags, rc):
           if rc == 0:
               self.connected = True
               self.last_error = None
               logger.info("MQTT connection established")
           else:
               self.connected = False
               self.last_error = f"Connection failed with code {rc}"
               logger.error(self.last_error)
       
       def _on_disconnect(self, client, userdata, rc):
           self.connected = False
           if rc != 0:
               self.last_error = f"Unexpected disconnection with code {rc}"
               logger.error(self.last_error)
           else:
               logger.info("MQTT disconnected")
       
       def _on_publish(self, client, userdata, mid):
           logger.debug(f"Message {mid} published")
       
       async def publish(self, topic, payload, qos=None, retain=False):
           # Add message to queue
           message = {
               'topic': topic,
               'payload': payload,
               'qos': qos if qos is not None else self.config.get('qos', 1),
               'retain': retain,
               'timestamp': datetime.now().isoformat()
           }
           
           await self.message_queue.put(message)
       
       async def start_publishing(self):
           if self.publishing:
               return
           
           self.publishing = True
           self.publishing_task = asyncio.create_task(self._publishing_loop())
           logger.info("Started MQTT publishing")
       
       async def stop_publishing(self):
           if not self.publishing:
               return
           
           self.publishing = False
           if self.publishing_task:
               self.publishing_task.cancel()
               try:
                   await self.publishing_task
               except asyncio.CancelledError:
                   pass
           
           logger.info("Stopped MQTT publishing")
       
       async def _publishing_loop(self):
           while self.publishing:
               try:
                   # Get message from queue with timeout
                   try:
                       message = await asyncio.wait_for(self.message_queue.get(), timeout=1.0)
                   except asyncio.TimeoutError:
                       continue
                   
                   # Try to publish message
                   if self.connected:
                       try:
                           topic = message['topic']
                           payload = message['payload']
                           qos = message['qos']
                           retain = message['retain']
                           
                           # Convert payload to JSON if it's a dict
                           if isinstance(payload, dict):
                               payload = json.dumps(payload)
                           
                           # Publish message
                           self.client.publish(topic, payload, qos=qos, retain=retain)
                           
                           # Mark message as processed
                           self.message_queue.task_done()
                       except Exception as e:
                           logger.error(f"Error publishing message: {str(e)}")
                           
                           # Store message for offline processing
                           await self._store_offline_message(message)
                           
                           # Mark message as processed
                           self.message_queue.task_done()
                   else:
                       # Store message for offline processing
                       await self._store_offline_message(message)
                       
                       # Mark message as processed
                       self.message_queue.task_done()
                       
                       # Try to reconnect
                       if not self.connected:
                           await self.connect()
               except asyncio.CancelledError:
                   break
               except Exception as e:
                   logger.error(f"Error in publishing loop: {str(e)}")
                   await asyncio.sleep(1)
       
       async def _store_offline_message(self, message):
           try:
               # Generate unique filename
               filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:8]}.json"
               filepath = os.path.join(self.offline_storage_path, filename)
               
               # Store message
               await self.storage_manager.write_json(filepath, message)
               
               logger.debug(f"Stored offline message: {filepath}")
           except Exception as e:
               logger.error(f"Error storing offline message: {str(e)}")
       
       async def process_offline_messages(self):
           try:
               # Get list of offline message files
               files = await self.storage_manager.list_files(self.offline_storage_path)
               
               if not files:
                   return
               
               logger.info(f"Processing {len(files)} offline messages")
               
               # Process each file
               for filename in files:
                   filepath = os.path.join(self.offline_storage_path, filename)
                   
                   try:
                       # Read message
                       message = await self.storage_manager.read_json(filepath)
                       
                       # Add message to queue
                       await self.message_queue.put(message)
                       
                       # Delete file
                       await self.storage_manager.delete_file(filepath)
                   except Exception as e:
                       logger.error(f"Error processing offline message {filepath}: {str(e)}")
           except Exception as e:
               logger.error(f"Error processing offline messages: {str(e)}")
       
       def get_status(self):
           return {
               'connected': self.connected,
               'last_error': self.last_error,
               'last_connection_attempt': self.last_connection_attempt.isoformat() if self.last_connection_attempt else None,
               'queue_size': self.message_queue.qsize(),
               'config': {
                   'broker_url': self.config.get('broker_url', 'localhost'),
                   'port': self.config.get('port', 1883),
                   'username': self.config.get('username', ''),
                   'password': '********' if self.config.get('password') else '',
                   'client_id_prefix': self.config.get('client_id_prefix', 'rfid-gateway'),
                   'use_ssl': self.config.get('use_ssl', False),
                   'qos': self.config.get('qos', 1),
                   'topic_prefix': self.config.get('topic_prefix', 'rfid/tags')
               }
           }
   ```

2. Create message batching manager:
   ```python
   class MessageBatchManager:
       def __init__(self, mqtt_client, config):
           self.mqtt_client = mqtt_client
           self.config = config
           self.batches = {}
           self.batch_lock = asyncio.Lock()
           self.batching_task = None
           self.batching = False
       
       async def initialize(self):
           # Start batching task
           await self.start_batching()
       
       async def add_tag(self, tag):
           async with self.batch_lock:
               # Get batch key
               reader_id = tag.get('reader_id', 'unknown')
               batch_key = f"reader-{reader_id}"
               
               # Create batch if it doesn't exist
               if batch_key not in self.batches:
                   self.batches[batch_key] = {
                       'tags': [],
                       'last_update': datetime.now()
                   }
               
               # Add tag to batch
               self.batches[batch_key]['tags'].append(tag)
               self.batches[batch_key]['last_update'] = datetime.now()
       
       async def start_batching(self):
           if self.batching:
               return
           
           self.batching = True
           self.batching_task = asyncio.create_task(self._batching_loop())
           logger.info("Started message batching")
       
       async def stop_batching(self):
           if not self.batching:
               return
           
           self.batching = False
           if self.batching_task:
               self.batching_task.cancel()
               try:
                   await self.batching_task
               except asyncio.CancelledError:
                   pass
           
           logger.info("Stopped message batching")
       
       async def _batching_loop(self):
           while self.batching:
               try:
                   # Get batch config
                   batch_size = self.config.get('batch_size', 100)
                   batch_interval_ms = self.config.get('batch_interval_ms', 1000)
                   
                   # Check for batches to publish
                   await self._check_batches(batch_size, batch_interval_ms)
                   
                   # Wait for next check
                   await asyncio.sleep(batch_interval_ms / 1000 / 2)  # Check twice per interval
               except asyncio.CancelledError:
                   break
               except Exception as e:
                   logger.error(f"Error in batching loop: {str(e)}")
                   await asyncio.sleep(1)
       
       async def _check_batches(self, batch_size, batch_interval_ms):
           now = datetime.now()
           batch_interval = timedelta(milliseconds=batch_interval_ms)
           
           async with self.batch_lock:
               for batch_key, batch in list(self.batches.items()):
                   # Check if batch is ready to publish
                   if len(batch['tags']) >= batch_size or (now - batch['last_update']) >= batch_interval:
                       if batch['tags']:
                           # Publish batch
                           await self._publish_batch(batch_key, batch['tags'])
                           
                           # Clear batch
                           self.batches[batch_key] = {
                               'tags': [],
                               'last_update': now
                           }
       
       async def _publish_batch(self, batch_key, tags):
           try:
               # Get topic prefix
               topic_prefix = self.config.get('topic_prefix', 'rfid/tags')
               
               # Create topic
               topic = f"{topic_prefix}/{batch_key}"
               
               # Create payload
               payload = {
                   'gateway_id': self.config.get('gateway_id', 'unknown'),
                   'timestamp': datetime.now().isoformat(),
                   'tags': tags,
                   'count': len(tags)
               }
               
               # Publish message
               await self.mqtt_client.publish(topic, payload)
               
               logger.debug(f"Published batch of {len(tags)} tags to {topic}")
           except Exception as e:
               logger.error(f"Error publishing batch: {str(e)}")
   ```

3. Implement tag data processor:
   ```python
   class TagDataProcessor:
       def __init__(self, batch_manager, config):
           self.batch_manager = batch_manager
           self.config = config
           self.seen_tags = {}
           self.seen_tags_lock = asyncio.Lock()
           self.deduplication_window_ms = config.get('deduplication_window_ms', 5000)
       
       async def process_tags(self, tags):
           # Process each tag
           for tag in tags:
               await self.process_tag(tag)
       
       async def process_tag(self, tag):
           # Check for required fields
           if 'epc' not in tag:
               logger.warning(f"Tag missing EPC: {tag}")
               return
           
           # Add timestamp if not present
           if 'timestamp' not in tag:
               tag['timestamp'] = datetime.now().isoformat()
           
           # Check for duplicate tag
           if await self._is_duplicate(tag):
               return
           
           # Add tag to batch
           await self.batch_manager.add_tag(tag)
       
       async def _is_duplicate(self, tag):
           epc = tag['epc']
           reader_id = tag.get('reader_id', 'unknown')
           antenna = tag.get('antenna', 0)
           now = datetime.now()
           
           # Create tag key
           tag_key = f"{epc}-{reader_id}-{antenna}"
           
           async with self.seen_tags_lock:
               # Check if tag was seen recently
               if tag_key in self.seen_tags:
                   last_seen = self.seen_tags[tag_key]
                   time_diff = (now - last_seen).total_seconds() * 1000
                   
                   if time_diff < self.deduplication_window_ms:
                       return True
               
               # Update last seen time
               self.seen_tags[tag_key] = now
               
               # Clean up old entries
               self._clean_up_seen_tags()
               
               return False
       
       def _clean_up_seen_tags(self):
           now = datetime.now()
           expiry_time = timedelta(milliseconds=self.deduplication_window_ms)
           
           # Remove expired entries
           for tag_key, last_seen in list(self.seen_tags.items()):
               if (now - last_seen) > expiry_time:
                   del self.seen_tags[tag_key]
   ```

### Web Interface

1. Implement MQTT status endpoint:
   ```python
   @app.get("/api/mqtt/status")
   async def get_mqtt_status(request: Request):
       try:
           status = app.state.mqtt_client.get_status()
           return status
       except Exception as e:
           logger.error(f"Error getting MQTT status: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   
   @app.post("/api/mqtt/connect")
   async def connect_mqtt(request: Request):
       try:
           success = await app.state.mqtt_client.connect()
           if success:
               return {"status": "connected"}
           else:
               raise HTTPException(status_code=500, detail=app.state.mqtt_client.last_error)
       except HTTPException:
           raise
       except Exception as e:
           logger.error(f"Error connecting to MQTT broker: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   
   @app.post("/api/mqtt/disconnect")
   async def disconnect_mqtt(request: Request):
       try:
           success = await app.state.mqtt_client.disconnect()
           if success:
               return {"status": "disconnected"}
           else:
               raise HTTPException(status_code=500, detail=app.state.mqtt_client.last_error)
       except HTTPException:
           raise
       except Exception as e:
           logger.error(f"Error disconnecting from MQTT broker: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   
   @app.post("/api/mqtt/publish")
   async def publish_mqtt(request: Request, message: dict):
       try:
           # Validate message
           required_fields = ["topic", "payload"]
           for field in required_fields:
               if field not in message:
                   raise HTTPException(status_code=400, detail=f"Missing required field: {field}")
           
           # Publish message
           await app.state.mqtt_client.publish(
               message["topic"],
               message["payload"],
               qos=message.get("qos"),
               retain=message.get("retain", False)
           )
           
           return {"status": "published"}
       except HTTPException:
           raise
       except Exception as e:
           logger.error(f"Error publishing MQTT message: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   ```

2. Implement MQTT configuration endpoints:
   ```python
   @app.get("/api/mqtt/config")
   async def get_mqtt_config(request: Request):
       try:
           config = app.state.config_manager.get_config('mqtt_config')
           
           # Mask password
           if 'password' in config:
               config['password'] = '********'
           
           return config
       except Exception as e:
           logger.error(f"Error getting MQTT config: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   
   @app.put("/api/mqtt/config")
   async def update_mqtt_config(request: Request, config: dict):
       try:
           # Validate config
           required_fields = ["broker_url", "port", "topic_prefix"]
           for field in required_fields:
               if field not in config:
                   raise HTTPException(status_code=400, detail=f"Missing required field: {field}")
           
           # Update config
           await app.state.config_manager.update_config('mqtt_config', config)
           
           # Reconnect MQTT client
           await app.state.mqtt_client.disconnect()
           app.state.mqtt_client.config = config
           await app.state.mqtt_client.connect()
           
           return {"status": "success"}
       except HTTPException:
           raise
       except Exception as e:
           logger.error(f"Error updating MQTT config: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   ```

3. Implement MQTT UI components:
   ```javascript
   // React component for MQTT management
   const MQTTManagementPage = () => {
     const [mqttStatus, setMqttStatus] = useState({});
     const [mqttConfig, setMqttConfig] = useState({});
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState(null);
     
     useEffect(() => {
       fetchMqttStatus();
       fetchMqttConfig();
     }, []);
     
     const fetchMqttStatus = async () => {
       setLoading(true);
       try {
         const response = await fetch('/api/mqtt/status');
         const data = await response.json();
         
         setMqttStatus(data);
         setError(null);
       } catch (err) {
         setError('Failed to load MQTT status');
         console.error(err);
       } finally {
         setLoading(false);
       }
     };
     
     const fetchMqttConfig = async () => {
       setLoading(true);
       try {
         const response = await fetch('/api/mqtt/config');
         const data = await response.json();
         
         setMqttConfig(data);
         setError(null);
       } catch (err) {
         setError('Failed to load MQTT config');
         console.error(err);
       } finally {
         setLoading(false);
       }
     };
     
     const connectMqtt = async () => {
       try {
         const response = await fetch('/api/mqtt/connect', {
           method: 'POST',
         });
         
         if (!response.ok) {
           const errorData = await response.json();
           throw new Error(errorData.detail || 'Failed to connect to MQTT broker');
         }
         
         await fetchMqttStatus();
         setError(null);
       } catch (err) {
         setError(err.message);
         console.error(err);
       }
     };
     
     const disconnectMqtt = async () => {
       try {
         const response = await fetch('/api/mqtt/disconnect', {
           method: 'POST',
         });
         
         if (!response.ok) {
           const errorData = await response.json();
           throw new Error(errorData.detail || 'Failed to disconnect from MQTT broker');
         }
         
         await fetchMqttStatus();
         setError(null);
       } catch (err) {
         setError(err.message);
         console.error(err);
       }
     };
     
     const updateMqttConfig = async (config) => {
       try {
         const response = await fetch('/api/mqtt/config', {
           method: 'PUT',
           headers: {
             'Content-Type': 'application/json',
           },
           body: JSON.stringify(config),
         });
         
         if (!response.ok) {
           const errorData = await response.json();
           throw new Error(errorData.detail || 'Failed to update MQTT config');
         }
         
         await fetchMqttConfig();
         await fetchMqttStatus();
         setError(null);
       } catch (err) {
         setError(err.message);
         console.error(err);
       }
     };
     
     // Render MQTT management UI
     // ...
   };
   ```

## Dependencies & Assumptions

### Prerequisites

- Paho MQTT client library
- FastAPI for the edge gateway web interface
- React for the web interface frontend
- Asyncio for asynchronous operations
- Local storage for offline messages

### Cross-team Needs

- Network team must ensure connectivity to the MQTT broker
- Backend team must configure the MQTT broker
- Middleware team must implement MQTT message processing

## Implementation Approach

1. First, implement the MQTT client wrapper
2. Implement the message batching manager
3. Implement the tag data processor
4. Implement the web interface for MQTT status and configuration
5. Test the MQTT publishing with actual RFID readers
6. Document the MQTT publishing process for system administrators

## Technical Notes

### MQTT Message Format

The MQTT message format for tag data is as follows:

```json
{
  "gateway_id": "gateway-001",
  "timestamp": "2023-01-01T12:00:00.000Z",
  "tags": [
    {
      "epc": "3000E2000017001122334455",
      "rssi": -65,
      "antenna": 1,
      "read_count": 5,
      "timestamp": "2023-01-01T12:00:00.000Z",
      "reader_id": "reader-001"
    },
    {
      "epc": "3000E2000017001122334456",
      "rssi": -70,
      "antenna": 1,
      "read_count": 3,
      "timestamp": "2023-01-01T12:00:00.000Z",
      "reader_id": "reader-001"
    }
  ],
  "count": 2
}
```

### MQTT Topics

The MQTT topics are structured as follows:

- `{topic_prefix}/{gateway_id}/reader-{reader_id}` - Tag data from a specific reader
- `{topic_prefix}/{gateway_id}/status` - Gateway status updates
- `{topic_prefix}/{gateway_id}/heartbeat` - Gateway heartbeat messages

### Quality of Service (QoS)

The MQTT Quality of Service levels are as follows:

- QoS 0: At most once delivery (fire and forget)
- QoS 1: At least once delivery (acknowledged delivery)
- QoS 2: Exactly once delivery (assured delivery)

For tag data, QoS 1 is recommended to ensure delivery while maintaining performance.

### Offline Operation

During network outages, the MQTT client will:

1. Store messages in local storage
2. Attempt to reconnect to the MQTT broker
3. Publish stored messages when the connection is restored

This ensures that tag data is not lost during temporary network outages.

### Message Batching

Message batching is used to optimize network usage by:

1. Collecting multiple tag reads into a single message
2. Publishing batches based on size or time interval
3. Reducing the number of MQTT messages sent

This improves performance and reduces network overhead.