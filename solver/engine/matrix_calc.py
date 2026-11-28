"""Phép toán ma trận: cộng, trừ, nhân với số, tổ hợp tuyến tính, nhân ma trận, chuyển vị, lũy thừa.

Mọi phần tử của kết quả được tính và hiển thị từng bước bằng mã của dự án; SymPy/NumPy chỉ dùng trong `_verify*`.
"""
from __future__ import annotations

import numpy as np
import sympy as sp

from .core import InputError, Solution, mat_tex, mat_tex_str, paren, tex

OPS = ("add", "sub", "scale", "lincomb", "mul", "transpose", "power")
MAX_POWER = 6
MAX_POWER_DIM = 5
MAX_ENTRY_LINES = 36


def _need_same_size(A, B, what):
    if A.shape != B.shape:
        raise InputError(f"{what}: hai ma trận phải cùng kích thước; A là {A.rows}×{A.cols}, B là {B.rows}×{B.cols}.")


def _scalar_term(c, x) -> str:
    """Số hạng c·x dạng LaTeX, bọc ngoặc khi cần."""
    return f"{paren(c)}\\cdot {paren(x)}"


def _product_steps(sol: Solution, A: sp.Matrix, B: sp.Matrix, lname: str, rname: str, title: str):
    """Nhân A·B: hiện công thức từng phần tử rồi ma trận kết quả. Trả về ma trận tích."""
    m, n, p = A.rows, A.cols, B.cols
    C = sp.zeros(m, p)
    lines = []
    for i in range(m):
        for j in range(p):
            terms = [f"{paren(A[i, k])}\\cdot {paren(B[k, j])}" for k in range(n)]
            val = sum((A[i, k] * B[k, j] for k in range(n)), sp.Integer(0))
            C[i, j] = val
            lines.append(rf"c_{{{i + 1}{j + 1}}}&={' + '.join(terms)}={tex(val)}")
    if len(lines) > MAX_ENTRY_LINES:
        raise InputError(f"Kết quả quá lớn để trình bày từng phần tử (tối đa {MAX_ENTRY_LINES} phần tử).")
    sol.add(title,
            f"Mỗi phần tử $c_{{ij}}$ bằng tổng các tích của hàng $i$ của ${lname}$ với cột $j$ của ${rname}$: "
            f"$c_{{ij}}=\\sum_{{k=1}}^{{{n}}}a_{{ik}}b_{{kj}}$.",
            r"\begin{aligned}" + r" \\ ".join(lines) + r"\end{aligned}")
    return C


def solve_matrix_expression(A: sp.Matrix, B: sp.Matrix | None = None, op: str = "add", k=None, k2=None, power=None) -> Solution:
    if op not in OPS:
        raise InputError("Phép toán không hợp lệ.")
    two = op in ("add", "sub", "lincomb", "mul")
    if two and B is None:
        raise InputError("Phép toán này cần ma trận thứ hai B.")
    sol = Solution("matrix_expr")
    expr_tex = {"add": "A+B", "sub": "A-B", "scale": "kA", "lincomb": r"\alpha A+\beta B", "mul": "AB",
                "transpose": "A^{T}", "power": f"A^{{{power}}}"}[op]
    sol.problem_latex = expr_tex + r",\quad A=" + mat_tex(A) + (r",\ B=" + mat_tex(B) if two else "")
    given = r"A=" + mat_tex(A) + ((r",\qquad B=" + mat_tex(B)) if two else "")
    kk, kk2 = (sp.Rational(1) if k is None else k), (sp.Rational(1) if k2 is None else k2)

    if op in ("add", "sub"):
        _need_same_size(A, B, "Cộng/trừ ma trận")
        sg = "+" if op == "add" else "-"
        sol.add("Đề bài", f"Tính ${expr_tex}$ với hai ma trận cùng kích thước {A.rows}×{A.cols}.", given)
        sol.add("Quy tắc", f"Cộng/trừ ma trận thực hiện trên từng phần tử cùng vị trí: $c_{{ij}}=a_{{ij}}{sg}b_{{ij}}$.",
                rf"c_{{ij}}=a_{{ij}}{sg}b_{{ij}}")
        C = A + B if op == "add" else A - B
        rows = [[f"{paren(A[i, j])}{sg}{paren(B[i, j])}" for j in range(A.cols)] for i in range(A.rows)]
        sol.add("Tính từng phần tử", "Thay số vào từng vị trí rồi tính.", rf"{expr_tex}=" + mat_tex_str(rows), rf"{expr_tex}=" + mat_tex(C))
    elif op == "scale":
        if k is None:
            raise InputError("Chưa nhập số k.")
        sol.add("Đề bài", f"Tính $kA$ với $k={tex(kk)}$.", rf"k={tex(kk)},\qquad " + given)
        sol.add("Quy tắc", "Nhân một số với ma trận là nhân số đó với từng phần tử: $(kA)_{ij}=k\\,a_{ij}$.", r"(kA)_{ij}=k\,a_{ij}")
        C = kk * A
        rows = [[_scalar_term(kk, A[i, j]) for j in range(A.cols)] for i in range(A.rows)]
        sol.add("Tính từng phần tử", "Nhân $k$ với từng phần tử của $A$.", r"kA=" + mat_tex_str(rows), r"kA=" + mat_tex(C))
    elif op == "lincomb":
        _need_same_size(A, B, "Tổ hợp tuyến tính")
        sol.add("Đề bài", f"Tính $\\alpha A+\\beta B$ với $\\alpha={tex(kk)}$, $\\beta={tex(kk2)}$.", rf"\alpha={tex(kk)},\ \beta={tex(kk2)},\qquad " + given)
        sol.add("Quy tắc", "Nhân từng ma trận với số tương ứng rồi cộng từng phần tử: $(\\alpha A+\\beta B)_{ij}=\\alpha a_{ij}+\\beta b_{ij}$.",
                r"(\alpha A+\beta B)_{ij}=\alpha a_{ij}+\beta b_{ij}")
        C = kk * A + kk2 * B
        rows = [[f"{_scalar_term(kk, A[i, j])} + {_scalar_term(kk2, B[i, j])}" for j in range(A.cols)] for i in range(A.rows)]
        sol.add("Tính từng phần tử", "Thay số rồi tính.", r"\alpha A+\beta B=" + mat_tex_str(rows), r"\alpha A+\beta B=" + mat_tex(C))
    elif op == "mul":
        sol.add("Đề bài", f"Tính $AB$ với $A$ cỡ {A.rows}×{A.cols} và $B$ cỡ {B.rows}×{B.cols}.", given)
        if A.cols != B.rows:
            raise InputError(f"Không nhân được: số cột của A ({A.cols}) phải bằng số hàng của B ({B.rows}).")
        sol.add("Điều kiện nhân", f"Số cột của $A$ ({A.cols}) bằng số hàng của $B$ ({B.rows}) nên nhân được; tích $AB$ có cỡ {A.rows}×{B.cols}.",
                rf"({A.rows}\times {A.cols})\cdot({B.rows}\times {B.cols})\to {A.rows}\times {B.cols}")
        C = _product_steps(sol, A, B, "A", "B", "Tính từng phần tử của $AB$")
        sol.add("Ma trận tích", "Ghép các phần tử $c_{ij}$ vừa tính:", r"AB=" + mat_tex(C))
    elif op == "transpose":
        sol.add("Đề bài", f"Tìm ma trận chuyển vị của ma trận cỡ {A.rows}×{A.cols}.", r"A=" + mat_tex(A))
        sol.add("Quy tắc", "Ma trận chuyển vị $A^{T}$ nhận được bằng cách viết các hàng của $A$ thành các cột: $(A^{T})_{ij}=a_{ji}$.", r"(A^{T})_{ij}=a_{ji}")
        C = A.T
        sol.add("Kết quả", f"$A^{{T}}$ có cỡ {C.rows}×{C.cols}.", r"A^{T}=" + mat_tex(C))
    else:  # power
        if A.rows != A.cols:
            raise InputError("Chỉ lũy thừa được ma trận vuông.")
        if power is None or int(power) < 0 or int(power) > MAX_POWER:
            raise InputError(f"Số mũ phải là số nguyên từ 0 đến {MAX_POWER}.")
        if A.rows > MAX_POWER_DIM:
            raise InputError(f"Lũy thừa chỉ hỗ trợ ma trận cấp tối đa {MAX_POWER_DIM}.")
        e = int(power)
        sol.add("Đề bài", f"Tính $A^{{{e}}}$ với $A$ vuông cấp {A.rows}.", r"A=" + mat_tex(A))
        if e == 0:
            C = sp.eye(A.rows)
            sol.add("Quy ước", "$A^{0}=I$ (ma trận đơn vị cùng cấp).", r"A^{0}=I=" + mat_tex(C))
        elif e == 1:
            C = A.copy()
            sol.add("Kết quả", "$A^{1}=A$.", r"A^{1}=" + mat_tex(C))
        else:
            C = A.copy()
            sol.add("Phương pháp", f"$A^{{{e}}}=A\\cdot A\\cdots A$ ({e} thừa số): tính lần lượt $A^2=A\\cdot A$, $A^3=A^2\\cdot A$, …",
                    rf"A^{{j}}=A^{{j-1}}\cdot A,\quad j=2,\dots,{e}")
            for j in range(2, e + 1):
                prev = C
                C = _product_steps(sol, prev, A, f"A^{{{j - 1}}}", "A", f"Tính $A^{{{j}}}=A^{{{j - 1}}}\\cdot A$")
                sol.add(f"Ma trận $A^{{{j}}}$", "", rf"A^{{{j}}}=" + mat_tex(C))
    sol.answer_latex = r"\text{Kết quả: }" + mat_tex(C)
    sol.answer_text = f"Kết quả = {C.tolist()}"
    _verify_matrix_expression(sol, A, B, op, kk, kk2, power, C)
    return sol


def _verify_matrix_expression(sol: Solution, A, B, op, k, k2, power, C) -> None:
    ref = {"add": lambda: A + B if B is not None else None, "sub": lambda: A - B if B is not None else None,
           "scale": lambda: k * A, "lincomb": lambda: k * A + k2 * B if B is not None else None,
           "mul": lambda: A * B if B is not None else None, "transpose": lambda: A.T,
           "power": lambda: A ** int(power) if power is not None else None}[op]()
    sol.check("Đối chiếu với SymPy (phép toán ma trận)", (C - ref).is_zero_matrix)

    def f(M):
        return np.array(M.tolist(), dtype=float)
    npref = {"add": lambda: f(A) + f(B) if B is not None else None, "sub": lambda: f(A) - f(B) if B is not None else None,
             "scale": lambda: float(k) * f(A), "lincomb": lambda: float(k) * f(A) + float(k2) * f(B) if B is not None else None,
             "mul": lambda: f(A) @ f(B) if B is not None else None, "transpose": lambda: f(A).T,
             "power": lambda: np.linalg.matrix_power(f(A), int(power)) if power is not None else None}[op]()
    sol.check("Đối chiếu với NumPy", np.allclose(f(C), npref, atol=1e-8))
    if op == "mul":
        sol.check("Tính chất (AB)ᵀ = BᵀAᵀ", (C.T - B.T * A.T).is_zero_matrix)
    if op == "transpose":
        sol.check("(Aᵀ)ᵀ = A", (C.T - A).is_zero_matrix)
