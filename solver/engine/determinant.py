"""Tính định thức: công thức cấp 2, quy tắc Sarrus (cấp 3), khai triển Laplace, biến đổi sơ cấp.

Nguyên tắc: MỌI giá trị định thức được hiển thị (kể cả định thức con M_ij, Δ, Δ_j, det A, đa thức đặc trưng)
đều do mã của dự án tự tính và trình bày từng bước. Thư viện (SymPy/NumPy) chỉ được gọi trong các hàm `_verify*`
để đối chiếu kết quả.
"""
from __future__ import annotations

import numpy as np
import sympy as sp

from .core import InputError, Solution, clean, det_tex, is_zero, mat_tex, paren, tex
from .rowops import op_add_tex, op_swap_tex, pick_pivot

METHODS = ("auto", "cofactor", "elimination")


def _norm(v):
    v = sp.sympify(v)
    return v if v.is_Rational else sp.expand(v)


def _is_numeric(M: sp.Matrix) -> bool:
    return all(e.is_Rational for e in M)


def _prod_tex(factors) -> str:
    return r" \cdot ".join(paren(x) for x in factors)


def register_subdet(sol: Solution, M: sp.Matrix, value, name: str) -> None:
    """Ghi lại các định thức con tính từng bước để đối chiếu một lần ở cuối (xem _verify_subdets)."""
    sol.__dict__.setdefault("_subdets", []).append((M, value, name))


def _sarrus_parts(a: sp.Matrix):
    pos = [(a[0, 0], a[1, 1], a[2, 2]), (a[0, 1], a[1, 2], a[2, 0]), (a[0, 2], a[1, 0], a[2, 1])]
    neg = [(a[0, 2], a[1, 1], a[2, 0]), (a[0, 0], a[1, 2], a[2, 1]), (a[0, 1], a[1, 0], a[2, 2])]
    return pos, neg


def _sarrus_value(a: sp.Matrix):
    pos, neg = _sarrus_parts(a)
    return _norm(sum(sp.Mul(*t) for t in pos) - sum(sp.Mul(*t) for t in neg))


def _sarrus(sol: Solution, A: sp.Matrix):
    pos, neg = _sarrus_parts(A)
    sol.add(
        "Áp dụng quy tắc Sarrus (cấp 3)",
        "Với ma trận cấp 3: định thức bằng tổng ba tích theo đường chéo chính (và song song) "
        "trừ đi tổng ba tích theo đường chéo phụ (và song song).",
        r"\det A = a_{11}a_{22}a_{33}+a_{12}a_{23}a_{31}+a_{13}a_{21}a_{32}"
        r"-a_{13}a_{22}a_{31}-a_{11}a_{23}a_{32}-a_{12}a_{21}a_{33}",
    )
    expr = " + ".join(_prod_tex(t) for t in pos) + " - " + " - ".join(f"[{_prod_tex(t)}]" for t in neg)
    sol.add("Thay số vào công thức", "Thay các phần tử của $A$ vào từng tích.", r"\det A = " + expr)
    ps = [sp.Mul(*t) for t in pos]
    ns = [sp.Mul(*t) for t in neg]
    line = " + ".join(paren(x) for x in ps) + " - " + " - ".join(f"({tex(x)})" for x in ns)
    value = _norm(sum(ps) - sum(ns))
    sol.add("Tính từng tích rồi cộng trừ", "Tính giá trị các tích, sau đó thực hiện phép cộng, trừ.",
            r"\det A = " + line + " = " + tex(value))
    return value


def compute_det(sol: Solution, M: sp.Matrix, name: str):
    """Tính định thức của M (số hữu tỉ hoặc đa thức theo λ), ghi các bước vào `sol`, trả về giá trị.

    `name` là ký hiệu LaTeX của định thức (ví dụ r"\\Delta", "M_{11}", r"p(\\lambda)").
    Cấp 1–3: một bước gọn; cấp ≥ 4: biến đổi sơ cấp (số) hoặc khai triển Laplace (đa thức).
    """
    n = M.rows
    if n == 1:
        value = M[0, 0]
        sol.add(f"Tính ${name}$", "Định thức cấp 1 bằng chính phần tử duy nhất.", rf"{name}={tex(value)}")
    elif n == 2:
        a, b, c, d = M[0, 0], M[0, 1], M[1, 0], M[1, 1]
        value = _norm(a * d - b * c)
        sol.add(f"Tính ${name}$",
                "Định thức cấp 2 bằng tích hai phần tử đường chéo chính trừ tích hai phần tử đường chéo phụ.",
                rf"{name}={det_tex(M)}={paren(a)}\cdot{paren(d)}-{paren(b)}\cdot{paren(c)}={tex(value)}")
    elif n == 3:
        pos, neg = _sarrus_parts(M)
        expansion = " + ".join(_prod_tex(t) for t in pos) + " - " + " - ".join(f"[{_prod_tex(t)}]" for t in neg)
        value = _sarrus_value(M)
        sol.add(f"Tính ${name}$",
                "Quy tắc Sarrus (cấp 3): tổng ba tích theo đường chéo chính trừ tổng ba tích theo đường chéo phụ.",
                rf"{name}={det_tex(M)}", rf"{name}={expansion}={tex(value)}")
    elif _is_numeric(M):
        value = _eliminate(sol, M, tag=name)
    else:
        value = _cofactor(sol, M, name)
    register_subdet(sol, M, value, name)
    return value


def _best_line(A: sp.Matrix):
    """Chọn hàng/cột có nhiều số 0 nhất để khai triển (giảm khối lượng tính)."""
    best = ("row", 0, -1)
    for i in range(A.rows):
        z = sum(1 for j in range(A.cols) if A[i, j] == 0)
        if z > best[2]:
            best = ("row", i, z)
    for j in range(A.cols):
        z = sum(1 for i in range(A.rows) if A[i, j] == 0)
        if z > best[2]:
            best = ("col", j, z)
    return best[0], best[1]


def _cofactor(sol: Solution, A: sp.Matrix, name: str = r"\det A"):
    n = A.rows
    kind, idx = _best_line(A)
    line = "hàng" if kind == "row" else "cột"
    sol.add(
        f"Chọn {line} để khai triển" + ("" if name == r"\det A" else f" (${name}$)"),
        f"Chọn khai triển theo {line} {idx + 1} vì {line} này có nhiều số 0 nhất, "
        f"các số hạng chứa phần tử 0 sẽ triệt tiêu. Công thức khai triển Laplace:",
        (r"\det A=\sum_{j=1}^{n}(-1)^{i+j}a_{ij}M_{ij}" if kind == "row"
         else r"\det A=\sum_{i=1}^{n}(-1)^{i+j}a_{ij}M_{ij}")
        + r",\quad M_{ij}=\det(\text{ma trận con bỏ hàng } i,\ \text{cột } j)",
    )
    terms, total = [], sp.Integer(0)
    for k in range(n):
        i, j = (idx, k) if kind == "row" else (k, idx)
        a = A[i, j]
        if a == 0:
            continue
        minor = A.minor_submatrix(i, j)
        mname = f"M_{{{i + 1}{j + 1}}}"
        m = compute_det(sol, minor, mname)  # định thức con: tính từng bước, không gọi hàm thư viện
        sgn = (-1) ** (i + j)
        value = _norm(sgn * a * m)
        total += value
        sol.add(
            f"Số hạng ứng với $a_{{{i + 1}{j + 1}}}={tex(a)}$",
            f"Dấu đại số $(-1)^{{{i + 1}+{j + 1}}}={'+' if sgn == 1 else '-'}1$; nhân với phần tử $a_{{{i + 1}{j + 1}}}$ "
            f"và định thức con ${mname}$ vừa tính.",
            rf"(-1)^{{{i + 1}+{j + 1}}}\,a_{{{i + 1}{j + 1}}}\,{mname}={'+' if sgn == 1 else '-'}1\cdot{paren(a)}\cdot{paren(m)}={tex(value)}",
        )
        terms.append(tex(value))
    total = _norm(total)
    if not terms:
        sol.add("Mọi số hạng đều bằng 0", f"{line.capitalize()} {idx + 1} toàn số 0 nên ${name}=0$.")
    else:
        sol.add("Cộng các số hạng", "Cộng các số hạng khác 0 vừa tính được.",
                rf"{name}=" + " + ".join(f"({t})" for t in terms) + "=" + tex(total))
    return total


def _eliminate(sol: Solution, A: sp.Matrix, tag: str = ""):
    """Đưa về dạng tam giác trên chỉ bằng phép đổi chỗ hàng và cộng bội của hàng (không nhân hàng).
    `tag` khác rỗng: đang tính một định thức phụ (Δ, M_ij…), tiêu đề các bước mang ký hiệu đó."""
    M = A.copy()
    n = M.rows
    swaps = 0
    pre = f"${tag}$: " if tag else ""
    lab = tag or r"\det A"
    if tag:
        sol.add(f"{pre}Ma trận cần biến đổi",
                f"Ma trận cấp {n} ≥ 4 nên tính ${tag}$ bằng biến đổi sơ cấp đưa về dạng tam giác trên "
                "(đổi chỗ hai hàng làm định thức đổi dấu; cộng vào một hàng một bội của hàng khác không đổi định thức).",
                mat_tex(M))
    else:
        sol.add(
            "Nguyên tắc",
            "Đổi chỗ hai hàng làm định thức **đổi dấu**; cộng vào một hàng một bội của hàng khác "
            "**không làm thay đổi** định thức. Đưa $A$ về dạng tam giác trên, khi đó định thức bằng tích các phần tử trên đường chéo "
            "(nhân với $(-1)^{k}$, $k$ là số lần đổi chỗ hai hàng).",
        )
    for c in range(n):
        cand = [i for i in range(c, n) if not is_zero(M[i, c])]
        if not cand:
            sol.add(f"{pre}Cột {c + 1} không có pivot",
                    f"Các phần tử cột {c + 1} từ hàng {c + 1} trở xuống đều bằng 0, nên ma trận tam giác trên có phần tử "
                    f"đường chéo bằng 0 ⇒ ${lab}=0$.", mat_tex(M))
            return sp.Integer(0)
        pick = pick_pivot(M, cand, c)
        if pick != c:
            M.row_swap(c, pick)
            swaps += 1
            sol.add(f"{pre}Đổi chỗ hai hàng (định thức đổi dấu)",
                    f"Đổi chỗ hàng {c + 1} và hàng {pick + 1}; định thức đổi dấu. Số lần đổi chỗ đến nay: {swaps}.",
                    op_swap_tex(c, pick), mat_tex(M))
        ops = []
        for i in range(c + 1, n):
            if is_zero(M[i, c]):
                continue
            f = M[i, c] / M[c, c]
            if not f.is_Rational:
                f = sp.simplify(f)
            M[i, :] = M[i, :] - f * M[c, :]
            ops.append(op_add_tex(i, c, f))
        M = clean(M)
        if ops:
            sol.add(f"{pre}Khử các phần tử phía dưới pivot (định thức không đổi)",
                    f"Dùng phần tử $a_{{{c + 1}{c + 1}}}={tex(M[c, c])}$ làm pivot, triệt tiêu các phần tử khác 0 bên dưới trong cột {c + 1}.",
                    r",\; ".join(ops), mat_tex(M))
    diag = [M[i, i] for i in range(n)]
    value = (-1) ** swaps * sp.Mul(*diag)
    sol.add(f"{pre}Tính định thức từ dạng tam giác",
            "Định thức của ma trận tam giác bằng tích các phần tử trên đường chéo chính, nhân với dấu $(-1)^k$.",
            rf"{lab}=(-1)^{{{swaps}}}\cdot " + r" \cdot ".join(paren(d) for d in diag) + "=" + tex(value))
    return value


def _verify_subdets(sol: Solution) -> None:
    """Đối chiếu các định thức phụ (M_ij, Δ, Δ_j, det A, p(λ)) đã tính từng bước với SymPy."""
    items = sol.__dict__.get("_subdets", [])
    if not items:
        return
    ok = all(sp.expand(v - M.det()) == 0 for M, v, _ in items)
    sol.check(f"Các định thức phụ tính từng bước ({len(items)}) khớp SymPy", ok)


def _verify_determinant(sol: Solution, A: sp.Matrix, value) -> None:
    ref = A.det()
    sol.check("Đối chiếu với SymPy (A.det())", sp.simplify(value - ref) == 0, f"SymPy: {ref}")
    if all(e.is_Rational for e in A):
        num = float(np.linalg.det(np.array(A.tolist(), dtype=float)))
        tol = 1e-6 * max(1.0, abs(float(ref)))
        sol.check("Đối chiếu với NumPy (np.linalg.det)", abs(num - float(value)) <= tol, f"NumPy: {num:.6g}")
    sol.check("Tính chất det(Aᵀ) = det(A)", sp.simplify(A.T.det() - value) == 0)
    _verify_subdets(sol)


def solve_determinant(A: sp.Matrix, method: str = "auto") -> Solution:
    if A.rows != A.cols:
        raise InputError(f"Định thức chỉ xác định cho ma trận vuông; ma trận đã nhập có kích thước {A.rows}×{A.cols}.")
    if method not in METHODS:
        raise InputError("Phương pháp không hợp lệ.")
    n = A.rows
    sol = Solution("determinant", problem_latex=r"\det A,\quad A=" + mat_tex(A))
    sol.add("Đề bài", f"Tính định thức của ma trận vuông cấp {n}.", r"A=" + mat_tex(A))

    if n == 1:
        value = A[0, 0]
        sol.add("Cấp 1", "Định thức cấp 1 bằng chính phần tử duy nhất.", rf"\det A={tex(value)}")
    elif method == "cofactor":
        value = _cofactor(sol, A)
    elif method == "elimination":
        value = _eliminate(sol, A)
    elif n == 2:
        a, b, c, d = A[0, 0], A[0, 1], A[1, 0], A[1, 1]
        sol.add("Công thức cấp 2", "Định thức cấp 2 bằng tích hai phần tử đường chéo chính trừ tích hai phần tử đường chéo phụ.",
                r"\det A=a_{11}a_{22}-a_{12}a_{21}")
        value = a * d - b * c
        sol.add("Thay số", "", rf"\det A={paren(a)}\cdot{paren(d)}-{paren(b)}\cdot{paren(c)}={tex(value)}")
    elif n == 3:
        value = _sarrus(sol, A)
    else:
        sol.add("Chọn phương pháp", f"Với cấp {n} ≥ 4, dùng biến đổi sơ cấp đưa về dạng tam giác (hiệu quả hơn khai triển).")
        value = _eliminate(sol, A)

    value = sp.simplify(value)
    sol.answer_latex = rf"\det A={tex(value)}"
    sol.answer_text = f"det A = {value}"
    if value == 0:
        sol.add("Nhận xét", "Vì $\\det A=0$ nên $A$ **không khả nghịch** (ma trận suy biến), các hàng phụ thuộc tuyến tính.")
    else:
        sol.add("Nhận xét", "Vì $\\det A\\neq 0$ nên $A$ **khả nghịch**, các hàng (cột) độc lập tuyến tính.")
    _verify_determinant(sol, A, value)
    return sol
