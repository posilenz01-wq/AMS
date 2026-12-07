# RFID Edge Gateway Features

This document outlines the features for the standalone edge gateway for Morx CR20 UHF RFID readers. The edge gateway serves as a middleware between RFID readers and backend systems, providing secure communication, data processing, and local monitoring capabilities.

## Feature Categories

### Security and Authentication
- [Authentication and Security](authentication.md) - Auth0 M2M authentication, token management, and secure API communication

### Configuration and Management
- [Configuration Management](configuration.md) - Configuration synchronization, validation, and management
- [Local Storage and Persistence](local-storage.md) - Configuration file storage, credential management, and data caching

### RFID Communication
- [RFID Reader Communication](reader-communication.md) - TCP/IP reader connection, SDK integration, and tag data reading

### Data Processing and Publishing
- [MQTT Publishing](mqtt-publishing.md) - MQTT broker connection, tag data publishing, and message formatting

### User Interface and Monitoring
- [Web Interface](web-interface.md) - FastAPI web server, status dashboard, and API endpoints
- [Logging and Monitoring](logging.md) - Rotating log files, structured logging, and performance monitoring

### Deployment and Distribution
- [Service Mode and Deployment](service-mode.md) - Windows/Linux service installation, automatic restart, and service monitoring
- [Packaging and Distribution](packaging.md) - PyInstaller packaging, dependency management, and cross-platform compatibility

## Feature Summary

The RFID Edge Gateway is a standalone application that connects to Morx CR20 UHF RFID readers via TCP/IP, processes tag data, and publishes it to an MQTT broker. It also provides a local web interface for monitoring and control, and can be deployed as a service on Windows or Linux.

The gateway uses Auth0 Machine-to-Machine (M2M) authentication for secure API access, fetches configuration from a Django backend, and persists configuration locally. It is built using Python and packaged as a standalone binary using PyInstaller.

## Key Features

1. **Secure Authentication** - Auth0 M2M authentication for secure API access
2. **Configuration Management** - Fetch and sync configuration from Django backend
3. **RFID Reader Communication** - Connect to readers via TCP/IP and read tag data
4. **MQTT Publishing** - Publish tag data to MQTT broker in standardized format
5. **Web Interface** - FastAPI-based web interface for monitoring and control
6. **Local Storage** - Persist configuration and data locally
7. **Logging and Monitoring** - Comprehensive logging and monitoring capabilities
8. **Service Mode** - Run as a Windows or Linux service
9. **Packaging** - Standalone binary built using PyInstaller

## Technical Requirements

- Python 3.10+
- Libraries:
  - `fastapi`
  - `uvicorn`
  - `paho-mqtt`
  - `requests`
  - `python-jose` or `authlib` (for JWT decoding)
  - `asyncio`
  - `loguru`
  - `pyinstaller`
- Code includes:
  - Type hints
  - Logging
  - Docstrings
  - Comments for clarity