# Triển khai trên Render với PostgreSQL miễn phí

## 1. Phiên bản nên dùng

| Thành phần | Chọn | Lý do |
|---|---|---|
| PostgreSQL (Render) | **16** (Render cho chọn 13–18, mặc định 18) | Đã kiểm thử đầy đủ trên PostgreSQL 16.15. Django 5.2 yêu cầu từ 14 trở lên. Bản 17 và 18 chưa được kiểm thử trong môi trường của tôi |
| Python | **3.12** (đặt `PYTHON_VERSION=3.12.11`) | Unfold cần 3.12 trở lên; Django 5.2 hỗ trợ đến 3.13; trùng bản bạn đang dùng ở máy |
| Django | **5.2 LTS** | Hỗ trợ dài hạn; chạy được cả MySQL 8.0 ở máy Khoa lẫn PostgreSQL trên Render |
| Trình điều khiển CSDL | `psycopg[binary]` 3.x | Cài bằng wheel, không cần trình biên dịch trên Render |
| Máy chủ | Gunicorn (1 tiến trình, 4 luồng) | Đo thực tế một tiến trình khoảng 125–130 MB RSS, an toàn với giới hạn 512 MB của gói Free |

## 2. Giới hạn của gói Free cần biết (theo tài liệu Render)

1. **PostgreSQL Free hết hạn sau 30 ngày**, có thêm 14 ngày gia hạn để nâng cấp, sau đó **bị xóa cùng toàn bộ dữ liệu**. Dung lượng cố định 1 GB, **không có sao lưu**, chỉ một CSDL Free cho mỗi workspace.
   Hệ quả: gói Free phù hợp để chạy thử và demo, **không phù hợp lưu dữ liệu thực nghiệm kéo dài đến tháng 12**. Khi bắt đầu thực nghiệm hãy nâng CSDL lên gói trả phí (nâng cấp tại chỗ, không mất dữ liệu) hoặc dùng dịch vụ PostgreSQL ngoài có gói miễn phí không hết hạn (cần bạn tự đánh giá), rồi chỉ cần đổi `DATABASE_URL`.
2. **Dịch vụ web ngủ sau 15 phút không có truy cập**; lần truy cập đầu sau đó chậm vài chục giây.
3. **RAM 512 MB; hệ thống tệp tạm thời:** tệp tải lên (ví dụ học liệu PDF) sẽ mất khi triển khai lại hoặc khởi động lại. Hiện nên dùng học liệu dạng liên kết hoặc văn bản; muốn lưu tệp cần dịch vụ lưu trữ ngoài (chưa cài).
4. **Không có worker nền miễn phí:** Celery chạy chế độ đồng bộ (`CELERY_TASK_ALWAYS_EAGER=1`); mỗi bài vẫn được giới hạn thời gian bằng tiến trình con.
5. Không dựa vào Shell của Render để tạo tài khoản: dự án tự tạo quản trị viên khi build.

## 3. Các bước triển khai
1. Đưa mã nguồn lên một kho GitHub (kho riêng tư cũng được). Đã có `.gitignore` (không đưa `.env`, `venv`, dữ liệu lên) và `.gitattributes` (giữ dấu xuống dòng LF cho `build.sh`).
2. Trong Render: **New → Blueprint**, chọn kho. Render đọc `render.yaml` và tạo một CSDL PostgreSQL 16 (Free) cùng một dịch vụ web (Free).
3. Khi được hỏi, nhập `DJANGO_SUPERUSER_PASSWORD` (mật khẩu mạnh); `DJANGO_SUPERUSER_EMAIL` và `SOLVER_EMBED_ORIGINS` có thể để trống.
4. Chờ build xong. `build.sh` thực hiện: cài gói, gom tệp tĩnh, `migrate`, tạo bảng cache, nạp dữ liệu học phần CB003, tạo nhóm quyền, tạo quản trị viên.
5. Mở `https://<tên-dịch-vụ>.onrender.com/admin/`, đăng nhập bằng `admin` và mật khẩu vừa nhập. Kiểm tra `/healthz/full` phải báo `ok` (CSDL PostgreSQL, cache, Celery chế độ eager).
6. Cần tài khoản mẫu: đặt biến `SEED_DEMO=1` rồi triển khai lại (mật khẩu hiện trong nhật ký build); sau đó xóa biến và các tài khoản mẫu.

Nếu Render báo lỗi ở `render.yaml` (ví dụ khóa `postgresMajorVersion` hoặc giá trị `PYTHON_VERSION`), tạo CSDL và dịch vụ thủ công trong Dashboard với cùng thông số, rồi khai báo các biến môi trường như trong tệp.

## 4. Sao lưu và chuyển CSDL (thay cho sao lưu tự động không có ở gói Free)
Trên máy của bạn (đã cài project), dùng địa chỉ kết nối **bên ngoài** (External Database URL) trong trang CSDL của Render:
```
# PowerShell
$env:DATABASE_URL = "postgresql://USER:MATKHAU@HOST.render.com/ctut_linalg?sslmode=require"
python manage.py dumpdata --natural-foreign --natural-primary --exclude contenttypes --exclude auth.permission --exclude admin.logentry --exclude sessions --indent 1 -o backup.json
```
Khôi phục vào một CSDL mới (Render hoặc nơi khác): đặt `DATABASE_URL` trỏ tới CSDL mới, chạy `python manage.py migrate` rồi `python manage.py loaddata backup.json`.
Đã kiểm thử đường này giữa hai CSDL PostgreSQL: tài khoản, mật khẩu, nhóm quyền, học phần, lời giải và từng bước đều khớp số lượng. Tệp sao lưu chứa dữ liệu cá nhân, không đưa lên GitHub (đã nằm trong `.gitignore`).
Nên sao lưu định kỳ (ít nhất mỗi tuần khi đang thực nghiệm).

## 5. Máy phát triển và máy Khoa vẫn dùng MySQL
Không bị ảnh hưởng: `pip install -r requirements-mysql.txt` (gồm `mysqlclient`), `DB_ENGINE=mysql` trong `.env`. Chỉ khi có biến `DATABASE_URL` thì dự án dùng PostgreSQL.

## 6. Đã sửa trong mã nguồn
- `config/settings.py`: đọc `DATABASE_URL`; tự thêm tên miền Render vào `ALLOWED_HOSTS` và `CSRF_TRUSTED_ORIGINS`; nhận biết HTTPS qua proxy; WhiteNoise nén và băm tên tệp tĩnh; cache dùng chung bằng bảng CSDL (`CACHE_BACKEND=database`).
- `requirements.txt` bỏ `mysqlclient` (Render không có thư viện C để biên dịch); thêm `psycopg`, `dj-database-url`; tách `requirements-mysql.txt`.
- `build.sh`, `render.yaml`, lệnh `ensure_superuser`, `.gitignore`, `.gitattributes`.
- Kết quả tác vụ giải bài chạy đồng bộ được lưu vào cache dùng chung, để mọi tiến trình đều đọc được.
- `/healthz/full` hiểu chế độ đồng bộ và hiển thị phiên bản PostgreSQL.
- **Lỗi tìm thấy nhờ chạy trên PostgreSQL:** bảng điều khiển tính trung bình trên cột đúng/sai (MySQL, SQLite cho qua, PostgreSQL từ chối) và tín hiệu tạo hồ sơ chạy cả khi nạp bản sao lưu (làm `loaddata` lỗi trùng khóa). Cả hai đã sửa và có kiểm thử.

## 7. Đã kiểm thử và chưa kiểm thử
Đã kiểm thử (Linux, Python 3.12, PostgreSQL 16.15): toàn bộ bộ kiểm thử; mô phỏng triển khai Render (`build.sh`, Gunicorn, WhiteNoise, chế độ DEBUG tắt, tên miền Render): trang sức khỏe, chặn tên miền lạ, tệp tĩnh Unfold, đăng nhập quản trị, đăng nhập sinh viên, giải bài đồng bộ đọc đúng từ hai tiến trình, lịch sử lưu vào PostgreSQL; sao lưu và khôi phục.
**Chưa kiểm thử:** chính nền tảng Render (đọc `render.yaml`, gói Free thật, thời gian khởi động nguội), PostgreSQL 17/18, Windows. Nếu build trên Render lỗi, gửi nguyên văn nhật ký build.

## 8. Bổ sung cho Module 2 (trực quan hóa)
- Plotly.js nằm trong dự án (`visualization/static/visualization/`), được `collectstatic` và WhiteNoise phục vụ; không cần CDN.
- **`TRUSTED_PROXY_COUNT=1`** (đã đặt trong `render.yaml`): Render có một proxy phía trước, biến này giúp giới hạn tần suất tính đúng theo từng người dùng thay vì theo địa chỉ của proxy. Sau khi triển khai, mở `/healthz/full` và kiểm tra `client_ip_seen` là địa chỉ IP của chính bạn; nếu thấy một địa chỉ lạ dùng chung, thử đặt `TRUSTED_PROXY_COUNT=2`.
- `VIZ_RATE_LIMIT_PER_MIN` (mặc định 3000): giới hạn số yêu cầu dựng hình mỗi phút, theo tài khoản nếu đã đăng nhập, theo IP nếu chưa.
- Chạy lại `python manage.py seed_course` để nạp 6 mẫu trực quan hóa vào CSDL (không cần `migrate`).
- Lưu ý gói Free: dịch vụ ngủ sau 15 phút không truy cập nên lần mở trang đầu tiên (và lần dựng hình đầu tiên) sẽ chậm.
