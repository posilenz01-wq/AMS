# Logging Tasks for RFID Edge Gateway

This document outlines the tasks required to implement logging and monitoring for the RFID Edge Gateway.

## User Story Reference

- **US-RFID-EGW-16**: As a system administrator, I want to implement rotating log files, so that I can manage disk space while maintaining historical logs.
- **US-RFID-EGW-17**: As a system administrator, I want to log significant events, so that I can track system activity and troubleshoot issues.
- **US-RFID-EGW-18**: As a system administrator, I want to monitor system performance, so that I can identify resource constraints.
- **US-RFID-EGW-19**: As a system administrator, I want to implement log levels, so that I can control the verbosity of logging.
- **US-RFID-EGW-20**: As a system administrator, I want to implement structured logging, so that I can easily parse and analyze logs.
- **US-RFID-EGW-21**: As a system administrator, I want to implement health checks, so that I can monitor the system's operational status.

## Edge Gateway Tasks

### Logging Implementation

1. Create logging configuration:
   ```python
   import logging
   import logging.handlers
   import os
   import json
   from datetime import datetime
   
   class StructuredLogFormatter(logging.Formatter):
       """
       Formatter that outputs JSON formatted logs
       """
       def __init__(self, gateway_id=None):
           self.gateway_id = gateway_id
       
       def format(self, record):
           log_record = {
               "timestamp": datetime.utcnow().isoformat(),
               "level": record.levelname,
               "logger": record.name,
               "message": record.getMessage(),
               "gateway_id": self.gateway_id
           }
           
           # Add exception info if available
           if record.exc_info:
               log_record["exception"] = {
                   "type": record.exc_info[0].__name__,
                   "message": str(record.exc_info[1]),
                   "traceback": self.formatException(record.exc_info)
               }
           
           # Add extra fields from record
           if hasattr(record, "extra_fields"):
               log_record.update(record.extra_fields)
           
           return json.dumps(log_record)
   
   class LogManager:
       def __init__(self, config):
           self.config = config
           self.loggers = {}
       
       def initialize(self):
           # Create logs directory if it doesn't exist
           logs_dir = self.config.get("logs_dir", "logs")
           os.makedirs(logs_dir, exist_ok=True)
           
           # Get log configuration
           log_file = os.path.join(logs_dir, self.config.get("log_file", "rfid-edge-gateway.log"))
           log_level = self._get_log_level(self.config.get("log_level", "INFO"))
           max_bytes = self.config.get("max_bytes", 10 * 1024 * 1024)  # 10 MB
           backup_count = self.config.get("backup_count", 5)
           gateway_id = self.config.get("gateway_id", "unknown")
           
           # Configure root logger
           root_logger = logging.getLogger()
           root_logger.setLevel(log_level)
           
           # Remove existing handlers
           for handler in root_logger.handlers[:]:
               root_logger.removeHandler(handler)
           
           # Create console handler
           console_handler = logging.StreamHandler()
           console_handler.setLevel(log_level)
           console_formatter = StructuredLogFormatter(gateway_id)
           console_handler.setFormatter(console_formatter)
           root_logger.addHandler(console_handler)
           
           # Create file handler with rotation
           file_handler = logging.handlers.RotatingFileHandler(
               log_file,
               maxBytes=max_bytes,
               backupCount=backup_count
           )
           file_handler.setLevel(log_level)
           file_formatter = StructuredLogFormatter(gateway_id)
           file_handler.setFormatter(file_formatter)
           root_logger.addHandler(file_handler)
           
           # Store logger configuration
           self.loggers["root"] = {
               "logger": root_logger,
               "handlers": [console_handler, file_handler]
           }
           
           logging.info(f"Logging initialized: level={log_level}, file={log_file}")
       
       def _get_log_level(self, level_name):
           """Convert log level name to logging level"""
           levels = {
               "DEBUG": logging.DEBUG,
               "INFO": logging.INFO,
               "WARNING": logging.WARNING,
               "ERROR": logging.ERROR,
               "CRITICAL": logging.CRITICAL
           }
           return levels.get(level_name.upper(), logging.INFO)
       
       def get_logger(self, name):
           """Get a logger with the specified name"""
           return logging.getLogger(name)
       
       def update_log_level(self, level_name):
           """Update log level for all handlers"""
           log_level = self._get_log_level(level_name)
           
           for logger_info in self.loggers.values():
               logger_info["logger"].setLevel(log_level)
               for handler in logger_info["handlers"]:
                   handler.setLevel(log_level)
           
           logging.info(f"Log level updated to {level_name}")
   ```

2. Create structured logging helper:
   ```python
   import logging
   import inspect
   import functools
   
   def log_with_context(extra_fields=None):
       """
       Decorator to add context to log messages
       """
       def decorator(func):
           @functools.wraps(func)
           def wrapper(*args, **kwargs):
               # Get logger for the module
               logger_name = func.__module__
               logger = logging.getLogger(logger_name)
               
               # Create context with function name and arguments
               context = {
                   "function": func.__name__,
                   "module": func.__module__
               }
               
               # Add extra fields if provided
               if extra_fields:
                   context.update(extra_fields)
               
               # Log function entry
               logger.debug(f"Entering {func.__name__}", extra={"extra_fields": context})
               
               try:
                   # Call the function
                   result = func(*args, **kwargs)
                   
                   # Log function exit
                   logger.debug(f"Exiting {func.__name__}", extra={"extra_fields": context})
                   
                   return result
               except Exception as e:
                   # Log exception
                   error_context = context.copy()
                   error_context["error"] = str(e)
                   error_context["error_type"] = type(e).__name__
                   
                   logger.error(
                       f"Exception in {func.__name__}: {str(e)}",
                       exc_info=True,
                       extra={"extra_fields": error_context}
                   )
                   
                   # Re-raise the exception
                   raise
           
           return wrapper
       
       # Handle case where decorator is used without arguments
       if callable(extra_fields):
           func = extra_fields
           extra_fields = {}
           return decorator(func)
       
       return decorator
   
   def get_logger(name=None):
       """
       Get a logger with the specified name or the caller's module name
       """
       if name is None:
           # Get the caller's module name
           frame = inspect.currentframe().f_back
           name = frame.f_globals["__name__"]
       
       return logging.getLogger(name)
   ```

3. Implement system monitoring:
   ```python
   import psutil
   import asyncio
   import logging
   import time
   from datetime import datetime

   class SystemMonitor:
       def __init__(self, config):
           self.config = config
           self.monitoring_task = None
           self.monitoring = False
           self.logger = logging.getLogger("system_monitor")
           self.metrics = {}
       
       async def start_monitoring(self):
           if self.monitoring:
               return
           
           self.monitoring = True
           self.monitoring_task = asyncio.create_task(self._monitoring_loop())
           self.logger.info("Started system monitoring")
       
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
           
           self.logger.info("Stopped system monitoring")
       
       async def _monitoring_loop(self):
           while self.monitoring:
               try:
                   # Collect system metrics
                   await self._collect_metrics()
                   
                   # Log metrics at INFO level every 5 minutes
                   current_minute = datetime.now().minute
                   if current_minute % 5 == 0:
                       self.logger.info(
                           "System metrics",
                           extra={"extra_fields": {"metrics": self.metrics}}
                       )
                   
                   # Check for resource warnings
                   await self._check_resource_warnings()
                   
                   # Wait for next collection
                   interval = self.config.get("monitoring_interval_seconds", 60)
                   await asyncio.sleep(interval)
               except asyncio.CancelledError:
                   break
               except Exception as e:
                   self.logger.error(f"Error in monitoring loop: {str(e)}", exc_info=True)
                   await asyncio.sleep(5)
       
       async def _collect_metrics(self):
           # Collect CPU metrics
           cpu_percent = psutil.cpu_percent(interval=1)
           cpu_count = psutil.cpu_count()
           
           # Collect memory metrics
           memory = psutil.virtual_memory()
           memory_total = memory.total
           memory_available = memory.available
           memory_used = memory.used
           memory_percent = memory.percent
           
           # Collect disk metrics
           disk = psutil.disk_usage('/')
           disk_total = disk.total
           disk_free = disk.free
           disk_used = disk.used
           disk_percent = disk.percent
           
           # Collect network metrics
           net_io = psutil.net_io_counters()
           net_bytes_sent = net_io.bytes_sent
           net_bytes_recv = net_io.bytes_recv
           
           # Store metrics
           self.metrics = {
               "timestamp": datetime.now().isoformat(),
               "cpu": {
                   "percent": cpu_percent,
                   "count": cpu_count
               },
               "memory": {
                   "total": memory_total,
                   "available": memory_available,
                   "used": memory_used,
                   "percent": memory_percent
               },
               "disk": {
                   "total": disk_total,
                   "free": disk_free,
                   "used": disk_used,
                   "percent": disk_percent
               },
               "network": {
                   "bytes_sent": net_bytes_sent,
                   "bytes_recv": net_bytes_recv
               }
           }
       
       async def _check_resource_warnings(self):
           # Check CPU usage
           cpu_warning_threshold = self.config.get("cpu_warning_threshold", 80)
           if self.metrics.get("cpu", {}).get("percent", 0) > cpu_warning_threshold:
               self.logger.warning(
                   f"High CPU usage: {self.metrics['cpu']['percent']}%",
                   extra={"extra_fields": {"metrics": self.metrics["cpu"]}}
               )
           
           # Check memory usage
           memory_warning_threshold = self.config.get("memory_warning_threshold", 80)
           if self.metrics.get("memory", {}).get("percent", 0) > memory_warning_threshold:
               self.logger.warning(
                   f"High memory usage: {self.metrics['memory']['percent']}%",
                   extra={"extra_fields": {"metrics": self.metrics["memory"]}}
               )
           
           # Check disk usage
           disk_warning_threshold = self.config.get("disk_warning_threshold", 80)
           if self.metrics.get("disk", {}).get("percent", 0) > disk_warning_threshold:
               self.logger.warning(
                   f"High disk usage: {self.metrics['disk']['percent']}%",
                   extra={"extra_fields": {"metrics": self.metrics["disk"]}}
               )
       
       def get_metrics(self):
           """Get the latest system metrics"""
           return self.metrics
   ```

4. Implement health check service:
   ```python
   import asyncio
   import logging
   import time
   from datetime import datetime, timedelta

   class HealthCheckService:
       def __init__(self, components):
           self.components = components
           self.health_check_task = None
           self.running = False
           self.logger = logging.getLogger("health_check")
           self.last_check = None
           self.health_status = {}
       
       async def start(self):
           if self.running:
               return
           
           self.running = True
           self.health_check_task = asyncio.create_task(self._health_check_loop())
           self.logger.info("Started health check service")
       
       async def stop(self):
           if not self.running:
               return
           
           self.running = False
           if self.health_check_task:
               self.health_check_task.cancel()
               try:
                   await self.health_check_task
               except asyncio.CancelledError:
                   pass
           
           self.logger.info("Stopped health check service")
       
       async def _health_check_loop(self):
           while self.running:
               try:
                   # Perform health checks
                   await self._check_health()
                   
                   # Wait for next check
                   await asyncio.sleep(60)  # Check every minute
               except asyncio.CancelledError:
                   break
               except Exception as e:
                   self.logger.error(f"Error in health check loop: {str(e)}", exc_info=True)
                   await asyncio.sleep(5)
       
       async def _check_health(self):
           self.last_check = datetime.now()
           overall_status = "healthy"
           
           # Check each component
           for name, component in self.components.items():
               try:
                   # Check if component has a health check method
                   if hasattr(component, "check_health") and callable(component.check_health):
                       status = await component.check_health()
                   elif hasattr(component, "get_status") and callable(component.get_status):
                       status_info = component.get_status()
                       status = "healthy" if status_info.get("connected", False) else "unhealthy"
                   else:
                       # Skip components without health check
                       continue
                   
                   self.health_status[name] = {
                       "status": status,
                       "timestamp": self.last_check.isoformat()
                   }
                   
                   # Update overall status
                   if status != "healthy" and overall_status == "healthy":
                       overall_status = "degraded"
               except Exception as e:
                   self.logger.error(f"Error checking health of {name}: {str(e)}", exc_info=True)
                   self.health_status[name] = {
                       "status": "error",
                       "error": str(e),
                       "timestamp": self.last_check.isoformat()
                   }
                   overall_status = "degraded"
           
           # Log health status
           self.logger.info(
               f"Health check: {overall_status}",
               extra={"extra_fields": {"health": self.health_status}}
           )
       
       def get_health(self):
           """Get the latest health status"""
           overall_status = "healthy"
           
           # Determine overall status
           for component_status in self.health_status.values():
               if component_status.get("status") != "healthy":
                   overall_status = "degraded"
                   break
           
           return {
               "status": overall_status,
               "last_check": self.last_check.isoformat() if self.last_check else None,
               "components": self.health_status
           }
   ```

### Web Interface

1. Implement log level configuration endpoint:
   ```python
   @app.get("/api/logs/level")
   async def get_log_level(request: Request):
       try:
           log_level = app.state.config_manager.get_config('general_config').get('log_level', 'INFO')
           return {"level": log_level}
       except Exception as e:
           logger.error(f"Error getting log level: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   
   @app.put("/api/logs/level")
   async def update_log_level(request: Request, data: dict):
       try:
           # Validate log level
           if "level" not in data:
               raise HTTPException(status_code=400, detail="Missing log level")
           
           log_level = data["level"].upper()
           valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
           
           if log_level not in valid_levels:
               raise HTTPException(status_code=400, detail=f"Invalid log level: {log_level}")
           
           # Update log level
           app.state.log_manager.update_log_level(log_level)
           
           # Update config
           config = app.state.config_manager.get_config('general_config')
           config['log_level'] = log_level
           await app.state.config_manager.update_config('general_config', config)
           
           return {"level": log_level}
       except HTTPException:
           raise
       except Exception as e:
           logger.error(f"Error updating log level: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   ```

2. Implement health check endpoint:
   ```python
   @app.get("/api/health")
   async def get_health(request: Request):
       try:
           health = app.state.health_check_service.get_health()
           return health
       except Exception as e:
           logger.error(f"Error getting health: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   ```

3. Implement system metrics endpoint:
   ```python
   @app.get("/api/metrics")
   async def get_metrics(request: Request):
       try:
           metrics = app.state.system_monitor.get_metrics()
           return metrics
       except Exception as e:
           logger.error(f"Error getting metrics: {str(e)}")
           raise HTTPException(status_code=500, detail=str(e))
   ```

4. Implement log viewer component:
   ```javascript
   // src/components/LogViewer.js
   import React, { useState, useEffect, useRef } from 'react';
   import { fetchLogs, updateLogLevel } from '../services/api';
   
   const LogViewer = () => {
     const [logs, setLogs] = useState([]);
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState(null);
     const [logLevel, setLogLevel] = useState('INFO');
     const [autoRefresh, setAutoRefresh] = useState(true);
     const [refreshInterval, setRefreshInterval] = useState(5000);
     const logEndRef = useRef(null);
     
     useEffect(() => {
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
     
     const fetchData = async () => {
       try {
         const data = await fetchLogs();
         setLogs(data.logs);
         setError(null);
       } catch (err) {
         setError(err.message);
         console.error(err);
       } finally {
         setLoading(false);
       }
     };
     
     useEffect(() => {
       // Scroll to bottom when logs change
       if (logEndRef.current) {
         logEndRef.current.scrollIntoView({ behavior: 'smooth' });
       }
     }, [logs]);
     
     const handleLogLevelChange = async (e) => {
       const newLevel = e.target.value;
       setLogLevel(newLevel);
       
       try {
         await updateLogLevel(newLevel);
       } catch (err) {
         setError(err.message);
         console.error(err);
       }
     };
     
     const handleAutoRefreshChange = (e) => {
       setAutoRefresh(e.target.checked);
     };
     
     const handleRefreshIntervalChange = (e) => {
       setRefreshInterval(parseInt(e.target.value, 10));
     };
     
     if (loading && logs.length === 0) {
       return <div>Loading...</div>;
     }
     
     return (
       <div className="log-viewer">
         <h1>Log Viewer</h1>
         
         <div className="controls">
           <button onClick={fetchData} disabled={loading}>
             Refresh
           </button>
           
           <label>
             Log Level:
             <select value={logLevel} onChange={handleLogLevelChange}>
               <option value="DEBUG">DEBUG</option>
               <option value="INFO">INFO</option>
               <option value="WARNING">WARNING</option>
               <option value="ERROR">ERROR</option>
               <option value="CRITICAL">CRITICAL</option>
             </select>
           </label>
           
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
         
         <div className="log-container">
           <pre>
             {logs.map((log, index) => (
               <div key={index} className={`log-line log-${getLogLevel(log)}`}>
                 {log}
               </div>
             ))}
             <div ref={logEndRef} />
           </pre>
         </div>
       </div>
     );
   };
   
   // Helper function to extract log level from log line
   const getLogLevel = (logLine) => {
     if (logLine.includes('DEBUG')) return 'debug';
     if (logLine.includes('INFO')) return 'info';
     if (logLine.includes('WARNING')) return 'warning';
     if (logLine.includes('ERROR')) return 'error';
     if (logLine.includes('CRITICAL')) return 'critical';
     return 'info';
   };
   
   export default LogViewer;
   ```

5. Implement system metrics component:
   ```javascript
   // src/components/SystemMetrics.js
   import React, { useState, useEffect } from 'react';
   import { fetchMetrics } from '../services/api';
   
   const SystemMetrics = () => {
     const [metrics, setMetrics] = useState(null);
     const [loading, setLoading] = useState(true);
     const [error, setError] = useState(null);
     const [autoRefresh, setAutoRefresh] = useState(true);
     const [refreshInterval, setRefreshInterval] = useState(5000);
     
     useEffect(() => {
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
     
     const fetchData = async () => {
       try {
         const data = await fetchMetrics();
         setMetrics(data);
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
     
     if (loading && !metrics) {
       return <div>Loading...</div>;
     }
     
     if (error && !metrics) {
       return <div>Error: {error}</div>;
     }
     
     return (
       <div className="system-metrics">
         <h1>System Metrics</h1>
         
         <div className="controls">
           <button onClick={fetchData} disabled={loading}>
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
         
         {metrics && (
           <div className="metrics-container">
             <div className="metric-card">
               <h2>CPU</h2>
               <div className="metric-value">
                 <div className="progress-bar">
                   <div
                     className="progress-bar-fill"
                     style={{ width: `${metrics.cpu.percent}%` }}
                   />
                 </div>
                 <div className="progress-value">{metrics.cpu.percent}%</div>
               </div>
               <div className="metric-detail">
                 CPU Count: {metrics.cpu.count}
               </div>
             </div>
             
             <div className="metric-card">
               <h2>Memory</h2>
               <div className="metric-value">
                 <div className="progress-bar">
                   <div
                     className="progress-bar-fill"
                     style={{ width: `${metrics.memory.percent}%` }}
                   />
                 </div>
                 <div className="progress-value">{metrics.memory.percent}%</div>
               </div>
               <div className="metric-detail">
                 Total: {formatBytes(metrics.memory.total)}<br />
                 Used: {formatBytes(metrics.memory.used)}<br />
                 Available: {formatBytes(metrics.memory.available)}
               </div>
             </div>
             
             <div className="metric-card">
               <h2>Disk</h2>
               <div className="metric-value">
                 <div className="progress-bar">
                   <div
                     className="progress-bar-fill"
                     style={{ width: `${metrics.disk.percent}%` }}
                   />
                 </div>
                 <div className="progress-value">{metrics.disk.percent}%</div>
               </div>
               <div className="metric-detail">
                 Total: {formatBytes(metrics.disk.total)}<br />
                 Used: {formatBytes(metrics.disk.used)}<br />
                 Free: {formatBytes(metrics.disk.free)}
               </div>
             </div>
             
             <div className="metric-card">
               <h2>Network</h2>
               <div className="metric-detail">
                 Sent: {formatBytes(metrics.network.bytes_sent)}<br />
                 Received: {formatBytes(metrics.network.bytes_recv)}
               </div>
             </div>
           </div>
         )}
       </div>
     );
   };
   
   // Helper function to format bytes
   const formatBytes = (bytes, decimals = 2) => {
     if (bytes === 0) return '0 Bytes';
     
     const k = 1024;
     const dm = decimals < 0 ? 0 : decimals;
     const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB', 'PB', 'EB', 'ZB', 'YB'];
     
     const i = Math.floor(Math.log(bytes) / Math.log(k));
     
     return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
   };
   
   export default SystemMetrics;
   ```

## Dependencies & Assumptions

### Prerequisites

- Python logging module
- psutil for system metrics
- FastAPI for the edge gateway web interface
- React for the web interface frontend
- Asyncio for asynchronous operations

### Cross-team Needs

- DevOps team must ensure proper log rotation and archiving
- DevOps team must set up monitoring alerts based on log events
- Security team must review logging to ensure sensitive data is not exposed

## Implementation Approach

1. First, implement the logging configuration and structured logging
2. Implement the system monitoring service
3. Implement the health check service
4. Implement the web interface for log viewing and system metrics
5. Test the logging and monitoring in various scenarios
6. Document the logging and monitoring process for system administrators

## Technical Notes

### Log Levels

The following log levels are supported:

- **DEBUG**: Detailed information, typically of interest only when diagnosing problems
- **INFO**: Confirmation that things are working as expected
- **WARNING**: An indication that something unexpected happened, or may happen in the near future
- **ERROR**: Due to a more serious problem, the software has not been able to perform some function
- **CRITICAL**: A serious error, indicating that the program itself may be unable to continue running

### Structured Logging

Structured logging outputs logs in JSON format, which makes it easier to parse and analyze logs. Each log entry includes:

- **timestamp**: ISO 8601 formatted timestamp
- **level**: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- **logger**: Logger name
- **message**: Log message
- **gateway_id**: Gateway ID
- **exception**: Exception information (if applicable)
- **extra_fields**: Additional context information

### Log Rotation

Log rotation is configured to:

- Create a new log file when the current file reaches a specified size (default: 10 MB)
- Keep a specified number of backup files (default: 5)
- Compress backup files to save disk space

### Health Checks

Health checks are performed on the following components:

- **Reader Manager**: Checks if readers are connected and functioning
- **MQTT Client**: Checks if the MQTT client is connected to the broker
- **Auth Client**: Checks if the authentication token is valid
- **System Resources**: Checks if CPU, memory, and disk usage are within acceptable limits

### System Metrics

The following system metrics are collected:

- **CPU**: CPU usage percentage and CPU count
- **Memory**: Total, available, and used memory, and memory usage percentage
- **Disk**: Total, free, and used disk space, and disk usage percentage
- **Network