"""Kiểm thử từng bước giải bằng cách áp dụng lại phép biến đổi hiển thị (xem solver/step_replay.py)."""
import random
from fractions import Fraction

from django.test import SimpleTestCase

from solver.engine import solve
from solver.step_replay import apply_ops, parse_matrix, replay, rnd, run_replay


class StepReplayTests(SimpleTestCase):
    def test_rank_steps(self):
        rng, n = random.Random(101), 0
        for _ in range(40):
            M = rnd(rng, rng.randint(1, 5), rng.randint(1, 5))
            n += replay(solve({"type": "rank", "matrix": M}), "Đề bài")
        self.assertGreater(n, 40)

    def test_inverse_steps(self):
        rng, n = random.Random(102), 0
        for _ in range(40):
            k = rng.randint(2, 5)
            M = rnd(rng, k, k)
            s = solve({"type": "inverse", "matrix": M})
            if "không khả nghịch" in s.answer_text:
                continue
            n += replay(s, "Lập ma trận mở rộng")
        self.assertGreater(n, 40)

    def test_system_gauss_steps(self):
        rng, n = random.Random(103), 0
        for _ in range(40):
            m, k = rng.randint(1, 4), rng.randint(1, 4)
            s = solve({"type": "system", "matrix": rnd(rng, m, k), "vector": " ".join(str(rng.randint(-4, 4)) for _ in range(m)),
                       "method": "gauss"})
            n += replay(s, "Viết dưới dạng ma trận")
        self.assertGreater(n, 30)

    def test_independence_steps(self):
        rng, n = random.Random(104), 0
        for _ in range(40):
            n += replay(solve({"type": "independence", "vectors": rnd(rng, rng.randint(1, 5), rng.randint(1, 5), -3, 3)}), "Chuyển về hệ phương trình thuần nhất")
        self.assertGreater(n, 30)

    def test_determinant_elimination_steps_and_value(self):
        rng, n = random.Random(105), 0
        for _ in range(40):
            k = rng.randint(2, 5)
            M = rnd(rng, k, k)
            s = solve({"type": "determinant", "matrix": M, "method": "elimination"})
            n += replay(s, "Đề bài")
        self.assertGreater(n, 20)

    def test_eigenvector_reduction_steps_for_integer_eigenvalues(self):
        n = 0
        for M in ("2 0 0\n0 3 4\n0 4 9", "2 1\n1 2", "4 1\n0 4", "1 1 0\n0 1 1\n0 0 2", "3 0\n0 5"):
            s = solve({"type": "eigen", "matrix": M})
            state = None
            for st in s.steps:
                if st.title.startswith("Vector riêng ứng với") and st.latex:
                    state = None  # bắt đầu khối mới: ma trận (A-λI) rồi mới có cột 0
                if st.title == "Đề bài":
                    continue
                if st.latex and "R_{" not in st.latex[0] and len(st.latex) == 1 and st.title.startswith("Vector riêng ứng với"):
                    mat = parse_matrix(st.latex[0])
                    state = [row + [Fraction(0)] for row in mat] if mat else None
                    continue
                if state is not None and len(st.latex) >= 2 and "R_{" in st.latex[0]:
                    nxt = parse_matrix(st.latex[-1])
                    self.assertEqual(apply_ops(state, st.latex[0]), nxt, st.title)
                    state, n = nxt, n + 1
        self.assertGreater(n, 5)

    def test_parser_rejects_unknown_operation(self):
        with self.assertRaises(AssertionError):
            apply_ops([[Fraction(1)]], r"R_{1} \to R_{1} * R_{1}")
