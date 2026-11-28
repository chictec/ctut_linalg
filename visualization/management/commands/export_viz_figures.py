"""Xuất dữ liệu hình của mọi mẫu (tham số mặc định, ngẫu nhiên và các ca biên) ra tệp JSON để kiểm tra bằng Plotly.js.

Chạy: python manage.py export_viz_figures --out figs.json   rồi   node tools/ui_test/validate_figures.js figs.json
"""
import json
import random

from django.core.management.base import BaseCommand

from visualization.engine import TEMPLATES, render

EDGE = [
    ("determinant-area", {"A": [[0, 0], [0, 0]]}), ("determinant-area", {"A": [[1, 2], [2, 4]]}),
    ("eigen-2d", {"A": [[0, -1], [1, 0]]}), ("eigen-2d", {"A": [[2, 0], [0, 2]]}), ("eigen-2d", {"A": [[1, 1], [0, 1]]}),
    ("lines-planes", {"system": [[1, 1, 2], [2, 2, 4]]}), ("lines-planes", {"system": [[1, 1, 2], [1, 1, 3]]}),
    ("lines-planes", {"system": [[0, 0, 1], [1, 1, 1]]}), ("lines-planes", {"system": [[0, 0, 0], [0, 0, 0]]}),
    ("span-independence", {"u": [0, 0], "v": [0, 0]}), ("span-independence", {"u": [0, 0], "v": [1, 2]}),
    ("vector-2d3d", {"u": [0, 0], "v": [0, 0], "a": 0, "b": 0}), ("linear-map-2d", {"A": [[0, 0], [0, 0]], "show_grid": False}),
]


class Command(BaseCommand):
    help = "Xuất dữ liệu hình của mọi mẫu ra JSON để kiểm tra bằng Plotly.js."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="figs.json")
        parser.add_argument("--random", type=int, default=5, help="số bộ tham số ngẫu nhiên mỗi mẫu")
        parser.add_argument("--seed", type=int, default=5)

    def handle(self, *args, **o):
        rng = random.Random(o["seed"])
        cases = []
        for slug, t in TEMPLATES.items():
            cases.append((slug, {}))
            for _ in range(o["random"]):
                p = {}
                for k, s in t["schema"]["properties"].items():
                    ty = s["type"]
                    p[k] = (round(rng.uniform(-5, 5), 1) if ty == "number" else [round(rng.uniform(-6, 6), 1) for _ in range(s["dim"])] if ty == "vector"
                            else [[round(rng.uniform(-6, 6), 1) for _ in range(s["cols"])] for _ in range(s["rows"])] if ty == "matrix" else rng.random() < 0.5)
                cases.append((slug, p))
        cases += EDGE
        figs = [{"slug": s, "params": p, "figure": render(s, p)["figure"]} for s, p in cases]
        with open(o["out"], "w", encoding="utf-8") as f:
            json.dump(figs, f, allow_nan=False)
        self.stdout.write(self.style.SUCCESS(f"Đã xuất {len(figs)} hình ra {o['out']}"))
