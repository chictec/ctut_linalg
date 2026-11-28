from django.contrib import admin

from core.admin_base import ModelAdmin, TabularInline, register_remaining

from .models import Experiment, ExperimentGroup, ExperimentStudent, Survey, SurveyQuestion, TestResult


class GroupInline(TabularInline):
    model = ExperimentGroup
    extra = 0


@admin.register(Experiment)
class ExperimentAdmin(ModelAdmin):
    list_display = ("title", "course", "semester", "status", "start_date", "end_date")
    list_filter = ("status", "semester")
    inlines = [GroupInline]
    owner_field = "created_by"


class SurveyQuestionInline(TabularInline):
    model = SurveyQuestion
    extra = 0


@admin.register(Survey)
class SurveyAdmin(ModelAdmin):
    list_display = ("title", "kind", "version", "experiment")
    inlines = [SurveyQuestionInline]


@admin.register(ExperimentStudent)
class ExperimentStudentAdmin(ModelAdmin):
    list_display = ("participant_code", "experiment", "group", "consent_at", "withdrawn_at")
    list_filter = ("experiment", "group__group_type")
    search_fields = ("participant_code",)


@admin.register(TestResult)
class TestResultAdmin(ModelAdmin):
    list_display = ("experiment_test", "participant", "score", "max_score", "source")
    list_filter = ("experiment_test__test_type", "source")


register_remaining("research")
