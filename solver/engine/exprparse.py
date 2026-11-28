"""Đọc biểu thức đại số an toàn (đa thức nhiều biến, hệ số hữu tỉ) do sinh viên nhập.

Bảo mật: KHÔNG dùng eval/sympify. Bộ phân tích cú pháp đệ quy chỉ chấp nhận số, tên biến (một chữ cái, có thể kèm chữ số),
các phép + − × ÷ ^, ngoặc; kết quả được dựng bằng các phép toán của SymPy trên Rational và Symbol.

Văn phạm:  expr := term (('+'|'-') term)* ;  term := unary (('*'|'/')? unary)*  (cho phép nhân ngầm: 2x, (m+1)y, xy)
           unary := ('+'|'-') unary | power ;  power := atom ('^' số_nguyên)? ;  atom := số | tên_biến | '(' expr ')'
Phép chia chỉ cho phép với mẫu là hằng số. Số mũ là số nguyên từ 0 đến 6.
"""
from __future__ import annotations

import re
from typing import List, Tuple

import sympy as sp

from .core import InputError

MAX_LEN = 240
MAX_EXP = 6
_TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d+)?)|([A-Za-z]\d*)|(.))")


def _tokenize(text: str):
    text = (text or "").replace("−", "-").replace("–", "-").replace("×", "*").replace("·", "*").replace("\u00a0", " ")
    if len(text) > MAX_LEN:
        raise InputError("Biểu thức quá dài.")
    pos, out = 0, []
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if m is None or m.end() == pos:
            break
        pos = m.end()
        num, ident, other = m.groups()
        if num is not None:
            out.append(("num", num))
        elif ident is not None:
            out.append(("id", ident))
        elif other is not None and not other.isspace():
            if other not in "+-*/^()":
                raise InputError(f"Ký tự '{other}' không được hỗ trợ trong biểu thức (chỉ dùng số, chữ cái, + - * / ^ và ngoặc).")
            out.append(("op", other))
    return out


class _Parser:
    def __init__(self, text: str):
        self.toks = _tokenize(text)
        self.i = 0
        self.names: List[str] = []

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else (None, None)

    def take(self):
        t = self.peek()
        self.i += 1
        return t

    def parse(self) -> sp.Expr:
        if not self.toks:
            raise InputError("Biểu thức đang để trống.")
        v = self.expr()
        if self.i != len(self.toks):
            raise InputError(f"Không hiểu biểu thức tại '{self.peek()[1]}'.")
        return v

    def expr(self):
        v = self.term()
        while self.peek() in (("op", "+"), ("op", "-")):
            op = self.take()[1]
            r = self.term()
            v = v + r if op == "+" else v - r
        return v

    def starts_factor(self) -> bool:
        k, v = self.peek()
        return k in ("num", "id") or (k == "op" and v == "(")

    def term(self):
        v = self.unary()
        while True:
            k, op = self.peek()
            if k == "op" and op == "*":
                self.take()
                v = v * self.unary()
            elif k == "op" and op == "/":
                self.take()
                d = self.unary()
                if d.free_symbols:
                    raise InputError("Chỉ cho phép chia cho một hằng số.")
                if d == 0:
                    raise InputError("Phép chia cho 0.")
                v = v / d
            elif self.starts_factor():  # nhân ngầm
                v = v * self.unary()
            else:
                return v

    def unary(self):
        k, v = self.peek()
        if k == "op" and v in "+-":
            self.take()
            r = self.unary()
            return -r if v == "-" else r
        return self.power()

    def power(self):
        base = self.atom()
        if self.peek() == ("op", "^"):
            self.take()
            if self.peek() == ("op", "-"):
                raise InputError("Số mũ phải là số nguyên không âm.")
            k, v = self.take()
            if k != "num" or not v.isdigit() or int(v) > MAX_EXP:
                raise InputError(f"Số mũ phải là số nguyên từ 0 đến {MAX_EXP}.")
            return base ** int(v)
        return base

    def atom(self):
        k, v = self.take()
        if k == "num":
            try:
                return sp.Rational(v)
            except Exception:
                raise InputError(f"Số '{v}' không hợp lệ.")
        if k == "id":
            if v not in self.names:
                self.names.append(v)
            return sp.Symbol(v)
        if k == "op" and v == "(":
            e = self.expr()
            if self.take() != ("op", ")"):
                raise InputError("Thiếu dấu đóng ngoặc ')'.")
            return e
        raise InputError("Biểu thức chưa đầy đủ hoặc sai cú pháp.")


def parse_expr(text: str) -> Tuple[sp.Expr, List[str]]:
    """Trả về (biểu thức, danh sách tên biến theo thứ tự xuất hiện đầu tiên)."""
    p = _Parser(text)
    return p.parse(), p.names


def _split_lines(text: str) -> List[str]:
    return [l for l in re.split(r"[\n;]+", (text or "")) if l.strip()]


def _linear_coeffs(expr: sp.Expr, unknowns: List[sp.Symbol], what: str):
    poly = sp.Poly(sp.expand(expr), *unknowns)
    if poly.total_degree() > 1:
        raise InputError(f"{what}: chỉ hỗ trợ phương trình bậc nhất đối với các ẩn (không có tích hoặc lũy thừa của ẩn).")
    row = [poly.coeff_monomial(x) for x in unknowns]
    const = poly.coeff_monomial(1)
    return row, const


def parse_param_system(text: str, param: str) -> Tuple[sp.Matrix, sp.Matrix, List[str], sp.Symbol]:
    """Hệ phương trình tuyến tính có hệ số chứa một tham số `param` → (A, b, tên ẩn, ký hiệu tham số).
    Các chữ cái khác tham số là ẩn, xếp theo thứ tự xuất hiện."""
    param = (param or "m").strip()
    if not re.fullmatch(r"[A-Za-z]\d*", param):
        raise InputError("Tên tham số phải là một chữ cái (có thể kèm chữ số), ví dụ m.")
    t = sp.Symbol(param)
    lines = _split_lines(text)
    if not lines:
        raise InputError("Chưa nhập phương trình nào.")
    if len(lines) > 6:
        raise InputError("Tối đa 6 phương trình.")
    sides, order = [], []
    for ln in lines:
        if ln.count("=") != 1:
            raise InputError(f"Phương trình '{ln.strip()}' phải có đúng một dấu '='.")
        left, right = ln.split("=")
        le, ln_names = parse_expr(left)
        re_, rn_names = parse_expr(right)
        sides.append(le - re_)
        for nm in ln_names + rn_names:
            if nm != param and nm not in order:
                order.append(nm)
    if not order:
        raise InputError("Hệ phương trình không chứa ẩn nào (ngoài tham số).")
    if len(order) > 6:
        raise InputError("Tối đa 6 ẩn.")
    unknowns = [sp.Symbol(n) for n in order]
    rows, rhs = [], []
    for e in sides:
        row, const = _linear_coeffs(e, unknowns, "Hệ có tham số")
        for c in row + [const]:
            if sp.Poly(c, t).degree() > 3:
                raise InputError("Hệ số theo tham số có bậc tối đa 3.")
        rows.append([sp.expand(c) for c in row])
        rhs.append(sp.expand(-const))
    return sp.Matrix(rows), sp.Matrix(rhs), order, t


def parse_linear_forms(text: str) -> Tuple[sp.Matrix, List[str]]:
    """Mỗi dòng là một thành phần của ánh xạ tuyến tính (biểu thức bậc nhất, không có hằng số) → (ma trận hệ số, tên biến)."""
    lines = _split_lines(text)
    if not lines:
        raise InputError("Chưa nhập thành phần nào của ánh xạ.")
    if len(lines) > 6:
        raise InputError("Tối đa 6 thành phần.")
    parsed, order = [], []
    for ln in lines:
        e, names = parse_expr(ln)
        parsed.append(e)
        order += [n for n in names if n not in order]
    if not order:
        raise InputError("Các thành phần không chứa biến nào.")
    if len(order) > 6:
        raise InputError("Tối đa 6 biến.")
    unknowns = [sp.Symbol(n) for n in order]
    rows = []
    for e in parsed:
        row, const = _linear_coeffs(e, unknowns, "Ánh xạ tuyến tính")
        if const != 0:
            raise InputError("Ánh xạ tuyến tính không được có số hạng hằng (f(0) phải bằng 0).")
        if any(not c.is_Rational for c in row):
            raise InputError("Hệ số phải là số hữu tỉ.")
        rows.append(row)
    return sp.Matrix(rows), order


def parse_quadratic_form(text: str) -> Tuple[sp.Matrix, List[str]]:
    """Dạng toàn phương q(x) = Σ aᵢⱼ xᵢxⱼ (thuần nhất bậc 2) → (ma trận đối xứng A với q = xᵀAx, tên biến)."""
    e, names = parse_expr(text)
    if not names:
        raise InputError("Dạng toàn phương phải chứa biến.")
    if len(names) > 5:
        raise InputError("Tối đa 5 biến.")
    xs = [sp.Symbol(n) for n in names]
    poly = sp.Poly(sp.expand(e), *xs)
    n = len(xs)
    A = sp.zeros(n, n)
    for mon, c in poly.terms():
        if sum(mon) != 2:
            raise InputError("Dạng toàn phương phải thuần nhất bậc 2 (mọi số hạng có bậc 2, không có hằng số hay số hạng bậc 1).")
        if not sp.Rational(c).is_Rational:
            raise InputError("Hệ số phải là số hữu tỉ.")
        idx = [i for i, k in enumerate(mon) for _ in range(k)]
        i, j = idx
        if i == j:
            A[i, i] += c
        else:
            A[i, j] += sp.Rational(c) / 2
            A[j, i] += sp.Rational(c) / 2
    return A, names
