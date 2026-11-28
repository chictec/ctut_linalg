"""Kiểm thử engine trực quan hóa 2D: đúng hình học (kiểm tra trực tiếp trên dữ liệu hình), kiểm tra tham số, JSON hợp lệ."""
import json
import math
import random
import time
from fractions import Fraction

import numpy as np
from django.test import SimpleTestCase

from solver.engine import solve
from visualization.engine import TEMPLATES, VizError, render
from visualization.engine.catalog import PLANNED_3D
from visualization.engine.params import validate_params

RNG_SEED = 20261030


def poly_area(tr):
    """Diện tích đa giác (công thức dây giày) từ trace scatter đóng kín."""
    xs, ys = tr["x"], tr["y"]
    return abs(sum(xs[i] * ys[i + 1] - xs[i + 1] * ys[i] for i in range(len(xs) - 1))) / 2


def pts(tr):
    return [(x, y) for x, y in zip(tr["x"], tr["y"]) if x is not None]


def rnd_mat(rng, lo=-5, hi=5):
    return [[rng.randint(lo, hi) for _ in range(2)] for _ in range(2)]


def rand_params(rng, spec):
    out = {}
    for k, s in spec["schema"]["properties"].items():
        t = s["type"]
        out[k] = (round(rng.uniform(-5, 5), 1) if t == "number" else [round(rng.uniform(-6, 6), 1) for _ in range(s["dim"])] if t == "vector"
                  else [[round(rng.uniform(-6, 6), 1) for _ in range(s["cols"])] for _ in range(s["rows"])] if t == "matrix" else rng.random() < 0.5)
    return out


class CatalogTests(SimpleTestCase):
    def test_every_template_has_a_builder_and_valid_defaults(self):
        self.assertEqual(len(TEMPLATES), 6)
        for slug, t in TEMPLATES.items():
            self.assertEqual(t["dimension"], 2, slug)
            self.assertTrue(t["prompts"] and t["description"], slug)
            r = render(slug)
            self.assertEqual(r["params"].keys(), t["defaults"].keys())
            json.dumps(r, allow_nan=False)  # JSON chặt: không NaN/Infinity

    def test_planned_3d_are_listed_but_not_available(self):
        from visualization.engine import describe
        d = {x["slug"]: x for x in describe()}
        for p in PLANNED_3D:
            self.assertFalse(d[p["slug"]]["available"])
            self.assertEqual(d[p["slug"]]["dimension"], 3)
            with self.assertRaises(VizError):
                render(p["slug"])
        self.assertTrue(all(d[s]["available"] for s in TEMPLATES))

    def test_frames_are_structurally_consistent(self):
        rng = random.Random(RNG_SEED)
        for slug, t in TEMPLATES.items():
            for _ in range(5):
                r = render(slug, rand_params(rng, t))
                f = r["figure"]
                n = len(f["data"])
                names = [fr["name"] for fr in f.get("frames", [])]
                self.assertEqual(len(names), len(set(names)), slug)
                for fr in f.get("frames", []):
                    self.assertEqual(len(fr["traces"]), len(fr["data"]), slug)
                    self.assertTrue(all(0 <= i < n for i in fr["traces"]), slug)
                # điều khiển hoạt hình và chú giải do trang HTML vẽ: layout Plotly không được chứa chúng
                for key in ("sliders", "updatemenus", "legend"):
                    self.assertNotIn(key, f["layout"], slug)
                self.assertIs(f["layout"]["showlegend"], False, slug)
                if names:
                    a = r["animation"]
                    self.assertEqual(a["frames"], names, slug)
                    self.assertEqual(len(a["texts"]), len(names), slug)
                    self.assertTrue(0 <= a["active"] < len(names) and a["duration"] > 0, slug)
                else:
                    self.assertIsNone(r["animation"], slug)

    def test_legend_entries_are_unique_valid_and_group_arrow_heads(self):
        rng = random.Random(RNG_SEED)
        for slug, t in TEMPLATES.items():
            r = render(slug, rand_params(rng, t))
            data, legend = r["figure"]["data"], r["legend"]
            self.assertTrue(legend, slug)
            names = [e["name"] for e in legend]
            self.assertEqual(len(names), len(set(names)), slug)
            for e in legend:
                self.assertTrue(e["name"] and e["color"] and e["kind"] in ("line", "fill", "marker"), (slug, e))
                self.assertEqual(e["traces"], [i for i, d in enumerate(data) if d.get("name") == e["name"]], (slug, e))
                self.assertTrue(all(0 <= i < len(data) for i in e["traces"]))
        v = {e["name"]: e for e in render("vector-2d3d")["legend"]}
        self.assertEqual(len(v["u"]["traces"]), 2)  # đoạn thân + đầu mũi tên bật/tắt cùng nhau

    def test_hidden_grid_is_not_listed_in_legend(self):
        shown = [e["name"] for e in render("linear-map-2d", {"show_grid": True})["legend"]]
        hidden = [e["name"] for e in render("linear-map-2d", {"show_grid": False})["legend"]]
        self.assertIn("Lưới sau biến đổi", shown)
        self.assertNotIn("Lưới sau biến đổi", hidden)

    def test_figure_titles_fit_narrow_screens(self):
        for slug in TEMPLATES:
            self.assertLessEqual(len(render(slug)["figure"]["layout"]["title"]["text"]), 32, slug)

    def test_render_is_fast(self):
        rng = random.Random(RNG_SEED)
        worst = 0.0
        for slug, t in TEMPLATES.items():
            for _ in range(30):
                p = rand_params(rng, t)
                t0 = time.perf_counter()
                render(slug, p)
                worst = max(worst, time.perf_counter() - t0)
        self.assertLess(worst, 0.1, f"render chậm nhất {worst * 1000:.1f} ms")


class ParamValidationTests(SimpleTestCase):
    def test_bad_inputs_are_rejected_with_vietnamese_messages(self):
        bad = [("determinant-area", {"A": [[1, 2], [3]]}, "ma trận 2×2"), ("determinant-area", {"A": [[1, 2], [3, 4], [5, 6]]}, "ma trận 2×2"),
               ("determinant-area", {"A": "1 2 3 4"}, "ma trận 2×2"), ("determinant-area", {"A": [[1, 2], [3, "4"]]}, "phải là một số"),
               ("determinant-area", {"A": [[1, 2], [3, True]]}, "phải là một số"), ("determinant-area", {"A": [[1, 2], [3, None]]}, "phải là một số"),
               ("determinant-area", {"A": [[1, 2], [3, float("nan")]]}, "hữu hạn"), ("determinant-area", {"A": [[1, 2], [3, float("inf")]]}, "hữu hạn"),
               ("determinant-area", {"A": [[1, 2], [3, 1e308]]}, "không quá 100"), ("determinant-area", {"A": [[1, 2], [3, 101]]}, "không quá 100"),
               ("determinant-area", {"B": [[1, 2], [3, 4]]}, "không được hỗ trợ"), ("determinant-area", [1, 2], "đối tượng JSON"),
               ("linear-map-2d", {"show_grid": "true"}, "đúng hoặc sai"), ("linear-map-2d", {"show_grid": 1}, "đúng hoặc sai"),
               ("vector-2d3d", {"u": [1, 2, 3]}, "đúng 2 số"), ("vector-2d3d", {"u": 5}, "đúng 2 số"), ("vector-2d3d", {"a": [1]}, "phải là một số"),
               ("lines-planes", {"system": [[1, 2], [3, 4]]}, "ma trận 2×3"), ("no-such-template", {}, "không tồn tại")]
        for slug, params, frag in bad:
            with self.assertRaises(VizError, msg=(slug, params)) as cm:
                render(slug, params)
            self.assertIn(frag, str(cm.exception), (slug, params))

    def test_partial_and_empty_params_use_defaults(self):
        r = render("determinant-area", None)
        self.assertEqual(r["params"], TEMPLATES["determinant-area"]["defaults"])
        r = render("vector-2d3d", {"a": 2})
        self.assertEqual(r["params"]["a"], 2)
        self.assertEqual(r["params"]["u"], TEMPLATES["vector-2d3d"]["defaults"]["u"])

    def test_boundary_values_are_accepted(self):
        render("determinant-area", {"A": [[100, -100], [100, -100]]})
        render("vector-2d3d", {"u": [0, 0], "v": [0, 0], "a": 0, "b": 0})
        render("linear-map-2d", {"A": [[0, 0], [0, 0]], "show_grid": False})

    def test_schema_validator_rejects_unknown_type_as_programming_error(self):
        with self.assertRaises(AssertionError):
            validate_params({"properties": {"x": {"type": "tensor"}}}, {"x": 1}, {})


class DeterminantAreaTests(SimpleTestCase):
    def test_area_equals_abs_det_and_colour_follows_sign(self):
        rng = random.Random(RNG_SEED)
        for _ in range(200):
            A = rnd_mat(rng, -6, 6)
            det = A[0][0] * A[1][1] - A[0][1] * A[1][0]
            f = render("determinant-area", {"A": A})["figure"]
            self.assertAlmostEqual(poly_area(f["data"][1]), abs(det), places=5, msg=A)
            fill = f["data"][1]["fillcolor"]
            expect = "rgba(138,148,166" if det == 0 else ("rgba(31,119,180" if det > 0 else "rgba(255,127,14")
            self.assertTrue(fill.startswith(expect), (A, fill))

    def test_columns_are_images_of_basis_vectors(self):
        f = render("determinant-area", {"A": [[2, -1], [3, 4]]})["figure"]
        self.assertEqual(pts(f["data"][2])[-1], (2.0, 3.0))   # A·e₁ = cột 1
        self.assertEqual(pts(f["data"][4])[-1], (-1.0, 4.0))  # A·e₂ = cột 2

    def test_morph_frames_start_at_identity_and_end_at_A(self):
        A = [[2, 1], [-1, 3]]
        f = render("determinant-area", {"A": A})["figure"]
        first, last = f["frames"][0], f["frames"][-1]
        self.assertAlmostEqual(poly_area({"x": first["data"][0]["x"], "y": first["data"][0]["y"]}), 1.0, places=6)
        self.assertEqual(last["data"][0]["x"], f["data"][1]["x"])
        self.assertEqual(last["data"][0]["y"], f["data"][1]["y"])
        mid = f["frames"][5]["data"][0]  # t = 0.5 → M = (I + A)/2
        M = 0.5 * (np.eye(2) + np.array(A))
        self.assertAlmostEqual(poly_area({"x": mid["x"], "y": mid["y"]}), abs(np.linalg.det(M)), places=5)

    def test_facts_report_exact_det(self):
        r = render("determinant-area", {"A": [[0.5, 1], [1, 3]]})
        self.assertEqual(next(x["value"] for x in r["facts"] if x["label"] == "det A"), "1/2 (≈ 0.5)")
        r = render("determinant-area", {"A": [[1, 2], [2, 4]]})
        self.assertIn("suy biến", next(x["value"] for x in r["facts"] if x["label"] == "Hướng"))


class LinearMapTests(SimpleTestCase):
    def test_transformed_grid_is_A_times_original_grid(self):
        rng = random.Random(RNG_SEED)
        for _ in range(60):
            A = np.array(rnd_mat(rng, -4, 4), dtype=float)
            d = render("linear-map-2d", {"A": A.tolist(), "show_grid": True})["figure"]["data"]
            for orig, img in ((d[0], d[2]), (d[1], d[3])):
                o, t = pts(orig), pts(img)
                self.assertEqual(len(o), len(t))
                for (ox, oy), (tx, ty) in zip(o, t):
                    self.assertTrue(np.allclose(A @ [ox, oy], [tx, ty], atol=1e-5), A)

    def test_square_image_and_basis_arrows(self):
        A = [[1, 1], [0, 1]]
        d = render("linear-map-2d", {"A": A})["figure"]["data"]
        self.assertAlmostEqual(poly_area(d[5]), 1.0, places=6)  # phép trượt giữ diện tích
        self.assertEqual(pts(d[10])[-1], (1.0, 0.0))
        self.assertEqual(pts(d[12])[-1], (1.0, 1.0))

    def test_morph_frame_matches_interpolated_matrix(self):
        rng = random.Random(RNG_SEED)
        for _ in range(20):
            A = np.array(rnd_mat(rng, -4, 4), dtype=float)
            f = render("linear-map-2d", {"A": A.tolist()})["figure"]
            for k in (0, 3, 7, 10):
                t = k / 10
                M = (1 - t) * np.eye(2) + t * A
                fr = f["frames"][k]
                gx, gy = fr["data"][0]["x"], fr["data"][0]["y"]
                o = pts(f["data"][0])
                for (ox, oy), x, y in zip(o, [v for v in gx if v is not None], [v for v in gy if v is not None]):
                    self.assertTrue(np.allclose(M @ [ox, oy], [x, y], atol=1e-5))

    def test_hidden_grid_and_facts(self):
        r = render("linear-map-2d", {"A": [[0, -1], [1, 0]], "show_grid": False})
        self.assertTrue(all(r["figure"]["data"][i]["visible"] is False for i in range(4)))
        facts = {x["label"]: x["value"] for x in r["facts"]}
        self.assertIn("có", facts["Bảo toàn độ dài và góc"])
        self.assertEqual(facts["det A"], "1")
        r = render("linear-map-2d", {"A": [[1, 2], [2, 4]]})
        self.assertEqual({x["label"]: x["value"] for x in r["facts"]}["Hạng"], "1")


class EigenTests(SimpleTestCase):
    def test_classification_matches_numpy_and_directions_are_eigen(self):
        rng = random.Random(RNG_SEED)
        counts = {"real": 0, "complex": 0}
        for _ in range(300):
            A = np.array(rnd_mat(rng, -5, 5), dtype=float)
            ev = np.linalg.eigvals(A)
            has_complex = abs(ev.imag).max() > 1e-9
            f = render("eigen-2d", {"A": A.tolist()})["figure"]
            lines = [d for d in f["data"][2:4] if d["x"]]
            if has_complex:
                counts["complex"] += 1
                self.assertEqual(lines, [], A)
                continue
            counts["real"] += 1
            self.assertGreaterEqual(len(lines), 1, A)
            for ln in lines:
                dx, dy = ln["x"][1] - ln["x"][0], ln["y"][1] - ln["y"][0]
                n = math.hypot(dx, dy)
                v = np.array([dx / n, dy / n])
                Av = A @ v
                self.assertAlmostEqual(v[0] * Av[1] - v[1] * Av[0], 0.0, places=4, msg=A)  # A·v ∥ v
        self.assertGreater(counts["real"], 50)
        self.assertGreater(counts["complex"], 20)

    def test_special_cases_and_exact_text(self):
        def facts(A):
            return {x["label"]: x["value"] for x in render("eigen-2d", {"A": A})["facts"]}
        self.assertEqual(facts([[2, 1], [1, 2]])["Trị riêng λ1"], "1")
        self.assertEqual(facts([[2, 1], [1, 2]])["Trị riêng λ2"], "3")
        self.assertIn("√5", facts([[1, 1], [1, 0]])["Trị riêng λ2"])
        self.assertIn("bội 2", facts([[1, 1], [0, 1]])["Trị riêng"])
        self.assertIn("không chéo hóa", facts([[1, 1], [0, 1]])["Kết luận"])
        self.assertIn("mọi vector", facts([[2, 0], [0, 2]])["Kết luận"])
        self.assertEqual(facts([[0, -1], [1, 0]])["Trị riêng phức"], "λ = ± i")
        self.assertEqual(facts([[1, -1], [1, 1]])["Trị riêng phức"], "λ = 1 ± i")
        self.assertIn("√3", facts([[0, -3], [1, 0]])["Trị riêng phức"])

    def test_image_ellipse_and_animation_vectors(self):
        rng = random.Random(RNG_SEED)
        for _ in range(30):
            A = np.array(rnd_mat(rng, -4, 4), dtype=float)
            f = render("eigen-2d", {"A": A.tolist()})["figure"]
            for (cx, cy), (ex, ey) in zip(pts(f["data"][0]), pts(f["data"][1])):
                self.assertTrue(np.allclose(A @ [cx, cy], [ex, ey], atol=1e-5))
            for fr in f["frames"][::9]:
                v_tip = (fr["data"][0]["x"][1], fr["data"][0]["y"][1])
                av_tip = (fr["data"][2]["x"][1], fr["data"][2]["y"][1])
                self.assertAlmostEqual(math.hypot(*v_tip), 1.0, places=4)
                self.assertTrue(np.allclose(A @ v_tip, av_tip, atol=1e-4))

    def test_initial_angle_points_at_an_eigenvector_when_real(self):
        a = render("eigen-2d", {"A": [[2, 0], [0, 3]]})["animation"]
        active = a["active"]
        self.assertEqual(a["frames"][active], f"a{active * 5}")
        self.assertEqual(a["texts"][active], f"θ = {active * 5}°")
        self.assertEqual(active * 5 % 90, 0)  # trị riêng nằm trên trục tọa độ


class LinesPlanesTests(SimpleTestCase):
    @staticmethod
    def classify(rows):
        import sympy as sp
        A = sp.Matrix([[r[0], r[1]] for r in rows])
        Ab = sp.Matrix(rows)
        rA, rAb = A.rank(), Ab.rank()
        return "none" if rA < rAb else ("unique" if rA == 2 else "infinite")

    def test_matches_rank_analysis_and_solution_lies_on_both_lines(self):
        rng = random.Random(RNG_SEED)
        seen = set()
        for _ in range(400):
            rows = [[rng.randint(-3, 3) for _ in range(3)] for _ in range(2)]
            r = render("lines-planes", {"system": rows})
            kind = self.classify(rows)
            seen.add(kind)
            concl = next(x["value"] for x in r["facts"] if x["label"] == "Kết luận")
            self.assertTrue(concl.startswith({"unique": "Nghiệm duy nhất", "none": "Vô nghiệm", "infinite": "Vô số nghiệm"}[kind]), (rows, concl))
            if kind == "unique":
                x, y = pts(r["figure"]["data"][2])[0]
                for a, b, c in rows:
                    self.assertAlmostEqual(a * x + b * y, c, places=5, msg=rows)
        self.assertEqual(seen, {"unique", "none", "infinite"})

    def test_agrees_with_module1_solver(self):
        """Cùng một hệ: kết luận của trực quan hóa trùng kết luận của Module 1 (hai chương trình độc lập)."""
        rng = random.Random(RNG_SEED + 1)
        for _ in range(60):
            rows = [[rng.randint(-3, 3) for _ in range(3)] for _ in range(2)]
            if any(r[0] == 0 and r[1] == 0 for r in rows):
                continue
            text = "\n".join(f"{a}x + {b}y = {c}" for a, b, c in rows)
            s = solve({"type": "system", "equations": text})
            kind = self.classify(rows)
            word = {"unique": "Nghiệm duy nhất", "none": "vô nghiệm", "infinite": "vô số"}[kind]
            self.assertIn(word, s.answer_text, (rows, s.answer_text))

    def test_degenerate_rows(self):
        def c(rows):
            return next(x["value"] for x in render("lines-planes", {"system": rows})["facts"] if x["label"] == "Kết luận")
        self.assertIn("0 = c", c([[0, 0, 1], [1, 1, 1]]))
        self.assertIn("Vô số", c([[0, 0, 0], [0, 0, 0]]))
        self.assertIn("song song", c([[1, 1, 2], [1, 1, 3]]))
        self.assertIn("Vô số", c([[1, 1, 2], [2, 2, 4]]))

    def test_system_without_lines_states_the_conclusion_on_the_plot(self):
        for rows, text in (([[0, 0, 0], [0, 0, 0]], "Mọi điểm"), ([[0, 0, 1], [0, 0, 2]], "vô nghiệm")):
            d = render("lines-planes", {"system": rows})["figure"]["data"]
            texts = [t for t in d if t.get("mode") == "text"]
            self.assertEqual(len(texts), 1, rows)
            self.assertIn(text, texts[0]["text"][0], rows)


class SpanAndVectorTests(SimpleTestCase):
    def test_span_rank_and_dependency_relation(self):
        rng = random.Random(RNG_SEED)
        for _ in range(200):
            u = [rng.randint(-4, 4) for _ in range(2)]
            v = [rng.randint(-4, 4) for _ in range(2)] if rng.random() < .6 else [k * rng.choice([-2, 1, 3]) for k in u]
            r = render("span-independence", {"u": u, "v": v})
            facts = {x["label"]: x["value"] for x in r["facts"]}
            self.assertEqual(int(facts["Hạng của {u, v}"]), np.linalg.matrix_rank(np.array([u, v], dtype=float)), (u, v))
            lat = pts(r["figure"]["data"][0])
            self.assertEqual(len(lat), 49)
            self.assertTrue(np.allclose(lat[0], [-3 * u[0] - 3 * v[0], -3 * u[1] - 3 * v[1]]))
            if "Quan hệ phụ thuộc" in facts and any(u):
                k = Fraction(facts["Quan hệ phụ thuộc"].split("=")[1].split("·")[0].strip())
                self.assertEqual([k * x for x in u], v)

    def test_vector_combination_and_facts(self):
        rng = random.Random(RNG_SEED)
        for _ in range(100):
            u, v = [rng.randint(-4, 4) for _ in range(2)], [rng.randint(-4, 4) for _ in range(2)]
            a, b = rng.randint(-3, 3), rng.randint(-3, 3)
            r = render("vector-2d3d", {"u": u, "v": v, "a": a, "b": b})
            w = (a * u[0] + b * v[0], a * u[1] + b * v[1])
            self.assertEqual(pts(r["figure"]["data"][9])[-1], (float(w[0]), float(w[1])), (u, v, a, b))
            facts = {x["label"]: x["value"] for x in r["facts"]}
            self.assertEqual(facts["u · v"], str(u[0] * v[0] + u[1] * v[1]))
            if u != [0, 0] and v != [0, 0]:
                ang = math.degrees(math.acos(max(-1, min(1, (u[0] * v[0] + u[1] * v[1]) / (math.hypot(*u) * math.hypot(*v))))))
                self.assertAlmostEqual(float(facts["Góc giữa u và v"].rstrip("°")), ang, places=1)


class ArrowGeometryTests(SimpleTestCase):
    def test_arrow_head_is_a_triangle_pointing_at_the_tip(self):
        from visualization.engine.plot2d import arrow
        shaft, head = arrow((0, 0), (4, 0), "#000", "x")
        hp = pts(head)[:3]
        self.assertEqual(hp[0], (4.0, 0.0))                       # đỉnh tam giác chính là đầu mũi tên
        self.assertAlmostEqual(hp[1][0], hp[2][0], places=6)      # hai cánh đối xứng qua trục mũi tên
        self.assertAlmostEqual(hp[1][1], -hp[2][1], places=6)
        self.assertLess(hp[1][0], 4.0)                            # cánh nằm phía sau đỉnh

    def test_zero_length_arrow_does_not_produce_nan(self):
        from visualization.engine.plot2d import arrow
        json.dumps(arrow((1, 1), (1, 1), "#000", "x"), allow_nan=False)
