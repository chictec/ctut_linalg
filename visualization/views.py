"""Trang trực quan hóa (Module 2). Dữ liệu hình do API trả về dạng JSON; trình duyệt vẽ bằng Plotly.js."""
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET


@require_GET
@ensure_csrf_cookie  # để trang gọi được các API lưu cấu hình (POST) với mã CSRF
def index(request):
    return render(request, "visualization/index.html", {"logged_in": request.user.is_authenticated})
