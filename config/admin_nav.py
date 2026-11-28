"""Thanh điều hướng trang quản trị (Unfold). Mục chỉ hiện khi người dùng có quyền xem model tương ứng."""
from django.urls import reverse_lazy


def _can(perm):
    return lambda request: request.user.has_perm(perm)


def item(title, icon, app, model):
    return {"title": title, "icon": icon, "link": reverse_lazy(f"admin:{app}_{model}_changelist"),
            "permission": _can(f"{app}.view_{model}")}


def group(title, items, collapsible=True):
    return {"title": title, "separator": True, "collapsible": collapsible, "items": items}


NAVIGATION = [
    {"title": "Tổng quan", "separator": False, "items": [
        {"title": "Bảng điều khiển", "icon": "dashboard", "link": reverse_lazy("admin:index")}]},
    group("Người dùng và lớp", [
        item("Tài khoản", "group", "accounts", "user"),
        item("Hồ sơ sinh viên", "badge", "accounts", "studentprofile"),
        item("Hồ sơ giảng viên", "person", "accounts", "lecturerprofile"),
        item("Khoa/Bộ môn", "apartment", "accounts", "department"),
        item("Ngành", "account_tree", "accounts", "major"),
        item("Lớp sinh hoạt", "diversity_3", "accounts", "adminclass"),
    ]),
    group("Học phần và giảng dạy", [
        item("Học phần", "menu_book", "courses", "course"),
        item("Chuẩn đầu ra (CLO)", "flag", "courses", "clo"),
        item("Chương", "format_list_numbered", "courses", "chapter"),
        item("Chủ đề", "topic", "courses", "topic"),
        item("Bài học", "co_present", "courses", "lesson"),
        item("Học kỳ", "calendar_month", "courses", "semester"),
        item("Lớp học phần", "school", "courses", "classsection"),
        item("Đăng ký lớp", "how_to_reg", "courses", "enrollment"),
    ]),
    group("Học liệu số", [
        item("Học liệu", "library_books", "library", "resource"),
        item("Tài liệu tri thức (RAG)", "psychology", "library", "knowledgedocument"),
    ]),
    group("Câu hỏi và kiểm tra", [
        item("Ngân hàng câu hỏi", "inventory_2", "assessment", "questionbank"),
        item("Câu hỏi", "quiz", "assessment", "question"),
        item("Bài kiểm tra", "assignment", "assessment", "assessment"),
        item("Lượt làm bài", "fact_check", "assessment", "attempt"),
        item("Câu trả lời", "rule", "assessment", "studentanswer"),
    ]),
    group("Module 1 – Giải toán", [
        item("Dạng bài", "category", "solver", "problemtype"),
        item("Lời giải", "calculate", "solver", "solution"),
        item("Nhật ký giải toán", "receipt_long", "solver", "solvelog"),
    ]),
    group("Module 2 – Trực quan hóa", [
        item("Mẫu trực quan hóa", "view_in_ar", "visualization", "viztemplate"),
        item("Hình đã tạo", "insights", "visualization", "visualization"),
        item("Phiên tương tác", "touch_app", "visualization", "vizsession"),
    ]),
    group("Module 3 – Trợ lý AI", [
        item("Hội thoại", "forum", "tutor", "conversation"),
        item("Tin nhắn", "chat", "tutor", "message"),
        item("Lượt gọi AI", "smart_toy", "tutor", "airequest"),
        item("Đánh giá câu trả lời", "thumbs_up_down", "tutor", "messagefeedback"),
    ]),
    group("Phân tích học tập", [
        item("Tiến độ theo chủ đề", "trending_up", "analytics", "topicprogress"),
        item("Nhật ký hoạt động", "history", "analytics", "learningactivity"),
        item("Gợi ý học tập", "lightbulb", "analytics", "recommendation"),
        item("Hồ sơ học tập", "account_circle", "analytics", "learningprofile"),
    ]),
    group("Thực nghiệm sư phạm", [
        item("Thực nghiệm", "science", "research", "experiment"),
        item("Nhóm TN/ĐC", "groups", "research", "experimentgroup"),
        item("Người tham gia", "person_search", "research", "experimentstudent"),
        item("Bài kiểm tra TN", "event_note", "research", "experimenttest"),
        item("Kết quả pre/post-test", "grading", "research", "testresult"),
        item("Khảo sát", "poll", "research", "survey"),
        item("Bản trả lời khảo sát", "rate_review", "research", "surveyresponse"),
        item("Phản hồi hệ thống", "feedback", "research", "feedback"),
        item("Xuất dữ liệu nghiên cứu", "download", "research", "researchexport"),
    ]),
    group("Chuẩn hóa và chuyển giao", [
        item("Kịch bản dạy học", "slideshow", "standardization", "teachingscenario"),
        item("Quy trình chuẩn", "rule_folder", "standardization", "standardprocess"),
        item("Tài liệu chuẩn", "description", "standardization", "standarddocument"),
        item("Hướng dẫn triển khai", "help", "standardization", "implementationguideline"),
    ]),
    group("Hệ thống", [
        item("Nhóm quyền", "admin_panel_settings", "auth", "group"),
        item("Nhật ký thao tác", "history_edu", "core", "auditlog"),
    ]),
]
