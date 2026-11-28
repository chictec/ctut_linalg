"""Phân quyền theo vai trò (RBAC đơn giản, kiểm tra ở tầng view)."""
from functools import wraps

from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied

from .models import User


def _guard(test):
    def deco(view):
        @wraps(view)
        def wrapper(request, *a, **kw):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if not test(request.user):
                raise PermissionDenied
            return view(request, *a, **kw)
        return wrapper
    return deco


def role_required(*roles):
    return _guard(lambda u: u.role in roles)


researcher_required = _guard(lambda u: u.can_research)


class RoleRequiredMixin(UserPassesTestMixin):
    allowed_roles: tuple = ()

    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.role in self.allowed_roles


def managed_sections(user):
    """Các lớp học phần mà người dùng được phép quản lý."""
    from courses.models import ClassSection
    if user.role == User.Role.ADMIN:
        return ClassSection.objects.all()
    if user.role == User.Role.LECTURER:
        return ClassSection.objects.filter(lecturer=user)
    return ClassSection.objects.none()
