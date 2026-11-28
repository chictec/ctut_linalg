-- Chạy bằng tài khoản root của MySQL:  mysql -u root -p < scripts\setup_mysql.sql
-- Nhớ đổi mật khẩu DOI_MAT_KHAU (cùng giá trị với DB_PASSWORD trong .env).
CREATE DATABASE IF NOT EXISTS ctut_linalg CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'ctut'@'localhost' IDENTIFIED BY 'DOI_MAT_KHAU';
CREATE USER IF NOT EXISTS 'ctut'@'127.0.0.1' IDENTIFIED BY 'DOI_MAT_KHAU';
GRANT ALL PRIVILEGES ON ctut_linalg.* TO 'ctut'@'localhost';
GRANT ALL PRIVILEGES ON ctut_linalg.* TO 'ctut'@'127.0.0.1';
-- CSDL tạm mà "manage.py test" tự tạo và xóa
GRANT ALL PRIVILEGES ON `test\_ctut\_linalg`.* TO 'ctut'@'localhost';
GRANT ALL PRIVILEGES ON `test\_ctut\_linalg`.* TO 'ctut'@'127.0.0.1';
FLUSH PRIVILEGES;
