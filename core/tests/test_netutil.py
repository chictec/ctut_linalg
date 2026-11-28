"""Xác định IP người gọi sau reverse proxy và giới hạn tần suất theo tài khoản / IP."""
import json

from django.core.cache import cache
from django.core.management import call_command
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings

from accounts.models import User
from core.netutil import client_ip

R = "/api/v1/viz/render/"


class ClientIpTests(SimpleTestCase):
    def req(self, remote="10.0.0.1", xff=None):
        extra = {"REMOTE_ADDR": remote}
        if xff is not None:
            extra["HTTP_X_FORWARDED_FOR"] = xff
        return RequestFactory().get("/", **extra)

    @override_settings(TRUSTED_PROXY_COUNT=0)
    def test_default_ignores_forwarded_header(self):
        self.assertEqual(client_ip(self.req(xff="1.2.3.4")), "10.0.0.1")

    @override_settings(TRUSTED_PROXY_COUNT=1)
    def test_one_trusted_proxy_uses_last_entry_and_ignores_spoofed_prefix(self):
        self.assertEqual(client_ip(self.req(xff="203.0.113.9")), "203.0.113.9")
        self.assertEqual(client_ip(self.req(xff="6.6.6.6, 7.7.7.7, 203.0.113.9")), "203.0.113.9")  # phần tử bên trái do người gọi tự khai

    @override_settings(TRUSTED_PROXY_COUNT=2)
    def test_two_trusted_proxies_use_second_from_end(self):
        self.assertEqual(client_ip(self.req(xff="6.6.6.6, 203.0.113.9, 172.16.0.5")), "203.0.113.9")

    @override_settings(TRUSTED_PROXY_COUNT=2)
    def test_short_or_garbage_header_falls_back_to_remote_addr(self):
        self.assertEqual(client_ip(self.req(xff="203.0.113.9")), "10.0.0.1")
        self.assertEqual(client_ip(self.req(xff="khong-phai-ip, rac")), "10.0.0.1")
        self.assertEqual(client_ip(self.req()), "10.0.0.1")

    @override_settings(TRUSTED_PROXY_COUNT=1)
    def test_ipv6_is_normalised(self):
        self.assertEqual(client_ip(self.req(xff="2001:DB8:0:0:0:0:0:1")), "2001:db8::1")


@override_settings(VIZ_RATE_LIMIT_PER_MIN=3)
class VizRateLimitIdentityTests(TestCase):
    def setUp(self):
        cache.clear()
        call_command("seed_course", verbosity=0)
        self.a = User.objects.create_user("a", password="x-test-pass", role="student")
        self.b = User.objects.create_user("b", password="x-test-pass", role="student")

    def hit(self, client, n, **extra):
        return [client.post(R, json.dumps({"template": "determinant-area"}), content_type="application/json", **extra).status_code for _ in range(n)]

    def test_each_logged_in_user_has_own_budget_even_from_same_ip(self):
        from django.test import Client
        ca, cb = Client(), Client()
        ca.force_login(self.a)
        cb.force_login(self.b)
        self.assertEqual(self.hit(ca, 5), [200, 200, 200, 429, 429])
        self.assertEqual(self.hit(cb, 3), [200, 200, 200])  # người dùng khác cùng IP không bị ảnh hưởng

    @override_settings(TRUSTED_PROXY_COUNT=1)
    def test_anonymous_users_behind_proxy_are_told_apart_by_forwarded_ip(self):
        self.assertEqual(self.hit(self.client, 4, HTTP_X_FORWARDED_FOR="203.0.113.1"), [200, 200, 200, 429])
        self.assertEqual(self.hit(self.client, 3, HTTP_X_FORWARDED_FOR="203.0.113.2"), [200, 200, 200])
        # giả mạo phần tử bên trái không giúp né giới hạn
        self.assertEqual(self.hit(self.client, 1, HTTP_X_FORWARDED_FOR="9.9.9.9, 203.0.113.1"), [429])

    def test_healthz_full_reports_seen_ip(self):
        d = self.client.get("/healthz/full").json()
        self.assertIn("client_ip_seen", d)
        self.assertEqual(d["trusted_proxy_count"], 0)
