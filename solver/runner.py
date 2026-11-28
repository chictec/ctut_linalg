"""Chạy solver trong tiến trình con với giới hạn thời gian thực (hoạt động như nhau trên Windows và Linux)."""
import json
import logging
import os
import subprocess
import sys

from django.conf import settings

logger = logging.getLogger("solver")


class SolveTimeout(Exception):
    pass


def run_isolated(payload: dict, timeout: float) -> dict:
    """Trả về dict như isolated_child (kind = ok | input_error | error). Quá hạn: ném SolveTimeout và kết thúc tiến trình con."""
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    proc = subprocess.Popen(
        [sys.executable, "-m", "solver.isolated_child"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        cwd=str(settings.BASE_DIR), env=env,
    )
    try:
        out, err = proc.communicate(json.dumps(payload, ensure_ascii=False).encode("utf-8"), timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.communicate()
        raise SolveTimeout from None
    if proc.returncode != 0 or not out:
        logger.error("Tiến trình giải bài lỗi (mã %s): %s", proc.returncode, err.decode("utf-8", "replace")[-500:])
        return {"kind": "error", "error": "ChildProcessFailed"}
    return json.loads(out.decode("utf-8"))
