"""Sáu mẫu trực quan hóa 2D. Mỗi hàm nhận tham số đã kiểm tra và trả về
{"data": [...], "layout": {...}, "frames": [...] (tùy chọn), "facts": [...], "notes": [...]}.

Số liệu dùng để PHÂN LOẠI (định thức bằng 0, số nghiệm, loại trị riêng...) được tính đúng bằng phân số (Fraction);
số thực chỉ dùng để vẽ. Thứ tự và số lượng trace cố định cho mỗi mẫu để hoạt hình (frames) cập nhật theo chỉ số.
"""
from __future__ import annotations

import math
import re
from fractions import Fraction
from typing import List, Tuple

from . import plot2d as P
from .params import to_frac


# ------------------------------------------------------------------------------------------------ định dạng số
def fmt(fr: Fraction) -> str:
    if fr.denominator == 1:
        return str(fr.numerator)
    return f"{fr.numerator}/{fr.denominator} (≈ {float(fr):.4g})"


def _surd(q: Fraction) -> Tuple[Fraction, int]:
    """√q = c·√m với q ≥ 0 hữu tỉ, m không chứa thừa số chính phương: trả về (c, m)."""
    n, d = q.numerator, q.denominator
    N = n * d  # √(n/d) = √(n·d)/d
    s, m, k = 1, N, 2
    while k * k <= m:
        while m % (k * k) == 0:
            m //= k * k
            s *= k
        k += 1
    return Fraction(s, d), m


def fmt_surd(r: Fraction, c: Fraction, m: int) -> str:
    """Giá trị r + c·√m (c có thể âm) dạng chuỗi: 1 + √2, 3/2 − 2√3, hoặc số hữu tỉ khi m = 1 hoặc c = 0."""
    if m == 1:
        return fmt_plain(r + c)
    if c == 0:
        return fmt_plain(r)
    mag = abs(c)
    body = ("" if mag == 1 else (fmt_plain(mag) if mag.denominator == 1 else f"({fmt_plain(mag)})")) + f"√{m}"
    sign = "−" if c < 0 else "+"
    return (f"{fmt_plain(r)} {sign} {body}" if r != 0 else (("-" if c < 0 else "") + body))


def eq_text(a: Fraction, b: Fraction, c: Fraction) -> str:
    def term(coef: Fraction, var: str, first: bool) -> str:
        if coef == 0:
            return ""
        sign = "-" if coef < 0 else ("" if first else "+")
        mag = abs(coef)
        body = var if mag == 1 else f"{fmt_plain(mag)}{var}"
        return (f"{sign}{body}" if first else f" {sign} {body}")
    s = term(a, "x", True)
    s += term(b, "y", s == "")
    return f"{s or '0'} = {fmt_plain(c)}"


def fmt_plain(fr: Fraction) -> str:
    return str(fr.numerator) if fr.denominator == 1 else f"{fr.numerator}/{fr.denominator}"


def rank_frac(rows: List[List[Fraction]]) -> int:
    m = [r[:] for r in rows]
    rank, col, ncols = 0, 0, len(m[0]) if m else 0
    while rank < len(m) and col < ncols:
        piv = next((i for i in range(rank, len(m)) if m[i][col] != 0), None)
        if piv is None:
            col += 1
            continue
        m[rank], m[piv] = m[piv], m[rank]
        for i in range(rank + 1, len(m)):
            f = m[i][col] / m[rank][col]
            m[i] = [x - f * y for x, y in zip(m[i], m[rank])]
        rank += 1
        col += 1
    return rank


def _mat(A):
    return [[to_frac(x) for x in row] for row in A]


def _apply(M, x, y):
    return (M[0][0] * x + M[0][1] * y, M[1][0] * x + M[1][1] * y)


def _morph(A, t):
    """M(t) = (1 − t)·I + t·A."""
    return [[(1 - t) * (1 if i == j else 0) + t * A[i][j] for j in range(2)] for i in range(2)]


T_STEPS = [round(k / 10, 1) for k in range(11)]


# ------------------------------------------------------------------------------------------------ định thức và diện tích
def _paral_pts(M):
    c1, c2 = (M[0][0], M[1][0]), (M[0][1], M[1][1])
    return [(0.0, 0.0), c1, (c1[0] + c2[0], c1[1] + c2[1]), c2], c1, c2


def _det_color(det_val: float) -> str:
    return P.GRAY if abs(det_val) < 1e-9 else (P.BLUE if det_val > 0 else P.ORANGE)


def build_determinant_area(p):
    A = [[float(x) for x in row] for row in p["A"]]
    FA = _mat(p["A"])
    det = FA[0][0] * FA[1][1] - FA[0][1] * FA[1][0]
    pts, c1, c2 = _paral_pts(A)
    color = _det_color(float(det))
    data = [P.polygon([(0, 0), (1, 0), (1, 1), (0, 1)], P.GRAY, "Hình vuông đơn vị (diện tích 1)", 0.10, 2, "dash"),
            P.polygon(pts, color, f"Ảnh qua A (diện tích |det A| = {float(abs(det)):.4g})", 0.28)]
    data += P.arrow((0, 0), c1, P.RED, "Cột 1 = A·e₁") + P.arrow((0, 0), c2, P.GREEN, "Cột 2 = A·e₂")
    half = P.nice_half(pts + [(1, 1)], 3)
    frames = []
    for t in T_STEPS:
        M = _morph(A, t)
        pp, a1, a2 = _paral_pts(M)
        d = M[0][0] * M[1][1] - M[0][1] * M[1][0]
        sh1, hd1 = P.arrow((0, 0), a1, P.RED, "Cột 1 = A·e₁")
        sh2, hd2 = P.arrow((0, 0), a2, P.GREEN, "Cột 2 = A·e₂")
        pl = P.polygon(pp, _det_color(d), "x", 0.28)
        frames.append({"name": f"f{int(round(t * 10))}", "traces": [1, 2, 3, 4, 5],
                       "data": [{"x": pl["x"], "y": pl["y"], "fillcolor": pl["fillcolor"], "line": pl["line"]},
                                {"x": sh1["x"], "y": sh1["y"]}, {"x": hd1["x"], "y": hd1["y"]},
                                {"x": sh2["x"], "y": sh2["y"]}, {"x": hd2["x"], "y": hd2["y"]}]})
    layout = P.layout2d(half, "Định thức = diện tích có dấu")
    anim = P.animation_meta([f["name"] for f in frames], [f"t = {t:.1f}" for t in T_STEPS], len(T_STEPS) - 1)
    if det == 0:
        orient = "det A = 0: ảnh suy biến (nằm trên một đường thẳng hoặc một điểm), diện tích bằng 0 và A không khả nghịch."
    elif det > 0:
        orient = "det A > 0: phép biến đổi giữ hướng (e₁ → e₂ vẫn ngược chiều kim đồng hồ)."
    else:
        orient = "det A < 0: phép biến đổi đảo hướng (như phản xạ gương)."
    facts = [{"label": "det A", "value": fmt(det)}, {"label": "Diện tích ảnh = |det A|", "value": fmt(abs(det))}, {"label": "Hướng", "value": orient},
             {"label": "Khả nghịch", "value": "có" if det != 0 else "không"}]
    return {"data": data, "layout": layout, "frames": frames, "animation": anim, "facts": facts,
            "notes": ["Kéo thanh t (hoặc bấm Chạy) để thấy hình vuông đơn vị biến dần thành hình bình hành: M(t) = (1 − t)·I + t·A."]}


# ------------------------------------------------------------------------------------------------ phép biến đổi tuyến tính
GRID = 6


def _grid_traces(M, color_v, color_h, name_v, name_h, width, opacity, dash, visible=True):
    vx, vy, hx, hy = [], [], [], []
    for k in range(-GRID, GRID + 1):
        for (x0, y0, x1, y1, X, Y) in ((k, -GRID, k, GRID, vx, vy), (-GRID, k, GRID, k, hx, hy)):
            (px0, py0), (px1, py1) = _apply(M, x0, y0), _apply(M, x1, y1)
            X += [px0, px1, None]
            Y += [py0, py1, None]
    tv = P.line(vx, vy, color_v, name_v, width, dash, True, opacity=opacity)
    th = P.line(hx, hy, color_h, name_h, width, dash, False, opacity=opacity)
    tv["visible"] = th["visible"] = visible
    return tv, th


def build_linear_map_2d(p):
    A = [[float(x) for x in row] for row in p["A"]]
    FA = _mat(p["A"])
    show_grid = p["show_grid"]
    I = [[1.0, 0.0], [0.0, 1.0]]
    ov, oh = _grid_traces(I, P.GRAY, P.GRAY, "Lưới gốc", "Lưới gốc", 1, 0.45, None, show_grid)
    tv, th = _grid_traces(A, P.BLUE, P.BLUE, "Lưới sau biến đổi", "Lưới sau biến đổi", 1.4, 0.8, None, show_grid)
    sq = [(0, 0), (1, 0), (1, 1), (0, 1)]
    img = [_apply(A, x, y) for x, y in sq]
    data = [ov, oh, tv, th, P.polygon(sq, P.GRAY, "Hình vuông đơn vị", 0.10, 2, "dash"), P.polygon(img, P.BLUE, "Ảnh của hình vuông", 0.28)]
    data += P.arrow((0, 0), (1, 0), P.GRAY, "e₁", 2, "dot") + P.arrow((0, 0), (0, 1), P.GRAY, "e₂", 2, "dot")
    data += P.arrow((0, 0), (A[0][0], A[1][0]), P.RED, "A·e₁ (cột 1)") + P.arrow((0, 0), (A[0][1], A[1][1]), P.GREEN, "A·e₂ (cột 2)")
    ext = [_apply(A, x, y) for x in (-3, 3) for y in (-3, 3)] + [(3, 3), (-3, -3)]
    half = P.nice_half(ext + img, 4)
    frames = []
    for t in T_STEPS:
        M = _morph(A, t)
        gv, gh = _grid_traces(M, P.BLUE, P.BLUE, "x", "x", 1.4, 0.8, None, show_grid)
        im = P.polygon([_apply(M, x, y) for x, y in sq], P.BLUE, "x", 0.28)
        s1, h1 = P.arrow((0, 0), (M[0][0], M[1][0]), P.RED, "x")
        s2, h2 = P.arrow((0, 0), (M[0][1], M[1][1]), P.GREEN, "x")
        frames.append({"name": f"f{int(round(t * 10))}", "traces": [2, 3, 5, 10, 11, 12, 13],
                       "data": [{"x": gv["x"], "y": gv["y"]}, {"x": gh["x"], "y": gh["y"]}, {"x": im["x"], "y": im["y"]},
                                {"x": s1["x"], "y": s1["y"]}, {"x": h1["x"], "y": h1["y"]}, {"x": s2["x"], "y": s2["y"]}, {"x": h2["x"], "y": h2["y"]}]})
    layout = P.layout2d(half, "Biến đổi x ↦ Ax")
    anim = P.animation_meta([f["name"] for f in frames], [f"t = {t:.1f}" for t in T_STEPS], len(T_STEPS) - 1)
    det = FA[0][0] * FA[1][1] - FA[0][1] * FA[1][0]
    rank = rank_frac(FA)
    tr = FA[0][0] + FA[1][1]
    gram = [[sum(FA[k][i] * FA[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
    isometry = gram == [[1, 0], [0, 1]]
    facts = [{"label": "A·e₁ (cột 1)", "value": f"({fmt_plain(FA[0][0])}, {fmt_plain(FA[1][0])})"},
             {"label": "A·e₂ (cột 2)", "value": f"({fmt_plain(FA[0][1])}, {fmt_plain(FA[1][1])})"},
             {"label": "det A", "value": fmt(det)}, {"label": "Vết (tr A)", "value": fmt(tr)}, {"label": "Hạng", "value": str(rank)},
             {"label": "Khả nghịch", "value": "có" if det != 0 else "không"},
             {"label": "Bảo toàn độ dài và góc", "value": "có (AᵀA = I)" if isometry else "không"}]
    notes = ["Kéo thanh t (hoặc bấm Chạy) để thấy phép biến đổi dần từ I (t = 0) đến A (t = 1)."]
    if rank < 2:
        notes.append("Hạng nhỏ hơn 2: toàn bộ mặt phẳng bị ép lên một đường thẳng (hoặc một điểm), nên A không khả nghịch.")
    elif det < 0:
        notes.append("det A < 0: phép biến đổi đảo hướng.")
    return {"data": data, "layout": layout, "frames": frames, "animation": anim, "facts": facts, "notes": notes}


# ------------------------------------------------------------------------------------------------ trị riêng
THETAS = list(range(0, 360, 5))


def _eigvec(a, b, c, d, lam):
    """Vector riêng đơn vị của ma trận [[a,b],[c,d]] ứng với trị riêng thực lam (số thực)."""
    scale = max(abs(a), abs(b), abs(c), abs(d), 1.0)
    if abs(b) > 1e-12 * scale:
        v = (b, lam - a)
    elif abs(c) > 1e-12 * scale:
        v = (lam - d, c)
    else:
        v = (1.0, 0.0) if abs(lam - a) <= abs(lam - d) else (0.0, 1.0)
    n = math.hypot(*v)
    return (v[0] / n, v[1] / n)


def eigen_info(p):
    """Phân loại và trị riêng/vector riêng của ma trận 2×2 (phân loại đúng bằng phân số)."""
    FA = _mat(p["A"])
    a, b, c, d = FA[0][0], FA[0][1], FA[1][0], FA[1][1]
    tr, det = a + d, a * d - b * c
    disc = tr * tr - 4 * det
    info = {"tr": tr, "det": det, "disc": disc, "real": [], "kind": ""}
    fa, fb, fc, fd = map(float, (a, b, c, d))
    if disc > 0:
        info["kind"] = "real_distinct"
        c0, m = _surd(disc)
        for sign in (1, -1):
            lam = float(tr / 2) + sign * float(c0 / 2) * math.sqrt(m)
            exact = fmt_surd(tr / 2, sign * c0 / 2, m)
            text = exact if m == 1 or c0 == 0 else f"{exact} ≈ {lam:.4f}"
            info["real"].append({"lam": lam, "text": text, "vec": _eigvec(fa, fb, fc, fd, lam)})
        info["real"].sort(key=lambda e: e["lam"])
    elif disc == 0:
        lam_fr = tr / 2
        lam = float(lam_fr)
        if b == 0 and c == 0 and a == d:
            info["kind"] = "scalar"
            info["real"] = [{"lam": lam, "text": fmt_plain(lam_fr), "vec": None}]
        else:
            info["kind"] = "repeated_defective"
            info["real"] = [{"lam": lam, "text": fmt_plain(lam_fr), "vec": _eigvec(fa, fb, fc, fd, lam)}]
    else:
        info["kind"] = "complex"
        c0, m = _surd(-disc)
        im_text = fmt_surd(Fraction(0), c0 / 2, m)
        im = "i" if im_text == "1" else f"{im_text}·i"
        info["complex_text"] = f"{fmt_plain(tr / 2)} ± {im}" if tr != 0 else f"± {im}"
    return info


def build_eigen_2d(p):
    A = [[float(x) for x in row] for row in p["A"]]
    info = eigen_info(p)
    circ_t = [2 * math.pi * k / 72 for k in range(73)]
    circle = [(math.cos(t), math.sin(t)) for t in circ_t]
    ellipse = [_apply(A, x, y) for x, y in circle]
    half = P.nice_half(ellipse + circle, 3, 1.3)
    data = [P.line([q[0] for q in circle], [q[1] for q in circle], P.GRAY, "Đường tròn đơn vị", 1.5, "dash"),
            P.line([q[0] for q in ellipse], [q[1] for q in ellipse], P.BLUE, "Ảnh: elip {Av : |v| = 1}", 2.5)]
    colors = [P.PURPLE, P.ORANGE]
    for i in range(2):
        e = info["real"][i] if i < len(info["real"]) else None
        if e and e["vec"]:
            R = half * 2
            vx, vy = e["vec"]
            data.append(P.line([-R * vx, R * vx], [-R * vy, R * vy], colors[i], f"Phương riêng, λ = {e['text']}", 2, "dot"))
        else:
            data.append(P.line([], [], colors[i], "—", 1, None, False))

    def vec_at(deg):
        t = math.radians(deg)
        v = (math.cos(t), math.sin(t))
        return v, _apply(A, *v)

    ang0 = 0
    if info["real"] and info["real"][0]["vec"]:
        ex, ey = info["real"][0]["vec"]
        ang0 = int(round(math.degrees(math.atan2(ey, ex)) / 5.0) * 5) % 360
    v0, av0 = vec_at(ang0)
    data += P.arrow((0, 0), v0, P.GREEN, "v (đơn vị)") + P.arrow((0, 0), av0, P.RED, "A·v")
    frames = []
    for deg in THETAS:
        v, av = vec_at(deg)
        s1, h1 = P.arrow((0, 0), v, P.GREEN, "v")
        s2, h2 = P.arrow((0, 0), av, P.RED, "Av")
        frames.append({"name": f"a{deg}", "traces": [4, 5, 6, 7],
                       "data": [{"x": s1["x"], "y": s1["y"]}, {"x": h1["x"], "y": h1["y"]}, {"x": s2["x"], "y": s2["y"]}, {"x": h2["x"], "y": h2["y"]}]})
    layout = P.layout2d(half, "Quay v và quan sát Av")
    anim = P.animation_meta([f["name"] for f in frames], [f"θ = {d}°" for d in THETAS], THETAS.index(ang0), 60)
    facts = [{"label": "Vết, định thức", "value": f"tr A = {fmt(info['tr'])}, det A = {fmt(info['det'])}"},
             {"label": "Biệt thức tr² − 4·det", "value": fmt(info["disc"])}]
    notes = ["Kéo thanh θ: v quay quanh gốc. Khi Av cùng phương với v (cùng hoặc ngược chiều), v là vector riêng và độ dài Av/|v| = |λ|."]
    k = info["kind"]
    if k == "real_distinct":
        for i, e in enumerate(info["real"], start=1):
            facts.append({"label": f"Trị riêng λ{i}", "value": e["text"]})
            vx, vy = e["vec"]
            facts.append({"label": f"Vector riêng đơn vị ứng với λ{i}", "value": f"({vx:.4f}, {vy:.4f})"})
        facts.append({"label": "Kết luận", "value": "Hai trị riêng thực phân biệt: có hai phương riêng độc lập, A chéo hóa được trên R."})
    elif k == "scalar":
        facts.append({"label": "Trị riêng", "value": f"λ = {info['real'][0]['text']} (kép)"})
        facts.append({"label": "Kết luận", "value": "A = λ·I: mọi vector khác 0 đều là vector riêng; A chéo hóa được."})
    elif k == "repeated_defective":
        e = info["real"][0]
        facts.append({"label": "Trị riêng", "value": f"λ = {e['text']} (bội 2)"})
        facts.append({"label": "Vector riêng đơn vị", "value": f"({e['vec'][0]:.4f}, {e['vec'][1]:.4f})"})
        facts.append({"label": "Kết luận", "value": "Chỉ có một phương riêng (bội hình học 1 < bội đại số 2): A không chéo hóa được."})
    else:
        facts.append({"label": "Trị riêng phức", "value": "λ = " + info["complex_text"]})
        facts.append({"label": "Kết luận", "value": "Không có trị riêng thực: không có phương nào được giữ nguyên, A không chéo hóa được trên R."})
        notes.append("Với trị riêng phức, Av không bao giờ cùng phương với v: phép biến đổi xoay (và co dãn) mọi hướng.")
    return {"data": data, "layout": layout, "frames": frames, "animation": anim, "facts": facts, "notes": notes}


# ------------------------------------------------------------------------------------------------ đường thẳng và hệ phương trình
def build_lines_planes(p):
    S = _mat(p["system"])
    rows = [S[0], S[1]]
    A = [[r[0], r[1]] for r in rows]
    rA, rAb = rank_frac(A), rank_frac(rows)
    det = A[0][0] * A[1][1] - A[0][1] * A[1][0]
    consistent = rA == rAb
    kind = "none" if not consistent else ("unique" if rA == 2 else "infinite")
    sol = None
    if kind == "unique":
        x = (rows[0][2] * A[1][1] - A[0][1] * rows[1][2]) / det
        y = (A[0][0] * rows[1][2] - rows[0][2] * A[1][0]) / det
        sol = (x, y)
    pts = [(0.0, 0.0)]
    for a, b, c in rows:
        if (a, b) != (0, 0):
            n2 = float(a * a + b * b)
            pts.append((float(c) * float(a) / n2, float(c) * float(b) / n2))
    if sol:
        pts.append((float(sol[0]), float(sol[1])))
    half = P.nice_half(pts, 5, 1.4)
    data, colors = [], [P.BLUE, P.RED]
    dashes = [None, "dash" if kind == "infinite" else None]
    for i, (a, b, c) in enumerate(rows):
        name = f"({i + 1}) " + eq_text(a, b, c)
        if (a, b) == (0, 0):
            data.append(P.line([], [], colors[i], name, 1, None, True))
            continue
        fa, fb, fc = float(a), float(b), float(c)
        n2 = fa * fa + fb * fb
        x0, y0 = fc * fa / n2, fc * fb / n2
        d = (-fb, fa)
        nd = math.hypot(*d)
        R = half * 3
        data.append(P.line([x0 - R * d[0] / nd, x0 + R * d[0] / nd], [y0 - R * d[1] / nd, y0 + R * d[1] / nd], colors[i], name, 3, dashes[i],
                           hover=name))
    no_lines = all((a, b) == (0, 0) for a, b, c in rows)
    if sol:
        data.append(P.points([float(sol[0])], [float(sol[1])], P.GREEN, f"Nghiệm ({fmt_plain(sol[0])}, {fmt_plain(sol[1])})", 12, True, "diamond"))
    elif no_lines:
        # Không có đường thẳng nào để vẽ: ghi kết luận ngay trên đồ thị thay vì để đồ thị trống
        msg = "Mọi điểm (x, y) đều là nghiệm" if kind == "infinite" else "Hệ vô nghiệm: không có điểm nào thỏa mãn"
        data.append({"type": "scatter", "mode": "text", "x": [0], "y": [0], "text": [msg], "textfont": {"size": 15}, "showlegend": False, "hoverinfo": "skip"})
    else:
        data.append(P.points([], [], P.GREEN, "—", 12, False))
    facts = [{"label": "Phương trình (1)", "value": eq_text(*rows[0])}, {"label": "Phương trình (2)", "value": eq_text(*rows[1])},
             {"label": "det A", "value": fmt(det)}, {"label": "rank A, rank [A|b]", "value": f"{rA}, {rAb}"}]
    if kind == "unique":
        facts.append({"label": "Kết luận", "value": f"Nghiệm duy nhất (x, y) = ({fmt_plain(sol[0])}, {fmt_plain(sol[1])}): hai đường thẳng cắt nhau tại một điểm."})
    elif kind == "infinite":
        facts.append({"label": "Kết luận", "value": "Vô số nghiệm: các phương trình mô tả cùng một đường thẳng (hoặc toàn mặt phẳng)."})
    else:
        degenerate = any((a, b) == (0, 0) and c != 0 for a, b, c in rows)
        facts.append({"label": "Kết luận", "value": ("Vô nghiệm: có phương trình dạng 0 = c ≠ 0." if degenerate else "Vô nghiệm: hai đường thẳng song song, không cắt nhau.")})
    return {"data": data, "layout": P.layout2d(half, "Nghiệm = giao điểm các đường"), "frames": [], "facts": facts,
            "notes": ["Thay đổi các hệ số: khi hai hàng của A tỉ lệ (det A = 0) hai đường thẳng song song hoặc trùng nhau."]}


# ------------------------------------------------------------------------------------------------ không gian sinh
def build_span(p):
    u, v = [float(x) for x in p["u"]], [float(x) for x in p["v"]]
    fu, fv = [to_frac(x) for x in p["u"]], [to_frac(x) for x in p["v"]]
    det = fu[0] * fv[1] - fu[1] * fv[0]
    zu, zv = fu == [0, 0], fv == [0, 0]
    rank = 0 if (zu and zv) else (2 if det != 0 else 1)
    lat = [(i * u[0] + j * v[0], i * u[1] + j * v[1]) for i in range(-3, 4) for j in range(-3, 4)]
    half = P.nice_half([(u[0] + v[0], u[1] + v[1]), tuple(u), tuple(v)] + [q for q in lat if abs(q[0]) < 1e6], 3, 1.3)
    data = [P.points([q[0] for q in lat], [q[1] for q in lat], P.BLUE, "Tổ hợp nguyên i·u + j·v", 6)]
    if rank == 2:
        data.append(P.polygon([(0, 0), tuple(u), (u[0] + v[0], u[1] + v[1]), tuple(v)], P.GREEN, "Hình bình hành dựng trên u, v", 0.2, 2))
    elif rank == 1:
        w = fu if not zu else fv
        wf = [float(w[0]), float(w[1])]
        n = math.hypot(*wf)
        R = half * 3
        data.append(P.line([-R * wf[0] / n, R * wf[0] / n], [-R * wf[1] / n, R * wf[1] / n], P.GREEN, "Không gian sinh (một đường thẳng)", 4, "dash"))
    else:
        data.append(P.line([], [], P.GREEN, "—", 1, None, False))
    data += P.arrow((0, 0), tuple(u), P.RED, "u", 3.5) + P.arrow((0, 0), tuple(v), P.PURPLE, "v", 3.5)
    facts = [{"label": "det [u v]", "value": fmt(det)}, {"label": "Hạng của {u, v}", "value": str(rank)}]
    if rank == 2:
        facts += [{"label": "Độc lập tuyến tính", "value": "có"}, {"label": "Không gian sinh", "value": "toàn bộ mặt phẳng R² (số chiều 2)"}]
    else:
        facts.append({"label": "Độc lập tuyến tính", "value": "không"})
        if rank == 0:
            facts.append({"label": "Không gian sinh", "value": "{0} (số chiều 0)"})
        else:
            facts.append({"label": "Không gian sinh", "value": "một đường thẳng qua gốc (số chiều 1)"})
            if not zu:
                k = (fv[0] / fu[0]) if fu[0] != 0 else (fv[1] / fu[1])
                facts.append({"label": "Quan hệ phụ thuộc", "value": f"v = {fmt_plain(k)}·u"})
            else:
                facts.append({"label": "Quan hệ phụ thuộc", "value": "u = 0·v (u là vector 0)"})
    return {"data": data, "layout": P.layout2d(half, "Không gian sinh của {u, v}"), "frames": [], "facts": facts,
            "notes": ["Các chấm là các tổ hợp i·u + j·v với i, j nguyên từ −3 đến 3."]}


# ------------------------------------------------------------------------------------------------ vector và tổ hợp tuyến tính
def build_vector(p):
    u, v = [float(x) for x in p["u"]], [float(x) for x in p["v"]]
    a, b = float(p["a"]), float(p["b"])
    fu, fv, fa, fb = [to_frac(x) for x in p["u"]], [to_frac(x) for x in p["v"]], to_frac(p["a"]), to_frac(p["b"])
    au, bv = (a * u[0], a * u[1]), (b * v[0], b * v[1])
    w = (au[0] + bv[0], au[1] + bv[1])
    data = [P.line([0, au[0], w[0], bv[0], 0], [0, au[1], w[1], bv[1], 0], P.GRAY, "Quy tắc hình bình hành", 1.5, "dash")]
    data += P.arrow((0, 0), tuple(u), P.BLUE, "u", 3) + P.arrow((0, 0), tuple(v), P.RED, "v", 3)
    data += P.arrow((0, 0), au, P.BLUE, "a·u", 2, "dot") + P.arrow((0, 0), bv, P.RED, "b·v", 2, "dot")
    data += P.arrow((0, 0), w, P.GREEN, "w = a·u + b·v", 4.5)
    half = P.nice_half([tuple(u), tuple(v), au, bv, w], 3, 1.3)
    wf = [fa * fu[0] + fb * fv[0], fa * fu[1] + fb * fv[1]]
    dot = fu[0] * fv[0] + fu[1] * fv[1]
    det = fu[0] * fv[1] - fu[1] * fv[0]
    facts = [{"label": "w = a·u + b·v", "value": f"({fmt(wf[0])}, {fmt(wf[1])})"}, {"label": "|w|", "value": f"{math.hypot(*w):.4g}"},
             {"label": "u · v", "value": fmt(dot)}, {"label": "det [u v]", "value": fmt(det)}]
    nu, nv = math.hypot(*u), math.hypot(*v)
    if nu > 1e-12 and nv > 1e-12:
        cosang = max(-1.0, min(1.0, float(dot) / (nu * nv)))
        facts.append({"label": "Góc giữa u và v", "value": f"{math.degrees(math.acos(cosang)):.2f}°"})
    if dot == 0 and nu > 0 and nv > 0:
        facts.append({"label": "Quan hệ", "value": "u ⟂ v (tích vô hướng bằng 0)"})
    if det == 0:
        facts.append({"label": "Quan hệ", "value": "u và v cùng phương (định thức bằng 0)"})
    return {"data": data, "layout": P.layout2d(half, "Tổ hợp tuyến tính w = a·u + b·v"), "frames": [], "facts": facts,
            "notes": ["Đường đứt nét là quy tắc hình bình hành: đi theo a·u rồi b·v tới w."]}
