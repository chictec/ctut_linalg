"""Giải phương trình đa thức một biến (hệ số hữu tỉ) từng bước, dùng chung cho trị riêng và biện luận tham số.

Phương pháp (tự lập trình, có trình bày): nghiệm 0, định lý nghiệm hữu tỉ + sơ đồ Horner, tách đa thức monic bậc 4
thành hai tam thức bậc hai hệ số nguyên, công thức nghiệm bậc hai. Thư viện chỉ dùng cho số học hữu tỉ và rút gọn căn thức.
Phạm vi chính xác: mọi nghiệm hữu tỉ và các cặp nghiệm của tam thức bậc hai (vô tỉ hoặc phức); bậc tối đa 4.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Tuple

import sympy as sp

from .core import Solution, paren, tex

MAX_CANDIDATES = 400
MAX_SHOWN = 24


def _add(sol: Solution, var: sp.Symbol, *args) -> None:
    """Ghi một bước; mọi ký hiệu \\lambda trong văn bản được thay bằng tên biến thực tế (λ, m, t…)."""
    vt = tex(var)
    sol.add(*[a.replace(r"\lambda", vt) if isinstance(a, str) else a for a in args])


# ------------------------------------------------------------------ tiện ích đa thức (số nguyên)
def _normalize(coeffs) -> List[int]:
    """Hệ số hữu tỉ (cao → thấp) → hệ số nguyên, ước chung lớn nhất 1, hệ số bậc cao dương."""
    rats = [sp.Rational(c) for c in coeffs]
    l = sp.ilcm(*[r.q for r in rats])
    ints = [int(r * l) for r in rats]
    g = 0
    for c in ints:
        g = math.gcd(g, abs(c))
    ints = [c // g for c in ints]
    return [-c for c in ints] if ints[0] < 0 else ints


def _poly_tex(coeffs, var) -> str:
    return tex(sum(sp.Integer(c) * var ** (len(coeffs) - 1 - i) for i, c in enumerate(coeffs)))


def _divisors(n: int) -> List[int]:
    n = abs(n)
    out = set()
    for d in range(1, math.isqrt(n) + 1):
        if n % d == 0:
            out.update((d, n // d))
    return sorted(out)


def _horner(coeffs, r) -> List[sp.Rational]:
    """Sơ đồ Horner: kết quả [b0, ..., b_{n-1}, dư] khi chia đa thức cho (λ − r)."""
    out = [sp.Rational(coeffs[0])]
    for c in coeffs[1:]:
        out.append(sp.Rational(c) + r * out[-1])
    return out


def _horner_tex(coeffs, r, out) -> str:
    cols = "c|" + "r" * len(coeffs)
    first = " & " + " & ".join(tex(sp.Integer(c)) for c in coeffs)
    mid = tex(r) + " & & " + " & ".join(tex(r * b) for b in out[:-1])
    last = r"\hline & " + " & ".join(tex(b) for b in out)
    return r"\begin{array}{" + cols + "}" + first + r" \\ " + mid + r" \\ " + last + r"\end{array}"


def _rational_root_step(sol: Solution, cur: List[int], var: sp.Symbol) -> Optional[Tuple[sp.Rational, List[int]]]:
    """Tìm một nghiệm hữu tỉ của đa thức hệ số nguyên `cur` (cao → thấp, hệ số tự do khác 0). None nếu không có."""
    a0, an = cur[-1], cur[0]
    n = len(cur) - 1
    if abs(a0) > 10 ** 9:
        return None
    cands = sorted({sp.Rational(s * p, q) for p in _divisors(a0) for q in _divisors(an) for s in (1, -1)},
                   key=lambda x: (abs(x), -x))
    if len(cands) > MAX_CANDIDATES:
        return None
    tested, hit = [], None
    for r in cands:
        out = _horner(cur, r)
        tested.append((r, out[-1]))
        if out[-1] == 0:
            hit = (r, out)
            break
    qtex = rf"q(\lambda)={_poly_tex(cur, var)}"
    shown = tested if len(tested) <= MAX_SHOWN else tested[-MAX_SHOWN:]
    prefix = r"\ldots,\; " if len(tested) > MAX_SHOWN else ""
    vals = prefix + r",\; ".join(rf"q({tex(r)})={tex(v)}" for r, v in shown)
    if hit is None:
        _add(sol, var, "Tìm nghiệm hữu tỉ: không có",
                f"Nghiệm hữu tỉ $p/q$ của đa thức hệ số nguyên có $p$ là ước của hệ số tự do $a_0={a0}$ và $q$ là ước của hệ số bậc cao "
                f"$a_n={an}$: có {len(cands)} giá trị cần thử. Tính $q(r)$ bằng sơ đồ Horner cho từng giá trị, tất cả đều khác 0.",
                qtex, vals)
        return None
    r, out = hit
    quotient = _normalize(out[:-1])
    _add(sol, var, f"Tìm nghiệm hữu tỉ: $\\lambda={tex(r)}$",
            f"Nghiệm hữu tỉ $p/q$ của đa thức hệ số nguyên có $p$ là ước của hệ số tự do $a_0={a0}$ và $q$ là ước của hệ số bậc cao "
            f"$a_n={an}$. Thử lần lượt các giá trị (từ nhỏ đến lớn theo giá trị tuyệt đối) bằng sơ đồ Horner cho đến khi số dư bằng 0: "
            f"$\\lambda={tex(r)}$ là nghiệm.",
            qtex, vals)
    _add(sol, var, f"Chia đa thức cho $(\\lambda-{paren(r)})$ (sơ đồ Horner)",
            f"Hàng cuối của sơ đồ cho các hệ số của đa thức thương (bậc {n - 1}); số dư cuối bằng 0. "
            "Tiếp tục tìm nghiệm của đa thức thương.",
            _horner_tex(cur, r, out), rf"q(\lambda)=(\lambda-{paren(r)})\cdot\left({_poly_tex(quotient, var)}\right)")
    return r, quotient


def _split_quartic_step(sol: Solution, c: List[int], var: sp.Symbol) -> Optional[List[Tuple[int, int, int]]]:
    """Tách đa thức monic bậc 4 hệ số nguyên thành hai tam thức bậc hai hệ số nguyên (nếu có)."""
    if c[0] != 1 or c[4] == 0 or abs(c[4]) > 10 ** 9:
        return None
    a3, a2, a1, a0 = c[1], c[2], c[3], c[4]
    found = None
    for q in sorted({s * d for d in _divisors(a0) for s in (1, -1)}):
        s_ = a0 // q if a0 % q == 0 else None
        if s_ is None or q > s_:
            continue
        if s_ != q:
            num = a1 - q * a3
            if num % (s_ - q):
                continue
            p = num // (s_ - q)
            r = a3 - p
            if q + s_ + p * r == a2:
                found = (p, q, r, s_)
                break
        else:
            if a1 != q * a3:
                continue
            disc = a3 * a3 - 4 * (a2 - 2 * q)
            if disc < 0 or math.isqrt(disc) ** 2 != disc:
                continue
            p2 = a3 + math.isqrt(disc)
            if p2 % 2:
                continue
            p = p2 // 2
            r = a3 - p
            if p * r == a2 - 2 * q:
                found = (p, q, r, s_)
                break
    if found is None:
        _add(sol, var, "Không tách được đa thức bậc 4",
                "Đa thức không có nghiệm hữu tỉ và không tách được thành tích hai tam thức bậc hai hệ số nguyên "
                "$(\\lambda^2+p\\lambda+q)(\\lambda^2+r\\lambda+s)$ bằng cách đồng nhất hệ số.", rf"q(\lambda)={_poly_tex(c, var)}")
        return None
    p, q, r, s_ = found
    _add(sol, var, "Tách đa thức bậc 4 thành hai tam thức bậc hai",
            "Không có nghiệm hữu tỉ, thử tách $q(\\lambda)=(\\lambda^2+p\\lambda+q)(\\lambda^2+r\\lambda+s)$ với $p,q,r,s$ nguyên. "
            "Đồng nhất hệ số các lũy thừa của $\\lambda$ (thử các ước của hệ số tự do cho $qs$):",
            rf"p+r={a3},\quad q+s+pr={a2},\quad ps+qr={a1},\quad qs={a0}",
            rf"p={p},\; q={q},\; r={r},\; s={s_}\ \Rightarrow\ q(\lambda)=(\lambda^2{p:+d}\lambda{q:+d})(\lambda^2{r:+d}\lambda{s_:+d})")
    return [(1, p, q), (1, r, s_)]


def _quadratic_step(sol: Solution, a: int, b: int, c: int, roots: Dict[sp.Expr, int], var: sp.Symbol) -> bool:
    """Giải $a\\lambda^2+b\\lambda+c=0$ bằng công thức nghiệm; trả về True nếu tam thức bất khả quy trên Q."""
    D = b * b - 4 * a * c
    poly = _poly_tex([a, b, c], var)
    if D > 0:
        sq = sp.sqrt(D)
        r1, r2 = sp.expand((-b + sq) / (2 * a)), sp.expand((-b - sq) / (2 * a))
        kind = "hai nghiệm thực phân biệt"
        if sq.is_Integer:
            kind += " (hữu tỉ vì $\\Delta$ là số chính phương)"
        roots[r1] = roots.get(r1, 0) + 1
        roots[r2] = roots.get(r2, 0) + 1
        _add(sol, var, f"Giải ${poly}=0$ bằng công thức nghiệm bậc hai",
                f"$\\Delta=b^2-4ac={b}^2-4\\cdot{paren(a)}\\cdot{paren(c)}={D}>0$: {kind}.",
                rf"\lambda_{{1,2}}=\frac{{-b\pm\sqrt{{\Delta}}}}{{2a}}=\frac{{{tex(sp.Integer(-b))}\pm\sqrt{{{D}}}}}{{{2 * a}}}",
                rf"\lambda_1={tex(r1)},\quad \lambda_2={tex(r2)}")
        return not sq.is_Integer
    if D == 0:
        r = sp.Rational(-b, 2 * a)
        roots[r] = roots.get(r, 0) + 2
        _add(sol, var, f"Giải ${poly}=0$ bằng công thức nghiệm bậc hai",
                f"$\\Delta=b^2-4ac={D}=0$: nghiệm kép $\\lambda=-b/(2a)$.", rf"\lambda_1=\lambda_2={tex(r)}")
        return False
    sq = sp.sqrt(-D)
    r1, r2 = sp.expand((-b + sp.I * sq) / (2 * a)), sp.expand((-b - sp.I * sq) / (2 * a))
    roots[r1] = roots.get(r1, 0) + 1
    roots[r2] = roots.get(r2, 0) + 1
    _add(sol, var, f"Giải ${poly}=0$ bằng công thức nghiệm bậc hai",
            f"$\\Delta=b^2-4ac={b}^2-4\\cdot{paren(a)}\\cdot{paren(c)}={D}<0$: phương trình có hai nghiệm phức không thực (liên hợp).",
            rf"\lambda_{{1,2}}=\frac{{-b\pm i\sqrt{{-\Delta}}}}{{2a}}",
            rf"\lambda_1={tex(r1)},\quad \lambda_2={tex(r2)}")
    return True


def solve_poly_equation(sol: Solution, p: sp.Expr, var: sp.Symbol, label: str = r"p(\lambda)"):
    """Tìm nghiệm của p(var)=0 từng bước (p hệ số hữu tỉ). Trả về (nghiệm thực [(r,m)], nghiệm phức [(r,m)], trong_phạm_vi, dạng phân tích LaTeX)."""
    ints = _normalize(sp.Poly(p, var).all_coeffs())
    _add(sol, var, "Đưa phương trình về hệ số nguyên",
            f"Nhân hai vế của ${label}=0$ với một số khác 0 (để các hệ số nguyên, hệ số bậc cao dương); tập nghiệm không đổi.",
            rf"q(\lambda)={_poly_tex(ints, var)}=0")
    roots: Dict[sp.Expr, int] = {}
    quads: Dict[Tuple[int, int, int], int] = {}
    cur = ints
    zeros = 0
    while len(cur) > 1 and cur[-1] == 0:
        cur = cur[:-1]
        zeros += 1
    if zeros:
        roots[sp.Integer(0)] = zeros
        _add(sol, var, "Nghiệm $\\lambda=0$",
                f"Hệ số tự do bằng 0 nên đặt $\\lambda$ làm nhân tử chung: $\\lambda=0$ là nghiệm bội {zeros}.",
                rf"q(\lambda)=\lambda^{{{zeros}}}\cdot\left({_poly_tex(cur, var)}\right)" if len(cur) > 1 else rf"q(\lambda)=\lambda^{{{zeros}}}")
    while len(cur) - 1 >= 3:
        hit = _rational_root_step(sol, cur, var)
        if hit is None:
            break
        r, cur = hit
        roots[r] = roots.get(r, 0) + 1
    deg = len(cur) - 1
    pending: List[Tuple[int, int, int]] = []
    if deg >= 3:
        split = _split_quartic_step(sol, cur, var) if deg == 4 else None
        if split is None:
            if deg == 3:
                _add(sol, var, "Không phân tích được", "Đa thức bậc 3 không có nghiệm hữu tỉ nên không có nghiệm biểu diễn đơn giản bằng căn bậc hai.",
                        rf"q(\lambda)={_poly_tex(cur, var)}")
            return [], [], False, ""
        pending = split
    elif deg == 2:
        pending = [tuple(cur)]
    elif deg == 1:
        r = sp.Rational(-cur[1], cur[0])
        roots[r] = roots.get(r, 0) + 1
        _add(sol, var, "Nghiệm của đa thức bậc nhất", "Đa thức còn lại bậc 1.", rf"{_poly_tex(cur, var)}=0\Rightarrow\lambda={tex(r)}")
    for a, b, c in pending:
        if _quadratic_step(sol, a, b, c, roots, var):
            quads[(a, b, c)] = quads.get((a, b, c), 0) + 1

    real, cplx = [], []
    for r, m in roots.items():
        (cplx if sp.im(sp.N(r)) != 0 else real).append((r, m))
    real.sort(key=lambda t: float(sp.N(t[0])))
    parts = []
    for r, m in sorted([(r, m) for r, m in roots.items() if r.is_Rational], key=lambda t: float(t[0])):
        parts.append(f"({tex(var - r)})" + (f"^{{{m}}}" if m > 1 else ""))
    for (a, b, c), m in quads.items():
        parts.append(f"({tex(var ** 2 + sp.Rational(b, a) * var + sp.Rational(c, a))})" + (f"^{{{m}}}" if m > 1 else ""))
    lc = sp.Poly(p, var).LC()
    sign = "" if lc == 1 else "-" if lc == -1 else rf"{paren(lc)}\,"
    return real, cplx, True, rf"{label}={sign}" + "".join(parts) + "=0"
