"""Engine trực quan hóa (Module 2): nhận tên mẫu và tham số, trả về DỮ LIỆU JSON cho Plotly.js vẽ ở trình duyệt.

Không phụ thuộc Django. Hợp đồng tham số nằm ở `catalog.TEMPLATES`. 3D sẽ được thêm bằng cách đăng ký thêm mẫu có `dimension` = 3.
"""
from __future__ import annotations

from typing import Dict

from . import templates2d as T2
from .catalog import PLANNED_3D, TEMPLATES
from .params import VizError, validate_params
from .plot2d import legend_from

BUILDERS = {
    "vector-2d3d": T2.build_vector,
    "span-independence": T2.build_span,
    "lines-planes": T2.build_lines_planes,
    "linear-map-2d": T2.build_linear_map_2d,
    "eigen-2d": T2.build_eigen_2d,
    "determinant-area": T2.build_determinant_area,
}
assert set(BUILDERS) == set(TEMPLATES), "Mỗi mẫu trong danh mục phải có bộ dựng hình"

PLOTLY_CONFIG = {"responsive": True, "displaylogo": False, "scrollZoom": True,
                 "modeBarButtonsToRemove": ["select2d", "lasso2d", "autoScale2d"]}


def render(slug: str, params=None) -> Dict:
    """Dữ liệu hình cho một mẫu. Ném VizError nếu mẫu không tồn tại hoặc tham số sai."""
    spec = TEMPLATES.get(slug)
    if spec is None:
        raise VizError("Mẫu trực quan hóa không tồn tại.")
    clean = validate_params(spec["schema"], spec["defaults"], params)
    built = BUILDERS[slug](clean)
    figure = {"data": built["data"], "layout": built["layout"], "config": {**PLOTLY_CONFIG, "toImageButtonOptions": {"filename": slug}}}
    if built.get("frames"):
        figure["frames"] = built["frames"]
    return {"template": slug, "dimension": spec["dimension"], "params": clean, "figure": figure,
            "legend": legend_from(built["data"]), "animation": built.get("animation"),
            "facts": built["facts"], "notes": built["notes"]}


def validate(slug: str, params=None) -> Dict:
    """Chỉ kiểm tra tham số (không dựng hình); trả về tham số đã chuẩn hóa. Ném VizError nếu sai."""
    spec = TEMPLATES.get(slug)
    if spec is None:
        raise VizError("Mẫu trực quan hóa không tồn tại.")
    return validate_params(spec["schema"], spec["defaults"], params)


def describe() -> list:
    """Danh sách mẫu (thông tin tĩnh) cho API; 3D dự kiến có `available: False`."""
    out = [{"slug": s, "title": t["title"], "kind": t["kind"], "dimension": t["dimension"], "description": t["description"], "prompts": t["prompts"],
            "param_schema": t["schema"], "default_params": t["defaults"], "available": True} for s, t in TEMPLATES.items()]
    out += [{"slug": x["slug"], "title": x["title"], "dimension": 3, "available": False} for x in PLANNED_3D]
    return out


__all__ = ["render", "validate", "describe", "VizError", "TEMPLATES", "PLANNED_3D"]
