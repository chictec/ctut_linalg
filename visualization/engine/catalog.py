"""Danh mục mẫu trực quan hóa: hợp đồng tham số (schema), giá trị mặc định, mô tả và câu hỏi gợi ý.

Đây là NGUỒN DUY NHẤT của hợp đồng: `seed_course` nạp vào bảng VizTemplate từ đây, engine kiểm tra tham số theo đây,
trang web dựng các ô điều khiển từ đây. Không phụ thuộc Django.
"""
from __future__ import annotations


def _p(**kw):
    return {"type": "object", "properties": kw}


def _num(label, lo=-5, hi=5, step=0.1):
    return {"type": "number", "label": label, "min": lo, "max": hi, "step": step}


MAT2 = {"type": "matrix", "rows": 2, "cols": 2, "label": "Ma trận A"}


def VEC(label):  # noqa: N802
    return {"type": "vector", "dim": 2, "label": label}


# slug -> thông tin mẫu. `dimension` là số chiều của hình (2 hoặc 3); mọi mẫu hiện có là 2D.
TEMPLATES = {
    "vector-2d3d": {
        "title": "Vector và phép toán vector", "kind": "vector", "topic": (3, 1), "dimension": 2,
        "schema": _p(u=VEC("Vector u"), v=VEC("Vector v"), a=_num("Hệ số a"), b=_num("Hệ số b")),
        "defaults": {"u": [2, 1], "v": [-1, 2], "a": 1, "b": 1},
        "description": "Biểu diễn hình học của tổ hợp tuyến tính w = a·u + b·v bằng quy tắc hình bình hành.",
        "prompts": ["Đặt a = 1, b = 1: w nằm ở đâu so với hình bình hành dựng trên u và v?",
                    "Đổi dấu của b: w thay đổi thế nào? Khi nào w = 0?",
                    "Chọn u, v cùng phương (định thức 0): w có thể rời khỏi đường thẳng đó không?"],
    },
    "span-independence": {
        "title": "Không gian sinh và độc lập tuyến tính", "kind": "span", "topic": (3, 2), "dimension": 2,
        "schema": _p(u=VEC("Vector u"), v=VEC("Vector v")),
        "defaults": {"u": [1, 2], "v": [2, 4]},
        "description": "Các tổ hợp nguyên i·u + j·v phủ cả mặt phẳng khi u, v độc lập tuyến tính, chỉ phủ một đường thẳng khi phụ thuộc.",
        "prompts": ["Với u = (1, 2), v = (2, 4): vì sao các điểm chỉ nằm trên một đường thẳng?",
                    "Thay đổi một thành phần của v sao cho các điểm phủ cả mặt phẳng. Định thức [u v] lúc đó bằng bao nhiêu?",
                    "Đặt u = 0: không gian sinh là gì và hệ {u, v} có độc lập không?"],
    },
    "lines-planes": {
        "title": "Đường thẳng, mặt phẳng và hệ phương trình", "kind": "plane", "topic": (2, 1), "dimension": 2,
        "schema": _p(system={"type": "matrix", "rows": 2, "cols": 3, "label": "Ma trận mở rộng [A|b]"}),
        "defaults": {"system": [[1, 1, 3], [1, -1, 1]]},
        "description": "Mỗi phương trình a·x + b·y = c là một đường thẳng; nghiệm của hệ là giao điểm của các đường thẳng.",
        "prompts": ["Giữ nguyên vế trái, đổi c của một phương trình để hai đường song song: hệ có nghiệm không?",
                    "Làm cho phương trình thứ hai là bội của phương trình thứ nhất: nghiệm là gì?",
                    "So sánh định thức của A với số nghiệm của hệ."],
    },
    "linear-map-2d": {
        "title": "Phép biến đổi tuyến tính trong mặt phẳng", "kind": "linear_map", "topic": (4, 2), "dimension": 2,
        "schema": _p(A=MAT2, show_grid={"type": "boolean", "label": "Hiện lưới biến đổi"}),
        "defaults": {"A": [[1, 1], [0, 1]], "show_grid": True},
        "description": "Hình ảnh của lưới và hình vuông đơn vị qua x ↦ Ax; kéo thanh t để thấy phép biến đổi dần từ I đến A.",
        "prompts": ["Với A = [[1, 1], [0, 1]]: hình vuông đơn vị biến thành gì? Diện tích có đổi không?",
                    "Chọn A có định thức 0: toàn bộ mặt phẳng bị ép lên đâu?",
                    "Chọn A = [[0, -1], [1, 0]]: đây là phép biến đổi gì và vì sao độ dài được bảo toàn?"],
    },
    "eigen-2d": {
        "title": "Trị riêng và vector riêng", "kind": "eigen", "topic": (4, 3), "dimension": 2,
        "schema": _p(A=MAT2),
        "defaults": {"A": [[2, 1], [1, 2]]},
        "description": "Quay vector v quanh gốc và quan sát Av: khi v nằm trên phương riêng thì Av cùng phương với v.",
        "prompts": ["Kéo góc θ đến khi Av cùng phương với v: v lúc đó là vector riêng ứng với trị riêng nào?",
                    "Chọn A = [[0, -1], [1, 0]]: vì sao không có lúc nào Av cùng phương với v?",
                    "Chọn ma trận đối xứng: hai phương riêng có vuông góc không?"],
    },
    "determinant-area": {
        "title": "Định thức và diện tích", "kind": "matrix", "topic": (1, 2), "dimension": 2,
        "schema": _p(A=MAT2),
        "defaults": {"A": [[2, 0], [1, 3]]},
        "description": "Hình bình hành dựng trên hai cột của A có diện tích |det A|; dấu của det A cho biết phép biến đổi giữ hay đảo hướng.",
        "prompts": ["Đổi hai cột cho nhau: diện tích và dấu của định thức thay đổi thế nào?",
                    "Nhân một cột với 2: diện tích thay đổi bao nhiêu lần?",
                    "Làm hai cột cùng phương: diện tích bằng bao nhiêu?"],
    },
}

# Các mẫu 3D dự kiến (giai đoạn sau): hiển thị trong menu ở trạng thái "sắp có", chưa có engine.
PLANNED_3D = [
    {"slug": "vector-3d", "title": "Vector và tổ hợp tuyến tính trong R³"},
    {"slug": "lines-planes-3d", "title": "Mặt phẳng và hệ 3 phương trình, 3 ẩn"},
    {"slug": "span-3d", "title": "Không gian sinh của 2–3 vector trong R³"},
    {"slug": "linear-map-3d", "title": "Phép biến đổi tuyến tính trong R³"},
    {"slug": "eigen-3d", "title": "Trị riêng và vector riêng trong R³"},
]
