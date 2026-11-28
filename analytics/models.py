"""Phân tích học tập: hoạt động, tiến độ theo chủ đề, hồ sơ và gợi ý học tập."""
from django.conf import settings
from django.db import models


class LearningActivity(models.Model):
    class Type(models.TextChoices):
        VIEW_LESSON = "VIEW_LESSON", "Xem bài học"
        VIEW_RESOURCE = "VIEW_RESOURCE", "Xem học liệu"
        SOLVE = "SOLVE", "Giải bài"
        VIEW_STEP = "VIEW_STEP", "Xem bước giải"
        ASK_AI = "ASK_AI", "Hỏi AI"
        VIEW_VISUAL = "VIEW_VISUAL", "Xem trực quan hóa"
        QUIZ_START = "QUIZ_START", "Bắt đầu bài kiểm tra"
        QUIZ_SUBMIT = "QUIZ_SUBMIT", "Nộp bài kiểm tra"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="activities")
    activity_type = models.CharField(max_length=14, choices=Type.choices, db_index=True)
    section = models.ForeignKey("courses.ClassSection", null=True, blank=True, on_delete=models.SET_NULL)
    topic = models.ForeignKey("courses.Topic", null=True, blank=True, on_delete=models.SET_NULL)
    lesson = models.ForeignKey("courses.Lesson", null=True, blank=True, on_delete=models.SET_NULL)
    ref_type = models.CharField(max_length=30, blank=True, help_text="solution, attempt, visualization, resource…")
    ref_id = models.CharField(max_length=40, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "created_at"])]


class TopicProgress(models.Model):
    class Status(models.TextChoices):
        NOT_STARTED = "not_started", "Chưa bắt đầu"
        IN_PROGRESS = "in_progress", "Đang học"
        MASTERED = "mastered", "Đã thành thạo"

    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="topic_progress")
    topic = models.ForeignKey("courses.Topic", on_delete=models.CASCADE, related_name="progress")
    mastery = models.FloatField(default=0.0, help_text="0.0–1.0")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.NOT_STARTED)
    n_attempts = models.PositiveIntegerField(default=0)
    n_correct = models.PositiveIntegerField(default=0)
    time_spent_s = models.PositiveIntegerField(default=0)
    last_activity_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("student", "topic")]


class LearningProfile(models.Model):
    student = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="learning_profile")
    goals = models.TextField(blank=True)
    preferred_pace = models.CharField(max_length=20, blank=True)
    settings = models.JSONField(default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)


class Recommendation(models.Model):
    class Kind(models.TextChoices):
        REVIEW_TOPIC = "review_topic", "Ôn lại chủ đề"
        PRACTICE = "practice", "Luyện tập"
        RESOURCE = "resource", "Xem học liệu"
        VISUALIZATION = "visualization", "Xem trực quan hóa"

    class Status(models.TextChoices):
        NEW = "new", "Mới"
        SEEN = "seen", "Đã xem"
        DONE = "done", "Đã làm"
        DISMISSED = "dismissed", "Bỏ qua"

    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="recommendations")
    kind = models.CharField(max_length=14, choices=Kind.choices)
    topic = models.ForeignKey("courses.Topic", null=True, blank=True, on_delete=models.SET_NULL)
    resource = models.ForeignKey("library.Resource", null=True, blank=True, on_delete=models.SET_NULL)
    reason = models.TextField(blank=True)
    generated_by = models.CharField(max_length=6, choices=[("rule", "Quy tắc"), ("ai", "AI")], default="rule")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.NEW)
    created_at = models.DateTimeField(auto_now_add=True)
