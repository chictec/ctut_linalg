from django.contrib import admin

from core.admin_base import ReadOnlyModelAdmin, register_remaining

from .models import LearningActivity, TopicProgress


@admin.register(LearningActivity)
class LearningActivityAdmin(ReadOnlyModelAdmin):
    list_display = ("created_at", "user", "activity_type", "topic")
    list_filter = ("activity_type",)
    scope_lookups = ("user__enrollments__section__lecturer",)


@admin.register(TopicProgress)
class TopicProgressAdmin(ReadOnlyModelAdmin):
    list_display = ("student", "topic", "mastery", "status", "n_attempts", "n_correct")
    list_filter = ("status", "topic__chapter")
    scope_lookups = ("student__enrollments__section__lecturer",)


register_remaining("analytics")
