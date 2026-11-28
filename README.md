# Module 1 – Giải Đại số tuyến tính từng bước (Django + SymPy)

Đề tài NCKH cấp cơ sở 2026: *Nghiên cứu tích hợp công cụ AI hỗ trợ giảng dạy và học tập học phần Đại số tuyến tính tại CTUT*.

## Phạm vi hiện tại (phiên bản 0.1)
| Dạng bài | Phương pháp hiển thị | Kiểm chứng độc lập |
|---|---|---|
| Định thức | công thức cấp 2, Sarrus, khai triển Laplace, tam giác hóa | SymPy, NumPy, det(Aᵀ) |
| Ma trận nghịch đảo | Gauss–Jordan trên [A\|I] | A·A⁻¹=I, SymPy, NumPy |
| Hạng | bậc thang | SymPy, NumPy, rank(Aᵀ) |
| Hệ phương trình | Gauss–Jordan (vô nghiệm / duy nhất / vô số nghiệm, Kronecker–Capelli), Cramer | thế nghiệm, linsolve, lstsq |
| Độc lập tuyến tính, cơ sở, số chiều | biến đổi sơ cấp trên ma trận cột | rank, định thức (k=n) |
| Trị riêng, vector riêng, chéo hóa | đa thức đặc trưng, không gian riêng, P⁻¹AP=D | A·v=λv, charpoly, eigvals |

**Chưa có (kế hoạch):** giải và biện luận hệ chứa tham số, phép toán ma trận (cộng/nhân/lũy thừa), tọa độ theo cơ sở, ma trận của phép biến đổi tuyến tính, đưa dạng toàn phương về chính tắc, tích hợp LLM (Module 3).
**Giới hạn đã biết:** trị riêng chỉ có lời giải chính xác khi đa thức đặc trưng phân tích được trên ℚ thành nhân tử bậc ≤ 2 và cấp ma trận ≤ 4; ngoài phạm vi, hệ thống nói rõ và chỉ cho giá trị gần đúng. Số thập phân dùng dấu chấm.

## Chạy thử trên máy (Windows hoặc Linux)
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate      Linux: source .venv/bin/activate
pip install -r requirements.txt
export DJANGO_DEBUG=1          # Windows PowerShell: $env:DJANGO_DEBUG="1"
python manage.py migrate
python manage.py seed_course --demo   # nạp CB003, CLO, chương/mục + tài khoản mẫu
python manage.py test          # 63 kiểm thử
python manage.py runserver
```
Mở http://127.0.0.1:8000/ . Tạo tài khoản quản trị: `python manage.py createsuperuser`, xem nhật ký tại `/admin/`.

## Kiến trúc
```
config/            cấu hình Django (đọc biến môi trường, không hard-code)
solver/engine/     LÕI TOÁN – thuần Python/SymPy, không phụ thuộc Django
  core.py          Step, Solution, Check; tiện ích LaTeX
  rowops.py        biến đổi sơ cấp có ghi bước (dùng chung)
  parsing.py       phân tích đầu vào an toàn (không eval/sympify)
  determinant.py, matrix_ops.py, systems.py, eigen.py, independence.py
  __init__.py      solve(payload) – điểm vào duy nhất
solver/views.py    GET /  (giao diện), POST /api/solve/ (JSON), GET /healthz
solver/models.py   SolveLog – chỉ lưu dạng bài, thời gian, kết quả kiểm chứng (không lưu nội dung bài)
solver/middleware.py  CSP frame-ancestors + CORS theo danh sách origin cho phép
```
Quyết định kiến trúc: tách lõi toán khỏi Django để (1) kiểm thử độc lập, (2) tái dùng cho Module 2–3 hoặc Jupyter/Streamlit, (3) giao diện thay đổi mà không ảnh hưởng thuật toán.

## API
`POST /api/solve/` với JSON:
```json
{"type":"system","equations":"x+y+z=6\n2y+5z=-4\n2x+5y-z=27","method":"gauss"}
```
`type`: determinant | inverse | rank | system | independence | eigen. Với `system` có thể gửi `equations`, hoặc `matrix` + `vector`. Với `independence` gửi `vectors` (mỗi dòng một vector). Phản hồi: `{"ok":true,"solution":{steps[],answer_latex,checks[],verified,warnings[]}}`; lỗi nhập: HTTP 400 kèm `error`.

## Tích hợp website Khoa (WordPress)
WordPress chạy PHP nên **không thể chạy SymPy** trực tiếp; cách tích hợp là chạy Django như một dịch vụ riêng và nhúng vào WordPress:
1. Triển khai Django (mục dưới) tại một tên miền con, ví dụ `https://giaitoan.ctuet.edu.vn`.
2. Đặt `SOLVER_EMBED_ORIGINS=https://<tên-miền-website-khoa>` trong môi trường của Django.
3. Chép thư mục `wordpress-plugin/ctut-linalg` vào `wp-content/plugins/`, kích hoạt, nhập địa chỉ dịch vụ tại *Cài đặt → CTUT Đại số tuyến tính*.
4. Chèn shortcode `[ctut_linalg height="900"]` vào trang cần hiển thị.
(Phương án thay thế chỉ dùng liên kết đến dịch vụ nếu không muốn nhúng iframe.)

## Triển khai tại CTUT
- **Linux + Nginx + Gunicorn** (khuyến nghị): `gunicorn config.wsgi:application -b 127.0.0.1:8000 --workers 3 --timeout 60`, Nginx làm reverse proxy HTTPS. Đặt biến môi trường theo `.env.example`; chạy `python manage.py collectstatic`.
- **Docker**: `docker build -t ctut-linalg .` rồi `docker run -p 8000:8000 --env-file .env ctut-linalg` (không cần Kubernetes).
- **Windows Server**: dùng `waitress-serve --port=8000 config.wsgi:application` sau IIS/Nginx reverse proxy.
- Giữ `DJANGO_DEBUG=0` và `DJANGO_SECRET_KEY` bí mật ở môi trường production. Cơ sở dữ liệu mặc định SQLite đủ cho Module 1; chuyển PostgreSQL khi tích hợp kho học liệu và đánh giá (Module 3).

## Lưu ý nghiên cứu
`SolveLog` phục vụ phân tích tương tác nhưng chỉ nên dùng làm dữ liệu nghiên cứu khi đã thông báo và có sự đồng ý của sinh viên tham gia thực nghiệm. Việc có phần mềm là **sản phẩm**; đóng góp khoa học nằm ở mô hình tích hợp, kịch bản dạy học và kết quả thực nghiệm có đối chứng.

## Nền tảng cho Module 2 và 3 (phiên bản 0.11)
Ứng dụng Django: `accounts`, `courses`, `library`, `assessment`, `solver` (Module 1), `visualization` (Module 2), `tutor` (Module 3), `analytics`, `research`, `standardization`, `core`, `api` (DRF). 65 bảng, 3 lớp dữ liệu.
Vai trò giảng viên (lớp học, mở chương, kiểm tra theo chương): `docs/LOP_HOC_GIANG_VIEN.md`, trang `/lop-hoc/`. Module 2 (trực quan hóa 2D bằng Plotly.js): `docs/MODULE2_THIET_KE.md`, trang `/truc-quan/`. Các dạng bài của Module 1: `docs/MODULE1_CAC_DANG_BAI.md`. Cách tính và độ tin cậy của Module 1: `docs/MODULE1_DO_TIN_CAY.md`. Triển khai Render + PostgreSQL miễn phí: `docs/TRIEN_KHAI_RENDER.md` (`render.yaml`, `build.sh`). Trang quản trị `/admin/` (Unfold, đổi bằng `ADMIN_THEME`): xem `docs/QUAN_TRI_GIAO_DIEN.md`; tạo nhóm quyền bằng `python manage.py setup_admin_groups`; tạo quản trị viên bằng `python manage.py createsuperuser`. Cấu trúc 65 bảng dạng Excel (mỗi bảng một sheet): `docs/CSDL_65_Bang.xlsx` (sinh lại bằng `python manage.py export_excel`). Sơ đồ lớp: `docs/CSDL_SoDoLop.drawio` (mở bằng draw.io; sinh lại bằng `python manage.py export_drawio`). Tài liệu: `docs/THIET_KE_CSDL_VA_PHAN_QUYEN.md`, `docs/MODULE1_THIET_KE_CO_BAN_VA_TIEN_DE_MODULE2.md`, `docs/DATA_DICTIONARY.md`, `docs/ERD.mmd`.

### Chạy với MySQL, Redis/Celery trên Windows + PyCharm
Xem hướng dẫn chi tiết và bảng đối chiếu phiên bản tại `docs/PHIEN_BAN_VA_WINDOWS.md`. Tóm tắt:
```
pip install -r requirements-mysql.txt  # Django 5.2 LTS (tương thích MySQL 8.0), Celery 5.5.3, mysqlclient
copy .env.example .env                 # sửa DB_PASSWORD; project tự nạp .env
mysql -u root -p < scripts\setup_mysql.sql
python manage.py migrate
python manage.py seed_course --demo
python manage.py test                  # 299 kiểm thử
python manage.py runserver 8000        # cửa sổ 1
celery -A config worker -l info        # cửa sổ 2 (Windows tự dùng pool threads)
```
Kiểm tra sức khỏe: `http://127.0.0.1:8000/healthz/full`. Có sẵn các tệp `scripts\*.bat`; mẫu `systemd` (Linux) trong `deploy/`.
