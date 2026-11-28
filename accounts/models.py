from django.contrib.auth.models import AbstractUser
from django.db import models


class Department(models.Model):
    code = models.CharField("Mã đơn vị", max_length=20, unique=True)
    name = models.CharField("Tên khoa/bộ môn", max_length=160)

    class Meta:
        verbose_name = "Khoa/Bộ môn"
        verbose_name_plural = "Khoa/Bộ môn"

    def __str__(self):
        return self.name


class Major(models.Model):
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="majors")
    code = models.CharField("Mã ngành", max_length=20, unique=True)
    name = models.CharField("Tên ngành", max_length=160)

    class Meta:
        verbose_name = "Ngành"
        verbose_name_plural = "Ngành"

    def __str__(self):
        return self.name


class AdminClass(models.Model):
    """Lớp sinh hoạt/lớp ngành (khác với lớp học phần)."""
    major = models.ForeignKey(Major, on_delete=models.PROTECT, related_name="admin_classes")
    code = models.CharField("Mã lớp", max_length=30, unique=True)
    cohort = models.CharField("Khóa", max_length=10, blank=True)

    class Meta:
        verbose_name = "Lớp sinh hoạt"
        verbose_name_plural = "Lớp sinh hoạt"

    def __str__(self):
        return self.code


class User(AbstractUser):
    """Một tài khoản – ba nhóm người dùng: Quản trị viên, Giảng viên, Sinh viên.

    Nhóm nghiên cứu trong tài liệu phân tích là *năng lực bổ sung* của giảng viên (is_researcher),
    không phải nhóm người dùng thứ tư.
    """

    class Role(models.TextChoices):
        ADMIN = "admin", "Quản trị viên"
        LECTURER = "lecturer", "Giảng viên"
        STUDENT = "student", "Sinh viên"

    role = models.CharField("Vai trò", max_length=10, choices=Role.choices, default=Role.STUDENT, db_index=True)
    is_researcher = models.BooleanField("Thành viên nhóm nghiên cứu", default=False,
                                        help_text="Được xem dữ liệu thực nghiệm (ẩn danh) và xuất dữ liệu nghiên cứu")

    class Meta:
        verbose_name = "Người dùng"
        verbose_name_plural = "Người dùng"

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

    @property
    def is_student(self) -> bool:
        return self.role == self.Role.STUDENT

    @property
    def is_lecturer(self) -> bool:
        return self.role == self.Role.LECTURER

    @property
    def is_site_admin(self) -> bool:
        return self.role == self.Role.ADMIN

    @property
    def can_research(self) -> bool:
        return self.is_site_admin or (self.is_lecturer and self.is_researcher)

    def __str__(self):
        return self.get_full_name() or self.username


class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student_profile")
    student_code = models.CharField("Mã sinh viên", max_length=20, unique=True, null=True, blank=True)
    admin_class = models.ForeignKey(AdminClass, null=True, blank=True, on_delete=models.SET_NULL, related_name="students")

    class Meta:
        verbose_name = "Hồ sơ sinh viên"
        verbose_name_plural = "Hồ sơ sinh viên"

    def __str__(self):
        return self.student_code or self.user.username
    # Tài khoản do giảng viên tạo có mật khẩu tạm: bắt buộc đổi ở lần đăng nhập đầu tiên
    must_change_password = models.BooleanField(default=False)



class LecturerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="lecturer_profile")
    staff_code = models.CharField("Mã giảng viên", max_length=20, unique=True, null=True, blank=True)
    department = models.ForeignKey(Department, null=True, blank=True, on_delete=models.SET_NULL, related_name="lecturers")
    academic_title = models.CharField("Học hàm/học vị", max_length=40, blank=True)

    class Meta:
        verbose_name = "Hồ sơ giảng viên"
        verbose_name_plural = "Hồ sơ giảng viên"

    def __str__(self):
        return self.staff_code or self.user.username
