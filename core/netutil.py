"""Tiện ích mạng dùng chung."""
import ipaddress

from django.conf import settings


def client_ip(request) -> str:
    """Địa chỉ IP của người gọi.

    Mặc định lấy REMOTE_ADDR. Khi chạy sau N reverse proxy TIN CẬY (cài `TRUSTED_PROXY_COUNT` = N > 0, ví dụ trên Render)
    lấy phần tử thứ N tính từ CUỐI của X-Forwarded-For, tức địa chỉ do chính proxy của bạn ghi nhận. Các phần tử bên trái do
    người gọi tự khai nên không bao giờ được tin (chống giả mạo để né giới hạn tần suất).
    """
    remote = request.META.get("REMOTE_ADDR", "unknown")
    n = getattr(settings, "TRUSTED_PROXY_COUNT", 0)
    if n <= 0:
        return remote
    parts = [p.strip() for p in request.META.get("HTTP_X_FORWARDED_FOR", "").split(",") if p.strip()]
    if len(parts) < n:
        return remote
    candidate = parts[-n]
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        return remote
