"""Cấu trúc dữ liệu và tiện ích LaTeX dùng chung cho lời giải từng bước.

Lõi toán học (package `engine`) KHÔNG phụ thuộc Django để có thể kiểm thử độc lập,
tái sử dụng trong Jupyter/Streamlit hoặc dịch vụ khác.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import List

import sympy as sp


class InputError(ValueError):
    """Dữ liệu đầu vào không hợp lệ; thông điệp được hiển thị trực tiếp cho sinh viên."""


@dataclass
class Step:
    title: str
    explanation: str
    latex: List[str] = field(default_factory=list)


@dataclass
class Check:
    name: str
    passed: bool
    detail: str = ""


@dataclass
class Solution:
    problem_type: str
    problem_latex: str = ""
    steps: List[Step] = field(default_factory=list)
    answer_latex: str = ""
    answer_text: str = ""
    checks: List[Check] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def add(self, title: str, explanation: str, *latex: str) -> None:
        self.steps.append(Step(title, explanation, [x for x in latex if x]))

    def check(self, name: str, passed: bool, detail: str = "") -> None:
        self.checks.append(Check(name, bool(passed), detail))

    @property
    def verified(self) -> bool:
        return bool(self.checks) and all(c.passed for c in self.checks)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["verified"] = self.verified
        return d


# ---------------------------------------------------------------- tiện ích SymPy
def is_zero(x) -> bool:
    x = sp.sympify(x)
    if x.is_Rational:
        return x == 0
    return sp.simplify(x) == 0


def clean(M: sp.Matrix) -> sp.Matrix:
    """Rút gọn phần tử khi ma trận có căn thức/biểu thức ký hiệu."""
    if all(e.is_Rational for e in M):
        return M
    return M.applyfunc(sp.simplify)


def tex(x) -> str:
    return sp.latex(x)


def paren(x) -> str:
    """LaTeX của x, bọc ngoặc nếu âm hoặc là tổng (dùng khi thế số vào công thức)."""
    x = sp.sympify(x)
    s = tex(x)
    if x.is_Add or x.could_extract_minus_sign():
        return f"({s})"
    return s


def mat_tex(M: sp.Matrix, aug: int = 0) -> str:
    rows, cols = M.shape
    spec = "c" * (cols - aug) + ("|" + "c" * aug if aug else "")
    body = r" \\ ".join(" & ".join(tex(M[i, j]) for j in range(cols)) for i in range(rows))
    return r"\left[\begin{array}{" + spec + "}" + body + r"\end{array}\right]"


def det_tex(M: sp.Matrix) -> str:
    body = r" \\ ".join(" & ".join(tex(M[i, j]) for j in range(M.cols)) for i in range(M.rows))
    return r"\begin{vmatrix}" + body + r"\end{vmatrix}"


def col_tex(vec) -> str:
    return mat_tex(sp.Matrix(list(vec)))


def mat_tex_str(rows) -> str:
    """Ma trận LaTeX từ lưới chuỗi LaTeX (mỗi ô là một biểu thức đã viết sẵn)."""
    cols = len(rows[0])
    body = r" \\ ".join(" & ".join(r) for r in rows)
    return r"\left[\begin{array}{" + "c" * cols + "}" + body + r"\end{array}\right]"
