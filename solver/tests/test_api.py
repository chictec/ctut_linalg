import json

from django.core.cache import cache
from django.test import Client, TestCase, override_settings

from solver.models import SolveLog


class ApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.c = Client()

    def post(self, data, raw=None, **extra):
        return self.c.post("/api/solve/", raw if raw is not None else json.dumps(data), content_type="application/json", **extra)

    def test_index_renders(self):
        r = self.c.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Giải Đại số tuyến tính")

    def test_solve_ok_and_logged(self):
        r = self.post({"type": "determinant", "matrix": "1 2\n3 4"})
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertTrue(body["ok"])
        self.assertTrue(body["solution"]["verified"])
        self.assertEqual(SolveLog.objects.count(), 1)
        self.assertFalse(hasattr(SolveLog, "matrix"))  # không lưu nội dung bài toán

    def test_bad_input_returns_400_with_message(self):
        r = self.post({"type": "determinant", "matrix": "1 2\n3"})
        self.assertEqual(r.status_code, 400)
        self.assertFalse(r.json()["ok"])

    def test_invalid_json_and_type(self):
        self.assertEqual(self.post(None, raw="{bad").status_code, 400)
        self.assertEqual(self.post({"type": "hack"}).status_code, 400)
        self.assertEqual(self.post(None, raw="[1,2]").status_code, 400)

    def test_get_not_allowed(self):
        self.assertEqual(self.c.get("/api/solve/").status_code, 405)

    def test_payload_too_large(self):
        self.assertEqual(self.post({"type": "rank", "matrix": "1 " * 30000}).status_code, 413)

    @override_settings(SOLVER_RATE_LIMIT_PER_MIN=2)
    def test_rate_limit(self):
        codes = [self.post({"type": "rank", "matrix": "1"}).status_code for _ in range(4)]
        self.assertEqual(codes[:2], [200, 200])
        self.assertEqual(codes[-1], 429)

    @override_settings(EMBED_ORIGINS=["https://khoa.example.edu.vn"])
    def test_cors_and_frame_ancestors(self):
        ok = self.post({"type": "rank", "matrix": "1"}, HTTP_ORIGIN="https://khoa.example.edu.vn")
        self.assertEqual(ok["Access-Control-Allow-Origin"], "https://khoa.example.edu.vn")
        evil = self.post({"type": "rank", "matrix": "1"}, HTTP_ORIGIN="https://evil.example")
        self.assertNotIn("Access-Control-Allow-Origin", evil)
        page = self.c.get("/?embed=1")
        self.assertIn("frame-ancestors 'self' https://khoa.example.edu.vn", page["Content-Security-Policy"])
        self.assertNotIn("X-Frame-Options", page)
