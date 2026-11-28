"""Cầu nối Module 1 → Module 2: gợi ý mẫu trực quan hóa và tham số khởi tạo từ ĐỀ BÀI của một bài giải.

Chỉ đọc lại đầu vào bằng các bộ phân tích an toàn của lõi; không tính lại lời giải. Khóa trong `params` khớp với
`default_params` của các mẫu `VizTemplate` đã nạp bởi `seed_course` (Module 2 sẽ dựng hình từ đúng các tham số này).
Hiện hỗ trợ các trường hợp 2D mà Module 2 sẽ làm trước; trường hợp khác trả về None.
"""
from __future__ import annotations

from typing import Optional

import sympy as sp

from .engine.core import InputError
from .engine.exprparse import parse_linear_forms
from .engine.parsing import parse_equations, parse_matrix, parse_vector, parse_vectors


def _num(x):
    x = sp.nsimplify(x)
    return int(x) if x.is_Integer else float(x)


def _rows(M: sp.Matrix):
    return [[_num(M[i, j]) for j in range(M.cols)] for i in range(M.rows)]


def suggest_visualization(ptype: str, payload: dict) -> Optional[dict]:
    try:
        if ptype in ("determinant", "eigen"):
            A = parse_matrix(payload.get("matrix", ""))
            if A.shape == (2, 2):
                return {"template": "determinant-area" if ptype == "determinant" else "eigen-2d", "params": {"A": _rows(A)}}
        elif ptype == "linear_map":
            method = payload.get("method")
            if method == "matrix":
                A = parse_matrix(payload.get("matrix", ""))
            elif method == "formula":
                A, _ = parse_linear_forms(payload.get("equations", ""))
            else:
                return None
            if A.shape == (2, 2):
                return {"template": "linear-map-2d", "params": {"A": _rows(A), "show_grid": True}}
        elif ptype == "system":
            if (payload.get("equations") or "").strip():
                A, b, _ = parse_equations(payload["equations"])
            else:
                A, b = parse_matrix(payload.get("matrix", "")), parse_vector(payload.get("vector", ""))
            if A.shape == (2, 2) and b.rows == 2:
                return {"template": "lines-planes", "params": {"system": _rows(A.row_join(b))}}
        elif ptype == "independence":
            vs = parse_vectors(payload.get("vectors", ""))
            if len(vs) == 2 and vs[0].rows == 2:
                return {"template": "span-independence", "params": {"u": [_num(x) for x in vs[0]], "v": [_num(x) for x in vs[1]]}}
    except InputError:
        return None
    return None
