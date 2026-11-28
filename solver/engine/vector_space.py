"""Không gian vector: tọa độ của vector theo cơ sở, ma trận chuyển cơ sở, chứng minh một tập là không gian con.

Mọi bước biến đổi do `reduce_matrix` (tự lập trình) thực hiện; SymPy/NumPy chỉ dùng trong `_verify*`.
Phạm vi "không gian con": tập xác định bởi hệ phương trình tuyến tính (thuần nhất hoặc không) hoặc tập sinh bởi các vector.
"""
from __future__ import annotations

from typing import List, Optional

import numpy as np
import sympy as sp

from .core import InputError, Solution, Step, col_tex, is_zero, mat_tex, tex
from .eigen import _scale_integer
from .independence import solve_independence
from .rowops import reduce_matrix


def embed_steps(parent: Solution, child: Solution, prefix: str = "") -> None:
    """Chép các bước và kiểm chứng của lời giải con vào lời giải cha (thêm tiền tố vào tiêu đề)."""
    for st in child.steps:
        parent.steps.append(Step(prefix + st.title, st.explanation, list(st.latex)))
    for c in child.checks:
        parent.check((prefix + c.name) if prefix else c.name, c.passed, c.detail)


def nullspace_steps(sol: Solution, A: sp.Matrix, title: str = "Nghiệm của hệ thuần nhất") -> List[sp.Matrix]:
    """Giải Ax = 0 bằng Gauss–Jordan (ghi bước) và trả về cơ sở của không gian nghiệm (vector có thành phần nguyên)."""
    n = A.cols
    R, piv = reduce_matrix(sol, A.row_join(sp.zeros(A.rows, 1)), aug=1, reduced=True)
    free = [c for c in range(n) if c not in piv]
    basis = []
    for f in free:
        v = sp.zeros(n, 1)
        v[f] = 1
        for k, pc in enumerate(piv):
            v[pc] = -R[k, f]
        basis.append(_scale_integer(v))
    if not free:
        sol.add(title, "Mọi ẩn đều là ẩn cơ sở nên hệ chỉ có nghiệm tầm thường $x=0$; không gian nghiệm là $\\{0\\}$ (số chiều 0).")
    else:
        sol.add(title,
                f"Có {len(piv)} ẩn cơ sở và {len(free)} ẩn tự do ⇒ không gian nghiệm có số chiều $n-r={n}-{len(piv)}={len(free)}$. "
                "Lần lượt cho một ẩn tự do bằng 1, các ẩn tự do còn lại bằng 0 để được một cơ sở (chọn vector nguyên cho gọn):",
                ",\\;".join(rf"u_{{{i + 1}}}=" + col_tex(list(v)) for i, v in enumerate(basis)))
    return basis


# ----------------------------------------------------------------------------------------- tọa độ theo cơ sở
def solve_coordinates(basis: List[sp.Matrix], v: sp.Matrix) -> Solution:
    k, n = len(basis), basis[0].rows
    if v.rows != n:
        raise InputError(f"Vector v có {v.rows} thành phần nhưng các vector cơ sở có {n} thành phần.")
    Bm = sp.Matrix.hstack(*basis)
    sol = Solution("coordinates", problem_latex=r"[v]_{B},\quad B=\{" + ",".join(f"b_{{{i + 1}}}" for i in range(k)) + r"\}")
    sol.add("Đề bài", f"Tìm tọa độ của vector $v$ đối với hệ gồm {k} vector trong $\\mathbb{{R}}^{{{n}}}$.",
            ",\\;".join(rf"b_{{{i + 1}}}=" + col_tex(list(b)) for i, b in enumerate(basis)) + r",\quad v=" + col_tex(list(v)))
    sol.add("Lập hệ phương trình",
            "Tọa độ $(c_1,\\dots,c_k)$ là số thực thỏa $v=c_1b_1+\\dots+c_kb_k$, tức là hệ phương trình tuyến tính có ma trận hệ số gồm các cột $b_i$ "
            "và cột tự do $v$:",
            r"c_1b_1+\dots+c_kb_k=v\iff\left[b_1\,\middle|\,\cdots\,\middle|\,b_k\,\middle|\,v\right]",
            mat_tex(Bm.row_join(v), aug=1))
    R, piv = reduce_matrix(sol, Bm.row_join(v), aug=1, reduced=True)
    dependent = len(piv) < k
    inconsistent = any(all(is_zero(R[i, j]) for j in range(k)) and not is_zero(R[i, k]) for i in range(R.rows))
    coords: Optional[sp.Matrix] = None
    if dependent:
        sol.add("Kết luận: không phải cơ sở",
                f"Chỉ có {len(piv)} pivot (< {k}) nên các vector $b_i$ phụ thuộc tuyến tính, không tạo thành cơ sở; "
                "tọa độ theo hệ này không xác định duy nhất.")
        sol.answer_latex = r"\text{Hệ vector phụ thuộc tuyến tính, không phải cơ sở}"
        sol.answer_text = "Không phải cơ sở (phụ thuộc tuyến tính)"
    elif inconsistent:
        sol.add("Kết luận: $v$ không thuộc không gian sinh",
                "Có một hàng dạng $0=\\text{số khác }0$ nên hệ vô nghiệm: $v$ không biểu diễn được qua các vector $b_i$.")
        sol.answer_latex = r"v\notin\operatorname{span}(B)"
        sol.answer_text = "v không biểu diễn được qua hệ (không có tọa độ)"
    else:
        coords = sp.Matrix([R[i, k] for i in range(k)])
        sol.add("Kết luận: tọa độ của $v$",
                f"Các vector $b_i$ độc lập tuyến tính ({k} pivot) và hệ có nghiệm duy nhất; đọc nghiệm ở cột cuối:",
                r"[v]_{B}=" + col_tex(list(coords)),
                r"v=" + " + ".join(rf"({tex(coords[i])})\,b_{{{i + 1}}}" for i in range(k)))
        sol.answer_latex = r"[v]_{B}=" + col_tex(list(coords))
        sol.answer_text = f"[v]_B = {list(coords)}"
    _verify_coordinates(sol, basis, v, Bm, coords, dependent, inconsistent)
    return sol


def _verify_coordinates(sol, basis, v, Bm, coords, dependent, inconsistent) -> None:
    k, n = len(basis), Bm.rows
    sol.check("rank của hệ vector khớp SymPy", (Bm.rank() < k) == dependent, f"rank = {Bm.rank()}")
    if coords is not None:
        sol.check("v = Σ cᵢ·bᵢ (thế ngược)", (Bm * coords - v).is_zero_matrix)
        num, *_ = np.linalg.lstsq(np.array(Bm.tolist(), dtype=float), np.array(v.tolist(), dtype=float).ravel(), rcond=None)
        sol.check("Đối chiếu với NumPy (lstsq)", np.allclose(num, np.array(list(coords), dtype=float), atol=1e-8))
        if k == n:
            sol.check("Tiêu chuẩn định thức: det[b₁…bₙ] ≠ 0", Bm.det() != 0)
    elif inconsistent and not dependent:
        sol.check("rank [B|v] > rank B (SymPy)", Bm.row_join(v).rank() > Bm.rank())


# ----------------------------------------------------------------------------------------- ma trận chuyển cơ sở
def solve_basis_change(basis_from: List[sp.Matrix], basis_to: List[sp.Matrix]) -> Solution:
    n = basis_from[0].rows
    if len(basis_from) != n or len(basis_to) != n:
        raise InputError(f"Mỗi cơ sở của R^{n} phải gồm đúng {n} vector (đã nhập {len(basis_from)} và {len(basis_to)}).")
    if basis_to[0].rows != n:
        raise InputError("Hai cơ sở phải cùng số thành phần.")
    B = sp.Matrix.hstack(*basis_from)
    Bp = sp.Matrix.hstack(*basis_to)
    tmp = Solution("tmp")
    for name, M in (("B", B), ("B'", Bp)):
        _, p = reduce_matrix(tmp, M, aug=0, reduced=False, normalize=False)
        if len(p) < n:
            raise InputError(f"Hệ vector {name} phụ thuộc tuyến tính nên không phải cơ sở của R^{n}.")
    sol = Solution("basis_change", problem_latex=r"P_{B\to B'}")
    sol.add("Đề bài", f"Tìm ma trận chuyển từ cơ sở $B$ sang cơ sở $B'$ của $\\mathbb{{R}}^{{{n}}}$ (các vector viết thành cột).",
            r"B=" + mat_tex(B) + r",\qquad B'=" + mat_tex(Bp))
    sol.add("Công thức",
            "Với mọi $v$: $[v]_{B'}=P\\,[v]_{B}$, trong đó cột thứ $j$ của $P$ là tọa độ của $b_j$ đối với $B'$. "
            "Vì $B' P=B$ nên $P=(B')^{-1}B$; tìm $P$ bằng biến đổi sơ cấp đưa $[B'\\,|\\,B]$ về $[I\\,|\\,P]$.",
            r"B'P=B\ \Rightarrow\ P=(B')^{-1}B", r"[B'\,|\,B]=" + mat_tex(Bp.row_join(B), aug=n))
    R, piv = reduce_matrix(sol, Bp.row_join(B), aug=n, reduced=True)
    P = R[:, n:]
    sol.add("Ma trận chuyển cơ sở", "Nửa trái đã thành $I$, nửa phải là $P$:", r"[I\,|\,P]=" + mat_tex(R, aug=n), r"P_{B\to B'}=" + mat_tex(P))
    sol.answer_latex = r"P_{B\to B'}=" + mat_tex(P)
    sol.answer_text = f"P = {P.tolist()}"
    _verify_basis_change(sol, B, Bp, P)
    return sol


def _verify_basis_change(sol, B, Bp, P) -> None:
    sol.check("B′·P = B (thế ngược)", (Bp * P - B).is_zero_matrix)
    sol.check("Đối chiếu với SymPy ((B′)⁻¹·B)", (P - Bp.inv() * B).is_zero_matrix)
    sol.check("P khả nghịch (det P ≠ 0)", P.det() != 0)
    num = np.linalg.solve(np.array(Bp.tolist(), dtype=float), np.array(B.tolist(), dtype=float))
    sol.check("Đối chiếu với NumPy (solve)", np.allclose(num, np.array(P.tolist(), dtype=float), atol=1e-8))


# ----------------------------------------------------------------------------------------- không gian con
def solve_subspace(A: Optional[sp.Matrix] = None, b: Optional[sp.Matrix] = None, names: Optional[List[str]] = None,
                   vectors: Optional[List[sp.Matrix]] = None) -> Solution:
    if vectors is not None:
        return _subspace_span(vectors)
    assert A is not None and b is not None
    n = A.cols
    names = names or [f"x{j + 1}" for j in range(n)]
    X = [sp.Symbol(s) for s in names]
    lines = []
    for i in range(A.rows):
        lhs = sum((A[i, j] * X[j] for j in range(n)), sp.Integer(0))
        lines.append(f"{tex(lhs)} &= {tex(b[i])}")
    system = r"\left\{\begin{aligned}" + r" \\ ".join(lines) + r"\end{aligned}\right."
    sol = Solution("subspace", problem_latex=rf"S\subseteq\mathbb{{R}}^{{{n}}}\ \text{{xác định bởi hệ điều kiện}}")
    sol.add("Đề bài", f"Xét tập $S$ các vector của $\\mathbb{{R}}^{{{n}}}$ thỏa hệ điều kiện sau. $S$ có phải không gian con không?", system)
    sol.add("Tiêu chuẩn không gian con",
            "Tập $S\\subseteq\\mathbb{R}^n$ là không gian con khi và chỉ khi: (1) $0\\in S$; (2) $x,y\\in S\\Rightarrow x+y\\in S$; (3) $x\\in S,\\ k\\in\\mathbb{R}\\Rightarrow kx\\in S$.")
    zero_lines = [rf"{tex(sum((A[i, j] * 0 for j in range(n)), sp.Integer(0)))}={tex(b[i])}\ \Rightarrow\ 0={tex(b[i])}" for i in range(A.rows)]
    bad = [i for i in range(A.rows) if b[i] != 0]
    sol.add("Kiểm tra điều kiện (1): vector 0", "Thay $x=0$ (mọi tọa độ bằng 0) vào từng phương trình:", *zero_lines[:6])
    if bad:
        i = bad[0]
        sol.add("Kết luận: $S$ không phải không gian con",
                f"Với $x=0$, phương trình thứ {i + 1} trở thành $0={tex(b[i])}\\neq 0$: vậy $0\\notin S$ nên điều kiện (1) không thỏa. "
                "(Tập nghiệm của hệ không thuần nhất, nếu khác rỗng, chỉ là một tập dạng 'nghiệm riêng + không gian nghiệm thuần nhất', không đi qua gốc.)")
        sol.answer_latex = r"S\ \text{không phải không gian con }(0\notin S)"
        sol.answer_text = "S không phải không gian con (0 ∉ S)"
        _verify_subspace(sol, A, b, None, False)
        return sol
    sol.add("Điều kiện (1) thỏa", "Mọi phương trình đều có vế phải bằng 0 nên $0\\in S$ (hệ thuần nhất).", r"A\cdot 0=0")
    sol.add("Kiểm tra điều kiện (2) và (3)",
            "Viết hệ dưới dạng $Ax=0$. Nếu $x,y\\in S$ (tức $Ax=0$, $Ay=0$) thì theo tính tuyến tính của phép nhân ma trận:",
            r"A(x+y)=Ax+Ay=0+0=0\ \Rightarrow\ x+y\in S", r"A(kx)=k\,(Ax)=k\cdot 0=0\ \Rightarrow\ kx\in S")
    sol.add("Lập ma trận hệ số", "Ma trận hệ số $A$ của hệ thuần nhất:", r"A=" + mat_tex(A))
    basis = nullspace_steps(sol, A, "Cơ sở và số chiều của $S$")
    dim = len(basis)
    sol.add("Kết luận: $S$ là không gian con",
            f"Cả ba điều kiện thỏa nên $S$ là không gian con của $\\mathbb{{R}}^{{{n}}}$ (chính là không gian nghiệm của $Ax=0$), $\\dim S={dim}$"
            + (", một cơ sở là " + ",\\ ".join(f"${tex(sp.Matrix(v.T))}$" for v in basis) + "." if basis else "."))
    sol.answer_latex = (r"S\ \text{là không gian con},\ \dim S=" + str(dim)
                        + ((r",\ \text{cơ sở: }" + r",\,".join(col_tex(list(v)) for v in basis)) if basis else ""))
    sol.answer_text = f"S là không gian con, dim S = {dim}" + (f", cơ sở: {[list(v) for v in basis]}" if basis else "")
    _verify_subspace(sol, A, b, basis, True)
    return sol


def _subspace_span(vectors: List[sp.Matrix]) -> Solution:
    k, n = len(vectors), vectors[0].rows
    sol = Solution("subspace", problem_latex=r"S=\operatorname{span}\{" + ",".join(f"v_{{{i + 1}}}" for i in range(k)) + r"\}")
    sol.add("Đề bài", f"$S$ là tập sinh bởi {k} vector của $\\mathbb{{R}}^{{{n}}}$. $S$ có phải không gian con không? Tìm một cơ sở và số chiều.",
            ",\\;".join(rf"v_{{{i + 1}}}=" + col_tex(list(v)) for i, v in enumerate(vectors)))
    sol.add("Kết luận về không gian con",
            "Tập tất cả các tổ hợp tuyến tính $c_1v_1+\\dots+c_kv_k$ luôn chứa $0$ (lấy mọi $c_i=0$) và đóng kín với phép cộng và nhân vô hướng "
            "(tổng của hai tổ hợp tuyến tính, và bội của một tổ hợp tuyến tính, vẫn là tổ hợp tuyến tính). Vậy $S$ là không gian con của $\\mathbb{R}^n$.",
            r"\sum a_iv_i+\sum b_iv_i=\sum (a_i+b_i)v_i,\qquad k\sum a_iv_i=\sum (ka_i)v_i")
    sub = solve_independence(vectors)
    embed_steps(sol, sub)
    sol.answer_latex = sub.answer_latex.replace(r"\text{Hệ độc lập tuyến tính; }", r"S\ \text{là không gian con;}\ ")
    sol.answer_text = "S là không gian con; " + sub.answer_text
    _verify_span(sol, vectors, sub)
    return sol


def _verify_span(sol: Solution, vectors, sub: Solution) -> None:
    V = sp.Matrix.hstack(*vectors)
    sol.check("Số chiều khớp rank của hệ sinh (SymPy)", f"dim span = {V.rank()}" in sub.answer_text)


def _verify_subspace(sol: Solution, A, b, basis, is_subspace: bool) -> None:
    if not is_subspace:
        sol.check("0 ∉ S (SymPy: hệ vô nghiệm tại x = 0)", any(b[i] != 0 for i in range(A.rows)))
        return
    sol.check("Mỗi vector cơ sở thỏa Ax = 0", all((A * v).is_zero_matrix for v in basis))
    sol.check("dim S = n − rank A (SymPy)", len(basis) == A.cols - A.rank(), f"{len(basis)} = {A.cols} − {A.rank()}")
    sol.check("Số vector cơ sở khớp nullspace của SymPy", len(basis) == len(A.nullspace()))
    if basis:
        sol.check("Các vector cơ sở độc lập tuyến tính", sp.Matrix.hstack(*basis).rank() == len(basis))
