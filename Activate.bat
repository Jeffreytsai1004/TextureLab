@echo off
REM ============================================================
REM  TextureLab - activate the Python virtual environment
REM
REM  Two ways to run, both supported:
REM    1) From an open cmd.exe prompt:   Activate.bat
REM       -> activates in THIS shell; the env persists after the
REM          script returns (so you can keep running commands).
REM    2) Double-click Activate.bat in Explorer:
REM       -> opens an activated command window that stays open and
REM          drops you into an interactive shell (no more flash-
REM          and-close). Type "exit" when you are done.
REM
REM  If .venv does not exist yet, run CreateVenv.bat first.
REM  NOTE: no setlocal here - we want the activation to persist
REM        in the caller's shell (case 1).
REM ============================================================
cd /d "%~dp0"

if not exist ".venv\Scripts\activate.bat" (
    echo [TextureLab] No virtual environment found.
    echo               Run CreateVenv.bat first to set it up.
    pause
    exit /b 1
)

call ".venv\Scripts\activate.bat"

echo.
echo [TextureLab] Virtual environment is active.
echo               Run the app with:  python main.py
echo.

REM  When launched by double-click, Windows runs us as
REM  "cmd /c ... Activate.bat". That process exits the instant this
REM  script ends, taking the activated environment with it - which is
REM  why double-click used to flash and close. We detect that case
REM  (CMDCMDLINE contains "/c") and hand off to an interactive child
REM  cmd that INHERITS the already-activated environment and stays
REM  open. When invoked from an existing prompt there is no "/c", so
REM  we simply return and the caller's shell stays activated.
echo %CMDCMDLINE% | findstr /i /c:"/c" >nul && cmd /k
