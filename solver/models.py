"""Module 1 – Solver. Lưu bài toán, lời giải, từng bước và kết quả kiểm chứng để truy vết và tái lập."""
from django.conf import settings
from django.db import models


class ProblemType(models.Model):
    code = models.CharField(max_length=20, unique=True, help_text="determinant, inverse, rank, system, independence, eigen")
    name = models.CharField(max_length=120)
    topic = models.ForeignKey("courses.Topic", null=True, blank=True, on_delete=models.SET_NULL, related_name="problem_types")
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Dạng bài"
        verbose_name_plural = "Dạng bài"

    def __str__(self):
        return self.name


class Problem(models.Model):
    class Source(models.TextChoices):
        STUDENT = "student", "Sinh viên nhập"
        QUESTION_BANK = "question_bank", "Từ ngân hàng câu hỏi"
        LECTURER = "lecturer", "Giảng viên nhập"

    problem_type = models.ForeignKey(ProblemType, on_delete=models.PROTECT, related_name="problems")
    topic = models.ForeignKey("courses.Topic", null=True, blank=True, on_delete=models.SET_NULL, related_name="problems")
    question = models.ForeignKey("assessment.Question", null=True, blank=True, on_delete=models.SET_NULL, related_name="problems")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="problems")
    input_data = models.JSONField(help_text="Đề bài đã chuẩn hóa, đủ để chạy lại solver")
    input_hash = models.CharField(max_length=64, db_index=True)
    source = models.CharField(max_length=14, choices=Source.choices, default=Source.STUDENT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class Solution(models.Model):
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name="solutions")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="solutions")
    method = models.CharField(max_length=20, blank=True)
    engine_version = models.CharField(max_length=20, blank=True)
    answer_latex = models.TextField(blank=True)
    answer_text = models.TextField(blank=True)
    problem_latex = models.TextField(blank=True)
    verified = models.BooleanField(default=False)
    n_steps = models.PositiveIntegerField(default=0)
    duration_ms = models.PositiveIntegerField(default=0)
    is_saved = models.BooleanField("Sinh viên đánh dấu lưu", default=False)
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]


class SolutionStep(models.Model):
    class Verification(models.TextChoices):
        UNCHECKED = "unchecked", "Chưa kiểm từng bước"
        PASSED = "passed", "Đạt"
        FAILED = "failed", "Không đạt"

    class Origin(models.TextChoices):
        ALGORITHM = "algorithm", "Thuật toán SymPy"
        LLM = "llm", "Mô hình ngôn ngữ"

    solution = models.ForeignKey(Solution, on_delete=models.CASCADE, related_name="steps")
    order = models.PositiveSmallIntegerField()
    title = models.CharField("Tên bước", max_length=200)
    operation_latex = models.TextField("Phép biến đổi", blank=True)
    expr_before = models.TextField("Biểu thức trước", blank=True)
    expr_after = models.TextField("Biểu thức sau", blank=True)
    explanation = models.TextField(blank=True)
    latex = models.JSONField(default=list, help_text="Toàn bộ khối LaTeX của bước, để hiển thị lại nguyên trạng")
    verification_status = models.CharField(max_length=10, choices=Verification.choices, default=Verification.UNCHECKED)
    generated_by = models.CharField(max_length=10, choices=Origin.choices, default=Origin.ALGORITHM)

    class Meta:
        unique_together = [("solution", "order")]
        ordering = ["solution", "order"]


class SolutionVerification(models.Model):
    solution = models.ForeignKey(Solution, on_delete=models.CASCADE, related_name="verifications")
    check_name = models.CharField(max_length=200)
    passed = models.BooleanField()
    detail = models.CharField(max_length=255, blank=True)


class SolveLog(models.Model):
    """Nhật ký kỹ thuật tổng hợp (cả khách chưa đăng nhập): KHÔNG lưu nội dung bài toán."""
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    problem_type = models.CharField("Dạng bài", max_length=32)
    method = models.CharField("Phương pháp", max_length=16, blank=True)
    ok = models.BooleanField("Thành công", default=True)
    verified = models.BooleanField("Qua kiểm chứng", default=False)
    n_steps = models.PositiveIntegerField("Số bước", default=0)
    duration_ms = models.PositiveIntegerField("Thời gian xử lý (ms)", default=0)
    embed = models.BooleanField("Gọi từ trang nhúng", default=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="solve_logs")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Nhật ký giải toán"
        verbose_name_plural = "Nhật ký giải toán"

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} {self.problem_type}"
