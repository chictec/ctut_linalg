"""API trực quan hóa (Module 2). Máy chủ chỉ trả dữ liệu JSON; trình duyệt vẽ bằng Plotly.js.

- `templates/`, `render/`: không cần đăng nhập, không có tác dụng phụ (nên không cần CSRF), có giới hạn tần suất.
- `saved/`, `track/`, `session/`: cần đăng nhập, dùng phiên Django kèm kiểm tra CSRF.
"""
import time

from django.conf import settings
from django.contrib.auth import get_user
from django.core.cache import cache
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from analytics.models import LearningActivity
from core.netutil import client_ip
from visualization import engine
from visualization.engine import VizError
from visualization.models import Visualization, VizSession, VizTemplate

MAX_SAVED_PER_USER = 50


def _who(request) -> str:
    """Khóa giới hạn tần suất: theo tài khoản nếu đã đăng nhập (đọc phiên Django, không áp CSRF), nếu không thì theo IP."""
    # get_user đọc thẳng phiên Django; không dùng request._request.user vì DRF ghi đè nó thành AnonymousUser khi view không có lớp xác thực
    u = get_user(request._request)
    return f"u{u.pk}" if u.is_authenticated else f"ip:{client_ip(request._request)}"


def _rate_limited(request) -> bool:
    limit = settings.VIZ_RATE_LIMIT_PER_MIN
    if limit <= 0:
        return False
    key = f"viz-rl:{_who(request)}:{int(time.time() // 60)}"
    cache.add(key, 0, timeout=70)
    return cache.incr(key) > limit


class VietnameseErrors:
    """Mọi lỗi của API trực quan hóa có cùng dạng {"ok": false, "error": "<tiếng Việt>"} (kể cả lỗi do DRF tự sinh)."""

    MESSAGES = {400: "Dữ liệu gửi lên không hợp lệ (cần JSON đúng cú pháp).", 401: "Cần đăng nhập để dùng chức năng này.",
                403: "Không có quyền thực hiện (cần đăng nhập, hoặc phiên làm việc hết hạn: hãy tải lại trang).",
                404: "Không tìm thấy.", 405: "Phương thức không được hỗ trợ.", 415: "Dữ liệu gửi lên phải là JSON."}

    def handle_exception(self, exc):
        resp = super().handle_exception(exc)
        if isinstance(resp.data, dict) and "ok" not in resp.data:
            resp.data = {"ok": False, "error": self.MESSAGES.get(resp.status_code, "Yêu cầu không hợp lệ.")}
        return resp


def _bad(msg, code=400):
    return Response({"ok": False, "error": msg}, status=code)


def _template_row(slug):
    return VizTemplate.objects.filter(slug=slug, is_active=True).select_related("topic").first()


class TemplateList(VietnameseErrors, APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        inactive = set(VizTemplate.objects.filter(is_active=False).values_list("slug", flat=True))
        return Response({"ok": True, "templates": [t for t in engine.describe() if t["slug"] not in inactive]})


class Render(VietnameseErrors, APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        if _rate_limited(request):
            return _bad("Quá nhiều yêu cầu trong một phút, hãy thử lại sau.", 429)
        body = request.data
        if not isinstance(body, dict):
            return _bad("Dữ liệu gửi lên phải là một đối tượng JSON.")
        slug = body.get("template")
        if not isinstance(slug, str):
            return _bad("Thiếu tên mẫu.")
        row = VizTemplate.objects.filter(slug=slug).values("is_active").first()
        if row is not None and not row["is_active"]:
            return _bad("Mẫu này đang bị tắt.", 404)
        try:
            out = engine.render(slug, body.get("params"))
        except VizError as e:
            return _bad(str(e))
        return Response({"ok": True, **out})


class AuthedView(VietnameseErrors, APIView):
    authentication_classes = [SessionAuthentication]  # có kiểm tra CSRF
    permission_classes = [IsAuthenticated]


def _saved_json(v: Visualization) -> dict:
    t = v.template
    return {"id": v.id, "template": t.slug if t else None, "title": t.title if t else "", "params": v.parameters, "created_at": v.created_at.isoformat()}


class SavedList(AuthedView):
    def get(self, request):
        qs = Visualization.objects.filter(user=request.user, is_saved=True).select_related("template").order_by("-created_at")[:MAX_SAVED_PER_USER]
        return Response({"ok": True, "saved": [_saved_json(v) for v in qs]})

    def post(self, request):
        body = request.data if isinstance(request.data, dict) else {}
        slug = body.get("template")
        row = _template_row(slug) if isinstance(slug, str) else None
        if row is None:
            return _bad("Mẫu không tồn tại hoặc chưa được nạp (cần chạy seed_course).", 404)
        try:
            params = engine.validate(slug, body.get("params"))
        except VizError as e:
            return _bad(str(e))
        if Visualization.objects.filter(user=request.user, is_saved=True).count() >= MAX_SAVED_PER_USER:
            return _bad(f"Mỗi người chỉ lưu tối đa {MAX_SAVED_PER_USER} cấu hình; hãy xóa bớt.")
        v = Visualization.objects.create(user=request.user, template=row, topic=row.topic, visualization_type=row.kind, input_data={},
                                         parameters=params, library="plotly", is_saved=True)
        return Response({"ok": True, "saved": _saved_json(v)}, status=201)


class SavedDetail(AuthedView):
    def delete(self, request, pk):
        n, _ = Visualization.objects.filter(pk=pk, user=request.user, is_saved=True).delete()
        return Response({"ok": True}) if n else _bad("Không tìm thấy cấu hình.", 404)


class Track(AuthedView):
    """Ghi hoạt động VIEW_VISUAL khi người dùng mở một mẫu (tối đa một lần mỗi 30 giây cho cùng mẫu)."""

    def post(self, request):
        body = request.data if isinstance(request.data, dict) else {}
        slug = body.get("template")
        row = _template_row(slug) if isinstance(slug, str) else None
        if row is None:
            return _bad("Mẫu không tồn tại.", 404)
        if not cache.add(f"viz-track:{request.user.id}:{slug}", 1, timeout=30):
            return Response({"ok": True, "logged": False})
        LearningActivity.objects.create(user=request.user, activity_type=LearningActivity.Type.VIEW_VISUAL, topic=row.topic,
                                        ref_type="viz_template", ref_id=slug)
        return Response({"ok": True, "logged": True})


class Session(AuthedView):
    """Ghi một phiên tương tác (số lần thay đổi tham số, thời lượng) để phục vụ phân tích thực nghiệm."""

    def post(self, request):
        body = request.data if isinstance(request.data, dict) else {}
        slug = body.get("template")
        row = _template_row(slug) if isinstance(slug, str) else None
        if row is None:
            return _bad("Mẫu không tồn tại.", 404)
        try:
            params = engine.validate(slug, body.get("params"))
        except VizError as e:
            return _bad(str(e))

        def count(key, cap):
            v = body.get(key, 0)
            return max(0, min(int(v), cap)) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0
        s = VizSession.objects.create(template=row, user=request.user, params=params, n_interactions=count("n_interactions", 100000),
                                      duration_s=count("duration_s", 86400))
        return Response({"ok": True, "id": s.id}, status=201)
