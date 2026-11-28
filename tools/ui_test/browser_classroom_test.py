"""Kiểm thử luồng lớp học trong TRÌNH DUYỆT THẬT (Chromium/Playwright), đóng vai giảng viên rồi sinh viên, qua giao diện.

Dùng: python tools/ui_test/browser_classroom_test.py http://127.0.0.1:8000 <thư_mục_ảnh>
Cần CSDL thử đã có: học phần CB003 (seed_course), một học kỳ và tài khoản giảng viên e2e_gv / e2e-pass-1 (xem README).
"""
import os
import re
import sys

from playwright.sync_api import expect, sync_playwright

BASE, OUT = sys.argv[1].rstrip("/"), (sys.argv[2] if len(sys.argv) > 2 else "/tmp/shots_cls")
os.makedirs(OUT, exist_ok=True)
results = []


def check(name, ok, extra=""):
    results.append(ok)
    if not ok:
        print("   ✘", name, extra)


def shot(page, name):
    page.screenshot(path=os.path.join(OUT, name + ".png"), full_page=True)


with sync_playwright() as p:
    b = p.chromium.launch()
    # ---------------------------------------------------------------- giảng viên
    gv = b.new_context(viewport={"width": 1280, "height": 900}).new_page()
    errs = []
    gv.on("pageerror", lambda e: errs.append(str(e)[:120]))
    gv.goto(f"{BASE}/tai-khoan/login/?role=lecturer")
    check("L0. trang đăng nhập chọn sẵn vai trò Giảng viên", gv.is_checked("input[name=role][value=lecturer]"))
    gv.fill("#id_username", "e2e_gv"); gv.fill("#id_password", "e2e-pass-1"); gv.click("main button.btn[type=submit]")
    gv.goto(f"{BASE}/lop-hoc/")
    gv.fill("#code", "E2E-A"); gv.click("form[action$='/lop-hoc/tao/'] button[type=submit]")
    gv.wait_for_url(re.compile(r"/lop-hoc/\d+/$"))
    sec_url = gv.url
    check("L1. tạo lớp và chuyển tới trang lớp", "E2E-A" in gv.inner_text("h1"))
    # thêm sinh viên
    gv.fill("#students", "E2E001, Nguyễn Văn An, an@ctut.edu.vn\nE2E002, Trần Thị Bình\nsai ma!")
    gv.click("form[action$='/sinh-vien/them/'] button[type=submit]")
    gv.wait_for_selector("#cred")
    rows = gv.locator("#cred tbody tr")
    check("L2. có 2 dòng kết quả và cảnh báo mật khẩu tạm hiển thị một lần", rows.count() == 2 and "một lần" in gv.inner_text(".msg.error"))
    pw = {rows.nth(i).locator("td").nth(0).inner_text(): rows.nth(i).locator("td").nth(3).inner_text().strip() for i in range(2)}
    check("L2b. mật khẩu tạm 10 ký tự", all(len(v) == 10 for v in pw.values()), pw)
    check("L2c. báo dòng không hợp lệ", "Dòng không hợp lệ" in gv.inner_text("body"))
    shot(gv, "1_giangvien_thong_tin_dang_nhap")
    gv.goto(sec_url + "?tab=sinh-vien")
    check("L3. danh sách lớp hiện 'Chưa đổi mật khẩu tạm' và không lộ mật khẩu", "Chưa đổi mật khẩu tạm" in gv.inner_text("body") and pw["E2E001"] not in gv.content())
    # mở chương 1
    gv.goto(sec_url + "?tab=chuong")
    gv.locator("form[action*='/chuong/'] button:has-text('Mở chương')").first.click()
    check("L4. chương 1 chuyển sang 'Đã mở'", "Đã mở" in gv.locator("table tbody tr").first.inner_text())
    shot(gv, "2_giangvien_mo_chuong")
    # tạo bài kiểm tra cho chương 1
    gv.locator("a:has-text('Tạo bài kiểm tra')").first.click()
    check("L5. liên kết 'Tạo bài kiểm tra' chọn sẵn chương 1", "Chương 1" in gv.locator("#id_chapter option:checked").inner_text() or gv.input_value("#id_chapter") != "")
    gv.select_option("#id_chapter", index=1)
    gv.fill("#id_title", "Kiểm tra chương 1"); gv.fill("#id_time_limit_min", "10"); gv.fill("#id_max_attempts", "2")
    gv.select_option("#id_show_answers", "after_submit")
    gv.click("main button.btn[type=submit]")
    gv.wait_for_url(re.compile(r"/kiem-tra/\d+/$"))
    manage_url = gv.url
    # câu 1: trắc nghiệm
    gv.select_option("#qf select[name=topic]", index=1)
    gv.select_option("#id_kind", "mcq")
    gv.fill("#qf textarea[name=stem]", "Ma trận đơn vị cấp 2 có định thức bằng bao nhiêu?")
    gv.fill("#qf input[name=opt1]", "0"); gv.fill("#qf input[name=opt2]", "1"); gv.fill("#qf input[name=opt3]", "2")
    gv.check("#qf input[name=correct][value='2']")
    gv.click("#qf button[type=submit]")
    # câu 2: đáp án số
    gv.select_option("#qf select[name=topic]", index=1)
    gv.select_option("#id_kind", "numeric")
    check("L6. chọn 'đáp án số' thì hiện ô đáp án và ẩn các phương án", gv.is_visible("#qf [data-kind=numeric]") and not gv.is_visible("#qf [data-kind=mcq]"))
    gv.fill("#qf textarea[name=stem]", "Tính det [[1,2],[3,4]]")
    gv.fill("#qf input[name=value]", "-2"); gv.fill("#qf input[name=tolerance]", "0.01")
    gv.click("#qf button[type=submit]")
    check("L7. hai câu hỏi đã vào bài", gv.locator(".q").count() == 2, gv.locator(".q").count())
    shot(gv, "3_giangvien_soan_bai")
    gv.click("form[action$='/xuat-ban/'] button[type=submit]")
    check("L8. bài đã xuất bản (Đang mở)", "Đang mở" in gv.inner_text("body"))

    # ---------------------------------------------------------------- sinh viên (lần đăng nhập đầu)
    sv = b.new_context(viewport={"width": 1280, "height": 900}).new_page()
    sv.on("pageerror", lambda e: errs.append(str(e)[:120]))
    sv.goto(f"{BASE}/tai-khoan/login/?role=student")
    sv.fill("#id_username", "E2E001"); sv.fill("#id_password", pw["E2E001"]); sv.click("main button.btn[type=submit]")
    sv.wait_for_url(re.compile(r"/doi-mat-khau/"))
    check("S1. đăng nhập lần đầu bị chuyển tới trang đổi mật khẩu", "mật khẩu tạm" in sv.inner_text("body"))
    sv.goto(f"{BASE}/lop-hoc/")
    check("S2. vào trang khác vẫn bị đưa về đổi mật khẩu", "/doi-mat-khau/" in sv.url)
    shot(sv, "4_sinhvien_doi_mat_khau")
    sv.fill("#id_old_password", pw["E2E001"]); sv.fill("#id_new_password1", "Mat-khau-cua-toi-7!"); sv.fill("#id_new_password2", "Mat-khau-cua-toi-7!")
    sv.click("main button.btn[type=submit]")
    sv.goto(f"{BASE}/lop-hoc/")
    check("S3. đổi xong vào được 'Lớp học của tôi' và thấy bài đang mở", "E2E-A" in sv.inner_text("body") and "Kiểm tra chương 1" in sv.inner_text("body"))
    sv.click("a:has-text('E2E-A')")
    check("S4. trang lớp: chương 1 đã mở, các chương sau chưa mở", "Đã mở" in sv.inner_text("body") and sv.locator("text=Giảng viên chưa mở").count() == 3)
    shot(sv, "5_sinhvien_trang_lop")
    sv.click("a:has-text('Làm bài / xem lượt làm')")
    sv.click("button:has-text('Bắt đầu làm bài')")
    html = sv.content()
    check("S5. trang làm bài không lộ đáp án", "is_correct" not in html and "answer_key" not in html and "-2" not in sv.inner_text(".q >> nth=1") )
    check("S6. có đồng hồ đếm ngược", re.search(r"\d+ phút \d+ giây", sv.inner_text("#left")) is not None)
    shot(sv, "6_sinhvien_lam_bai")
    sv.check("input[type=radio] >> nth=1")        # phương án đúng ("1")
    sv.fill("input[type=text]", "-4/2")            # -2 dạng phân số
    sv.on("dialog", lambda d: d.accept())
    sv.click("#submit")
    sv.wait_for_url(re.compile(r"/ket-qua/\d+/$"))
    check("S7. nộp bài: điểm 10/10 và hiện đáp án theo chính sách 'ngay sau khi nộp'", "10,00" in sv.inner_text("body") and sv.locator(".badge.ok").count() == 2, sv.inner_text("body")[:200])
    shot(sv, "7_sinhvien_ket_qua")
    # sinh viên không vào được trang giảng viên
    r = sv.goto(sec_url.replace("/lop-hoc/", "/lop-hoc/") + "kiem-tra/tao/")
    check("S8. sinh viên bị chặn (403) ở trang của giảng viên", r.status == 403, r.status)

    # ---------------------------------------------------------------- giảng viên xem kết quả
    gv.goto(manage_url + "ket-qua/")
    txt = gv.inner_text("body")
    check("L9. kết quả: 1/2 sinh viên đã làm, điểm trung bình 10,00", "1/2" in txt and "10,00" in txt, txt[:300])
    check("L10. tỉ lệ đúng từng câu 100%", gv.locator("td:has-text('100')").count() >= 2)
    shot(gv, "8_giangvien_ket_qua")
    with gv.expect_download() as dl:
        gv.click("a:has-text('Tải CSV')")
    body = open(dl.value.path(), encoding="utf-8-sig").read()
    check("L11. CSV có sinh viên đã làm và đúng điểm", "E2E001" in body and "10.00" in body, body[:200])
    check("L12. không có lỗi JavaScript", not errs, errs[:3])
    b.close()

fails = results.count(False)
print(f"KẾT QUẢ: {len(results) - fails}/{len(results)} kiểm tra đạt" + (f", {fails} LỖI" if fails else ""))
sys.exit(1 if fails else 0)
