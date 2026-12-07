# RFID Edge App Frontend Reorganization

## User Story
As a developer, I want to move all JavaScript frontend code to a dedicated frontend directory so that the codebase is more organized, maintainable, and follows a clear separation of concerns.

## Acceptance Criteria
- All JavaScript code is moved to the frontend/ directory
- Static web files are moved to frontend/public/
- Import statements and path references are updated
- The frontend can be run independently
- All frontend functionality works as before

## Tasks

### 1. Create Frontend Directory Structure

```
rfid-edge-app/frontend/
├── app.js                  # Main Node.js entry point
├── package.json            # Node.js dependencies
├── public/                 # Static files to be served
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── src/                    # JavaScript source code
│   ├── api-client.js
│   ├── auth.js
│   ├── config-manager.js
│   ├── offline-manager.js
│   └── logger.js
└── api/                    # API routes
    └── auth-routes.js
```

### 2. Move JavaScript Files

| Source | Destination |
|--------|-------------|
| rfid-edge-app/app.js | rfid-edge-app/frontend/app.js |
| rfid-edge-app/api-client.js | rfid-edge-app/frontend/src/api-client.js |
| rfid-edge-app/auth.js | rfid-edge-app/frontend/src/auth.js |
| rfid-edge-app/config-manager.js | rfid-edge-app/frontend/src/config-manager.js |
| rfid-edge-app/offline-manager.js | rfid-edge-app/frontend/src/offline-manager.js |
| rfid-edge-app/logger.js | rfid-edge-app/frontend/src/logger.js |
| rfid-edge-app/api/auth-routes.js | rfid-edge-app/frontend/api/auth-routes.js |
| rfid-edge-app/package.json | rfid-edge-app/frontend/package.json |
| rfid-edge-app/src/web/static/* | rfid-edge-app/frontend/public/* |

### 3. Update Import Statements

Update all import statements in JavaScript files to reflect the new directory structure. For example:

```javascript
// Before
const apiClient = require('./api-client');
const Auth0DeviceFlowAuth = require('./auth');
const configManager = require('./config-manager');
const offlineManager = require('./offline-manager');
const { getLogger } = require('./logger');
const { errorHandler } = require('./api/utils');
const authRoutes = require('./api/auth-routes');

// After
const apiClient = require('./src/api-client');
const Auth0DeviceFlowAuth = require('./src/auth');
const configManager = require('./src/config-manager');
const offlineManager = require('./src/offline-manager');
const { getLogger } = require('./src/logger');
const { errorHandler } = require('./api/utils');
const authRoutes = require('./api/auth-routes');
```

### 4. Update Path References

Update all path references in the code to reflect the new directory structure. For example:

```javascript
// Before
app.use(express.static(path.join(__dirname, 'public')));

// After
app.use(express.static(path.join(__dirname, 'public')));
```

### 5. Update API Endpoints

Update API endpoints to point to the backend server:

```javascript
// Before
const apiUrl = process.env.API_URL || 'http://localhost:8000/api/v1/rfid/';

// After
const apiUrl = process.env.API_URL || 'http://localhost:8080/api/v1/rfid/';
```

### 6. Update WebSocket Connection

Update WebSocket connection to point to the backend server:

```javascript
// Before
const websocketUrl = ((window.location.protocol === 'https:') ? 'wss://' : 'ws://') +
                    window.location.host +
                    '/ws/readings';

// After
const websocketUrl = ((window.location.protocol === 'https:') ? 'wss://' : 'ws://') +
                    'localhost:8080' +
                    '/ws/readings';
```

### 7. Update Static File References

Update references to static files in HTML:

```html
<!-- Before -->
<link rel="stylesheet" href="/static/styles.css">
<script src="/static/app.js"></script>

<!-- After -->
<link rel="stylesheet" href="/styles.css">
<script src="/app.js"></script>
```

### 8. Update package.json

Update package.json to reflect the new directory structure:

```json
{
  "name": "rfid-edge-app-frontend",
  "version": "1.0.0",
  "description": "RFID Edge Application Frontend",
  "main": "app.js",
  "scripts": {
    "start": "node app.js",
    "dev": "nodemon app.js",
    "test": "echo \"Error: no test specified\" && exit 1"
  },
  "dependencies": {
    "axios": "^1.6.0",
    "compression": "^1.7.4",
    "cors": "^2.8.5",
    "dotenv": "^16.3.1",
    "express": "^4.18.2",
    "helmet": "^7.0.0",
    "js-yaml": "^4.1.0",
    "jsonwebtoken": "^9.0.2",
    "morgan": "^1.10.0",
    "winston": "^3.11.0",
    "ws": "^8.13.0"
  },
  "devDependencies": {
    "jest": "^29.7.0",
    "nodemon": "^3.0.1",
    "supertest": "^6.3.3"
  }
}
```

### 9. Create .env File

Create a .env file to configure the frontend:

```
# Frontend Configuration
PORT=3000
API_URL=http://localhost:8080/api
```

### 10. Test Frontend Independently

Create a script to run the frontend independently:

```bash
# frontend/run.sh
#!/bin/bash
cd frontend
npm install
npm start
```

## Dependencies & Assumptions

- Node.js 14+ is required
- Express and its dependencies are required
- The frontend must be able to communicate with the backend via HTTP and WebSockets
- The frontend must be able to authenticate users via Auth0
- The frontend must be able to display tag readings in real-time
- The frontend must be able to configure RFID readers