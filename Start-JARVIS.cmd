@echo off
setlocal
cd /d "%~dp0" || goto failed
if exist ".venv\Scripts\python.exe" goto ready
echo Creating a private Python 3.12 environment for JARVIS...
py -3.12 -m venv .venv || goto failed
:ready
set "PYTHON=.venv\Scripts\python.exe"
if not exist ".venv\jarvis-requirements.txt" goto install
fc /b "requirements.txt" ".venv\jarvis-requirements.txt" >nul
if errorlevel 1 goto install
goto configure
:install
echo Installing the required packages. Internet access is needed for this step.
"%PYTHON%" -m pip install -r requirements.txt || goto failed
copy /y "requirements.txt" ".venv\jarvis-requirements.txt" >nul || goto failed
:configure
if exist ".env" goto accounts
copy /-y ".env.example" ".env" >nul || goto failed
:accounts
if exist "data\operators_auth.json" goto launch
echo Create your local owner account.
"%PYTHON%" set_operator_pin.py || goto failed
:launch
echo Opening http://127.0.0.1:5000/ after startup. Leave this window open.
"%PYTHON%" launcher.py dashboard --open-browser || goto failed
exit /b 0
:failed
echo JARVIS could not start. Check the message above and make sure Python 3.12 is installed.
pause
exit /b 1
