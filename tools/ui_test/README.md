# Kiểm thử giao diện trang giải toán (jsdom)

Công cụ tùy chọn (cần Node.js 18 trở lên), **chỉ dùng với CSDL phát triển**. Nó nạp trang `/` vào jsdom (mô phỏng trình duyệt, không phải trình duyệt thật), lần lượt chọn từng dạng bài, điền từng ví dụ có sẵn, bấm "Giải" qua máy chủ Django thật và kiểm tra kết quả hiển thị; sau đó đăng nhập, lưu bài và mở lại bài từ lịch sử.

```
cd tools/ui_test && npm install
# Terminal khác, tại thư mục gốc project (CSDL phát triển):
python manage.py migrate && python manage.py seed_course
python manage.py shell -c "from accounts.models import User; User.objects.create_user('ui_test', password='ui-test-pw-1', role='student')"
python manage.py runserver 8790
# Quay lại:
node ui_test.js http://127.0.0.1:8790
```
Kết quả mong đợi: `36/36` ví dụ đạt kiểm chứng (13 dạng bài), lỗi nhập hiển thị tiếng Việt, ô nhập đổi theo phép toán, lưu bài, mở lại từ lịch sử với cùng số bước, và có gợi ý minh họa.
Không dùng tài khoản `ui_test` ở môi trường thật.

## Kiểm thử trong trình duyệt thật (Playwright + Chromium)
Cần: `pip install playwright` và `playwright install chromium` (công cụ phát triển tùy chọn).

- `browser_layout_test.py <địa_chỉ> [thư_mục_ảnh]`: bố cục trang Trực quan hóa (6 mẫu × 4 cỡ màn hình), đo hình học để phát hiện chồng lấn, tràn ngang, nhãn bị cắt; thử Chạy/Dừng, thanh trượt, chú giải.
- `browser_classroom_test.py <địa_chỉ> [thư_mục_ảnh]`: toàn bộ quy trình lớp học qua giao diện, đóng vai giảng viên rồi sinh viên (tạo lớp, thêm sinh viên, mở chương, soạn và xuất bản bài kiểm tra, đăng nhập lần đầu và đổi mật khẩu, làm bài, xem kết quả, tải CSV), có ảnh chụp từng bước. Cần CSDL thử đã có: `seed_course`, một học kỳ (`Semester`) và tài khoản giảng viên `e2e_gv` / `e2e-pass-1` (vai trò giảng viên, `is_staff`).
- `validate_figures.js`: kiểm tra dữ liệu hình bằng `Plotly.validate` và dựng thật `newPlot`/`animate` (xem `export_viz_figures`).
