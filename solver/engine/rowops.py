"""Biến đổi sơ cấp theo hàng có ghi lại từng bước (Gauss / Gauss–Jordan)."""
from __future__ import annotations

from typing import List, Tuple

import sympy as sp

from .core import Solution, clean, is_zero, mat_tex, tex


def _coef_prefix(s) -> str:
    s = sp.sympify(s)
    if s == 1:
        return ""
    if s == -1:
        return "-"
    t = tex(s)
    return f"({t})" if s.is_Add else t


def op_swap_tex(i: int, j: int) -> str:
    return rf"R_{{{i + 1}}} \leftrightarrow R_{{{j + 1}}}"


def op_scale_tex(i: int, s) -> str:
    return rf"R_{{{i + 1}}} \to {_coef_prefix(s)}R_{{{i + 1}}}"


def op_add_tex(i: int, j: int, f) -> str:
    """Hàng i ← hàng i − f·hàng j."""
    c = -sp.sympify(f)
    neg = c.could_extract_minus_sign()
    mag = -c if neg else c
    sign = "-" if neg else "+"
    coef = "" if mag == 1 else (f"({tex(mag)})" if mag.is_Add else tex(mag))
    return rf"R_{{{i + 1}}} \to R_{{{i + 1}}} {sign} {coef}R_{{{j + 1}}}"


def pick_pivot(M: sp.Matrix, candidates: List[int], c: int) -> int:
    """Ưu tiên phần tử ±1 để hạn chế phân số; nếu không có, lấy hàng đầu tiên."""
    for i in candidates:
        if M[i, c] in (1, -1):
            return i
    return candidates[0]


def reduce_matrix(
    sol: Solution,
    M: sp.Matrix,
    aug: int = 0,
    reduced: bool = True,
    normalize: bool = True,
) -> Tuple[sp.Matrix, List[int]]:
    """Đưa M về dạng bậc thang (reduced=False) hoặc bậc thang rút gọn (reduced=True).

    `aug` là số cột ở cuối thuộc phần mở rộng (không chọn pivot ở các cột này).
    Mỗi phép biến đổi được ghi thành một bước trong `sol`.
    Trả về (ma trận kết quả, danh sách chỉ số cột chứa pivot).
    """
    M = M.copy()
    rows, cols = M.shape
    ncoef = cols - aug
    r = 0
    pivots: List[int] = []
    for c in range(ncoef):
        if r >= rows:
            break
        cand = [i for i in range(r, rows) if not is_zero(M[i, c])]
        if not cand:
            sol.add(
                f"Cột {c + 1}: không có pivot",
                f"Các phần tử của cột {c + 1} từ hàng {r + 1} trở xuống đều bằng 0, "
                f"nên không chọn được pivot; chuyển sang cột kế tiếp "
                f"(với hệ phương trình, cột này ứng với một ẩn tự do).",
            )
            continue
        pick = pick_pivot(M, cand, c)
        if pick != r:
            M.row_swap(r, pick)
            sol.add(
                "Đổi chỗ hai hàng",
                f"Cần một pivot khác 0 ở vị trí $({r + 1},{c + 1})$. Đổi chỗ hàng {r + 1} và hàng {pick + 1} "
                f"để đưa phần tử khác 0 lên vị trí pivot (phép biến đổi sơ cấp loại 1).",
                op_swap_tex(r, pick),
                mat_tex(M, aug),
            )
        p = M[r, c]
        if normalize and p != 1:
            if p.is_Rational:
                s = 1 / p
                M[r, :] = M[r, :] * s
            else:
                s = sp.simplify(1 / p)
                M[r, :] = (M[r, :] * s).applyfunc(sp.simplify)
            sol.add(
                "Chuẩn hóa pivot về 1",
                f"Nhân hàng {r + 1} với ${tex(s)}$ (nghịch đảo của pivot ${tex(p)}$) để pivot bằng 1 "
                f"(phép biến đổi sơ cấp loại 2: nhân một hàng với số khác 0).",
                op_scale_tex(r, s),
                mat_tex(M, aug),
            )
        targets = range(rows) if reduced else range(r + 1, rows)
        ops: List[str] = []
        for i in targets:
            if i == r or is_zero(M[i, c]):
                continue
            f = M[i, c] / M[r, c]
            if not f.is_Rational:
                f = sp.simplify(f)
            M[i, :] = M[i, :] - f * M[r, :]
            ops.append(op_add_tex(i, r, f))
        M = clean(M)
        if ops:
            where = "mọi hàng còn lại" if reduced else "các hàng phía dưới"
            sol.add(
                "Khử các phần tử cùng cột với pivot",
                f"Dùng pivot $a_{{{r + 1}{c + 1}}}={tex(M[r, c])}$ để triệt tiêu các phần tử khác 0 trong cột {c + 1} "
                f"của {where} (phép biến đổi sơ cấp loại 3: cộng vào một hàng bội của hàng khác).",
                r",\; ".join(ops),
                mat_tex(M, aug),
            )
        pivots.append(c)
        r += 1
    return M, pivots
