@echo off
cd /d "%~dp0.."
if exist venv\Scripts\activate.bat (call venv\Scripts\activate.bat) else if exist .venv\Scripts\activate.bat (call .venv\Scripts\activate.bat) else (echo Khong thay moi truong ao venv hoac .venv. Hay chay scripts\01_setup.bat & exit /b 1)
REM Pool va concurrency do config/settings.py chon (Windows: threads, 4)
celery -A config worker -l info
