# Service Mode Tasks for RFID Edge Gateway

This document outlines the tasks required to implement service mode for the RFID Edge Gateway.

## User Story Reference

- **US-RFID-EGW-19**: As a system administrator, I want to install the edge gateway as a Windows service, so that it starts automatically and runs in the background.
- **US-RFID-EGW-20**: As a system administrator, I want to install the edge gateway as a Linux service, so that it starts automatically and runs in the background.
- **US-RFID-EGW-21**: As a system administrator, I want to implement graceful shutdown, so that data is not lost when the service is stopped.
- **US-RFID-EGW-22**: As a system administrator, I want to configure service parameters, so that I can customize the service behavior.
- **US-RFID-EGW-23**: As a system administrator, I want to monitor service health, so that I can ensure the service is running correctly.
- **US-RFID-EGW-24**: As a system administrator, I want to support multi-instance deployment, so that I can run multiple gateways on the same machine.

## Edge Gateway Tasks

### Windows Service Implementation

1. Create Windows service wrapper:
   ```python
   # windows_service.py
   import os
   import sys
   import time
   import logging
   import servicemanager
   import win32event
   import win32service
   import win32serviceutil
   
   # Add parent directory to path
   sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
   
   from rfid_edge_gateway.app import create_app, run_app, stop_app
   
   class RFIDEdgeGatewayService(win32serviceutil.ServiceFramework):
       _svc_name_ = "RFIDEdgeGateway"
       _svc_display_name_ = "RFID Edge Gateway"
       _svc_description_ = "RFID Edge Gateway for Morx CR20 UHF RFID readers"
       
       def __init__(self, args):
           win32serviceutil.ServiceFramework.__init__(self, args)
           self.stop_event = win32event.CreateEvent(None, 0, 0, None)
           self.app = None
           
           # Configure logging
           logging.basicConfig(
               filename=os.path.join(os.path.dirname(__file__), '..', 'logs', 'service.log'),
               level=logging.INFO,
               format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
           )
           self.logger = logging.getLogger("rfid-edge-gateway-service")
       
       def SvcStop(self):
           self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
           win32event.SetEvent(self.stop_event)
           
           # Stop the application
           if self.app:
               self.logger.info("Stopping RFID Edge Gateway application")
               stop_app(self.app)
           
           self.logger.info("RFID Edge Gateway service stopped")
       
       def SvcDoRun(self):
           self.ReportServiceStatus(win32service.SERVICE_RUNNING)
           self.logger.info("RFID Edge Gateway service started")
           
           # Create and run the application
           try:
               self.app = create_app()
               run_app(self.app)
               
               # Wait for stop event
               win32event.WaitForSingleObject(self.stop_event, win32event.INFINITE)
           except Exception as e:
               self.logger.error(f"Error running RFID Edge Gateway application: {str(e)}", exc_info=True)
               self.ReportServiceStatus(win32service.SERVICE_STOPPED)
   
   if __name__ == '__main__':
       if len(sys.argv) == 1:
           servicemanager.Initialize()
           servicemanager.PrepareToHostSingle(RFIDEdgeGatewayService)
           servicemanager.StartServiceCtrlDispatcher()
       else:
           win32serviceutil.HandleCommandLine(RFIDEdgeGatewayService)
   ```

2. Create Windows service installation script:
   ```python
   # install_windows_service.py
   import os
   import sys
   import argparse
   import logging
   
   # Add parent directory to path
   sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
   
   from windows_service import RFIDEdgeGatewayService
   import win32serviceutil
   
   def install_service(service_name=None, display_name=None, description=None):
       """Install the Windows service"""
       try:
           if service_name:
               RFIDEdgeGatewayService._svc_name_ = service_name
           
           if display_name:
               RFIDEdgeGatewayService._svc_display_name_ = display_name
           
           if description:
               RFIDEdgeGatewayService._svc_description_ = description
           
           # Install the service
           win32serviceutil.InstallService(
               pythonClassString=f"{RFIDEdgeGatewayService.__module__}.{RFIDEdgeGatewayService.__name__}",
               serviceName=RFIDEdgeGatewayService._svc_name_,
               displayName=RFIDEdgeGatewayService._svc_display_name_,
               description=RFIDEdgeGatewayService._svc_description_,
               startType=win32serviceutil.SERVICE_AUTO_START
           )
           
           print(f"Service '{RFIDEdgeGatewayService._svc_name_}' installed successfully")
           return True
       except Exception as e:
           print(f"Error installing service: {str(e)}")
           return False
   
   def uninstall_service(service_name=None):
       """Uninstall the Windows service"""
       try:
           if service_name:
               RFIDEdgeGatewayService._svc_name_ = service_name
           
           # Uninstall the service
           win32serviceutil.RemoveService(RFIDEdgeGatewayService._svc_name_)
           
           print(f"Service '{RFIDEdgeGatewayService._svc_name_}' uninstalled successfully")
           return True
       except Exception as e:
           print(f"Error uninstalling service: {str(e)}")
           return False
   
   def start_service(service_name=None):
       """Start the Windows service"""
       try:
           if service_name:
               RFIDEdgeGatewayService._svc_name_ = service_name
           
           # Start the service
           win32serviceutil.StartService(RFIDEdgeGatewayService._svc_name_)
           
           print(f"Service '{RFIDEdgeGatewayService._svc_name_}' started successfully")
           return True
       except Exception as e:
           print(f"Error starting service: {str(e)}")
           return False
   
   def stop_service(service_name=None):
       """Stop the Windows service"""
       try:
           if service_name:
               RFIDEdgeGatewayService._svc_name_ = service_name
           
           # Stop the service
           win32serviceutil.StopService(RFIDEdgeGatewayService._svc_name_)
           
           print(f"Service '{RFIDEdgeGatewayService._svc_name_}' stopped successfully")
           return True
       except Exception as e:
           print(f"Error stopping service: {str(e)}")
           return False
   
   if __name__ == "__main__":
       parser = argparse.ArgumentParser(description="RFID Edge Gateway Windows Service Installer")
       parser.add_argument("action", choices=["install", "uninstall", "start", "stop"], help="Action to perform")
       parser.add_argument("--name", help="Service name (for multi-instance deployment)")
       parser.add_argument("--display-name", help="Service display name")
       parser.add_argument("--description", help="Service description")
       args = parser.parse_args()
       
       if args.action == "install":
           install_service(args.name, args.display_name, args.description)
       elif args.action == "uninstall":
           uninstall_service(args.name)
       elif args.action == "start":
           start_service(args.name)
       elif args.action == "stop":
           stop_service(args.name)
   ```

### Linux Service Implementation

1. Create systemd service unit file template:
   ```ini
   # rfid-edge-gateway.service.template
   [Unit]
   Description=RFID Edge Gateway
   After=network.target
   
   [Service]
   Type=simple
   User=__USER__
   WorkingDirectory=__INSTALL_DIR__
   ExecStart=__PYTHON_PATH__ __INSTALL_DIR__/rfid_edge_gateway/app.py --config-dir=__CONFIG_DIR__
   Restart=on-failure
   RestartSec=5
   StandardOutput=syslog
   StandardError=syslog
   SyslogIdentifier=rfid-edge-gateway
   
   [Install]
   WantedBy=multi-user.target
   ```

2. Create Linux service installation script:
   ```python
   # install_linux_service.py
   import os
   import sys
   import argparse
   import subprocess
   import getpass
   import shutil
   
   def install_service(service_name=None, user=None, python_path=None, install_dir=None, config_dir=None):
       """Install the Linux systemd service"""
       try:
           # Set default values
           if not service_name:
               service_name = "rfid-edge-gateway"
           
           if not user:
               user = getpass.getuser()
           
           if not python_path:
               python_path = sys.executable
           
           if not install_dir:
               install_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
           
           if not config_dir:
               config_dir = os.path.join(install_dir, "config")
           
           # Read service template
           template_path = os.path.join(os.path.dirname(__file__), "rfid-edge-gateway.service.template")
           with open(template_path, "r") as f:
               service_template = f.read()
           
           # Replace placeholders
           service_content = service_template \
               .replace("__USER__", user) \
               .replace("__INSTALL_DIR__", install_dir) \
               .replace("__PYTHON_PATH__", python_path) \
               .replace("__CONFIG_DIR__", config_dir)
           
           # Write service file
           service_file = f"{service_name}.service"
           service_path = os.path.join("/tmp", service_file)
           with open(service_path, "w") as f:
               f.write(service_content)
           
           # Copy service file to systemd directory
           subprocess.run(["sudo", "cp", service_path, f"/etc/systemd/system/{service_file}"], check=True)
           
           # Reload systemd
           subprocess.run(["sudo", "systemctl", "daemon-reload"], check=True)
           
           # Enable service
           subprocess.run(["sudo", "systemctl", "enable", service_file], check=True)
           
           print(f"Service '{service_name}' installed successfully")
           return True
       except Exception as e:
           print(f"Error installing service: {str(e)}")
           return False
   
   def uninstall_service(service_name=None):
       """Uninstall the Linux systemd service"""
       try:
           if not service_name:
               service_name = "rfid-edge-gateway"
           
           service_file = f"{service_name}.service"
           
           # Stop service if running
           try:
               subprocess.run(["sudo", "systemctl", "stop", service_file], check=True)
           except:
               pass
           
           # Disable service
           try:
               subprocess.run(["sudo", "systemctl", "disable", service_file], check=True)
           except:
               pass
           
           # Remove service file
           try:
               subprocess.run(["sudo", "rm", f"/etc/systemd/system/{service_file}"], check=True)
           except:
               pass
           
           # Reload systemd
           subprocess.run(["sudo", "systemctl", "daemon-reload"], check=True)
           
           print(f"Service '{service_name}' uninstalled successfully")
           return True
       except Exception as e:
           print(f"Error uninstalling service: {str(e)}")
           return False
   
   def start_service(service_name=None):
       """Start the Linux systemd service"""
       try:
           if not service_name:
               service_name = "rfid-edge-gateway"
           
           service_file = f"{service_name}.service"
           
           # Start service
           subprocess.run(["sudo", "systemctl", "start", service_file], check=True)
           
           print(f"Service '{service_name}' started successfully")
           return True
       except Exception as e:
           print(f"Error starting service: {str(e)}")
           return False
   
   def stop_service(service_name=None):
       """Stop the Linux systemd service"""
       try:
           if not service_name:
               service_name = "rfid-edge-gateway"
           
           service_file = f"{service_name}.service"
           
           # Stop service
           subprocess.run(["sudo", "systemctl", "stop", service_file], check=True)
           
           print(f"Service '{service_name}' stopped successfully")
           return True
       except Exception as e:
           print(f"Error stopping service: {str(e)}")
           return False
   
   if __name__ == "__main__":
       parser = argparse.ArgumentParser(description="RFID Edge Gateway Linux Service Installer")
       parser.add_argument("action", choices=["install", "uninstall", "start", "stop"], help="Action to perform")
       parser.add_argument("--name", help="Service name (for multi-instance deployment)")
       parser.add_argument("--user", help="User to run the service as")
       parser.add_argument("--python-path", help="Path to Python executable")
       parser.add_argument("--install-dir", help="Installation directory")
       parser.add_argument("--config-dir", help="Configuration directory")
       args = parser.parse_args()
       
       if args.action == "install":
           install_service(args.name, args.user, args.python_path, args.install_dir, args.config_dir)
       elif args.action == "uninstall":
           uninstall_service(args.name)
       elif args.action == "start":
           start_service(args.name)
       elif args.action == "stop":
           stop_service(args.name)
   ```

### Graceful Shutdown Implementation

1. Modify application entry point to handle graceful shutdown:
   ```python
   # app.py
   import os
   import sys
   import signal
   import asyncio
   import logging
   import argparse
   from fastapi import FastAPI
   import uvicorn
   
   # Configure logging
   logging.basicConfig(
       level=logging.INFO,
       format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
   )
   logger = logging.getLogger("rfid-edge-gateway")
   
   def create_app():
       """Create and configure the FastAPI application"""
       from rfid_edge_gateway.api import create_api_app
       from rfid_edge_gateway.config import ConfigManager
       
       # Create FastAPI app
       app = create_api_app()
       
       return app
   
   def run_app(app, host="0.0.0.0", port=8000):
       """Run the FastAPI application"""
       # Set up signal handlers for graceful shutdown
       loop = asyncio.get_event_loop()
       signals = (signal.SIGHUP, signal.SIGTERM, signal.SIGINT)
       for s in signals:
           loop.add_signal_handler(
               s, lambda s=s: asyncio.create_task(shutdown(s, app, loop))
           )
       
       # Start the application
       config = uvicorn.Config(app, host=host, port=port, loop=loop)
       server = uvicorn.Server(config)
       loop.run_until_complete(server.serve())
   
   async def shutdown(signal, app, loop):
       """Gracefully shut down the application"""
       logger.info(f"Received exit signal {signal.name}...")
       
       # Stop components
       if hasattr(app.state, "reader_monitor"):
           await app.state.reader_monitor.stop_monitoring()
       
       if hasattr(app.state, "reader_manager"):
           await app.state.reader_manager.stop_polling()
       
       if hasattr(app.state, "batch_manager"):
           await app.state.batch_manager.stop_batching()
       
       if hasattr(app.state, "mqtt_client"):
           await app.state.mqtt_client.stop_publishing()
           await app.state.mqtt_client.disconnect()
       
       if hasattr(app.state, "health_check_service"):
           await app.state.health_check_service.stop()
       
       if hasattr(app.state, "system_monitor"):
           await app.state.system_monitor.stop_monitoring()
       
       logger.info("Shutdown complete")
       
       # Stop the event loop
       loop.stop()
   
   def stop_app(app):
       """Stop the application"""
       # This is called from the service wrapper
       loop = asyncio.get_event_loop()
       loop.create_task(shutdown(signal.SIGTERM, app, loop))
   
   if __name__ == "__main__":
       parser = argparse.ArgumentParser(description="RFID Edge Gateway")
       parser.add_argument("--host", type=str, default="0.0.0.0", help="Host to bind to")
       parser.add_argument("--port", type=int, default=8000, help="Port to bind to")
       parser.add_argument("--config-dir", type=str, default="config", help="Configuration directory")
       args = parser.parse_args()
       
       # Set config directory
       os.environ["RFID_EDGE_GATEWAY_CONFIG_DIR"] = args.config_dir
       
       # Create and run the application
       app = create_app()
       run_app(app, args.host, args.port)
   ```

### Multi-Instance Support

1. Create instance configuration manager:
   ```python
   # instance_manager.py
   import os
   import json
   import logging
   
   logger = logging.getLogger("instance-manager")
   
   class InstanceManager:
       def __init__(self, base_dir):
           self.base_dir = base_dir
           self.instances_file = os.path.join(base_dir, "instances.json")
           self.instances = {}
           self.load_instances()
       
       def load_instances(self):
           """Load instances from file"""
           try:
               if os.path.exists(self.instances_file):
                   with open(self.instances_file, "r") as f:
                       self.instances = json.load(f)
           except Exception as e:
               logger.error(f"Error loading instances: {str(e)}")
       
       def save_instances(self):
           """Save instances to file"""
           try:
               with open(self.instances_file, "w") as f:
                   json.dump(self.instances, f, indent=2)
           except Exception as e:
               logger.error(f"Error saving instances: {str(e)}")
       
       def get_instance(self, instance_id):
           """Get instance configuration"""
           return self.instances.get(instance_id)
       
       def get_instances(self):
           """Get all instances"""
           return self.instances
       
       def create_instance(self, instance_id, config):
           """Create a new instance"""
           if instance_id in self.instances:
               raise ValueError(f"Instance '{instance_id}' already exists")
           
           # Create instance directory
           instance_dir = os.path.join(self.base_dir, instance_id)
           os.makedirs(instance_dir, exist_ok=True)
           
           # Create config directory
           config_dir = os.path.join(instance_dir, "config")
           os.makedirs(config_dir, exist_ok=True)
           
           # Create logs directory
           logs_dir = os.path.join(instance_dir, "logs")
           os.makedirs(logs_dir, exist_ok=True)
           
           # Save instance configuration
           self.instances[instance_id] = {
               "id": instance_id,
               "name": config.get("name", instance_id),
               "description": config.get("description", ""),
               "host": config.get("host", "0.0.0.0"),
               "port": config.get("port", 8000),
               "config_dir": config_dir,
               "logs_dir": logs_dir,
               "service_name": f"rfid-edge-gateway-{instance_id}"
           }
           
           self.save_instances()
           
           return self.instances[instance_id]
       
       def update_instance(self, instance_id, config):
           """Update an existing instance"""
           if instance_id not in self.instances:
               raise ValueError(f"Instance '{instance_id}' does not exist")
           
           # Update instance configuration
           instance = self.instances[instance_id]
           instance["name"] = config.get("name", instance["name"])
           instance["description"] = config.get("description", instance["description"])
           instance["host"] = config.get("host", instance["host"])
           instance["port"] = config.get("port", instance["port"])
           
           self.save_instances()
           
           return instance
       
       def delete_instance(self, instance_id):
           """Delete an instance"""
           if instance_id not in self.instances:
               raise ValueError(f"Instance '{instance_id}' does not exist")
           
           # Remove instance from configuration
           del self.instances[instance_id]
           
           self.save_instances()
           
           return True
   ```

2. Create multi-instance management script:
   ```python
   # manage_instances.py
   import os
   import sys
   import argparse
   import platform
   
   from instance_manager import InstanceManager
   
   def create_instance(instance_manager, instance_id, name, description, host, port):
       """Create a new instance"""
       try:
           config = {
               "name": name,
               "description": description,
               "host": host,
               "port": port
           }
           
           instance = instance_manager.create_instance(instance_id, config)
           
           print(f"Instance '{instance_id}' created successfully")
           return instance
       except Exception as e:
           print(f"Error creating instance: {str(e)}")
           return None
   
   def install_service(instance_manager, instance_id):
       """Install service for an instance"""
       try:
           instance = instance_manager.get_instance(instance_id)
           if not instance:
               print(f"Instance '{instance_id}' does not exist")
               return False
           
           # Determine platform
           system = platform.system()
           
           if system == "Windows":
               # Install Windows service
               from install_windows_service import install_service as install_windows_service
               
               service_name = instance["service_name"]
               display_name = f"RFID Edge Gateway - {instance['name']}"
               description = instance["description"] or "RFID Edge Gateway for Morx CR20 UHF RFID readers"
               
               return install_windows_service(service_name, display_name, description)
           elif system == "Linux":
               # Install Linux service
               from install_linux_service import install_service as install_linux_service
               
               service_name = instance["service_name"]
               install_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
               config_dir = instance["config_dir"]
               
               return install_linux_service(service_name, None, None, install_dir, config_dir)
           else:
               print(f"Unsupported platform: {system}")
               return False
       except Exception as e:
           print(f"Error installing service: {str(e)}")
           return False
   
   def uninstall_service(instance_manager, instance_id):
       """Uninstall service for an instance"""
       try:
           instance = instance_manager.get_instance(instance_id)
           if not instance:
               print(f"Instance '{instance_id}' does not exist")
               return False
           
           # Determine platform
           system = platform.system()
           
           if system == "Windows":
               # Uninstall Windows service
               from install_windows_service import uninstall_service as uninstall_windows_service
               
               service_name = instance["service_name"]
               
               return uninstall_windows_service(service_name)
           elif system == "Linux":
               # Uninstall Linux service
               from install_linux_service import uninstall_service as uninstall_linux_service
               
               service_name = instance["service_name"]
               
               return uninstall_linux_service(service_name)
           else:
               print(f"Unsupported platform: {system}")
               return False
       except Exception as e:
           print(f"Error uninstalling service: {str(e)}")
           return False
   
   def start_service(instance_manager, instance_id):
       """Start service for an instance"""
       try:
           instance = instance_manager.get_instance(instance_id)
           if not instance:
               print(f"Instance '{instance_id}' does not exist")
               return False
           
           # Determine platform
           system = platform.system()
           
           if system == "Windows":
               # Start Windows service
               from install_windows_service import start_service as start_windows_service
               
               service_name = instance["service_name"]
               
               return start_windows_service(service_name)
           elif system == "Linux":
               # Start Linux service
               from install_linux_service import start_service as start_linux_service
               
               service_name = instance["service_name"]
               
               return start_linux_service(service_name)
           else:
               print(f"Unsupported platform: {system}")
               return False
       except Exception as e:
           print(f"Error starting service: {str(e)}")
           return False
   
   def stop_service(instance_manager, instance_id):
       """Stop service for an instance"""
       try:
           instance = instance_manager.get_instance(instance_id)
           if not instance:
               print(f"Instance '{instance_id}' does not exist")
               return False
           
           # Determine platform
           system = platform.system()
           
           if system == "Windows":
               # Stop Windows service
               from install_windows_service import stop_service as stop_windows_service
               
               service_name = instance["service_name"]
               
               return stop_windows_service(service_name)
           elif system == "Linux":
               # Stop Linux service
               from install_linux_service import stop_service as stop_linux_service
               
               service_name = instance["service_name"]
               
               return stop_linux_service(service_name)
           else:
               print(f"Unsupported platform: {system}")
               return False
       except Exception as e:
           print(f"Error stopping service: {str(e)}")
           return False
   
   if __name__ == "__main__":
       parser = argparse.ArgumentParser(description="RFID Edge Gateway Instance Manager")
       parser.add_argument("--base-dir", default=os.path.abspath(os.path.join(os.path.dirname(__file__), '..')), help="Base directory for instances")
       
       subparsers = parser.add_subparsers(dest="command", help="Command to execute")
       
       # List instances
       list_parser = subparsers.add_parser("list", help="List instances")
       
       # Create instance
       create_parser = subparsers.add_parser("create", help="Create a new instance")
       create_parser.add_argument("id", help="Instance ID")
       create_parser.add_argument("--name", help="Instance name")
       create_parser.add_argument("--description", help="Instance description")
       create_parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
       create_parser.add_argument("--port", type=int, default=8000, help="Port to bind to")
       
       # Delete instance
       delete_parser = subparsers.add_parser("delete", help="Delete an instance")
       delete_parser.add_argument("id", help="Instance ID")
       
       # Install service
       install_parser = subparsers.add_parser("install", help="Install service for an instance")
       install_parser.add_argument("id", help="Instance ID")
       
       # Uninstall service
       uninstall_parser = subparsers.add_parser("uninstall", help="Uninstall service for an instance")
       uninstall_parser.add_argument("id", help="Instance ID")
       
       # Start service
       start_parser = subparsers.add_parser("start", help="Start service for an instance")
       start_parser.add_argument("id", help="Instance ID")
       
       # Stop service
       stop_parser = subparsers.add_parser("stop", help="Stop service for an instance")
       stop_parser.add_argument("id", help="Instance ID")
       
       args = parser.parse_args()
       
       # Create instance manager
       instance_manager = InstanceManager(args.base_dir)
       
       if args.command == "list":
           # List instances
           instances = instance_manager.get_instances()
           if instances:
               print("Instances:")
               for instance_id, instance in instances.items():
                   print(f"  {instance_id}: {instance['name']} (port {instance['port']})")
           else:
               print("No instances found")
       elif args.command == "create":
           # Create instance
           create_instance(instance_manager, args.id, args.name or args.id, args.description, args.host, args.port)
       elif args.command == "delete":
           # Delete instance
           try:
               instance_manager.delete_instance(args.id)
               print(f"Instance '{args.id}' deleted successfully")
           except Exception as e:
               print(f"Error deleting instance: {str(e)}")
       elif args.command == "install":
           # Install service
           install_service(instance_manager, args.id)
       elif args.command == "uninstall":
           # Uninstall service
           uninstall_service(instance_manager, args.id)
       elif args.command == "start":
           # Start service
           start_service(instance_manager, args.id)
       elif args.command == "stop":
           # Stop service
           stop_service(instance_manager, args.id)
       else:
           parser.print_help()
   ```

## Dependencies & Assumptions

### Prerequisites

- Python 3.7 or higher
- For Windows service: pywin32
- For Linux service: systemd
- FastAPI for the edge gateway