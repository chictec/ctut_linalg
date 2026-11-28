"""Thực nghiệm sư phạm. Một sinh viên có thể tham gia nhiều nghiên cứu: Experiment → ExperimentGroup → ExperimentStudent.

Dữ liệu phân tích dùng participant_code ẩn danh. Không hard-code phép kiểm định thống kê vào CSDL.
"""
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q


class Experiment(models.Model):
    class Status(models.TextChoices):
        PLANNING = "planning", "Chuẩn bị"
        RUNNING = "running", "Đang thực hiện"
        CLOSED = "closed", "Đã kết thúc"

    title = models.CharField(max_length=255)
    course = models.ForeignKey("courses.Course", on_delete=models.PROTECT, related_name="experiments")
    semester = models.ForeignKey("courses.Semester", null=True, blank=True, on_delete=models.PROTECT, related_name="experiments")
    design = models.TextField("Thiết kế/quy trình", blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PLANNING)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="experiments")

    def __str__(self):
        return self.title


class ExperimentGroup(models.Model):
    class GroupType(models.TextChoices):
        EXPERIMENTAL = "EXPERIMENTAL", "Thực nghiệm (Python/AI)"
        CONTROL = "CONTROL", "Đối chứng (truyền thống)"

    experiment = models.ForeignKey(Experiment, on_delete=models.CASCADE, related_name="groups")
    name = models.CharField(max_length=80)
    group_type = models.CharField(max_length=12, choices=GroupType.choices)
    section = models.ForeignKey("courses.ClassSection", null=True, blank=True, on_delete=models.SET_NULL, related_name="experiment_groups")
    description = models.TextField(blank=True)

    class Meta:
        unique_together = [("experiment", "name")]

    def __str__(self):
        return f"{self.experiment_id}:{self.name}"


class ExperimentStudent(models.Model):
    """Sinh viên tham gia một thực nghiệm (ẩn danh bằng participant_code)."""
    experiment = models.ForeignKey(Experiment, on_delete=models.CASCADE, related_name="participants", editable=False)
    group = models.ForeignKey(ExperimentGroup, on_delete=models.PROTECT, related_name="members")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="participations")
    participant_code = models.CharField("Mã ẩn danh", max_length=20, unique=True)
    consent_at = models.DateTimeField("Thời điểm đồng ý", null=True, blank=True)
    consent_version = models.CharField(max_length=20, blank=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = [("experiment", "student")]

    def save(self, *args, **kwargs):
        self.experiment_id = self.group.experiment_id  # luôn nhất quán với nhóm
        super().save(*args, **kwargs)

    def __str__(self):
        return self.participant_code


class ExperimentTest(models.Model):
    """`tests`: gắn một bài kiểm tra/khảo sát vào thực nghiệm với vai trò PRE/POST/… (dùng lại Assessment, tránh trùng ngân hàng câu hỏi)."""
    class TestType(models.TextChoices):
        PRE_TEST = "PRE_TEST", "Pre-test"
        POST_TEST = "POST_TEST", "Post-test"
        MIDTERM = "MIDTERM", "Giữa kỳ"
        FINAL = "FINAL", "Cuối kỳ"
        SURVEY = "SURVEY", "Khảo sát"

    experiment = models.ForeignKey(Experiment, on_delete=models.CASCADE, related_name="tests")
    test_type = models.CharField(max_length=10, choices=TestType.choices)
    title = models.CharField(max_length=200)
    assessment = models.ForeignKey("assessment.Assessment", null=True, blank=True, on_delete=models.SET_NULL, related_name="experiment_tests")
    survey = models.ForeignKey("research.Survey", null=True, blank=True, on_delete=models.SET_NULL, related_name="experiment_tests")
    scheduled_at = models.DateTimeField(null=True, blank=True)


class TestResult(models.Model):
    """`test_results`: điểm chính thức của một người tham gia (từ hệ thống, phiếu giấy hoặc nhập từ phòng đào tạo)."""
    class Source(models.TextChoices):
        SYSTEM = "system", "Tính từ bài làm trong hệ thống"
        PAPER = "paper", "Bài giấy"
        IMPORTED = "imported", "Nhập từ nguồn ngoài"

    experiment_test = models.ForeignKey(ExperimentTest, on_delete=models.CASCADE, related_name="results")
    participant = models.ForeignKey(ExperimentStudent, on_delete=models.CASCADE, related_name="results")
    attempt = models.ForeignKey("assessment.Attempt", null=True, blank=True, on_delete=models.SET_NULL)
    score = models.DecimalField(max_digits=5, decimal_places=2)
    max_score = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("10"))
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.SYSTEM)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["experiment_test", "participant"], name="uniq_result_per_test_participant"),
            models.CheckConstraint(condition=Q(score__gte=0) & Q(score__lte=models.F("max_score")), name="result_score_in_range"),
        ]


class Survey(models.Model):
    class Kind(models.TextChoices):
        BASELINE = "baseline", "Khảo sát đầu kỳ"
        POST = "post", "Khảo sát cuối kỳ"
        SATISFACTION = "satisfaction", "Phản hồi về hệ thống"

    experiment = models.ForeignKey(Experiment, null=True, blank=True, on_delete=models.CASCADE, related_name="surveys")
    title = models.CharField(max_length=200)
    kind = models.CharField(max_length=14, choices=Kind.choices)
    version = models.CharField(max_length=20, default="1")

    def __str__(self):
        return f"{self.title} v{self.version}"


class SurveyQuestion(models.Model):
    class QType(models.TextChoices):
        LIKERT5 = "likert5", "Likert 5 mức"
        SINGLE = "single", "Một lựa chọn"
        MULTI = "multi", "Nhiều lựa chọn"
        TEXT = "text", "Tự luận"

    survey = models.ForeignKey(Survey, on_delete=models.CASCADE, related_name="questions")
    code = models.CharField(max_length=20)
    order = models.PositiveSmallIntegerField(default=0)
    text = models.TextField()
    question_type = models.CharField(max_length=8, choices=QType.choices, default=QType.LIKERT5)
    construct = models.CharField("Thang đo/nhân tố", max_length=60, blank=True)
    required = models.BooleanField(default=True)
    reverse_scored = models.BooleanField(default=False)
    is_attention_check = models.BooleanField(default=False)
    expected_value = models.CharField(max_length=40, blank=True)

    class Meta:
        unique_together = [("survey", "code")]
        ordering = ["survey", "order"]


class SurveyOption(models.Model):
    question = models.ForeignKey(SurveyQuestion, on_delete=models.CASCADE, related_name="options")
    order = models.PositiveSmallIntegerField(default=0)
    label = models.CharField(max_length=255)
    value = models.CharField(max_length=40)

    class Meta:
        unique_together = [("question", "value")]
        ordering = ["question", "order"]


class SurveyResponse(models.Model):
    class Channel(models.TextChoices):
        FORM = "form", "Google Form"
        PAPER = "paper", "Phiếu giấy"
        APP = "app", "Trong hệ thống"

    survey = models.ForeignKey(Survey, on_delete=models.CASCADE, related_name="responses")
    participant = models.ForeignKey(ExperimentStudent, null=True, blank=True, on_delete=models.SET_NULL, related_name="survey_responses")
    class_code = models.CharField("Mã lớp khai báo", max_length=30, blank=True)
    channel = models.CharField(max_length=6, choices=Channel.choices, default=Channel.APP)
    attention_passed = models.BooleanField(null=True, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)


class SurveyAnswer(models.Model):
    """Câu nhiều lựa chọn lưu mỗi lựa chọn một dòng (option khác nhau)."""
    response = models.ForeignKey(SurveyResponse, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(SurveyQuestion, on_delete=models.PROTECT)
    option = models.ForeignKey(SurveyOption, null=True, blank=True, on_delete=models.PROTECT)
    value_text = models.TextField(blank=True)
    value_num = models.FloatField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["response", "question", "option"], name="uniq_answer_option")]


class Feedback(models.Model):
    """Phản hồi của người dùng về hệ thống (khác `tutor.MessageFeedback` – phản hồi về từng câu trả lời AI)."""
    class Context(models.TextChoices):
        SYSTEM = "system", "Hệ thống chung"
        SOLVER = "solver", "Module giải toán"
        VISUALIZATION = "visualization", "Module trực quan hóa"
        AI = "ai", "Module AI"
        COURSE = "course", "Học phần/giảng dạy"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="feedbacks")
    experiment = models.ForeignKey(Experiment, null=True, blank=True, on_delete=models.SET_NULL)
    context = models.CharField(max_length=14, choices=Context.choices, default=Context.SYSTEM)
    rating = models.PositiveSmallIntegerField(null=True, blank=True)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class ResearchExport(models.Model):
    """Nhật ký xuất bộ dữ liệu nghiên cứu (truy vết ai xuất gì, khi nào)."""
    class Dataset(models.TextChoices):
        PARTICIPANTS = "participants", "Người tham gia và nhóm"
        TEST_RESULTS = "test_results", "Kết quả pre/post-test"
        SURVEY = "survey", "Khảo sát"
        ACTIVITIES = "activities", "Hoạt động học tập"
        SOLVER_USAGE = "solver_usage", "Sử dụng solver"

    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="research_exports")
    experiment = models.ForeignKey(Experiment, null=True, blank=True, on_delete=models.SET_NULL, related_name="exports")
    dataset = models.CharField(max_length=14, choices=Dataset.choices)
    file_format = models.CharField(max_length=5, choices=[("csv", "CSV"), ("xlsx", "Excel")], default="csv")
    filters = models.JSONField(default=dict, blank=True)
    row_count = models.PositiveIntegerField(default=0)
    file = models.FileField(upload_to="exports/%Y/%m/", blank=True)
    sha256 = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
