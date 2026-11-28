from django.conf import settings
from django.db import models


class Resource(models.Model):
    """Học liệu số (`learning_resources`). Kho tài nguyên có kiểm soát."""
    class Kind(models.TextChoices):
        TEXT = "text", "Văn bản"
        PDF = "pdf", "PDF"
        NOTEBOOK = "notebook", "Jupyter Notebook"
        VIDEO = "video", "Video"
        LINK = "link", "Liên kết ngoài"
        EXERCISE = "exercise", "Bài tập"

    class Status(models.TextChoices):
        DRAFT = "draft", "Nháp"
        PENDING = "pending", "Chờ duyệt"
        APPROVED = "approved", "Đã duyệt"
        ARCHIVED = "archived", "Lưu trữ"

    title = models.CharField(max_length=255)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    topics = models.ManyToManyField("courses.Topic", through="ResourceTopic", related_name="resources", blank=True)
    file = models.FileField(upload_to="resources/%Y/%m/", blank=True)
    url = models.URLField(blank=True)
    body = models.TextField("Nội dung văn bản", blank=True)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT, db_index=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="uploaded_resources")
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="approved_resources")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Học liệu"
        verbose_name_plural = "Học liệu"

    def __str__(self):
        return self.title


class ResourceTopic(models.Model):
    resource = models.ForeignKey(Resource, on_delete=models.CASCADE)
    topic = models.ForeignKey("courses.Topic", on_delete=models.CASCADE)

    class Meta:
        unique_together = [("resource", "topic")]


class LessonResource(models.Model):
    """LESSON N:N RESOURCE."""
    lesson = models.ForeignKey("courses.Lesson", on_delete=models.CASCADE, related_name="lesson_resources")
    resource = models.ForeignKey(Resource, on_delete=models.CASCADE, related_name="lesson_resources")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        unique_together = [("lesson", "resource")]
        ordering = ["lesson", "order"]


class ResourceView(models.Model):
    resource = models.ForeignKey(Resource, on_delete=models.CASCADE, related_name="views")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    viewed_at = models.DateTimeField(auto_now_add=True, db_index=True)


# ---- Cơ sở tri thức cho RAG (thiết kế mở rộng; chỉ dùng khi triển khai truy xuất) ----
class KnowledgeDocument(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Chờ lập chỉ mục"
        INDEXED = "indexed", "Đã lập chỉ mục"
        FAILED = "failed", "Lỗi"

    resource = models.ForeignKey(Resource, null=True, blank=True, on_delete=models.SET_NULL, related_name="knowledge_documents")
    title = models.CharField(max_length=255)
    content_hash = models.CharField(max_length=64, blank=True, db_index=True)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)


class KnowledgeChunk(models.Model):
    document = models.ForeignKey(KnowledgeDocument, on_delete=models.CASCADE, related_name="chunks")
    order = models.PositiveIntegerField()
    text = models.TextField()
    token_count = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = [("document", "order")]
        ordering = ["document", "order"]


class Embedding(models.Model):
    chunk = models.ForeignKey(KnowledgeChunk, on_delete=models.CASCADE, related_name="embeddings")
    model_name = models.CharField(max_length=80)
    dimension = models.PositiveIntegerField()
    vector = models.JSONField(help_text="Có thể chuyển sang pgvector khi dùng PostgreSQL")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("chunk", "model_name")]
