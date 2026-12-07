# RFID Edge App Frontend-Backend Separation

## User Story
As a developer, I want the RFID Edge Application to be properly segregated into frontend and backend components so that the codebase is more maintainable, scalable, and follows modern architectural practices.

## Acceptance Criteria
- Frontend JavaScript code is moved to a dedicated frontend directory
- Backend Python code is moved to a dedicated backend directory
- The application builds successfully with the new structure
- The Windows desktop installer can be built and run successfully
- All functionality works as before after the restructuring

## Directory Structure Plan

```
rfid-edge-app/
├── backend/
│   ├── app.py                  # Main Python entry point
│   ├── requirements.txt        # Python dependencies
│   ├── src/                    # Python source code (existing structure)
│   │   ├── auth/
│   │   ├── config/
│   │   ├── logging/
│   │   ├── mqtt/
│   │   ├── reader/
│   │   ├── service/
│   │   └── web/
│   │       ├── api/
│   │       └── server.py
│   └── config/                 # Configuration files
│       └── config.yaml
├── frontend/
│   ├── app.js                  # Main Node.js entry point
│   ├── package.json            # Node.js dependencies
│   ├── public/                 # Static files to be served
│   │   ├── index.html
│   │   ├── styles.css
│   │   └── app.js
│   ├── src/                    # JavaScript source code
│   │   ├── api-client.js
│   │   ├── auth.js
│   │   ├── config-manager.js
│   │   ├── offline-manager.js
│   │   └── logger.js
│   └── api/                    # API routes
│       └── auth-routes.js
├── packaging/                  # Packaging scripts and resources
│   ├── build.py
│   ├── installer.nsi
│   └── icon.ico
├── libs/                       # External libraries
│   └── rfidCr20/
├── build-installer.bat         # Build scripts
├── build-installer.sh
├── .env.example
└── README.md
```

## Backend Tasks

### API Endpoints
- Update FastAPI server to handle cross-origin requests from the frontend
- Ensure all API endpoints are properly exposed and documented
- Update WebSocket endpoint for real-time tag readings

### Database Changes
- Update file paths for configuration storage
- Update secure storage paths for authentication tokens

### Business Logic
- Update import statements in all Python files to reflect new directory structure
- Update path references in Python code
- Ensure RFID reader controllers can still communicate with the frontend

### Dependencies & Assumptions
- Python 3.7+ is required
- FastAPI and its dependencies are required
- The backend must be able to serve static files or proxy requests to the frontend

## Frontend Tasks

### UI Components
- Move static web files from `src/web/static/` to `frontend/public/`
- Update references to static assets in HTML and JavaScript files

### API Calls
- Update API client to point to the correct backend endpoints
- Ensure WebSocket connection works with the new structure
- Update authentication flow to work with the new structure

### User Flows
- Verify that all user interactions work as before
- Test authentication, reader configuration, and tag reading functionality

## Build Script Tasks

### Update Packaging Scripts
- Update `packaging/build.py` to handle the new directory structure
- Update paths in the NSIS installer script
- Update build scripts to copy files from the correct locations

### Update Startup Scripts
- Update startup scripts to launch both frontend and backend components
- Ensure services are properly configured for the new structure

## Testing Tasks

### Build Testing
- Test building the application with the new structure
- Verify that all files are copied to the correct locations
- Test building the Windows installer

### Functional Testing
- Test running the application from the installer
- Verify that all functionality works as before
- Test authentication, reader configuration, and tag reading