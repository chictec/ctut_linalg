"""Tạo tài khoản quản trị từ biến môi trường nếu chưa có (chạy lặp lại an toàn).

Dùng khi triển khai trên nền tảng không có Shell (ví dụ Render miễn phí):
  DJANGO_SUPERUSER_USERNAME, DJANGO_SUPERUSER_PASSWORD, (tùy chọn) DJANGO_SUPERUSER_EMAIL
Nếu tài khoản đã tồn tại thì KHÔNG đổi mật khẩu. Thiếu biến thì bỏ qua và báo rõ.
"""
import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Tạo superuser từ biến môi trường nếu chưa tồn tại."

    def handle(self, *args, **opts):
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
        if not username or not password:
            self.stdout.write("Bỏ qua: chưa đặt DJANGO_SUPERUSER_USERNAME/DJANGO_SUPERUSER_PASSWORD.")
            return
        User = get_user_model()
        if User.objects.filter(username=username).exists():
            self.stdout.write(f"Tài khoản '{username}' đã tồn tại, giữ nguyên.")
            return
        User.objects.create_superuser(username=username, password=password,
                                      email=os.environ.get("DJANGO_SUPERUSER_EMAIL", ""))
        self.stdout.write(self.style.SUCCESS(f"Đã tạo superuser '{username}'."))
