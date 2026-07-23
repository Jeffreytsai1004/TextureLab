@echo off
REM ============================================
REM TextureLab Build Script
REM Compiles the application into a standalone exe
REM Uses virtual environment for isolation
REM ============================================

setlocal enabledelayedexpansion

echo ============================================
echo TextureLab Build Script
echo ============================================
echo.

REM Set variables
set "VENV_DIR=.venv"
set "OUTPUT_NAME=TextureLab"
set "DIST_DIR=dist"
set "BUILD_DIR=build"

REM ============================================
REM Step 1: Terminate running instances
REM ============================================
echo [STEP 1] Checking for running instances...

tasklist /FI "IMAGENAME eq %OUTPUT_NAME%.exe" 2>NUL | find /I /N "%OUTPUT_NAME%.exe">NUL
if "%ERRORLEVEL%"=="0" (
    echo [INFO] Found running %OUTPUT_NAME%.exe, terminating...
    taskkill /F /IM "%OUTPUT_NAME%.exe" >nul 2>&1
    REM Wait a moment for process to fully terminate
    timeout /t 2 /nobreak >nul
    echo [INFO] Process terminated.
) else (
    echo [INFO] No running instances found.
)
echo.

REM ============================================
REM Step 2: Clean previous build
REM ============================================
echo [STEP 2] Cleaning previous build...

if exist "%BUILD_DIR%" (
    echo [INFO] Removing build directory...
    rmdir /s /q "%BUILD_DIR%" 2>nul
    if exist "%BUILD_DIR%" (
        echo [WARN] Could not fully remove build directory, retrying...
        timeout /t 1 /nobreak >nul
        rmdir /s /q "%BUILD_DIR%" 2>nul
    )
)

if exist "%DIST_DIR%" (
    echo [INFO] Removing dist directory...
    rmdir /s /q "%DIST_DIR%" 2>nul
    if exist "%DIST_DIR%" (
        echo [WARN] Could not fully remove dist directory, retrying...
        timeout /t 1 /nobreak >nul
        rmdir /s /q "%DIST_DIR%" 2>nul
    )
    if exist "%DIST_DIR%" (
        echo [ERROR] Cannot remove dist directory. Please close any running %OUTPUT_NAME%.exe manually.
        pause
        exit /b 1
    )
)

REM Clean PyInstaller cache
for /d /r . %%d in (__pycache__) do (
    if exist "%%d" (
        rmdir /s /q "%%d" 2>nul
    )
)

REM Clean .pyc files
del /s /q *.pyc 2>nul

echo [INFO] Clean complete.
echo.

REM ============================================
REM Step 3: Check Python
REM ============================================
echo [STEP 3] Checking Python installation...

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python and try again.
    pause
    exit /b 1
)

echo [INFO] Python found:
python --version
echo.

REM ============================================
REM Step 4: Setup Virtual Environment
REM ============================================
echo [STEP 4] Setting up virtual environment...

if not exist "%VENV_DIR%\Scripts\activate.bat" (
    echo [INFO] Creating virtual environment...
    python -m venv "%VENV_DIR%"
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment
        pause
        exit /b 1
    )
    echo [INFO] Virtual environment created.
) else (
    echo [INFO] Virtual environment already exists.
)

REM Activate virtual environment
echo [INFO] Activating virtual environment...
call "%VENV_DIR%\Scripts\activate.bat"
if errorlevel 1 (
    echo [ERROR] Failed to activate virtual environment
    pause
    exit /b 1
)
echo [INFO] Virtual environment activated.
echo.

REM ============================================
REM Step 5: Install Dependencies
REM ============================================
echo [STEP 5] Installing dependencies from requirements.txt...

REM Upgrade pip first
echo [INFO] Upgrading pip...
python -m pip install --upgrade pip -q

REM Install all dependencies from requirements.txt
echo [INFO] Installing dependencies...
pip install -r requirements.txt -q
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies
    echo [INFO] Trying without quiet mode for debugging...
    pip install -r requirements.txt
    if errorlevel 1 (
        pause
        exit /b 1
    )
)

echo [INFO] All dependencies installed.
echo.

REM ============================================
REM Step 6: Verify Critical Dependencies
REM ============================================
echo [STEP 6] Verifying critical dependencies...

set "DEPS_OK=1"

python -c "import customtkinter" >nul 2>&1
if errorlevel 1 (
    echo [FAIL] customtkinter
    set "DEPS_OK=0"
) else (
    echo [OK] customtkinter
)

python -c "import tkinterdnd2" >nul 2>&1
if errorlevel 1 (
    echo [FAIL] tkinterdnd2
    set "DEPS_OK=0"
) else (
    echo [OK] tkinterdnd2
)

python -c "import PIL" >nul 2>&1
if errorlevel 1 (
    echo [FAIL] Pillow
    set "DEPS_OK=0"
) else (
    echo [OK] Pillow
)

python -c "import cv2" >nul 2>&1
if errorlevel 1 (
    echo [FAIL] opencv-python
    set "DEPS_OK=0"
) else (
    echo [OK] opencv-python
)

python -c "import numpy" >nul 2>&1
if errorlevel 1 (
    echo [FAIL] numpy
    set "DEPS_OK=0"
) else (
    echo [OK] numpy
)

python -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo [FAIL] pyinstaller
    set "DEPS_OK=0"
) else (
    echo [OK] pyinstaller
)

REM Check optional dependencies
python -c "import imageio" >nul 2>&1
if errorlevel 1 (
    echo [WARN] imageio ^(optional, EXR support^)
) else (
    echo [OK] imageio
)

python -c "import psd_tools" >nul 2>&1
if errorlevel 1 (
    echo [WARN] psd_tools ^(optional, PSD support^)
) else (
    echo [OK] psd_tools
)

if "%DEPS_OK%"=="0" (
    echo.
    echo [ERROR] Some critical dependencies are missing!
    pause
    exit /b 1
)

echo [INFO] All critical dependencies verified.
echo.

REM ============================================
REM Step 7: Build Executable
REM ============================================
echo [STEP 7] Building executable...
echo ============================================

python -m PyInstaller main.py --name TextureLab --onefile --windowed --clean --noconfirm --icon "TextureLab/icons/TextureLab.ico" --add-data "TextureLab/icons;TextureLab/icons" --collect-all customtkinter --collect-all tkinterdnd2 --collect-all psd_tools --collect-all imageio

if errorlevel 1 (
    echo.
    echo ============================================
    echo [ERROR] Build failed!
    echo Please check the error messages above.
    echo ============================================
    pause
    exit /b 1
)

echo.
echo ============================================
echo [SUCCESS] Build completed successfully!
echo ============================================
echo.

REM ============================================
REM Step 8: Verify Output
REM ============================================
echo [STEP 8] Verifying output...

if exist "%DIST_DIR%\%OUTPUT_NAME%.exe" (
    echo [INFO] Output file: %DIST_DIR%\%OUTPUT_NAME%.exe
    for %%A in ("%DIST_DIR%\%OUTPUT_NAME%.exe") do (
        set "size=%%~zA"
        set /a "sizeMB=!size! / 1048576"
        echo [INFO] File size: !sizeMB! MB ^(!size! bytes^)
    )
    echo.
    echo ============================================
    echo The executable is ready!
    echo.
    echo Location: %CD%\%DIST_DIR%\%OUTPUT_NAME%.exe
    echo.
    echo This is a standalone executable that does
    echo not require Python to be installed.
    echo ============================================
) else (
    echo [ERROR] Output file not found!
    echo Something went wrong during the build process.
    pause
    exit /b 1
)

echo.
pause