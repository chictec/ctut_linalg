# Module 1 – thiết kế cơ bản đã hoàn tất và tiền đề cho Module 2

## 1. Mục tiêu chức năng (Module 1)
Nhận bài toán ĐSTT → phân loại → chuẩn hóa → giải bằng SymPy → sinh các bước có giải thích → kiểm chứng độc lập → hiển thị và lưu lịch sử. Sáu dạng bài: định thức, nghịch đảo, hạng, hệ phương trình (Gauss–Jordan, Cramer), độc lập tuyến tính/cơ sở/số chiều, trị riêng/chéo hóa.

## 2. Kiến trúc và luồng dữ liệu
```
Trình duyệt / iframe WordPress
   │  POST /api/solve/                 (đồng bộ, bài nhẹ)
   │  POST /api/solve/async/ → task_id (bài nặng)  →  GET /api/solve/status/<id>/
   ▼
Django (view) ── giới hạn tần suất (Redis) ──► solver.engine.solve()  [thuần SymPy/NumPy, không phụ thuộc Django]
   │                                              │
   │  đã đăng nhập: persist_solution()            └─ Celery worker (solve_task, giới hạn thời gian 30 s) ◄─ Redis (broker, kết quả)
   ▼
MySQL: Problem → Solution → SolutionStep, SolutionVerification;  SolveLog (thống kê, không chứa đề bài);  LearningActivity(SOLVE)
```
Quyết định: lõi toán tách khỏi Django (kiểm thử độc lập, Module 2–3 gọi lại); Celery chỉ dùng cho tác vụ có thể nặng; Redis dùng cả cho hàng đợi và cache giới hạn tần suất (bộ nhớ cục bộ không đúng khi chạy nhiều worker Gunicorn).

## 3. API đã sẵn (hợp đồng cho giao diện và các module sau)
| Phương thức và đường dẫn | Quyền | Chức năng |
|---|---|---|
| `POST /api/solve/` | công khai (có giới hạn tần suất) | giải đồng bộ; đã đăng nhập thì lưu và trả `solution_id` |
| `POST /api/solve/async/`, `GET /api/solve/status/<id>/` | như trên; chỉ chủ tác vụ đọc được kết quả | giải nền qua Celery |
| `GET /api/v1/solutions/`, `?saved=1` | đã đăng nhập, chỉ dữ liệu của mình | lịch sử lời giải |
| `GET/PATCH /api/v1/solutions/<id>/` | như trên | chi tiết đủ bước và kiểm chứng; PATCH chỉ đổi `is_saved`, `note` |
| `GET /api/v1/topics/`, `/api/v1/me/` | đã đăng nhập | danh mục chủ đề, thông tin người dùng |
| `GET /healthz/full` | công khai | kiểm tra MySQL, Redis, worker Celery (503 nếu thiếu thành phần) |

## 4. Cơ sở dữ liệu
65 bảng nghiệp vụ (xem `DATA_DICTIONARY.md`, `ERD.mmd`), 74 bảng gồm cả bảng của Django; toàn bộ InnoDB, `utf8mb4_unicode_ci`. Dữ liệu nền nạp bằng `python manage.py seed_course`.

## 5. Kiểm thử đã thực hiện (80 kiểm thử đạt, MySQL 8.0.46 + Django 5.2 + Celery 5.5.3)
- Toán học: ca mẫu, ca biên, hơn 200 ma trận ngẫu nhiên đối chiếu NumPy.
- Phân quyền ba nhóm, truy cập chéo vai trò, ràng buộc CSDL, thiết kế thực nghiệm.
- Lưu và chạy lại lời giải; API lịch sử (chỉ đọc dữ liệu của mình); tác vụ nền; tương thích utf8mb4 và cột JSON.
- Chạy thật: MySQL 8.0.46 + Redis + worker Celery (pool `threads`, tiến trình con), giải đồng thời 4 bài bằng tài khoản đăng nhập, đọc lại qua API lịch sử.

**Chưa kiểm thử:** hệ điều hành Windows thật, Redis 8.2.2, tải đồng thời, giao diện trên trình duyệt.

## 6. Tiền đề cho Module 2 (trực quan hóa)
Đã có:
- **Bảng dữ liệu:** `VizTemplate` (mẫu), `Visualization` (đầu vào, tham số, thư viện, tệp/URL kết quả), `VizSession` (tương tác, thời lượng).
- **Hợp đồng tham số:** 6 mẫu (vector, không gian sinh, đường/mặt phẳng, biến đổi tuyến tính, trị riêng, định thức–diện tích) đã nạp `param_schema` và `default_params`; kiểm thử bảo đảm hai trường này khớp khóa. Giao diện Module 2 có thể dựng điều khiển trực tiếp từ `param_schema`.
- **Hạ tầng:** Celery để dựng hình nặng, Redis, mẫu API (DRF) và phân quyền, `LearningActivity` (`VIEW_VISUAL`) để ghi hoạt động, chủ đề đã gắn với mẫu.
- **Liên kết với Module 1:** lời giải trị riêng, hệ phương trình, độc lập tuyến tính có thể truyền ma trận/vector sang mẫu tương ứng.

Cần làm trong Module 2: `visualization/engine/` (dựng dữ liệu hình từ tham số, kiểm tra tham số), API `GET /api/v1/viz/templates/`, `POST /api/v1/viz/render/`, tác vụ `render_visualization`, giao diện tương tác, kiểm thử tính đúng hình học (ví dụ định thức bằng diện tích hình bình hành).
