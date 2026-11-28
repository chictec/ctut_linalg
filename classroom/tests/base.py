from datetime import timedelta

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from assessment.models import Assessment, AssessmentQuestion, Question
from classroom import services as S
from courses.models import Chapter, ClassSection, Course, Enrollment, Semester, Topic


class World(TestCase):
    """Một học phần CB003 (đã nạp), một giảng viên với một lớp, hai sinh viên đã ghi danh, một giảng viên khác."""

    def setUp(self):
        cache.clear()
        call_command("seed_course", verbosity=0)
        self.course = Course.objects.get(code="CB003")
        self.ch1 = Chapter.objects.get(course=self.course, order=1)
        self.ch2 = Chapter.objects.get(course=self.course, order=2)
        self.topic1 = Topic.objects.filter(chapter=self.ch1).first()
        self.sem = Semester.objects.create(code="2026-2", name="HK2 2026")
        self.gv = User.objects.create_user("gv1", password="x-test-pass", role="lecturer", is_staff=True, first_name="Cô Lan")
        self.gv2 = User.objects.create_user("gv2", password="x-test-pass", role="lecturer", is_staff=True)
        self.admin = User.objects.create_superuser("root", password="x-test-pass")
        self.sec = ClassSection.objects.create(course=self.course, semester=self.sem, code="DH26-A", lecturer=self.gv)
        self.sec2 = ClassSection.objects.create(course=self.course, semester=self.sem, code="DH26-B", lecturer=self.gv2)
        self.s1 = User.objects.create_user("sv1", password="x-test-pass", role="student", first_name="An")
        self.s2 = User.objects.create_user("sv2", password="x-test-pass", role="student", first_name="Bình")
        self.s3 = User.objects.create_user("sv3", password="x-test-pass", role="student", first_name="Chi")
        for s in (self.s1, self.s2):
            Enrollment.objects.create(section=self.sec, student=s)
        Enrollment.objects.create(section=self.sec2, student=self.s3)

    def make_test(self, section=None, chapter=None, published=True, opens=None, closes=None, limit=None, attempts=1, show="after_close"):
        now = timezone.now()
        a = Assessment.objects.create(section=section or self.sec, chapter=chapter or self.ch1, title="Kiểm tra chương 1",
                                      purpose=Assessment.Purpose.FORMATIVE, opens_at=opens if opens is not None else now - timedelta(hours=1),
                                      closes_at=closes if closes is not None else now + timedelta(hours=1), time_limit_min=limit, max_attempts=attempts,
                                      is_published=published, show_answers=show, created_by=self.gv)
        q1 = S.create_question(self.gv, self.topic1, "mcq", "2 + 2 = ?", options=[("3", False), ("4", True), ("5", False)])
        q2 = S.create_question(self.gv, self.topic1, "true_false", "det I = 1", value="true")
        q3 = S.create_question(self.gv, self.topic1, "numeric", "det [[1,2],[3,4]] = ?", value="-2", tolerance="0.01")
        for i, q in enumerate((q1, q2, q3)):
            AssessmentQuestion.objects.create(assessment=a, question=q, order=i, points=1)
        return a, (q1, q2, q3)

    def answers(self, qs, mcq_ok=True, tf_ok=True, num="-2"):
        q1, q2, q3 = qs
        o1 = q1.options.filter(is_correct=mcq_ok).first().pk
        o2 = q2.options.filter(is_correct=tf_ok).first().pk
        return {f"q{q1.pk}": str(o1), f"q{q2.pk}": str(o2), f"q{q3.pk}": num}
