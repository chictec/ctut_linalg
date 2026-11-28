from django.contrib import admin

from core.admin_base import ModelAdmin, ReadOnlyModelAdmin, ReadOnlyTabularInline, TabularInline, register_remaining

from .models import Assessment, AssessmentQuestion, Attempt, Question, QuestionBank, QuestionOption, StudentAnswer


class OptionInline(TabularInline):
    model = QuestionOption
    extra = 2


@admin.register(QuestionBank)
class QuestionBankAdmin(ModelAdmin):
    list_display = ("name", "course", "owner")
    scope_lookups = ("owner",)
    owner_field = "owner"


@admin.register(Question)
class QuestionAdmin(ModelAdmin):
    list_display = ("__str__", "topic", "kind", "bloom_level", "difficulty", "status", "source")
    list_filter = ("kind", "status", "source", "bloom_level", "topic__chapter")
    search_fields = ("stem",)
    inlines = [OptionInline]
    scope_lookups = ("created_by",)
    owner_field = "created_by"

    def get_exclude(self, request, obj=None):
        ex = super().get_exclude(request, obj)
        if not (request.user.is_superuser or getattr(request.user, "role", "") == "admin"):
            ex.append("reviewed_by")
        return ex


class AssessmentQuestionInline(TabularInline):
    model = AssessmentQuestion
    extra = 0


@admin.register(Assessment)
class AssessmentAdmin(ModelAdmin):
    list_display = ("title", "purpose", "section", "is_published", "created_by")
    list_filter = ("purpose", "is_published")
    search_fields = ("title",)
    inlines = [AssessmentQuestionInline]
    scope_lookups = ("created_by", "section__lecturer")
    owner_field = "created_by"
    own_section_fields = ("section",)


class AnswerInline(ReadOnlyTabularInline):
    model = StudentAnswer
    fields = ("question", "answer_text", "is_correct", "score", "hints_used", "used_ai")


@admin.register(Attempt)
class AttemptAdmin(ReadOnlyModelAdmin):
    list_display = ("assessment", "student", "attempt_no", "score", "max_score", "submitted_at")
    list_filter = ("assessment__purpose",)
    search_fields = ("student__username", "student__student_profile__student_code")
    inlines = [AnswerInline]
    scope_lookups = ("assessment__section__lecturer",)


@admin.register(StudentAnswer)
class StudentAnswerAdmin(ReadOnlyModelAdmin):
    list_display = ("attempt", "question", "is_correct", "score", "hints_used", "used_ai")
    list_filter = ("is_correct", "used_ai")
    scope_lookups = ("attempt__assessment__section__lecturer",)


register_remaining("assessment")
