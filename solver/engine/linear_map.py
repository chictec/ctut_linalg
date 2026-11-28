"""Phép biến đổi (ánh xạ) tuyến tính f: Rⁿ → Rᵐ.

Ba cách cho đề bài (trường `method`):
  formula : các thành phần của f(x) là biểu thức bậc nhất (ví dụ x + 2y, 3x − z)  →  ma trận trong cơ sở chính tắc
  images  : cho một cơ sở B của Rⁿ và ảnh của từng vector cơ sở                    →  ma trận trong cơ sở chính tắc  A = W·B⁻¹
  matrix  : cho ma trận A (và tùy chọn cơ sở B của Rⁿ, khi A vuông)              →  ma trận [f]_B = B⁻¹·A·B
Sau đó luôn tìm nhân (ker), ảnh (Im), hạng, kiểm tra định lý hạng–số chiều và đơn ánh/toàn ánh.
Mọi bước tự lập trình (Gauss–Jordan, nhân ma trận); thư viện chỉ dùng trong `_verify*`.
"""
from __future__ import annotations

from typing import List, Optional

import numpy as np
import sympy as sp

from .core import InputError, Solution, col_tex, mat_tex
from .matrix_calc import _product_steps
from .rowops import reduce_matrix
from .vector_space import nullspace_steps

MODES = ("formula", "images", "matrix")


def _check_basis(M: sp.Matrix, name: str) -> None:
    tmp = Solution("tmp")
    _, p = reduce_matrix(tmp, M, aug=0, reduced=False, normalize=False)
    if len(p) < M.rows:
        raise InputError(f"Hệ vector {name} phụ thuộc tuyến tính nên không phải cơ sở của R^{M.rows}.")


def _analyze(sol: Solution, A: sp.Matrix) -> None:
    """Nhân, ảnh, hạng, hạng–số chiều, đơn ánh/toàn ánh của ánh xạ có ma trận A (m×n)."""
    m, n = A.shape
    sol.add("Hạt nhân (nhân) của $f$",
            f"$\\ker f=\\{{x\\in\\mathbb{{R}}^{{{n}}}: f(x)=0\\}}$ là không gian nghiệm của hệ thuần nhất $Ax=0$. Giải bằng biến đổi sơ cấp:")
    basis = nullspace_steps(sol, A, "Cơ sở của $\\ker f$")
    dim_ker = len(basis)
    sol.add("Ảnh của $f$",
            "$\\operatorname{Im}f$ là không gian sinh bởi các cột của $A$ (ảnh của các vector cơ sở chính tắc). "
            "Đưa $A$ về dạng bậc thang: các cột chứa pivot của $A$ (cột gốc) tạo thành một cơ sở của $\\operatorname{Im}f$.")
    R, piv2 = reduce_matrix(sol, A, aug=0, reduced=False, normalize=False)
    im_basis = [A[:, c] for c in piv2]
    r = len(piv2)
    sol.add("Cơ sở của $\\operatorname{Im}f$",
            f"Pivot ở các cột {', '.join(str(c + 1) for c in piv2) or '—'} ⇒ lấy các cột tương ứng của $A$ (ma trận gốc). $\\dim\\operatorname{{Im}}f=\\operatorname{{rank}}A={r}$.",
            (",\\;".join(rf"w_{{{i + 1}}}=" + col_tex(list(v)) for i, v in enumerate(im_basis))) if im_basis else r"\operatorname{Im}f=\{0\}")
    sol.add("Định lý hạng – số chiều",
            f"$\\dim\\ker f+\\dim\\operatorname{{Im}}f=n$: ${dim_ker}+{r}={dim_ker + r}$ và số chiều không gian nguồn $n={n}$.",
            rf"{dim_ker}+{r}={n}" if dim_ker + r == n else rf"{dim_ker}+{r}\neq {n}")
    inj = dim_ker == 0
    surj = r == m
    sol.add("Đơn ánh, toàn ánh",
            f"$f$ đơn ánh ⇔ $\\ker f=\\{{0\\}}$ ⇔ $\\dim\\ker f=0$: {'đúng' if inj else 'sai'}. "
            f"$f$ toàn ánh ⇔ $\\operatorname{{rank}}A=m={m}$: {'đúng' if surj else 'sai'}.")
    sol.__dict__["_lm"] = (basis, im_basis, dim_ker, r, inj, surj)
    summary = (f"dim ker = {dim_ker}, dim Im = {r}; " + ("đơn ánh" if inj else "không đơn ánh") + ", " + ("toàn ánh" if surj else "không toàn ánh"))
    sol.answer_text = (sol.answer_text + "; " if sol.answer_text else "") + summary
    sol.answer_latex = (sol.answer_latex + r",\quad " if sol.answer_latex else "") + rf"\dim\ker f={dim_ker},\ \dim\operatorname{{Im}}f={r}"


def solve_linear_map(mode: str, A: Optional[sp.Matrix] = None, names: Optional[List[str]] = None,
                     basis: Optional[List[sp.Matrix]] = None, images: Optional[List[sp.Matrix]] = None) -> Solution:
    if mode not in MODES:
        raise InputError("Cách cho ánh xạ không hợp lệ.")
    sol = Solution("linear_map", problem_latex=r"f:\mathbb{R}^n\to\mathbb{R}^m")
    B: Optional[sp.Matrix] = None
    fB: Optional[sp.Matrix] = None

    if mode == "formula":
        assert A is not None
        m, n = A.shape
        names = names or [f"x{j + 1}" for j in range(n)]
        X = [sp.Symbol(s) for s in names]
        comps = [sum((A[i, j] * X[j] for j in range(n)), sp.Integer(0)) for i in range(m)]
        sol.add("Đề bài", f"Cho $f:\\mathbb{{R}}^{{{n}}}\\to\\mathbb{{R}}^{{{m}}}$ xác định bởi công thức; tìm ma trận của $f$ trong cơ sở chính tắc, nhân và ảnh.",
                rf"f({','.join(names)})=\left(" + ",\\ ".join(sp.latex(c) for c in comps) + r"\right)")
        cols = []
        for j in range(n):
            e = {X[k]: (1 if k == j else 0) for k in range(n)}
            cols.append(sp.Matrix([c.subs(e) for c in comps]))
        sol.add("Ảnh của các vector cơ sở chính tắc",
                "Cột thứ $j$ của ma trận là $f(e_j)$: thay $e_j$ (tọa độ thứ $j$ bằng 1, các tọa độ khác bằng 0) vào công thức:",
                *[rf"f(e_{{{j + 1}}})=" + col_tex(list(cols[j])) for j in range(n)])
        sol.add("Ma trận của $f$", "Ghép các cột $f(e_1),\\dots,f(e_n)$:", r"A=[f(e_1)\,|\,\cdots\,|\,f(e_n)]=" + mat_tex(A))
    elif mode == "images":
        assert basis is not None and images is not None
        n = basis[0].rows
        if len(basis) != n or len(images) != n:
            raise InputError(f"Cần đúng {n} vector cơ sở và {n} vector ảnh (đã nhập {len(basis)} và {len(images)}).")
        Bm = sp.Matrix.hstack(*basis)
        W = sp.Matrix.hstack(*images)
        _check_basis(Bm, "B")
        m = W.rows
        sol.add("Đề bài", f"Cho cơ sở $B=\\{{b_1,\\dots,b_{n}\\}}$ của $\\mathbb{{R}}^{{{n}}}$ và ảnh $w_i=f(b_i)\\in\\mathbb{{R}}^{{{m}}}$. Tìm ma trận $A$ của $f$ trong cơ sở chính tắc.",
                r"B=" + mat_tex(Bm) + r",\qquad W=" + mat_tex(W))
        sol.add("Thiết lập phương trình",
                "$A\\,b_i=w_i$ với mọi $i$ nên $AB=W$. Chuyển vị hai vế: $B^{T}A^{T}=W^{T}$, đây là hệ có nhiều cột tự do; "
                "đưa $[B^{T}\\,|\\,W^{T}]$ về $[I\\,|\\,A^{T}]$ bằng biến đổi sơ cấp.",
                r"AB=W\ \Rightarrow\ B^{T}A^{T}=W^{T}", r"[B^{T}\,|\,W^{T}]=" + mat_tex(Bm.T.row_join(W.T), aug=m))
        R, _ = reduce_matrix(sol, Bm.T.row_join(W.T), aug=m, reduced=True)
        A = R[:, n:].T
        B = Bm
        sol.add("Ma trận của $f$", "Nửa phải là $A^{T}$; chuyển vị lại để được $A$:", r"A^{T}=" + mat_tex(R[:, n:]), r"A=" + mat_tex(A))
    else:  # matrix
        assert A is not None
        m, n = A.shape
        sol.add("Đề bài", f"Cho ma trận $A$ cỡ {m}×{n} của $f$ trong cơ sở chính tắc"
                + (f"; tìm thêm ma trận của $f$ trong cơ sở $B$ của $\\mathbb{{R}}^{{{n}}}$." if basis else "."), r"A=" + mat_tex(A))
        if basis:
            if m != n:
                raise InputError("Ma trận của f trong cơ sở B chỉ xác định khi A là ma trận vuông (f: Rⁿ → Rⁿ).")
            if len(basis) != n or basis[0].rows != n:
                raise InputError(f"Cơ sở B của R^{n} phải gồm đúng {n} vector, mỗi vector có {n} thành phần.")
            B = sp.Matrix.hstack(*basis)
            _check_basis(B, "B")
            sol.add("Công thức đổi cơ sở",
                    "Gọi $B$ là ma trận có các cột là các vector của cơ sở. Ma trận của $f$ trong cơ sở $B$ là $[f]_B=B^{-1}AB$. "
                    "Tính $B^{-1}$ bằng biến đổi sơ cấp trên $[B\\,|\\,I]$:",
                    r"[f]_B=B^{-1}AB", r"B=" + mat_tex(B) + r",\qquad [B\,|\,I]=" + mat_tex(B.row_join(sp.eye(n)), aug=n))
            R, _ = reduce_matrix(sol, B.row_join(sp.eye(n)), aug=n, reduced=True)
            Binv = R[:, n:]
            sol.add("Ma trận nghịch đảo $B^{-1}$", "", r"B^{-1}=" + mat_tex(Binv))
            M1 = _product_steps(sol, A, B, "A", "B", "Tính $AB$")
            sol.add("Ma trận $AB$", "", r"AB=" + mat_tex(M1))
            fB = _product_steps(sol, Binv, M1, "B^{-1}", "(AB)", "Tính $B^{-1}(AB)$")
            sol.add("Ma trận của $f$ trong cơ sở $B$", "Kết quả:", r"[f]_B=B^{-1}AB=" + mat_tex(fB))
            sol.answer_latex = r"[f]_B=" + mat_tex(fB)
            sol.answer_text = f"[f]_B = {fB.tolist()}"

    if mode != "matrix":
        sol.answer_latex = r"A=" + mat_tex(A)
        sol.answer_text = f"A = {A.tolist()}"
    _analyze(sol, A)
    _verify_linear_map(sol, A, B, fB, images, mode)
    return sol


def _verify_linear_map(sol: Solution, A, B, fB, images, mode) -> None:
    basis, im_basis, dim_ker, r, inj, surj = sol.__dict__["_lm"]
    m, n = A.shape
    sol.check("Mỗi vector cơ sở của ker f thỏa A·x = 0", all((A * v).is_zero_matrix for v in basis))
    sol.check("dim ker = n − rank A (SymPy)", dim_ker == n - A.rank(), f"{dim_ker} = {n} − {A.rank()}")
    sol.check("dim Im = rank A (SymPy)", r == A.rank(), f"rank = {A.rank()}")
    sol.check("Định lý hạng – số chiều: dim ker + dim Im = n", dim_ker + r == n)
    if im_basis:
        sol.check("Các vector cơ sở của Im độc lập tuyến tính", sp.Matrix.hstack(*im_basis).rank() == len(im_basis))
    sol.check("Số vector cơ sở của ker khớp nullspace (SymPy)", dim_ker == len(A.nullspace()))
    if mode == "images" and B is not None:
        sol.check("A·bᵢ = wᵢ với mọi i (thế ngược)", (A * B - sp.Matrix.hstack(*images)).is_zero_matrix)
        sol.check("Đối chiếu với SymPy (W·B⁻¹)", (A - sp.Matrix.hstack(*images) * B.inv()).is_zero_matrix)
    if fB is not None and B is not None:
        sol.check("Đối chiếu với SymPy (B⁻¹·A·B)", (fB - B.inv() * A * B).is_zero_matrix)
        sol.check("Bất biến đồng dạng: vết và định thức của [f]_B bằng của A", fB.trace() == A.trace() and fB.det() == A.det())
        num = np.linalg.solve(np.array(B.tolist(), dtype=float), np.array((A * B).tolist(), dtype=float))
        sol.check("Đối chiếu với NumPy (solve)", np.allclose(num, np.array(fB.tolist(), dtype=float), atol=1e-8))
