"""Kiểm thử tính đúng đắn toán học của lõi giải toán.

Chạy: python manage.py test solver
"""
import random
import re

import numpy as np
import sympy as sp
from django.test import SimpleTestCase

from solver.engine import InputError, solve
from solver.engine.parsing import parse_equations, parse_matrix


def run(**kw):
    return solve(kw)


class ParsingTests(SimpleTestCase):
    def test_matrix_fraction_decimal(self):
        M = parse_matrix("1/2 0.25\n-3, 4")
        self.assertEqual(M, sp.Matrix([[sp.Rational(1, 2), sp.Rational(1, 4)], [-3, 4]]))

    def test_rejects_code_injection(self):
        for bad in ["__import__('os')", "1 2\n3 x", "1 2\n3", "1/0 2", "1e5 2"]:
            with self.assertRaises(InputError):
                parse_matrix(bad)

    def test_size_limit(self):
        with self.assertRaises(InputError):
            parse_matrix("\n".join(" ".join(["1"] * 9) for _ in range(9)))

    def test_equations(self):
        A, b, names = parse_equations("2x + y - z = 3\nx - 2y = -1/2\n-x + 3z + 1 = y")
        self.assertEqual(names, ["x", "y", "z"])
        self.assertEqual(A, sp.Matrix([[2, 1, -1], [1, -2, 0], [-1, -1, 3]]))
        self.assertEqual(b, sp.Matrix([3, sp.Rational(-1, 2), -1]))

    def test_equations_reject_nonlinear(self):
        for bad in ["x^2 + y = 1", "x*y = 2", "(x+1) = 2", "x + y"]:
            with self.assertRaises(InputError):
                parse_equations(bad)


class KnownResultTests(SimpleTestCase):
    def test_det_values(self):
        self.assertEqual(sp.sympify(run(type="determinant", matrix="2 1\n5 3").answer_text.split("= ")[1]), 1)
        s = run(type="determinant", matrix="2 0 1 3\n1 1 0 2\n0 3 1 1\n4 1 2 0")
        self.assertTrue(s.verified)
        self.assertIn("-32", s.answer_text)

    def test_det_all_methods_agree(self):
        M = "3 1 2\n0 4 1\n2 5 6"
        vals = {run(type="determinant", matrix=M, method=m).answer_text for m in ("auto", "cofactor", "elimination")}
        self.assertEqual(len(vals), 1)

    def test_det_zero_edge(self):
        for m in ("auto", "cofactor", "elimination"):
            s = run(type="determinant", matrix="1 2 3\n2 4 6\n0 1 1", method=m)
            self.assertTrue(s.verified)
            self.assertEqual(s.answer_text, "det A = 0")

    def test_det_requires_square(self):
        with self.assertRaises(InputError):
            run(type="determinant", matrix="1 2 3\n4 5 6")

    def test_inverse(self):
        s = run(type="inverse", matrix="1 2 3\n0 1 4\n5 6 0")
        self.assertTrue(s.verified)
        self.assertIn("[[-24, 18, 5], [20, -15, -4], [-5, 4, 1]]", s.answer_text)

    def test_inverse_singular(self):
        s = run(type="inverse", matrix="1 2\n2 4")
        self.assertTrue(s.verified)
        self.assertIn("không khả nghịch", s.answer_text)

    def test_rank_edge_cases(self):
        self.assertEqual(run(type="rank", matrix="0 0\n0 0").answer_text, "rank A = 0")
        self.assertEqual(run(type="rank", matrix="1 2 3").answer_text, "rank A = 1")
        self.assertEqual(run(type="rank", matrix="1 2 3\n2 4 6\n1 0 1").answer_text, "rank A = 2")

    def test_system_unique_gauss_and_cramer(self):
        eq = "x + y + z = 6\n2y + 5z = -4\n2x + 5y - z = 27"
        for m in ("gauss", "cramer"):
            s = run(type="system", equations=eq, method=m)
            self.assertTrue(s.verified, m)
            self.assertIn("x = 5, y = 3, z = -2", s.answer_text)

    def test_system_inconsistent(self):
        s = run(type="system", equations="x + y = 1\nx + y = 2")
        self.assertTrue(s.verified)
        self.assertEqual(s.answer_text, "Hệ vô nghiệm")

    def test_system_infinite(self):
        s = run(type="system", equations="x + y + z = 1\n2x + 2y + 2z = 2")
        self.assertTrue(s.verified)
        self.assertIn("vô số nghiệm", s.answer_text)

    def test_system_homogeneous_nontrivial(self):
        s = run(type="system", matrix="1 2 3\n2 4 6", vector="0 0")
        self.assertTrue(s.verified)
        self.assertIn("vô số nghiệm", s.answer_text)

    def test_system_overdetermined_consistent(self):
        s = run(type="system", equations="x + y = 3\nx - y = 1\n2x + y = 5")
        self.assertTrue(s.verified)
        self.assertIn("x = 2, y = 1", s.answer_text)

    def test_cramer_falls_back_when_singular(self):
        s = run(type="system", equations="x + y = 2\n2x + 2y = 4", method="cramer")
        self.assertTrue(s.verified)
        self.assertTrue(s.warnings)

    def test_independence(self):
        s = run(type="independence", vectors="1 2 3\n2 4 6\n1 0 1")
        self.assertTrue(s.verified)
        self.assertIn("v1, v3", s.answer_text)
        self.assertTrue(run(type="independence", vectors="1 0 0\n0 1 0\n0 0 1").verified)
        self.assertIn("Độc lập", run(type="independence", vectors="1 0 0\n0 1 0\n0 0 1").answer_text)

    def test_independence_zero_vector_and_more_vectors_than_dim(self):
        s = run(type="independence", vectors="0 0\n1 2\n3 4")
        self.assertTrue(s.verified)
        self.assertIn("Phụ thuộc", s.answer_text)

    def test_eigen_cases(self):
        s = run(type="eigen", matrix="2 0 0\n0 3 4\n0 4 9")      # đối xứng, trị riêng 1, 2, 11? kiểm chứng bên dưới
        self.assertTrue(s.verified)
        self.assertEqual(s.answer_text, "A chéo hóa được")
        s = run(type="eigen", matrix="4 1\n0 4")                  # khuyết
        self.assertTrue(s.verified)
        self.assertEqual(s.answer_text, "A không chéo hóa được")
        s = run(type="eigen", matrix="0 -1\n1 0")                 # quay 90°, trị riêng phức
        self.assertTrue(s.verified)
        self.assertIn("phức", s.answer_text)
        s = run(type="eigen", matrix="1 2\n3 4")                  # trị riêng vô tỉ bậc hai
        self.assertTrue(s.verified)
        self.assertEqual(s.answer_text, "A chéo hóa được")

    def test_eigen_out_of_scope_is_flagged_not_wrong(self):
        s = run(type="eigen", matrix="1 2 3\n4 5 6\n7 8 10")
        self.assertTrue(s.warnings)
        self.assertIn("gần đúng", s.answer_text)

    def test_eigen_size_limit(self):
        with self.assertRaises(InputError):
            run(type="eigen", matrix="\n".join(" ".join(["1"] * 5) for _ in range(5)))


class RandomizedAgainstNumpy(SimpleTestCase):
    """Đối chiếu độc lập với NumPy trên ma trận ngẫu nhiên (hạt giống cố định → tái lập được)."""

    def rnd(self, rng, r, c, lo=-6, hi=6):
        return "\n".join(" ".join(str(rng.randint(lo, hi)) for _ in range(c)) for _ in range(r))

    def test_det_inverse_rank(self):
        rng = random.Random(2026)
        for _ in range(60):
            n = rng.randint(1, 5)
            M = self.rnd(rng, n, n)
            A = np.array(parse_matrix(M).tolist(), dtype=float)
            d = run(type="determinant", matrix=M)
            self.assertTrue(d.verified, M)
            self.assertAlmostEqual(float(sp.sympify(d.answer_text.split("= ")[1])), np.linalg.det(A), places=5)
            self.assertTrue(run(type="inverse", matrix=M).verified, M)
            self.assertTrue(run(type="rank", matrix=M).verified, M)

    def test_rank_rectangular(self):
        rng = random.Random(7)
        for _ in range(40):
            r, c = rng.randint(1, 5), rng.randint(1, 5)
            M = self.rnd(rng, r, c, -3, 3)
            s = run(type="rank", matrix=M)
            self.assertTrue(s.verified, M)
            self.assertEqual(int(s.answer_text.split("= ")[1]),
                             np.linalg.matrix_rank(np.array(parse_matrix(M).tolist(), dtype=float)))

    def test_systems(self):
        rng = random.Random(11)
        for _ in range(50):
            m, n = rng.randint(1, 4), rng.randint(1, 4)
            A = self.rnd(rng, m, n, -4, 4)
            b = " ".join(str(rng.randint(-4, 4)) for _ in range(m))
            for meth in ("gauss", "cramer"):
                s = run(type="system", matrix=A, vector=b, method=meth)
                self.assertTrue(s.verified, (A, b, meth))

    def test_independence(self):
        rng = random.Random(5)
        for _ in range(40):
            k, n = rng.randint(1, 5), rng.randint(1, 5)
            s = run(type="independence", vectors=self.rnd(rng, k, n, -3, 3))
            self.assertTrue(s.verified)

    def test_eigen_symmetric_integer(self):
        rng = random.Random(3)
        for _ in range(25):
            n = rng.randint(2, 3)
            B = sp.Matrix(n, n, lambda i, j: rng.randint(-3, 3))
            S = B + B.T
            text = "\n".join(" ".join(str(S[i, j]) for j in range(n)) for i in range(n))
            s = run(type="eigen", matrix=text)
            self.assertTrue(s.verified or s.warnings, text)
            if not s.warnings:
                self.assertTrue(s.verified, text)


class DirectNumpyComparisons(SimpleTestCase):
    """So sánh TRỰC TIẾP trong mã kiểm thử (không dựa vào cờ `verified` của lõi) với NumPy."""

    def rnd(self, rng, r, c, lo=-5, hi=5):
        return "\n".join(" ".join(str(rng.randint(lo, hi)) for _ in range(c)) for _ in range(r))

    def test_inverse_matches_numpy(self):
        rng, checked = random.Random(2027), 0
        for _ in range(80):
            k = rng.randint(2, 5)
            M = self.rnd(rng, k, k)
            A = np.array(parse_matrix(M).tolist(), dtype=float)
            if abs(np.linalg.det(A)) < 1e-9:
                continue  # ma trận suy biến: đã có kiểm thử riêng
            s = run(type="inverse", matrix=M)
            inv = np.array(sp.Matrix(sp.sympify(s.answer_text.split("= ", 1)[1])).tolist(), dtype=float)
            self.assertTrue(np.allclose(inv, np.linalg.inv(A), atol=1e-8), M)
            self.assertTrue(np.allclose(A @ inv, np.eye(k), atol=1e-8), M)
            checked += 1
        self.assertGreater(checked, 50)

    def test_square_system_solution_matches_numpy_solve(self):
        rng, checked = random.Random(2028), 0
        for _ in range(80):
            k = rng.randint(1, 4)
            M = self.rnd(rng, k, k)
            b = [rng.randint(-5, 5) for _ in range(k)]
            A = np.array(parse_matrix(M).tolist(), dtype=float)
            if abs(np.linalg.det(A)) < 1e-9:
                continue
            expected = np.linalg.solve(A, np.array(b, dtype=float))
            for meth in ("gauss", "cramer"):
                s = run(type="system", matrix=M, vector=" ".join(map(str, b)), method=meth)
                got = [float(sp.Rational(v)) for v in re.findall(r"x\d+ = (-?\d+(?:/\d+)?)", s.answer_text)]
                self.assertTrue(np.allclose(got, expected, atol=1e-8), (M, b, meth, got, expected))
            checked += 1
        self.assertGreater(checked, 50)
