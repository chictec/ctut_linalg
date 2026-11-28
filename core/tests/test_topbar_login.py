"""Thanh topbar chung và đăng nhập có chọn vai trò (sinh viên / giảng viên)."""
from django.test import TestCase

from accounts.models import User


class TopbarTests(TestCase):
    def test_anonymous_sees_role_choices_with_next(self):
        for path in ("/", "/truc-quan/"):
            r = self.client.get(path)
            self.assertEqual(r.status_code, 200, path)
            self.assertContains(r, 'class="tb"')
            self.assertContains(r, "Bạn đăng nhập với tư cách")
            self.assertContains(r, "role=student&amp;next=")
            self.assertContains(r, "role=lecturer&amp;next=")
            self.assertNotContains(r, "Đăng xuất")

    def test_next_keeps_the_page_the_user_was_viewing(self):
        r = self.client.get("/truc-quan/?template=determinant-area")
        self.assertContains(r, "next=/truc-quan/%3Ftemplate%3Ddeterminant-area")

    def test_logged_in_user_sees_menu_and_post_logout(self):
        sv = User.objects.create_user("sv", password="x-test-pass", role="student", first_name="An", last_name="Nguyễn")
        self.client.force_login(sv)
        r = self.client.get("/")
        self.assertContains(r, "Nguyễn")
        self.assertContains(r, "Sinh viên")
        self.assertContains(r, 'action="/tai-khoan/logout/"')
        self.assertNotContains(r, "role=student&amp;next=")
        self.assertNotContains(r, 'href="/admin/"')  # sinh viên không có liên kết quản trị

    def test_lecturer_gets_admin_link(self):
        gv = User.objects.create_user("gv", password="x-test-pass", role="lecturer", is_staff=True)
        self.client.force_login(gv)
        self.assertContains(self.client.get("/"), 'href="/admin/"')

    def test_current_section_is_marked(self):
        self.assertRegex(self.client.get("/").content.decode(), r'href="/"\s+aria-current="page"')
        self.assertRegex(self.client.get("/truc-quan/").content.decode(), r'href="/truc-quan/"\s+aria-current="page"')

    def test_embed_mode_has_no_topbar(self):
        self.assertNotContains(self.client.get("/?embed=1"), 'class="tb"')

    def test_logout_requires_post_and_returns_home(self):
        sv = User.objects.create_user("sv", password="x-test-pass", role="student")
        self.client.force_login(sv)
        self.assertEqual(self.client.get("/tai-khoan/logout/").status_code, 405)
        r = self.client.post("/tai-khoan/logout/")
        self.assertEqual(r.status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)


class RoleLoginTests(TestCase):
    def setUp(self):
        self.sv = User.objects.create_user("sv", password="x-test-pass", role="student")
        self.gv = User.objects.create_user("gv", password="x-test-pass", role="lecturer")
        self.ad = User.objects.create_superuser("root", password="x-test-pass")

    def post(self, user, role, **extra):
        return self.client.post("/tai-khoan/login/", {"username": user, "password": "x-test-pass", "role": role, **extra})

    def test_role_query_preselects_the_choice(self):
        r = self.client.get("/tai-khoan/login/?role=lecturer")
        self.assertRegex(r.content.decode(), r'value="lecturer"[^>]*checked')
        r = self.client.get("/tai-khoan/login/?role=student")
        self.assertRegex(r.content.decode(), r'value="student"[^>]*checked')
        r = self.client.get("/tai-khoan/login/?role=hacker")  # giá trị lạ bị bỏ qua
        self.assertRegex(r.content.decode(), r'value="student"[^>]*checked')

    def test_matching_role_logs_in_and_goes_to_role_dashboard(self):
        r = self.post("sv", "student")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r["Location"], "/tai-khoan/dashboard/")
        self.assertEqual(self.client.get("/tai-khoan/dashboard/")["Location"], "/tai-khoan/dashboard/sinh-vien/")
        self.client.logout()
        self.assertEqual(self.post("gv", "lecturer").status_code, 302)
        self.assertEqual(self.client.get("/tai-khoan/dashboard/")["Location"], "/tai-khoan/dashboard/giang-vien/")

    def test_wrong_role_is_rejected_with_explanation(self):
        r = self.post("gv", "student")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "thuộc nhóm «Giảng viên», không phải «Sinh viên»")
        self.assertNotIn("_auth_user_id", self.client.session)
        r = self.post("sv", "lecturer")
        self.assertContains(r, "thuộc nhóm «Sinh viên», không phải «Giảng viên»")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_wrong_password_does_not_reveal_role_mismatch(self):
        r = self.client.post("/tai-khoan/login/", {"username": "gv", "password": "sai-mat-khau", "role": "student"})
        self.assertContains(r, "Tên đăng nhập hoặc mật khẩu không đúng.")
        self.assertNotContains(r, "thuộc nhóm")

    def test_unknown_user_gets_the_same_message(self):
        r = self.client.post("/tai-khoan/login/", {"username": "khong-ton-tai", "password": "x", "role": "student"})
        self.assertContains(r, "Tên đăng nhập hoặc mật khẩu không đúng.")

    def test_admin_can_use_either_choice(self):
        for role in ("student", "lecturer"):
            self.client.logout()
            self.assertEqual(self.post("root", role).status_code, 302)
            self.assertIn("_auth_user_id", self.client.session)

    def test_invalid_role_value_is_rejected(self):
        r = self.post("sv", "admin")
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_next_is_honoured_when_safe_and_ignored_when_external(self):
        r = self.post("sv", "student", next="/truc-quan/?template=eigen-2d")
        self.assertEqual(r["Location"], "/truc-quan/?template=eigen-2d")
        self.client.logout()
        r = self.post("sv", "student", next="https://evil.example.com/steal")
        self.assertEqual(r["Location"], "/tai-khoan/dashboard/")

    def test_inactive_account_is_refused(self):
        User.objects.filter(username="sv").update(is_active=False)
        self.assertNotIn("_auth_user_id", self.post("sv", "student").wsgi_request.session)
