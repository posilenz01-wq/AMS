# Web Interface Tasks for RFID Edge Gateway

This document outlines the tasks required to implement the web interface for the RFID Edge Gateway.

## User Story Reference

- **US-RFID-EGW-13**: As a system administrator, I want to view a status dashboard, so that I can monitor the health and performance of the edge gateway.
- **US-RFID-EGW-14**: As a system administrator, I want to control readers, so that I can manage RFID reader operations.
- **US-RFID-EGW-15**: As a system administrator, I want to view and edit configuration, so that I can customize the edge gateway for my environment.
- **US-RFID-EGW-16**: As a system administrator, I want to view logs, so that I can troubleshoot issues.
- **US-RFID-EGW-17**: As a system administrator, I want to view tag data, so that I can verify RFID reader operation.
- **US-RFID-EGW-18**: As a system administrator, I want to access API endpoints, so that I can integrate with other systems.
- **US-RFID-EGW-19**: As a system administrator, I want to view system metrics, so that I can monitor resource usage.

## Edge Gateway Tasks

### FastAPI Backend Implementation

1. Create FastAPI application:
   ```python
   from fastapi import FastAPI, HTTPException, Request
   from fastapi.staticfiles import StaticFiles
   from fastapi.middleware.cors import CORSMiddleware
   import uvicorn
   import logging
   import asyncio
   import os
   
   # Configure logging
   logging.basicConfig(
       level=logging.INFO,
       format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
   )
   logger = logging.getLogger("rfid-edge-gateway")
   
   # Create FastAPI app
   app = FastAPI(
       title="RFID Edge Gateway",
       description="API for RFID Edge Gateway",
       version="1.0.0"
   )
   
   # Add CORS middleware
   app.add_middleware(
       CORSMiddleware,
       allow_origins=["*"],
       allow_credentials=True,
       allow_methods=["*"],
       allow_headers=["*"],
   )
   
   # Mount static files
   app.mount("/static", StaticFiles(directory="static"), name="static")
   
   # Startup event
   @app.on_event("startup")
   async def startup_event():
       # Initialize components
       app.state.config_manager = ConfigManager("config")
       await app.state.config_manager.initialize()
       
       app.state.auth_client = Auth0Client(app.state.config_manager.get_config('auth_config'))
       app.state.token_manager = TokenManager(app.state.auth_client, app.state.config_manager)
       await app.state.token_manager.initialize()
       
       app.state.reader_manager = ReaderManager(app.state.config_manager)
       await app.state.reader_manager.initialize()
       
       app.state.reader_monitor = ReaderMonitor(app.state.reader_manager)
       await app.state.reader_monitor.start_monitoring()
       
       app.state.mqtt_client = MQTTClient(
           app.state.config_manager.get_config('mqtt_config'),
           app.state.config_manager
       )
       await app.state.mqtt_client.initialize()
       
       app.state.batch_manager = MessageBatchManager(
           app.state.mqtt_client,
           app.state.config_manager.get_config('mqtt_config')
       )
       await app.state.batch_manager.initialize()
       
       app.state.tag_processor = TagDataProcessor(
           app.state.batch_manager,
           app.state.config_manager.get_config('reader_config')
       )
       
       # Connect reader manager to tag processor
       app.state.reader_manager.tag_processor = app.state.tag_processor
       
       logger.info("RFID Edge Gateway started")
   
   # Shutdown event
   @app.on_event("shutdown")
   async def shutdown_event():
       # Stop components
       await app.state.reader_monitor.stop_monitoring()
       await app.state.reader_manager.stop_polling()
       await app.state.batch_manager.stop_batching()
       await app.state.mqtt_client.stop_publishing()
       await app.state.mqtt_client.disconnect()
       
       logger.info("RFID Edge Gateway stopped")
   
   # Root endpoint
   @app.get("/")
   async def root():
       return {"message": "RFID Edge Gateway API"}
   
   # Health check endpoint
   @app.get("/health")
   async def health():
       return {"status": "healthy"}
   ```

2. Implement system status endpoint:
   ```python
   @app.get("/api/status")
   async def get_status(request: Request):
       try:
           # Get component status
           reader_status = await app.state.reader_manager.get_reader_status()
           mqtt_status = app.state.mqtt_client.get_status()
           auth_status = {
               "authenticated": app.state.token_manager.token is not None,
               "token_expiry": app.state.token_manager.token_expiry.isoformat() if app.state.token_manager.token_expiry else None
           }
           
           # Get system metrics
           import psutil
           system_metrics = {
               "cpu_percent": psutil.cpu_percent(),
               "memory_percent": psutil.virtual_memory().percent,
               "disk_percent": psutil.disk_usage('/').percent
           }
           
           return {
               "gateway_id": app.state.config_manager.get_config('general_config').get('gateway_id', 'unknown'),
               "version": "1.0.0",
               "uptime": "TODO",  # TODO: Track uptime
               "readers": reader_status,
               "mqtt": mqtt_status,
               "auth": auth_status,
               "system": system_metrics
           }
       except Exception as e:
           logger.error(f"Error getting status: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   ```

3. Implement tag data endpoint:
   ```python
   @app.get("/api/tags")
   async def get_tags(request: Request, limit: int = 100):
       try:
           # Get recent tags
           tags = []
           
           # Read tags from all readers
           readers = await app.state.reader_manager.get_readers()
           for reader_id, reader in readers.items():
               reader_tags = await reader.read_tags()
               for tag in reader_tags:
                   tag['reader_id'] = reader_id
                   tags.append(tag)
           
           # Sort by timestamp (newest first)
           tags.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
           
           # Limit number of tags
           tags = tags[:limit]
           
           return {"tags": tags}
       except Exception as e:
           logger.error(f"Error getting tags: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   ```

4. Implement log viewing endpoint:
   ```python
   @app.get("/api/logs")
   async def get_logs(request: Request, limit: int = 100):
       try:
           # Get log file path
           log_file = app.state.config_manager.get_config('general_config').get('log_file', 'logs/rfid-edge-gateway.log')
           
           # Read log file
           logs = []
           if os.path.exists(log_file):
               with open(log_file, 'r') as f:
                   # Read last N lines
                   lines = f.readlines()
                   logs = lines[-limit:]
           
           return {"logs": logs}
       except Exception as e:
           logger.error(f"Error getting logs: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   ```

5. Create main application entry point:
   ```python
   def main():
       # Get configuration
       import argparse
       parser = argparse.ArgumentParser(description='RFID Edge Gateway')
       parser.add_argument('--host', type=str, default='0.0.0.0', help='Host to bind to')
       parser.add_argument('--port', type=int, default=8000, help='Port to bind to')
       parser.add_argument('--config-dir', type=str, default='config', help='Configuration directory')
       args = parser.parse_args()
       
       # Start FastAPI application
       uvicorn.run(
           "rfid_edge_gateway.app:app",
           host=args.host,
           port=args.port,
           reload=False
       )
   
   if __name__ == "__main__":
       main()
   ```

### React Frontend Implementation

1. Create React application structure:
   ```
   frontend/
   ├── public/
   │   ├── index.html
   │   ├── favicon.ico
   │   └── ...
   ├── src/
   │   ├── components/
   │   │   ├── Dashboard.js
   │   │   ├── ReaderControl.js
   │   │   ├── Configuration.js
   │   │   ├── LogViewer.js
   │   │   ├── TagViewer.js
   │   │   └── ...
   │   ├── services/
   │   │   ├── api.js
   │   │   └── ...
   │   ├── App.js
   │   ├── index.js
   │   └── ...
   ├── package.json
   └── ...
   ```

2. Implement API service:
   ```javascript
   // src/services/api.js
   const API_BASE_URL = '/api';
   
   export const fetchStatus = async () => {
     const response = await fetch(`${API_BASE_URL}/status`);
     if (!response.ok) {
       throw new Error(`Failed to fetch status: ${response.statusText}`);
     }
     return response.json();
   };
   
   export const fetchTags = async (limit = 100) => {
     const response = await fetch(`${API_BASE_URL}/tags?limit=${limit}`);
     if (!response.ok) {
       throw new Error(`Failed to fetch tags: ${response.statusText}`);
     }
     return response.json();
   };
   
   export const fetchLogs = async (limit = 100) => {
     const response = await fetch(`${API_BASE_URL}/logs?limit=${limit}`);
     if (!response.ok) {
       throw new Error(`Failed to fetch logs: ${response.statusText}`);
     }
     return response.json();
   };
   
   export const fetchReaders = async () => {
     const response = await fetch(`${API_BASE_URL}/readers`);
     if (!response.ok) {
       throw new Error(`Failed to fetch readers: ${response.statusText}`);
     }
     return response.json();
   };
   
   export const connectReader = async (readerId) => {
     const response = await fetch(`${API_BASE_URL}/readers/${readerId}/connect`, {
       method: 'POST',
     });
     if (!response.ok) {
       throw new Error(`Failed to connect reader: ${response.statusText}`);
     }
     return response.json();
   };
   
   export const disconnectReader = async (readerId) => {
     const response = await fetch(`${API_BASE_URL}/readers/${readerId}/disconnect`, {
       method: 'POST',
     });
     if (!response.ok) {
       throw new Error(`Failed to disconnect reader: ${response.statusText}`);
     }
     return response.json();
   };
   
   export const fetchMqttStatus = async () => {
     const response = await fetch(`${API_BASE_URL}/mqtt/status`);
     if (!response.ok) {
       throw new Error(`Failed to fetch MQTT status: ${response.statusText}`);
     }
     return response.json();
   };
   
   export const connectMqtt = async () => {
     const response = await fetch(`${API_BASE_URL}/mqtt/connect`, {
       method: 'POST',
     });
     if (!response.ok) {
       throw new Error(`Failed to connect MQTT: ${response.statusText}`);
     }
     return response.json();
   };
   
   export const disconnectMqtt = async () => {
     const response = await fetch(`${API_BASE_URL}/mqtt/disconnect`, {
       method: 'POST',
     });
     if (!response.ok) {
       throw new Error(`Failed to disconnect MQTT: ${response.statusText}`);
     }
     return response.json();
   };
   
   export const fetchConfig = async (configType) => {
     const response = await fetch(`${API_BASE_URL}/config/${configType}`);
     if (!response.ok) {
       throw new Error(`Failed to fetch config: ${response.statusText}`);
     }
     return response.json();
   };
   
   export const updateConfig = async (configType, config) => {
     const response = await fetch(`${API_BASE_URL}/config/${configType}`, {
       method: 'PUT',
       headers: {
         'Content-Type': 'application/json',
       },
       body: JSON.stringify(config),
     });
     if (!response.ok) {
       throw new Error(`Failed to update config: ${response.statusText}`);
     }
     return response.json();
   };
   ```

3. Implement Dashboard component:
   ```javascript
   // src/components/Dashboard.js
   import React, { useState, useEffect } from 'react';
   import { fetchStatus } from '../services/api';
   
   const Dashboard = () => {
     const [status, setStatus] = useState(null);
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState(null);
     
     useEffect(() => {
       const fetchData = async () => {
         try {
           const data = await fetchStatus();
           setStatus(data);
           setError(null);
         } catch (err) {
           setError(err.message);
           console.error(err);
         } finally {
           setLoading(false);
         }
       };
       
       fetchData();
       
       // Refresh status every 5 seconds
       const interval = setInterval(fetchData, 5000);
       
       return () => clearInterval(interval);
     }, []);
     
     if (loading) {
       return <div>Loading...</div>;
     }
     
     if (error) {
       return <div>Error: {error}</div>;
     }
     
     return (
       <div className="dashboard">
         <h1>RFID Edge Gateway Dashboard</h1>
         
         <div className="status-card">
           <h2>Gateway Status</h2>
           <p>Gateway ID: {status.gateway_id}</p>
           <p>Version: {status.version}</p>
           <p>Uptime: {status.uptime}</p>
         </div>
         
         <div className="status-card">
           <h2>System Metrics</h2>
           <p>CPU: {status.system.cpu_percent}%</p>
           <p>Memory: {status.system.memory_percent}%</p>
           <p>Disk: {status.system.disk_percent}%</p>
         </div>
         
         <div className="status-card">
           <h2>MQTT Status</h2>
           <p>Connected: {status.mqtt.connected ? 'Yes' : 'No'}</p>
           <p>Queue Size: {status.mqtt.queue_size}</p>
           {status.mqtt.last_error && (
             <p>Last Error: {status.mqtt.last_error}</p>
           )}
         </div>
         
         <div className="status-card">
           <h2>Reader Status</h2>
           {Object.entries(status.readers).map(([readerId, readerStatus]) => (
             <div key={readerId} className="reader-status">
               <h3>{readerId}</h3>
               <p>Connected: {readerStatus.connected ? 'Yes' : 'No'}</p>
               {readerStatus.last_error && (
                 <p>Last Error: {readerStatus.last_error}</p>
               )}
             </div>
           ))}
         </div>
       </div>
     );
   };
   
   export default Dashboard;
   ```

4. Implement Tag Viewer component:
   ```javascript
   // src/components/TagViewer.js
   import React, { useState, useEffect } from 'react';
   import { fetchTags } from '../services/api';
   
   const TagViewer = () => {
     const [tags, setTags] = useState([]);
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState(null);
     const [refreshInterval, setRefreshInterval] = useState(5000);
     const [autoRefresh, setAutoRefresh] = useState(true);
     
     useEffect(() => {
       const fetchData = async () => {
         try {
           const data = await fetchTags();
           setTags(data.tags);
           setError(null);
         } catch (err) {
           setError(err.message);
           console.error(err);
         } finally {
           setLoading(false);
         }
       };
       
       fetchData();
       
       // Set up auto-refresh
       let interval = null;
       if (autoRefresh) {
         interval = setInterval(fetchData, refreshInterval);
       }
       
       return () => {
         if (interval) {
           clearInterval(interval);
         }
       };
     }, [autoRefresh, refreshInterval]);
     
     const handleRefresh = async () => {
       setLoading(true);
       try {
         const data = await fetchTags();
         setTags(data.tags);
         setError(null);
       } catch (err) {
         setError(err.message);
         console.error(err);
       } finally {
         setLoading(false);
       }
     };
     
     const handleAutoRefreshChange = (e) => {
       setAutoRefresh(e.target.checked);
     };
     
     const handleRefreshIntervalChange = (e) => {
       setRefreshInterval(parseInt(e.target.value, 10));
     };
     
     if (loading && tags.length === 0) {
       return <div>Loading...</div>;
     }
     
     if (error && tags.length === 0) {
       return <div>Error: {error}</div>;
     }
     
     return (
       <div className="tag-viewer">
         <h1>Tag Viewer</h1>
         
         <div className="controls">
           <button onClick={handleRefresh} disabled={loading}>
             Refresh
           </button>
           
           <label>
             <input
               type="checkbox"
               checked={autoRefresh}
               onChange={handleAutoRefreshChange}
             />
             Auto-refresh
           </label>
           
           {autoRefresh && (
             <select value={refreshInterval} onChange={handleRefreshIntervalChange}>
               <option value={1000}>1 second</option>
               <option value={5000}>5 seconds</option>
               <option value={10000}>10 seconds</option>
               <option value={30000}>30 seconds</option>
             </select>
           )}
         </div>
         
         {error && <div className="error">Error: {error}</div>}
         
         <table className="tag-table">
           <thead>
             <tr>
               <th>EPC</th>
               <th>Reader</th>
               <th>Antenna</th>
               <th>RSSI</th>
               <th>Read Count</th>
               <th>Timestamp</th>
             </tr>
           </thead>
           <tbody>
             {tags.map((tag, index) => (
               <tr key={index}>
                 <td>{tag.epc}</td>
                 <td>{tag.reader_id}</td>
                 <td>{tag.antenna}</td>
                 <td>{tag.rssi}</td>
                 <td>{tag.read_count}</td>
                 <td>{new Date(tag.timestamp).toLocaleString()}</td>
               </tr>
             ))}
           </tbody>
         </table>
         
         {tags.length === 0 && <p>No tags found.</p>}
       </div>
     );
   };
   
   export default TagViewer;
   ```

5. Implement Log Viewer component:
   ```javascript
   // src/components/LogViewer.js
   import React, { useState, useEffect, useRef } from 'react';
   import { fetchLogs } from '../services/api';
   
   const LogViewer = () => {
     const [logs, setLogs] = useState([]);
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState(null);
     const [autoRefresh, setAutoRefresh] = useState(true);
     const [refreshInterval, setRefreshInterval] = useState(5000);
     const [logLimit, setLogLimit] = useState(100);
     const logEndRef = useRef(null);
     
     useEffect(() => {
       const fetchData = async () => {
         try {
           const data = await fetchLogs(logLimit);
           setLogs(data.logs);
           setError(null);
         } catch (err) {
           setError(err.message);
           console.error(err);
         } finally {
           setLoading(false);
         }
       };
       
       fetchData();
       
       // Set up auto-refresh
       let interval = null;
       if (autoRefresh) {
         interval = setInterval(fetchData, refreshInterval);
       }
       
       return () => {
         if (interval) {
           clearInterval(interval);
         }
       };
     }, [autoRefresh, refreshInterval, logLimit]);
     
     useEffect(() => {
       // Scroll to bottom when logs change
       if (logEndRef.current) {
         logEndRef.current.scrollIntoView({ behavior: 'smooth' });
       }
     }, [logs]);
     
     const handleRefresh = async () => {
       setLoading(true);
       try {
         const data = await fetchLogs(logLimit);
         setLogs(data.logs);
         setError(null);
       } catch (err) {
         setError(err.message);
         console.error(err);
       } finally {
         setLoading(false);
       }
     };
     
     const handleAutoRefreshChange = (e) => {
       setAutoRefresh(e.target.checked);
     };
     
     const handleRefreshIntervalChange = (e) => {
       setRefreshInterval(parseInt(e.target.value, 10));
     };
     
     const handleLogLimitChange = (e) => {
       setLogLimit(parseInt(e.target.value, 10));
     };
     
     if (loading && logs.length === 0) {
       return <div>Loading...</div>;
     }
     
     if (error && logs.length === 0) {
       return <div>Error: {error}</div>;
     }
     
     return (
       <div className="log-viewer">
         <h1>Log Viewer</h1>
         
         <div className="controls">
           <button onClick={handleRefresh} disabled={loading}>
             Refresh
           </button>
           
           <label>
             <input
               type="checkbox"
               checked={autoRefresh}
               onChange={handleAutoRefreshChange}
             />
             Auto-refresh
           </label>
           
           {autoRefresh && (
             <select value={refreshInterval} onChange={handleRefreshIntervalChange}>
               <option value={1000}>1 second</option>
               <option value={5000}>5 seconds</option>
               <option value={10000}>10 seconds</option>
               <option value={30000}>30 seconds</option>
             </select>
           )}
           
           <label>
             Limit:
             <select value={logLimit} onChange={handleLogLimitChange}>
               <option value={50}>50 lines</option>
               <option value={100}>100 lines</option>
               <option value={500}>500 lines</option>
               <option value={1000}>1000 lines</option>
             </select>
           </label>
         </div>
         
         {error && <div className="error">Error: {error}</div>}
         
         <div className="log-container">
           <pre>
             {logs.join('')}
             <div ref={logEndRef} />
           </pre>
         </div>
       </div>
     );
   };
   
   export default LogViewer;
   ```

6. Implement main App component:
   ```javascript
   // src/App.js
   import React from 'react';
   import { BrowserRouter as Router, Route, Switch, Link } from 'react-router-dom';
   import Dashboard from './components/Dashboard';
   import ReaderControl from './components/ReaderControl';
   import Configuration from './components/Configuration';
   import LogViewer from './components/LogViewer';
   import TagViewer from './components/TagViewer';
   import './App.css';
   
   const App = () => {
     return (
       <Router>
         <div className="app">
           <nav className="sidebar">
             <div className="logo">
               <h1>RFID Gateway</h1>
             </div>
             <ul className="nav-links">
               <li>
                 <Link to="/">Dashboard</Link>
               </li>
               <li>
                 <Link to="/readers">Readers</Link>
               </li>
               <li>
                 <Link to="/tags">Tags</Link>
               </li>
               <li>
                 <Link to="/config">Configuration</Link>
               </li>
               <li>
                 <Link to="/logs">Logs</Link>
               </li>
             </ul>
           </nav>
           
           <main className="content">
             <Switch>
               <Route exact path="/" component={Dashboard} />
               <Route path="/readers" component={ReaderControl} />
               <Route path="/tags" component={TagViewer} />
               <Route path="/config" component={Configuration} />
               <Route path="/logs" component={LogViewer} />
             </Switch>
           </main>
         </div>
       </Router>
     );
   };
   
   export default App;
   ```

### Static Files

1. Create HTML template:
   ```html
   <!-- static/index.html -->
   <!DOCTYPE html>
   <html lang="en">
   <head>
     <meta charset="UTF-8">
     <meta name="viewport" content="width=device-width, initial-scale=1.0">
     <title>RFID Edge Gateway</title>
     <link rel="stylesheet" href="/static/css/styles.css">
   </head>
   <body>
     <div id="root"></div>
     <script src="/static/js/bundle.js"></script>
   </body>
   </html>
   ```

2. Create CSS styles:
   ```css
   /* static/css/styles.css */
   :root {
     --primary-color: #2c3e50;
     --secondary-color: #3498db;
     --background-color: #f5f5f5;
     --card-background: #ffffff;
     --text-color: #333333;
     --border-color: #dddddd;
   }
   
   * {
     box-sizing: border-box;
     margin: 0;
     padding: 0;
   }
   
   body {
     font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
     background-color: var(--background-color);
     color: var(--text-color);
   }
   
   .app {
     display: flex;
     min-height: 100vh;
   }
   
   .sidebar {
     width: 250px;
     background-color: var(--primary-color);
     color: white;
     padding: 20px 0;
   }
   
   .logo {
     padding: 0 20px 20px;
     border-bottom: 1px solid rgba(255, 255, 255, 0.1);
   }
   
   .logo h1 {
     font-size: 1.5rem;
   }
   
   .nav-links {
     list-style: none;
     padding: 20px 0;
   }
   
   .nav-links li {
     padding: 10px 20px;
   }
   
   .nav-links a {
     color: white;
     text-decoration: none;
     display: block;
     transition: all 0.3s ease;
   }
   
   .nav-links a:hover {
     color: var(--secondary-color);
   }
   
   .content {
     flex: 1;
     padding: 20px;
     overflow-y: auto;
   }
   
   .dashboard {
     display: grid;
     grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
     gap: 20px;
   }
   
   .status-card {
     background-color: var(--card-background);
     border-radius: 5px;
     box-shadow: 0 2px 5px rgba(0, 0, 0, 0.1);
     padding: 20px;
   }
   
   .status-card h2 {
     margin-bottom: 15px;
     color: var(--primary-color);
     border-bottom: 1px solid var(--border-color);
     padding-bottom: 10px;
   }
   
   .reader-status {
     margin-bottom: 15px;
     padding-bottom: 15px;
     border-bottom: 1px solid var(--border-color);
   }
   
   .reader-status:last-child {
     margin-bottom: 0;
     padding-bottom: 0;
     border-bottom: none;
   }
   
   .tag-table {
     width: 100%;
     border-collapse: collapse;
     margin-top: 20px;
   }
   
   .tag-table th,
   .tag-table td {
     padding: 10px;
     text-align: left;
     border-bottom: 1px solid var(--border-color);
   }
   
   .tag-table th {
     background-color: var(--primary-color);
     color: white;
   }
   
   .tag-table tr:nth-child(even) {
     background-color: rgba(0, 0, 0, 0.05);
   }
   
   .controls {
     margin-bottom: 20px;
     display: flex;
     gap: 15px;
     align-items: center;
   }
   
   button {
     background-color: var(--secondary-color);
     color: white;
     border: none;
     padding: 8px 15px;
     border-radius: 4px;
     cursor: pointer;
     transition: background-color 0.3s ease;
   }
   
   button:hover {
     background-color: #2980b9;
   }
   
   button:disabled {
     background-color: #95a5a6;
     cursor: not-allowed;
   }
   
   select {
     padding: 8px;
     border-radius: 4