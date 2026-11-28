"""Độc lập/phụ thuộc tuyến tính, hạng của hệ vector, cơ sở và số chiều của không gian sinh."""
from __future__ import annotations

from typing import List

import numpy as np
import sympy as sp

from .core import Solution, col_tex, mat_tex, tex
from .rowops import reduce_matrix


def solve_independence(vectors: List[sp.Matrix]) -> Solution:
    k = len(vectors)
    n = vectors[0].rows
    V = sp.Matrix.hstack(*vectors)
    sol = Solution("independence", problem_latex=r"\text{Xét } " + ",\\,".join(f"v_{{{i + 1}}}" for i in range(k)) + rf"\subset\mathbb{{R}}^{{{n}}}")
    sol.add("Đề bài", f"Xét tính độc lập tuyến tính của hệ {k} vector trong $\\mathbb{{R}}^{{{n}}}$, tìm hạng, một cơ sở của không gian sinh và số chiều.",
            ",\\;".join(rf"v_{{{i + 1}}}=" + col_tex(v) for i, v in enumerate(vectors)))
    sol.add("Chuyển về hệ phương trình thuần nhất",
            "Hệ vector độc lập tuyến tính nếu phương trình $c_1v_1+\\dots+c_kv_k=0$ chỉ có nghiệm tầm thường. "
            "Ghép các vector thành các **cột** của ma trận $V$; khi đó $\\operatorname{rank}V$ chính là hạng của hệ vector, "
            "và hệ độc lập khi và chỉ khi $\\operatorname{rank}V=k$.",
            r"V=[v_1\,|\,\dots\,|\,v_k]=" + mat_tex(V))
    R, piv = reduce_matrix(sol, V, aug=0, reduced=True)
    r = len(piv)
    dep = k - r
    names = ", ".join(f"$v_{{{c + 1}}}$" for c in piv)
    sol.add("Hạng của hệ vector",
            f"Dạng bậc thang rút gọn có {r} cột pivot (cột {', '.join(str(c + 1) for c in piv) or '—'}). "
            f"Do đó hạng của hệ là $r={r}$, so với số vector $k={k}$.",
            rf"\operatorname{{rank}}\{{v_1,\dots,v_{{{k}}}\}}={r}")

    basis = [vectors[c] for c in piv]
    relations_ok = True
    if dep == 0:
        sol.add("Kết luận: hệ độc lập tuyến tính", f"$r=k={k}$ nên hệ độc lập tuyến tính; chính nó là một cơ sở của không gian sinh.")
        sol.answer_latex = rf"\text{{Hệ độc lập tuyến tính; }}\dim\operatorname{{span}}={r}"
        sol.answer_text = f"Độc lập tuyến tính, dim span = {r}"
    else:
        lines = []
        for j in range(k):
            if j in piv:
                continue
            terms = []
            coeffs = [R[i, j] for i in range(r)]
            for i, c in enumerate(piv):
                if coeffs[i] != 0:
                    terms.append(rf"{tex(coeffs[i])}\,v_{{{c + 1}}}")
            rhs = " + ".join(terms).replace("+ -", "- ") if terms else "0"
            lines.append(rf"v_{{{j + 1}}}={rhs}")
            combo = sp.zeros(n, 1)
            for i, c in enumerate(piv):
                combo += coeffs[i] * vectors[c]
            relations_ok &= (combo - vectors[j]).is_zero_matrix
        sol.add("Kết luận: hệ phụ thuộc tuyến tính",
                f"$r={r}<k={k}$ nên hệ phụ thuộc tuyến tính. Các cột không chứa pivot biểu diễn được qua các cột pivot "
                f"với hệ số lấy từ chính cột đó trong dạng bậc thang rút gọn:",
                *lines)
        sol.add("Cơ sở và số chiều",
                f"Các vector gốc ứng với cột pivot ({names}) độc lập tuyến tính và sinh ra mọi vector còn lại, nên tạo thành một cơ sở của $\\operatorname{{span}}$; "
                f"số chiều bằng {r}. (Lưu ý: dùng các vector **gốc**, không phải các cột của dạng bậc thang.)",
                r"\text{Cơ sở: }\{" + ",\\,".join(rf"v_{{{c + 1}}}" for c in piv) + r"\},\quad \dim=" + str(r))
        sol.answer_latex = (rf"\text{{Hệ phụ thuộc tuyến tính; cơ sở }}\{{" + ",".join(f"v_{{{c + 1}}}" for c in piv)
                            + rf"\}}, \dim\operatorname{{span}}={r}")
        sol.answer_text = f"Phụ thuộc tuyến tính, dim span = {r}, cơ sở: " + ", ".join(f"v{c + 1}" for c in piv)

    _verify_independence(sol, V, vectors, piv, r, dep, k, n, relations_ok, basis)
    return sol


def _verify_independence(sol: Solution, V, vectors, piv, r, dep, k, n, relations_ok, basis) -> None:
    sol.check("Hạng khớp SymPy (V.rank())", r == V.rank(), f"SymPy: {V.rank()}")
    sol.check("Hạng khớp NumPy (matrix_rank)", r == int(np.linalg.matrix_rank(np.array(V.tolist(), dtype=float))))
    if basis:
        sol.check("Các vector cơ sở độc lập (rank = |cơ sở|)", sp.Matrix.hstack(*basis).rank() == len(basis))
    if dep:
        sol.check("Các hệ thức phụ thuộc thỏa mãn khi thế vector gốc", bool(relations_ok))
    if k == n:
        d = V.det()
        sol.check("Tiêu chuẩn định thức (k = n): độc lập ⇔ det V ≠ 0", (d != 0) == (dep == 0), f"det V = {d}")
