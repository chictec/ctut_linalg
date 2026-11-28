"""Hàm dựng dữ liệu Plotly 2D dùng chung: đường, đa giác, mũi tên, khung nhìn. Mọi giá trị là JSON thuần (không NaN)."""
from __future__ import annotations

import math
from typing import List, Optional, Sequence

BLUE, RED, GREEN, ORANGE, GRAY, PURPLE = "#1f77b4", "#d62728", "#2ca02c", "#ff7f0e", "#8a94a6", "#7b4fbf"
_NICE = [3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60, 80, 100, 150, 200, 300, 500, 800, 1000, 2000, 5000]


def r6(x: float) -> float:
    """Làm tròn để giảm kích thước JSON và loại -0.0."""
    v = round(float(x), 6)
    return 0.0 if v == 0 else v


def nice_half(points: Sequence[Sequence[float]], min_half: float = 3.0, pad: float = 1.25) -> float:
    """Nửa độ rộng khung nhìn vuông, bội 'đẹp', chứa mọi điểm (có đệm)."""
    m = max([abs(c) for p in points for c in p] + [0.0]) * pad
    m = max(m, min_half)
    for n in _NICE:
        if n >= m:
            return float(n)
    return float(math.ceil(m))


def line(xs: List[float], ys: List[float], color: str, name: str, width: float = 2, dash: Optional[str] = None,
         legend: bool = True, mode: str = "lines", opacity: float = 1.0, hover: Optional[str] = None) -> dict:
    t = {"type": "scatter", "mode": mode, "x": [None if v is None else r6(v) for v in xs], "y": [None if v is None else r6(v) for v in ys],
         "name": name, "showlegend": legend, "opacity": opacity, "line": {"color": color, "width": width}, "connectgaps": False}
    if dash:
        t["line"]["dash"] = dash
    if hover is None:
        t["hoverinfo"] = "skip"
    else:
        t["hovertemplate"] = hover + "<extra></extra>"
    return t


def polygon(points: List[Sequence[float]], color: str, name: str, alpha: float = 0.22, width: float = 2, dash: Optional[str] = None,
            legend: bool = True) -> dict:
    pts = list(points) + [points[0]]
    t = line([p[0] for p in pts], [p[1] for p in pts], color, name, width, dash, legend)
    t["fill"] = "toself"
    t["fillcolor"] = _rgba(color, alpha)
    return t


def points(xs: List[float], ys: List[float], color: str, name: str, size: float = 7, legend: bool = True, symbol: str = "circle") -> dict:
    return {"type": "scatter", "mode": "markers", "x": [r6(v) for v in xs], "y": [r6(v) for v in ys], "name": name, "showlegend": legend,
            "marker": {"color": color, "size": size, "symbol": symbol}, "hoverinfo": "skip"}


def arrow(tail: Sequence[float], tip: Sequence[float], color: str, name: str, width: float = 3, dash: Optional[str] = None,
          legend: bool = True, head: float = 0.2, max_head: float = 0.35) -> List[dict]:
    """Mũi tên = đoạn thẳng + tam giác đầu mũi (tính theo đơn vị dữ liệu; khung nhìn tỉ lệ 1:1 nên hình đúng).
    Luôn trả về đúng 2 trace để thứ tự trace ổn định khi tạo khung hoạt hình."""
    dx, dy = tip[0] - tail[0], tip[1] - tail[1]
    L = math.hypot(dx, dy)
    shaft = line([tail[0], tip[0]], [tail[1], tip[1]], color, name, width, dash, legend,
                 hover=f"{name}: ({r6(tip[0])}, {r6(tip[1])})" if name else None)
    if L < 1e-9:
        tri = polygon([tip, tip, tip], color, name, 1.0, 1, None, False)
        return [shaft, tri]
    h = min(head * L, max_head)
    ux, uy = dx / L, dy / L
    bx, by = tip[0] - h * ux, tip[1] - h * uy
    w = 0.45 * h
    tri = polygon([tip, (bx - w * uy, by + w * ux), (bx + w * uy, by - w * ux)], color, name, 1.0, 1, None, False)
    return [shaft, tri]


def layout2d(half: float, title: Optional[str] = None, extra: Optional[dict] = None) -> dict:
    lay = {
        "xaxis": {"range": [-half, half], "zeroline": True, "zerolinewidth": 1.5, "showgrid": True, "constrain": "domain", "automargin": True, "title": {"text": "x"}},
        "yaxis": {"range": [-half, half], "zeroline": True, "zerolinewidth": 1.5, "showgrid": True, "scaleanchor": "x", "scaleratio": 1, "automargin": True, "title": {"text": "y"}},
        "margin": {"l": 52, "r": 16, "t": 40 if title else 16, "b": 48},
        "showlegend": False,  # chú giải do trang HTML vẽ (xem legend_from) để không chồng lấn với các điều khiển
        "hovermode": "closest",
        "uirevision": "viz",
    }
    if title:
        lay["title"] = {"text": title, "font": {"size": 14}}
    if extra:
        lay.update(extra)
    return lay


def animation_meta(frame_names: List[str], texts: List[str], active: int, duration: int = 90) -> dict:
    """Mô tả hoạt hình để trang HTML dựng thanh trượt và nút Chạy/Dừng (không nhúng điều khiển vào layout Plotly).
    `texts[i]` là nhãn đầy đủ của khung i (ví dụ "t = 0.3", "θ = 85°"); hoạt hình chạy ở trình duyệt từ dữ liệu `frames`."""
    assert len(frame_names) == len(texts) and 0 <= active < len(frame_names)
    return {"frames": list(frame_names), "texts": list(texts), "active": active, "duration": duration}


def legend_from(data: List[dict]) -> List[dict]:
    """Chú giải cho trang HTML: mỗi tên hiển thị một mục; `traces` là mọi trace cùng tên (đoạn thân, đầu mũi tên...)
    để bật/tắt cùng lúc."""
    out, seen = [], set()
    for t in data:
        name = t.get("name")
        if not name or name == "—" or not t.get("showlegend") or t.get("visible") is False or name in seen:
            continue
        seen.add(name)
        line, marker = t.get("line") or {}, t.get("marker") or {}
        kind = "fill" if t.get("fill") else ("marker" if t.get("mode") == "markers" else "line")
        out.append({"name": name, "kind": kind, "color": line.get("color") or marker.get("color") or "#888",
                    "dash": line.get("dash") or "solid", "traces": [i for i, u in enumerate(data) if u.get("name") == name]})
    return out


def _rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    if len(h) == 3:  # #rgb → #rrggbb
        h = "".join(ch * 2 for ch in h)
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"
