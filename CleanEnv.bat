@echo off
REM ============================================================
REM  TextureLab - Merge R G B A channels
REM  Removes build\, dist\, *.spec and all __pycache__ folders
REM ============================================================
setlocal
cd /d "%~dp0"

echo Cleaning build artifacts...

if exist ".venv" rmdir /s /q ".venv"
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"
del /q "*.spec" >nul 2>&1

for /d /r %%d in (__pycache__) do (
    if exist "%%d" rmdir /s /q "%%d"
)

echo Done.
endlocal
