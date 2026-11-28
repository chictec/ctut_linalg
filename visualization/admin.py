from django.contrib import admin

from core.admin_base import ModelAdmin, ReadOnlyModelAdmin, register_remaining

from .models import VizSession, VizTemplate


@admin.register(VizTemplate)
class VizTemplateAdmin(ModelAdmin):
    list_display = ("title", "slug", "kind", "topic", "is_active")
    list_filter = ("kind", "is_active")
    search_fields = ("title", "slug")


@admin.register(VizSession)
class VizSessionAdmin(ReadOnlyModelAdmin):
    list_display = ("template", "user", "n_interactions", "duration_s", "created_at")


register_remaining("visualization")
