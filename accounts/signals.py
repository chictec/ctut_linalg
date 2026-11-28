from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import LecturerProfile, StudentProfile, User


@receiver(post_save, sender=User)
def ensure_profile(sender, instance, **kwargs):
    """Mỗi tài khoản sinh viên/giảng viên luôn có hồ sơ tương ứng."""
    if kwargs.get("raw"):  # đang nạp fixture (loaddata): hồ sơ sẽ được nạp từ chính tệp sao lưu
        return
    if instance.role == User.Role.STUDENT:
        StudentProfile.objects.get_or_create(user=instance)
    elif instance.role == User.Role.LECTURER:
        LecturerProfile.objects.get_or_create(user=instance)


from django.contrib.auth.signals import user_logged_in  # noqa: E402


@receiver(user_logged_in)
def flag_temp_password(sender, request, user, **kwargs):
    """Tài khoản có mật khẩu tạm (do giảng viên tạo): đánh dấu phiên để middleware buộc đổi mật khẩu."""
    from .models import StudentProfile
    if request is not None and StudentProfile.objects.filter(user=user, must_change_password=True).exists():
        request.session["must_change_password"] = True
