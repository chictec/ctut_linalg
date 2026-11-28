from django.conf import settings
from django.db import models


class Course(models.Model):
    code = models.CharField("Mã học phần", max_length=20, unique=True)
    name = models.CharField("Tên học phần", max_length=200)
    credits = models.PositiveSmallIntegerField("Số tín chỉ", default=2)

    class Meta:
        verbose_name = "Học phần"
        verbose_name_plural = "Học phần"

    def __str__(self):
        return f"{self.code} – {self.name}"


class CLO(models.Model):
    """Chuẩn đầu ra học phần (CLO) theo đề cương."""
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="clos")
    code = models.CharField(max_length=10)
    description = models.TextField("Mô tả")
    domain = models.CharField("Nhóm chuẩn đầu ra", max_length=40, blank=True)
    bloom_level = models.PositiveSmallIntegerField("Mức Bloom", null=True, blank=True)

    class Meta:
        unique_together = [("course", "code")]
        ordering = ["course", "code"]
        verbose_name = "Chuẩn đầu ra (CLO)"
        verbose_name_plural = "Chuẩn đầu ra (CLO)"

    def __str__(self):
        return f"{self.course.code}-{self.code}"


class Chapter(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="chapters")
    order = models.PositiveSmallIntegerField("Thứ tự")
    title = models.CharField("Tên chương", max_length=200)
    clos = models.ManyToManyField(CLO, through="ChapterCLO", related_name="chapters")

    class Meta:
        unique_together = [("course", "order")]
        ordering = ["course", "order"]
        verbose_name = "Chương"
        verbose_name_plural = "Chương"

    def __str__(self):
        return f"Chương {self.order}. {self.title}"


class ChapterCLO(models.Model):
    """Ma trận nội dung – CLO (Phụ lục đề cương): I / R / M."""
    class Level(models.TextChoices):
        I = "I", "Introduced"
        R = "R", "Reinforced"
        M = "M", "Mastery"

    chapter = models.ForeignKey(Chapter, on_delete=models.CASCADE)
    clo = models.ForeignKey(CLO, on_delete=models.CASCADE)
    level = models.CharField(max_length=1, choices=Level.choices)

    class Meta:
        unique_together = [("chapter", "clo")]


class Topic(models.Model):
    """Chủ đề/mục (1.1, 1.2, …) = `course_topics` trong tài liệu phân tích. Trục liên kết của toàn hệ thống."""
    chapter = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name="topics")
    order = models.PositiveSmallIntegerField("Thứ tự")
    title = models.CharField("Tên mục", max_length=200)

    class Meta:
        unique_together = [("chapter", "order")]
        ordering = ["chapter__order", "order"]
        verbose_name = "Chủ đề"
        verbose_name_plural = "Chủ đề"

    @property
    def number(self) -> str:
        return f"{self.chapter.order}.{self.order}"

    def __str__(self):
        return f"{self.number} {self.title}"


class Lesson(models.Model):
    """Bài học trong chủ đề: Course → Chapter/Topic → Lesson → Resource."""
    class Status(models.TextChoices):
        DRAFT = "draft", "Nháp"
        PUBLISHED = "published", "Đã xuất bản"

    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="lessons")
    order = models.PositiveSmallIntegerField(default=1)
    title = models.CharField(max_length=200)
    summary = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="lessons")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("topic", "order")]
        ordering = ["topic", "order"]
        verbose_name = "Bài học"
        verbose_name_plural = "Bài học"

    def __str__(self):
        return self.title


class Semester(models.Model):
    code = models.CharField("Mã học kỳ", max_length=20, unique=True, help_text="Ví dụ 2026-1")
    name = models.CharField(max_length=80)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)

    class Meta:
        ordering = ["-code"]
        verbose_name = "Học kỳ"
        verbose_name_plural = "Học kỳ"

    def __str__(self):
        return self.name


class ClassSection(models.Model):
    """Lớp học phần (`course_sections`) trong một học kỳ."""
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="sections")
    semester = models.ForeignKey(Semester, on_delete=models.PROTECT, related_name="sections")
    code = models.CharField("Mã lớp", max_length=30, unique=True)
    lecturer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="teaching_sections",
                                 limit_choices_to={"role": "lecturer"})
    is_active = models.BooleanField(default=True)
    students = models.ManyToManyField(settings.AUTH_USER_MODEL, through="Enrollment", related_name="enrolled_sections")

    class Meta:
        ordering = ["-semester__code", "code"]
        verbose_name = "Lớp học phần"
        verbose_name_plural = "Lớp học phần"

    def __str__(self):
        return f"{self.code} ({self.semester.code})"


class Enrollment(models.Model):
    section = models.ForeignKey(ClassSection, on_delete=models.CASCADE, related_name="enrollments")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="enrollments",
                                limit_choices_to={"role": "student"})
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("section", "student")]
        verbose_name = "Đăng ký lớp"
        verbose_name_plural = "Đăng ký lớp"


class SectionChapter(models.Model):
    """Trạng thái 'mở chương' của một lớp: giảng viên chỉ mở chương sau khi đã dạy; sinh viên chỉ thấy và làm bài của chương đã mở."""
    section = models.ForeignKey(ClassSection, on_delete=models.CASCADE, related_name="chapter_states")
    chapter = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name="section_states")
    is_open = models.BooleanField(default=False)
    opened_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["section", "chapter"], name="uniq_section_chapter")]

    def __str__(self):
        return f"{self.section} · chương {self.chapter.order}: {'mở' if self.is_open else 'đóng'}"
