"""Kiểm tra và chuẩn hóa tham số theo `param_schema` của mẫu. Không phụ thuộc Django."""
from __future__ import annotations

import math
from fractions import Fraction

MAX_ABS = 100  # giới hạn |giá trị| chấp nhận ở máy chủ (khoảng của thanh trượt trên giao diện hẹp hơn)


class VizError(ValueError):
    """Lỗi đầu vào của người dùng (thông báo tiếng Việt, hiển thị trực tiếp)."""


def to_frac(x) -> Fraction:
    """Số người dùng nhập → phân số đúng theo cách viết thập phân (0.1 → 1/10)."""
    return Fraction(x) if isinstance(x, int) else Fraction(repr(float(x)))


def _number(v, label):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise VizError(f"«{label}» phải là một số.")
    if isinstance(v, float) and not math.isfinite(v):
        raise VizError(f"«{label}» phải là số hữu hạn.")
    if abs(v) > MAX_ABS:
        raise VizError(f"«{label}» phải có giá trị tuyệt đối không quá {MAX_ABS}.")
    return v


def validate_params(schema: dict, defaults: dict, params) -> dict:
    """Trả về dict tham số đã kiểm tra (đủ khóa; khóa thiếu lấy giá trị mặc định). Ném VizError nếu sai."""
    if params is None:
        params = {}
    if not isinstance(params, dict):
        raise VizError("Tham số phải là một đối tượng JSON.")
    props = schema.get("properties", {})
    extra = sorted(set(params) - set(props))
    if extra:
        raise VizError("Tham số không được hỗ trợ: " + ", ".join(map(str, extra)) + ".")
    out = {}
    for key, spec in props.items():
        val = params.get(key, defaults.get(key))
        label = spec.get("label", key)
        t = spec.get("type")
        if t == "number":
            out[key] = _number(val, label)
        elif t == "boolean":
            if not isinstance(val, bool):
                raise VizError(f"«{label}» phải là đúng hoặc sai.")
            out[key] = val
        elif t == "vector":
            if not isinstance(val, (list, tuple)) or len(val) != spec["dim"]:
                raise VizError(f"«{label}» phải gồm đúng {spec['dim']} số.")
            out[key] = [_number(x, label) for x in val]
        elif t == "matrix":
            r, c = spec["rows"], spec["cols"]
            if not isinstance(val, (list, tuple)) or len(val) != r or any(not isinstance(row, (list, tuple)) or len(row) != c for row in val):
                raise VizError(f"«{label}» phải là ma trận {r}×{c}.")
            out[key] = [[_number(x, label) for x in row] for row in val]
        else:  # schema sai là lỗi lập trình, không phải lỗi người dùng
            raise AssertionError(f"Kiểu tham số không hỗ trợ: {t}")
    return out
