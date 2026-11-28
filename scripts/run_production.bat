@echo off
cd /d "%~dp0.."
if exist venv\Scripts\activate.bat (call venv\Scripts\activate.bat) else if exist .venv\Scripts\activate.bat (call .venv\Scripts\activate.bat) else (echo Khong thay moi truong ao venv hoac .venv. Hay chay scripts\01_setup.bat & exit /b 1)
REM Gunicorn khong chay tren Windows, dung Waitress
python manage.py collectstatic --noinput
waitress-serve --listen=127.0.0.1:8000 config.wsgi:application
