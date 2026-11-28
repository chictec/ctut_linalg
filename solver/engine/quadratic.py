"""Dạng toàn phương q(x) = xᵀAx: đưa về dạng chính tắc (Lagrange, biến đổi đồng thời theo hàng và cột), chỉ số quán tính,
phân loại dấu và đối chiếu bằng tiêu chuẩn Sylvester.

Thuật toán: giữ M = PᵀAP (ban đầu M = A, P = I). Mỗi phép biến đổi sơ cấp được thực hiện LIỀN TIẾP trên hàng rồi trên cột
của M (cùng phép) và trên cột của P, đến khi M chéo. Mọi bước tự lập trình; thư viện chỉ dùng trong `_verify*`.
"""
from __future__ import annotations

from typing import List

import numpy as np
import sympy as sp

from .core import InputError, Solution, mat_tex, tex
from .determinant import _verify_subdets, compute_det
from .rowops import op_add_tex, op_swap_tex

MAX_N = 5


def _q_expr(A: sp.Matrix, X: List[sp.Symbol]) -> sp.Expr:
    n = A.rows
    return sp.expand(sum(A[i, j] * X[i] * X[j] for i in range(n) for j in range(n)))


def _classify(d: List[sp.Rational]) -> tuple:
    p = sum(1 for x in d if x > 0)
    q = sum(1 for x in d if x < 0)
    z = len(d) - p - q
    if z == 0 and q == 0:
        kind = "xác định dương"
    elif z == 0 and p == 0:
        kind = "xác định âm"
    elif q == 0:
        kind = "nửa xác định dương (không xác định)"
    elif p == 0:
        kind = "nửa xác định âm (không xác định)"
    else:
        kind = "không xác định dấu"
    return p, q, z, kind


def solve_quadratic_form(A: sp.Matrix, names: List[str]) -> Solution:
    n = A.rows
    if A.rows != A.cols or A != A.T:
        raise InputError("Ma trận của dạng toàn phương phải là ma trận vuông đối xứng.")
    if n > MAX_N:
        raise InputError(f"Chỉ hỗ trợ dạng toàn phương tối đa {MAX_N} biến.")
    X = [sp.Symbol(s) for s in names]
    q = _q_expr(A, X)
    sol = Solution("quadratic", problem_latex=r"q(" + ",".join(names) + r")=" + tex(q))
    sol.add("Đề bài", "Đưa dạng toàn phương về dạng chính tắc, xác định hạng, chỉ số quán tính và dấu của nó.",
            r"q(" + ",".join(names) + r")=" + tex(q))
    sol.add("Ma trận của dạng toàn phương",
            "Viết $q(x)=x^{T}Ax$ với $A$ đối xứng: phần tử đường chéo $a_{ii}$ là hệ số của $x_i^2$, còn $a_{ij}=a_{ji}$ bằng một nửa hệ số của $x_ix_j$.",
            r"A=" + mat_tex(A))
    sol.add("Phương pháp Lagrange (biến đổi đồng thời hàng và cột)",
            "Tìm ma trận khả nghịch $P$ sao cho $P^{T}AP=D$ chéo. Lập $M=A$, $P=I$; mỗi phép biến đổi sơ cấp được thực hiện trên các **hàng** "
            "của $M$ rồi **cùng phép đó trên các cột** của $M$ (và trên các cột của $P$). Giữ nguyên $M=P^{T}AP$ ở mọi bước.",
            r"M=A=" + mat_tex(A) + r",\qquad P=I")
    M, P = A.copy(), sp.eye(n)

    def sym_add(i, k, f):  # hàng i ← hàng i − f·hàng k, và cùng phép trên cột
        M[i, :] = M[i, :] - f * M[k, :]
        M[:, i] = M[:, i] - f * M[:, k]
        P[:, i] = P[:, i] - f * P[:, k]

    for k in range(n):
        if M[k, k] == 0:
            cand = [i for i in range(k + 1, n) if M[i, i] != 0]
            if cand:
                i = cand[0]
                M.row_swap(k, i)
                M.col_swap(k, i)
                P.col_swap(k, i)
                sol.add(f"Đổi chỗ để có pivot ở vị trí $({k + 1},{k + 1})$",
                        f"$m_{{{k + 1}{k + 1}}}=0$ nên đổi chỗ hàng {k + 1} với hàng {i + 1} và cũng đổi chỗ cột {k + 1} với cột {i + 1} "
                        f"(phần tử đường chéo $m_{{{i + 1}{i + 1}}}\\neq 0$ được đưa lên vị trí pivot).",
                        op_swap_tex(k, i), mat_tex(M))
            else:
                cand = [i for i in range(k + 1, n) if M[k, i] != 0]
                if not cand:
                    continue  # hàng/cột k đã bằng 0: hệ số chính tắc d_k = 0
                i = cand[0]
                sym_add(k, i, sp.Integer(-1))
                sol.add(f"Tạo pivot khác 0 ở vị trí $({k + 1},{k + 1})$",
                        f"$m_{{{k + 1}{k + 1}}}=0$ và mọi phần tử đường chéo phía dưới đều bằng 0, nhưng $m_{{{k + 1}{i + 1}}}\\neq 0$. "
                        f"Cộng hàng {i + 1} vào hàng {k + 1} và cộng cột {i + 1} vào cột {k + 1}: phần tử mới $m_{{{k + 1}{k + 1}}}=2m_{{{k + 1}{i + 1}}}\\neq 0$.",
                        op_add_tex(k, i, sp.Integer(-1)), mat_tex(M))
        ops = []
        for i in range(k + 1, n):
            if M[i, k] != 0:
                f = M[i, k] / M[k, k]
                sym_add(i, k, f)
                ops.append(op_add_tex(i, k, f))
        if ops:
            sol.add(f"Khử các phần tử cùng hàng/cột với pivot $m_{{{k + 1}{k + 1}}}={tex(M[k, k])}$",
                    f"Triệt tiêu các phần tử khác 0 phía dưới pivot ở cột {k + 1} bằng các phép biến đổi hàng sau, "
                    "đồng thời thực hiện cùng các phép đó trên cột (nên phần tử cùng hàng bên phải cũng triệt tiêu và $M$ vẫn đối xứng).",
                    r",\; ".join(ops), mat_tex(M))
    D = M
    d = [D[i, i] for i in range(n)]
    Y = [sp.Symbol(f"y_{i + 1}") for i in range(n)]
    canon = sum(d[i] * Y[i] ** 2 for i in range(n))
    sol.add("Ma trận chéo và phép đổi biến",
            "Sau các phép biến đổi, $M=D$ là ma trận chéo và $P^{T}AP=D$. Đổi biến $x=Py$ đưa $q$ về dạng chính tắc:",
            r"P=" + mat_tex(P), r"P^{T}AP=D=" + mat_tex(D), r"x=Py")
    p_, q_, z_, kind = _classify(d)
    sol.add("Dạng chính tắc", "Theo ma trận chéo $D$, với $y=P^{-1}x$:",
            r"q=" + (tex(canon) if canon != 0 else "0"))
    sol.add("Hạng, chỉ số quán tính và phân loại",
            f"Hạng của $q$ bằng số hệ số chính tắc khác 0: $r={p_ + q_}$. Chỉ số dương quán tính $p={p_}$ (số hệ số dương), chỉ số âm $q={q_}$ (số hệ số âm), "
            f"số hệ số bằng 0 là {z_}. Theo luật quán tính Sylvester các số $p,q$ không phụ thuộc cách đưa về dạng chính tắc. "
            f"Vậy dạng toàn phương **{kind}**. Dạng chuẩn tắc (đổi $z_i=\\sqrt{{|d_i|}}\\,y_i$): $q=z_1^2+\\dots+z_{{{p_}}}^2"
            + (f"-z_{{{p_ + 1}}}^2-\\dots-z_{{{p_ + q_}}}^2" if q_ else "") + "$.",
            rf"r={p_ + q_},\quad (p,q)=({p_},{q_})")
    minors = []
    for k in range(1, n + 1):
        minors.append(compute_det(sol, A[:k, :k], rf"\Delta_{{{k}}}"))
    pos = all(m > 0 for m in minors)
    neg = all((m < 0) if (k % 2 == 1) else (m > 0) for k, m in enumerate(minors, start=1))
    verdict = "xác định dương" if pos else "xác định âm" if neg else "không phải xác định dương hoặc xác định âm"
    sol.add("Tiêu chuẩn Sylvester (đối chiếu)",
            "Các định thức con chính $\\Delta_k$ (góc trên bên trái cấp $k$) vừa tính: $q$ xác định dương ⇔ mọi $\\Delta_k>0$; "
            "xác định âm ⇔ $(-1)^k\\Delta_k>0$ với mọi $k$. Ở đây: " + verdict + ".",
            r",\;".join(rf"\Delta_{{{k + 1}}}={tex(m)}" for k, m in enumerate(minors)))
    strict_lagrange = "xác định" in kind and "nửa" not in kind and "không xác định" not in kind
    sol.__dict__["_q"] = (A, X, q, P, D, d, Y, p_, q_, z_, kind, pos, neg, strict_lagrange)
    sol.answer_latex = r"q=" + (tex(canon) if canon != 0 else "0") + rf",\quad (p,q)=({p_},{q_}),\ \text{{{kind}}}"
    sol.answer_text = f"Dạng chính tắc: {canon}; hạng {p_ + q_}, (p, q) = ({p_}, {q_}); {kind}"
    _verify_quadratic(sol)
    return sol


def _verify_quadratic(sol: Solution) -> None:
    A, X, q, P, D, d, Y, p_, q_, z_, kind, pos, neg, strict = sol.__dict__["_q"]
    n = A.rows
    sol.check("PᵀAP = D (thế ngược)", (P.T * A * P - D).is_zero_matrix)
    sol.check("D là ma trận chéo", all(D[i, j] == 0 for i in range(n) for j in range(n) if i != j))
    sol.check("P khả nghịch (det P ≠ 0)", P.det() != 0)
    pts = [[(i + 1) * (j + 2) - 3 for j in range(n)] for i in range(3)]
    ok = True
    for y in pts:
        x = P * sp.Matrix(y)
        ok &= sp.expand(q.subs(dict(zip(X, list(x)))) - sum(d[i] * y[i] ** 2 for i in range(n))) == 0
    sol.check("q(Py) = Σ dᵢyᵢ² tại các điểm thử", ok)
    ev = np.linalg.eigvalsh(np.array(A.tolist(), dtype=float))
    tol = 1e-9 * max(1.0, float(np.abs(ev).max()))
    sol.check("Luật quán tính: số trị riêng dương/âm (NumPy) khớp (p, q)",
              int((ev > tol).sum()) == p_ and int((ev < -tol).sum()) == q_, f"p={int((ev > tol).sum())}, q={int((ev < -tol).sum())}")
    sol.check("Sylvester khớp phân loại Lagrange (xác định dương/âm)",
              (pos == (kind == "xác định dương")) and (neg == (kind == "xác định âm")))
    _verify_subdets(sol)
