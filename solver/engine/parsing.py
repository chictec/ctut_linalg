"""Phân tích dữ liệu nhập của sinh viên.

Bảo mật: KHÔNG dùng eval/sympify trên chuỗi người dùng. Chỉ chấp nhận số nguyên,
số thập phân (dấu chấm) và phân số a/b, được chuyển bằng sympy.Rational.
"""
from __future__ import annotations

import re
from typing import List, Tuple

import sympy as sp

from .core import InputError

MAX_DIM = 8
MAX_TOKEN_LEN = 14
_NUM = re.compile(r"^[+-]?\d+(\.\d+)?(/\d+)?$")
_TERM = re.compile(r"^(?P<num>\d+(?:\.\d+)?(?:/\d+)?)?\*?(?P<var>[A-Za-z][A-Za-z0-9_]*)?$")


def _normalize(text: str) -> str:
    return (text or "").replace("−", "-").replace("–", "-").replace("\u00a0", " ")


def parse_number(tok: str) -> sp.Rational:
    tok = tok.strip()
    if len(tok) > MAX_TOKEN_LEN or not _NUM.match(tok):
        raise InputError(
            f"Giá trị '{tok[:20]}' không hợp lệ. Chỉ nhập số nguyên, số thập phân (dùng dấu chấm) "
            f"hoặc phân số dạng a/b."
        )
    try:
        return sp.Rational(tok)
    except ZeroDivisionError:
        raise InputError(f"Phân số '{tok}' có mẫu số bằng 0.")


def parse_matrix(text: str, name: str = "Ma trận", max_dim: int = MAX_DIM) -> sp.Matrix:
    """Mỗi hàng một dòng (hoặc cách nhau bằng dấu ';'); các phần tử cách nhau bởi khoảng trắng hoặc dấu phẩy."""
    text = _normalize(text).strip()
    if not text:
        raise InputError(f"{name}: chưa nhập dữ liệu.")
    rows = [r for r in re.split(r"[\n;]+", text) if r.strip()]
    data: List[List[sp.Rational]] = []
    for r in rows:
        toks = [t for t in re.split(r"[\s,]+", r.strip()) if t]
        data.append([parse_number(t) for t in toks])
    width = {len(r) for r in data}
    if len(width) != 1:
        raise InputError(f"{name}: các hàng có số phần tử khác nhau, hãy kiểm tra lại.")
    if len(data) > max_dim or len(data[0]) > max_dim:
        raise InputError(f"{name}: kích thước tối đa cho phép là {max_dim}×{max_dim}.")
    return sp.Matrix(data)


def parse_vector(text: str, name: str = "Vector") -> sp.Matrix:
    text = _normalize(text).strip()
    if not text:
        raise InputError(f"{name}: chưa nhập dữ liệu.")
    toks = [t for t in re.split(r"[\s,;]+", text) if t]
    if len(toks) > MAX_DIM:
        raise InputError(f"{name}: tối đa {MAX_DIM} phần tử.")
    return sp.Matrix([parse_number(t) for t in toks])


def parse_vectors(text: str) -> List[sp.Matrix]:
    """Mỗi dòng là một vector (các thành phần cách nhau bởi khoảng trắng/dấu phẩy)."""
    rows = [r for r in re.split(r"[\n;]+", _normalize(text).strip()) if r.strip()]
    if not rows:
        raise InputError("Hệ vector: chưa nhập dữ liệu.")
    vecs = [parse_vector(r, f"Vector {i + 1}") for i, r in enumerate(rows)]
    if len({v.rows for v in vecs}) != 1:
        raise InputError("Các vector phải có cùng số thành phần.")
    if len(vecs) > MAX_DIM:
        raise InputError(f"Tối đa {MAX_DIM} vector.")
    return vecs


def _parse_side(side: str) -> Tuple[dict, sp.Rational]:
    s = side.replace(" ", "")
    if not s:
        raise InputError("Một vế của phương trình đang để trống.")
    s = s.replace("-", "+-")
    coeffs: dict = {}
    const = sp.Integer(0)
    for piece in s.split("+"):
        if piece == "":
            continue
        sign = 1
        if piece.startswith("-"):
            sign, piece = -1, piece[1:]
        m = _TERM.match(piece)
        if not m or (m.group("num") is None and m.group("var") is None):
            raise InputError(
                f"Không hiểu số hạng '{piece}'. Chỉ hỗ trợ phương trình bậc nhất dạng 2x + 3y - z = 5 "
                f"(không dùng ngoặc, lũy thừa hay tích các ẩn)."
            )
        num = parse_number(m.group("num")) if m.group("num") else sp.Integer(1)
        num = sign * num
        var = m.group("var")
        if var is None:
            const += num
        else:
            coeffs[var] = coeffs.get(var, 0) + num
    return coeffs, const


def parse_equations(text: str) -> Tuple[sp.Matrix, sp.Matrix, List[str]]:
    """Chuyển hệ phương trình dạng chữ thành (A, b, tên biến theo thứ tự xuất hiện)."""
    lines = [l for l in re.split(r"[\n;]+", _normalize(text)) if l.strip()]
    if not lines:
        raise InputError("Chưa nhập phương trình nào.")
    if len(lines) > MAX_DIM:
        raise InputError(f"Tối đa {MAX_DIM} phương trình.")
    parsed = []
    names: List[str] = []
    for ln in lines:
        if ln.count("=") != 1:
            raise InputError(f"Phương trình '{ln.strip()}' phải có đúng một dấu '='.")
        left, right = ln.split("=")
        lc, lk = _parse_side(left)
        rc, rk = _parse_side(right)
        coeffs = dict(lc)
        for v, c in rc.items():
            coeffs[v] = coeffs.get(v, 0) - c
        for v in list(lc) + list(rc):
            if v not in names:
                names.append(v)
        parsed.append((coeffs, rk - lk))
    if not names:
        raise InputError("Hệ phương trình không chứa ẩn nào.")
    if len(names) > MAX_DIM:
        raise InputError(f"Tối đa {MAX_DIM} ẩn.")
    A = sp.Matrix([[c.get(v, 0) for v in names] for c, _ in parsed])
    b = sp.Matrix([k for _, k in parsed])
    return A, b, names
