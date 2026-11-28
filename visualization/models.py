"""Module 2 – Trực quan hóa. Lưu dữ liệu và tham số để tái tạo hình, không chỉ lưu ảnh."""
from django.conf import settings
from django.db import models


class VizTemplate(models.Model):
    class Kind(models.TextChoices):
        VECTOR = "vector", "Vector và phép toán vector"
        SPAN = "span", "Không gian sinh / độc lập tuyến tính"
        PLANE = "plane", "Đường thẳng, mặt phẳng, hệ phương trình"
        LINEAR_MAP = "linear_map", "Phép biến đổi tuyến tính"
        EIGEN = "eigen", "Trị riêng, vector riêng"
        MATRIX = "matrix", "Ma trận, định thức (diện tích/thể tích)"

    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=200)
    kind = models.CharField(max_length=12, choices=Kind.choices)
    topic = models.ForeignKey("courses.Topic", null=True, blank=True, on_delete=models.SET_NULL, related_name="viz_templates")
    param_schema = models.JSONField(default=dict, blank=True, help_text="Mô tả tham số điều chỉnh được")
    default_params = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Mẫu trực quan hóa"
        verbose_name_plural = "Mẫu trực quan hóa"

    def __str__(self):
        return self.title


class Visualization(models.Model):
    class Library(models.TextChoices):
        MATPLOTLIB = "matplotlib", "Matplotlib"
        PLOTLY = "plotly", "Plotly"
        OTHER = "other", "Khác"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="visualizations")
    template = models.ForeignKey(VizTemplate, null=True, blank=True, on_delete=models.SET_NULL, related_name="visualizations")
    topic = models.ForeignKey("courses.Topic", null=True, blank=True, on_delete=models.SET_NULL, related_name="visualizations")
    visualization_type = models.CharField(max_length=12, choices=VizTemplate.Kind.choices)
    input_data = models.JSONField(default=dict)
    parameters = models.JSONField(default=dict, blank=True)
    library = models.CharField(max_length=10, choices=Library.choices, default=Library.PLOTLY)
    output_file = models.FileField(upload_to="viz/%Y/%m/", blank=True)
    output_url = models.URLField(blank=True)
    is_saved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]


class VizSession(models.Model):
    """Một lần tương tác (dữ liệu phân tích): tham số thay đổi, thời lượng."""
    template = models.ForeignKey(VizTemplate, on_delete=models.CASCADE, related_name="sessions")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    params = models.JSONField(default=dict, blank=True)
    n_interactions = models.PositiveIntegerField(default=0)
    duration_s = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
