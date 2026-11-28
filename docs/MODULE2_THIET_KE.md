# Module 2 – Trực quan hóa: thiết kế và hiện trạng (giai đoạn 2D)

Phiên bản 0.11 (bố cục đã được kiểm tra trong trình duyệt thật). Phạm vi đã làm: **6 mẫu 2D**, vẽ bằng Plotly.js ở trình duyệt, máy chủ chỉ trả dữ liệu JSON. 3D là giai đoạn sau (mục 11).

## 1. Mục tiêu chức năng
Giúp sinh viên **thao tác và quan sát** các khái niệm trừu tượng của Đại số tuyến tính (đề tài: "tăng khả năng trực quan hóa kiến thức", "tăng tính tự chủ và năng lực tư duy toán học"):
- đổi tham số (ma trận, vector, hệ số) bằng thanh trượt hoặc ô số và thấy hình thay đổi ngay;
- đọc các số liệu đúng đi kèm hình (định thức, trị riêng, số nghiệm...) và các câu hỏi gợi ý "Hãy thử";
- chia sẻ một cấu hình bằng liên kết; lưu cấu hình riêng (đã đăng nhập);
- đi từ một bài giải ở Module 1 sang minh họa tương ứng chỉ bằng một nút.

Ranh giới: Module 1 cho **lời giải từng bước**; Module 2 cho **hình tương tác**, không thay thế lời giải. Kết luận số liệu trong hình (ví dụ "vô nghiệm") được kiểm tra khớp với Module 1 trong kiểm thử.

## 2. Quyết định kiến trúc chính
Câu hỏi: ai tính hình và ai vẽ? Đã cân nhắc ba phương án.

| Phương án | Ưu | Nhược | Kết luận |
|---|---|---|---|
| A. Máy chủ tính bằng NumPy và **trả JSON**; trình duyệt vẽ bằng Plotly.js và gọi lại khi đổi tham số | Một nơi duy nhất chứa logic toán, kiểm thử được bằng Python; máy chủ nhẹ (không dựng ảnh) | Mỗi lần chỉnh có một vòng gọi mạng | **Chọn** |
| B. Tính hết bằng JavaScript ở trình duyệt | Tức thời tuyệt đối, chạy offline | Toán nằm hai nơi (Python cho Module 1, JS cho Module 2), khó bảo đảm nhất quán | Để dành làm tối ưu nếu độ trễ thành vấn đề |
| C. Máy chủ dựng ảnh (Matplotlib) | Đơn giản | Không tương tác, tốn CPU/RAM trên Render Free (512 MB) | Loại |

Để phương án A vẫn "tức thời": (1) công việc tính rất nhẹ, **p50 khoảng 3–5 ms, p95 không quá khoảng 6,5 ms** trên máy chủ phát triển cục bộ (200 yêu cầu mỗi mẫu, máy rảnh; thỉnh thoảng có điểm ngoại lệ cỡ 60–70 ms); (2) trình duyệt gộp các thao tác liên tiếp (chờ 60 ms) và **hủy yêu cầu cũ** khi có yêu cầu mới; (3) các hoạt hình (kéo thanh t của phép biến đổi, quay vector v) chạy **hoàn toàn ở trình duyệt** từ dữ liệu `frames` do máy chủ gửi kèm, không gọi mạng. Giới hạn: chưa đo trên Render Free, nơi độ trễ mạng và khởi động nguội (dịch vụ ngủ sau 15 phút) sẽ lớn hơn nhiều.

## 3. Kiến trúc tổng thể
```
Trình duyệt: /truc-quan/  (visualization/templates/visualization/index.html)
  ├─ GET  /api/v1/viz/templates/   danh sách mẫu + hợp đồng tham số (param_schema) + câu hỏi gợi ý
  ├─ POST /api/v1/viz/render/      {template, params} → {figure: {data, layout, frames, config}, facts, notes}
  └─ Plotly.js (bản cục bộ, vẽ ở trình duyệt)

api/viz_views.py  ──►  visualization/engine/   (Python + NumPy, không phụ thuộc Django)
                           ├─ catalog.py     hợp đồng tham số, mặc định, mô tả, câu hỏi gợi ý (nguồn duy nhất)
                           ├─ params.py      kiểm tra tham số theo schema → VizError (thông báo tiếng Việt)
                           ├─ plot2d.py      đường, đa giác, mũi tên, khung nhìn, hoạt hình
                           └─ templates2d.py 6 bộ dựng hình
Module 1 ──► solver/viz_link.py: từ đề bài trả về {template, params} → nút "Xem minh họa" ở trang giải toán
```

## 4. Các mẫu 2D
| Mẫu (`slug`) | Hình | Số liệu đi kèm | Tương tác |
|---|---|---|---|
| `determinant-area` | hình vuông đơn vị và hình bình hành tạo bởi hai cột của A | det A (đúng bằng phân số), diện tích, giữ/đảo hướng, khả nghịch | thanh t: I → A |
| `linear-map-2d` | lưới gốc và lưới sau biến đổi, ảnh hình vuông, ảnh của e₁, e₂ | det, vết, hạng, bảo toàn độ dài/góc | thanh t: I → A |
| `eigen-2d` | đường tròn đơn vị và ảnh (elip), các phương riêng, v và Av | trị riêng dạng đúng (ví dụ (1 ± √5)/2, hoặc phức), vector riêng, chéo hóa được hay không | thanh θ: quay v |
| `lines-planes` | hai đường thẳng và giao điểm | det, rank A, rank [A\|b], kết luận nghiệm | chỉnh hệ số |
| `span-independence` | các tổ hợp nguyên i·u + j·v, hình bình hành hoặc đường thẳng sinh | hạng, số chiều, quan hệ phụ thuộc v = k·u | chỉnh u, v |
| `vector-2d3d` | u, v, a·u, b·v, w = a·u + b·v, quy tắc hình bình hành | w, |w|, u·v, góc, vuông góc/cùng phương | chỉnh u, v, a, b |

Phân loại (det = 0, số nghiệm, loại trị riêng) tính **đúng bằng phân số** từ cách người dùng viết số (0.1 là 1/10); số thực chỉ dùng để vẽ.

## 5. Hợp đồng dữ liệu hình
`POST /api/v1/viz/render/` trả:
```json
{"ok": true, "template": "eigen-2d", "dimension": 2, "params": {...đã chuẩn hóa...},
 "figure": {"data": [trace Plotly...], "layout": {...}, "frames": [...tùy chọn...], "config": {...}},
 "facts": [{"label": "Trị riêng λ1", "value": "1"}], "notes": ["..."]}
```
- `figure` là đúng định dạng Plotly (`Plotly.react(div, figure)` dùng trực tiếp); trình duyệt chỉ thêm màu theo chế độ sáng/tối.
- Số lượng và thứ tự trace cố định cho mỗi mẫu; `frames[i].traces` là chỉ số trace được cập nhật.
- Mũi tên là đoạn thẳng cộng tam giác đầu mũi tên tính theo đơn vị dữ liệu (khung nhìn tỉ lệ 1:1 nên hình đúng) thay vì chú thích, để hoạt hình cập nhật được.
- **Chú giải và điều khiển hoạt hình không nằm trong layout Plotly.** Phản hồi có thêm `legend` (mỗi mục: tên, màu, kiểu nét, các trace cùng tên để bật/tắt cùng lúc) và `animation` (tên các khung, nhãn từng khung như "t = 0.3" hoặc "θ = 85°", khung mở đầu, thời lượng mỗi khung; `null` nếu mẫu không có hoạt hình). Trang HTML dựng chú giải và thanh trượt/nút Chạy-Dừng từ hai trường này. Lý do: ở bản 0.10, chú giải, thanh trượt và nút của Plotly cùng xếp ở đáy đồ thị và **chồng lên nhau** (lỗi do người dùng phát hiện bằng ảnh chụp màn hình; kiểm thử mô phỏng trước đó không thể thấy).
- JSON chặt chẽ (không NaN/Infinity); kích thước 1,9–37 KB (chưa nén).
- Lỗi luôn có dạng `{"ok": false, "error": "<tiếng Việt>"}`.

## 6. API
| Đường dẫn | Phương thức | Quyền | Ghi chú |
|---|---|---|---|
| `/api/v1/viz/templates/` | GET | công khai | mẫu 3D hiện là "sắp có" (`available: false`); mẫu bị tắt trong quản trị không hiện |
| `/api/v1/viz/render/` | POST | công khai, không cần CSRF | không có tác dụng phụ; giới hạn tần suất |
| `/api/v1/viz/saved/` | GET, POST | đăng nhập + CSRF | tối đa 50 cấu hình mỗi người; tham số được kiểm tra khi lưu |
| `/api/v1/viz/saved/<id>/` | DELETE | đăng nhập + CSRF | chỉ xóa được cấu hình của chính mình |
| `/api/v1/viz/track/` | POST | đăng nhập + CSRF | ghi `LearningActivity` loại `VIEW_VISUAL` khi mở một mẫu (tối đa một lần mỗi 30 giây cho cùng mẫu) |
| `/api/v1/viz/session/` | POST | đăng nhập + CSRF | ghi `VizSession`: số lần chỉnh tham số, thời lượng (gửi khi rời trang) |

## 7. Cơ sở dữ liệu
Không thêm bảng hay migration; dùng các bảng đã có: `VizTemplate` (nạp từ catalog bởi `seed_course`), `Visualization` (cấu hình đã lưu, `library = "plotly"`), `VizSession`, `LearningActivity`.

## 8. Giao diện
- Dưới đồ thị là hàng điều khiển hoạt hình (chỉ hiện ở mẫu có hoạt hình: nút Chạy/Dừng, nhãn giá trị, thanh trượt) rồi chú giải dạng thẻ có thể bấm để ẩn/hiện từng đường; xuống dòng tự nhiên trên màn hình hẹp.
- Ô điều khiển **dựng tự động từ `param_schema`** (số, vector, ma trận, đúng/sai): mỗi giá trị có thanh trượt và ô số; ô số cho phép nhập ngoài khoảng của thanh trượt (tối đa |100|).
- `uirevision` giữ nguyên mức phóng/thu của người dùng khi đổi tham số; nút "Căn khung lại" đưa về mặc định.
- Liên kết chia sẻ (`?template=...&params=...`) luôn được cập nhật; nút sao chép liên kết, tải ảnh PNG (dựng ở trình duyệt), đặt lại, lưu cấu hình.
- Thanh topbar chung có nút **Đăng nhập** cho phép chọn vai trò **Sinh viên** hoặc **Giảng viên**; đăng nhập đúng vai trò mới vào được (chọn sai vai trò báo rõ nguyên nhân sau khi mật khẩu đúng); quản trị viên đăng nhập ở cả hai lựa chọn.
- Truy cập: thanh điều hướng có liên kết bỏ qua, thông báo lỗi dùng `role="alert"`, số liệu và nhãn đồ thị được cập nhật cho trình đọc màn hình.

## 9. Bảo mật
- Không `eval`; tham số được kiểm tra theo schema (kiểu, kích thước, hữu hạn, |giá trị| ≤ 100, không khóa lạ, không nhận chuỗi/boolean thay cho số).
- `render` không có tác dụng phụ nên không cần CSRF; mọi thao tác ghi dùng phiên đăng nhập kèm CSRF (kiểm thử bảo đảm bị từ chối khi thiếu).
- Giới hạn tần suất mặc định 3.000 yêu cầu/phút, tính **theo tài khoản** nếu đã đăng nhập, **theo IP** nếu chưa. Phía sau reverse proxy cần `TRUSTED_PROXY_COUNT` (Render: 1) để lấy đúng IP; chỉ tin phần tử `X-Forwarded-For` do proxy của mình thêm vào. `/healthz/full` có trường `client_ip_seen` để kiểm tra cấu hình.
- Plotly.js được **đặt trong dự án** (bản `plotly.js-cartesian-dist-min` 4.1.2, giấy phép MIT, khoảng 1,5 MB), không tải từ CDN: không phụ thuộc mạng ngoài, cố định phiên bản.

## 10. Kiểm thử và kiểm chứng (đo trên mã hiện tại)
| Nội dung | Kết quả |
|---|---|
| Bộ kiểm thử Django | 299 kiểm thử đạt trên SQLite, PostgreSQL 16 và MySQL 8.0 (chưa nạp bảng múi giờ) |
| Hình học của engine (31 kiểm thử) | diện tích hình bình hành = \|det A\| trên 200 ma trận; lưới biến đổi = A·lưới gốc trên 60 ma trận; khung hoạt hình tại t bằng ma trận (1−t)I + tA; phương riêng thỏa A·v ∥ v và loại trị riêng khớp NumPy trên 300 ma trận; kết luận hệ phương trình khớp phân tích hạng (400 hệ) và **khớp lời giải của Module 1** (60 hệ) |
| Kiểm tra tham số | 19 kiểu đầu vào xấu bị từ chối với thông báo tiếng Việt (NaN, vô cực, 1e308, chuỗi thay số, sai kích thước, khóa lạ...) |
| Dữ liệu hình với chính Plotly | `Plotly.validate`: 49 hình (mặc định, ngẫu nhiên, ca biên), 813 khung hoạt hình, 0 lỗi; dựng thật `Plotly.newPlot` kèm `animate`: 49/49 thành công |
| Bố cục trong **trình duyệt thật** (Chromium, `tools/ui_test/browser_layout_test.py`) | 216/216 kiểm tra đo hình học: 6 mẫu × 4 cỡ màn hình (1320, 1024, 768, 390 px): không tràn ngang, đồ thị – hàng hoạt hình – chú giải xếp dọc không chồng lấn, chú giải nằm trong thẻ, nhãn trục và tiêu đề không bị cắt, không còn chú giải/thanh trượt của Plotly trong đồ thị; thêm Chạy/Dừng, kéo thanh trượt, bật/tắt chú giải. Đã thử độ nhạy: cố ý gây chồng lấn thì phép đo báo lỗi |
| Giao diện (jsdom + Plotly thật + máy chủ Django thật) | 40/40 kiểm tra: 6 mẫu 2D, 3D bị khóa, đổi tham số cập nhật hình và số liệu, gộp 25 lần gõ thành vài yêu cầu, lỗi nhập, liên kết chia sẻ (hợp lệ, hỏng, mẫu lạ, vượt giới hạn), đăng nhập, lưu/khôi phục/xóa cấu hình, ghi hoạt động và phiên |
| Độ trễ | xem mục 2 |

**Chưa kiểm chứng:** màu sắc và độ mượt của hoạt hình (chỉ xem ảnh chụp tĩnh), tương tác cảm ứng trên điện thoại thật, trình duyệt khác Chromium (Firefox, Safari), hiệu năng trên Render Free. `Plotly.validate` có hai điểm yếu đã biết (báo sai ở `args` của hoạt hình; tự lỗi nội bộ khi layout có `legend` mà chỉ còn một trace hiển thị) nên script kiểm tra xử lý riêng và báo cáo rõ; dựng thật không bị ảnh hưởng.

## 11. Lộ trình 3D (chưa làm)
- **Mẫu dự kiến** (đã hiện "sắp có" trong menu): vector và tổ hợp tuyến tính trong R³; mặt phẳng và hệ 3 phương trình, 3 ẩn; không gian sinh của 2–3 vector; phép biến đổi tuyến tính trong R³; trị riêng và vector riêng trong R³.
- **Kỹ thuật:** thêm mẫu với `dimension = 3` vào catalog; dùng trace `scatter3d`, `mesh3d`, `cone` của Plotly; hợp đồng API không đổi (trường `dimension` đã có). Gói đang dùng chỉ có đồ thị 2D (nhẹ); khi mở một mẫu 3D mới **tải theo yêu cầu** gói `plotly.js-gl3d-dist-min` cùng phiên bản.
- **Rủi ro cần xử lý khi làm:** WebGL trên máy yếu hoặc điện thoại (cần phương án dự phòng: hiển thị ba hình chiếu 2D); hoạt hình 3D nặng hơn; giao diện chọn góc nhìn; kiểm thử hình học 3D (ví dụ |det| bằng thể tích hình hộp, giao ba mặt phẳng khớp lời giải Module 1).
- **Không cần làm lại:** catalog, kiểm tra tham số, cách dựng ô điều khiển, API, lưu cấu hình, ghi hoạt động.

## 12. Giá trị nghiên cứu (phân biệt đóng góp khoa học và sản phẩm phần mềm)
- **Sản phẩm phần mềm:** trang trực quan hóa, engine, API (tài liệu này). Việc xây phần mềm tự nó không phải đóng góp khoa học.
- **Cơ hội thu dữ liệu cho thực nghiệm sư phạm** (chỉ khi người dùng đăng nhập): số lần mở từng mẫu (`VIEW_VISUAL`), số lần chỉnh tham số và thời lượng mỗi phiên (`VizSession`). Các số này mô tả mức độ **sử dụng**, chưa phải mức độ **hiểu**; muốn kết luận về hiệu quả học tập cần so sánh nhóm thực nghiệm và nhóm đối chứng bằng bài kiểm tra và bảng hỏi (phần việc của đề tài, chưa thực hiện).
- Các câu hỏi "Hãy thử" có thể trở thành nhiệm vụ trong kịch bản dạy học; việc chúng có giúp sinh viên hiểu hơn hay không cần được đánh giá bằng dữ liệu thực nghiệm. Hiện chưa có số liệu nào về hiệu quả giáo dục của module này.

## 13. Triển khai
- Tệp Plotly nằm ở `visualization/static/visualization/`; `build.sh` (`collectstatic`) và WhiteNoise phục vụ trên Render. Không có thay đổi mô hình dữ liệu nên **không cần `migrate`**, nhưng cần chạy lại `python manage.py seed_course` để nạp catalog (6 mẫu) vào `VizTemplate`; thiếu bước này các API lưu cấu hình trả 404 ("chưa được nạp") còn việc xem và vẽ vẫn hoạt động.
- `render.yaml` đặt `TRUSTED_PROXY_COUNT=1`. Sau khi triển khai, mở `/healthz/full` và kiểm tra `client_ip_seen` là IP của bạn.

## 14. Việc còn lại và rủi ro
1. Xem thử trên điện thoại thật và trình duyệt khác Chromium (bố cục đã được kiểm tra bằng Chromium ở 4 cỡ màn hình).
2. Giảng viên rà soát nội dung các câu hỏi "Hãy thử" và mô tả từng mẫu.
3. Đo độ trễ trên Render sau khi triển khai; nếu chậm, cân nhắc phương án B cho riêng các mẫu đơn giản.
4. Mở rộng gợi ý minh họa từ Module 1 sang các dạng bài khác (hiện có: định thức 2×2, trị riêng 2×2, ánh xạ tuyến tính 2×2, hệ 2×2, hai vector trong R²).
5. 3D (mục 11).
