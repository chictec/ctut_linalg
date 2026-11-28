# Đối chiếu phiên bản và hướng dẫn chạy trên Windows + PyCharm Community

## 1. Kết quả kiểm tra phiên bản của bạn

| Thành phần | Của bạn | Kết luận |
|---|---|---|
| MySQL | 8.0.43 | Chạy được với Django 5.2. **Không chạy được với Django 6.1.1.** MySQL 8.0 đã hết hỗ trợ từ tháng 4/2026 (theo tài liệu Django 6.1), nên về lâu dài nên nâng lên 8.4 LTS |
| Django | 6.1.1 | **Không tương thích với MySQL 8.0.** Django 6.1 bỏ hỗ trợ MySQL dưới 8.4 và báo lỗi `MySQL 8.4 or later is required` (đã tái hiện đúng lỗi này với MySQL 8.0.46) |
| Celery | 5.5.3 | Giữ nguyên, đã kiểm thử. Celery không hỗ trợ chính thức Windows (xem mục 3) |
| Redis | 8.2.2 | Dùng được qua redis-py 5.2.1. Môi trường thử dùng Redis của Ubuntu, chưa thử đúng bản 8.2.2 |
| PyCharm Community | 2025.2 | Không có hỗ trợ Django riêng (chỉ có ở bản Professional): chạy mọi lệnh như script Python thường |
| Python | chưa biết | Django 5.2 hỗ trợ 3.10–3.13; Django 6.1 cần 3.12–3.14. Khuyến nghị **Python 3.12 hoặc 3.13** (mysqlclient có sẵn wheel Windows cho 3.10–3.13) |

**Lựa chọn đã áp dụng trong project: Django 5.2 LTS** (hỗ trợ đến 2028), giữ MySQL 8.0.43 và Celery 5.5.3 hiện có. Cách này chỉ đổi một gói và không động đến CSDL.

**Phương án thay thế** nếu muốn giữ Django 6.1.1: nâng MySQL lên 8.4 LTS (cần sao lưu và nâng cấp máy chủ MySQL; Python phải là 3.12–3.14). Mã nguồn project đã chạy với Django 6.1.1 trên SQLite ở các lượt trước, nhưng chưa kiểm thử Django 6.1.1 + MySQL 8.4 vì môi trường thử không có MySQL 8.4.

## 2. Các bước thiết lập (PowerShell hoặc Terminal của PyCharm)

1. Mở thư mục project trong PyCharm (File → Open), tạo interpreter mới dạng Virtualenv (Python 3.12/3.13); thư mục tên `venv` hay `.venv` đều được, các tệp `scripts\*.bat` tự nhận.
2. Mở Terminal của PyCharm:
   ```
   pip install -r requirements-mysql.txt
   ```
   Lệnh này tự cài Django 5.2.x. Nếu môi trường cũ đang có Django 6.1.1, pip sẽ hạ xuống 5.2. (Hoặc chạy `scripts\01_setup.bat`.)
3. **Bắt buộc:** sao chép `.env.example` thành `.env` (`copy .env.example .env`), đặt trong thư mục gốc project (cùng cấp `manage.py`), rồi sửa `DB_PASSWORD`. PyCharm không cần cấu hình biến môi trường: project tự nạp `.env`. Nếu thiếu `.env` hoặc thiếu gói `python-dotenv`, lệnh `manage.py` sẽ báo đúng nguyên nhân.
4. Tạo CSDL: sửa mật khẩu trong `scripts\setup_mysql.sql` (thay `DOI_MAT_KHAU`) rồi chạy
   `mysql -u root -p < scripts\setup_mysql.sql`
5. `python manage.py migrate` rồi `python manage.py seed_course --demo` (hoặc `scripts\02_migrate_seed.bat`).
6. Chạy kiểm thử: `python manage.py test` (hoặc `scripts\run_tests.bat`). Kỳ vọng: 80 kiểm thử đạt.
7. Chạy hệ thống, mở **hai cửa sổ Terminal**:
   - Web: `python manage.py runserver 8000`
   - Worker: `celery -A config worker -l info` (project tự chọn pool `threads`, 4 luồng trên Windows)
8. Kiểm tra: mở `http://127.0.0.1:8000/healthz/full`, kết quả phải báo `ok` cho `database`, `cache`, `celery_workers`.

Tạo cấu hình chạy trong PyCharm Community (không có sẵn mẫu Django): Run → Edit Configurations → Add → Python; chọn *Script path* = `manage.py` với *Parameters* = `runserver 8000`; thêm một cấu hình nữa chọn *Module name* = `celery` với *Parameters* = `-A config worker -l info`.

## 3. Lưu ý riêng của Windows
- **Celery:** pool mặc định `prefork` không chạy ổn trên Windows. Project tự dùng pool `threads` (đổi bằng `CELERY_WORKER_POOL`, `CELERY_WORKER_CONCURRENCY` trong `.env`).
- **Giới hạn thời gian giải bài:** ở pool `threads` và `solo`, giới hạn thời gian của Celery không có hiệu lực. Vì vậy trên Windows mỗi bài được giải trong một tiến trình Python con có hạn 30 giây (`SOLVER_TASK_SOFT_LIMIT`); quá hạn thì tiến trình con bị kết thúc và sinh viên nhận thông báo. Đã kiểm thử đường này (kể cả tiếng Việt có dấu qua tiến trình con). Chi phí: mỗi bài nền tốn thêm khoảng 1–2 giây khởi động Python/SymPy.
- **Máy chủ sản xuất:** Gunicorn không chạy trên Windows; dùng `waitress-serve --listen=127.0.0.1:8000 config.wsgi:application` (`scripts\run_production.bat`), đặt sau IIS hoặc Nginx; `DJANGO_DEBUG=0` kèm `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`.
- **Redis trên Windows:** Redis không phát hành chính thức cho Windows. Hãy xác nhận bản 8.2.2 của bạn chạy qua WSL, Docker hay bản dựng khác; chỉ cần đúng cổng 6379. Nếu Redis có mật khẩu: `REDIS_URL=redis://:matkhau@127.0.0.1:6379/0`.
- **Cài `mysqlclient`:** trên Windows pip lấy sẵn wheel (không cần trình biên dịch) với Python 3.10–3.13.

## 4. Đã kiểm thử và chưa kiểm thử
Đã kiểm thử (Linux, Python 3.12.3): MySQL 8.0.46 thật, Django 5.2.17, Celery 5.5.3, kombu 5.5.4, redis-py 5.2.1, mysqlclient 2.3.0: 80 kiểm thử đạt; chạy thật worker pool `threads` với tiến trình con, giải đồng thời 4 bài trong 3 giây, bài lỗi nhập tiếng Việt trả thông báo đúng, lịch sử lời giải ghi đủ.
**Chưa kiểm thử:** hệ điều hành Windows thật (các lệnh `.bat`, đường dẫn, PyCharm), MySQL 8.0.43 (thử trên 8.0.46 cùng dòng), Redis 8.2.2, Python 3.13, Django 6.1.1 với MySQL 8.4. Nếu gặp lỗi trên máy bạn, hãy gửi nguyên văn thông báo lỗi.

## 5. Lỗi thường gặp
| Thông báo | Nguyên nhân và cách xử lý |
|---|---|
| `Thiếu DJANGO_SECRET_KEY ... Không tìm thấy tệp ...\.env` | Chưa có `.env`: chạy `copy .env.example .env` trong thư mục có `manage.py` |
| `... Gói python-dotenv chưa được cài` | Chạy `pip install -r requirements-mysql.txt` trong đúng môi trường ảo đang bật |
| `MySQL 8.4 or later is required` | Đang dùng Django 6.x với MySQL 8.0: chạy `pip install -r requirements-mysql.txt` để về Django 5.2 |
| `Access denied for user 'ctut'` | Sai `DB_PASSWORD` hoặc chưa chạy `scripts\setup_mysql.sql` |
| `Error 10061 / Connection refused` (Redis) | Redis chưa chạy hoặc sai `REDIS_URL` |
| `Database returned an invalid datetime value. Are time zone definitions for your database installed?` | MySQL chưa nạp bảng múi giờ (mặc định trên Windows) nên không đổi được múi giờ trong câu lệnh. Từ phiên bản 0.8.1 trang quản trị không còn dùng chức năng này. Nếu gặp lại ở chức năng khác có lọc theo ngày/tháng, nạp bảng múi giờ cho MySQL (xem bên dưới) |

### Nạp bảng múi giờ cho MySQL (tùy chọn)
Dự án đặt `TIME_ZONE = "Asia/Ho_Chi_Minh"` và lưu thời gian dạng UTC; các thao tác nhóm theo ngày/tháng trong câu lệnh SQL cần MySQL có bảng múi giờ. Theo tài liệu của MySQL:
- Windows: tải bộ bảng múi giờ (bản "POSIX standard") ở trang tải xuống của MySQL, giải nén, rồi chạy `mysql -u root -p mysql < tên_tệp.sql`.
- Linux: `mysql_tzinfo_to_sql /usr/share/zoneinfo | mysql -u root -p mysql`.
Sau khi nạp, khởi động lại MySQL. Việc này không bắt buộc với dự án hiện tại.
