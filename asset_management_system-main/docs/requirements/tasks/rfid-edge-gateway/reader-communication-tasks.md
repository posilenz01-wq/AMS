# Reader Communication Tasks for RFID Edge Gateway

This document outlines the tasks required to implement RFID reader communication for the RFID Edge Gateway.

## User Story Reference

- **US-RFID-EGW-07**: As a system administrator, I want to connect to RFID readers, so that I can collect tag data from multiple readers.
- **US-RFID-EGW-08**: As a system administrator, I want to read tag data, so that I can track assets with RFID tags.
- **US-RFID-EGW-09**: As a system administrator, I want to manage reader power levels, so that I can optimize read range and performance.
- **US-RFID-EGW-10**: As a system administrator, I want to implement reader polling, so that I can collect tag data at regular intervals.
- **US-RFID-EGW-11**: As a system administrator, I want to detect reader faults, so that I can troubleshoot connectivity issues.
- **US-RFID-EGW-12**: As a system administrator, I want to integrate the reader SDK, so that I can communicate with Morx CR20 UHF RFID readers.

## Edge Gateway Tasks

### Reader SDK Integration

1. Create reader SDK wrapper:
   ```python
   class MorxReaderSDK:
       def __init__(self, config):
           self.config = config
           self.reader = None
           self.connected = False
           self.last_error = None
           self.last_connection_attempt = None
           self.connection_lock = asyncio.Lock()
       
       async def connect(self):
           async with self.connection_lock:
               if self.connected:
                   return True
               
               try:
                   # Record connection attempt time
                   self.last_connection_attempt = datetime.now()
                   
                   # Initialize reader SDK
                   self.reader = MorxReader()
                   
                   # Connect to reader
                   ip_address = self.config.get('ip_address', '192.168.1.100')
                   port = self.config.get('port', 5084)
                   
                   success = self.reader.connect(ip_address, port)
                   
                   if success:
                       self.connected = True
                       self.last_error = None
                       
                       # Configure reader settings
                       await self.configure_reader()
                       
                       logger.info(f"Connected to reader at {ip_address}:{port}")
                       return True
                   else:
                       error = self.reader.get_last_error()
                       self.last_error = f"Failed to connect: {error}"
                       logger.error(self.last_error)
                       return False
               except Exception as e:
                   self.last_error = f"Exception during connect: {str(e)}"
                   logger.error(self.last_error)
                   return False
       
       async def disconnect(self):
           async with self.connection_lock:
               if not self.connected or not self.reader:
                   return True
               
               try:
                   self.reader.disconnect()
                   self.connected = False
                   logger.info("Disconnected from reader")
                   return True
               except Exception as e:
                   self.last_error = f"Exception during disconnect: {str(e)}"
                   logger.error(self.last_error)
                   return False
       
       async def configure_reader(self):
           if not self.connected or not self.reader:
               return False
           
           try:
               # Set power level
               power_level = self.config.get('power_level', 20)
               self.reader.set_power_level(power_level)
               
               # Set read mode
               read_mode = self.config.get('read_mode', 'AutosetDenseReader')
               self.reader.set_read_mode(read_mode)
               
               # Set session
               session = self.config.get('session', 1)
               self.reader.set_session(session)
               
               # Set search mode
               search_mode = self.config.get('search_mode', 'SingleTarget')
               self.reader.set_search_mode(search_mode)
               
               # Set tag population
               tag_population = self.config.get('tag_population', 100)
               self.reader.set_tag_population(tag_population)
               
               logger.info("Reader configured successfully")
               return True
           except Exception as e:
               self.last_error = f"Exception during configure: {str(e)}"
               logger.error(self.last_error)
               return False
       
       async def read_tags(self):
           if not self.connected or not self.reader:
               if not await self.connect():
                   return []
           
           try:
               # Read tags
               tags = self.reader.read_tags()
               
               # Process tags
               processed_tags = []
               for tag in tags:
                   processed_tag = {
                       'epc': tag.epc_hex,
                       'rssi': tag.rssi,
                       'antenna': tag.antenna,
                       'read_count': tag.read_count,
                       'timestamp': datetime.now().isoformat(),
                       'reader_id': self.config.get('reader_id', 'unknown')
                   }
                   processed_tags.append(processed_tag)
               
               return processed_tags
           except Exception as e:
               self.last_error = f"Exception during read: {str(e)}"
               logger.error(self.last_error)
               
               # Try to reconnect
               self.connected = False
               await self.connect()
               
               return []
       
       def get_status(self):
           return {
               'connected': self.connected,
               'last_error': self.last_error,
               'last_connection_attempt': self.last_connection_attempt.isoformat() if self.last_connection_attempt else None,
               'config': {
                   'ip_address': self.config.get('ip_address', '192.168.1.100'),
                   'port': self.config.get('port', 5084),
                   'power_level': self.config.get('power_level', 20),
                   'read_mode': self.config.get('read_mode', 'AutosetDenseReader'),
                   'session': self.config.get('session', 1),
                   'search_mode': self.config.get('search_mode', 'SingleTarget'),
                   'tag_population': self.config.get('tag_population', 100)
               }
           }
   ```

2. Create reader manager for multiple readers:
   ```python
   class ReaderManager:
       def __init__(self, config_manager):
           self.config_manager = config_manager
           self.readers = {}
           self.reader_lock = asyncio.Lock()
           self.polling_task = None
           self.polling = False
       
       async def initialize(self):
           # Get reader configurations
           reader_configs = await self.config_manager.get_reader_configs()
           
           # Initialize readers
           for reader_id, config in reader_configs.items():
               await self.add_reader(reader_id, config)
           
           # Start polling
           await self.start_polling()
       
       async def add_reader(self, reader_id, config):
           async with self.reader_lock:
               if reader_id in self.readers:
                   # Update existing reader config
                   self.readers[reader_id].config.update(config)
               else:
                   # Create new reader
                   self.readers[reader_id] = MorxReaderSDK(config)
                   logger.info(f"Added reader {reader_id}")
       
       async def remove_reader(self, reader_id):
           async with self.reader_lock:
               if reader_id in self.readers:
                   # Disconnect reader
                   await self.readers[reader_id].disconnect()
                   
                   # Remove reader
                   del self.readers[reader_id]
                   logger.info(f"Removed reader {reader_id}")
       
       async def get_reader(self, reader_id):
           async with self.reader_lock:
               return self.readers.get(reader_id)
       
       async def get_readers(self):
           async with self.reader_lock:
               return self.readers.copy()
       
       async def start_polling(self):
           if self.polling:
               return
           
           self.polling = True
           self.polling_task = asyncio.create_task(self._polling_loop())
           logger.info("Started reader polling")
       
       async def stop_polling(self):
           if not self.polling:
               return
           
           self.polling = False
           if self.polling_task:
               self.polling_task.cancel()
               try:
                   await self.polling_task
               except asyncio.CancelledError:
                   pass
           
           logger.info("Stopped reader polling")
       
       async def _polling_loop(self):
           while self.polling:
               try:
                   # Get scan interval from config
                   reader_config = self.config_manager.get_config('reader_config')
                   scan_interval_ms = reader_config.get('scan_interval_ms', 1000)
                   
                   # Read tags from all readers
                   all_tags = []
                   async with self.reader_lock:
                       for reader_id, reader in self.readers.items():
                           tags = await reader.read_tags()
                           all_tags.extend(tags)
                   
                   # Process tags
                   if all_tags:
                       await self._process_tags(all_tags)
                   
                   # Wait for next scan
                   await asyncio.sleep(scan_interval_ms / 1000)
               except asyncio.CancelledError:
                   break
               except Exception as e:
                   logger.error(f"Error in polling loop: {str(e)}")
                   await asyncio.sleep(1)
       
       async def _process_tags(self, tags):
           # This will be implemented in the MQTT publishing module
           # For now, just log the tags
           logger.debug(f"Read {len(tags)} tags")
       
       async def get_reader_status(self):
           status = {}
           async with self.reader_lock:
               for reader_id, reader in self.readers.items():
                   status[reader_id] = reader.get_status()
           
           return status
   ```

3. Implement reader fault detection:
   ```python
   class ReaderMonitor:
       def __init__(self, reader_manager):
           self.reader_manager = reader_manager
           self.monitoring_task = None
           self.monitoring = False
       
       async def start_monitoring(self):
           if self.monitoring:
               return
           
           self.monitoring = True
           self.monitoring_task = asyncio.create_task(self._monitoring_loop())
           logger.info("Started reader monitoring")
       
       async def stop_monitoring(self):
           if not self.monitoring:
               return
           
           self.monitoring = False
           if self.monitoring_task:
               self.monitoring_task.cancel()
               try:
                   await self.monitoring_task
               except asyncio.CancelledError:
                   pass
           
           logger.info("Stopped reader monitoring")
       
       async def _monitoring_loop(self):
           while self.monitoring:
               try:
                   # Get reader status
                   status = await self.reader_manager.get_reader_status()
                   
                   # Check for disconnected readers
                   for reader_id, reader_status in status.items():
                       if not reader_status['connected']:
                           logger.warning(f"Reader {reader_id} is disconnected: {reader_status['last_error']}")
                           
                           # Try to reconnect
                           reader = await self.reader_manager.get_reader(reader_id)
                           if reader:
                               await reader.connect()
                   
                   # Wait for next check
                   await asyncio.sleep(30)
               except asyncio.CancelledError:
                   break
               except Exception as e:
                   logger.error(f"Error in monitoring loop: {str(e)}")
                   await asyncio.sleep(5)
   ```

### Web Interface

1. Implement reader status endpoint:
   ```python
   @app.get("/api/readers/status")
   async def get_reader_status(request: Request):
       try:
           status = await app.state.reader_manager.get_reader_status()
           return status
       except Exception as e:
           logger.error(f"Error getting reader status: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   
   @app.post("/api/readers/{reader_id}/connect")
   async def connect_reader(reader_id: str, request: Request):
       try:
           reader = await app.state.reader_manager.get_reader(reader_id)
           if not reader:
               raise HTTPException(status_code=404, detail=f"Reader {reader_id} not found")
           
           success = await reader.connect()
           if success:
               return {"status": "connected"}
           else:
               raise HTTPException(status_code=500, detail=reader.last_error)
       except HTTPException:
           raise
       except Exception as e:
           logger.error(f"Error connecting reader: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   
   @app.post("/api/readers/{reader_id}/disconnect")
   async def disconnect_reader(reader_id: str, request: Request):
       try:
           reader = await app.state.reader_manager.get_reader(reader_id)
           if not reader:
               raise HTTPException(status_code=404, detail=f"Reader {reader_id} not found")
           
           success = await reader.disconnect()
           if success:
               return {"status": "disconnected"}
           else:
               raise HTTPException(status_code=500, detail=reader.last_error)
       except HTTPException:
           raise
       except Exception as e:
           logger.error(f"Error disconnecting reader: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   
   @app.post("/api/readers/{reader_id}/read")
   async def read_tags(reader_id: str, request: Request):
       try:
           reader = await app.state.reader_manager.get_reader(reader_id)
           if not reader:
               raise HTTPException(status_code=404, detail=f"Reader {reader_id} not found")
           
           tags = await reader.read_tags()
           return {"tags": tags}
       except HTTPException:
           raise
       except Exception as e:
           logger.error(f"Error reading tags: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   ```

2. Implement reader configuration endpoints:
   ```python
   @app.get("/api/readers")
   async def get_readers(request: Request):
       try:
           readers = await app.state.reader_manager.get_readers()
           return {reader_id: reader.get_status() for reader_id, reader in readers.items()}
       except Exception as e:
           logger.error(f"Error getting readers: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   
   @app.post("/api/readers")
   async def add_reader(request: Request, reader_config: dict):
       try:
           # Validate reader config
           required_fields = ["reader_id", "ip_address", "port"]
           for field in required_fields:
               if field not in reader_config:
                   raise HTTPException(status_code=400, detail=f"Missing required field: {field}")
           
           reader_id = reader_config.pop("reader_id")
           
           # Add reader
           await app.state.reader_manager.add_reader(reader_id, reader_config)
           
           return {"status": "success", "reader_id": reader_id}
       except HTTPException:
           raise
       except Exception as e:
           logger.error(f"Error adding reader: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   
   @app.delete("/api/readers/{reader_id}")
   async def remove_reader(reader_id: str, request: Request):
       try:
           # Remove reader
           await app.state.reader_manager.remove_reader(reader_id)
           
           return {"status": "success"}
       except Exception as e:
           logger.error(f"Error removing reader: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   
   @app.put("/api/readers/{reader_id}/config")
   async def update_reader_config(reader_id: str, request: Request, config: dict):
       try:
           reader = await app.state.reader_manager.get_reader(reader_id)
           if not reader:
               raise HTTPException(status_code=404, detail=f"Reader {reader_id} not found")
           
           # Update reader config
           reader.config.update(config)
           
           # Reconfigure reader if connected
           if reader.connected:
               success = await reader.configure_reader()
               if not success:
                   raise HTTPException(status_code=500, detail=reader.last_error)
           
           return {"status": "success"}
       except HTTPException:
           raise
       except Exception as e:
           logger.error(f"Error updating reader config: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   ```

3. Implement reader control UI components:
   ```javascript
   // React component for reader management
   const ReaderManagementPage = () => {
     const [readers, setReaders] = useState({});
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState(null);
     
     useEffect(() => {
       fetchReaders();
     }, []);
     
     const fetchReaders = async () => {
       setLoading(true);
       try {
         const response = await fetch('/api/readers');
         const data = await response.json();
         
         setReaders(data);
         setError(null);
       } catch (err) {
         setError('Failed to load readers');
         console.error(err);
       } finally {
         setLoading(false);
       }
     };
     
     const connectReader = async (readerId) => {
       try {
         const response = await fetch(`/api/readers/${readerId}/connect`, {
           method: 'POST',
         });
         
         if (!response.ok) {
           const errorData = await response.json();
           throw new Error(errorData.detail || 'Failed to connect reader');
         }
         
         await fetchReaders();
         setError(null);
       } catch (err) {
         setError(err.message);
         console.error(err);
       }
     };
     
     const disconnectReader = async (readerId) => {
       try {
         const response = await fetch(`/api/readers/${readerId}/disconnect`, {
           method: 'POST',
         });
         
         if (!response.ok) {
           const errorData = await response.json();
           throw new Error(errorData.detail || 'Failed to disconnect reader');
         }
         
         await fetchReaders();
         setError(null);
       } catch (err) {
         setError(err.message);
         console.error(err);
       }
     };
     
     const readTags = async (readerId) => {
       try {
         const response = await fetch(`/api/readers/${readerId}/read`, {
           method: 'POST',
         });
         
         if (!response.ok) {
           const errorData = await response.json();
           throw new Error(errorData.detail || 'Failed to read tags');
         }
         
         const data = await response.json();
         
         // Display tags
         console.log(data.tags);
         
         setError(null);
       } catch (err) {
         setError(err.message);
         console.error(err);
       }
     };
     
     // Render reader management UI
     // ...
   };
   ```

## Dependencies & Assumptions

### Prerequisites

- Morx CR20 UHF RFID reader SDK
- FastAPI for the edge gateway web interface
- React for the web interface frontend
- Asyncio for asynchronous operations

### Cross-team Needs

- Hardware team must provide Morx CR20 UHF RFID readers
- Hardware team must provide documentation for the reader SDK
- Network team must ensure connectivity to the RFID readers

## Implementation Approach

1. First, implement the reader SDK wrapper
2. Implement the reader manager for multiple readers
3. Implement the reader fault detection
4. Implement the web interface for reader status and control
5. Test the reader communication with actual RFID readers
6. Document the reader communication process for system administrators

## Technical Notes

### Morx CR20 UHF RFID Reader SDK

The Morx CR20 UHF RFID reader SDK provides the following key functions:

- `connect(ip_address, port)`: Connect to the reader
- `disconnect()`: Disconnect from the reader
- `set_power_level(power_level)`: Set the reader power level (0-30 dBm)
- `set_read_mode(read_mode)`: Set the reader mode (DenseReaderM4, DenseReaderM8, AutosetDenseReader, MaxThroughput)
- `set_session(session)`: Set the session (0-3)
- `set_search_mode(search_mode)`: Set the search mode (SingleTarget, DualTarget, ReaderSelected)
- `set_tag_population(tag_population)`: Set the estimated tag population (1-1000)
- `read_tags()`: Read tags and return a list of tag objects

Each tag object has the following properties:

- `epc_hex`: EPC code in hexadecimal format
- `rssi`: Received signal strength indicator
- `antenna`: Antenna number
- `read_count`: Number of times the tag was read in this inventory round
- `first_seen_timestamp`: Timestamp when the tag was first seen
- `last_seen_timestamp`: Timestamp when the tag was last seen

### Reader Configuration

The reader configuration includes the following parameters:

- `ip_address`: IP address of the reader
- `port`: Port number of the reader
- `power_level`: Power level in dBm (0-30)
- `read_mode`: Reader mode (DenseReaderM4, DenseReaderM8, AutosetDenseReader, MaxThroughput)
- `session`: Session (0-3)
- `search_mode`: Search mode (SingleTarget, DualTarget, ReaderSelected)
- `tag_population`: Estimated tag population (1-1000)
- `scan_interval_ms`: Interval between scans in milliseconds