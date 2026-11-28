@echo off
REM Chạy một lần trong thư mục gốc của project (Python 3.10 - 3.13). Dùng venv hoặc .venv nếu đã có.
cd /d "%~dp0.."
if not exist venv\Scripts\activate.bat if not exist .venv\Scripts\activate.bat (python -m venv .venv)
if exist venv\Scripts\activate.bat (call venv\Scripts\activate.bat) else (call .venv\Scripts\activate.bat)
python -m pip install --upgrade pip
pip install -r requirements-mysql.txt
if not exist .env (copy .env.example .env & echo Da tao .env - hay mo va sua DB_PASSWORD va cac gia tri khac)
echo Xong. Buoc tiep: tao CSDL bang scripts\setup_mysql.sql, roi chay scripts\02_migrate_seed.bat
