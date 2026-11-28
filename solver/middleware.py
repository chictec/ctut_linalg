"""Cho phép nhúng trang giải toán vào website của Khoa (WordPress) một cách có kiểm soát.

- Header Content-Security-Policy: frame-ancestors chỉ cho các origin khai báo trong SOLVER_EMBED_ORIGINS.
- CORS cho /api/ chỉ với các origin đó (không dùng '*').
"""
from django.conf import settings
from django.http import HttpResponse


class EmbedHeadersMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        is_api = request.path.startswith("/api/")
        if is_api and request.method == "OPTIONS":
            response = HttpResponse(status=204)
        else:
            response = self.get_response(request)

        origins = settings.EMBED_ORIGINS
        origin = request.headers.get("Origin", "")
        if is_api and origin and origin in origins:
            response["Access-Control-Allow-Origin"] = origin
            response["Access-Control-Allow-Methods"] = "POST, OPTIONS"
            response["Access-Control-Allow-Headers"] = "Content-Type"
            response["Vary"] = "Origin"
        if getattr(response, "xframe_options_exempt", False):
            response["Content-Security-Policy"] = "frame-ancestors 'self' " + " ".join(origins)
        return response
