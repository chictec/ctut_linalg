from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import Group

from core.admin_base import USER_FORMS, ModelAdmin, StackedInline, register_remaining

from .models import LecturerProfile, StudentProfile, User

CTUT = ("CTUT", {"fields": ("role", "is_researcher")})


class StudentInline(StackedInline):
    model = StudentProfile
    extra = 0


class LecturerInline(StackedInline):
    model = LecturerProfile
    extra = 0


@admin.register(User)
class CtutUserAdmin(UserAdmin, ModelAdmin):
    form = USER_FORMS.get("form", UserAdmin.form)
    add_form = USER_FORMS.get("add_form", UserAdmin.add_form)
    change_password_form = USER_FORMS.get("change_password_form", UserAdmin.change_password_form)
    list_display = ("username", "get_full_name", "role", "is_researcher", "is_staff", "is_active")
    list_filter = ("role", "is_researcher", "is_staff", "is_active")
    search_fields = ("username", "first_name", "last_name", "student_profile__student_code", "lecturer_profile__staff_code")
    fieldsets = UserAdmin.fieldsets + (CTUT,)
    add_fieldsets = UserAdmin.add_fieldsets + (CTUT,)
    inlines = [StudentInline, LecturerInline]
    actions = ["grant_lecturer_access", "grant_researcher_access"]

    @admin.action(description="Cấp quyền đăng nhập trang quản trị cho giảng viên (nhóm 'Giảng viên')")
    def grant_lecturer_access(self, request, queryset):
        group = Group.objects.filter(name="Giảng viên").first()
        if group is None:
            self.message_user(request, "Chưa có nhóm quyền 'Giảng viên'. Hãy chạy: python manage.py setup_admin_groups", messages.ERROR)
            return
        n = 0
        for u in queryset.filter(role=User.Role.LECTURER):
            u.is_staff = True
            u.save(update_fields=["is_staff"])
            u.groups.add(group)
            n += 1
        self.message_user(request, f"Đã cấp quyền cho {n} giảng viên (bỏ qua tài khoản không phải giảng viên).", messages.SUCCESS)

    @admin.action(description="Thêm vào nhóm nghiên cứu (nhóm quyền 'Nhóm nghiên cứu')")
    def grant_researcher_access(self, request, queryset):
        group = Group.objects.filter(name="Nhóm nghiên cứu").first()
        lec = Group.objects.filter(name="Giảng viên").first()
        if group is None or lec is None:
            self.message_user(request, "Chưa có nhóm quyền. Hãy chạy: python manage.py setup_admin_groups", messages.ERROR)
            return
        n = 0
        for u in queryset.filter(role=User.Role.LECTURER):
            u.is_staff, u.is_researcher = True, True
            u.save(update_fields=["is_staff", "is_researcher"])
            u.groups.add(lec, group)
            n += 1
        self.message_user(request, f"Đã thêm {n} giảng viên vào nhóm nghiên cứu.", messages.SUCCESS)


@admin.register(StudentProfile)
class StudentProfileAdmin(ModelAdmin):
    list_display = ("student_code", "user", "admin_class")
    search_fields = ("student_code", "user__username", "user__first_name", "user__last_name")
    list_filter = ("admin_class__major",)


register_remaining("accounts")
