"""Kiểm thử nền tảng: ràng buộc CSDL, phân quyền theo vai trò, seed, lưu lời giải, API v1, sinh tài liệu schema."""
import tempfile
from decimal import Decimal

from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from accounts.models import LecturerProfile, StudentProfile, User
from analytics.models import LearningActivity, TopicProgress
from assessment.models import Assessment, Attempt, Question
from courses.models import CLO, ChapterCLO, ClassSection, Enrollment, Semester, Topic
from research.models import Experiment, ExperimentGroup, ExperimentStudent, ExperimentTest, TestResult
from solver.models import Problem, Solution, SolveLog


def mk(username, role, **kw):
    return User.objects.create_user(username=username, password="x-test-pass", role=role, **kw)


class SeedTests(TestCase):
    def test_seed_is_idempotent_and_matches_syllabus(self):
        call_command("seed_course", verbosity=0)
        call_command("seed_course", verbosity=0)
        self.assertEqual(CLO.objects.count(), 5)
        self.assertEqual(Topic.objects.count(), 21)
        self.assertEqual(ChapterCLO.objects.count(), 20)
        lv = {(c.chapter.order, c.clo.code): c.level for c in ChapterCLO.objects.select_related("chapter", "clo")}
        self.assertEqual((lv[(2, "CLO1")], lv[(4, "CLO5")], lv[(3, "CLO1")]), ("M", "M", "I"))

    def test_problem_types_mapped_to_topics(self):
        call_command("seed_course", verbosity=0)
        from solver.models import ProblemType
        self.assertEqual(ProblemType.objects.count(), 13)
        self.assertEqual(ProblemType.objects.get(code="eigen").topic.number, "4.3")
        self.assertEqual(ProblemType.objects.get(code="quadratic").topic.number, "4.5")
        self.assertEqual(ProblemType.objects.get(code="parametric").topic.number, "2.4")

    def test_demo_users_and_profiles(self):
        call_command("seed_course", "--demo", verbosity=0)
        self.assertEqual(ClassSection.objects.get(code="CB003-DEMO").enrollments.count(), 2)
        self.assertEqual(User.objects.get(username="sv_demo1").student_profile.student_code, "SVDEMO1")
        self.assertTrue(User.objects.get(username="gv_demo").can_research)


class ConstraintTests(TestCase):
    def setUp(self):
        call_command("seed_course", verbosity=0)
        self.lec = mk("gv", User.Role.LECTURER)
        self.sv = mk("sv", User.Role.STUDENT)
        self.topic = Topic.objects.first()
        self.sem = Semester.objects.create(code="2026-1", name="HK1 2026")
        self.sec = ClassSection.objects.create(course=self.topic.chapter.course, semester=self.sem, code="L1", lecturer=self.lec)

    def test_profiles_auto_created(self):
        self.assertTrue(StudentProfile.objects.filter(user=self.sv).exists())
        self.assertTrue(LecturerProfile.objects.filter(user=self.lec).exists())

    def test_unique_student_code(self):
        self.sv.student_profile.student_code = "B001"
        self.sv.student_profile.save()
        other = mk("sv2", User.Role.STUDENT)
        other.student_profile.student_code = "B001"
        with self.assertRaises(IntegrityError), transaction.atomic():
            other.student_profile.save()

    def test_superuser_forced_admin_role(self):
        self.assertEqual(User.objects.create_superuser("root", password="x-test-pass").role, User.Role.ADMIN)

    def test_researcher_flag_only_effective_for_lecturer_or_admin(self):
        self.assertFalse(self.lec.can_research)
        self.lec.is_researcher = True
        self.assertTrue(self.lec.can_research)
        self.sv.is_researcher = True
        self.assertFalse(self.sv.can_research)

    def test_no_duplicate_enrollment(self):
        Enrollment.objects.create(section=self.sec, student=self.sv)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Enrollment.objects.create(section=self.sec, student=self.sv)

    def test_one_progress_row_per_student_topic(self):
        TopicProgress.objects.create(student=self.sv, topic=self.topic, mastery=0.4)
        with self.assertRaises(IntegrityError), transaction.atomic():
            TopicProgress.objects.create(student=self.sv, topic=self.topic, mastery=0.9)

    def test_question_protected_once_answered(self):
        q = Question.objects.create(topic=self.topic, stem="Tính det A", created_by=self.lec, solver_type="determinant")
        a = Assessment.objects.create(title="Pre", purpose="pretest", section=self.sec, created_by=self.lec)
        a.assessmentquestion_set.create(question=q, points=Decimal("2"))
        att = Attempt.objects.create(assessment=a, student=self.sv)
        att.answers.create(question=q, answer_text="5", is_correct=True, score=Decimal("2"), hints_used=1, used_ai=False)
        with self.assertRaises(Exception):
            q.delete()


class ExperimentDesignTests(TestCase):
    def setUp(self):
        call_command("seed_course", verbosity=0)
        self.lec = mk("gv", User.Role.LECTURER)
        self.topic = Topic.objects.first()
        self.course = self.topic.chapter.course
        self.sem = Semester.objects.create(code="2026-2", name="HK2 2026")
        self.sec = ClassSection.objects.create(course=self.course, semester=self.sem, code="L2", lecturer=self.lec)
        self.exp1 = Experiment.objects.create(title="TN1", course=self.course, semester=self.sem)
        self.exp2 = Experiment.objects.create(title="TN2", course=self.course, semester=self.sem)
        self.g1 = ExperimentGroup.objects.create(experiment=self.exp1, name="E", group_type="EXPERIMENTAL")
        self.c1 = ExperimentGroup.objects.create(experiment=self.exp1, name="C", group_type="CONTROL")
        self.g2 = ExperimentGroup.objects.create(experiment=self.exp2, name="E", group_type="EXPERIMENTAL")
        self.sv = mk("sv", User.Role.STUDENT)

    def test_student_can_join_several_experiments(self):
        ExperimentStudent.objects.create(group=self.g1, student=self.sv, participant_code="P001")
        ExperimentStudent.objects.create(group=self.g2, student=self.sv, participant_code="P002")
        self.assertEqual(self.sv.participations.count(), 2)

    def test_one_group_per_student_per_experiment(self):
        ExperimentStudent.objects.create(group=self.g1, student=self.sv, participant_code="P001")
        with self.assertRaises(IntegrityError), transaction.atomic():
            ExperimentStudent.objects.create(group=self.c1, student=self.sv, participant_code="P003")

    def test_experiment_derived_from_group(self):
        p = ExperimentStudent.objects.create(group=self.g2, student=self.sv, participant_code="P009")
        self.assertEqual(p.experiment_id, self.exp2.id)

    def test_pre_post_results_and_score_range(self):
        p = ExperimentStudent.objects.create(group=self.g1, student=self.sv, participant_code="P001")
        pre = ExperimentTest.objects.create(experiment=self.exp1, test_type="PRE_TEST", title="Pre")
        TestResult.objects.create(experiment_test=pre, participant=p, score=Decimal("6.5"))
        with self.assertRaises(IntegrityError), transaction.atomic():
            TestResult.objects.create(experiment_test=pre, participant=p, score=Decimal("7"))   # trùng
        post = ExperimentTest.objects.create(experiment=self.exp1, test_type="POST_TEST", title="Post")
        with self.assertRaises(IntegrityError), transaction.atomic():
            TestResult.objects.create(experiment_test=post, participant=p, score=Decimal("11"))  # > max_score


class RoleAccessTests(TestCase):
    def setUp(self):
        call_command("seed_course", verbosity=0)
        self.admin = User.objects.create_superuser("root", password="x-test-pass")
        self.lec = mk("gv", User.Role.LECTURER)
        self.res = mk("gvnc", User.Role.LECTURER, is_researcher=True)
        self.sv = mk("sv", User.Role.STUDENT)

    def test_anonymous_redirected_to_login(self):
        r = self.client.get(reverse("student_dashboard"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login/", r["Location"])

    def test_dashboard_routes_by_role(self):
        for user, name in ((self.sv, "student_dashboard"), (self.lec, "lecturer_dashboard"), (self.admin, "admin_dashboard")):
            self.client.force_login(user)
            self.assertRedirects(self.client.get(reverse("dashboard")), reverse(name), fetch_redirect_response=False)
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_cross_role_access_forbidden(self):
        self.client.force_login(self.sv)
        for n in ("lecturer_dashboard", "admin_dashboard", "research_dashboard"):
            self.assertEqual(self.client.get(reverse(n)).status_code, 403, n)
        self.client.force_login(self.lec)
        for n in ("admin_dashboard", "student_dashboard", "research_dashboard"):
            self.assertEqual(self.client.get(reverse(n)).status_code, 403, n)

    def test_research_dashboard_for_researcher_and_admin_only(self):
        for u in (self.res, self.admin):
            self.client.force_login(u)
            self.assertEqual(self.client.get(reverse("research_dashboard")).status_code, 200)

    def test_lecturer_sees_only_own_sections(self):
        other = mk("gv2", User.Role.LECTURER)
        course = Topic.objects.first().chapter.course
        sem = Semester.objects.create(code="t", name="t")
        ClassSection.objects.create(course=course, semester=sem, code="MINE", lecturer=self.lec)
        ClassSection.objects.create(course=course, semester=sem, code="OTHERS", lecturer=other)
        self.client.force_login(self.lec)
        r = self.client.get(reverse("lecturer_dashboard"))
        self.assertContains(r, "MINE")
        self.assertNotContains(r, "OTHERS")

    def test_admin_site_requires_staff(self):
        self.client.force_login(self.sv)
        self.assertNotEqual(self.client.get("/admin/").status_code, 200)


class SolverPersistenceTests(TestCase):
    def setUp(self):
        call_command("seed_course", verbosity=0)
        self.sv = mk("sv", User.Role.STUDENT)

    def post(self, body):
        return self.client.post("/api/solve/", body, content_type="application/json")

    def test_authenticated_solution_is_stored_with_steps_and_checks(self):
        self.client.force_login(self.sv)
        r = self.post('{"type":"system","equations":"x+y+z=6\\n2y+5z=-4\\n2x+5y-z=27"}')
        sid = r.json()["solution"]["solution_id"]
        s = Solution.objects.get(pk=sid)
        self.assertEqual(s.user, self.sv)
        self.assertTrue(s.verified)
        self.assertEqual(s.steps.count(), s.n_steps)
        self.assertGreater(s.verifications.count(), 0)
        self.assertEqual(s.problem.problem_type.topic.number, "2.4")
        self.assertEqual(s.steps.first().order, 1)
        act = LearningActivity.objects.get(user=self.sv, activity_type="SOLVE")
        self.assertEqual(act.ref_id, str(sid))

    def test_stored_problem_can_be_replayed(self):
        from solver.engine import solve
        self.client.force_login(self.sv)
        sid = self.post('{"type":"determinant","matrix":"1 2\\n3 4"}').json()["solution"]["solution_id"]
        again = solve(Solution.objects.get(pk=sid).problem.input_data)
        self.assertEqual(again.answer_text, Solution.objects.get(pk=sid).answer_text)

    def test_anonymous_not_stored_only_logged(self):
        r = self.post('{"type":"rank","matrix":"1 2\\n3 4"}')
        self.assertNotIn("solution_id", r.json()["solution"])
        self.assertEqual(Problem.objects.count(), 0)
        self.assertEqual(SolveLog.objects.count(), 1)

    def test_solvelog_has_no_problem_content_field(self):
        self.assertFalse({f.name for f in SolveLog._meta.get_fields()} & {"matrix", "payload", "input", "equations", "input_data"})


class ApiV1Tests(TestCase):
    def setUp(self):
        call_command("seed_course", verbosity=0)

    def test_requires_login(self):
        self.assertIn(self.client.get("/api/v1/topics/").status_code, (401, 403))

    def test_me_and_topics(self):
        sv = mk("sv", User.Role.STUDENT)
        self.client.force_login(sv)
        self.assertEqual(self.client.get("/api/v1/me/").json()["role"], "student")
        topics = self.client.get("/api/v1/topics/").json()
        self.assertEqual(len(topics), 21)
        self.assertEqual(topics[0]["number"], "1.1")


class SchemaExportTests(TestCase):
    def test_export_covers_all_apps_and_layers(self):
        with tempfile.TemporaryDirectory() as d:
            call_command("export_schema", "--out", d, verbosity=0)
            dd = open(f"{d}/DATA_DICTIONARY.md", encoding="utf-8").read()
            erd = open(f"{d}/ERD.mmd", encoding="utf-8").read()
        for t in ("accounts_user", "accounts_studentprofile", "courses_lesson", "courses_semester", "library_embedding",
                  "assessment_studentanswer", "solver_solutionstep", "solver_solutionverification", "visualization_visualization",
                  "tutor_airequest", "analytics_learningactivity", "analytics_recommendation", "research_experimentgroup",
                  "research_experimentstudent", "research_testresult", "research_researchexport", "standardization_teachingscenario"):
            self.assertIn(t, dd)
        for layer in ("Vận hành", "Học tập", "Nghiên cứu"):
            self.assertIn(f"Lớp dữ liệu: {layer}", dd)
        self.assertTrue(erd.startswith("erDiagram"))


class DrawioExportTests(TestCase):
    def test_drawio_is_wellformed_and_covers_every_model(self):
        import xml.etree.ElementTree as ET
        from django.apps import apps
        with tempfile.TemporaryDirectory() as d:
            call_command("export_drawio", "--out", f"{d}/x.drawio", verbosity=0)
            root = ET.parse(f"{d}/x.drawio").getroot()
        pages = root.findall("diagram")
        self.assertEqual(len(pages), 12)  # 1 tổng quan + 11 nhóm
        overview = pages[0]
        ids = [c.get("id") for c in overview.iter("mxCell")]
        self.assertEqual(len(ids), len(set(ids)))
        n_models = sum(len(list(apps.get_app_config(a).get_models())) for a in
                       ["accounts", "courses", "library", "assessment", "solver", "visualization", "tutor",
                        "analytics", "research", "standardization", "core"])
        n_classes = len([i for i in ids if i.startswith("c_") and "_a" not in i])
        self.assertEqual(n_classes, n_models)
        for page in pages:
            idset = {c.get("id") for c in page.iter("mxCell")}
            for e in page.iter("mxCell"):
                if e.get("edge") == "1":
                    self.assertIn(e.get("source"), idset)
                    self.assertIn(e.get("target"), idset)


class ExcelExportTests(TestCase):
    def test_one_sheet_per_model_with_pk_fk_markers(self):
        from django.apps import apps
        from openpyxl import load_workbook
        apps_ = ["accounts", "courses", "library", "assessment", "solver", "visualization", "tutor",
                 "analytics", "research", "standardization", "core"]
        models = [m for a in apps_ for m in apps.get_app_config(a).get_models()]
        with tempfile.TemporaryDirectory() as d:
            call_command("export_excel", "--out", f"{d}/x.xlsx", verbosity=0)
            wb = load_workbook(f"{d}/x.xlsx")
        self.assertEqual(len(wb.sheetnames), len(models))
        self.assertEqual(set(wb.sheetnames), {m.__name__ for m in models})
        for m in models:
            ws = wb[m.__name__]
            cols = {ws.cell(2, c).value: ws.cell(3, c).value or "" for c in range(2, 2 + len(m._meta.concrete_fields))}
            self.assertEqual([k for k, v in cols.items() if "PK" in v], [m._meta.pk.name])
            self.assertEqual([k for k, v in cols.items() if "FK" in v], [f.name for f in m._meta.concrete_fields if f.is_relation])
