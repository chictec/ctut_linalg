from django.contrib import admin, messages

from core.admin_base import ModelAdmin, TabularInline, is_global, register_remaining

from .models import Resource, ResourceTopic


class ResourceTopicInline(TabularInline):
    model = ResourceTopic
    extra = 1


@admin.register(Resource)
class ResourceAdmin(ModelAdmin):
    list_display = ("title", "kind", "status", "uploaded_by", "created_at")
    list_filter = ("kind", "status")
    search_fields = ("title", "description")
    inlines = [ResourceTopicInline]
    scope_lookups = ("uploaded_by",)
    owner_field = "uploaded_by"
    actions = ["approve_resources"]

    def get_exclude(self, request, obj=None):
        ex = super().get_exclude(request, obj)
        if not is_global(request.user):
            ex.append("approved_by")
        return ex

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if db_field.name == "status" and not is_global(request.user):
            kwargs["choices"] = [c for c in Resource.Status.choices if c[0] in ("draft", "pending")]
        return super().formfield_for_choice_field(db_field, request, **kwargs)

    def get_readonly_fields(self, request, obj=None):
        ro = list(super().get_readonly_fields(request, obj))
        if not is_global(request.user) and obj is not None and obj.status in ("approved", "archived"):
            ro.append("status")  # giảng viên không sửa trạng thái sau khi đã duyệt
        return ro

    @admin.action(description="Duyệt các học liệu đã chọn")
    def approve_resources(self, request, queryset):
        if not is_global(request.user):
            self.message_user(request, "Chỉ quản trị viên được duyệt học liệu.", messages.ERROR)
            return
        n = queryset.exclude(status="approved").update(status="approved", approved_by=request.user)
        self.message_user(request, f"Đã duyệt {n} học liệu.", messages.SUCCESS)


register_remaining("library")
