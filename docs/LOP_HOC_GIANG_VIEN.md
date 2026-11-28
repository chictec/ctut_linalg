# Vai trò giảng viên: lớp học, mở chương và kiểm tra theo chương

Phiên bản 0.11. Trang `/lop-hoc/`. Mục đích: hỗ trợ **thực hành sư phạm** (giảng dạy xong từng chương thì mở chương cho sinh viên học và kiểm tra), đồng thời tạo dữ liệu thật cho thực nghiệm.

## 1. Quy trình sư phạm
| Bước | Giảng viên | Sinh viên |
|---|---|---|
| 1 | Tạo lớp (mã lớp, học kỳ, học phần) | |
| 2 | Dán danh sách `Mã SV, Họ tên, Email` → hệ thống tạo tài khoản (tên đăng nhập là mã SV) và ghi danh; tải hoặc in bảng mật khẩu tạm | Nhận mật khẩu tạm riêng từ giảng viên |
| 3 | | Đăng nhập lần đầu (chọn vai trò Sinh viên) → **bắt buộc đổi mật khẩu** |
| 4 | Giảng dạy trên lớp | |
| 5 | **Mở chương** vừa dạy xong | Thấy nội dung chương (các mục kiến thức, liên kết Giải toán từng bước và Trực quan hóa) |
| 6 | Tạo bài kiểm tra cho chương: đặt khung giờ, thời gian làm, số lượt, chính sách xem đáp án; thêm câu hỏi (viết mới hoặc chọn từ ngân hàng); xuất bản | Làm bài trong khung giờ (máy chủ tính giờ), nộp, xem điểm |
| 7 | Xem kết quả: điểm từng sinh viên, điểm trung bình, tỉ lệ đạt, **tỉ lệ làm đúng từng câu**, tải CSV | Xem đáp án theo chính sách của bài |
| 8 | Dựa vào tỉ lệ đúng từng câu để giảng lại nội dung yếu; mở chương tiếp theo | |

Chương chưa mở: sinh viên chỉ thấy tên chương (mờ), không thấy nội dung và không làm được bài của chương đó.

## 2. Phân quyền
| Chức năng | Chưa đăng nhập | Sinh viên | Giảng viên của lớp | Giảng viên khác | Quản trị viên |
|---|---|---|---|---|---|
| Xem danh sách lớp | chuyển tới đăng nhập | chỉ lớp mình được ghi danh | chỉ lớp mình phụ trách | không thấy lớp của người khác | tất cả |
| Tạo lớp, thêm/rút sinh viên, mở chương, soạn và xem kết quả bài kiểm tra | chuyển tới đăng nhập | 403 | được | **404** (không tiết lộ lớp có tồn tại) | được |
| Làm bài kiểm tra | chuyển tới đăng nhập | chỉ bài đã xuất bản của lớp mình và chương đã mở | không dùng | không dùng | không dùng |
| Xem kết quả một lượt làm | | chỉ lượt của chính mình | xem qua trang kết quả của lớp | | |

Mọi thao tác thay đổi dữ liệu dùng POST có CSRF; mọi đối tượng (sinh viên, chương, bài kiểm tra, câu hỏi) được tra cứu **qua lớp đang thao tác**, nên đổi mã trong đường dẫn không truy cập chéo được sang lớp khác.

## 3. Thay đổi dữ liệu (3 migration)
- `courses.SectionChapter`: trạng thái mở/đóng của từng chương theo từng lớp (duy nhất theo cặp lớp–chương).
- `assessment.Assessment`: thêm `chapter` (bài thuộc chương nào) và `show_answers` (không hiện / ngay sau khi nộp / sau khi đóng bài).
- `accounts.StudentProfile`: thêm `must_change_password`.

## 4. Quy tắc nghiệp vụ
**Tài khoản sinh viên do giảng viên tạo**
- Chỉ tạo tài khoản vai trò sinh viên; **không bao giờ** sửa hoặc ghi danh một tài khoản không phải sinh viên (giảng viên, quản trị) trùng mã.
- Sinh viên đã có tài khoản chỉ được ghi danh, giữ nguyên mật khẩu; khớp mã không phân biệt hoa thường, kể cả theo mã sinh viên trong hồ sơ.
- Mật khẩu tạm 10 ký tự ngẫu nhiên (`secrets`, bỏ ký tự dễ nhầm), lưu dạng băm, **chỉ hiển thị một lần** trên trang kết quả thêm sinh viên (không lưu bộ nhớ đệm). Tối đa 200 dòng mỗi lần.
- Đăng nhập lần đầu bị chuyển tới trang đổi mật khẩu cho mọi trang khác (API trả 403 JSON); mật khẩu mới phải khác mật khẩu cũ và qua bộ kiểm tra độ mạnh của Django (tối thiểu 8 ký tự, không phổ biến, không toàn số, không giống tên đăng nhập).
- Cấp lại mật khẩu tạm chỉ khi sinh viên **chưa tự đổi mật khẩu lần nào** (tránh giảng viên chiếm tài khoản của sinh viên học nhiều lớp). Sau đó cần quản trị viên.
- Rút khỏi lớp chỉ xóa việc ghi danh; tài khoản và kết quả cũ vẫn giữ.

**Bài kiểm tra**
- Loại câu hỏi tự chấm: trắc nghiệm một đáp án đúng (2–6 phương án), đúng/sai, đáp án số (chấp nhận 3,5; 3.5; 7/2; có sai số cho phép).
- Bài chỉ làm được khi: đã xuất bản, đang trong khung giờ mở/đóng, chương đã mở cho lớp, còn lượt làm.
- Thời gian làm bài do **máy chủ** tính (hạn nộp = bắt đầu + thời lượng, nhưng không quá giờ đóng bài); nộp quá hạn (cho phép trễ 30 giây vì độ trễ mạng) thì không nhận câu trả lời, điểm 0. Lượt đang làm dở được tiếp tục; quá hạn thì tự đóng và tính vào số lượt.
- Nộp lặp không làm đổi kết quả; phương án gửi lên không thuộc câu hỏi bị tính sai.
- Điểm thang 10 theo **lượt cao nhất** của từng sinh viên; ngưỡng đạt 5,0.
- Khi đã có sinh viên làm bài, **không được thêm/bỏ câu hỏi hay xóa bài** (để điểm công bằng); vẫn hủy xuất bản được.
- Trang làm bài **không bao giờ chứa đáp án**; đáp án chi tiết chỉ hiện theo chính sách của bài sau khi đã nộp.
- Xuất CSV có BOM (Excel đọc đúng tiếng Việt) và chặn chèn công thức (ô bắt đầu bằng `= + - @` được thêm dấu nháy).

## 5. Kiểm chứng (đo trên mã hiện tại)
| Nội dung | Kết quả |
|---|---|
| Bộ kiểm thử Django | 299 kiểm thử đạt trên SQLite, PostgreSQL 16 và MySQL 8.0, trong đó 80 kiểm thử cho lớp học (28 nghiệp vụ, 52 giao diện và bảo mật) |
| Phân quyền | ma trận 5 đối tượng × mọi đường dẫn (chưa đăng nhập, sinh viên, giảng viên khác, chủ lớp, quản trị); CSRF; truy cập chéo lớp/lượt làm/bài; câu hỏi và chương của nơi khác |
| Không lộ đáp án | trang làm bài không chứa `is_correct`, đáp án số, không đánh dấu sẵn phương án |
| Chống chèn mã | tên sinh viên, nội dung câu hỏi chứa HTML/script đều được thoát ký tự ở mọi trang; CSV chặn công thức |
| Đổi mật khẩu lần đầu | chặn mọi trang và API; đổi xong mở khóa; mật khẩu tạm cũ hết hiệu lực; mật khẩu yếu/giống tên đăng nhập/giống cũ bị từ chối |
| Chạy thật trên trình duyệt (Chromium) | một lượt đầy đủ qua giao diện: giảng viên tạo lớp, thêm 2 sinh viên (kèm dòng lỗi), mở chương, soạn bài 2 câu, xuất bản; sinh viên đăng nhập lần đầu, đổi mật khẩu, làm bài, nộp, xem đáp án; giảng viên xem kết quả và tải CSV; sinh viên bị chặn ở trang giảng viên: 23/23 kiểm tra đạt, kèm ảnh chụp từng bước |

Lỗi bắt được khi kiểm chứng và đã sửa: form đổi mật khẩu gọi phương thức không tồn tại; middleware đặt trước middleware thông báo gây lỗi 500; hệ thống chưa bật kiểm tra độ mạnh mật khẩu (nhận được `12345678`); trang làm bài hiển thị nút chọn lệch dòng (chỉ lộ ra khi xem ảnh chụp trình duyệt thật).

## 6. Giới hạn và việc còn lại
- **Chưa có tự đăng ký**: tài khoản do giảng viên hoặc quản trị viên cấp.
- Mật khẩu tạm cần được giao riêng cho từng sinh viên (in hoặc gửi tin nhắn riêng); hệ thống chưa gửi email.
- Câu hỏi hỗ trợ: trắc nghiệm, đúng/sai, đáp án số. Chưa có câu tự luận hoặc chấm bằng solver (Module 3).
- Nội dung "học" của chương hiện là danh sách mục kiến thức cùng liên kết tới Giải toán từng bước và Trực quan hóa; chưa gắn kho học liệu (`library`) và chưa cập nhật `TopicProgress`.
- CSV dùng dấu chấm thập phân và dấu phẩy phân cách (chuẩn quốc tế): Excel tiếng Việt có thể hiển thị sai số thập phân, hãy mở bằng Data > From Text/CSV.
- Bài kiểm tra đang bằng một khung giờ chung cho cả lớp; chưa có gia hạn riêng cho từng sinh viên.
- **Dữ liệu cá nhân của sinh viên** (mã, họ tên, điểm) cần có chính sách bảo mật và sự đồng ý khi dùng cho nghiên cứu; hệ thống chưa tự đảm nhiệm phần này.
- Chưa có số liệu nào về hiệu quả học tập; module chỉ tạo điều kiện thu thập dữ liệu cho thực nghiệm có nhóm đối chứng.
- Chưa kiểm thử với tải lớn (nhiều sinh viên cùng nộp bài một lúc) và chưa thử trên Render.

## 7. Hướng dẫn nhanh
1. Chạy `python manage.py migrate` (có 3 migration mới) và `python manage.py seed_course`.
2. Cấp tài khoản giảng viên (trang quản trị: vai trò Giảng viên; quản trị viên tạo học kỳ nếu chưa có).
3. Giảng viên đăng nhập (chọn "Giảng viên") → **Lớp học** → tạo lớp → thêm sinh viên → mở chương → tạo bài kiểm tra.
4. Công cụ kiểm thử trình duyệt: `tools/ui_test/browser_classroom_test.py` (xem `tools/ui_test/README.md`).
