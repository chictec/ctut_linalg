# Module 1 – Cách tính và độ tin cậy của lời giải từng bước

## 1. Ai tính cái gì (cập nhật sau khi hoàn thiện P1)

SymPy được dùng làm **bộ số học hữu tỉ chính xác** (phân số, không sai số làm tròn) và làm công cụ **đối chiếu**. Trình tự các bước biến đổi, **mọi giá trị hiển thị cho sinh viên** (kể cả định thức con, Δ, Δⱼ, det A, đa thức đặc trưng và các nghiệm) do mã Python của dự án tự tính và trình bày từng bước.

| Dạng bài | Phần do dự án tự lập trình (có hiển thị từng bước) |
|---|---|
| Hạng, độc lập tuyến tính, cơ sở | Chọn pivot, đổi hàng, chuẩn hóa, khử, đọc hạng và cơ sở |
| Hệ phương trình | Gauss–Jordan, so sánh hạng, ẩn cơ sở/tự do, nghiệm tổng quát; Cramer với Δ và Δⱼ tính từng bước (Δ = 0 thì tự chuyển sang Gauss–Jordan) |
| Định thức | Cấp 2, Sarrus, tam giác hóa; khai triển Laplace với **từng định thức con M_ij tính từng bước** (cấp 3 trở xuống một bước gọn, cấp ≥ 4 bằng biến đổi sơ cấp) |
| Ma trận nghịch đảo | Điều kiện khả nghịch: cấp ≤ 3 tính det A từng bước; cấp ≥ 4 dùng tiêu chuẩn "đưa được [A\|I] về [I\|B]". Sau đó Gauss–Jordan trên [A\|I] |
| Trị riêng, vector riêng, chéo hóa | **Khai triển đa thức đặc trưng** det(A−λI) từng bước (cấp 4: khai triển Laplace trên đa thức); **tìm nghiệm**: định lý nghiệm hữu tỉ + sơ đồ Horner, tách đa thức bậc 4 thành hai tam thức bậc hai, công thức nghiệm bậc hai; vector riêng bằng biến đổi sơ cấp; lập P, D |
| Phép toán ma trận | Từng phần tử của kết quả được tính và hiển thị (tích: công thức c_ij = Σ aᵢₖbₖⱼ kèm số cụ thể; lũy thừa: các tích liên tiếp) |
| Biện luận hệ có tham số | Khử Gauss không chia với pivot chứa tham số (đa thức); giá trị đặc biệt = nghiệm của các pivot và vế phải (giải bằng `polyroots`); mỗi trường hợp đặc biệt giải bằng Gauss–Jordan số |
| Tọa độ theo cơ sở, ma trận chuyển cơ sở | Gauss–Jordan trên [B\|v] và [B′\|B] |
| Không gian con | Kiểm tra vector 0 từng phương trình, chứng minh đóng kín bằng tính tuyến tính, cơ sở nghiệm bằng Gauss–Jordan |
| Phép biến đổi tuyến tính | Ma trận từ công thức (ảnh các vector cơ sở), A = W·B⁻¹ và [f]_B = B⁻¹AB bằng Gauss–Jordan và nhân ma trận từng phần tử; nhân và ảnh bằng biến đổi sơ cấp |
| Dạng toàn phương | Biến đổi đồng dư M = PᵀAP (cùng phép trên hàng rồi cột), dạng chính tắc, chỉ số quán tính; định thức con chính cho tiêu chuẩn Sylvester tính từng bước |

**Thư viện chỉ dùng để đối chiếu** và chỉ nằm trong các hàm có tên bắt đầu bằng `_verify` (`_verify_determinant`, `_verify_subdets`, `_verify_inverse`, `_verify_unique`, `_verify_charpoly`, `_verify_roots`…). Điều này được kiểm tra tự động (mục 2d).
Ngoài phần đối chiếu, SymPy còn dùng cho số học hữu tỉ, rút gọn căn thức (`sqrt`, `simplify`, `expand`) và lấy hệ số đa thức (`Poly`): các thao tác số học, không phải lời giải.

## 2. Mức độ tin cậy hiện có

**a) Mỗi bài tự kiểm chứng.** Sau khi giải, hệ thống đối chiếu bằng phương pháp độc lập: thế nghiệm ngược vào hệ, A·A⁻¹ = I, A·v = λv, P⁻¹AP = D, so với SymPy (`det`, `inv`, `rank`, `linsolve`, `charpoly`) và NumPy (`det`, `inv`, `matrix_rank`, `lstsq`, `eigvals`). Kết quả "đạt/chưa đạt" hiển thị cho sinh viên.

**b) Bộ kiểm thử tự động (146 kiểm thử đạt, trên SQLite, PostgreSQL 16 và MySQL 8.0).** Khoảng 65 kiểm thử là kiểm thử toán học của lõi (`solver/tests`: 30 kiểm thử lõi, 23 cho 7 dạng bài thêm ở P2, 7 áp dụng lại từng bước, 5 chốt chặn không dùng hàm thư viện); thêm 9 kiểm thử API/lưu trữ/trang giải toán cho 13 dạng (`core/tests/test_p2_api.py`); các kiểm thử còn lại thuộc phân quyền, CSDL, trang quản trị, API, hạ tầng. Chi tiết nguồn dữ liệu và cách so sánh ở mục 5.

**c) Kiểm tra độc lập từng bước (mới, `solver/tests/test_step_replay.py`).** Bộ kiểm tra đọc lại chính chuỗi LaTeX mà sinh viên nhìn thấy (phép biến đổi và ma trận sau mỗi bước), áp dụng lại phép biến đổi lên ma trận của bước trước bằng mã riêng, rồi so với ma trận đang hiển thị. Kết quả trên dữ liệu ngẫu nhiên (`python manage.py check_step_replay --seed 777 --n 300`, tái lập được): **3.600 bài, 18.073 bước biến đổi, 0 sai lệch**, gồm 12 dạng: hạng, nghịch đảo, hệ Gauss–Jordan, độc lập tuyến tính, định thức tam giác hóa, Cramer (Δ, Δⱼ cấp 4), khai triển Laplace (định thức con cấp 4), tọa độ theo cơ sở, chuyển cơ sở, ánh xạ từ ảnh cơ sở, nghiệm không gian con (hệ thuần nhất) và dạng toàn phương (biến đổi đồng thời hàng và cột); vector riêng với các ma trận mẫu. Độ phủ dữ liệu ngẫu nhiên không đều: mọi bài không gian con sinh ra đều là hệ thuần nhất (nhánh không thuần nhất được phủ bởi kiểm thử viết tay), và dạng toàn phương nghiêng về không xác định dấu. Biện luận tham số (hệ số là đa thức) không áp dụng được cách này, được kiểm tra bằng cách khác (xem mục e).

**d) Chốt chặn "không hộp đen" (mới, `solver/tests/test_no_black_box.py`).** Kiểm thử ghi lại mọi lần gọi `det`, `inv`, `rank`, `charpoly`, `rref`, `nullspace`, `eigenvals`, `roots`, `factor`, `factor_list`, `solve`, `linsolve`… xuất phát từ mã của lõi khi giải 30 bài thuộc mọi dạng, và khẳng định chúng chỉ nằm trong các hàm `_verify*`. Đã thử cố ý gài một lệnh gọi `det()` ngoài phần đối chiếu: chốt chặn phát hiện được. Chốt chặn nay phủ 43 bài thuộc cả 13 dạng. Một kiểm thử khác so khớp phạm vi trả lời chính xác của phần trị riêng với việc đa thức đặc trưng có nhân tử bất khả quy bậc > 2 theo SymPy trên 60 ma trận ngẫu nhiên.

**e) Kiểm chứng riêng cho biện luận tham số.** Mỗi lời giải tự kiểm tra: thế nghiệm tổng quát vào hệ (đồng nhất theo tham số); lấy mẫu 12 giá trị tham số (−4..4, 1/2, −3/2, 5/3 và các giá trị đặc biệt) so hạng và dạng nghiệm với dự đoán; với hệ vuông, mọi nghiệm thực của det A(t) làm đổi dạng nghiệm đều phải được xét riêng. Kiểm thử độc lập (`test_p2_types.py`): 25 hệ ngẫu nhiên có tham số, dạng nghiệm tại 41 giá trị tham số (−10..10, bước 1/2) đều khớp với kết luận biện luận. Cơ sở lập luận: ngoài các giá trị làm pivot hoặc vế phải bằng 0 mọi phép khử đều hợp lệ nên dạng nghiệm không đổi; mẫu giá trị chỉ là bằng chứng kiểm tra, không thay cho lập luận đó.

**f) Kiểm thử giao diện (`tools/ui_test`, jsdom).** Nạp trang giải toán vào jsdom, chạy qua máy chủ Django thật: 13 dạng bài, 36 ví dụ đều giải và đạt kiểm chứng, lỗi nhập hiển thị tiếng Việt, ô nhập đổi theo phép toán, lưu bài, mở lại bài từ lịch sử với cùng số bước, gợi ý minh họa. jsdom không phải trình duyệt thật: bố cục, MathJax và hiển thị thị giác chưa được kiểm tra.

## 3. Điều chưa được chứng minh
1. **Tính sư phạm:** chưa có giảng viên hay sinh viên đánh giá việc cách trình bày, thứ tự bước và lời giải thích có phù hợp. Cách chọn pivot ưu tiên phần tử ±1 có thể khác trình tự trong giáo trình; vẫn đúng toán nhưng khác cách giảng.
2. **Lời giải thích bằng chữ** viết theo mẫu cố định; bộ kiểm tra tự động chỉ xác nhận phép biến đổi và ma trận, không đánh giá nội dung câu chữ.
3. **Đối chiếu bằng NumPy dùng dung sai số thực:** với ma trận gần suy biến có thể báo "chưa đạt" dù kết quả hữu tỉ đúng. Kết quả chính của lời giải luôn từ số học hữu tỉ chính xác.
4. **Phạm vi:** ma trận tối đa 8×8; trị riêng chính xác chỉ khi cấp không quá 4 và đa thức đặc trưng phân tích được thành nhân tử bậc không quá 2 bằng nghiệm hữu tỉ và tách bậc 4 thành hai tam thức bậc hai hệ số nguyên; ngoài phạm vi (bậc 3 không có nghiệm hữu tỉ, bậc 4 không tách được, bậc 4 có hệ số phân số) chỉ có giá trị gần đúng, có cảnh báo rõ.
5. **Độ dài lời giải:** hoàn thiện từng bước làm lời giải dài hơn (ví dụ Cramer cấp 4 khoảng 40 bước, trị riêng cấp 4 khoảng 50 bước); giao diện có chế độ hiện từng bước một. Thời gian giải cấp 4 thường dưới 0,1 giây, riêng trị riêng cấp 4 có căn thức khoảng 1–2 giây (phần lớn ở bước rút gọn căn thức và đối chiếu).
6. **"Độc lập" có giới hạn:** SymPy và NumPy là thư viện được dùng rộng rãi nhưng cũng là phần mềm; nên bổ sung đối chiếu với đáp án của các bài trong giáo trình.

## 4. Việc còn lại
P1 (không dùng hàm thư viện để hiển thị giá trị) và P2 (dạng bài theo CLO4) **đã hoàn thành**; còn mục "hệ phương trình tuyến tính chuẩn" (2.6) chờ định nghĩa từ giảng viên. Còn lại, theo thứ tự ưu tiên:
1. Lập bộ khoảng 20–30 bài mẫu theo đề cương CB003 do giảng viên duyệt đáp án và cách trình bày; đưa vào kiểm thử tự động.
2. Cho giảng viên và một nhóm sinh viên dùng thử trên trình duyệt thật rồi thu phản hồi về độ rõ của các bước, trước khi dùng trong thực nghiệm.
3. Liên thông còn lại: ghi hoạt động `VIEW_STEP`, cập nhật `TopicProgress`, chấm đáp án bằng solver (`Question.solver_*`), nhập ma trận dạng lưới.

## 5. Nguồn dữ liệu ngẫu nhiên và cách so sánh với NumPy

**Nguồn dữ liệu.** Hoàn toàn do chương trình sinh ra (dữ liệu tổng hợp), không lấy từ giáo trình, đề thi hay sinh viên. Dùng `random.Random(hạt giống)` của Python với hạt giống cố định nên chạy lại cho đúng cùng một bộ bài: số nguyên trong khoảng −6..6 (ma trận), −4..4 (cột hệ số tự do), −3..3 (hệ vector); kích thước ngẫu nhiên 1–6. Lệnh `check_step_replay` sinh mỗi dạng 300 bài (hạng, nghịch đảo, hệ phương trình, độc lập tuyến tính, định thức): 1.498 bài hợp lệ (2 ma trận suy biến không có bước [A|I] để kiểm), tổng 6.940 bước biến đổi.
Hạn chế về độ phủ: ma trận ngẫu nhiên đầy đủ hiếm khi suy biến (chỉ 2/300 ma trận nghịch đảo và 3/300 định thức bằng 0), nên các trường hợp suy biến, hàng/cột toàn 0, hệ có cấu trúc đặc biệt chủ yếu được phủ bởi các ca biên viết tay. Dữ liệu cũng không đại diện cho dạng bài thật trong giáo trình.

**Hai nơi so sánh với NumPy.**
1. *Trong lõi, chạy ở mỗi lần giải* (`solver/engine/*.py`): ví dụ `np.linalg.det` (định thức, sai số tương đối 1e-6), `np.linalg.inv` và `np.allclose(..., atol=1e-7)` (nghịch đảo), `np.linalg.matrix_rank` (hạng, độc lập tuyến tính), `np.linalg.lstsq` (nghiệm hệ), `np.linalg.eigvals` (trị riêng, sai số 1e-5). Kết quả vào danh sách kiểm chứng và quyết định cờ `verified`.
2. *Trong mã kiểm thử* (`solver/tests/test_engine.py`), gọi NumPy trực tiếp và tự so sánh: định thức (`assertAlmostEqual(..., places=5)`), hạng ma trận chữ nhật, nghịch đảo (`np.allclose(inv, np.linalg.inv(A))` và `A @ inv ≈ I`), nghiệm hệ vuông (`np.allclose(got, np.linalg.solve(A, b))` cho cả Gauss–Jordan và Cramer). Với hệ tổng quát, độc lập tuyến tính và trị riêng, kiểm thử chỉ khẳng định `verified == True`, tức dựa vào các phép đối chiếu trong lõi (mục 1 ở trên).
