"""Tạo (hoặc cập nhật) các nhóm quyền cho trang quản trị: 'Giảng viên' và 'Nhóm nghiên cứu'. Chạy lặp lại an toàn.

Quản trị viên dùng tài khoản superuser nên không cần nhóm. Sinh viên không có quyền vào trang quản trị (is_staff=False).
"""
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

FULL = ("add", "change", "delete", "view")
EDIT = ("add", "change", "view")
VIEW = ("view",)

LECTURER = {
    FULL: ["courses.lesson", "library.resource", "library.lessonresource", "library.resourcetopic", "assessment.questionbank",
           "assessment.question", "assessment.questionoption", "assessment.lessonquestion", "assessment.assessment",
           "assessment.assessmentquestion", "standardization.teachingscenario"],
    EDIT: ["courses.classsection"],
    ("add", "delete", "view"): ["courses.enrollment"],
    VIEW: ["courses.course", "courses.clo", "courses.chapter", "courses.topic", "courses.semester", "assessment.attempt",
           "assessment.studentanswer", "analytics.topicprogress", "analytics.learningactivity", "solver.problemtype",
           "visualization.viztemplate", "standardization.implementationguideline", "standardization.standardprocess",
           "standardization.standarddocument"],
}
RESEARCH = {
    FULL: ["research.experiment", "research.experimentgroup", "research.experimentstudent", "research.experimenttest",
           "research.testresult", "research.survey", "research.surveyquestion", "research.surveyoption"],
    VIEW: ["research.surveyresponse", "research.surveyanswer", "research.feedback"],
    ("add", "view"): ["research.researchexport"],
}


def apply(name, spec):
    group, _ = Group.objects.get_or_create(name=name)
    codes = []
    for actions, models in spec.items():
        for label in models:
            app, model = label.split(".")
            codes += [(app, f"{a}_{model}") for a in actions]
    perms = [Permission.objects.get(content_type__app_label=app, codename=code) for app, code in codes]
    group.permissions.set(perms)
    return group, len(perms)


class Command(BaseCommand):
    help = "Tạo nhóm quyền 'Giảng viên' và 'Nhóm nghiên cứu' cho trang quản trị."

    def handle(self, *args, **opts):
        for name, spec in (("Giảng viên", LECTURER), ("Nhóm nghiên cứu", RESEARCH)):
            _, n = apply(name, spec)
            self.stdout.write(self.style.SUCCESS(f"Nhóm '{name}': {n} quyền"))
