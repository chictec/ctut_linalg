"""Module 3 – AI Tutor. Tách nội dung do LLM sinh ra khỏi kết quả do solver xác định."""
from django.conf import settings
from django.db import models


class Conversation(models.Model):
    class Mode(models.TextChoices):
        QA = "qa", "Hỏi đáp"
        HINT = "hint", "Gợi ý từng bước"
        REVIEW = "review", "Ôn tập trước/sau giờ học"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conversations")
    section = models.ForeignKey("courses.ClassSection", null=True, blank=True, on_delete=models.SET_NULL)
    topic = models.ForeignKey("courses.Topic", null=True, blank=True, on_delete=models.SET_NULL)
    mode = models.CharField(max_length=8, choices=Mode.choices, default=Mode.QA)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]


class Message(models.Model):
    class Role(models.TextChoices):
        USER = "user", "Người dùng"
        ASSISTANT = "assistant", "Trợ lý"
        SYSTEM = "system", "Hệ thống"

    class Origin(models.TextChoices):
        USER = "user", "Người dùng nhập"
        LLM = "llm", "Mô hình ngôn ngữ sinh"
        SOLVER = "solver", "Thuật toán SymPy xác định"
        RETRIEVAL = "retrieval", "Trích từ học liệu"

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=10, choices=Role.choices)
    origin = models.CharField(max_length=10, choices=Origin.choices, default=Origin.USER)
    content = models.TextField()
    verified = models.BooleanField("Đã kiểm chứng bằng solver", null=True, blank=True)
    solution = models.ForeignKey("solver.Solution", null=True, blank=True, on_delete=models.SET_NULL, related_name="messages")
    hint_level = models.PositiveSmallIntegerField("Tầng gợi ý", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["conversation", "created_at"]


class MessageSource(models.Model):
    """Trích dẫn học liệu cho câu trả lời (hạn chế hallucination, minh bạch nguồn)."""
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="sources")
    chunk = models.ForeignKey("library.KnowledgeChunk", on_delete=models.CASCADE)
    score = models.FloatField(null=True, blank=True)


class AIRequest(models.Model):
    """`ai_requests`: mỗi lần gọi mô hình/công cụ – phục vụ chi phí, độ trễ, kiểm tra chất lượng."""
    class Intent(models.TextChoices):
        EXPLAIN = "explain", "Giải thích"
        HINT = "hint", "Gợi ý"
        QA = "qa", "Hỏi đáp"
        ERROR_ANALYSIS = "error_analysis", "Phân tích lỗi"
        GENERATE_QUESTION = "generate_question", "Sinh câu hỏi"

    message = models.ForeignKey(Message, null=True, blank=True, on_delete=models.SET_NULL, related_name="ai_requests")
    intent = models.CharField(max_length=18, choices=Intent.choices, default=Intent.QA)
    provider = models.CharField(max_length=40)
    model = models.CharField(max_length=80)
    tools_used = models.JSONField(default=list, blank=True, help_text="Ví dụ: sympy_solve, retrieve")
    prompt_tokens = models.PositiveIntegerField(default=0)
    completion_tokens = models.PositiveIntegerField(default=0)
    latency_ms = models.PositiveIntegerField(default=0)
    error = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)


class MessageFeedback(models.Model):
    """`ai_feedback`."""
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="feedback")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    helpful = models.BooleanField()
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("message", "user")]
