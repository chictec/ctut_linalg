import json
import logging
import time

from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.clickjacking import xframe_options_exempt
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .engine import InputError, solve
from .models import SolveLog
from core.netutil import client_ip
from .persistence import persist_solution
from .viz_link import suggest_visualization

logger = logging.getLogger("solver")


def _user(request):
    return request.user if request.user.is_authenticated else None


def _client_ip(request) -> str:
    # Chỉ tin phần tử X-Forwarded-For do proxy của mình thêm vào (TRUSTED_PROXY_COUNT), xem core/netutil.py.
    return client_ip(request)


def _rate_limited(request) -> bool:
    limit = settings.SOLVER_RATE_LIMIT_PER_MIN
    if limit <= 0:
        return False
    key = f"solver-rl:{_client_ip(request)}:{int(time.time() // 60)}"
    cache.add(key, 0, timeout=70)
    return cache.incr(key) > limit


@require_GET
@xframe_options_exempt  # được phép nhúng, nhưng giới hạn origin bằng CSP frame-ancestors (xem middleware)
@ensure_csrf_cookie  # để trang gọi được API lưu bài (PATCH) với mã CSRF
def index(request):
    return render(request, "solver/index.html", {"embed": request.GET.get("embed") == "1", "logged_in": request.user.is_authenticated})


@require_GET
def healthz(request):
    return HttpResponse("ok", content_type="text/plain")


@csrf_exempt  # API không có phiên đăng nhập/hành động thay đổi dữ liệu người dùng; bị giới hạn tần suất
@require_POST
def api_solve(request):
    if _rate_limited(request):
        return JsonResponse({"ok": False, "error": "Bạn gửi yêu cầu quá nhanh, vui lòng thử lại sau ít phút."}, status=429)
    if len(request.body) > 20_000:
        return JsonResponse({"ok": False, "error": "Dữ liệu gửi lên quá lớn."}, status=413)
    try:
        payload = json.loads(request.body.decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"ok": False, "error": "Yêu cầu không phải JSON hợp lệ."}, status=400)

    ptype = str(payload.get("type", ""))[:32]
    method = str(payload.get("method", ""))[:16]
    embed = bool(payload.get("embed"))
    started = time.perf_counter()
    try:
        sol = solve(payload)
    except InputError as exc:
        _log(ptype, method, False, False, 0, started, embed, _user(request))
        return JsonResponse({"ok": False, "error": str(exc)}, status=400)
    except Exception:  # lỗi không lường trước: ghi log chi tiết, trả thông báo chung
        logger.exception("Lỗi khi giải bài (type=%s)", ptype)
        _log(ptype, method, False, False, 0, started, embed, _user(request))
        return JsonResponse({"ok": False, "error": "Hệ thống gặp lỗi khi xử lý bài toán này. Vui lòng kiểm tra lại dữ liệu nhập."}, status=500)

    _log(ptype, method, True, sol.verified, len(sol.steps), started, embed, _user(request))
    data = sol.to_dict()
    data["viz"] = suggest_visualization(ptype, payload)
    user = _user(request)
    if user is not None:  # chỉ lưu nội dung bài của người dùng đã đăng nhập
        try:
            data["solution_id"] = persist_solution(user, payload, data, int((time.perf_counter() - started) * 1000)).pk
        except Exception:
            logger.exception("Không lưu được lời giải")
    return JsonResponse({"ok": True, "solution": data})


def _log(ptype, method, ok, verified, n_steps, started, embed, user=None):
    ms = int((time.perf_counter() - started) * 1000)
    logger.info("solve type=%s method=%s ok=%s verified=%s steps=%s ms=%s", ptype, method, ok, verified, n_steps, ms)
    try:
        SolveLog.objects.create(problem_type=ptype or "?", method=method, ok=ok, verified=verified,
                                n_steps=n_steps, duration_ms=ms, embed=embed, user=user)
    except Exception:
        logger.exception("Không ghi được SolveLog")


def _owner_key(request) -> str:
    return f"u{request.user.pk}" if request.user.is_authenticated else f"ip:{_client_ip(request)}"


@csrf_exempt
@require_POST
def api_solve_async(request):
    """Đưa bài vào hàng đợi Celery; trả task_id để hỏi kết quả ở /api/solve/status/<id>/."""
    from .tasks import solve_task
    if _rate_limited(request):
        return JsonResponse({"ok": False, "error": "Bạn gửi yêu cầu quá nhanh, vui lòng thử lại sau ít phút."}, status=429)
    if len(request.body) > 20_000:
        return JsonResponse({"ok": False, "error": "Dữ liệu gửi lên quá lớn."}, status=413)
    try:
        payload = json.loads(request.body.decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"ok": False, "error": "Yêu cầu không phải JSON hợp lệ."}, status=400)
    try:
        res = solve_task.delay(payload, request.user.pk if request.user.is_authenticated else None)
    except Exception:
        logger.exception("Không gửi được tác vụ vào hàng đợi")
        return JsonResponse({"ok": False, "error": "Hàng đợi tác vụ hiện không khả dụng."}, status=503)
    cache.set(f"solve-task:{res.id}", _owner_key(request), 3600)
    if res.ready():  # chế độ eager (không có worker): kết quả đã có, lưu vào cache dùng chung cho mọi tiến trình
        cache.set(f"solve-result:{res.id}", res.result, 3600)
    return JsonResponse({"ok": True, "task_id": res.id}, status=202)


@require_GET
def api_solve_status(request, task_id):
    from celery.result import AsyncResult
    if cache.get(f"solve-task:{task_id}") != _owner_key(request):
        return JsonResponse({"ok": False, "error": "Không tìm thấy tác vụ."}, status=404)
    cached = cache.get(f"solve-result:{task_id}")
    if cached is not None:
        return JsonResponse({"state": "SUCCESS", **cached})
    r = AsyncResult(task_id)
    if not r.ready():
        return JsonResponse({"ok": True, "state": r.state})
    if r.failed():
        return JsonResponse({"ok": False, "state": "FAILURE", "error": "Tác vụ thất bại."}, status=500)
    return JsonResponse({"state": "SUCCESS", **r.result})
