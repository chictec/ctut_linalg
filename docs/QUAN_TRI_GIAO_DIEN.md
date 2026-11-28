# Trang quản trị (Django admin) – lựa chọn giao diện và thiết kế theo vai trò

## 1. Lựa chọn giao diện

| Tiêu chí | Unfold | Jazzmin | Grappelli | Mặc định |
|---|---|---|---|---|
| Phiên bản đã kiểm thử | 0.108.0 | 3.0.5 | không thử | Django 5.2.17 |
| Python | 3.12 trở lên | 3.10 trở lên | – | theo Django |
| Django khai báo hỗ trợ | 5.2, 6.0, 6.1 | 4.2 đến 6.0 | – | – |
| Nền tảng giao diện | Tailwind, chế độ sáng/tối | AdminLTE/Bootstrap | giao diện cổ điển | cơ bản |
| Thanh bên có quyền theo từng mục | có | một phần (theo app/model) | không | không |
| Bảng điều khiển (thẻ số liệu, biểu đồ) | có sẵn thành phần | tự dựng | không | không |
| Nhịp phát hành (theo nguồn công khai) | rất đều | chậm hơn (lần đẩy mã cuối 3/2026, 142 vấn đề mở) | ít (3 bản/12 tháng) | theo Django |

**Chọn Unfold làm mặc định** vì dự án có 65 bảng, ba nhóm người dùng khác quyền, cần thanh bên chỉ hiện mục được phép và bảng điều khiển riêng theo vai trò. Jazzmin vẫn dùng được: đặt `ADMIN_THEME=jazzmin` trong `.env` (cấu hình nằm sẵn trong `config/settings.py`). Chế độ `default` là giao diện Django gốc.
Đánh đổi của Unfold: bắt buộc Python 3.12 trở lên; phát hành nhanh nên cần ghim phiên bản; ứng dụng admin bên thứ ba cần có tích hợp riêng.

## 2. Thiết kế theo vai trò
| Vai trò | Vào bằng | Thấy gì |
|---|---|---|
| Quản trị viên | tài khoản superuser | Toàn bộ menu; bảng điều khiển 6 thẻ số liệu, biểu đồ lượt giải toán 14 ngày, học liệu chờ duyệt; duyệt học liệu hàng loạt |
| Giảng viên | `is_staff` + nhóm quyền "Giảng viên" | Học phần/chủ đề (chỉ xem), bài học, học liệu, ngân hàng câu hỏi, câu hỏi, bài kiểm tra của mình; lớp học phần của mình; kết quả, tiến độ sinh viên của lớp mình (chỉ xem). Bảng điều khiển 5 thẻ về lớp của mình |
| Nhóm nghiên cứu | giảng viên có thêm nhóm "Nhóm nghiên cứu" | Thêm nhóm Thực nghiệm sư phạm: thực nghiệm, nhóm, người tham gia (mã ẩn danh), pre/post-test, khảo sát, phản hồi, nhật ký xuất dữ liệu |
| Sinh viên | không | Không vào trang quản trị |

Cấp quyền: `python manage.py setup_admin_groups` tạo hai nhóm quyền; sau đó trong Tài khoản chọn người dùng và dùng hành động "Cấp quyền đăng nhập trang quản trị cho giảng viên" hoặc "Thêm vào nhóm nghiên cứu".

## 3. Các cơ chế kiểm soát đã cài
- **Phạm vi dữ liệu:** giảng viên chỉ thấy lớp học phần, đăng ký lớp, bài kiểm tra, lượt làm bài, tiến độ của lớp mình, và câu hỏi/học liệu/bài học do mình tạo.
- **Người tạo tự gán:** trường người tạo bị ẩn với giảng viên và tự lấy từ tài khoản đăng nhập, nên không gán hộ người khác được.
- **Duyệt học liệu:** giảng viên chỉ chọn Nháp hoặc Chờ duyệt; Đã duyệt do quản trị viên đặt; học liệu đã duyệt thì giảng viên không sửa trạng thái.
- **Dữ liệu nhật ký và kết quả:** chỉ xem (lời giải, nhật ký giải toán, hội thoại AI, lượt gọi AI, lượt làm bài).
- **Không cấp cho giảng viên:** tài khoản, lời giải và hội thoại AI của sinh viên, dữ liệu thực nghiệm (trừ nhóm nghiên cứu).
- Quy tắc khi thêm model mới: nếu cấp quyền cho giảng viên thì phải khai báo `scope_lookups` hoặc chắc chắn bảng đó không chứa dữ liệu cá nhân.

## 4. Lưu ý kỹ thuật
- Bảng điều khiển đếm theo ngày bằng Python, không dùng hàm ngày của MySQL, vì hàm này trả về rỗng khi chưa nạp bảng múi giờ (thường gặp trên MySQL cài ở Windows).
- Unfold in tiêu đề cả nhóm menu rỗng nhưng ẩn bằng CSS; không có liên kết nào dẫn tới dữ liệu ngoài quyền (đã kiểm thử).
- Khi triển khai: chạy `python manage.py collectstatic` để phục vụ tệp tĩnh của Unfold.
- Chưa xem giao diện trên trình duyệt thật: các kiểm thử xác nhận trang hiển thị, quyền, thanh bên và dữ liệu thẻ số liệu, nhưng chưa xác nhận biểu đồ và bố cục thị giác.
