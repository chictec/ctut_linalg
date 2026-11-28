"""Sinh tài liệu CSDL TỰ ĐỘNG từ models (luôn khớp mã nguồn): từ điển dữ liệu + ERD Mermaid.

Chạy: python manage.py export_schema [--out docs]
"""
from pathlib import Path

from django.apps import apps
from django.core.management.base import BaseCommand
from django.db import models

# Ba lớp dữ liệu theo tài liệu phân tích (mục 13): vận hành / học tập / nghiên cứu
LAYER = {
    "accounts": "Vận hành", "courses": "Vận hành", "library": "Vận hành", "assessment": "Vận hành",
    "standardization": "Vận hành", "core": "Vận hành",
    "solver": "Học tập", "visualization": "Học tập", "tutor": "Học tập", "analytics": "Học tập",
    "research": "Nghiên cứu",
}
# Ngoại lệ theo model
LAYER_OVERRIDE = {
    "Attempt": "Học tập", "StudentAnswer": "Học tập", "Enrollment": "Vận hành",
    "ProblemType": "Vận hành", "VizTemplate": "Vận hành", "KnowledgeDocument": "Vận hành",
    "KnowledgeChunk": "Vận hành", "Embedding": "Vận hành", "ResourceView": "Học tập",
    "SolveLog": "Học tập",
}
APP_ORDER = ["accounts", "courses", "library", "assessment", "solver", "visualization", "tutor", "analytics", "research", "standardization", "core"]


def ftype(f):
    t = f.get_internal_type()
    if f.is_relation:
        return f"{t} → {f.related_model._meta.label}"
    extra = []
    if getattr(f, "max_length", None):
        extra.append(str(f.max_length))
    if t == "DecimalField":
        extra.append(f"{f.max_digits},{f.decimal_places}")
    return t + (f"({', '.join(extra)})" if extra else "")


class Command(BaseCommand):
    help = "Xuất từ điển dữ liệu (Markdown) và sơ đồ ERD (Mermaid) từ models."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="docs")

    def handle(self, *args, **opts):
        out = Path(opts["out"])
        out.mkdir(parents=True, exist_ok=True)
        md = ["# Từ điển dữ liệu (sinh tự động từ models)\n"]
        erd = ["erDiagram"]
        edges = set()
        order = {a: i for i, a in enumerate(APP_ORDER)}
        for cfg in sorted((c for c in apps.get_app_configs() if c.label in order), key=lambda c: order[c.label]):
            md.append(f"\n## {cfg.verbose_name} (`{cfg.label}`)\n")
            for m in cfg.get_models():
                o = m._meta
                layer = LAYER_OVERRIDE.get(m.__name__, LAYER[cfg.label])
                md.append(f"\n### `{o.db_table}` – {o.verbose_name}\n\n*Lớp dữ liệu: {layer}*\n\n| Trường | Kiểu | Ràng buộc |\n|---|---|---|")
                erd.append(f"    {m.__name__} {{")
                for f in o.concrete_fields:
                    cons = []
                    if f.primary_key:
                        cons.append("PK")
                    if f.unique and not f.primary_key:
                        cons.append("unique")
                    if f.null:
                        cons.append("null")
                    if f.is_relation:
                        cons.append(f"FK on_delete={f.remote_field.on_delete.__name__}")
                    if f.db_index and not f.unique and not f.is_relation:
                        cons.append("index")
                    md.append(f"| {f.name} | {ftype(f)} | {', '.join(cons)} |")
                    t = f.get_internal_type().replace(" ", "")
                    erd.append(f"        {t} {f.name}" + (" PK" if f.primary_key else " FK" if f.is_relation else ""))
                    if f.is_relation and f.related_model:
                        edges.add((f.related_model.__name__, m.__name__, f.name))
                for u in o.unique_together:
                    md.append(f"\n*Ràng buộc duy nhất:* ({', '.join(u)})")
                erd.append("    }")
        for parent, child, name in sorted(edges):
            erd.append(f'    {parent} ||--o{{ {child} : "{name}"')
        (out / "DATA_DICTIONARY.md").write_text("\n".join(md) + "\n", encoding="utf-8")
        (out / "ERD.mmd").write_text("\n".join(erd) + "\n", encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"Đã ghi {out}/DATA_DICTIONARY.md và {out}/ERD.mmd"))
