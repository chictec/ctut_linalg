"""Kiểm tra độc lập từng bước giải trên dữ liệu ngẫu nhiên tái lập được theo hạt giống.

Chạy: python manage.py check_step_replay --seed 777 --n 300
Sinh n bài ngẫu nhiên cho mỗi dạng (hạng, nghịch đảo, hệ phương trình, độc lập tuyến tính, định thức tam giác hóa),
giải bằng lõi, rồi áp dụng lại từng phép biến đổi hiển thị lên ma trận của bước trước và so với ma trận hiển thị.
"""
from django.core.management.base import BaseCommand, CommandError

from solver.engine import solve
from solver.step_replay import run_replay


class Command(BaseCommand):
    help = "Áp dụng lại từng bước giải trên dữ liệu ngẫu nhiên và báo sai lệch (nếu có)."

    def add_arguments(self, parser):
        parser.add_argument("--seed", type=int, default=777)
        parser.add_argument("--n", type=int, default=300, help="số bài mỗi dạng")

    def handle(self, *args, **opts):
        try:
            res = run_replay(opts["seed"], opts["n"], solve)
        except AssertionError as exc:
            raise CommandError(f"PHÁT HIỆN SAI LỆCH: {exc}")
        total_p = total_s = 0
        for kind, (p, s, counts) in res.items():
            total_p, total_s = total_p + p, total_s + s
            dist = ", ".join(f"{k}: {v}" for k, v in sorted(counts.items()))
            self.stdout.write(f"{kind:13s} {p:4d} bài, {s:5d} bước khớp | {dist}")
        self.stdout.write(self.style.SUCCESS(f"TỔNG (hạt giống {opts['seed']}): {total_p} bài, {total_s} bước, 0 sai lệch"))
