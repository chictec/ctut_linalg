"""Giải hệ phương trình tuyến tính Ax = b: Gauss–Jordan (tổng quát) và Cramer.

Các định thức Δ, Δ_j của phương pháp Cramer do `compute_det` tự tính từng bước; thư viện chỉ dùng trong `_verify*`.
"""
from __future__ import annotations

from typing import List, Optional

import numpy as np
import sympy as sp

from .core import InputError, Solution, col_tex, is_zero, mat_tex, tex
from .determinant import _verify_subdets, compute_det
from .rowops import reduce_matrix

METHODS = ("gauss", "cramer")


def system_tex(A: sp.Matrix, b: sp.Matrix, X: List[sp.Symbol]) -> str:
    lines = []
    for i in range(A.rows):
        lhs = sum((A[i, j] * X[j] for j in range(A.cols)), sp.Integer(0))
        lines.append(f"{tex(lhs)} &= {tex(b[i])}")
    return r"\left\{\begin{aligned}" + r" \\ ".join(lines) + r"\end{aligned}\right."


def _cramer(sol: Solution, A: sp.Matrix, b: sp.Matrix, X: List[sp.Symbol]) -> Optional[sp.Matrix]:
    """Trả về vector nghiệm, hoặc None nếu Δ = 0 (khi đó không dùng được Cramer)."""
    n = A.rows
    sol.add(
        "Phương pháp Cramer",
        "Hệ có số phương trình bằng số ẩn. Nếu $\\Delta=\\det A\\neq 0$ thì hệ có nghiệm duy nhất $x_j=\\Delta_j/\\Delta$, "
        "với $\\Delta_j$ là định thức nhận được từ $A$ bằng cách thay cột $j$ bởi cột hệ số tự do $b$. Trước hết tính $\\Delta$.",
        r"\Delta=\det A,\qquad \Delta_j=\det A_j",
    )
    d = compute_det(sol, A, r"\Delta")
    if d == 0:
        sol.add("$\\Delta=0$: không dùng được Cramer",
                "Vì $\\Delta=0$ nên công thức Cramer không áp dụng được; chuyển sang phương pháp Gauss–Jordan.", r"\Delta=0")
        return None
    xs = []
    for j in range(n):
        Aj = A.copy()
        Aj[:, j] = b
        dj = compute_det(sol, Aj, rf"\Delta_{{{j + 1}}}")
        xj = dj / d
        xs.append(xj)
        sol.add(f"Tính ${tex(X[j])}$",
                f"Thay cột {j + 1} của $A$ bằng $b$ để được $A_{{{j + 1}}}$ và tính $\\Delta_{{{j + 1}}}$ như trên, rồi lấy tỉ số với $\\Delta$.",
                rf"{tex(X[j])}=\frac{{\Delta_{{{j + 1}}}}}{{\Delta}}=\frac{{{tex(dj)}}}{{{tex(d)}}}={tex(xj)}")
    return sp.Matrix(xs)


def solve_system(A: sp.Matrix, b: sp.Matrix, method: str = "gauss", names: Optional[List[str]] = None) -> Solution:
    m, n = A.shape
    if b.rows != m:
        raise InputError(f"Cột hệ số tự do có {b.rows} phần tử nhưng ma trận hệ số có {m} hàng.")
    if method not in METHODS:
        raise InputError("Phương pháp không hợp lệ.")
    names = names or [f"x{j + 1}" for j in range(n)]
    X = [sp.Symbol(s) for s in names]
    Ab = A.row_join(b)
    homogeneous = b.is_zero_matrix

    sol = Solution("system", problem_latex=system_tex(A, b, X))
    sol.add(
        "Đề bài",
        f"Giải hệ gồm {m} phương trình, {n} ẩn" + (" (hệ thuần nhất vì vế phải bằng 0)." if homogeneous else "."),
        system_tex(A, b, X),
    )
    sol.add(
        "Viết dưới dạng ma trận",
        "Ma trận hệ số $A$, cột hệ số tự do $b$ và ma trận mở rộng $\\overline{A}=[A\\,|\\,b]$.",
        r"A=" + mat_tex(A) + r",\quad b=" + mat_tex(b),
        r"\overline{A}=" + mat_tex(Ab, aug=1),
    )

    if method == "cramer":
        if m == n:
            unique_vec = _cramer(sol, A, b, X)
            if unique_vec is not None:
                sol.answer_latex = r",\;".join(rf"{tex(X[j])}={tex(unique_vec[j])}" for j in range(n))
                sol.answer_text = "Nghiệm duy nhất: " + ", ".join(f"{names[j]} = {unique_vec[j]}" for j in range(n))
                sol.add("Kết luận", "Hệ có nghiệm duy nhất:", sol.answer_latex)
                _verify_unique(sol, A, b, unique_vec, X)
                return sol
        sol.warnings.append("Phương pháp Cramer không áp dụng được (hệ không vuông hoặc $\\det A=0$); chuyển sang Gauss–Jordan.")

    R, piv = reduce_matrix(sol, Ab, aug=1, reduced=True)
    rA = len(piv)
    inconsistent = any(
        all(is_zero(R[i, j]) for j in range(n)) and not is_zero(R[i, n]) for i in range(m)
    )
    rAb = rA + (1 if inconsistent else 0)
    sol.add(
        "So sánh hạng (định lý Kronecker–Capelli)",
        f"Từ dạng bậc thang rút gọn: $\\operatorname{{rank}}A={rA}$, $\\operatorname{{rank}}\\overline{{A}}={rAb}$, số ẩn $n={n}$. "
        "Hệ có nghiệm khi và chỉ khi $\\operatorname{rank}A=\\operatorname{rank}\\overline{A}$; "
        "khi đó nghiệm duy nhất nếu hạng bằng $n$, vô số nghiệm (phụ thuộc $n-r$ tham số) nếu hạng nhỏ hơn $n$.",
        rf"\operatorname{{rank}}A={rA},\quad \operatorname{{rank}}\overline{{A}}={rAb},\quad n={n}",
    )

    if inconsistent:
        bad = next(i for i in range(m) if all(is_zero(R[i, j]) for j in range(n)) and not is_zero(R[i, n]))
        sol.add("Kết luận: hệ vô nghiệm",
                f"Hàng {bad + 1} của ma trận có dạng $0=\\,{tex(R[bad, n])}\\neq 0$, mâu thuẫn; vì $\\operatorname{{rank}}A<\\operatorname{{rank}}\\overline{{A}}$.")
        sol.answer_latex = r"\text{Hệ vô nghiệm}"
        sol.answer_text = "Hệ vô nghiệm"
        _verify_inconsistent(sol, A, Ab, b, X)
        return sol

    free = [c for c in range(n) if c not in piv]
    if not free:
        unique_vec = sp.Matrix([R[k, n] for k in range(n)])
        sol.add("Kết luận: nghiệm duy nhất", "Mọi ẩn đều là ẩn cơ sở (hạng bằng số ẩn), đọc nghiệm từ cột cuối.",
                r",\;".join(rf"{tex(X[j])}={tex(unique_vec[j])}" for j in range(n)))
        sol.answer_latex = r",\;".join(rf"{tex(X[j])}={tex(unique_vec[j])}" for j in range(n))
        sol.answer_text = "Nghiệm duy nhất: " + ", ".join(f"{names[j]} = {unique_vec[j]}" for j in range(n))
        if homogeneous:
            sol.add("Nhận xét", "Hệ thuần nhất chỉ có nghiệm tầm thường $x=0$.")
        _verify_unique(sol, A, b, unique_vec, X)
        return sol

    # vô số nghiệm
    params = [sp.Symbol(f"t_{k + 1}") for k in range(len(free))]
    xs: List[sp.Expr] = [None] * n  # type: ignore
    for f, t in zip(free, params):
        xs[f] = t
    for k, pc in enumerate(piv):
        xs[pc] = R[k, n] - sum((R[k, f] * t for f, t in zip(free, params)), sp.Integer(0))
    xs = [sp.expand(x) for x in xs]
    pivot_names = ", ".join(f"${tex(X[pc])}$" for pc in piv)
    free_names = ", ".join(f"${tex(X[f])}$" for f in free)
    sol.add(
        "Xác định ẩn cơ sở và ẩn tự do",
        f"Ẩn cơ sở (ứng với cột pivot): {pivot_names}. Ẩn tự do (cột không có pivot): {free_names}. "
        f"Đặt mỗi ẩn tự do bằng một tham số tùy ý $t_k\\in\\mathbb{{R}}$ rồi biểu diễn các ẩn cơ sở theo tham số.",
        r",\;".join(rf"{tex(X[f])}={tex(t)}" for f, t in zip(free, params)),
    )
    sol.add(
        "Nghiệm tổng quát",
        "Đọc từ dạng bậc thang rút gọn: mỗi ẩn cơ sở bằng hệ số tự do trừ đi tổng các (hệ số × tham số).",
        r"\left\{\begin{aligned}" + r" \\ ".join(f"{tex(X[j])} &= {tex(xs[j])}" for j in range(n)) + r"\end{aligned}\right.",
    )
    x0 = sp.Matrix([x.subs({t: 0 for t in params}) for x in xs])
    dirs = [sp.Matrix([sp.diff(x, t) for x in xs]) for t in params]
    vec_form = col_tex(X) + "=" + col_tex(x0) + "".join(rf"+{tex(t)}" + col_tex(v) for t, v in zip(params, dirs))
    sol.add(
        "Biểu diễn dạng vector",
        f"Nghiệm tổng quát = một nghiệm riêng + tổ hợp tuyến tính của {len(params)} vector chỉ phương; tập nghiệm phụ thuộc "
        f"$n-r={n - rA}$ tham số.",
        vec_form,
    )
    sol.answer_latex = vec_form
    sol.answer_text = "Hệ có vô số nghiệm: " + ", ".join(f"{names[j]} = {xs[j]}" for j in range(n))
    if homogeneous:
        sol.add("Nhận xét", "Hệ thuần nhất có $\\operatorname{rank}A<n$ nên có nghiệm không tầm thường; "
                "tập nghiệm là không gian con của $\\mathbb{R}^n$ có số chiều $n-r$.")
    _verify_infinite(sol, A, b, Ab, sp.Matrix(xs), params)
    return sol


def _verify_inconsistent(sol: Solution, A, Ab, b, X) -> None:
    sol.check("rank A < rank [A|b] (SymPy)", A.rank() < Ab.rank(), f"{A.rank()} < {Ab.rank()}")
    sol.check("linsolve trả về tập rỗng (SymPy)", sp.linsolve((A, b), *X) == sp.EmptySet)


def _verify_infinite(sol: Solution, A, b, Ab, gen, params) -> None:
    n = A.cols
    sol.check("Thế nghiệm tổng quát vào hệ: A·x − b = 0", (A * gen - b).applyfunc(sp.expand).is_zero_matrix)
    sol.check("Số tham số = n − rank(A) (SymPy)", len(params) == n - A.rank(), f"{len(params)} = {n} − {A.rank()}")
    sol.check("rank A = rank [A|b] (SymPy)", A.rank() == Ab.rank())


def _verify_unique(sol: Solution, A: sp.Matrix, b: sp.Matrix, x: sp.Matrix, X: List[sp.Symbol]) -> None:
    sol.check("Thế nghiệm vào hệ: A·x = b", (A * x - b).is_zero_matrix)
    ref = sp.linsolve((A, b), *X)
    sol.check("Đối chiếu với SymPy (linsolve)", ref == sp.FiniteSet(tuple(x)))
    if A.rows >= A.cols:
        num, *_ = np.linalg.lstsq(np.array(A.tolist(), dtype=float), np.array(b.tolist(), dtype=float).ravel(), rcond=None)
        sol.check("Đối chiếu với NumPy (lstsq)", np.allclose(num, np.array(list(x), dtype=float), atol=1e-7))
    _verify_subdets(sol)
