"""Kiểm tra ĐỘC LẬP từng bước giải: đọc lại chuỗi LaTeX mà sinh viên nhìn thấy (phép biến đổi và ma trận sau mỗi bước),
áp dụng lại phép biến đổi lên ma trận của bước trước bằng mã riêng, rồi so với ma trận hiển thị.

Không dùng lại hàm nào của lõi giải toán ngoài `solve()`. Chỉ áp dụng cho dữ liệu hữu tỉ (các bước biến đổi sơ cấp theo hàng).
Dùng chung cho bộ kiểm thử (solver/tests/test_step_replay.py) và lệnh `manage.py check_step_replay`.
"""
import re
from fractions import Fraction

MATRIX_RE = re.compile(r"\\left\[\\begin\{array\}\{[^}]*\}(.*?)\\end\{array\}\\right\]", re.S)


def parse_entry(tok: str) -> Fraction:
    t = tok.replace(" ", "")
    m = re.fullmatch(r"(-?)\\frac\{(\d+)\}\{(\d+)\}", t)
    if m:
        return Fraction(int(m.group(2)), int(m.group(3))) * (-1 if m.group(1) else 1)
    return Fraction(int(t))


def parse_matrix(latex: str):
    """Ma trận cuối cùng trong chuỗi LaTeX (nếu có), dạng list[list[Fraction]]."""
    found = MATRIX_RE.findall(latex)
    if not found:
        return None
    rows = [r for r in found[-1].split(r"\\") if r.strip()]
    return [[parse_entry(c) for c in r.split("&")] for r in rows]


def coef(s: str) -> Fraction:
    if s in ("", None):
        return Fraction(1)
    return parse_entry(s)


def apply_ops(M, op_latex: str):
    """Áp dụng các phép biến đổi sơ cấp ghi trong chuỗi LaTeX (cách nhau bằng dấu phẩy) lên bản sao của M."""
    M = [row[:] for row in M]
    for op in op_latex.replace(r",\;", ",").split(","):
        o = op.replace(" ", "")
        m = re.fullmatch(r"R_\{(\d+)\}\\leftrightarrowR_\{(\d+)\}", o)
        if m:
            i, j = int(m.group(1)) - 1, int(m.group(2)) - 1
            M[i], M[j] = M[j], M[i]
            continue
        m = re.fullmatch(r"R_\{(\d+)\}\\toR_\{\1\}([+-])((?:\\frac\{\d+\}\{\d+\})|\d+)?R_\{(\d+)\}", o)
        if m:
            i, j = int(m.group(1)) - 1, int(m.group(4)) - 1
            c = coef(m.group(3)) * (1 if m.group(2) == "+" else -1)
            M[i] = [a + c * b for a, b in zip(M[i], M[j])]
            continue
        m = re.fullmatch(r"R_\{(\d+)\}\\to(-?)((?:\\frac\{\d+\}\{\d+\})|\d+)?R_\{\1\}", o)
        if m:
            i = int(m.group(1)) - 1
            c = coef(m.group(3)) * (-1 if m.group(2) else 1)
            assert c != 0, f"nhân hàng với 0: {op}"
            M[i] = [c * a for a in M[i]]
            continue
        raise AssertionError(f"Không đọc được phép biến đổi: {op!r}")
    return M


def _apply_sym(M, op_latex):
    """Áp dụng các phép biến đổi lên HÀNG rồi cùng các phép đó lên CỘT (biến đổi đồng dư M → E·M·Eᵀ)."""
    rows = apply_ops(M, op_latex)
    cols = apply_ops([list(c) for c in zip(*rows)], op_latex)
    return [list(r) for r in zip(*cols)]


def replay(sol, start_title: str, until: str = "", aug_zero: bool = False, sym: bool = False):
    """Duyệt các bước của lời giải; với mỗi bước có phép biến đổi + ma trận kết quả, kiểm tra áp dụng lại ra đúng ma trận hiển thị.
    until: dừng ở bước đầu tiên có tiêu đề bắt đầu bằng chuỗi này; aug_zero: thêm cột 0 vào ma trận xuất phát (hệ thuần nhất);
    sym: biến đổi đồng thời hàng và cột (dạng toàn phương). Trả về số bước đã kiểm."""
    state, checked = None, 0
    for st in sol.steps:
        if until and st.title.startswith(until):
            break
        if state is None and st.title.startswith(start_title):
            state = parse_matrix(st.latex[-1])
            assert state is not None, f"Không đọc được ma trận ở bước '{st.title}'"
            if aug_zero:
                state = [row + [Fraction(0)] for row in state]
            continue
        if state is None or len(st.latex) < 2 or "R_{" not in st.latex[0]:
            continue
        nxt = parse_matrix(st.latex[-1])
        assert nxt is not None, f"Bước '{st.title}' không có ma trận kết quả"
        got = _apply_sym(state, st.latex[0]) if sym else apply_ops(state, st.latex[0])
        assert got == nxt, f"Bước '{st.title}': áp dụng lại {st.latex[0]!r} KHÔNG ra ma trận đang hiển thị\n{got}\n{nxt}"
        state, checked = nxt, checked + 1
    return checked


def replay_blocks(sol, extra_starts=()):
    """Như `replay` nhưng cho nhiều khối: mỗi khối bắt đầu ở bước 'Ma trận cần biến đổi' (định thức phụ Δ, M_ij…)
    hoặc ở bước có tiêu đề nằm trong `extra_starts` (khối của chính bài toán). Trả về số bước đã kiểm."""
    state, kind, checked = None, None, 0
    for st in sol.steps:
        if kind == "tag" and not st.title.startswith("$"):
            state, kind = None, None  # rời khối định thức phụ
        starts_tag = st.title.endswith("Ma trận cần biến đổi")
        starts_top = any(st.title.startswith(x) for x in extra_starts)
        if (starts_tag or starts_top) and st.latex and "R_{" not in st.latex[0]:
            m = parse_matrix(st.latex[-1])
            if m is not None:
                state, kind = m, "tag" if starts_tag else "top"
                continue
        if state is None or len(st.latex) < 2 or "R_{" not in st.latex[0]:
            continue
        nxt = parse_matrix(st.latex[-1])
        assert nxt is not None, f"Bước '{st.title}' không có ma trận kết quả"
        got = apply_ops(state, st.latex[0])
        assert got == nxt, f"Bước '{st.title}': áp dụng lại {st.latex[0]!r} KHÔNG ra ma trận đang hiển thị\n{got}\n{nxt}"
        state, checked = nxt, checked + 1
    return checked


def rnd(rng, r, c, lo=-5, hi=5):
    return "\n".join(" ".join(str(rng.randint(lo, hi)) for _ in range(c)) for _ in range(r))



def generate_problem(rng, kind):
    """Sinh một bài ngẫu nhiên (số nguyên nhỏ) cho dạng `kind`. Thứ tự gọi rng cố định để tái lập theo hạt giống."""
    if kind == "rank":
        r = rng.randint(1, 6)
        c = rng.randint(1, 6)
        return {"type": "rank", "matrix": rnd(rng, r, c)}
    if kind == "inverse":
        k = rng.randint(2, 6)
        return {"type": "inverse", "matrix": rnd(rng, k, k)}
    if kind == "system":
        m = rng.randint(1, 5)
        k = rng.randint(1, 5)
        matrix = rnd(rng, m, k)
        return {"type": "system", "matrix": matrix, "vector": " ".join(str(rng.randint(-4, 4)) for _ in range(m)), "method": "gauss"}
    if kind == "independence":
        k = rng.randint(1, 6)
        n = rng.randint(1, 6)
        return {"type": "independence", "vectors": rnd(rng, k, n, -3, 3)}
    if kind == "determinant":
        k = rng.randint(2, 6)
        return {"type": "determinant", "matrix": rnd(rng, k, k), "method": "elimination"}
    if kind == "cramer":
        k = rng.randint(3, 4)
        matrix = rnd(rng, k, k)
        return {"type": "system", "matrix": matrix, "vector": " ".join(str(rng.randint(-4, 4)) for _ in range(k)), "method": "cramer"}
    if kind == "laplace":
        k = rng.randint(4, 5)
        return {"type": "determinant", "matrix": rnd(rng, k, k), "method": "cofactor"}
    if kind == "coordinates":
        k = rng.randint(2, 4)
        basis = rnd(rng, k, k)
        return {"type": "coordinates", "vectors": basis, "vector": " ".join(str(rng.randint(-5, 5)) for _ in range(k))}
    if kind == "basis_change":
        n = rng.randint(2, 4)
        a = rnd(rng, n, n)
        return {"type": "basis_change", "vectors": a, "vectors2": rnd(rng, n, n)}
    if kind == "linear_images":
        n = rng.randint(2, 3)
        m = rng.randint(1, 3)
        a = rnd(rng, n, n)
        return {"type": "linear_map", "method": "images", "vectors": a, "vectors2": rnd(rng, n, m)}
    if kind == "subspace":
        m = rng.randint(1, 3)
        k = rng.randint(2, 4)
        while True:
            rows = [[rng.randint(-3, 3) for _ in range(k)] for _ in range(m)]
            if all(any(r) for r in rows):
                break
        eq = "\n".join(" + ".join(f"{c}{'xyzt'[j]}" for j, c in enumerate(r) if c != 0) + " = 0" for r in rows)
        return {"type": "subspace", "equations": eq}
    if kind == "quadratic":
        k = rng.randint(2, 4)
        rows = [[rng.randint(-3, 3) for _ in range(k)] for _ in range(k)]
        sym = [[rows[i][j] + rows[j][i] for j in range(k)] for i in range(k)]
        return {"type": "quadratic", "matrix": "\n".join(" ".join(map(str, r)) for r in sym)}
    raise ValueError(kind)


START_TITLE = {"rank": "Đề bài", "inverse": "Lập ma trận mở rộng", "system": "Viết dưới dạng ma trận",
               "independence": "Chuyển về hệ phương trình thuần nhất", "determinant": "Đề bài"}
KINDS = ("rank", "inverse", "system", "independence", "determinant", "cramer", "laplace",
         "coordinates", "basis_change", "linear_images", "subspace", "quadratic")


def outcome(kind, sol) -> str:
    """Phân loại kết quả của một bài, để biết dữ liệu ngẫu nhiên có phủ các trường hợp hay không."""
    t = sol.answer_text
    if kind in ("system", "cramer"):
        return "vô nghiệm" if "vô nghiệm" in t else "vô số nghiệm" if "vô số" in t else "nghiệm duy nhất"
    if kind == "inverse":
        return "không khả nghịch" if "không khả nghịch" in t else "khả nghịch"
    if kind == "independence":
        return "phụ thuộc tuyến tính" if "Phụ thuộc" in t else "độc lập tuyến tính"
    if kind in ("determinant", "laplace"):
        return "det = 0" if t == "det A = 0" else "det ≠ 0"
    if kind == "coordinates":
        return "có tọa độ" if "[v]_B" in t else "không phải cơ sở" if "Không phải" in t else "không biểu diễn được"
    if kind == "subspace":
        return "là không gian con" if "là không gian con" in t else "không phải không gian con"
    if kind == "quadratic":
        return t.rsplit(";", 1)[-1].strip()
    if kind in ("basis_change", "linear_images"):
        return "hợp lệ"
    return "hạng " + t.split("= ")[-1]


def run_replay(seed: int, n: int, solve_fn):
    """Chạy n bài mỗi dạng với một bộ sinh ngẫu nhiên dùng chung (hạt giống `seed`).
    Trả về {dạng: (số bài đã kiểm, số bước đã áp dụng lại, {kết quả: số bài})}; ném AssertionError nếu có sai lệch."""
    import random

    from .engine import InputError
    rng = random.Random(seed)
    out = {}
    for kind in KINDS:
        problems = steps = 0
        counts = {}
        for _ in range(n):
            for _try in range(40):  # cơ sở suy biến bị từ chối đúng cách: sinh lại bài khác
                try:
                    sol = solve_fn(generate_problem(rng, kind))
                    break
                except InputError:
                    continue
            else:
                raise AssertionError(f"Không sinh được bài hợp lệ cho dạng {kind}")
            o = outcome(kind, sol)
            counts[o] = counts.get(o, 0) + 1
            if kind in ("cramer", "laplace"):
                steps += replay_blocks(sol)
            elif kind == "subspace":
                steps += replay(sol, "Lập ma trận hệ số", until="Cơ sở và số chiều", aug_zero=True)
            elif kind == "linear_images":
                steps += replay(sol, "Thiết lập phương trình", until="Ma trận của $f$")
            elif kind == "basis_change":
                steps += replay(sol, "Công thức")
            elif kind == "coordinates":
                steps += replay(sol, "Lập hệ phương trình")
            elif kind == "quadratic":
                steps += replay(sol, "Phương pháp Lagrange", until="Ma trận chéo", sym=True)
            else:
                steps += replay(sol, START_TITLE[kind])
            problems += 1
        out[kind] = (problems, steps, counts)
    return out
