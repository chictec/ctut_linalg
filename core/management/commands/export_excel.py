"""Xuất cấu trúc toàn bộ CSDL ra Excel: mỗi lớp (model) một sheet, tên sheet = tên lớp.

Chạy: python manage.py export_excel [--out docs/CSDL_65_Bang.xlsx]

Bố cục mỗi sheet: các cột là các trường của bảng; các hàng phía trên mô tả từng trường
(khóa PK/FK, kiểu, tham chiếu, quy tắc xóa, NULL, mặc định, ghi chú); khối thông tin bảng ở bên dưới.
"""
import math
from pathlib import Path

from django.apps import apps
from django.core.management.base import BaseCommand
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .export_drawio import THROUGH, layer_of, short_type
from .export_schema import APP_ORDER

FONT = "Arial"
FILL_PK, FILL_FK, FILL_OTHER, FILL_LABEL = "FFD966", "BDD7EE", "E7E6E6", "F2F2F2"
TAB = {"Vận hành": "6C8EBF", "Học tập": "82B366", "Nghiên cứu": "D79B00"}
ON_VI = {"CASCADE": "CASCADE – xóa theo bản ghi cha", "PROTECT": "PROTECT – chặn xóa bản ghi cha",
         "SET_NULL": "SET_NULL – giữ bản ghi, bỏ liên kết"}
ROWS = ["Khóa", "Kiểu dữ liệu", "Cột trong CSDL", "Tham chiếu tới", "Khi xóa bản ghi cha", "Cho phép NULL", "Mặc định", "Ghi chú"]
thin = Side(style="thin", color="999999")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)


def font(**kw):
    return Font(name=FONT, size=kw.pop("size", 10), **kw)


def unique_groups(model):
    o = model._meta
    groups = [list(u) for u in o.unique_together]
    groups += [list(c.fields) for c in o.constraints if c.__class__.__name__ == "UniqueConstraint"]
    return groups


def default_text(f) -> str:
    if getattr(f, "auto_now_add", False) or getattr(f, "auto_now", False):
        return "tự động (thời điểm tạo/cập nhật)"
    if f.primary_key and f.get_internal_type().endswith("AutoField"):
        return "tự tăng"
    if f.has_default():
        d = f.default
        if callable(d):
            return f"{d.__name__}()"
        return repr(d) if isinstance(d, str) else str(d)
    return ""


def note_text(f) -> str:
    parts = []
    vn = str(f.verbose_name)
    if vn and vn.lower() != f.name.replace("_", " ").lower():
        parts.append(vn)
    if f.help_text:
        parts.append(str(f.help_text))
    if getattr(f, "choices", None):
        parts.append("Giá trị: " + "; ".join(f"{v} = {lbl}" for v, lbl in f.choices))
    return ". ".join(parts)


def field_cells(model, f, groups):
    key = []
    if f.primary_key:
        key.append("PK")
    if f.is_relation:
        key.append("FK")
    if f.unique and not f.primary_key:
        key.append("UQ")
    if any(f.name in g for g in groups):
        key.append("UQ nhóm")
    ref = on = ""
    if f.is_relation:
        t = f.related_model
        ref = f"{t.__name__}.{t._meta.pk.name}  ({t._meta.db_table})"
        on = ON_VI.get(f.remote_field.on_delete.__name__, f.remote_field.on_delete.__name__)
    typ = "int" if f.is_relation else short_type(f)
    return {
        "Khóa": ", ".join(key), "Kiểu dữ liệu": typ + (" (FK)" if f.is_relation else ""),
        "Cột trong CSDL": f.column, "Tham chiếu tới": ref, "Khi xóa bản ghi cha": on,
        "Cho phép NULL": "Có" if f.null else "Không", "Mặc định": default_text(f), "Ghi chú": note_text(f),
    }, (f.related_model.__name__ if f.is_relation else None)


def description(model) -> str:
    doc = (model.__doc__ or "").strip().split("\n")[0]
    if doc.startswith(model.__name__ + "("):  # Django tự sinh docstring dạng chữ ký khi lớp không có mô tả
        doc = ""
    return doc


class Command(BaseCommand):
    help = "Xuất mỗi lớp của CSDL thành một sheet Excel (tên sheet = tên lớp)."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="docs/CSDL_65_Bang.xlsx")

    def handle(self, *args, **opts):
        data = []
        for label in APP_ORDER:
            cfg = apps.get_app_config(label)
            for m in cfg.get_models():
                data.append((cfg, m))
        names = [m.__name__ for _, m in data]
        assert len(names) == len({n.lower() for n in names}), "Tên lớp trùng (không phân biệt hoa thường)"
        assert all(len(n) <= 31 for n in names), "Tên sheet Excel tối đa 31 ký tự"

        incoming = {}  # bảng được tham chiếu → [(bảng nguồn, trường, quy tắc xóa)]
        for _, m in data:
            for f in m._meta.concrete_fields:
                if f.is_relation:
                    incoming.setdefault(f.related_model, []).append((m, f.name, f.remote_field.on_delete.__name__))

        wb = Workbook()
        wb.remove(wb.active)
        wb.properties.title = "Cơ sở dữ liệu LATS-AI – Đại số tuyến tính CTUT"
        wb.properties.creator = "Đề tài NCKH cấp cơ sở 2026 – CTUT"
        for cfg, m in data:
            self.build_sheet(wb, cfg, m, incoming.get(m, []))
        out = Path(opts["out"])
        out.parent.mkdir(parents=True, exist_ok=True)
        wb.save(out)
        self.stdout.write(self.style.SUCCESS(f"Đã ghi {out}: {len(wb.sheetnames)} sheet."))

    def build_sheet(self, wb, cfg, m, refs):
        o = m._meta
        ws = wb.create_sheet(m.__name__)
        layer = layer_of(m)
        ws.sheet_properties.tabColor = TAB[layer]
        fields = list(o.concrete_fields)
        groups = unique_groups(m)

        ws["A1"] = f"Bảng: {m.__name__}  ·  {o.db_table}  ·  {o.verbose_name}"
        ws["A1"].font = font(bold=True, size=13)
        # hàng 2: tên trường
        ws.cell(2, 1, "Tên trường")
        meta = []
        link_cells = []
        for c, f in enumerate(fields, start=2):
            cells, target = field_cells(m, f, groups)
            meta.append(cells)
            hdr = ws.cell(2, c, f.name)
            fill = FILL_PK if f.primary_key else FILL_FK if f.is_relation else FILL_OTHER
            hdr.fill = PatternFill("solid", fgColor=fill)
            hdr.font = font(bold=True)
            hdr.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            hdr.border = BORDER
            for r, label in enumerate(ROWS, start=3):
                cell = ws.cell(r, c, cells[label] or None)
                cell.font = font(bold=(label == "Khóa" and bool(cells[label])))
                cell.alignment = Alignment(vertical="top", wrap_text=True)
                cell.border = BORDER
                if label == "Tham chiếu tới" and target:
                    link_cells.append((cell, target))
        a2 = ws.cell(2, 1)
        a2.font = font(bold=True)
        a2.fill = PatternFill("solid", fgColor=FILL_LABEL)
        a2.border = BORDER
        for r, label in enumerate(ROWS, start=3):
            cell = ws.cell(r, 1, label)
            cell.font = font(bold=True)
            cell.fill = PatternFill("solid", fgColor=FILL_LABEL)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = BORDER
        for cell, target in link_cells:
            cell.hyperlink = f"#'{target}'!A1"
            cell.font = font(color="0563C1", underline="single")

        # khối thông tin bảng
        r = 3 + len(ROWS) + 1
        info = [("Nhóm ứng dụng", f"{cfg.verbose_name} ({cfg.label})"), ("Lớp dữ liệu", layer)]
        desc = description(m)
        if m.__name__ in THROUGH:
            desc = ("Bảng trung gian của quan hệ N–N. " + desc).strip()
        info.append(("Mô tả", desc or "—"))
        cons = ["UQ(" + " + ".join(u) + ")" for u in o.unique_together]
        cons += [("UQ " if c.__class__.__name__ == "UniqueConstraint" else "CHECK ") + c.name for c in o.constraints]
        for i, c in enumerate(cons or ["Không có ràng buộc ở mức bảng"]):
            info.append(("Ràng buộc bảng" if i == 0 else "", c))
        for label, val in info:
            ws.cell(r, 1, label).font = font(bold=True)
            ws.cell(r, 2, val).font = font()
            r += 1
        if refs:
            for i, (src, fname, on) in enumerate(refs):
                ws.cell(r, 1, "Được tham chiếu bởi" if i == 0 else "").font = font(bold=True)
                c = ws.cell(r, 2, f"{src.__name__}.{fname}  [{on}]")
                c.hyperlink = f"#'{src.__name__}'!A1"
                c.font = font(color="0563C1", underline="single")
                r += 1
        else:
            ws.cell(r, 1, "Được tham chiếu bởi").font = font(bold=True)
            ws.cell(r, 2, "Không có bảng nào tham chiếu tới bảng này").font = font()
            r += 1
        r += 1
        ws.cell(r, 1, "Chú giải").font = font(bold=True, italic=True)
        ws.cell(r, 2, "Tiêu đề vàng = khóa chính (PK); xanh = khóa ngoại (FK); xám = trường thường. "
                      "UQ = duy nhất; UQ nhóm = thuộc một ràng buộc duy nhất nhiều trường. Ô xanh gạch chân dẫn tới sheet liên quan.").font = font(italic=True, color="555555")

        # độ rộng cột và chiều cao hàng
        ws.column_dimensions["A"].width = 24
        widths = {}
        for c, cells in enumerate(meta, start=2):
            longest = max([len(ws.cell(2, c).value)] + [len(v) for k, v in cells.items() if k != "Ghi chú" and v])
            widths[c] = min(34, max(20, longest + 2))
            ws.column_dimensions[get_column_letter(c)].width = widths[c]
        ws.row_dimensions[2].height = 22
        for rr, label in enumerate(ROWS, start=3):
            lines = 1
            for c, cells in enumerate(meta, start=2):
                v = cells[label] or ""
                lines = max(lines, math.ceil(len(v) * 1.25 / widths[c]) if v else 1)
            ws.row_dimensions[rr].height = max(16, 13.5 * lines + 4)
        ws.freeze_panes = "B3"
        ws.page_setup.orientation = "landscape"
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToHeight = 0
