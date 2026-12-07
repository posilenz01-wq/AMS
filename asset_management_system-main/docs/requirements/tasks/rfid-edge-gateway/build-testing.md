# RFID Edge App Build Testing

## User Story
As a developer, I want to test the build process after the frontend-backend separation to ensure that the application can be built, packaged, and run correctly.

## Acceptance Criteria
- The application can be built successfully
- The Windows installer can be built successfully
- The application can be installed from the installer
- The application can be run from the installer
- All functionality works as before

## Tasks

### 1. Test Building the Application

#### 1.1 Test Building the Backend

```bash
# Navigate to the project root
cd rfid-edge-app

# Install Python dependencies
pip install -r backend/requirements.txt

# Run the backend
cd backend
python app.py
```

Expected result:
- The backend should start without errors
- The backend should be accessible at http://localhost:8080
- The API endpoints should be accessible

#### 1.2 Test Building the Frontend

```bash
# Navigate to the project root
cd rfid-edge-app

# Install Node.js dependencies
cd frontend
npm install

# Run the frontend
npm start
```

Expected result:
- The frontend should start without errors
- The frontend should be accessible at http://localhost:3000
- The frontend should be able to communicate with the backend

### 2. Test Building the Installer

#### 2.1 Test Building the Windows Installer

```batch
# Navigate to the project root
cd rfid-edge-app

# Run the build script
build-installer.bat
```

Expected result:
- The build script should run without errors
- The installer should be created in the dist directory
- The installer should contain all necessary files

#### 2.2 Test Building the Linux Installer

```bash
# Navigate to the project root
cd rfid-edge-app

# Run the build script
./build-installer.sh
```

Expected result:
- The build script should run without errors
- The installer should be created in the dist directory
- The installer should contain all necessary files

### 3. Test Installing the Application

#### 3.1 Test Installing on Windows

1. Run the installer (RFID_Edge_Gateway_Setup.exe)
2. Follow the installation wizard
3. Verify that the application is installed in the correct location
4. Verify that shortcuts are created

Expected result:
- The application should be installed without errors
- The application should be installed in the correct location
- Shortcuts should be created on the desktop and in the start menu

#### 3.2 Test Installing on Linux

```bash
# Navigate to the installer directory
cd rfid-edge-linux

# Run the install script
sudo ./install.sh
```

Expected result:
- The application should be installed without errors
- The application should be installed in /opt/rfid-edge
- The service should be registered and started

### 4. Test Running the Application

#### 4.1 Test Running on Windows

1. Click the desktop shortcut or start menu shortcut
2. Verify that the application starts
3. Verify that the frontend is accessible at http://localhost:3000
4. Verify that the backend is accessible at http://localhost:8080

Expected result:
- The application should start without errors
- The frontend should be accessible
- The backend should be accessible
- The application should function correctly

#### 4.2 Test Running on Linux

```bash
# Start the service
sudo systemctl start rfid-edge

# Check the service status
sudo systemctl status rfid-edge
```

Expected result:
- The service should start without errors
- The frontend should be accessible at http://localhost:3000
- The backend should be accessible at http://localhost:8080
- The application should function correctly

### 5. Test Application Functionality

#### 5.1 Test Authentication

1. Open the application in a browser
2. Click the login button
3. Follow the authentication flow
4. Verify that you are logged in

Expected result:
- The authentication flow should work correctly
- You should be logged in successfully
- The dashboard should be displayed

#### 5.2 Test Reader Configuration

1. Log in to the application
2. Navigate to the readers page
3. Configure a reader
4. Verify that the configuration is saved

Expected result:
- The reader configuration should be saved correctly
- The reader should be displayed in the list
- The reader status should be displayed correctly

#### 5.3 Test Tag Reading

1. Log in to the application
2. Navigate to the readers page
3. Connect to a reader
4. Verify that tag readings are displayed

Expected result:
- The reader should connect successfully
- Tag readings should be displayed in real-time
- The tag reading history should be displayed

### 6. Test Uninstalling the Application

#### 6.1 Test Uninstalling on Windows

1. Open the Control Panel
2. Navigate to Programs and Features
3. Find the RFID Edge Gateway application
4. Click Uninstall
5. Follow the uninstallation wizard

Expected result:
- The application should be uninstalled without errors
- All files should be removed
- Registry entries should be removed

#### 6.2 Test Uninstalling on Linux

```bash
# Run the uninstall script
sudo /opt/rfid-edge/uninstall.sh
```

Expected result:
- The application should be uninstalled without errors
- All files should be removed
- The service should be unregistered

## Test Cases

| ID | Description | Steps | Expected Result |
|----|-------------|-------|-----------------|
| TC-01 | Build Backend | 1. Install Python dependencies<br>2. Run the backend | Backend starts without errors |
| TC-02 | Build Frontend | 1. Install Node.js dependencies<br>2. Run the frontend | Frontend starts without errors |
| TC-03 | Build Windows Installer | 1. Run build-installer.bat | Installer is created without errors |
| TC-04 | Build Linux Installer | 1. Run build-installer.sh | Installer is created without errors |
| TC-05 | Install on Windows | 1. Run the installer<br>2. Follow the wizard | Application is installed without errors |
| TC-06 | Install on Linux | 1. Run the install script | Application is installed without errors |
| TC-07 | Run on Windows | 1. Click the shortcut | Application starts without errors |
| TC-08 | Run on Linux | 1. Start the service | Application starts without errors |
| TC-09 | Authentication | 1. Open the application<br>2. Log in | Authentication works correctly |
| TC-10 | Reader Configuration | 1. Log in<br>2. Configure a reader | Configuration is saved correctly |
| TC-11 | Tag Reading | 1. Log in<br>2. Connect to a reader | Tag readings are displayed |
| TC-12 | Uninstall on Windows | 1. Run the uninstaller | Application is uninstalled without errors |
| TC-13 | Uninstall on Linux | 1. Run the uninstall script | Application is uninstalled without errors |

## Dependencies & Assumptions

- Python 3.7+ is required
- Node.js 14+ is required
- NSIS is required for building the Windows installer
- The backend must be started before the frontend
- The backend must be accessible at http://localhost:8080
- The frontend must be accessible at http://localhost:3000
- A physical RFID reader is required for testing tag reading functionality