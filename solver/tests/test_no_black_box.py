"""Chốt chặn nguyên tắc P1: không có giá trị hiển thị nào do hàm thư viện tính sẵn.

Ghi lại mọi lần gọi các hàm SymPy nhạy cảm (det, inv, rank, charpoly, roots, factor, solve...) xuất phát từ mã của lõi
(`solver/engine/`) và khẳng định chúng chỉ nằm trong các hàm đối chiếu `_verify*`.
"""
import random
import sys
from contextlib import ExitStack
from unittest import mock

import sympy as sp
from django.test import SimpleTestCase

from solver.engine import solve
from solver.step_replay import replay_blocks, rnd

MATRIX_METHODS = ("det", "inv", "rank", "charpoly", "rref", "nullspace", "eigenvals", "eigenvects", "diagonalize")
SYMPY_FUNCS = ("roots", "factor_list", "factor", "solve", "linsolve", "nroots", "nsolve")


def problems():
    P = []
    for m, meth in (("2 1\n5 3", "auto"), ("1 2 3\n0 1 4\n5 6 0", "auto"), ("1 2 3\n0 1 4\n5 6 0", "cofactor"),
                    ("2 0 1 3\n1 1 0 2\n0 3 1 1\n4 1 2 0", "auto"), ("2 0 1 3\n1 1 0 2\n0 3 1 1\n4 1 2 0", "cofactor"),
                    ("2 0 1 3 1\n1 1 0 2 0\n0 3 1 1 2\n4 1 2 0 1\n1 0 0 2 3", "cofactor"), ("1 2 3\n2 4 6\n0 1 1", "elimination")):
        P.append({"type": "determinant", "matrix": m, "method": meth})
    for m in ("1 2 3\n0 1 4\n5 6 0", "1 2\n2 4", "2 1 0 0\n1 2 1 0\n0 1 2 1\n0 0 1 2", "1 2 3 4\n2 4 6 8\n0 1 0 1\n1 1 1 1"):
        P.append({"type": "inverse", "matrix": m})
    P.append({"type": "rank", "matrix": "1 2 3\n2 4 6\n1 0 1"})
    for eq, meth in (("x+y+z=6\n2y+5z=-4\n2x+5y-z=27", "gauss"), ("x+y=1\nx+y=2", "gauss"), ("x+y+z=1\n2x+2y+2z=2", "gauss"),
                     ("x+y+z=6\n2y+5z=-4\n2x+5y-z=27", "cramer"), ("x+y=2\n2x+2y=4", "cramer")):
        P.append({"type": "system", "equations": eq, "method": meth})
    P.append({"type": "system", "matrix": "2 1 0 1\n1 3 1 0\n0 1 4 2\n1 0 2 5", "vector": "1 2 3 4", "method": "cramer"})
    P.append({"type": "independence", "vectors": "1 2 3\n2 4 6\n1 0 1"})
    for m in ("2 0 0\n0 3 4\n0 4 9", "2 1\n1 2", "4 1\n0 4", "0 -1\n1 0", "1 2\n3 4", "1 2 3\n4 5 6\n7 8 10",
              "1 2 0 0\n3 4 0 0\n0 0 0 1\n0 0 1 1", "2 1 0 0\n1 2 1 0\n0 1 2 1\n0 0 1 2", "1 1 0 0\n0 1 0 0\n0 0 3 0\n0 0 0 3"):
        P.append({"type": "eigen", "matrix": m})
    P += [
        {"type": "matrix_expr", "op": "mul", "matrix": "1 2\n3 4", "matrix2": "5 6\n7 8"},
        {"type": "matrix_expr", "op": "power", "matrix": "1 1\n1 0", "power": "5"},
        {"type": "matrix_expr", "op": "lincomb", "matrix": "1 2\n3 4", "matrix2": "1 0\n0 1", "scalar": "2", "scalar2": "-1"},
        {"type": "parametric", "equations": "x + y + mz = 1\nx + my + z = m\nmx + y + z = m^2"},
        {"type": "parametric", "equations": "(m^2-2)x + y = 1\nx + y = m"},
        {"type": "parametric", "equations": "x + y + z = 1\nx + my + 2z = m"},
        {"type": "coordinates", "vectors": "1 1 0\n0 1 1\n1 0 1", "vector": "2 3 5"},
        {"type": "basis_change", "vectors": "1 0\n1 1", "vectors2": "1 1\n0 1"},
        {"type": "subspace", "equations": "x + y + z = 0\n2x - y = 0"},
        {"type": "subspace", "vectors": "1 2 3\n2 4 6\n1 0 1"},
        {"type": "linear_map", "method": "formula", "equations": "x + 2y - z\n2x + 4y - 2z\nx + y"},
        {"type": "linear_map", "method": "images", "vectors": "1 1\n1 2", "vectors2": "3 0\n1 1"},
        {"type": "linear_map", "method": "matrix", "matrix": "1 2\n3 4", "vectors": "1 1\n1 -1"},
        {"type": "quadratic", "equations": "x^2 + 4xy + y^2"},
        {"type": "quadratic", "equations": "2xy + 2yz"},
    ]
    return P


class NoBlackBoxTests(SimpleTestCase):
    def test_library_functions_only_called_from_verify_functions(self):
        calls = []

        def spy(orig, label):
            def wrapper(*a, **k):
                f = sys._getframe(1)
                while f.f_code.co_name.startswith("<") and f.f_back is not None:  # biểu thức sinh/lambda: lấy hàm chứa nó
                    f = f.f_back
                if "/solver/engine/" in f.f_code.co_filename.replace("\\", "/"):
                    calls.append((label, f.f_code.co_name))
                return orig(*a, **k)
            return wrapper

        with ExitStack() as stack:
            for name in MATRIX_METHODS:
                if hasattr(sp.Matrix, name):
                    stack.enter_context(mock.patch.object(sp.Matrix, name, spy(getattr(sp.Matrix, name), f"Matrix.{name}")))
            for name in SYMPY_FUNCS:
                stack.enter_context(mock.patch.object(sp, name, spy(getattr(sp, name), f"sympy.{name}")))
            for pl in problems():
                s = solve(pl)
                self.assertTrue(s.verified or s.warnings, pl)
        outside = sorted({c for c in calls if not c[1].startswith("_verify")})
        self.assertEqual(outside, [], f"Hàm thư viện bị gọi ngoài phần đối chiếu: {outside}")
        self.assertGreater(len(calls), 20)  # bảo đảm chốt chặn thật sự ghi nhận các lần đối chiếu

    def test_sub_determinants_are_shown_step_by_step(self):
        s = solve({"type": "determinant", "matrix": "2 0 1 3\n1 1 0 2\n0 3 1 1\n4 1 2 0", "method": "cofactor"})
        titles = [st.title for st in s.steps]
        self.assertTrue(any(t.startswith("Tính $M_{") for t in titles))
        c = solve({"type": "system", "matrix": "2 1 0\n1 3 1\n0 1 4", "vector": "1 2 3", "method": "cramer"})
        titles = [st.title for st in c.steps]
        self.assertIn("Tính $\\Delta$", titles)
        self.assertEqual(sum(t.startswith("Tính $\\Delta_{") for t in titles), 3)
        e = solve({"type": "eigen", "matrix": "2 1\n1 2"})
        titles = [st.title for st in e.steps]
        self.assertIn("Tính $p(\\lambda)$", titles)
        self.assertTrue(any("công thức nghiệm bậc hai" in t for t in titles))

    def test_inverse_condition_uses_stepwise_det_or_pivot_criterion(self):
        small = solve({"type": "inverse", "matrix": "1 2 3\n0 1 4\n5 6 0"})
        self.assertIn("Tính $\\det A$", [st.title for st in small.steps])
        big = solve({"type": "inverse", "matrix": "1 2 3 4\n2 4 6 8\n0 1 0 1\n1 1 1 1"})
        self.assertEqual(big.answer_text, "A không khả nghịch")
        self.assertNotIn("Tính $\\det A$", [st.title for st in big.steps])
        self.assertTrue(big.verified)

    def test_embedded_determinant_blocks_replay_correctly(self):
        rng, n = random.Random(31), 0
        for _ in range(25):
            k = rng.randint(4, 5)
            n += replay_blocks(solve({"type": "determinant", "matrix": rnd(rng, k, k), "method": "cofactor"}))
            kk = rng.randint(3, 4)
            n += replay_blocks(solve({"type": "system", "matrix": rnd(rng, kk, kk), "method": "cramer",
                                      "vector": " ".join(str(rng.randint(-4, 4)) for _ in range(kk))}))
        self.assertGreater(n, 100)

    def test_eigen_scope_matches_sympy_factorization(self):
        """Phạm vi trả lời chính xác của lõi khớp với việc đa thức đặc trưng có nhân tử bất khả quy bậc > 2 hay không."""
        rng, in_scope, out_scope = random.Random(55), 0, 0
        for _ in range(60):
            k = rng.randint(2, 4)
            M = rnd(rng, k, k, -3, 3)
            s = solve({"type": "eigen", "matrix": M})
            lam = sp.Symbol("lambda")
            A = sp.Matrix([[int(x) for x in r.split()] for r in M.split("\n")])
            _, factors = sp.factor_list(A.charpoly(lam).as_expr(), lam)
            too_big = any(sp.degree(f, lam) > 2 for f, _ in factors)
            self.assertEqual(bool(s.warnings), too_big, M)
            if not too_big:
                self.assertTrue(s.verified, M)
                in_scope += 1
            else:
                out_scope += 1
        self.assertGreater(in_scope, 15)
        self.assertGreater(out_scope, 5)  # phải có cả hai nhánh để phép so khớp có ý nghĩa
