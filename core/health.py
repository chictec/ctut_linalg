"""Kiểm tra sức khỏe: /healthz (nhẹ) và /healthz/full (CSDL, cache, worker Celery)."""
from django.conf import settings
from django.core.cache import cache
from django.db import connection
from django.http import JsonResponse

from .netutil import client_ip


def _db_version() -> str:
    if connection.vendor == "mysql":
        return ".".join(map(str, connection.mysql_version))
    if connection.vendor == "postgresql":
        v = connection.pg_version  # ví dụ 160015
        return f"{v // 10000}.{v % 10000}"
    return ""


def _celery_check() -> dict:
    if settings.CELERY_TASK_ALWAYS_EAGER:
        return {"ok": True, "mode": "eager (chạy đồng bộ, không dùng worker)"}
    try:
        from config.celery import app
        reply = app.control.inspect(timeout=1.0).ping() or {}
        return {"ok": bool(reply), "workers": sorted(reply)}
    except Exception as e:
        return {"ok": False, "error": type(e).__name__}


def full(request):
    checks = {}
    try:
        with connection.cursor() as c:
            c.execute("SELECT 1")
        checks["database"] = {"ok": True, "vendor": connection.vendor, "version": _db_version()}
    except Exception as e:
        checks["database"] = {"ok": False, "error": type(e).__name__}
    try:
        cache.set("healthz", "1", 5)
        checks["cache"] = {"ok": cache.get("healthz") == "1"}
    except Exception as e:
        checks["cache"] = {"ok": False, "error": type(e).__name__}
    checks["celery_workers"] = _celery_check()
    seen = client_ip(request)
    ok = all(v["ok"] for v in checks.values())
    return JsonResponse({"ok": ok, "checks": checks, "client_ip_seen": seen, "trusted_proxy_count": settings.TRUSTED_PROXY_COUNT},
                        status=200 if ok else 503)
