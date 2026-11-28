from django.contrib import admin

from core.admin_base import ReadOnlyModelAdmin, ReadOnlyTabularInline, register_remaining

from .models import AIRequest, Conversation, Message


class MessageInline(ReadOnlyTabularInline):
    model = Message
    fields = ("role", "origin", "content", "verified", "created_at")


@admin.register(Conversation)
class ConversationAdmin(ReadOnlyModelAdmin):
    list_display = ("id", "user", "mode", "topic", "created_at")
    list_filter = ("mode",)
    inlines = [MessageInline]


@admin.register(AIRequest)
class AIRequestAdmin(ReadOnlyModelAdmin):
    list_display = ("created_at", "intent", "provider", "model", "prompt_tokens", "completion_tokens", "latency_ms", "error")
    list_filter = ("intent", "provider")


register_remaining("tutor")
