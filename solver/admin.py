from django.contrib import admin

from core.admin_base import ModelAdmin, ReadOnlyModelAdmin, ReadOnlyTabularInline, register_remaining

from .models import ProblemType, Solution, SolutionStep, SolutionVerification, SolveLog


class StepInline(ReadOnlyTabularInline):
    model = SolutionStep
    fields = ("order", "title", "explanation", "verification_status", "generated_by")


class VerificationInline(ReadOnlyTabularInline):
    model = SolutionVerification
    fields = ("check_name", "passed", "detail")


@admin.register(Solution)
class SolutionAdmin(ReadOnlyModelAdmin):
    list_display = ("id", "problem", "user", "verified", "n_steps", "duration_ms", "is_saved", "created_at")
    list_filter = ("verified", "is_saved", "problem__problem_type")
    search_fields = ("user__username",)
    inlines = [VerificationInline, StepInline]


@admin.register(SolveLog)
class SolveLogAdmin(ReadOnlyModelAdmin):
    list_display = ("created_at", "problem_type", "method", "ok", "verified", "n_steps", "duration_ms", "embed", "user")
    # Không dùng date_hierarchy: nó bắt MySQL đổi múi giờ (CONVERT_TZ) và báo lỗi nếu CSDL chưa nạp bảng múi giờ
    # (thường gặp trên MySQL cài ở Windows). DateFieldListFilter chỉ dùng phép so sánh khoảng nên chạy ở mọi CSDL.
    list_filter = ("problem_type", "ok", "verified", "embed", ("created_at", admin.DateFieldListFilter))


@admin.register(ProblemType)
class ProblemTypeAdmin(ModelAdmin):
    list_display = ("code", "name", "topic", "is_active")


register_remaining("solver")
