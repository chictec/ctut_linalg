"""Hạ tầng Module 1: tác vụ nền Celery, lịch sử lời giải (API), kiểm tra sức khỏe, tương thích MySQL."""
import json

from django.core.cache import cache
from django.core.management import call_command
from django.db import connection
from django.test import TestCase, override_settings

from accounts.models import User
from solver.models import Solution
from visualization.models import VizTemplate


def mk(username, role="student"):
    return User.objects.create_user(username=username, password="x-test-pass", role=role)


@override_settings(CELERY_TASK_ALWAYS_EAGER=True, CELERY_TASK_EAGER_PROPAGATES=True)
class AsyncSolveTests(TestCase):
    def setUp(self):
        cache.clear()
        call_command("seed_course", verbosity=0)

    def post_async(self, body):
        return self.client.post("/api/solve/async/", json.dumps(body), content_type="application/json")

    def test_async_roundtrip_and_persistence(self):
        sv = mk("sv")
        self.client.force_login(sv)
        r = self.post_async({"type": "eigen", "matrix": "2 1\n1 2"})
        self.assertEqual(r.status_code, 202)
        res = self.client.get(f"/api/solve/status/{r.json()['task_id']}/").json()
        self.assertEqual(res["state"], "SUCCESS")
        self.assertTrue(res["solution"]["verified"])
        self.assertEqual(Solution.objects.get(pk=res["solution"]["solution_id"]).user, sv)

    def test_async_input_error_is_reported_not_raised(self):
        r = self.post_async({"type": "determinant", "matrix": "1 2\n3"})
        res = self.client.get(f"/api/solve/status/{r.json()['task_id']}/").json()
        self.assertFalse(res["ok"])
        self.assertIn("phần tử", res["error"])

    def test_task_result_not_readable_by_other_users(self):
        self.client.force_login(mk("a"))
        tid = self.post_async({"type": "rank", "matrix": "1 2\n3 4"}).json()["task_id"]
        self.client.logout()
        self.client.force_login(mk("b"))
        self.assertEqual(self.client.get(f"/api/solve/status/{tid}/").status_code, 404)

    def test_unknown_task_404(self):
        self.assertEqual(self.client.get("/api/solve/status/not-a-task/").status_code, 404)


class SolutionHistoryApiTests(TestCase):
    def setUp(self):
        cache.clear()
        call_command("seed_course", verbosity=0)
        self.a, self.b = mk("a"), mk("b")
        self.client.force_login(self.a)
        self.sid = self.solve({"type": "system", "equations": "x+y=3\nx-y=1"})

    def solve(self, body):
        return self.client.post("/api/solve/", json.dumps(body), content_type="application/json").json()["solution"]["solution_id"]

    def test_list_and_detail_contain_steps_and_checks(self):
        lst = self.client.get("/api/v1/solutions/").json()
        self.assertEqual(len(lst), 1)
        self.assertEqual(lst[0]["topic"], "2.4")
        d = self.client.get(f"/api/v1/solutions/{self.sid}/").json()
        self.assertEqual(len(d["steps"]), d["n_steps"])
        self.assertTrue(all(v["passed"] for v in d["verifications"]))
        self.assertEqual(d["input_data"]["equations"], "x+y=3\nx-y=1")

    def test_only_own_solutions_visible(self):
        self.client.force_login(self.b)
        self.assertEqual(self.client.get("/api/v1/solutions/").json(), [])
        self.assertEqual(self.client.get(f"/api/v1/solutions/{self.sid}/").status_code, 404)

    def test_patch_only_save_flag_and_note(self):
        r = self.client.patch(f"/api/v1/solutions/{self.sid}/", json.dumps({"is_saved": True, "note": "ôn thi", "verified": False, "answer_text": "hack"}),
                              content_type="application/json")
        self.assertEqual(r.status_code, 200)
        s = Solution.objects.get(pk=self.sid)
        self.assertTrue(s.is_saved and s.verified)
        self.assertEqual(s.note, "ôn thi")
        self.assertNotEqual(s.answer_text, "hack")
        self.assertEqual(len(self.client.get("/api/v1/solutions/?saved=1").json()), 1)

    def test_login_required(self):
        self.client.logout()
        self.assertIn(self.client.get("/api/v1/solutions/").status_code, (401, 403))


class HealthAndSeedContractTests(TestCase):
    def test_full_health_reports_database_and_flags_missing_worker(self):
        r = self.client.get("/healthz/full")
        body = r.json()
        self.assertTrue(body["checks"]["database"]["ok"])
        self.assertIn(r.status_code, (200, 503))  # 503 nếu chưa có worker Celery chạy

    def test_viz_templates_have_parameter_contract_for_module2(self):
        call_command("seed_course", verbosity=0)
        self.assertEqual(VizTemplate.objects.count(), 6)
        for t in VizTemplate.objects.all():
            self.assertTrue(t.param_schema.get("properties"), t.slug)
            self.assertEqual(set(t.default_params), set(t.param_schema["properties"]), t.slug)


class MySQLCompatibilityTests(TestCase):
    def test_utf8mb4_roundtrip_vietnamese_and_math(self):
        from courses.models import Course
        name = "Đại số tuyến tính – ℝⁿ, λ, ∑ 😀"
        c = Course.objects.create(code="T1", name=name)
        self.assertEqual(Course.objects.get(pk=c.pk).name, name)

    def test_long_latex_and_json_columns(self):
        from solver.models import Problem, ProblemType
        pt = ProblemType.objects.create(code="x", name="x")
        big = {"matrix": "1 " * 2000}
        p = Problem.objects.create(problem_type=pt, input_data=big, input_hash="h" * 64)
        self.assertEqual(Problem.objects.get(pk=p.pk).input_data, big)


class IsolatedRunnerTests(TestCase):
    """Đường chạy trong tiến trình con (mặc định trên Windows)."""

    def test_success_matches_in_process(self):
        from solver.engine import solve
        from solver.runner import run_isolated
        payload = {"type": "inverse", "matrix": "1 2 3\n0 1 4\n5 6 0"}
        res = run_isolated(payload, 120)
        self.assertEqual(res["kind"], "ok")
        self.assertTrue(res["solution"]["verified"])
        self.assertEqual(res["solution"]["answer_text"], solve(payload).answer_text)

    def test_input_error_with_vietnamese_text_survives_encoding(self):
        from solver.runner import run_isolated
        res = run_isolated({"type": "determinant", "matrix": "1 2\nđ 4"}, 120)
        self.assertEqual(res["kind"], "input_error")
        self.assertIn("không hợp lệ", res["error"])

    def test_timeout_kills_child(self):
        from solver.runner import SolveTimeout, run_isolated
        with self.assertRaises(SolveTimeout):
            run_isolated({"type": "eigen", "matrix": "2 0 0\n0 3 4\n0 4 9"}, 0.05)


@override_settings(CELERY_TASK_ALWAYS_EAGER=True, CELERY_TASK_EAGER_PROPAGATES=True, SOLVER_TASK_ISOLATE=True)
class IsolatedTaskTests(TestCase):
    def setUp(self):
        cache.clear()
        call_command("seed_course", verbosity=0)

    def test_task_via_subprocess_persists_identically(self):
        from solver.tasks import solve_task
        sv = mk("sv")
        out = solve_task.apply(args=({"type": "system", "equations": "x+y+z=6\n2y+5z=-4\n2x+5y-z=27"}, sv.pk)).get()
        self.assertTrue(out["ok"])
        s = Solution.objects.get(pk=out["solution"]["solution_id"])
        self.assertEqual(s.steps.count(), 9)
        self.assertTrue(s.verified)
        self.assertEqual(s.problem.problem_type.topic.number, "2.4")

    @override_settings(SOLVER_TASK_SOFT_LIMIT=0.05)
    def test_task_reports_timeout_message(self):
        from solver.tasks import TIMEOUT_MSG, solve_task
        out = solve_task.apply(args=({"type": "eigen", "matrix": "2 0 0\n0 3 4\n0 4 9"}, None)).get()
        self.assertEqual(out, {"ok": False, "error": TIMEOUT_MSG})


class RenderDeploySupportTests(TestCase):
    def test_ensure_superuser_is_idempotent_and_keeps_existing_password(self):
        import os
        from io import StringIO
        from unittest import mock
        env = {"DJANGO_SUPERUSER_USERNAME": "boss", "DJANGO_SUPERUSER_PASSWORD": "first-pass-123"}
        with mock.patch.dict(os.environ, env):
            call_command("ensure_superuser", stdout=StringIO())
            self.assertTrue(User.objects.get(username="boss").is_superuser)
            with mock.patch.dict(os.environ, {"DJANGO_SUPERUSER_PASSWORD": "changed-pass-456"}):
                call_command("ensure_superuser", stdout=StringIO())
        u = User.objects.get(username="boss")
        self.assertTrue(u.check_password("first-pass-123"))
        self.assertEqual(User.objects.filter(username="boss").count(), 1)

    def test_ensure_superuser_skips_without_env(self):
        import os
        from io import StringIO
        from unittest import mock
        out = StringIO()
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("DJANGO_SUPERUSER_USERNAME", None)
            os.environ.pop("DJANGO_SUPERUSER_PASSWORD", None)
            call_command("ensure_superuser", stdout=out)
        self.assertIn("Bỏ qua", out.getvalue())
        self.assertFalse(User.objects.filter(is_superuser=True).exists())

    def test_profile_signal_does_not_run_while_loading_fixtures(self):
        from accounts.models import StudentProfile
        from accounts.signals import ensure_profile
        u = User.objects.create(username="raw_user", role="student")
        StudentProfile.objects.filter(user=u).delete()
        ensure_profile(sender=User, instance=u, raw=True)
        self.assertFalse(StudentProfile.objects.filter(user=u).exists())
        ensure_profile(sender=User, instance=u, raw=False)
        self.assertTrue(StudentProfile.objects.filter(user=u).exists())

    @override_settings(CELERY_TASK_ALWAYS_EAGER=True, CELERY_TASK_EAGER_PROPAGATES=True)
    def test_eager_async_result_is_served_from_shared_cache(self):
        from django.core.cache import cache as c
        cache.clear()
        sv = mk("sv_cache")
        self.client.force_login(sv)
        r = self.client.post("/api/solve/async/", json.dumps({"type": "rank", "matrix": "1 2\n3 4"}), content_type="application/json")
        tid = r.json()["task_id"]
        self.assertIsNotNone(c.get(f"solve-result:{tid}"))
        self.assertEqual(self.client.get(f"/api/solve/status/{tid}/").json()["state"], "SUCCESS")
