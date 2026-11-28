"""Xuất sơ đồ lớp (UML) của toàn bộ CSDL ra tệp draw.io, sinh trực tiếp từ models (luôn khớp mã nguồn).

Chạy: python manage.py export_drawio [--out docs/CSDL_SoDoLop.drawio]
Mở bằng https://app.diagrams.net hoặc ứng dụng draw.io Desktop (File > Open).

Cấu trúc tệp: trang "Tổng quan" (mọi lớp, chỉ tên) và mỗi nhóm bảng một trang chi tiết
(đầy đủ thuộc tính, khóa ngoại, quy tắc xóa, ràng buộc; lớp thuộc nhóm khác hiển thị dạng nét đứt).
"""
from pathlib import Path
from xml.sax.saxutils import escape

from django.apps import apps
from django.core.management.base import BaseCommand

from .export_schema import APP_ORDER, LAYER, LAYER_OVERRIDE

COLORS = {  # (nền, viền) theo lớp dữ liệu
    "Vận hành": ("#dae8fc", "#6c8ebf"),
    "Học tập": ("#d5e8d4", "#82b366"),
    "Nghiên cứu": ("#ffe6cc", "#d79b00"),
}
THROUGH = {"ChapterCLO", "ResourceTopic", "LessonResource", "LessonQuestion", "AssessmentQuestion", "Enrollment"}
HEADER_H, ROW_H, FULL_W = 44, 18, 300
ATTR_STYLE = ("text;strokeColor=none;fillColor=none;align=left;verticalAlign=top;spacingLeft=4;spacingRight=4;"
              "overflow=hidden;rotatable=0;points=[[0,0.5],[1,0.5]];portConstraint=eastwest;fontSize=11;html=1;")


def q(s) -> str:
    return escape(str(s), {'"': "&quot;"})


def layer_of(model) -> str:
    return LAYER_OVERRIDE.get(model.__name__, LAYER[model._meta.app_label])


def short_type(f) -> str:
    t = f.get_internal_type()
    if f.primary_key or t.endswith("IntegerField") or t in ("AutoField", "BigAutoField", "SmallIntegerField"):
        return "int"
    if t == "CharField":
        return f"string({f.max_length})"
    if t == "DecimalField":
        return f"decimal({f.max_digits},{f.decimal_places})"
    return {"TextField": "text", "BooleanField": "bool", "DateTimeField": "datetime", "DateField": "date",
            "JSONField": "json", "FloatField": "float", "FileField": "file", "URLField": "url", "SlugField": "slug",
            "EmailField": "email", "GenericIPAddressField": "ip"}.get(t, t)


def describe(model):
    """Trả về (danh sách dòng thuộc tính, danh sách ràng buộc, danh sách quan hệ)."""
    o = model._meta
    attrs, rels = [], []
    for f in o.concrete_fields:
        null = "?" if f.null else ""
        if f.primary_key:
            attrs.append(f"«PK» {f.name} : int")
        elif f.is_relation:
            on = f.remote_field.on_delete.__name__
            one = f.one_to_one
            attrs.append(f"«FK» {f.name} → {f.related_model.__name__}{null} [{on}]" + (" «1:1»" if one else ""))
            rels.append((f.name, f.related_model, f.null, one, on))
        else:
            attrs.append(f"{f.name} : {short_type(f)}{null}" + (" «UQ»" if f.unique else ""))
    cons = ["UQ(" + " + ".join(u) + ")" for u in o.unique_together]
    for c in o.constraints:
        cons.append(("UQ " if c.__class__.__name__ == "UniqueConstraint" else "CHECK ") + c.name)
    return attrs, cons, rels


class Page:
    def __init__(self, name):
        self.name, self.cells, self.n = name, [], 1
        self.boxes = []  # (x, y, w, h, nhãn) để kiểm tra chồng lấn

    def nid(self, prefix="c"):
        self.n += 1
        return f"{prefix}{self.n}"

    def add(self, xml):
        self.cells.append(xml)

    def text(self, x, y, w, h, value, style="text;html=1;align=left;verticalAlign=middle;fontSize=12;"):
        self.add(f'<mxCell id="{self.nid("t")}" value="{q(value)}" style="{style}" vertex="1" parent="1">'
                 f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')

    def xml(self, did):
        w = max((b[0] + b[2] for b in self.boxes), default=800) + 120
        h = max((b[1] + b[3] for b in self.boxes), default=600) + 120
        return (f'<diagram name="{q(self.name)}" id="{did}"><mxGraphModel dx="1600" dy="900" grid="1" gridSize="10" '
                f'guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="0" pageScale="1" pageWidth="{w}" '
                f'pageHeight="{h}" math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
                + "".join(self.cells) + "</root></mxGraphModel></diagram>")


def class_box(page, cid, model, x, y, full=True, parent="1", ghost=False):
    """Vẽ một lớp. full=False: chỉ phần đầu (tên lớp + tên bảng)."""
    o = model._meta
    fill, stroke = COLORS[layer_of(model)]
    title = f"<b>{'<i>' if model.__name__ in THROUGH else ''}{q(model.__name__)}{'</i>' if model.__name__ in THROUGH else ''}</b>"
    sub = o.db_table + (" · «N–N»" if model.__name__ in THROUGH else "")
    value = f'{title}<br><span style="font-weight:normal;font-size:9px;color:#555555">{q(sub)}</span>'
    if ghost:
        value = f'<b>{q(model.__name__)}</b><br><span style="font-weight:normal;font-size:9px">nhóm {q(o.app_label)}</span>'
        style = ("swimlane;html=1;fontStyle=0;align=center;verticalAlign=top;startSize=36;collapsible=0;"
                 "fillColor=#f5f5f5;strokeColor=#999999;fontColor=#666666;dashed=1;fontSize=12;")
        w, h = 200, 36
    elif not full:
        style = (f"swimlane;html=1;fontStyle=0;align=center;verticalAlign=top;startSize={HEADER_H};collapsible=0;"
                 f"fillColor={fill};strokeColor={stroke};fontSize=12;")
        w, h = 200, HEADER_H
    else:
        attrs, cons, _ = describe(model)
        rows = len(attrs) + len(cons)
        w, h = FULL_W, HEADER_H + ROW_H * rows + 4
        style = (f"swimlane;html=1;fontStyle=0;align=center;verticalAlign=top;childLayout=stackLayout;horizontal=1;"
                 f"startSize={HEADER_H};horizontalStack=0;resizeParent=1;resizeParentMax=0;resizeLast=0;collapsible=0;"
                 f"marginBottom=0;fillColor={fill};strokeColor={stroke};fontSize=12;")
    page.add(f'<mxCell id="{cid}" value="{q(value)}" style="{style}" vertex="1" parent="{parent}">'
             f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    if full and not ghost:
        for i, a in enumerate(attrs):
            st = ATTR_STYLE + ("fontStyle=1;" if a.startswith("«PK»") else "")
            page.add(f'<mxCell id="{cid}_a{i}" value="{q(a)}" style="{st}" vertex="1" parent="{cid}">'
                     f'<mxGeometry y="{HEADER_H + ROW_H * i}" width="{w}" height="{ROW_H}" as="geometry"/></mxCell>')
        for j, c in enumerate(cons):
            st = ATTR_STYLE + "fontStyle=2;fontColor=#8a5100;"
            page.add(f'<mxCell id="{cid}_k{j}" value="{q(c)}" style="{st}" vertex="1" parent="{cid}">'
                     f'<mxGeometry y="{HEADER_H + ROW_H * (len(attrs) + j)}" width="{w}" height="{ROW_H}" as="geometry"/></mxCell>')
    return w, h


def edge(page, src, tgt, name, null, one, on):
    eid = page.nid("e")
    style = ("edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=open;endFill=0;"
             "strokeColor=#555555;fontSize=9;fontColor=#333333;" + ("dashed=1;" if on == "SET_NULL" else ""))
    page.add(f'<mxCell id="{eid}" value="{q(name)}" style="{style}" edge="1" parent="1" source="{src}" target="{tgt}">'
             f'<mxGeometry relative="1" as="geometry"/></mxCell>')
    lab = ("edgeLabel;html=1;align=center;verticalAlign=middle;resizable=0;points=[];fontSize=10;fontStyle=1;"
           "labelBackgroundColor=#ffffff;")
    for suffix, pos, val in (("s", -0.82, "1" if one else "*"), ("t", 0.82, "0..1" if null else "1")):
        page.add(f'<mxCell id="{eid}{suffix}" value="{val}" style="{lab}" vertex="1" connectable="0" parent="{eid}">'
                 f'<mxGeometry x="{pos}" relative="1" as="geometry"><mxPoint y="-9" as="offset"/></mxGeometry></mxCell>')


def models_by_app():
    out = {}
    for label in APP_ORDER:
        cfg = apps.get_app_config(label)
        out[label] = (cfg, list(cfg.get_models()))
    return out


def grid(items, ncols, x0, y0, gap_x=50, gap_y=40):
    """items: [(w, h)] → danh sách (x, y), xếp theo hàng, chiều cao hàng = lớp cao nhất."""
    pos, y, i = [], y0, 0
    while i < len(items):
        row = items[i:i + ncols]
        x = x0
        for w, _ in row:
            pos.append((x, y))
            x += w + gap_x
        y += max(h for _, h in row) + gap_y
        i += ncols
    return pos


def build_overview(data):
    page = Page("Tổng quan (65 lớp)")
    page.text(40, 10, 900, 30, "Sơ đồ lớp CSDL – LATS-AI (Đại số tuyến tính – CTUT). Mũi tên: từ bảng chứa khóa ngoại → bảng được tham chiếu; "
              "nét đứt = SET_NULL; nhãn đầu mũi tên: bội số (* = nhiều, 1, 0..1).", "text;html=1;fontSize=13;fontStyle=1;")
    # chú giải
    for i, (layer, (fill, stroke)) in enumerate(COLORS.items()):
        page.add(f'<mxCell id="lg{i}" value="Lớp dữ liệu: {layer}" style="rounded=1;whiteSpace=wrap;html=1;fillColor={fill};'
                 f'strokeColor={stroke};fontSize=11;" vertex="1" parent="1"><mxGeometry x="{40 + i * 220}" y="50" width="200" height="26" as="geometry"/></mxCell>')
    # kích thước container
    layout_order = [["accounts", "courses", "library"], ["assessment", "solver", "visualization"],
                    ["tutor", "analytics", "research"], ["standardization", "core"]]
    sizes = {}
    for label, (cfg, models) in data.items():
        ncols = 3 if len(models) > 4 else 2
        rows = -(-len(models) // ncols)
        sizes[label] = (ncols, rows, ncols * 230 + 30, 50 + rows * (HEADER_H + 30) + 20)
    col_w = [max(sizes[r[c]][2] for r in layout_order if c < len(r)) for c in range(3)]
    y = 110
    ids = {}
    for r in layout_order:
        row_h = max(sizes[a][3] for a in r)
        x = 40
        for c, label in enumerate(r):
            cfg, models = data[label]
            ncols, rows, w, h = sizes[label]
            layer = LAYER[label]
            fill, stroke = COLORS[layer]
            cont = f"g_{label}"
            page.add(f'<mxCell id="{cont}" value="{q(cfg.verbose_name)} ({label}) · {layer} · {len(models)} bảng" '
                     f'style="swimlane;html=1;startSize=28;container=1;collapsible=0;fillColor=none;strokeColor={stroke};'
                     f'fontStyle=1;fontSize=12;swimlaneFillColor=#ffffff;" vertex="1" parent="1">'
                     f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
            page.boxes.append((x, y, w, h, cont))
            for i, m in enumerate(models):
                cid = f"c_{m.__name__}"
                ids[m] = cid
                class_box(page, cid, m, 15 + (i % ncols) * 230, 40 + (i // ncols) * (HEADER_H + 30), full=False, parent=cont)
            x += col_w[c] + 60
        y += row_h + 60
    for label, (cfg, models) in data.items():
        for m in models:
            for name, target, null, one, on in describe(m)[2]:
                if target in ids:
                    edge(page, ids[m], ids[target], name, null, one, on)
    page.boxes.append((0, y, 10, 10, "end"))
    return page


def build_app_page(label, data):
    cfg, models = data[label]
    page = Page(f"{cfg.verbose_name} ({label})")
    layer = LAYER[label]
    page.text(40, 10, 1200, 30, f"{cfg.verbose_name} – nhóm `{label}` – lớp dữ liệu: {layer} – {len(models)} bảng. "
              f"Lớp nét đứt thuộc nhóm khác (chỉ để thể hiện quan hệ).", "text;html=1;fontSize=13;fontStyle=1;")
    own = set(models)
    sizes = []
    for m in models:
        a, c, _ = describe(m)
        sizes.append((FULL_W, HEADER_H + ROW_H * (len(a) + len(c)) + 4))
    ncols = 3 if len(models) > 4 else min(len(models), 2)
    pos = grid(sizes, ncols, 40, 100, gap_x=140, gap_y=100)
    ids = {}
    for m, (x, y), (w, h) in zip(models, pos, sizes):
        cid = f"c_{m.__name__}"
        ids[m] = cid
        class_box(page, cid, m, x, y)
        page.boxes.append((x, y, w, h, m.__name__))
    # lớp ngoài nhóm: tham chiếu đi và đến
    ext = []
    all_models = [mm for _, ms in data.values() for mm in ms]
    for m in models:
        for _, t, *_ in describe(m)[2]:
            if t not in own and t not in ext:
                ext.append(t)
    for m in all_models:
        if m in own:
            continue
        if any(t in own for _, t, *_ in describe(m)[2]) and m not in ext:
            ext.append(m)
    ybase = max((b[1] + b[3] for b in page.boxes), default=100) + 120
    for i, m in enumerate(ext):
        x, y = 40 + (i % 5) * 260, ybase + (i // 5) * 90
        cid = f"x_{m.__name__}"
        ids[m] = cid
        class_box(page, cid, m, x, y, ghost=True)
        page.boxes.append((x, y, 200, 36, "ghost:" + m.__name__))
    for m in models + ext:
        for name, t, null, one, on in describe(m)[2]:
            if m in ids and t in ids and (m in own or t in own):
                edge(page, ids[m], ids[t], name, null, one, on)
    return page


def check_no_overlap(page):
    b = [x for x in page.boxes if not x[4].startswith("g_") and x[4] != "end"]
    for i in range(len(b)):
        for j in range(i + 1, len(b)):
            a, c = b[i], b[j]
            if a[0] < c[0] + c[2] and c[0] < a[0] + a[2] and a[1] < c[1] + c[3] and c[1] < a[1] + a[3]:
                raise AssertionError(f"Chồng lấn trong trang '{page.name}': {a[4]} và {c[4]}")


class Command(BaseCommand):
    help = "Xuất sơ đồ lớp toàn bộ CSDL ra tệp draw.io."

    def add_arguments(self, parser):
        parser.add_argument("--out", default="docs/CSDL_SoDoLop.drawio")

    def handle(self, *args, **opts):
        data = models_by_app()
        pages = [build_overview(data)] + [build_app_page(a, data) for a in APP_ORDER]
        for p in pages[1:]:
            check_no_overlap(p)
        body = "".join(p.xml(f"page{i}") for i, p in enumerate(pages))
        out = Path(opts["out"])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<mxfile host="app.diagrams.net" agent="ctut-linalg export_drawio" version="24.0.0">{body}</mxfile>\n',
                       encoding="utf-8")
        n = sum(len(ms) for _, ms in data.values())
        self.stdout.write(self.style.SUCCESS(f"Đã ghi {out}: {len(pages)} trang, {n} lớp."))
