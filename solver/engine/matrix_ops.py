"""Ma trận nghịch đảo (Gauss–Jordan trên [A|I]) và hạng của ma trận.

Điều kiện khả nghịch: cấp ≤ 3 tính det A từng bước (compute_det); cấp ≥ 4 dùng tiêu chuẩn tương đương
"đưa được [A|I] về [I|B]" nên không cần tính det A. Thư mục thư viện chỉ dùng trong `_verify*`.
"""
from __future__ import annotations

import numpy as np
import sympy as sp

from .core import InputError, Solution, mat_tex, tex
from .determinant import _verify_subdets, compute_det
from .rowops import reduce_matrix


def _conclude_singular(sol: Solution, A: sp.Matrix, why: str) -> Solution:
    sol.add("Kết luận", why)
    sol.answer_latex = r"\text{Ma trận } A \text{ không khả nghịch}"
    sol.answer_text = "A không khả nghịch"
    _verify_singular(sol, A)
    return sol


def solve_inverse(A: sp.Matrix) -> Solution:
    if A.rows != A.cols:
        raise InputError(f"Chỉ ma trận vuông mới có nghịch đảo; ma trận đã nhập có kích thước {A.rows}×{A.cols}.")
    n = A.rows
    sol = Solution("inverse", problem_latex=r"A^{-1},\quad A=" + mat_tex(A))
    sol.add("Đề bài", f"Tìm ma trận nghịch đảo của ma trận vuông cấp {n}.", r"A=" + mat_tex(A))

    if n <= 3:
        sol.add("Kiểm tra điều kiện khả nghịch",
                "Ma trận vuông $A$ khả nghịch khi và chỉ khi $\\det A\\neq 0$. Tính $\\det A$:")
        d = compute_det(sol, A, r"\det A")
        if d == 0:
            sol.answer_text = ""
            return _conclude_singular(sol, A, "Vì $\\det A=0$ nên $A$ không khả nghịch.")
        sol.add("Kết luận về điều kiện", "Vì $\\det A\\neq 0$ nên $A$ khả nghịch; tìm $A^{-1}$ bằng biến đổi sơ cấp.",
                rf"\det A={tex(d)}\neq 0")
    else:
        sol.add("Cách kiểm tra điều kiện khả nghịch",
                f"Với cấp {n} ≥ 4, tính $\\det A$ tốn nhiều bước; dùng tiêu chuẩn tương đương: $A$ khả nghịch khi và chỉ khi "
                "các phép biến đổi sơ cấp đưa được $[A\\,|\\,I]$ về dạng $[I\\,|\\,B]$ (khi đó $B=A^{-1}$). "
                "Nếu nửa trái không đưa được về $I$ (thiếu pivot) thì $A$ không khả nghịch.")

    M = A.row_join(sp.eye(n))
    sol.add(
        "Lập ma trận mở rộng $[A\\,|\\,I]$",
        "Ghép ma trận đơn vị $I$ bên phải $A$. Dùng các phép biến đổi sơ cấp theo hàng đưa nửa trái về $I$; "
        "khi đó nửa phải chính là $A^{-1}$.",
        r"[A\,|\,I]=" + mat_tex(M, aug=n),
    )
    R, piv = reduce_matrix(sol, M, aug=n, reduced=True)
    if len(piv) < n:
        return _conclude_singular(
            sol, A, f"Nửa trái chỉ có {len(piv)} pivot (< {n}) nên không đưa được về $I$: $\\operatorname{{rank}}A={len(piv)}<{n}$, "
                    "do đó $A$ không khả nghịch.")
    inv = R[:, n:]
    sol.add(
        "Đọc kết quả",
        "Nửa trái đã trở thành ma trận đơn vị $I$, nửa phải là ma trận nghịch đảo.",
        r"[I\,|\,A^{-1}]=" + mat_tex(R, aug=n),
        r"A^{-1}=" + mat_tex(inv),
    )
    sol.answer_latex = r"A^{-1}=" + mat_tex(inv)
    sol.answer_text = f"A^-1 = {inv.tolist()}"
    _verify_inverse(sol, A, inv)
    return sol


def _verify_singular(sol: Solution, A: sp.Matrix) -> None:
    n = A.rows
    sol.check("rank(A) < n (SymPy)", A.rank() < n, f"rank = {A.rank()}")
    sol.check("det(A) = 0 (NumPy)", abs(np.linalg.det(np.array(A.tolist(), dtype=float))) < 1e-9)
    _verify_subdets(sol)


def _verify_inverse(sol: Solution, A: sp.Matrix, inv: sp.Matrix) -> None:
    n = A.rows
    sol.check("A·A⁻¹ = I", (A * inv - sp.eye(n)).is_zero_matrix)
    sol.check("A⁻¹·A = I", (inv * A - sp.eye(n)).is_zero_matrix)
    sol.check("Đối chiếu với SymPy (A.inv())", (inv - A.inv()).is_zero_matrix)
    num = np.linalg.inv(np.array(A.tolist(), dtype=float))
    sol.check("Đối chiếu với NumPy (np.linalg.inv)", np.allclose(num, np.array(inv.tolist(), dtype=float), atol=1e-7))
    _verify_subdets(sol)


def solve_rank(A: sp.Matrix) -> Solution:
    sol = Solution("rank", problem_latex=r"\operatorname{rank}A,\quad A=" + mat_tex(A))
    sol.add(
        "Đề bài",
        f"Tìm hạng của ma trận kích thước {A.rows}×{A.cols}. Hạng bằng số hàng khác 0 của dạng bậc thang.",
        r"A=" + mat_tex(A),
    )
    R, piv = reduce_matrix(sol, A, aug=0, reduced=False, normalize=False)
    r = len(piv)
    sol.add(
        "Đếm số hàng khác 0",
        f"Dạng bậc thang có {r} hàng khác 0 (pivot ở các cột {', '.join(str(c + 1) for c in piv) or '—'}).",
        r"\operatorname{rank}A=" + str(r),
    )
    sol.answer_latex = rf"\operatorname{{rank}}A={r}"
    sol.answer_text = f"rank A = {r}"
    _verify_rank(sol, A, r)
    return sol


def _verify_rank(sol: Solution, A: sp.Matrix, r: int) -> None:
    ref = A.rank()
    sol.check("Đối chiếu với SymPy (A.rank())", r == ref, f"SymPy: {ref}")
    sol.check("Đối chiếu với NumPy (matrix_rank)", r == int(np.linalg.matrix_rank(np.array(A.tolist(), dtype=float))))
    sol.check("rank(A) = rank(Aᵀ)", r == A.T.rank())
