"""Kiểm thử trang quản trị: hiển thị mọi model, phân quyền theo vai trò, phạm vi dữ liệu giảng viên, điều hướng."""
from django.contrib import admin
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from assessment.models import Question
from courses.models import ClassSection, Course, Lesson, Semester, Topic
from library.models import Resource


def mk(username, role, **kw):
    return User.objects.create_user(username=username, password="x-test-pass", role=role, **kw)


class AdminBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_course", verbosity=0)
        call_command("setup_admin_groups", verbosity=0)
        cls.root = User.objects.create_superuser("root", password="x-test-pass")
        cls.lec = mk("gv", "lecturer", is_staff=True)
        cls.lec.groups.add(Group.objects.get(name="Giảng viên"))
        cls.lec2 = mk("gv2", "lecturer", is_staff=True)
        cls.lec2.groups.add(Group.objects.get(name="Giảng viên"))
        cls.res = mk("gvnc", "lecturer", is_staff=True, is_researcher=True)
        cls.res.groups.add(*Group.objects.filter(name__in=["Giảng viên", "Nhóm nghiên cứu"]))
        cls.sv = mk("sv", "student")
        cls.topic = Topic.objects.first()
        cls.course = Course.objects.get()
        cls.sem = Semester.objects.create(code="2026-1", name="HK1")
        cls.sec_mine = ClassSection.objects.create(course=cls.course, semester=cls.sem, code="MINE", lecturer=cls.lec)
        cls.sec_other = ClassSection.objects.create(course=cls.course, semester=cls.sem, code="OTHER", lecturer=cls.lec2)


class AdminRenderTests(AdminBase):
    def test_every_registered_model_changelist_and_add_form_render_for_superuser(self):
        self.client.force_login(self.root)
        n = 0
        for model, ma in admin.site._registry.items():
            o = model._meta
            r = self.client.get(reverse(f"admin:{o.app_label}_{o.model_name}_changelist"))
            self.assertEqual(r.status_code, 200, f"changelist {o.label}")
            if ma.has_add_permission(type("R", (), {"user": self.root})()):
                r = self.client.get(reverse(f"admin:{o.app_label}_{o.model_name}_add"))
                self.assertEqual(r.status_code, 200, f"add {o.label}")
            n += 1
        self.assertGreaterEqual(n, 65)

    def test_dashboard_for_admin_has_kpis(self):
        self.client.force_login(self.root)
        r = self.client.get(reverse("admin:index"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Sinh viên")
        self.assertContains(r, "Lượt giải toán")


class AdminAccessTests(AdminBase):
    def test_student_cannot_enter_admin(self):
        self.client.force_login(self.sv)
        r = self.client.get(reverse("admin:index"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/admin/login/", r["Location"])

    def test_lecturer_permissions(self):
        self.client.force_login(self.lec)
        self.assertEqual(self.client.get(reverse("admin:assessment_question_changelist")).status_code, 200)
        for name in ("admin:accounts_user_changelist", "admin:research_experiment_changelist",
                     "admin:tutor_conversation_changelist", "admin:solver_solution_changelist"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403, name)

    def test_lecturer_sees_only_own_sections(self):
        self.client.force_login(self.lec)
        r = self.client.get(reverse("admin:courses_classsection_changelist"))
        self.assertContains(r, "MINE")
        self.assertNotContains(r, "OTHER")
        r = self.client.get(reverse("admin:courses_classsection_change", args=[self.sec_other.pk]))
        self.assertEqual(r.status_code, 302)  # đối tượng ngoài phạm vi: Django chuyển về danh sách

    def test_lecturer_dashboard_and_sidebar_hide_other_groups(self):
        self.client.force_login(self.lec)
        r = self.client.get(reverse("admin:index"))
        self.assertContains(r, "Lớp của tôi")
        self.assertContains(r, "/admin/assessment/question/")
        # Unfold vẫn in tiêu đề nhóm rỗng nhưng ẩn bằng CSS; điều cần kiểm tra là không có liên kết tới dữ liệu ngoài quyền
        for hidden in ("/admin/research/experiment/", "/admin/tutor/conversation/", "/admin/solver/solution/", "/admin/accounts/user/"):
            self.assertNotContains(r, hidden)

    def test_researcher_sees_research_menu(self):
        self.client.force_login(self.res)
        self.assertContains(self.client.get(reverse("admin:index")), "/admin/research/experiment/")
        self.assertEqual(self.client.get(reverse("admin:research_experiment_changelist")).status_code, 200)


class AdminOwnershipTests(AdminBase):
    def test_lecturer_add_lesson_sets_owner_and_hides_field(self):
        self.client.force_login(self.lec)
        url = reverse("admin:courses_lesson_add")
        self.assertNotContains(self.client.get(url), 'name="created_by"')
        r = self.client.post(url, {"topic": self.topic.pk, "order": 1, "title": "Bài 1", "status": "draft"})
        self.assertEqual(r.status_code, 302, getattr(r, "context", None) and r.context["adminform"].form.errors)
        self.assertEqual(Lesson.objects.get(title="Bài 1").created_by, self.lec)

    def test_lecturer_cannot_set_resource_approved(self):
        self.client.force_login(self.lec)
        url = reverse("admin:library_resource_add")
        prefix = self.client.get(url).context["inline_admin_formsets"][0].formset.prefix
        base = {"title": "T", "kind": "text", "status": "approved", "body": "x", "url": "", "description": "",
                f"{prefix}-TOTAL_FORMS": 0, f"{prefix}-INITIAL_FORMS": 0, f"{prefix}-MIN_NUM_FORMS": 0, f"{prefix}-MAX_NUM_FORMS": 1000}
        r = self.client.post(url, base)
        self.assertEqual(r.status_code, 200)  # form báo lỗi, không tạo bản ghi
        self.assertIn("status", r.context["adminform"].form.errors)
        self.assertFalse(Resource.objects.filter(title="T").exists())
        r = self.client.post(url, {**base, "status": "pending"})
        self.assertEqual(r.status_code, 302, r.context["adminform"].form.errors if r.context else "")
        self.assertEqual(Resource.objects.get(title="T").uploaded_by, self.lec)

    def test_only_admin_can_approve_resources_by_action(self):
        res = Resource.objects.create(title="R", kind="text", uploaded_by=self.lec, status="pending")
        url = reverse("admin:library_resource_changelist")
        self.client.force_login(self.root)
        self.client.post(url, {"action": "approve_resources", "_selected_action": [res.pk]})
        res.refresh_from_db()
        self.assertEqual((res.status, res.approved_by), ("approved", self.root))

    def test_lecturer_own_questions_only(self):
        q1 = Question.objects.create(topic=self.topic, stem="Câu của gv", created_by=self.lec)
        Question.objects.create(topic=self.topic, stem="Câu của gv2", created_by=self.lec2)
        self.client.force_login(self.lec)
        r = self.client.get(reverse("admin:assessment_question_changelist"))
        self.assertContains(r, "Câu của gv")
        self.assertNotContains(r, "Câu của gv2")
        self.assertEqual(self.client.get(reverse("admin:assessment_question_change", args=[q1.pk])).status_code, 200)


class AdminGroupCommandTests(TestCase):
    def test_idempotent_and_least_privilege(self):
        call_command("setup_admin_groups", verbosity=0)
        call_command("setup_admin_groups", verbosity=0)
        gv = Group.objects.get(name="Giảng viên")
        codes = set(gv.permissions.values_list("codename", flat=True))
        self.assertIn("add_question", codes)
        self.assertNotIn("view_user", codes)
        self.assertNotIn("view_solution", codes)
        self.assertNotIn("delete_classsection", codes)
        self.assertEqual(Group.objects.count(), 2)


class AdminTimezoneSafetyTests(AdminBase):
    """MySQL chưa nạp bảng múi giờ (mặc định trên Windows) làm hỏng mọi thao tác ngày dựa vào CONVERT_TZ."""

    def test_no_admin_uses_date_hierarchy(self):
        offenders = [m.__name__ for m, ma in admin.site._registry.items() if getattr(ma, "date_hierarchy", None)]
        self.assertEqual(offenders, [], "date_hierarchy cần bảng múi giờ của MySQL; dùng DateFieldListFilter thay thế")

    def test_solvelog_changelist_with_data_and_date_filter(self):
        from datetime import timedelta
        from django.utils import timezone
        from solver.models import SolveLog
        SolveLog.objects.create(problem_type="rank", ok=True, verified=True, n_steps=5)
        self.client.force_login(self.root)
        url = reverse("admin:solver_solvelog_changelist")
        self.assertEqual(self.client.get(url).status_code, 200)
        today = timezone.localdate()
        q = {"created_at__gte": (today - timedelta(days=1)).isoformat(), "created_at__lt": (today + timedelta(days=1)).isoformat()}
        r = self.client.get(url, q)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context["cl"].result_count, 1)
        r = self.client.get(url, {"created_at__gte": (today + timedelta(days=5)).isoformat()})
        self.assertEqual(r.context["cl"].result_count, 0)
