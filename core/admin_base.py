"""Lớp nền cho mọi ModelAdmin của dự án: tương thích Unfold/Jazzmin/mặc định, phạm vi dữ liệu theo giảng viên."""
from django.apps import apps
from django.conf import settings
from django.contrib import admin
from django.contrib.admin.sites import AlreadyRegistered
from django.db.models import Q

if "unfold" in settings.INSTALLED_APPS:
    from unfold.admin import ModelAdmin as _ModelAdmin
    from unfold.admin import StackedInline as _StackedInline
    from unfold.admin import TabularInline as _TabularInline
    from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

    USER_FORMS = {"form": UserChangeForm, "add_form": UserCreationForm, "change_password_form": AdminPasswordChangeForm}
else:
    _ModelAdmin, _StackedInline, _TabularInline = admin.ModelAdmin, admin.StackedInline, admin.TabularInline
    USER_FORMS = {}


def is_global(user) -> bool:
    """Quản trị viên: thấy toàn bộ dữ liệu. Giảng viên: chỉ dữ liệu thuộc phạm vi của mình."""
    return user.is_superuser or getattr(user, "role", None) == "admin"


class ScopedMixin:
    """scope_lookups: các đường dẫn tới giảng viên sở hữu (nối bằng OR) – giảng viên chỉ thấy bản ghi khớp.
    owner_field: trường người tạo/sở hữu, tự gán là người đăng nhập và ẩn đi với giảng viên.
    own_section_fields: trường khóa ngoại tới lớp học phần, chỉ cho chọn lớp của chính mình.
    """
    scope_lookups: tuple = ()
    owner_field: str | None = None
    own_section_fields: tuple = ()

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if is_global(request.user) or not self.scope_lookups:
            return qs
        q = Q()
        for lookup in self.scope_lookups:
            q |= Q(**{lookup: request.user})
        return qs.filter(q).distinct()

    def get_exclude(self, request, obj=None):
        exclude = list(super().get_exclude(request, obj) or [])
        if self.owner_field and not is_global(request.user):
            exclude.append(self.owner_field)
        return exclude

    def save_model(self, request, obj, form, change):
        if self.owner_field and not change and not getattr(obj, f"{self.owner_field}_id", None):
            setattr(obj, self.owner_field, request.user)
        super().save_model(request, obj, form, change)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name in self.own_section_fields and not is_global(request.user):
            from courses.models import ClassSection
            kwargs["queryset"] = ClassSection.objects.filter(lecturer=request.user)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


class ModelAdmin(ScopedMixin, _ModelAdmin):
    pass


class ReadOnlyModelAdmin(ModelAdmin):
    """Dữ liệu nhật ký/kết quả: chỉ xem, không thêm/sửa; chỉ quản trị viên được xóa."""
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


class TabularInline(_TabularInline):
    pass


class StackedInline(_StackedInline):
    pass


class ReadOnlyTabularInline(TabularInline):
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


def register_remaining(app_label: str):
    """Đăng ký mọi model chưa có ModelAdmin riêng."""
    for model in apps.get_app_config(app_label).get_models():
        try:
            admin.site.register(model, ModelAdmin)
        except AlreadyRegistered:
            pass
