@echo off
REM Build script for Windows - creates a single-file executable using PyInstaller via the spec file

cd /d "%~dp0"
echo [Build] Python version:
python -V
echo [Build] Installing runtime/build dependencies...
python -m pip install -r requirements.txt --upgrade
python -m pip install --upgrade pyinstaller

echo [Build] Running PyInstaller using spec file (avoids command-line quoting issues)...
echo [Build] Command: python -m PyInstaller "%~dp0main.spec"
python -m PyInstaller "%~dp0main.spec"

IF %ERRORLEVEL% NEQ 0 (
    echo [Build] PyInstaller failed with error %ERRORLEVEL%
    pause
    exit /b %ERRORLEVEL%
)

echo [Build] Done. Output executable is in the dist\ folder (main.exe)
echo [Build] If you want a different name, edit main.spec or rename the file.
pause
