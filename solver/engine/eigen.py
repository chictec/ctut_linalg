"""Trị riêng, vector riêng và chéo hóa ma trận (trên R).

Đa thức đặc trưng được khai triển từng bước (compute_det trên A − λI). Nghiệm được tìm bằng các phương pháp tự lập trình
và trình bày từng bước: định lý nghiệm hữu tỉ + sơ đồ Horner, tách đa thức bậc 4 thành hai tam thức bậc hai, công thức
nghiệm bậc hai. Thư viện (SymPy/NumPy) chỉ được gọi trong các hàm `_verify*`.

Phạm vi lời giải chính xác: các nghiệm hữu tỉ và các cặp nghiệm của tam thức bậc hai (vô tỉ hoặc phức); ma trận cấp ≤ 4.
Ngoài phạm vi (đa thức bậc 3 không có nghiệm hữu tỉ, bậc 4 không tách được) module nói rõ và chỉ cho giá trị gần đúng.
"""
from __future__ import annotations

from typing import List

import numpy as np
import sympy as sp

from .core import InputError, Solution, clean, mat_tex, paren, tex
from .determinant import _verify_subdets, compute_det
from .polyroots import solve_poly_equation
from .rowops import reduce_matrix

MAX_EIGEN_DIM = 4
LAM = sp.Symbol("lambda")


# ------------------------------------------------------------------ đối chiếu (được phép dùng thư viện)
def _verify_charpoly(sol: Solution, A: sp.Matrix, p: sp.Expr) -> None:
    n = A.rows
    ref_p = sp.expand(A.charpoly(LAM).as_expr())
    # SymPy dùng quy ước det(λI − A) (monic); giáo trình dùng det(A − λI) = (−1)^n · det(λI − A).
    sol.check("Đa thức đặc trưng khớp SymPy (charpoly, đổi dấu (−1)ⁿ theo quy ước)", sp.expand(p - (-1) ** n * ref_p) == 0)
    sol.check("Hệ số: tr(A) và det(A) khớp với p(λ)",
              sp.expand(p.coeff(LAM, n - 1) - (-1) ** (n - 1) * A.trace()) == 0 and sp.expand(p.subs(LAM, 0) - A.det()) == 0)
    _verify_subdets(sol)


def _verify_roots(sol: Solution, A: sp.Matrix, p: sp.Expr, real, cplx) -> None:
    n = A.rows
    allr = real + cplx
    sol.check("Các nghiệm tìm được thỏa p(λ) = 0 và tổng bội bằng cấp ma trận",
              sum(m for _, m in allr) == n and all(sp.simplify(p.subs(LAM, r)) == 0 for r, _ in allr))
    ev = sorted(np.linalg.eigvals(np.array(A.tolist(), dtype=float)), key=lambda z: (round(z.real, 6), round(z.imag, 6)))
    mine = sorted([complex(sp.N(r)) for r, m in allr for _ in range(m)], key=lambda z: (round(z.real, 6), round(z.imag, 6)))
    sol.check("Đối chiếu trị riêng với NumPy (eigvals)", np.allclose(ev, mine, atol=1e-5))


def _verify_eigenvectors(sol: Solution, A: sp.Matrix, real, summary, vectors_ok, P=None, D=None) -> None:
    sol.check("A·v = λ·v với mọi vector riêng tìm được", vectors_ok)
    sol.check("Tổng trị riêng = tr(A), tích trị riêng = det(A)",
              sp.simplify(sum(r * m for r, m in real) - A.trace()) == 0
              and sp.simplify(sp.Mul(*[r ** m for r, m in real]) - A.det()) == 0)
    if P is not None:
        sol.check("P⁻¹·A·P = D", clean(P.inv() * A * P - D).is_zero_matrix)
        sol.check("det P ≠ 0 (các vector riêng độc lập)", sp.simplify(P.det()) != 0)


def solve_eigen(A: sp.Matrix) -> Solution:
    if A.rows != A.cols:
        raise InputError(f"Trị riêng chỉ xác định cho ma trận vuông; ma trận đã nhập có kích thước {A.rows}×{A.cols}.")
    n = A.rows
    if n > MAX_EIGEN_DIM:
        raise InputError(f"Module trị riêng hiện hỗ trợ ma trận cấp tối đa {MAX_EIGEN_DIM} để lời giải chính xác và dễ theo dõi.")
    sol = Solution("eigen", problem_latex=r"\text{Trị riêng, vector riêng, chéo hóa } A=" + mat_tex(A))
    sol.add("Đề bài", f"Tìm trị riêng, vector riêng của ma trận vuông cấp {n} và xét khả năng chéo hóa.", r"A=" + mat_tex(A))

    AI = A - LAM * sp.eye(n)
    sol.add(
        "Lập ma trận $A-\\lambda I$",
        "Số $\\lambda$ là trị riêng của $A$ khi và chỉ khi $\\det(A-\\lambda I)=0$ (phương trình đặc trưng). "
        "Khai triển định thức $p(\\lambda)=\\det(A-\\lambda I)$:",
        r"A-\lambda I=" + mat_tex(AI),
    )
    p = sp.expand(compute_det(sol, AI, r"p(\lambda)"))  # khai triển từng bước, không dùng det() của thư viện
    sol.add("Đa thức đặc trưng", "Sau khi khai triển được đa thức đặc trưng; các trị riêng là nghiệm của $p(\\lambda)=0$.",
            rf"p(\lambda)={tex(p)}")
    _verify_charpoly(sol, A, p)

    real, cplx, in_scope, fac_tex = solve_poly_equation(sol, p, LAM, r"p(\lambda)")
    if not in_scope:
        approx = sorted(np.linalg.eigvals(np.array(A.tolist(), dtype=float)), key=lambda z: (z.real, z.imag))
        sol.add("Ngoài phạm vi nghiệm chính xác",
                "Phương trình đặc trưng không có nghiệm hữu tỉ và không tách được thành các thừa số bậc ≤ 2 hệ số nguyên bằng các phương pháp "
                "trên; nghiệm không có biểu thức căn đơn giản. Chỉ đưa giá trị gần đúng (tính bằng NumPy, không phải lời giải từng bước).",
                r"\lambda\approx " + r",\; ".join(tex(sp.Float(z.real, 6)) if abs(z.imag) < 1e-9 else str(np.round(z, 6)) for z in approx))
        sol.warnings.append("Trường hợp ngoài phạm vi lời giải chính xác của module.")
        sol.answer_text = "Trị riêng gần đúng: " + ", ".join(str(np.round(z, 6)) for z in approx)
        sol.answer_latex = r"\text{Xem giá trị gần đúng ở trên}"
        return sol

    sol.add("Phân tích phương trình đặc trưng", "Viết $p(\\lambda)$ dưới dạng tích các thừa số từ các nghiệm vừa tìm.", fac_tex)
    _verify_roots(sol, A, p, real, cplx)

    if cplx:
        lam_list = ", ".join(f"${tex(r)}$" for r, _ in real + cplx)
        sol.add("Có trị riêng không thực",
                f"Phương trình đặc trưng có nghiệm phức không thực. Các trị riêng: {lam_list}. "
                "Trong $\\mathbb{R}^n$, $A$ **không chéo hóa được** trên $\\mathbb{R}$ (cần trị riêng thực đủ $n$ số tính cả bội).")
        sol.answer_latex = r"\lambda\in\{" + ",\\,".join(tex(r) for r, _ in real + cplx) + r"\}\ \Rightarrow A\ \text{không chéo hóa được trên }\mathbb{R}"
        sol.answer_text = "A có trị riêng phức không thực nên không chéo hóa được trên R"
        return sol

    eig_text = ", ".join(rf"\lambda={tex(r)}\ (\text{{bội đại số }}{m})" for r, m in real)
    sol.add("Các trị riêng", "Nghiệm của phương trình đặc trưng cùng với bội đại số $m$ (số lần xuất hiện làm nghiệm):", eig_text)

    basis_all: List[sp.Matrix] = []
    diag_vals: List[sp.Expr] = []
    summary = []
    ok_vectors = True
    for r, m in real:
        B = clean(A - r * sp.eye(n))
        sol.add(f"Vector riêng ứng với $\\lambda={tex(r)}$",
                "Vector riêng là nghiệm không tầm thường của hệ thuần nhất $(A-\\lambda I)x=0$. Thay $\\lambda$ vào $A-\\lambda I$:",
                rf"A-({tex(r)})I=" + mat_tex(B))
        R, piv = reduce_matrix(sol, B.row_join(sp.zeros(n, 1)), aug=1, reduced=True)
        free = [c for c in range(n) if c not in piv]
        basis = []
        for f in free:
            v = sp.zeros(n, 1)
            v[f] = 1
            for k, pc in enumerate(piv):
                v[pc] = -R[k, f]
            basis.append(_scale_integer(clean(v)))
        g = len(basis)
        names = ",\\;".join(rf"v_{{{len(basis_all) + i + 1}}}=" + mat_tex(v) for i, v in enumerate(basis))
        sol.add(f"Không gian riêng $E_{{{tex(r)}}}$",
                f"Có {g} ẩn tự do nên không gian riêng có số chiều (bội hình học) $g={g}$. "
                f"Chọn cơ sở gồm các vector có thành phần nguyên cho gọn (nhân vector với hằng số khác 0 vẫn là vector riêng).",
                names)
        summary.append((r, m, g))
        for v in basis:
            ok_vectors &= (clean(A * v - r * v)).is_zero_matrix
            basis_all.append(v)
            diag_vals.append(r)
        sol.check(f"1 ≤ bội hình học ≤ bội đại số tại λ={r}", 1 <= g <= m, f"g={g}, m={m}")

    total_g = sum(g for _, _, g in summary)
    sol.add("So sánh bội hình học và bội đại số",
            "Ma trận cấp $n$ chéo hóa được khi và chỉ khi tổng các bội hình học bằng $n$ (tức có đủ $n$ vector riêng độc lập).",
            r"\sum g=" + str(total_g) + (r"=" if total_g == n else r"\neq ") + f"{n}")

    if total_g == n:
        P = sp.Matrix.hstack(*basis_all)
        D = sp.diag(*diag_vals)
        sol.add("Kết luận: $A$ chéo hóa được",
                "Lập $P$ có các cột là vector riêng, $D$ là ma trận đường chéo gồm các trị riêng tương ứng (cùng thứ tự). Khi đó $P^{-1}AP=D$.",
                r"P=" + mat_tex(P), r"D=" + mat_tex(D), r"P^{-1}AP=D")
        sol.answer_latex = r"P=" + mat_tex(P) + r",\quad D=" + mat_tex(D) + r",\quad A=PDP^{-1}"
        sol.answer_text = "A chéo hóa được"
        _verify_eigenvectors(sol, A, real, summary, ok_vectors, P, D)
    else:
        bad = [f"$\\lambda={tex(r)}$ ($g={g}<m={m}$)" for r, m, g in summary if g < m]
        sol.add("Kết luận: $A$ không chéo hóa được",
                "Không đủ $n$ vector riêng độc lập: " + "; ".join(bad) + ".")
        sol.answer_latex = r"A\ \text{không chéo hóa được trên }\mathbb{R}"
        sol.answer_text = "A không chéo hóa được"
        _verify_eigenvectors(sol, A, real, summary, ok_vectors)
    return sol


def _scale_integer(v: sp.Matrix) -> sp.Matrix:
    """Nhân vector với BCNN các mẫu số để có thành phần nguyên (vẫn là vector riêng)."""
    if all(e.is_Rational for e in v):
        l = sp.ilcm(*[sp.Rational(e).q for e in v])
        return v * l
    return v
