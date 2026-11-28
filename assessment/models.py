from django.conf import settings
from django.db import models


class QuestionBank(models.Model):
    course = models.ForeignKey("courses.Course", on_delete=models.CASCADE, related_name="question_banks")
    name = models.CharField(max_length=200)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="question_banks")
    description = models.TextField(blank=True)

    class Meta:
        unique_together = [("course", "name")]
        verbose_name = "Ngân hàng câu hỏi"
        verbose_name_plural = "Ngân hàng câu hỏi"

    def __str__(self):
        return self.name


class Question(models.Model):
    """Câu hỏi/bài tập. Dạng có thể kiểm chứng bằng solver (Module 1) khai báo qua solver_type."""
    class Kind(models.TextChoices):
        MCQ = "mcq", "Trắc nghiệm"
        TRUE_FALSE = "true_false", "Đúng/Sai"
        NUMERIC = "numeric", "Đáp số"
        EXPRESSION = "expression", "Biểu thức"
        SHORT_TEXT = "short_text", "Tự luận ngắn"
        STEP_BY_STEP = "step_by_step", "Từng bước"
        PYTHON = "python", "Lập trình Python"

    class Source(models.TextChoices):
        MANUAL = "manual", "Giảng viên soạn"
        IMPORTED = "imported", "Nhập từ tệp"
        AI = "ai", "AI đề xuất"

    class Status(models.TextChoices):
        DRAFT = "draft", "Nháp"
        APPROVED = "approved", "Đã duyệt"
        RETIRED = "retired", "Ngừng dùng"

    bank = models.ForeignKey(QuestionBank, null=True, blank=True, on_delete=models.SET_NULL, related_name="questions")
    topic = models.ForeignKey("courses.Topic", on_delete=models.PROTECT, related_name="questions")
    clo = models.ForeignKey("courses.CLO", null=True, blank=True, on_delete=models.SET_NULL, related_name="questions")
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.MCQ)
    bloom_level = models.PositiveSmallIntegerField("Mức Bloom (1–6)", default=1)
    difficulty = models.PositiveSmallIntegerField("Độ khó (1–5)", default=2)
    stem = models.TextField("Nội dung (hỗ trợ LaTeX)")
    explanation = models.TextField("Lời giải/giải thích", blank=True)
    solver_type = models.CharField("Dạng bài của solver", max_length=20, blank=True,
                                   help_text="determinant, inverse, rank, system, independence, eigen")
    solver_input = models.JSONField("Dữ liệu đầu vào cho solver", null=True, blank=True)
    answer_key = models.JSONField("Đáp án chuẩn", null=True, blank=True)
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.MANUAL)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT, db_index=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="questions")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="reviewed_questions")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Câu hỏi"
        verbose_name_plural = "Câu hỏi"

    def __str__(self):
        return f"[{self.get_kind_display()}] {self.stem[:60]}"


class QuestionOption(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="options")
    order = models.PositiveSmallIntegerField(default=0)
    text = models.TextField()
    is_correct = models.BooleanField(default=False)

    class Meta:
        ordering = ["question", "order"]


class LessonQuestion(models.Model):
    """LESSON N:N QUESTION."""
    lesson = models.ForeignKey("courses.Lesson", on_delete=models.CASCADE, related_name="lesson_questions")
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="lesson_questions")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        unique_together = [("lesson", "question")]
        ordering = ["lesson", "order"]


class Assessment(models.Model):
    """Bài kiểm tra/luyện tập. Dùng chung cho dạy học và thực nghiệm (xem research.ExperimentTest)."""
    class Purpose(models.TextChoices):
        PRACTICE = "practice", "Luyện tập"
        FORMATIVE = "formative", "Đánh giá quá trình"
        PRETEST = "pretest", "Kiểm tra đầu vào (pre-test)"
        POSTTEST = "posttest", "Kiểm tra đầu ra (post-test)"
        MIDTERM = "midterm", "Giữa kỳ"
        FINAL = "final", "Cuối kỳ"

    section = models.ForeignKey("courses.ClassSection", null=True, blank=True, on_delete=models.CASCADE, related_name="assessments")
    title = models.CharField(max_length=200)
    purpose = models.CharField(max_length=10, choices=Purpose.choices, default=Purpose.PRACTICE)
    opens_at = models.DateTimeField(null=True, blank=True)
    closes_at = models.DateTimeField(null=True, blank=True)
    time_limit_min = models.PositiveSmallIntegerField(null=True, blank=True)
    max_attempts = models.PositiveSmallIntegerField(default=1)
    allow_hints = models.BooleanField("Cho phép gợi ý", default=True)
    allow_ai = models.BooleanField("Cho phép hỏi AI", default=True)
    chapter = models.ForeignKey("courses.Chapter", null=True, blank=True, on_delete=models.SET_NULL, related_name="assessments")
    SHOW_ANSWERS = [("never", "Không hiện đáp án"), ("after_submit", "Hiện ngay sau khi nộp"), ("after_close", "Hiện sau khi đóng bài")]
    show_answers = models.CharField(max_length=12, choices=SHOW_ANSWERS, default="after_close")
    is_published = models.BooleanField(default=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="assessments")
    questions = models.ManyToManyField(Question, through="AssessmentQuestion", related_name="assessments")

    class Meta:
        verbose_name = "Bài kiểm tra"
        verbose_name_plural = "Bài kiểm tra"

    def __str__(self):
        return self.title


class AssessmentQuestion(models.Model):
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE)
    question = models.ForeignKey(Question, on_delete=models.PROTECT)
    order = models.PositiveSmallIntegerField(default=0)
    points = models.DecimalField(max_digits=5, decimal_places=2, default=1)

    class Meta:
        unique_together = [("assessment", "question")]
        ordering = ["assessment", "order"]


class Attempt(models.Model):
    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="attempts")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attempts")
    attempt_no = models.PositiveSmallIntegerField(default=1)
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    duration_s = models.PositiveIntegerField(null=True, blank=True)
    score = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    max_score = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)

    class Meta:
        unique_together = [("assessment", "student", "attempt_no")]


class StudentAnswer(models.Model):
    attempt = models.ForeignKey(Attempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.PROTECT)
    option = models.ForeignKey(QuestionOption, null=True, blank=True, on_delete=models.SET_NULL)
    answer_text = models.TextField(blank=True)
    answer_data = models.JSONField("Dữ liệu trả lời có cấu trúc", null=True, blank=True,
                                   help_text="Các bước trung gian, mã Python, biểu thức…")
    is_correct = models.BooleanField(null=True, blank=True)
    score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    time_spent_s = models.PositiveIntegerField(null=True, blank=True)
    hints_used = models.PositiveSmallIntegerField(default=0)
    used_ai = models.BooleanField(default=False)

    class Meta:
        unique_together = [("attempt", "question")]
