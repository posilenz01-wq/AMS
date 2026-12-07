# RFID Edge App Backend Reorganization

## User Story
As a developer, I want to move all Python backend code to a dedicated backend directory so that the codebase is more organized, maintainable, and follows a clear separation of concerns.

## Acceptance Criteria
- All Python code is moved to the backend/ directory
- Import statements are updated to reflect the new structure
- Path references in the code are updated
- The backend can be run independently
- All backend functionality works as before

## Tasks

### 1. Create Backend Directory Structure

```
rfid-edge-app/backend/
├── app.py                  # Main Python entry point
├── requirements.txt        # Python dependencies
├── src/                    # Python source code
│   ├── auth/
│   ├── config/
│   ├── logging/
│   ├── mqtt/
│   ├── reader/
│   ├── service/
│   └── web/
│       ├── api/
│       └── server.py
└── config/                 # Configuration files
    └── config.yaml
```

### 2. Move Python Files

| Source | Destination |
|--------|-------------|
| rfid-edge-app/app.py | rfid-edge-app/backend/app.py |
| rfid-edge-app/requirements.txt | rfid-edge-app/backend/requirements.txt |
| rfid-edge-app/src/ | rfid-edge-app/backend/src/ |
| rfid-edge-app/config/ | rfid-edge-app/backend/config/ |

### 3. Update Import Statements

Update all import statements in Python files to reflect the new directory structure. For example:

```python
# Before
from src.auth.token_manager import SecureTokenManager

# After
from backend.src.auth.token_manager import SecureTokenManager
```

Or alternatively, keep the same import structure by updating the Python path:

```python
# In app.py
import sys
from pathlib import Path

# Add the backend directory to the Python path
sys.path.append(str(Path(__file__).parent))

# Then imports can remain the same
from src.auth.token_manager import SecureTokenManager
```

### 4. Update Path References

Update all path references in the code to reflect the new directory structure. For example:

```python
# Before
static_dir = Path(__file__).parent / "static"

# After
static_dir = Path(__file__).parent / "src" / "web" / "static"
```

### 5. Update Configuration Loading

Update configuration loading to look for config files in the new location:

```python
# Before
config_path = Path(__file__).parent / "config" / "config.yaml"

# After
config_path = Path(__file__).parent / "config" / "config.yaml"
```

### 6. Update Static File Serving

Update the FastAPI static file serving to point to the correct location:

```python
# Before
static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# After
static_dir = Path(__file__).parent / "src" / "web" / "static"
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
```

### 7. Update WebSocket Endpoint

Ensure the WebSocket endpoint for real-time tag readings is properly configured:

```python
# Before
@app.websocket("/ws/readings")
async def websocket_readings(websocket: WebSocket):
    # ...

# After
@app.websocket("/ws/readings")
async def websocket_readings(websocket: WebSocket):
    # ...
```

### 8. Update API Endpoints

Ensure all API endpoints are properly exposed and documented:

```python
# Before
@app.get("/api/status", response_model=StatusResponse)
async def get_status(user: Dict[str, Any] = Depends(self.get_current_user)):
    # ...

# After
@app.get("/api/status", response_model=StatusResponse)
async def get_status(user: Dict[str, Any] = Depends(self.get_current_user)):
    # ...
```

### 9. Update CORS Configuration

Update CORS configuration to allow requests from the frontend:

```python
# Before
app.add_middleware(
    CORSMiddleware,
    allow_origins=self.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# After
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", *self.cors_origins],  # Add frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### 10. Test Backend Independently

Create a script to run the backend independently:

```python
# backend/run.py
import os
import sys
from pathlib import Path

# Add the current directory to the Python path
sys.path.append(str(Path(__file__).parent))

# Run the app
from app import main

if __name__ == "__main__":
    main()
```

## Dependencies & Assumptions

- Python 3.7+ is required
- FastAPI and its dependencies are required
- The backend must be able to serve static files or proxy requests to the frontend
- The backend must be able to communicate with the frontend via WebSockets
- The backend must be able to authenticate users via Auth0
- The backend must be able to communicate with RFID readers
- The backend must be able to publish tag data to MQTT broker