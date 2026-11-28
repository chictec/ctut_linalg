# Module 1 – Các dạng bài, cách nhập và phạm vi

Quy ước nhập: mỗi hàng ma trận một dòng, các phần tử cách nhau bằng khoảng trắng hoặc dấu phẩy; mỗi dòng của "hệ vector" là một vector; số thập phân dùng dấu chấm; phân số viết `a/b`; biểu thức đa thức dùng `+ - * / ^` và ngoặc, viết nhân ngầm (`2x`, `(m+1)y`). Các trường dưới đây là khóa của dữ liệu gửi tới `POST /api/solve/` (cùng `type`).

| Chương | `type` | Trường nhập | Phương pháp / lựa chọn | Phạm vi và giới hạn |
|---|---|---|---|---|
| 1.1 | `matrix_expr` | `matrix` (A), `matrix2` (B), `op`, `scalar` (k hoặc α), `scalar2` (β), `power` | `op`: add, sub, scale, lincomb (αA+βB), mul, transpose, power | Cỡ tối đa 8×8; lũy thừa: ma trận vuông cấp ≤ 5, số mũ 0–6; tích hiển thị ≤ 36 phần tử |
| 1.2 | `determinant` | `matrix` | `method`: auto, cofactor (Laplace), elimination | Ma trận vuông ≤ 8×8; mọi định thức con tính từng bước |
| 1.3 | `inverse` | `matrix` | Gauss–Jordan trên [A\|I]; cấp ≤ 3 kiểm tra det A từng bước | Vuông ≤ 8×8 |
| 1.4 | `rank` | `matrix` | Dạng bậc thang | ≤ 8×8 |
| 2.x | `system` | `equations` hoặc (`matrix` + `vector`) | `method`: gauss, cramer | ≤ 8 phương trình và 8 ẩn; Cramer cho hệ vuông, Δ = 0 tự chuyển sang Gauss–Jordan |
| 2.4 (CLO4) | `parametric` | `equations`, `param` (một chữ cái, mặc định m) | Khử Gauss với pivot chứa tham số, xét riêng các giá trị làm pivot hoặc vế phải bằng 0 | ≤ 5 phương trình, ≤ 4 ẩn, một tham số, hệ số là đa thức bậc ≤ 3 theo tham số; giá trị đặc biệt hữu tỉ hoặc vô tỉ bậc hai; ngoài phạm vi có cảnh báo |
| 3.2–3.4 | `independence` | `vectors` | Biến đổi sơ cấp trên ma trận cột | ≤ 8 vector |
| 3.5 (CLO4) | `subspace` | `equations` (tập xác định bởi hệ phương trình) **hoặc** `vectors` (tập sinh) | Kiểm tra 3 điều kiện không gian con; cơ sở và số chiều | Chỉ tập xác định bởi hệ phương trình tuyến tính hoặc tập sinh; chưa hỗ trợ điều kiện phi tuyến hay bất phương trình |
| 3.6 (CLO4) | `coordinates` | `vectors` (cơ sở B), `vector` (v) | Gauss–Jordan trên [B\|v]; báo khi B phụ thuộc hoặc v ngoài không gian sinh | ≤ 8 vector |
| 3.6 | `basis_change` | `vectors` (B), `vectors2` (B′) | P = (B′)⁻¹B bằng Gauss–Jordan trên [B′\|B] | Hai cơ sở của Rⁿ (n vector mỗi cơ sở), báo lỗi nếu phụ thuộc |
| 4.2 (CLO4) | `linear_map` | `method`: formula, images, matrix; `equations`; `vectors`, `vectors2`; `matrix` | formula: các thành phần f(x); images: A = W·B⁻¹; matrix: [f]_B = B⁻¹AB. Luôn kèm nhân, ảnh, hạng–số chiều, đơn/toàn ánh | Ánh xạ tuyến tính (không có số hạng hằng); [f]_B chỉ khi A vuông |
| 4.3–4.4 | `eigen` | `matrix` | Đa thức đặc trưng, nghiệm hữu tỉ + Horner, bậc hai; vector riêng; chéo hóa | Cấp ≤ 4; nghiệm chính xác khi tách được thừa số bậc ≤ 2, ngoài phạm vi chỉ có giá trị gần đúng kèm cảnh báo |
| 4.5 (CLO4) | `quadratic` | `equations` (q thuần nhất bậc 2) **hoặc** `matrix` (đối xứng) | Lagrange (biến đổi đồng thời hàng và cột), chỉ số quán tính, Sylvester | ≤ 5 biến; chỉ dạng toàn phương (chưa có dạng song tuyến tính tổng quát) |

## Chưa hỗ trợ
- **Hệ phương trình tuyến tính "chuẩn" (mục 2.6 đề cương):** đề cương không nêu định nghĩa; chờ giảng viên xác nhận định nghĩa để lập trình đúng (dạng bậc thang rút gọn đã được hiển thị trong mọi bài Gauss–Jordan).
- Hệ có nhiều hơn một tham số; hệ số theo tham số bậc > 3; ma trận phức; không gian con xác định bởi bất phương trình hoặc điều kiện phi tuyến; dạng song tuyến tính không đối xứng.
- Nhận dạng tự động dạng bài từ đề viết tự do (hiện sinh viên chọn dạng bài).

## Cách thể hiện kết quả (hợp đồng cho giao diện và Module 2)
Phản hồi `{"ok": true, "solution": {steps[], answer_latex, answer_text, checks[], verified, warnings[], solution_id?, viz}}`. Trường `viz` là gợi ý mẫu trực quan hóa tương ứng đề bài (hoặc `null`), ví dụ định thức 2×2 → `{"template": "determinant-area", "params": {"A": [[2, 0], [1, 3]]}}`. Hiện có gợi ý cho: định thức 2×2, trị riêng 2×2, ánh xạ tuyến tính 2×2 (formula/matrix), hệ 2×2, hai vector trong R². Trang giải toán hiển thị nút "Xem minh họa tương tác" mở thẳng trang Trực quan hóa (Module 2) với đúng mẫu và tham số này (xem `docs/MODULE2_THIET_KE.md`).
