"""Giải và biện luận hệ phương trình tuyến tính chứa một tham số t (hệ số là đa thức theo t).

Thuật toán (tự lập trình, có trình bày):
 1. Khử Gauss không chia (phân số tự do): với pivot hằng thì trừ bội của hàng pivot; với pivot chứa t thì nhân hàng bị khử với pivot
    ("giả sử pivot ≠ 0"). Ghi lại các đa thức pivot p_k(t) và các vế phải q_i(t) của hàng 0 = q_i.
 2. Giá trị đặc biệt = nghiệm thực của mọi p_k(t) và q_i(t) (giải bằng `solve_poly_equation`). Ngoài các giá trị này mọi phép khử đều
    hợp lệ nên hệ có cùng hạng và cùng dạng nghiệm ("trường hợp tổng quát").
 3. Mỗi giá trị đặc biệt được thế vào hệ và giải riêng bằng Gauss–Jordan số; chỉ liệt kê như một trường hợp riêng nếu làm đổi hạng
    hoặc làm một mẫu số của nghiệm tổng quát bằng 0.
SymPy chỉ dùng cho số học đa thức (expand, cancel) và trong `_verify*`.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

import sympy as sp

from .core import InputError, Solution, Step, mat_tex, paren, tex
from .polyroots import solve_poly_equation
from .rowops import op_add_tex, op_swap_tex, reduce_matrix
from .systems import solve_system, system_tex

MAX_UNKNOWNS = 4
MAX_EQUATIONS = 5


def _zero(x) -> bool:
    return sp.expand(x) == 0


def _const(x, t) -> bool:
    return t not in sp.expand(x).free_symbols


def _deg(x, t) -> int:
    return -1 if _zero(x) else sp.Poly(sp.expand(x), t).degree()


def _lin_op(i: int, r: int, p, a) -> str:
    """R_i ← p·R_i − a·R_r (p chứa tham số)."""
    neg = a.could_extract_minus_sign() if hasattr(a, "could_extract_minus_sign") else False
    mag = -a if neg else a
    return rf"R_{{{i + 1}}} \to {paren(p)}R_{{{i + 1}}} {'+' if neg else '-'} {paren(mag)}R_{{{r + 1}}}"


def _rank_pair(A0: sp.Matrix, b0: sp.Matrix) -> Tuple[int, int]:
    """(rank A, rank [A|b]) bằng biến đổi sơ cấp tự lập trình (không hiển thị bước)."""
    tmp = Solution("tmp")
    _, pa = reduce_matrix(tmp, A0, aug=0, reduced=False, normalize=False)
    _, pab = reduce_matrix(tmp, A0.row_join(b0), aug=0, reduced=False, normalize=False)
    return len(pa), len(pab)


def tex_cond(sp_list, tt: str) -> str:
    """Điều kiện của trường hợp tổng quát, dạng LaTeX nội tuyến."""
    if not sp_list:
        return f"mọi ${tt}$"
    return rf"${tt}\notin\left\{{" + ",\\,".join(tex(v) for v in sp_list) + r"\right\}$"


def solve_parametric_system(A: sp.Matrix, b: sp.Matrix, names: List[str], t: sp.Symbol) -> Solution:
    m, n = A.shape
    if n > MAX_UNKNOWNS or m > MAX_EQUATIONS:
        raise InputError(f"Biện luận hệ có tham số hỗ trợ tối đa {MAX_EQUATIONS} phương trình và {MAX_UNKNOWNS} ẩn.")
    X = [sp.Symbol(s) for s in names]
    tt = tex(t)
    sol = Solution("parametric", problem_latex=system_tex(A, b, X))
    sol.add("Đề bài", f"Giải và biện luận hệ gồm {m} phương trình, {n} ẩn theo tham số ${tt}$.", system_tex(A, b, X))
    M = A.row_join(b).applyfunc(sp.expand)
    sol.add("Ma trận mở rộng", f"Hệ số chứa tham số ${tt}$. Ma trận mở rộng:", r"\overline{A}=" + mat_tex(M, aug=1))
    sol.add("Phương pháp",
            f"Khử Gauss, giữ các phần tử là đa thức theo ${tt}$. Khi pivot là hằng số khác 0 thì trừ bội của hàng pivot; khi pivot chứa ${tt}$ "
            f"thì nhân hàng bị khử với pivot (phép này chỉ hợp lệ nếu pivot ≠ 0, nên các giá trị của ${tt}$ làm pivot bằng 0 sẽ được xét riêng ở sau).")

    # ---- 1. khử Gauss không chia
    r = 0
    pivots: List[Tuple[int, int, sp.Expr]] = []
    for c in range(n):
        if r >= m:
            break
        cand = [i for i in range(r, m) if not _zero(M[i, c])]
        if not cand:
            continue
        pick = min(cand, key=lambda i: (0 if _const(M[i, c], t) else 1, _deg(M[i, c], t), len(sp.Add.make_args(sp.expand(M[i, c])))))
        if pick != r:
            M.row_swap(r, pick)
            sol.add("Đổi chỗ hai hàng", f"Đưa phần tử đơn giản nhất của cột {c + 1} lên vị trí pivot $({r + 1},{c + 1})$.",
                    op_swap_tex(r, pick), mat_tex(M, aug=1))
        p = M[r, c]
        ops = []
        for i in range(r + 1, m):
            a = M[i, c]
            if _zero(a):
                continue
            if _const(p, t):
                f = sp.expand(a / p)
                M[i, :] = (M[i, :] - f * M[r, :]).applyfunc(sp.expand)
                ops.append(op_add_tex(i, r, f))
            else:
                M[i, :] = (p * M[i, :] - a * M[r, :]).applyfunc(sp.expand)
                ops.append(_lin_op(i, r, p, a))
        note = "" if _const(p, t) else f" Pivot $a_{{{r + 1}{c + 1}}}={tex(p)}$ chứa ${tt}$: giả sử $a_{{{r + 1}{c + 1}}}\\neq 0$ (xét riêng sau)."
        if ops:
            sol.add(f"Khử các phần tử dưới pivot ở cột {c + 1}",
                    f"Dùng pivot $a_{{{r + 1}{c + 1}}}={tex(p)}$ để triệt tiêu các phần tử bên dưới trong cột {c + 1}." + note,
                    r",\; ".join(ops), mat_tex(M, aug=1))
        pivots.append((r, c, p))
        r += 1
    pivot_cols = [c for _, c, _ in pivots]
    free_cols = [c for c in range(n) if c not in pivot_cols]
    q_rows = [(i, M[i, n]) for i in range(r, m)]
    generic_incons = any(not _zero(q) for _, q in q_rows)
    rank_gen = len(pivots)
    cls_gen = (rank_gen, rank_gen + (1 if generic_incons else 0))
    sol.add("Dạng bậc thang theo tham số",
            f"Hạng của ma trận hệ số (khi các pivot khác 0) là $r={rank_gen}$, số ẩn $n={n}$."
            + (" Các hàng cuối có dạng $0=q(t)$ với $q$ dưới đây." if q_rows else ""),
            r"\overline{A}\sim" + mat_tex(M, aug=1))

    # ---- 2. các điều kiện và giá trị đặc biệt
    conds: List[Tuple[str, sp.Expr]] = []
    for k, (_, _, p) in enumerate(pivots, start=1):
        if not _const(p, t):
            conds.append((rf"\text{{pivot }}{k}", sp.expand(p)))
    for i, q in q_rows:
        if not _zero(q) and not _const(q, t):
            conds.append((rf"\text{{vế phải hàng }}{i + 1}", sp.expand(q)))
    lines = [rf"{lab}:\ {tex(poly)}" for lab, poly in conds]
    if conds:
        sol.add("Các biểu thức quyết định",
                f"Phép khử hợp lệ khi mọi pivot chứa ${tt}$ khác 0. Hệ có thể đổi dạng chỉ khi một trong các đa thức sau bằng 0 "
                f"(pivot bằng 0 hoặc vế phải của hàng $0=q$ bằng 0):", *lines)
    else:
        sol.add("Các biểu thức quyết định", f"Mọi pivot đều là hằng số khác 0 và các vế phải của hàng $0=q$ không phụ thuộc ${tt}$: "
                                           "không có giá trị đặc biệt của tham số.")
    roots: Dict[sp.Expr, None] = {}
    complex_note = False
    seen: List[sp.Expr] = []
    for lab, poly in conds:
        mon = sp.expand(poly / sp.Poly(poly, t).LC())
        if any(sp.expand(mon - s) == 0 for s in seen):
            continue
        seen.append(mon)
        real, cplx, ok, _ = solve_poly_equation(sol, poly, t, rf"{tex(poly)}")
        if not ok:
            sol.warnings.append("Một đa thức quyết định không có nghiệm hữu tỉ và không tách được thành thừa số bậc ≤ 2: ngoài phạm vi lời giải chính xác.")
            sol.answer_text = "Ngoài phạm vi: không tìm được các giá trị đặc biệt của tham số bằng các phương pháp đã trình bày"
            sol.answer_latex = r"\text{Ngoài phạm vi lời giải chính xác}"
            return sol
        for rt, _m in real:
            roots[rt] = None
        complex_note |= bool(cplx)
    cand_vals = sorted(roots, key=lambda x: float(sp.N(x)))
    if complex_note:
        sol.add("Nghiệm phức", f"Các nghiệm không thực của đa thức không phải giá trị của tham số thực ${tt}$ nên bị loại.")
    if cand_vals:
        sol.add("Các giá trị cần xét riêng", f"Các giá trị thực của ${tt}$ làm một pivot hoặc một vế phải bằng 0:",
                rf"{tt}\in\left\{{" + ",\\,".join(tex(v) for v in cand_vals) + r"\right\}")

    # ---- 3. nghiệm trường hợp tổng quát
    gen_sol: Dict[int, sp.Expr] = {}
    free_syms = {c: sp.Symbol(f"u_{k + 1}") for k, c in enumerate(free_cols)}
    dens: List[sp.Expr] = []
    if not generic_incons:
        for c, s in free_syms.items():
            gen_sol[c] = s
        for (i, c, p) in reversed(pivots):
            rest = sum((M[i, j] * gen_sol[j] for j in range(c + 1, n) if j in gen_sol), sp.Integer(0))
            val = sp.cancel((M[i, n] - rest) / M[i, c])
            gen_sol[c] = val
            den = sp.fraction(sp.cancel(val))[1]
            if t in sp.expand(den).free_symbols:
                dens.append(sp.expand(den))

    def defined(t0) -> bool:
        return all(sp.simplify(d.subs(t, t0)) != 0 for d in dens)

    # ---- phân loại các giá trị đặc biệt: trường hợp riêng hay không
    special: List[Tuple[sp.Expr, Tuple[int, int]]] = []
    not_special: List[sp.Expr] = []
    for v in cand_vals:
        A0, b0 = A.subs(t, v).applyfunc(sp.simplify), b.subs(t, v).applyfunc(sp.simplify)
        cls = _rank_pair(A0, b0)
        if cls != cls_gen or not defined(v):
            special.append((v, cls))
        else:
            not_special.append(v)
    sp_list = [v for v, _ in special]
    if not_special:
        sol.add("Giá trị không làm đổi kết luận",
                f"Các giá trị ${tt}=" + ",\\,".join(tex(v) for v in not_special) + "$ làm một pivot hoặc vế phải bằng 0 nhưng hạng không đổi và nghiệm tổng quát "
                "vẫn xác định, nên không phải trường hợp riêng.")

    # trình bày trường hợp tổng quát
    if generic_incons:
        gen_kind = "vô nghiệm"
        sol.add(f"Trường hợp tổng quát ({tex_cond(sp_list, tt)})",
                "Hàng $0=q$ có vế phải khác 0 nên $\\operatorname{rank}A<\\operatorname{rank}\\overline{A}$: hệ **vô nghiệm**.")
    else:
        eqs = r"\left\{\begin{aligned}" + r" \\ ".join(f"{tex(X[j])} &= {tex(gen_sol[j])}" for j in range(n)) + r"\end{aligned}\right."
        if free_cols:
            gen_kind = f"vô số nghiệm ({len(free_cols)} tham số)"
            sol.add(f"Trường hợp tổng quát ({tex_cond(sp_list, tt)})",
                    f"Các pivot khác 0 nên $\\operatorname{{rank}}A=\\operatorname{{rank}}\\overline{{A}}={rank_gen}<n={n}$: hệ **có vô số nghiệm** phụ thuộc "
                    f"{len(free_cols)} tham số tự do ({', '.join(tex(free_syms[c]) for c in free_cols)}). Giải ngược từ hàng cuối lên:", eqs)
        else:
            gen_kind = "nghiệm duy nhất"
            sol.add(f"Trường hợp tổng quát ({tex_cond(sp_list, tt)})",
                    f"Các pivot khác 0 nên $\\operatorname{{rank}}A=\\operatorname{{rank}}\\overline{{A}}=n={n}$: hệ có **nghiệm duy nhất**. Giải ngược từ hàng cuối lên:", eqs)

    # ---- 4. từng trường hợp đặc biệt
    case_texts: List[Tuple[sp.Expr, str]] = []
    sub_checks: List[bool] = []
    for v, cls in special:
        A0, b0 = A.subs(t, v).applyfunc(sp.simplify), b.subs(t, v).applyfunc(sp.simplify)
        sol.add(f"Trường hợp ${tt}={tex(v)}$", f"Thế ${tt}={tex(v)}$ vào hệ và giải bằng biến đổi sơ cấp.",
                r"\overline{A}=" + mat_tex(A0.row_join(b0), aug=1))
        sub = solve_system(A0, b0, "gauss", names)
        for st in sub.steps[2:]:  # bỏ "Đề bài" và "Viết dưới dạng ma trận" (đã nêu ở trên)
            sol.steps.append(Step(f"(${tt}={tex(v)}$) " + st.title, st.explanation, list(st.latex)))
        sub_checks.append(sub.verified)
        case_texts.append((v, sub.answer_text))
    rest = "Mọi" if not sp_list else "Các giá trị còn lại của"
    sol.add("Kết luận biện luận", "Tổng hợp các trường hợp:",
            *([rf"{tt}={tex(v)}\ \Rightarrow\ \text{{{txt}}}" for v, txt in case_texts]
              + [rf"\text{{{rest}}}\ {tt}\ \Rightarrow\ \text{{{gen_kind}}}"]))
    lines = [rf"{tt}={tex(v)}:\ \text{{{txt}}}" for v, txt in case_texts] + [rf"\text{{{'Mọi' if not sp_list else 'Còn lại'}}}\ {tt}:\ \text{{{gen_kind}}}"]
    sol.answer_latex = r"\begin{cases}" + r" \\ ".join(lines) + r"\end{cases}"
    parts = [f"{tt} = {v}: {txt}" for v, txt in case_texts] + [("Mọi " if not sp_list else "Còn lại ") + f"{tt}: {gen_kind}"]
    sol.answer_text = "; ".join(parts)
    sol.__dict__["_par"] = (A, b, X, t, M, gen_sol, free_syms, generic_incons, cls_gen, special, cand_vals, dens, sub_checks)
    _verify_parametric(sol)
    return sol


def _verify_parametric(sol: Solution) -> None:
    A, b, X, t, M, gen_sol, free_syms, incons, cls_gen, special, cands, dens, sub_checks = sol.__dict__["_par"]
    m, n = A.shape
    sp_vals = [v for v, _ in special]
    if not incons:
        x = sp.Matrix([gen_sol[j] for j in range(n)])
        res = (A * x - b).applyfunc(sp.cancel)
        sol.check("Thế nghiệm tổng quát vào hệ: A(t)·x − b = 0 (đồng nhất theo tham số)", res.is_zero_matrix)
    sol.check("Mỗi trường hợp đặc biệt được giải và kiểm chứng riêng", all(sub_checks))
    # lấy mẫu: dạng nghiệm tại các giá trị tham số cụ thể phải khớp dự đoán
    samples = [sp.Integer(k) for k in range(-4, 5)] + [sp.Rational(1, 2), sp.Rational(-3, 2), sp.Rational(5, 3)] + sp_vals
    ok_cls, ok_val = True, True
    for s in samples:
        A0, b0 = A.subs(t, s).applyfunc(sp.simplify), b.subs(t, s).applyfunc(sp.simplify)
        rA, rAb = A0.rank(), A0.row_join(b0).rank()
        if any(sp.simplify(s - v) == 0 for v in sp_vals):
            expected = next(c for v, c in special if sp.simplify(s - v) == 0)
        else:
            expected = cls_gen
        ok_cls &= (rA, rAb) == expected
        if not incons and expected == cls_gen and not any(sp.simplify(s - v) == 0 for v in sp_vals):
            sub_map = {t: s}
            sub_map.update({u: sp.Rational(k + 2, 3) for k, u in enumerate(free_syms.values())})
            xs = sp.Matrix([gen_sol[j].subs(sub_map) for j in range(n)])
            ok_val &= (A0 * xs - b0).applyfunc(sp.simplify).is_zero_matrix
    sol.check(f"Lấy mẫu {len(samples)} giá trị tham số: hạng khớp dự đoán của biện luận", ok_cls)
    if not incons:
        sol.check("Lấy mẫu: nghiệm tổng quát thỏa hệ tại các giá trị tham số thường", ok_val)
    if m == n:  # hệ vuông: mọi nghiệm thực của det A(t) phải được xét (hoặc không làm đổi kết luận)
        det = sp.Poly(A.det(), t) if A.det() != 0 else None
        if det is not None and det.degree() >= 1:
            ok_det = True
            for rt in sp.roots(det, filter="R").keys():
                A0, b0 = A.subs(t, rt).applyfunc(sp.simplify), b.subs(t, rt).applyfunc(sp.simplify)
                pair = (A0.rank(), A0.row_join(b0).rank())
                if pair != cls_gen:
                    ok_det &= any(sp.simplify(rt - v) == 0 for v in sp_vals)
            sol.check("Mọi nghiệm thực của det A(t) làm đổi dạng nghiệm đều được xét riêng", ok_det)
