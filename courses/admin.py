from django.contrib import admin

from core.admin_base import ModelAdmin, TabularInline, register_remaining

from .models import CLO, Chapter, ChapterCLO, ClassSection, Course, Enrollment, Lesson, Topic


class TopicInline(TabularInline):
    model = Topic
    extra = 0


class ChapterCLOInline(TabularInline):
    model = ChapterCLO
    extra = 0


@admin.register(Chapter)
class ChapterAdmin(ModelAdmin):
    list_display = ("__str__", "course")
    inlines = [TopicInline, ChapterCLOInline]


@admin.register(Course)
class CourseAdmin(ModelAdmin):
    list_display = ("code", "name", "credits")
    search_fields = ("code", "name")


@admin.register(CLO)
class CLOAdmin(ModelAdmin):
    list_display = ("__str__", "domain", "bloom_level")


@admin.register(Topic)
class TopicAdmin(ModelAdmin):
    list_display = ("__str__", "chapter")
    list_filter = ("chapter",)
    search_fields = ("title",)


@admin.register(Lesson)
class LessonAdmin(ModelAdmin):
    list_display = ("title", "topic", "status", "created_by")
    list_filter = ("status", "topic__chapter")
    search_fields = ("title",)
    scope_lookups = ("created_by",)
    owner_field = "created_by"


class EnrollmentInline(TabularInline):
    model = Enrollment
    extra = 0


@admin.register(ClassSection)
class ClassSectionAdmin(ModelAdmin):
    list_display = ("code", "course", "semester", "lecturer", "is_active")
    list_filter = ("semester", "is_active")
    search_fields = ("code",)
    inlines = [EnrollmentInline]
    scope_lookups = ("lecturer",)
    owner_field = "lecturer"


@admin.register(Enrollment)
class EnrollmentAdmin(ModelAdmin):
    list_display = ("section", "student", "joined_at")
    list_filter = ("section__semester",)
    search_fields = ("student__username", "student__student_profile__student_code")
    scope_lookups = ("section__lecturer",)
    own_section_fields = ("section",)


register_remaining("courses")
