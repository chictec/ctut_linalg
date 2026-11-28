"""Chuẩn hóa và chuyển giao: quy trình, tài liệu, kịch bản dạy học tích hợp, hướng dẫn triển khai."""
from django.conf import settings
from django.db import models


class StandardProcess(models.Model):
    name = models.CharField(max_length=200)
    version = models.CharField(max_length=20, default="1.0")
    description = models.TextField(blank=True)
    steps = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)


class StandardDocument(models.Model):
    class Kind(models.TextChoices):
        GUIDE = "guide", "Tài liệu hướng dẫn"
        REPORT = "report", "Báo cáo"
        FORM = "form", "Biểu mẫu"

    process = models.ForeignKey(StandardProcess, null=True, blank=True, on_delete=models.SET_NULL, related_name="documents")
    title = models.CharField(max_length=255)
    kind = models.CharField(max_length=8, choices=Kind.choices, default=Kind.GUIDE)
    version = models.CharField(max_length=20, default="1.0")
    file = models.FileField(upload_to="standard_docs/", blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)


class TeachingScenario(models.Model):
    """Kịch bản dạy học tích hợp công nghệ (Blended Learning)."""
    class Phase(models.TextChoices):
        BEFORE = "before", "Trước giờ học"
        IN_CLASS = "in_class", "Trong giờ học"
        AFTER = "after", "Sau giờ học"

    course = models.ForeignKey("courses.Course", on_delete=models.CASCADE, related_name="scenarios")
    topic = models.ForeignKey("courses.Topic", null=True, blank=True, on_delete=models.SET_NULL, related_name="scenarios")
    title = models.CharField(max_length=200)
    phase = models.CharField(max_length=8, choices=Phase.choices, default=Phase.IN_CLASS)
    objectives = models.TextField(blank=True)
    activities = models.JSONField(default=list, blank=True, help_text="Danh sách hoạt động: công cụ, thời lượng, vai trò")
    duration_min = models.PositiveSmallIntegerField(null=True, blank=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    version = models.CharField(max_length=20, default="1.0")


class ImplementationGuideline(models.Model):
    class Audience(models.TextChoices):
        LECTURER = "lecturer", "Giảng viên"
        STUDENT = "student", "Sinh viên"
        ADMIN = "admin", "Quản trị viên"

    process = models.ForeignKey(StandardProcess, null=True, blank=True, on_delete=models.SET_NULL, related_name="guidelines")
    audience = models.CharField(max_length=8, choices=Audience.choices)
    title = models.CharField(max_length=200)
    content = models.TextField()
    version = models.CharField(max_length=20, default="1.0")
