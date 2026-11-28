"""API và trang trực quan hóa (Module 2)."""
import json

from django.core.cache import cache
from django.core.management import call_command
from django.test import Client, TestCase, override_settings

from accounts.models import User
from analytics.models import LearningActivity
from visualization.engine import TEMPLATES
from visualization.models import Visualization, VizSession, VizTemplate

T = "/api/v1/viz/templates/"
R = "/api/v1/viz/render/"
S = "/api/v1/viz/saved/"
TRK = "/api/v1/viz/track/"
SES = "/api/v1/viz/session/"


class VizApiBase(TestCase):
    def setUp(self):
        cache.clear()
        call_command("seed_course", verbosity=0)
        self.sv = User.objects.create_user("sv", password="x-test-pass", role="student")
        self.other = User.objects.create_user("sv2", password="x-test-pass", role="student")

    def post(self, c, path, body, **kw):
        return c.post(path, json.dumps(body), content_type="application/json", **kw)

    def strict_client(self, user):
        c = Client(enforce_csrf_checks=True)
        c.force_login(user)
        c.get("/truc-quan/")  # nhận cookie csrftoken
        return c, c.cookies["csrftoken"].value


class SeedAndTemplatesTests(VizApiBase):
    def test_seed_matches_engine_catalog(self):
        self.assertEqual(VizTemplate.objects.count(), len(TEMPLATES))
        for slug, spec in TEMPLATES.items():
            row = VizTemplate.objects.get(slug=slug)
            self.assertEqual(row.param_schema, spec["schema"])
            self.assertEqual(row.default_params, spec["defaults"])
            self.assertEqual(row.kind, spec["kind"])
            self.assertEqual(row.topic.number, f"{spec['topic'][0]}.{spec['topic'][1]}")

    def test_template_list_is_public_and_marks_3d_as_planned(self):
        d = self.client.get(T).json()
        self.assertTrue(d["ok"])
        avail = [t for t in d["templates"] if t["available"]]
        planned = [t for t in d["templates"] if not t["available"]]
        self.assertEqual(len(avail), 6)
        self.assertTrue(planned and all(t["dimension"] == 3 for t in planned))
        self.assertTrue(all("param_schema" in t and "prompts" in t for t in avail))

    def test_inactive_template_is_hidden_and_not_renderable(self):
        VizTemplate.objects.filter(slug="eigen-2d").update(is_active=False)
        self.assertNotIn("eigen-2d", [t["slug"] for t in self.client.get(T).json()["templates"]])
        r = self.post(self.client, R, {"template": "eigen-2d"})
        self.assertEqual(r.status_code, 404)


class RenderTests(VizApiBase):
    def test_render_every_template_anonymously_without_csrf(self):
        c = Client(enforce_csrf_checks=True)
        for slug in TEMPLATES:
            r = self.post(c, R, {"template": slug})
            self.assertEqual(r.status_code, 200, slug)
            d = r.json()
            self.assertTrue(d["ok"])
            self.assertIn("data", d["figure"])
            self.assertEqual(d["dimension"], 2)
            self.assertTrue(d["legend"] and all("traces" in e for e in d["legend"]))
            self.assertEqual(d["animation"] is not None, "frames" in d["figure"], slug)

    def test_render_returns_params_normalised_and_facts(self):
        d = self.post(self.client, R, {"template": "determinant-area", "params": {"A": [[2, 0], [1, 3]]}}).json()
        self.assertEqual({f["label"]: f["value"] for f in d["facts"]}["det A"], "6")

    def test_bad_requests_return_400_with_message(self):
        cases = [({"template": "determinant-area", "params": {"A": [[1, 2], [3]]}}, "ma trận 2×2"), ({"template": "nope"}, "không tồn tại"),
                 ({"params": {}}, "Thiếu tên mẫu"), ({"template": 5}, "Thiếu tên mẫu"), ({"template": "linear-map-2d", "params": {"show_grid": "x"}}, "đúng hoặc sai")]
        for body, frag in cases:
            r = self.post(self.client, R, body)
            self.assertEqual(r.status_code, 400, body)
            self.assertFalse(r.json()["ok"])
            self.assertIn(frag, r.json()["error"], body)
        for raw, ctype, code in (("[1, 2]", "application/json", 400), ("không phải json", "application/json", 400),
                                 ('{"template": "determinant-area", "params": {"A": [[1, 2], [3, Infinity]]}}', "application/json", 400),
                                 ("{}", "text/plain", 415)):
            r = self.client.post(R, raw, content_type=ctype)
            self.assertEqual((r.status_code, r.json()["ok"]), (code, False), raw)
            self.assertTrue(r.json()["error"])

    @override_settings(VIZ_RATE_LIMIT_PER_MIN=5)
    def test_rate_limit(self):
        codes = [self.post(self.client, R, {"template": "determinant-area"}).status_code for _ in range(8)]
        self.assertEqual(codes[:5], [200] * 5)
        self.assertEqual(set(codes[5:]), {429})

    def test_render_has_no_side_effects(self):
        self.client.force_login(self.sv)
        self.post(self.client, R, {"template": "eigen-2d"})
        self.assertEqual(Visualization.objects.count(), 0)
        self.assertEqual(LearningActivity.objects.filter(activity_type=LearningActivity.Type.VIEW_VISUAL).count(), 0)


class SavedTests(VizApiBase):
    def test_authentication_and_csrf_are_required(self):
        for path in (S, TRK, SES):
            r = self.client.post(path, "{}", content_type="application/json")
            self.assertIn(r.status_code, (401, 403), path)
            self.assertEqual(r.json()["ok"], False)
            self.assertIn("đăng nhập", r.json()["error"])
        self.assertIn(self.client.get(S).status_code, (401, 403))
        c, token = self.strict_client(self.sv)
        body = {"template": "determinant-area", "params": {"A": [[1, 2], [3, 4]]}}
        r = self.post(c, S, body)                                                      # thiếu CSRF
        self.assertEqual((r.status_code, r.json()["ok"]), (403, False))
        self.assertEqual(self.post(c, S, body, HTTP_X_CSRFTOKEN=token).status_code, 201)

    def test_save_list_delete_roundtrip_and_ownership(self):
        c, token = self.strict_client(self.sv)
        r = self.post(c, S, {"template": "linear-map-2d", "params": {"A": [[2, 0], [0, 2]], "show_grid": False}}, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(r.status_code, 201)
        sid = r.json()["saved"]["id"]
        v = Visualization.objects.get(pk=sid)
        self.assertEqual((v.user, v.library, v.is_saved, v.visualization_type, v.template.slug), (self.sv, "plotly", True, "linear_map", "linear-map-2d"))
        self.assertEqual(v.parameters["A"], [[2, 0], [0, 2]])
        lst = c.get(S).json()["saved"]
        self.assertEqual([x["id"] for x in lst], [sid])
        c2, token2 = self.strict_client(self.other)  # người khác không thấy và không xóa được
        self.assertEqual(c2.get(S).json()["saved"], [])
        self.assertEqual(c2.delete(f"{S}{sid}/", HTTP_X_CSRFTOKEN=token2).status_code, 404)
        self.assertTrue(Visualization.objects.filter(pk=sid).exists())
        self.assertEqual(c.delete(f"{S}{sid}/", HTTP_X_CSRFTOKEN=token).status_code, 200)
        self.assertFalse(Visualization.objects.filter(pk=sid).exists())

    def test_save_validates_params_and_template(self):
        c, token = self.strict_client(self.sv)
        self.assertEqual(self.post(c, S, {"template": "determinant-area", "params": {"A": [[1, 2], [3]]}}, HTTP_X_CSRFTOKEN=token).status_code, 400)
        self.assertEqual(self.post(c, S, {"template": "nope"}, HTTP_X_CSRFTOKEN=token).status_code, 404)
        self.assertEqual(Visualization.objects.count(), 0)

    def test_saved_cap_per_user(self):
        c, token = self.strict_client(self.sv)
        for _ in range(50):
            self.assertEqual(self.post(c, S, {"template": "eigen-2d"}, HTTP_X_CSRFTOKEN=token).status_code, 201)
        r = self.post(c, S, {"template": "eigen-2d"}, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(r.status_code, 400)
        self.assertIn("tối đa 50", r.json()["error"])


class TrackAndSessionTests(VizApiBase):
    def test_track_logs_view_visual_once_per_30_seconds(self):
        c, token = self.strict_client(self.sv)
        r1 = self.post(c, TRK, {"template": "eigen-2d"}, HTTP_X_CSRFTOKEN=token).json()
        r2 = self.post(c, TRK, {"template": "eigen-2d"}, HTTP_X_CSRFTOKEN=token).json()
        self.assertEqual((r1["logged"], r2["logged"]), (True, False))
        acts = LearningActivity.objects.filter(user=self.sv, activity_type=LearningActivity.Type.VIEW_VISUAL)
        self.assertEqual(acts.count(), 1)
        a = acts.get()
        self.assertEqual((a.ref_type, a.ref_id, a.topic.number), ("viz_template", "eigen-2d", "4.3"))
        self.assertEqual(self.post(c, TRK, {"template": "nope"}, HTTP_X_CSRFTOKEN=token).status_code, 404)

    def test_session_is_stored_with_clamped_numbers(self):
        c, token = self.strict_client(self.sv)
        r = self.post(c, SES, {"template": "determinant-area", "params": {"A": [[1, 2], [3, 4]]}, "n_interactions": 12, "duration_s": 95}, HTTP_X_CSRFTOKEN=token)
        self.assertEqual(r.status_code, 201)
        s = VizSession.objects.get(pk=r.json()["id"])
        self.assertEqual((s.user, s.template.slug, s.n_interactions, s.duration_s), (self.sv, "determinant-area", 12, 95))
        r = self.post(c, SES, {"template": "eigen-2d", "n_interactions": 10 ** 12, "duration_s": -5}, HTTP_X_CSRFTOKEN=token)
        s = VizSession.objects.get(pk=r.json()["id"])
        self.assertEqual((s.n_interactions, s.duration_s), (100000, 0))
        r = self.post(c, SES, {"template": "eigen-2d", "n_interactions": "lots", "duration_s": True}, HTTP_X_CSRFTOKEN=token)
        s = VizSession.objects.get(pk=r.json()["id"])
        self.assertEqual((s.n_interactions, s.duration_s), (0, 0))


class PageTests(VizApiBase):
    def test_page_serves_plotly_locally_and_urls(self):
        r = self.client.get("/truc-quan/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "plotly-cartesian.min.js")
        self.assertNotContains(r, "cdn.plot.ly")
        self.assertNotContains(r, 'id="btnSave"')
        self.assertContains(r, "/api/v1/viz/render/")
        self.assertIn("csrftoken", r.cookies)

    def test_logged_in_page_has_save_and_saved_list(self):
        self.client.force_login(self.sv)
        r = self.client.get("/truc-quan/")
        self.assertContains(r, 'id="btnSave"')
        self.assertContains(r, 'id="saved"')

    def test_static_plotly_file_is_present_and_licensed(self):
        from pathlib import Path
        d = Path(__file__).resolve().parents[2] / "visualization" / "static" / "visualization"
        self.assertGreater((d / "plotly-cartesian.min.js").stat().st_size, 500_000)
        self.assertIn("MIT License", (d / "PLOTLY_LICENSE.txt").read_text(encoding="utf-8"))

    def test_solver_links_to_matching_visualization(self):
        self.client.force_login(self.sv)
        data = self.post(self.client, "/api/solve/", {"type": "determinant", "matrix": "2 0\n1 3"}).json()["solution"]
        self.assertEqual(data["viz"]["template"], "determinant-area")
        self.assertContains(self.client.get("/"), "truc-quan/?template=")  # nút mở minh họa nằm trong mã trang giải toán
