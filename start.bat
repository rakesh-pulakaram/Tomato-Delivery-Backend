@echo off
rem Switch the working directory to the project beside this launcher.
cd /d "%~dp0"
rem Create local demo configuration if this is the first launch.
if not exist .env copy .env.example .env
rem Create a project-specific Python environment without changing system Python.
if not exist .venv\Scripts\python.exe python -m venv .venv
rem Stop with help if Python could not create the environment.
if not exist .venv\Scripts\python.exe goto fail
rem Install pinned dependencies only when the successful install marker is absent.
if not exist .venv\installed (
 rem Use the virtual environment interpreter so dependencies stay isolated.
 .venv\Scripts\python -m pip install -r requirements.txt || goto fail
 rem Mark successful installation for future launches.
 echo done > .venv\installed
)
rem Open the local UI except when an automated test suppresses the browser.
if not defined TOMATO_NO_BROWSER start "" http://127.0.0.1:8000/
rem Start a single local-only server on the default port and keep this console alive.
.venv\Scripts\python -m uvicorn main:app --host 127.0.0.1 --port 8000
rem Preserve the server exit status.
exit /b
:fail
rem Explain common missing dependency or first-run setup errors.
echo Install Python 3.12 with Add to PATH enabled and check your internet connection.
rem Leave the message visible for normal interactive launches.
if not defined TOMATO_NO_BROWSER pause
rem Signal an unsuccessful launch to callers.
exit /b 1
