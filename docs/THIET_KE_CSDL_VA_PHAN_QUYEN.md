# Thiết kế CSDL và phân quyền theo ba nhóm người dùng (LATS-AI)

Căn cứ: tài liệu "Phân tích & thiết kế hệ thống AI hỗ trợ Đại số tuyến tính – CTUT" (sau đây gọi là *tài liệu phân tích*), đề cương CB003, thuyết minh đề tài, phiếu khảo sát v4.
Sơ đồ lớp mở bằng draw.io: `docs/CSDL_SoDoLop.drawio` (sinh bằng `python manage.py export_drawio`).
Từ điển dữ liệu và ERD được sinh tự động từ mã nguồn: `python manage.py export_schema` → `docs/DATA_DICTIONARY.md`, `docs/ERD.mmd`.

## 1. Những điểm đã tinh chỉnh so với tài liệu phân tích

| # | Nội dung | Quyết định | Lý do |
|---|---|---|---|
| 1 | Bốn vai trò (mục 5) | Ba nhóm: Sinh viên, Giảng viên, Quản trị viên. "Nhóm nghiên cứu" là năng lực bổ sung của giảng viên (`User.is_researcher`) | Theo yêu cầu ba đối tượng; thành viên nhóm nghiên cứu là giảng viên. Quyền nghiên cứu tách riêng nên vẫn kiểm soát được |
| 2 | Số bảng | 65 bảng nghiệp vụ (34 vận hành, 19 học tập, 12 nghiên cứu) | Tài liệu tự mâu thuẫn: mục 19 nói 35–40 bảng, mục 10 liệt kê 58 bảng. Con số 65 gồm các bảng trung gian N:N và bảng hồ sơ |
| 3 | `tests`, `test_questions`, `test_attempts` | Dùng lại `Assessment`/`Attempt`; thêm `ExperimentTest` (PRE/POST/MIDTERM/FINAL/SURVEY) và `TestResult` | Tránh soạn và lưu câu hỏi hai nơi. Lớp dữ liệu nghiên cứu vẫn tách riêng ở `TestResult` |
| 4 | `roles`, `user_roles` | `User.role` (một vai trò chính) + `is_researcher` | Đủ cho ba nhóm; có thể bổ sung `Group` của Django khi cần quyền mịn hơn |
| 5 | `students`, `lecturers` | `StudentProfile`, `LecturerProfile` (tự tạo theo vai trò), kèm `Department`, `Major`, `AdminClass` | Đúng mục 10-A |
| 6 | Solver | Có `Problem`, `Solution`, `SolutionStep`, `SolutionVerification`, `ProblemType`. Lời giải **chỉ lưu cho người dùng đã đăng nhập**; khách chỉ ghi `SolveLog` không có nội dung đề bài | Đáp ứng yêu cầu truy vết/tái lập nhưng hạn chế dữ liệu cá nhân. Cần thông báo cho sinh viên khi dùng làm dữ liệu nghiên cứu |
| 7 | Nhóm thực nghiệm | `Experiment → ExperimentGroup (EXPERIMENTAL/CONTROL) → ExperimentStudent`; ràng buộc mỗi sinh viên một nhóm trong một thực nghiệm, nhưng được tham gia nhiều thực nghiệm | Đúng nguyên tắc ở mục 11 |
| 8 | RAG (`knowledge_*`, `embeddings`) | Đã tạo bảng, **chưa dùng** | Tài liệu nêu chỉ triển khai khi kho học liệu đủ lớn |
| 9 | `semesters` | Bảng `Semester`; `ClassSection` và `Experiment` tham chiếu học kỳ | Đúng mục 10-B |
| 10 | Course → Topic | Qua trung gian `Chapter` (và ma trận `ChapterCLO`) | Phản ánh đúng đề cương: 4 chương, 21 mục, ma trận I-R-M |
| 11 | Cơ sở dữ liệu | **MySQL 8.0.43** (hạ tầng Khoa). Django 5.2 LTS, vì Django 6.1 đòi MySQL 8.4 trở lên | Đã kiểm thử trên MySQL 8.0.46 thật. Chi tiết: `PHIEN_BAN_VA_WINDOWS.md` |
| 12 | Celery/Redis | Celery 5.5.3 + Redis; Windows dùng pool `threads` và giải bài trong tiến trình con có hạn thời gian | Celery không hỗ trợ chính thức Windows; time limit không hoạt động ở pool threads/solo |

## 2. Ba nhóm người dùng và chức năng (theo mục 5 của tài liệu phân tích)

**Sinh viên:** xem học liệu; giải bài và xem lời giải từng bước; trực quan hóa; hỏi AI; làm bài kiểm tra; xem tiến độ; gửi phản hồi.
Dữ liệu chính: `Enrollment`, `Solution`, `Visualization`, `Conversation`, `Attempt`, `StudentAnswer`, `TopicProgress`, `Recommendation`, `Feedback`.

**Giảng viên:** quản lý học phần, chủ đề, bài học; học liệu; ngân hàng câu hỏi; bài kiểm tra; xem kết quả và tiến độ lớp mình. Giảng viên có `is_researcher` được thêm: quản lý khảo sát, thực nghiệm, nhóm TN/ĐC, pre/post-test, xuất dữ liệu nghiên cứu.
Dữ liệu chính: `ClassSection`, `Lesson`, `Resource`, `QuestionBank`, `Question`, `Assessment`; (nghiên cứu) `Experiment`, `ExperimentGroup`, `ExperimentStudent`, `ExperimentTest`, `TestResult`, `Survey`, `ResearchExport`.

**Quản trị viên:** người dùng, phân quyền, cấu hình, nhật ký, dữ liệu nền.
Dữ liệu chính: `User`, `Department`, `Major`, `AdminClass`, `Semester`, `Course`, `CLO`, `Chapter`, `Topic`, `VizTemplate`, `ProblemType`, `AIRequest`, `AuditLog`, `StandardProcess`…

## 3. Ma trận quyền (R xem, C tạo, U sửa, D xóa, A duyệt)

| Dữ liệu | Sinh viên | Giảng viên | Giảng viên nghiên cứu (thêm) | Quản trị viên |
|---|---|---|---|---|
| Tài khoản, hồ sơ | R/U của mình | R sinh viên lớp mình | – | CRUD |
| Học phần, CLO, chương, chủ đề | R | R | – | CRUD |
| Bài học, học liệu | R (đã duyệt/xuất bản) | CRU, gửi duyệt | – | CRUD, A |
| Câu hỏi, bài kiểm tra | làm bài khi mở | CRU lớp mình | – | CRUD |
| Bài làm, điểm | R của mình | R lớp mình | – | R |
| Lời giải, trực quan hóa, hội thoại AI | CRUD của mình | không xem nội dung cá nhân; chỉ xem thống kê | – | không xem nội dung cá nhân |
| Tiến độ, hoạt động học tập | R của mình | R tổng hợp lớp mình | R dữ liệu ẩn danh | R tổng hợp |
| Thực nghiệm, nhóm, khảo sát, điểm TN | cung cấp dữ liệu khi đồng ý | – | CRU thiết kế, R kết quả ẩn danh, xuất dữ liệu | R, xuất |
| Kịch bản dạy học, hướng dẫn | R | CRU | – | CRUD |
| Nhật ký (`SolveLog`, `AIRequest`, `AuditLog`) | – | R tổng hợp lớp mình | – | R, xuất |

Đã cài đặt: `User.role`, `is_researcher`, `role_required`, `researcher_required`, `managed_sections`; bốn bảng điều khiển (sinh viên, giảng viên, nghiên cứu, quản trị) có kiểm thử truy cập chéo vai trò. Quyền ở cấp từng thao tác (duyệt học liệu, chấm bài…) sẽ thêm cùng các view tương ứng.

## 4. Ba lớp dữ liệu (mục 13)

- **Vận hành (34 bảng):** tài khoản, học phần, bài học, học liệu, câu hỏi, bài kiểm tra, tri thức RAG, chuẩn hóa.
- **Học tập (19 bảng):** lời giải và từng bước, trực quan hóa, hội thoại AI, bài làm, hoạt động, tiến độ, gợi ý.
- **Nghiên cứu (12 bảng):** thực nghiệm, nhóm, người tham gia (mã ẩn danh), kết quả test, khảo sát, phản hồi, nhật ký xuất dữ liệu.

Mỗi bảng trong `DATA_DICTIONARY.md` ghi rõ lớp dữ liệu.

## 5. Đối chiếu quan hệ ERD cốt lõi (mục 11)

Đã cài đặt đúng: User–Solution, Problem–Solution, Solution–SolutionStep, User–Visualization, Topic–Lesson, Topic–Problem, Lesson–Resource (N:N), Lesson–Question (N:N), Assessment–Question (N:N), User–Attempt, Attempt–StudentAnswer, User–Conversation, Conversation–Message, User–LearningActivity, Experiment–ExperimentGroup, ExperimentGroup–Student (qua `ExperimentStudent`).
Khác biệt có chủ đích: Course–Topic đi qua Chapter; Test–TestAttempt–TestResult được hiện thực bằng `ExperimentTest` → `Assessment` → `Attempt` và `TestResult` (có liên kết tùy chọn tới `Attempt`, vì điểm giấy/nhập ngoài không có bài làm trong hệ thống).

## 6. Ma trận truy vết sơ bộ (mục 19, sản phẩm 16)

| Nội dung nghiên cứu (mục 2) | Chức năng | Bảng dữ liệu | Chỉ số (mục 12) |
|---|---|---|---|
| 1. Khảo sát thực trạng | Khảo sát đầu/cuối kỳ | `Survey`, `SurveyQuestion`, `SurveyOption`, `SurveyResponse`, `SurveyAnswer` | phản hồi động lực/tự tin |
| 2. Solver từng bước | Giải, lưu lịch sử, kiểm chứng | `ProblemType`, `Problem`, `Solution`, `SolutionStep`, `SolutionVerification` | tỷ lệ kiểm chứng đạt |
| 3. Trực quan hóa | Mẫu, lưu tham số, phiên tương tác | `VizTemplate`, `Visualization`, `VizSession` | số tương tác, thời lượng |
| 4. AI, học liệu, đánh giá | Hỏi đáp, học liệu, câu hỏi, kiểm tra, tiến độ | `Conversation`, `Message`, `AIRequest`, `Resource`, `Question`, `Assessment`, `TopicProgress`, `Recommendation` | điểm, tỷ lệ đạt, mức dùng gợi ý/AI |
| 5. Thực nghiệm sư phạm | Nhóm TN/ĐC, pre/post-test, xuất dữ liệu | `Experiment`, `ExperimentGroup`, `ExperimentStudent`, `ExperimentTest`, `TestResult`, `ResearchExport` | điểm TB, độ lệch chuẩn, thay đổi trước/sau (phép kiểm định chọn khi phân tích, không đặt trong CSDL) |
| 6. Chuẩn hóa, chuyển giao | Kịch bản, quy trình, hướng dẫn | `TeachingScenario`, `StandardProcess`, `StandardDocument`, `ImplementationGuideline` | – |

## 7. Việc còn lại trong danh sách mục 19 của tài liệu phân tích

Chưa thực hiện: use case chi tiết, activity diagram, REST API đầy đủ, thiết kế giao diện, quy trình xuất dữ liệu nghiên cứu (bảng `ResearchExport` đã sẵn), cơ chế gợi ý theo tầng (`Message.hint_level` đã sẵn).
