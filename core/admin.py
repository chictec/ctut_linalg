from django.contrib import admin

from .admin_base import ReadOnlyModelAdmin, register_remaining
from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(ReadOnlyModelAdmin):
    list_display = ("created_at", "actor", "action", "target_type", "target_id")
    list_filter = ("action",)


register_remaining("core")
