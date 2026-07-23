@echo off
REM ============================================================
REM  TextureLab - Merge R G B A channels
REM
REM  Usage:
REM      CreateVenv.bat          create .venv and install deps
REM      CreateVenv.bat force    delete an existing .venv first
REM
REM  One-time setup. Afterwards run the app with:
REM      .venv\Scripts\activate.bat   then   python main.py
REM ============================================================
setlocal
cd /d "%~dp0"

REM --- pick a standard (non free-threaded) Python ------------
REM  Tkinter / CustomTkinter require a standard GIL build; the
REM  free-threaded interpreter has no working Tk support yet.
set "PYLAUNCH="
call :pick_python
if not defined PYLAUNCH (
    echo [TextureLab] ERROR: no standard ^(GIL^) Python 3.11+ was found.
    echo               Free-threaded builds are unsupported ^(no Tk support^).
    echo               Install a standard Python 3.11+ from https://www.python.org
    echo               and retry. If you have both, the GIL build is python.exe
    echo               ^(the free-threaded one is python3.XYt.exe^).
    exit /b 1
)
echo [TextureLab] Using interpreter: %PYLAUNCH%

REM --- optionally recreate -----------------------------------
if /I "%~1"=="force" (
    if exist ".venv" (
        echo [TextureLab] Removing existing .venv ...
        rmdir /s /q ".venv"
    )
)

REM --- skip if already present -------------------------------
if exist ".venv\Scripts\activate.bat" (
    echo [TextureLab] .venv already exists. Use "CreateVenv.bat force" to recreate.
    echo               Activate with: .venv\Scripts\activate.bat
    exit /b 0
)

REM --- create ------------------------------------------------
echo [TextureLab] Creating virtual environment in .venv ...
%PYLAUNCH% -m venv .venv
if errorlevel 1 (
    echo [TextureLab] ERROR: failed to create the virtual environment.
    exit /b 1
)

REM --- install dependencies ----------------------------------
echo [TextureLab] Upgrading pip and installing dependencies ...
call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
if errorlevel 1 (
    echo [TextureLab] ERROR: failed to upgrade pip.
    exit /b 1
)

if exist "requirements.txt" (
    pip install -r requirements.txt
) else (
    pip install customtkinter Pillow numpy tkinterdnd2 pyinstaller
)
if errorlevel 1 (
    echo [TextureLab] ERROR: dependency installation failed.
    exit /b 1
)

echo.
echo [TextureLab] Environment ready.
echo               Run:  .venv\Scripts\activate.bat   then   python main.py
echo.
exit /b 0

REM ============================================================
REM  :pick_python  -> sets PYLAUNCH to the first candidate that
REM  exists AND is a standard GIL build (skips free-threaded).
REM ============================================================
:pick_python
for %%C in ("python" "py -3.14" "py -3.13" "py -3.12" "py -3.11" "py -3") do (
    %%~C -c "import sys; sys.exit(1 if 'free-threading' in sys.version else 0)" >nul 2>&1
    if not errorlevel 1 (
        set "PYLAUNCH=%%~C"
        goto :eof
    )
)
goto :eof
