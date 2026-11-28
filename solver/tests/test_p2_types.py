"""Kiểm thử 7 dạng bài thêm ở P2 (phạm vi CLO4): phép toán ma trận, biện luận hệ có tham số, tọa độ, chuyển cơ sở,
không gian con, ánh xạ tuyến tính, dạng toàn phương. So sánh trực tiếp với NumPy/SymPy ngay trong mã kiểm thử."""
import random
import re

import numpy as np
import sympy as sp
from django.test import SimpleTestCase

from solver.engine import PROBLEM_TYPES, InputError, solve
from solver.engine.exprparse import parse_expr, parse_linear_forms, parse_param_system, parse_quadratic_form
from solver.engine.parsing import parse_matrix


def rnd(rng, r, c, lo=-4, hi=4):
    return "\n".join(" ".join(str(rng.randint(lo, hi)) for _ in range(c)) for _ in range(r))


def as_matrix(text):
    return sp.Matrix(sp.sympify(text.split("= ", 1)[1]))


def F(M):
    return np.array(M.tolist(), dtype=float)


class DispatcherCoverage(SimpleTestCase):
    def test_every_problem_type_has_a_working_example(self):
        examples = {
            "determinant": {"matrix": "1 2\n3 4"}, "inverse": {"matrix": "1 2\n3 5"}, "rank": {"matrix": "1 2\n2 4"},
            "system": {"equations": "x+y=2\nx-y=0"}, "eigen": {"matrix": "2 1\n1 2"}, "independence": {"vectors": "1 0\n0 1"},
            "matrix_expr": {"matrix": "1 2\n3 4", "matrix2": "0 1\n1 0", "op": "mul"},
            "parametric": {"equations": "mx + y = 1\nx + my = 2"}, "coordinates": {"vectors": "1 0\n1 1", "vector": "3 2"},
            "basis_change": {"vectors": "1 0\n0 1", "vectors2": "1 1\n0 1"}, "subspace": {"equations": "x + y = 0"},
            "linear_map": {"method": "formula", "equations": "x + y\nx - y"}, "quadratic": {"equations": "x^2 + y^2"},
        }
        self.assertEqual(set(examples), set(PROBLEM_TYPES))
        for t, payload in examples.items():
            s = solve({"type": t, **payload})
            self.assertTrue(s.verified, t)


class MatrixExprTests(SimpleTestCase):
    def test_known_results(self):
        s = solve({"type": "matrix_expr", "op": "mul", "matrix": "1 2\n3 4", "matrix2": "5 6\n7 8"})
        self.assertEqual(as_matrix(s.answer_text), sp.Matrix([[19, 22], [43, 50]]))
        s = solve({"type": "matrix_expr", "op": "power", "matrix": "1 1\n1 0", "power": "6"})
        self.assertEqual(as_matrix(s.answer_text), sp.Matrix([[13, 8], [8, 5]]))  # Fibonacci
        s = solve({"type": "matrix_expr", "op": "power", "matrix": "2 1\n0 3", "power": "0"})
        self.assertEqual(as_matrix(s.answer_text), sp.eye(2))
        s = solve({"type": "matrix_expr", "op": "transpose", "matrix": "1 2 3\n4 5 6"})
        self.assertEqual(as_matrix(s.answer_text), sp.Matrix([[1, 4], [2, 5], [3, 6]]))
        s = solve({"type": "matrix_expr", "op": "lincomb", "matrix": "1 2\n3 4", "matrix2": "1 0\n0 1", "scalar": "2", "scalar2": "-1/2"})
        self.assertEqual(as_matrix(s.answer_text), sp.Matrix([[2 - sp.Rational(1, 2), 4], [6, 8 - sp.Rational(1, 2)]]))

    def test_errors_are_explained(self):
        cases = [({"op": "mul", "matrix": "1 2 3\n4 5 6", "matrix2": "1 2\n3 4"}, "số cột"),
                 ({"op": "add", "matrix": "1 2\n3 4", "matrix2": "1 2 3\n4 5 6"}, "cùng kích thước"),
                 ({"op": "power", "matrix": "1 2\n3 4", "power": "9"}, "số mũ"),
                 ({"op": "power", "matrix": "1 2 3\n4 5 6", "power": "2"}, "ma trận vuông"),
                 ({"op": "add", "matrix": "1 2\n3 4"}, "ma trận thứ hai"),
                 ({"op": "scale", "matrix": "1 2\n3 4"}, "số k")]
        for payload, frag in cases:
            with self.assertRaises(InputError) as cm:
                solve({"type": "matrix_expr", **payload})
            self.assertIn(frag.lower(), str(cm.exception).lower(), payload)

    def test_random_against_numpy(self):
        rng, n = random.Random(901), 0
        for _ in range(60):
            m, k, p = rng.randint(1, 4), rng.randint(1, 4), rng.randint(1, 4)
            A, B = rnd(rng, m, k), rnd(rng, k, p)
            s = solve({"type": "matrix_expr", "op": "mul", "matrix": A, "matrix2": B})
            self.assertTrue(np.allclose(F(as_matrix(s.answer_text)), F(parse_matrix(A)) @ F(parse_matrix(B))), (A, B))
            q = rng.randint(1, 4)
            S = rnd(rng, q, q)
            e = rng.randint(0, 5)
            s = solve({"type": "matrix_expr", "op": "power", "matrix": S, "power": str(e)})
            self.assertTrue(np.allclose(F(as_matrix(s.answer_text)), np.linalg.matrix_power(F(parse_matrix(S)), e)), (S, e))
            n += 2
        self.assertEqual(n, 120)


class ExprParserTests(SimpleTestCase):
    def test_valid_expressions(self):
        self.assertEqual(sp.expand(parse_expr("2x + 3(m-1)y - x/2")[0] - (sp.Rational(3, 2) * sp.Symbol("x") + 3 * (sp.Symbol("m") - 1) * sp.Symbol("y"))), 0)
        self.assertEqual(parse_expr("(m+1)^2")[1], ["m"])
        A, names = parse_quadratic_form("x^2 + 2xy - 3y^2 + 4yz + z^2")
        self.assertEqual((A.tolist(), names), ([[1, 1, 0], [1, -3, 2], [0, 2, 1]], ["x", "y", "z"]))
        A, names = parse_linear_forms("x + 2y\n3x - z")
        self.assertEqual((A.tolist(), names), ([[1, 2, 0], [3, 0, -1]], ["x", "y", "z"]))

    def test_rejects_malicious_or_unsupported_input(self):
        for bad in ["__import__('os').system('ls')", "x**2", "m^-1", "1/x", "2x^9", "x +", "(x", "x;y", "lambda: 1", "x" * 300,
                    "open('/etc/passwd')", "[1,2]", "x y z = 3"]:
            with self.assertRaises(InputError, msg=bad):
                parse_expr(bad)
        with self.assertRaises(InputError):
            parse_param_system("x*y + m = 1", "m")      # tích các ẩn: không tuyến tính
        with self.assertRaises(InputError):
            parse_param_system("x + y = m^4", "m")      # bậc theo tham số > 3
        with self.assertRaises(InputError):
            parse_linear_forms("x + 1")                 # hằng số
        with self.assertRaises(InputError):
            parse_quadratic_form("x^2 + x")             # không thuần nhất bậc 2


class ParametricTests(SimpleTestCase):
    def solve(self, eq, param="m"):
        return solve({"type": "parametric", "equations": eq, "param": param})

    def test_classic_3x3(self):
        s = self.solve("x + y + mz = 1\nx + my + z = m\nmx + y + z = m^2")
        self.assertTrue(s.verified)
        self.assertIn("m = -2: Hệ vô nghiệm", s.answer_text)
        self.assertIn("m = 1: Hệ có vô số nghiệm", s.answer_text)
        self.assertIn("Còn lại m: nghiệm duy nhất", s.answer_text)

    def test_known_small_cases(self):
        s = self.solve("mx + y = 1\nx + my = m")
        self.assertTrue(s.verified and "m = -1: Hệ có vô số nghiệm" in s.answer_text and "m = 1: Hệ có vô số nghiệm" in s.answer_text)
        s = self.solve("x + y = 1\n2x + 2y = m")
        self.assertTrue(s.verified and "m = 2: Hệ có vô số nghiệm" in s.answer_text and "Còn lại m: vô nghiệm" in s.answer_text)
        s = self.solve("x + y = m\nx - y = 1")
        self.assertTrue(s.verified)
        self.assertEqual(s.answer_text, "Mọi m: nghiệm duy nhất")
        s = self.solve("(m^2-2)x + y = 1\nx + y = m")  # giá trị đặc biệt vô tỉ ±√3
        self.assertTrue(s.verified and "sqrt(3)" in s.answer_text)

    def test_other_parameter_letter_and_nonsquare(self):
        s = self.solve("x + y + z = 1\nx + ty + 2z = t", "t")
        self.assertTrue(s.verified)
        self.assertIn("t = 1", s.answer_text)

    def test_scope_limits(self):
        with self.assertRaises(InputError):
            self.solve("x1 + x2 + x3 + x4 + x5 = m")  # 5 ẩn

    def test_random_systems_match_independent_sampling(self):
        """Độc lập với lõi: với 25 hệ ngẫu nhiên, hạng và dạng nghiệm tại 41 giá trị tham số (−10..10, bước 1/2)
        phải khớp việc lõi coi giá trị đó là đặc biệt hay không."""
        rng = random.Random(77)
        checked = 0
        for _ in range(25):
            n = rng.randint(2, 3)
            rows = rng.randint(2, 3)

            def coef():
                return f"({rng.randint(-2, 2)}+{rng.randint(-2, 2)}m)" if rng.random() < 0.5 else str(rng.randint(-2, 2))
            names = "xyz"[:n]
            eqs = []
            for _r in range(rows):
                lhs = " + ".join(f"{coef()}{names[j]}" for j in range(n))
                eqs.append(f"{lhs} = {coef()}")
            text = "\n".join(eqs)
            s = self.solve(text)
            if s.warnings:
                continue
            self.assertTrue(s.verified, text)
            A, b, nm, tt = parse_param_system(text, "m")
            special = {}
            for mm in re.finditer(r"m = ([^:]+): ([^;]+)", s.answer_text):
                special[sp.nsimplify(sp.sympify(mm.group(1)))] = mm.group(2)
            gen = re.search(r"(Mọi|Còn lại) m: ([^;]+)$", s.answer_text).group(2)
            for k in range(-20, 21):
                v = sp.Rational(k, 2)
                A0, b0 = A.subs(tt, v), b.subs(tt, v)
                rA, rAb = A0.rank(), A0.row_join(b0).rank()
                kind = "vô nghiệm" if rA < rAb else ("nghiệm duy nhất" if rA == n else "vô số nghiệm")
                reported = special.get(v, gen)
                self.assertIn(kind, reported.lower(), (text, v, kind, reported))
            checked += 1
        self.assertGreater(checked, 15)


class VectorSpaceTests(SimpleTestCase):
    def test_coordinates_random_against_numpy(self):
        rng, n = random.Random(31), 0
        for _ in range(40):
            k = rng.randint(2, 4)
            B = rnd(rng, k, k)
            v = " ".join(str(rng.randint(-5, 5)) for _ in range(k))
            Bm = F(parse_matrix(B)).T
            if abs(np.linalg.det(Bm)) < 1e-9:
                continue
            s = solve({"type": "coordinates", "vectors": B, "vector": v})
            got = [float(sp.Rational(x)) for x in re.findall(r"-?\d+(?:/\d+)?", s.answer_text.split("= ", 1)[1])]
            self.assertTrue(np.allclose(got, np.linalg.solve(Bm, np.array([int(x) for x in v.split()], dtype=float))), (B, v))
            n += 1
        self.assertGreater(n, 25)

    def test_coordinates_edge_cases(self):
        self.assertIn("Không phải cơ sở", solve({"type": "coordinates", "vectors": "1 2\n2 4", "vector": "1 1"}).answer_text)
        self.assertIn("không biểu diễn được", solve({"type": "coordinates", "vectors": "1 0 0\n0 1 0", "vector": "1 2 3"}).answer_text)
        self.assertEqual(solve({"type": "coordinates", "vectors": "1 0 0\n0 1 0", "vector": "2 3 0"}).answer_text, "[v]_B = [2, 3]")
        with self.assertRaises(InputError):
            solve({"type": "coordinates", "vectors": "1 0\n0 1", "vector": "1 2 3"})

    def test_basis_change_property(self):
        rng, n = random.Random(32), 0
        for _ in range(30):
            k = rng.randint(2, 3)
            B, Bp = rnd(rng, k, k), rnd(rng, k, k)
            Bm, Bpm = F(parse_matrix(B)).T, F(parse_matrix(Bp)).T
            if abs(np.linalg.det(Bm)) < 1e-9 or abs(np.linalg.det(Bpm)) < 1e-9:
                with self.assertRaises(InputError):
                    solve({"type": "basis_change", "vectors": B, "vectors2": Bp})
                continue
            s = solve({"type": "basis_change", "vectors": B, "vectors2": Bp})
            P = F(as_matrix(s.answer_text))
            self.assertTrue(np.allclose(Bpm @ P, Bm), (B, Bp))
            n += 1
        self.assertGreater(n, 15)

    def test_subspace_cases(self):
        s = solve({"type": "subspace", "equations": "x + y + z = 0\n2x - y = 0"})
        self.assertIn("dim S = 1", s.answer_text)
        self.assertIn("0 ∉ S", solve({"type": "subspace", "equations": "x + y = 1"}).answer_text)
        self.assertIn("không phải", solve({"type": "subspace", "equations": "x + y = 1\nx - y = 5"}).answer_text)
        self.assertIn("dim span = 2", solve({"type": "subspace", "vectors": "1 2 3\n2 4 6\n1 0 1"}).answer_text)

    def test_subspace_dimension_random(self):
        """dim S = (số ẩn xuất hiện) − hạng của ma trận hệ số thu gọn theo các ẩn xuất hiện (tính bằng NumPy)."""
        rng, n = random.Random(33), 0
        for _ in range(40):
            m, k = rng.randint(1, 3), rng.randint(2, 4)
            rows = [[rng.randint(-3, 3) for _ in range(k)] for _ in range(m)]
            used = [j for j in range(k) if any(r[j] != 0 for r in rows)]
            if not used or any(all(r[j] == 0 for j in range(k)) for r in rows):
                continue  # bỏ phương trình 0 = 0 hoặc hệ không có ẩn
            eq = "\n".join(" + ".join(f"{r[j]}{'xyzt'[j]}" for j in used if r[j] != 0) + " = 0" for r in rows)
            s = solve({"type": "subspace", "equations": eq})
            sub = np.array([[r[j] for j in used] for r in rows], dtype=float)
            expected = len(used) - np.linalg.matrix_rank(sub)
            self.assertIn(f"dim S = {expected}", s.answer_text, eq)
            self.assertTrue(s.verified, eq)
            n += 1
        self.assertGreater(n, 20)


class LinearMapTests(SimpleTestCase):
    def test_known(self):
        s = solve({"type": "linear_map", "method": "images", "vectors": "1 1\n1 2", "vectors2": "3 0\n1 1"})
        self.assertTrue(s.answer_text.startswith("A = [[5, -2], [-1, 1]]"))
        s = solve({"type": "linear_map", "method": "matrix", "matrix": "1 2\n3 4", "vectors": "1 1\n1 -1"})
        self.assertTrue(s.answer_text.startswith("[f]_B = [[5, -1], [-2, 0]]"))
        s = solve({"type": "linear_map", "method": "formula", "equations": "x + 2y - z\n2x + 4y - 2z\nx + y"})
        self.assertIn("dim ker = 1, dim Im = 2", s.answer_text)
        self.assertIn("không đơn ánh, không toàn ánh", s.answer_text)

    def test_errors(self):
        with self.assertRaises(InputError):
            solve({"type": "linear_map", "method": "images", "vectors": "1 2\n2 4", "vectors2": "1 0\n0 1"})
        with self.assertRaises(InputError):
            solve({"type": "linear_map", "method": "matrix", "matrix": "1 2 3\n4 5 6", "vectors": "1 0\n0 1"})
        with self.assertRaises(InputError):
            solve({"type": "linear_map", "method": "formula", "equations": "x + y + 1"})

    def test_kernel_image_dimensions_random(self):
        rng = random.Random(41)
        for _ in range(40):
            m, n = rng.randint(1, 4), rng.randint(1, 4)
            M = rnd(rng, m, n, -2, 2)
            s = solve({"type": "linear_map", "method": "matrix", "matrix": M})
            r = np.linalg.matrix_rank(F(parse_matrix(M)))
            self.assertIn(f"dim ker = {n - r}, dim Im = {r}", s.answer_text, M)
            self.assertTrue(s.verified, M)

    def test_basis_matrix_is_similar_to_original(self):
        rng, n = random.Random(42), 0
        for _ in range(30):
            k = rng.randint(2, 3)
            A, B = rnd(rng, k, k), rnd(rng, k, k)
            Bm = F(parse_matrix(B)).T
            if abs(np.linalg.det(Bm)) < 1e-9:
                continue
            s = solve({"type": "linear_map", "method": "matrix", "matrix": A, "vectors": B})
            fB = F(as_matrix(s.answer_text.split(";")[0]))
            self.assertTrue(np.allclose(fB, np.linalg.inv(Bm) @ F(parse_matrix(A)) @ Bm), (A, B))
            n += 1
        self.assertGreater(n, 15)


class QuadraticTests(SimpleTestCase):
    def test_known(self):
        self.assertIn("(p, q) = (3, 0); xác định dương", solve({"type": "quadratic", "equations": "x^2 + 2y^2 + 3z^2 + 2xy"}).answer_text)
        self.assertIn("(p, q) = (1, 1)", solve({"type": "quadratic", "equations": "x^2 + 4xy + y^2"}).answer_text)
        self.assertIn("nửa xác định dương", solve({"type": "quadratic", "equations": "x^2 + 2xy + y^2"}).answer_text)
        self.assertIn("(p, q) = (1, 1)", solve({"type": "quadratic", "equations": "2xy + 2yz"}).answer_text)  # đường chéo toàn 0
        self.assertIn("xác định âm", solve({"type": "quadratic", "equations": "-2x^2 - y^2 - z^2 + 2xy"}).answer_text)

    def test_signature_matches_numpy_eigenvalues(self):
        rng, n = random.Random(51), 0
        for _ in range(60):
            k = rng.randint(2, 4)
            B = np.array([[rng.randint(-3, 3) for _ in range(k)] for _ in range(k)])
            S = B + B.T
            text = "\n".join(" ".join(str(int(x)) for x in row) for row in S)
            s = solve({"type": "quadratic", "matrix": text})
            ev = np.linalg.eigvalsh(S.astype(float))
            p, q = int((ev > 1e-9).sum()), int((ev < -1e-9).sum())
            self.assertIn(f"(p, q) = ({p}, {q})", s.answer_text, text)
            self.assertTrue(s.verified, text)
            n += 1
        self.assertEqual(n, 60)

    def test_input_errors(self):
        with self.assertRaises(InputError):
            solve({"type": "quadratic", "matrix": "1 2\n3 4"})  # không đối xứng
        with self.assertRaises(InputError):
            solve({"type": "quadratic", "equations": "x^2 + y"})
