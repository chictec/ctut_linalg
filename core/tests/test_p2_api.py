"""API, lưu trữ và trang giải toán cho 13 dạng bài; cầu nối gợi ý trực quan hóa (Module 2)."""
import json

from django.core.cache import cache
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings

from accounts.models import User
from courses.management.commands.seed_course import PROBLEM_TYPES, VIZ
from solver.models import Solution
from solver.viz_link import suggest_visualization

EXAMPLES = {
    "determinant": {"matrix": "1 2\n3 4"}, "inverse": {"matrix": "1 2\n3 5"}, "rank": {"matrix": "1 2\n2 4"},
    "system": {"equations": "x+y=2\nx-y=0"}, "eigen": {"matrix": "2 1\n1 2"}, "independence": {"vectors": "1 0\n0 1"},
    "matrix_expr": {"matrix": "1 2\n3 4", "matrix2": "0 1\n1 0", "op": "mul"},
    "parametric": {"equations": "mx + y = 1\nx + my = 2", "param": "m"}, "coordinates": {"vectors": "1 0\n1 1", "vector": "3 2"},
    "basis_change": {"vectors": "1 0\n0 1", "vectors2": "1 1\n0 1"}, "subspace": {"equations": "x + y = 0"},
    "linear_map": {"method": "formula", "equations": "x + y\nx - y"}, "quadratic": {"equations": "x^2 + y^2"},
}
TOPIC = {code: f"{c}.{t}" for code, _name, (c, t) in PROBLEM_TYPES}


class NewTypesApiTests(TestCase):
    def setUp(self):
        cache.clear()
        call_command("seed_course", verbosity=0)
        self.sv = User.objects.create_user("sv", password="x-test-pass", role="student")
        self.client.force_login(self.sv)

    def post(self, path, body):
        return self.client.post(path, json.dumps(body), content_type="application/json")

    def test_every_type_solves_over_http_and_is_stored_with_its_topic(self):
        self.assertEqual(set(EXAMPLES), set(TOPIC))
        for code, payload in EXAMPLES.items():
            r = self.post("/api/solve/", {"type": code, **payload})
            self.assertEqual(r.status_code, 200, (code, r.content[:200]))
            data = r.json()["solution"]
            self.assertTrue(data["verified"], code)
            s = Solution.objects.get(pk=data["solution_id"])
            self.assertEqual(s.problem.problem_type.code, code)
            self.assertEqual(s.problem.topic.number, TOPIC[code], code)
            self.assertEqual(s.steps.count(), s.n_steps)
            self.assertEqual(s.verifications.count(), len(data["checks"]))
            self.assertEqual(s.problem.input_data["type"], code)

    def test_stored_problem_replays_to_the_same_answer(self):
        from solver.engine import solve
        for code, payload in EXAMPLES.items():
            sid = self.post("/api/solve/", {"type": code, **payload}).json()["solution"]["solution_id"]
            s = Solution.objects.get(pk=sid)
            self.assertEqual(solve(s.problem.input_data).answer_text, s.answer_text, code)

    def test_input_errors_are_400_with_vietnamese_message(self):
        for body, frag in (({"type": "matrix_expr", "op": "mul", "matrix": "1 2 3\n4 5 6", "matrix2": "1 2\n3 4"}, "số cột"),
                           ({"type": "parametric", "equations": "x*y = m"}, "bậc nhất"),
                           ({"type": "quadratic", "equations": "x^2 + x"}, "thuần nhất"),
                           ({"type": "linear_map", "method": "formula", "equations": "x + 1"}, "hằng"),
                           ({"type": "subspace"}, "chưa nhập")):
            r = self.post("/api/solve/", body)
            self.assertEqual(r.status_code, 400, body)
            self.assertIn(frag, r.json()["error"].lower(), body)

    @override_settings(CELERY_TASK_ALWAYS_EAGER=True, CELERY_TASK_EAGER_PROPAGATES=True, SOLVER_TASK_ISOLATE=False)
    def test_async_path_for_new_types(self):
        tid = self.post("/api/solve/async/", {"type": "parametric", **EXAMPLES["parametric"]}).json()["task_id"]
        res = self.client.get(f"/api/solve/status/{tid}/").json()
        self.assertEqual(res["state"], "SUCCESS")
        self.assertTrue(res["solution"]["verified"])
        self.assertEqual(Solution.objects.get(pk=res["solution"]["solution_id"]).problem.problem_type.code, "parametric")

    def test_viz_hint_in_response_and_history_detail(self):
        data = self.post("/api/solve/", {"type": "determinant", "matrix": "2 0\n1 3"}).json()["solution"]
        self.assertEqual(data["viz"], {"template": "determinant-area", "params": {"A": [[2, 0], [1, 3]]}})
        detail = self.client.get(f"/api/v1/solutions/{data['solution_id']}/").json()
        self.assertEqual(detail["viz"], data["viz"])
        big = self.post("/api/solve/", {"type": "determinant", "matrix": "1 2 3\n4 5 6\n7 8 10"}).json()["solution"]
        self.assertIsNone(big["viz"])

    def test_viz_params_match_seeded_templates(self):
        defaults = {slug: set(params) for slug, _t, _k, _c, _schema, params in VIZ}
        cases = [("determinant", {"matrix": "1 2\n3 4"}), ("eigen", {"matrix": "2 1\n1 2"}),
                 ("linear_map", {"method": "matrix", "matrix": "1 2\n3 4"}), ("linear_map", {"method": "formula", "equations": "x + y\nx - y"}),
                 ("system", {"equations": "x + y = 3\nx - y = 1"}), ("independence", {"vectors": "1 2\n2 4"})]
        for t, p in cases:
            v = suggest_visualization(t, p)
            self.assertIsNotNone(v, (t, p))
            self.assertEqual(set(v["params"]), defaults[v["template"]], (t, v))

    def test_history_page_and_csrf_cookie(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'id="hist"')
        self.assertIn("csrftoken", r.cookies)
        for name in ("Phép toán ma trận", "Giải và biện luận hệ có tham số", "Tọa độ của vector theo cơ sở", "Ma trận chuyển cơ sở",
                     "Không gian con", "Phép biến đổi tuyến tính", "Dạng toàn phương"):
            self.assertContains(r, name)
        self.client.logout()
        self.assertNotContains(self.client.get("/"), 'id="hist"')

    def test_save_flag_roundtrip_with_csrf_enforced(self):
        from django.test import Client
        sid = self.post("/api/solve/", {"type": "rank", "matrix": "1 2\n3 4"}).json()["solution"]["solution_id"]
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.sv)
        url = f"/api/v1/solutions/{sid}/"
        r = strict.patch(url, json.dumps({"is_saved": True}), content_type="application/json")
        self.assertEqual(r.status_code, 403)  # thiếu mã CSRF bị từ chối
        token = strict.get("/").cookies["csrftoken"].value
        r = strict.patch(url, json.dumps({"is_saved": True}), content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(r.status_code, 200)
        self.assertTrue(Solution.objects.get(pk=sid).is_saved)


class VizLinkSafetyTests(SimpleTestCase):
    def test_bad_input_returns_none_not_error(self):
        for t, p in (("determinant", {"matrix": "abc"}), ("system", {"equations": "x*y = 2"}), ("independence", {"vectors": ""}),
                     ("linear_map", {"method": "formula", "equations": "x + 1"}), ("rank", {"matrix": "1 2\n3 4"})):
            self.assertIsNone(suggest_visualization(t, p), (t, p))
