"""Buộc đổi mật khẩu tạm ở lần đăng nhập đầu: khi cờ phiên `must_change_password` bật, chỉ cho vào trang đổi mật khẩu, đăng xuất và tệp tĩnh."""
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import reverse

SESSION_KEY = "must_change_password"


class ForcePasswordChangeMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated and request.session.get(SESSION_KEY):
            allowed = (reverse("password_change"), reverse("logout"))
            p = request.path
            if p not in allowed and not p.startswith("/static/") and p != "/healthz":
                if p.startswith("/api/") or p.endswith("/api/solve/") or "application/json" in request.headers.get("Accept", ""):
                    return JsonResponse({"ok": False, "error": "Bạn cần đổi mật khẩu tạm trước khi tiếp tục."}, status=403)
                return redirect("password_change")
        return self.get_response(request)
