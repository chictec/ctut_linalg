# Thư viện đồ thị đi kèm

`plotly-cartesian.min.js` là gói **plotly.js-cartesian-dist-min 4.1.2** (giấy phép MIT, xem `PLOTLY_LICENSE.txt`), lấy từ kho npm.
Gói này chỉ gồm đồ thị 2D (scatter, bar, …) nên nhẹ (khoảng 1,5 MB); đủ cho các mẫu 2D của Module 2.
Được đặt trong dự án (không tải từ CDN) để chạy được khi mạng ngoài bị hạn chế và để cố định phiên bản.

Khi làm 3D: thêm gói `plotly.js-gl3d-dist-min` cùng phiên bản và chỉ nạp khi người dùng mở một mẫu 3D (tải theo yêu cầu).
Nâng cấp: `npm pack plotly.js-cartesian-dist-min@<phiên bản>`, chép tệp `plotly-cartesian.min.js` và `LICENSE` vào đây, rồi chạy
`python manage.py test visualization core.tests.test_viz_api` và `node tools/ui_test/viz_ui_test.js`.
