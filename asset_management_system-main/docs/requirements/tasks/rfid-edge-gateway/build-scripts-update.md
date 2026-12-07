# RFID Edge App Build Scripts Update

## User Story
As a developer, I want to update the build scripts to handle the new directory structure with separate frontend and backend components so that the application can be built and packaged correctly.

## Acceptance Criteria
- Build scripts are updated to handle the new directory structure
- The application can be built successfully
- The Windows installer can be built successfully
- All components are packaged correctly
- The application can be run from the installer

## Tasks

### 1. Update build-installer.bat

Update the Windows build script to handle the new directory structure:

```batch
@echo off
echo Building RFID Edge Application Installer for Windows...

REM Check if Python is installed
python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo Python is not installed or not in PATH. Please install Python 3.7 or later.
    exit /b 1
)

REM Check if pip is installed
pip --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo pip is not installed or not in PATH. Please install pip.
    exit /b 1
)

REM Install required packages for backend
echo Installing required packages for backend...
pip install -r backend/requirements.txt

REM Check if NSIS is installed
makensis /VERSION >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo NSIS is not installed or not in PATH. Please install NSIS.
    echo You can download it from https://nsis.sourceforge.io/Download
    exit /b 1
)

REM Check if Node.js is installed
node --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo Node.js is not installed or not in PATH. Please install Node.js 14 or later.
    exit /b 1
)

REM Install Node.js dependencies for frontend
echo Installing Node.js dependencies for frontend...
cd frontend
npm install
cd ..

REM Create dist directory if it doesn't exist
if not exist dist mkdir dist

REM Download NSSM if not already present
if not exist packaging\nssm.exe (
    echo Downloading NSSM...
    powershell -Command "Invoke-WebRequest -Uri 'https://nssm.cc/release/nssm-2.24.zip' -OutFile 'nssm.zip'"
    powershell -Command "Expand-Archive -Path 'nssm.zip' -DestinationPath 'temp' -Force"
    copy temp\nssm-2.24\win64\nssm.exe packaging\nssm.exe
    rmdir /s /q temp
    del nssm.zip
)

REM Run the build script
echo Building installer...
python packaging\build.py --clean --platform windows

echo Build completed. Installer is located in the dist directory.
```

### 2. Update build-installer.sh

Update the Linux build script to handle the new directory structure:

```bash
#!/bin/bash
echo "Building RFID Edge Application Installer for Linux..."

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Python is not installed or not in PATH. Please install Python 3.7 or later."
    exit 1
fi

# Check if pip is installed
if ! command -v pip3 &> /dev/null; then
    echo "pip is not installed or not in PATH. Please install pip."
    exit 1
fi

# Install required packages for backend
echo "Installing required packages for backend..."
pip3 install -r backend/requirements.txt

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "Node.js is not installed or not in PATH. Please install Node.js 14 or later."
    exit 1
fi

# Install Node.js dependencies for frontend
echo "Installing Node.js dependencies for frontend..."
cd frontend
npm install
cd ..

# Create dist directory if it doesn't exist
mkdir -p dist

# Run the build script
echo "Building installer..."
python3 packaging/build.py --clean --platform linux

echo "Build completed. Installer is located in the dist directory."
```

### 3. Update packaging/build.py

Update the Python build script to handle the new directory structure:

```python
def build_executable(args):
    """
    Build the executable using PyInstaller.
    
    Args:
        args: Command line arguments
    """
    print("Building Python executable...")
    
    # Get the project root directory
    project_root = Path(__file__).parent.parent
    
    # Determine platform
    target_platform = args.platform
    if target_platform == "auto":
        if platform.system() == "Windows":
            target_platform = "windows"
        else:
            target_platform = "linux"
    
    print(f"Building for {target_platform} platform")
    
    # PyInstaller command
    cmd = [
        "pyinstaller",
        "--name=rfid-edge",
        "--clean" if args.clean else "",
    ]
    
    # Add UPX compression if enabled
    if not args.no_upx:
        cmd.append("--upx-dir=upx")
    
    # Add debug information if enabled
    if args.debug:
        cmd.append("--debug=all")
    
    # Build as a directory or a single file
    if args.onedir:
        cmd.append("--onedir")
    else:
        cmd.append("--onefile")
    
    # Add platform-specific options
    if target_platform == "windows":
        # Add icon for Windows
        icon_path = project_root / "packaging" / "icon.ico"
        if icon_path.exists():
            cmd.append(f"--icon={icon_path}")
        
        # Add Windows-specific options
        cmd.append("--windowed")
        cmd.append("--hidden-import=win32timezone")
    else:
        # Add Linux-specific options
        cmd.append("--hidden-import=pydantic")
    
    # Add data files with platform-specific separator
    separator = ";" if target_platform == "windows" else ":"
    cmd.extend([
        "--add-data", f"{project_root / 'backend' / 'config'}{separator}config",
        "--add-data", f"{project_root / 'backend' / 'src' / 'web' / 'static'}{separator}src/web/static",
    ])
    
    # Add the main script
    cmd.append(str(project_root / "backend" / "app.py"))
    
    # Run PyInstaller
    subprocess.run(cmd, check=True)
    
    print("Python executable built successfully")


def build_nodejs():
    """Build the Node.js component."""
    print("Building Node.js component...")
    
    # Get the project root directory
    project_root = Path(__file__).parent.parent
    
    # Create the dist/node directory if it doesn't exist
    node_dist_dir = project_root / "dist" / "node"
    node_dist_dir.mkdir(exist_ok=True, parents=True)
    
    # Install Node.js dependencies
    print("Installing Node.js dependencies...")
    subprocess.run(["npm", "install", "--production"], cwd=project_root / "frontend", check=True)
    
    # Copy Node.js files to dist/node
    print("Copying Node.js files...")
    
    # Copy JavaScript files
    for js_file in ["app.js"]:
        src_file = project_root / "frontend" / js_file
        if src_file.exists():
            shutil.copy(src_file, node_dist_dir)
    
    # Copy src directory
    src_dir = project_root / "frontend" / "src"
    if src_dir.exists():
        shutil.copytree(src_dir, node_dist_dir / "src", dirs_exist_ok=True)
    
    # Copy api directory
    api_dir = project_root / "frontend" / "api"
    if api_dir.exists():
        shutil.copytree(api_dir, node_dist_dir / "api", dirs_exist_ok=True)
    
    # Copy package.json and package-lock.json
    for pkg_file in ["package.json", "package-lock.json"]:
        src_file = project_root / "frontend" / pkg_file
        if src_file.exists():
            shutil.copy(src_file, node_dist_dir)
    
    # Copy public directory
    public_dir = project_root / "frontend" / "public"
    if public_dir.exists():
        shutil.copytree(public_dir, node_dist_dir / "public", dirs_exist_ok=True)
    
    print("Node.js component built successfully")
```

### 4. Update packaging/installer.nsi

Update the NSIS installer script to handle the new directory structure:

```nsi
; NSIS installer script for RFID Edge Application
; This script creates a Windows installer for the RFID Edge Application

; Define constants
!define PRODUCT_NAME "RFID Edge Gateway"
!define PRODUCT_VERSION "1.0.0"
!define PRODUCT_PUBLISHER "Your Company"
!define PRODUCT_WEB_SITE "https://www.example.com"
!define PRODUCT_DIR_REGKEY "Software\Microsoft\Windows\CurrentVersion\App Paths\rfid-edge.exe"
!define PRODUCT_UNINST_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${PRODUCT_NAME}"
!define PRODUCT_UNINST_ROOT_KEY "HKLM"
!define NODE_VERSION "14.17.0"

; Include Modern UI
!include "MUI2.nsh"

; MUI Settings
!define MUI_ABORTWARNING
!define MUI_ICON "..\packaging\icon.ico"
!define MUI_UNICON "..\packaging\icon.ico"

; Welcome page
!insertmacro MUI_PAGE_WELCOME

; License page
!insertmacro MUI_PAGE_LICENSE "..\LICENSE"

; Directory page
!insertmacro MUI_PAGE_DIRECTORY

; Instfiles page
!insertmacro MUI_PAGE_INSTFILES

; Finish page
!define MUI_FINISHPAGE_RUN "$INSTDIR\rfid-edge.exe"
!insertmacro MUI_PAGE_FINISH

; Uninstaller pages
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

; Language files
!insertmacro MUI_LANGUAGE "English"

; MUI end ------

Name "${PRODUCT_NAME} ${PRODUCT_VERSION}"
OutFile "RFID_Edge_Gateway_Setup.exe"
InstallDir "$PROGRAMFILES\RFID Edge Gateway"
InstallDirRegKey HKLM "${PRODUCT_DIR_REGKEY}" ""
ShowInstDetails show
ShowUnInstDetails show

Section "MainSection" SEC01
  SetOutPath "$INSTDIR"
  SetOverwrite ifnewer
  
  ; Copy Python executable
  File "..\dist\rfid-edge.exe"
  
  ; Copy Node.js component
  CreateDirectory "$INSTDIR\node"
  File /r "..\dist\node\*.*"
  
  ; Copy configuration
  CreateDirectory "$INSTDIR\config"
  File /r "..\dist\config\*.*"
  
  ; Copy scripts
  CreateDirectory "$INSTDIR\scripts"
  File /r "..\dist\scripts\*.*"
  
  ; Copy documentation
  File "..\dist\README.md"
  
  ; Create shortcuts
  CreateDirectory "$SMPROGRAMS\RFID Edge Gateway"
  CreateShortCut "$SMPROGRAMS\RFID Edge Gateway\RFID Edge Gateway.lnk" "$INSTDIR\scripts\start-rfid-edge.bat"
  CreateShortCut "$DESKTOP\RFID Edge Gateway.lnk" "$INSTDIR\scripts\start-rfid-edge.bat"
SectionEnd
```

### 5. Update Startup Scripts

Create a new startup script for Windows:

```batch
@echo off
echo Starting RFID Edge Application...

REM Start the Python backend
start /b rfid-edge.exe

REM Start the Node.js frontend
cd node
start /b node app.js
```

Create a new startup script for Linux:

```bash
#!/bin/bash
echo "Starting RFID Edge Application..."

# Start the Python backend
./rfid-edge &

# Start the Node.js frontend
cd node
node app.js &
```

### 6. Update Environment Variables

Create a .env file for the frontend:

```
PORT=3000
API_URL=http://localhost:8080/api
```

Create a .env file for the backend:

```
PORT=8080
CONFIG_DIR=./config
```

## Dependencies & Assumptions

- Python 3.7+ is required
- Node.js 14+ is required
- NSIS is required for building the Windows installer
- The backend must be started before the frontend
- The backend must be accessible at http://localhost:8080
- The frontend must be accessible at http://localhost:3000