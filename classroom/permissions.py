from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import get_object_or_404

from accounts.models import User
from courses.models import ClassSection, Enrollment


def is_lecturer(u) -> bool:
    return u.is_authenticated and (u.role == User.Role.LECTURER or u.is_superuser or u.role == User.Role.ADMIN)


def lecturer_required(view):
    """Chỉ giảng viên (hoặc quản trị viên). Chưa đăng nhập → trang đăng nhập; sinh viên → 403."""
    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not is_lecturer(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper


def section_for_lecturer(request, pk) -> ClassSection:
    """Lớp của chính giảng viên (quản trị viên: mọi lớp). Lớp của người khác → 404 (không tiết lộ lớp có tồn tại)."""
    sec = get_object_or_404(ClassSection.objects.select_related("course", "semester", "lecturer"), pk=pk)
    u = request.user
    if u.is_superuser or u.role == User.Role.ADMIN or sec.lecturer_id == u.id:
        return sec
    raise Http404


def section_for_student(request, pk) -> ClassSection:
    """Lớp mà sinh viên đã được ghi danh; ngược lại 404."""
    sec = get_object_or_404(ClassSection.objects.select_related("course", "semester", "lecturer"), pk=pk)
    if not Enrollment.objects.filter(section=sec, student=request.user).exists():
        raise Http404
    return sec
