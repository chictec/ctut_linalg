"""Tác vụ nền của Module 1: giải bài nặng (ví dụ trị riêng cấp 4) không chặn tiến trình web."""
import logging
import time

from celery import shared_task
from celery.exceptions import SoftTimeLimitExceeded
from django.conf import settings
from django.contrib.auth import get_user_model

from .engine import InputError, solve
from .persistence import persist_solution
from .runner import SolveTimeout, run_isolated
from .viz_link import suggest_visualization

logger = logging.getLogger("solver")
TIMEOUT_MSG = "Bài toán quá phức tạp, vượt thời gian xử lý cho phép."
FAIL_MSG = "Hệ thống gặp lỗi khi xử lý bài toán này."


def _compute(payload: dict) -> dict:
    """Trả về {"kind": "ok"|"input_error"|"error"|"timeout", ...}."""
    limit = settings.SOLVER_TASK_SOFT_LIMIT
    if settings.SOLVER_TASK_ISOLATE:  # Windows: pool threads/solo không có time limit nên dùng tiến trình con
        try:
            return run_isolated(payload, limit)
        except SolveTimeout:
            return {"kind": "timeout"}
    try:
        return {"kind": "ok", "solution": solve(payload).to_dict()}
    except InputError as exc:
        return {"kind": "input_error", "error": str(exc)}
    except SoftTimeLimitExceeded:
        return {"kind": "timeout"}
    except Exception:
        logger.exception("Lỗi khi giải bài nền")
        return {"kind": "error"}


@shared_task(bind=True, soft_time_limit=settings.SOLVER_TASK_SOFT_LIMIT, time_limit=settings.SOLVER_TASK_SOFT_LIMIT + 10)
def solve_task(self, payload: dict, user_id: int | None = None) -> dict:
    """Trả về dict JSON-an-toàn: {"ok": True, "solution": {...}} hoặc {"ok": False, "error": "..."}."""
    started = time.perf_counter()
    res = _compute(payload)
    kind = res["kind"]
    if kind == "input_error":
        return {"ok": False, "error": res["error"]}
    if kind == "timeout":
        return {"ok": False, "error": TIMEOUT_MSG}
    if kind != "ok":
        return {"ok": False, "error": FAIL_MSG}
    data = res["solution"]
    data["viz"] = suggest_visualization(str(payload.get("type", "")), payload)
    if user_id:
        user = get_user_model().objects.filter(pk=user_id).first()
        if user:
            try:
                data["solution_id"] = persist_solution(user, payload, data, int((time.perf_counter() - started) * 1000)).pk
            except Exception:
                logger.exception("Không lưu được lời giải")
    return {"ok": True, "solution": data}
