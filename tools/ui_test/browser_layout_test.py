"""Kiểm thử bố cục trang Trực quan hóa trong TRÌNH DUYỆT THẬT (Chromium qua Playwright), đo hình học các thành phần.

Dùng: python tools/ui_test/browser_layout_test.py http://127.0.0.1:8000 [thư_mục_lưu_ảnh]
Cần: pip install playwright && playwright install chromium   (công cụ phát triển tùy chọn)
Kiểm tra (mọi mẫu x 4 cỡ màn hình): không tràn ngang; chú giải/thanh trượt của Plotly không còn trong đồ thị; hàng hoạt hình chỉ hiện ở
mẫu có hoạt hình; đồ thị, hàng hoạt hình, chú giải xếp dọc không chồng lấn; chú giải nằm trong thẻ; nhãn trục và tiêu đề không bị cắt.
Tương tác: Chạy/Dừng, kéo thanh trượt, bật/tắt chú giải.
"""
import os
import sys

from playwright.sync_api import sync_playwright

BASE = sys.argv[1].rstrip("/")
OUT = sys.argv[2] if len(sys.argv) > 2 else None
ANIMATED = {"determinant-area": True, "linear-map-2d": True, "eigen-2d": True, "lines-planes": False, "span-independence": False, "vector-2d3d": False}
VIEWPORTS = [(1320, 815), (1024, 768), (768, 1024), (390, 844)]
results = []


def check(name, ok, extra=""):
    results.append(ok)
    if not ok:
        print("   ✘", name, extra)


JS_GEOM = """() => {
  const R = (el) => { if (!el) return null; const r = el.getBoundingClientRect(); return {l: r.left, t: r.top, r: r.right, b: r.bottom, w: r.width, h: r.height}; };
  const vis = (el) => !!el && el.offsetParent !== null;
  const plot = document.querySelector('#plot'), card = document.querySelector('#plotCard'), anim = document.querySelector('#anim'), leg = document.querySelector('#legend');
  const inside = (sel) => [...plot.querySelectorAll(sel)].map(R).filter(Boolean);
  return {
    overflow: document.documentElement.scrollWidth > window.innerWidth + 1,
    plot: R(plot), card: R(card), anim: vis(anim) ? R(anim) : null, animVisible: vis(anim), legend: R(leg),
    chips: [...leg.querySelectorAll('button')].map(R),
    plotlyChrome: plot.querySelectorAll('.legend, .slider-container, .updatemenu-container').length,
    labels: [...inside('.xtick text'), ...inside('.ytick text'), ...inside('.xtitle'), ...inside('.ytitle'), ...inside('.gtitle')],
    title: inside('.gtitle')[0] || null,
  };
}"""

with sync_playwright() as p:
    browser = p.chromium.launch()
    for (w, h) in VIEWPORTS:
        page = browser.new_page(viewport={"width": w, "height": h})
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)[:120]))
        for slug, has_anim in ANIMATED.items():
            tag = f"{slug} @{w}x{h}"
            page.goto(f"{BASE}/truc-quan/?template={slug}")
            page.wait_for_selector("#plot .main-svg", timeout=20000)
            page.wait_for_timeout(600)
            g = page.evaluate(JS_GEOM)
            check(f"{tag}: không tràn ngang", not g["overflow"])
            check(f"{tag}: không còn chú giải/thanh trượt của Plotly trong đồ thị", g["plotlyChrome"] == 0, g["plotlyChrome"])
            check(f"{tag}: hàng hoạt hình {'hiện' if has_anim else 'ẩn'} đúng", g["animVisible"] == has_anim)
            below = g["plot"]["b"]
            if g["anim"]:
                check(f"{tag}: hàng hoạt hình nằm dưới đồ thị", g["anim"]["t"] >= below - 1, (g["anim"]["t"], below))
                below = g["anim"]["b"]
            check(f"{tag}: chú giải nằm dưới phần trên, không chồng", g["legend"]["t"] >= below - 1, (g["legend"]["t"], below))
            check(f"{tag}: chú giải có mục", len(g["chips"]) >= 2, len(g["chips"]))
            check(f"{tag}: mọi mục chú giải nằm trong thẻ", all(c["l"] >= g["card"]["l"] - 1 and c["r"] <= g["card"]["r"] + 1 for c in g["chips"]))
            pl = g["plot"]
            check(f"{tag}: nhãn trục và tiêu đề không bị cắt", all(b["l"] >= pl["l"] - 1 and b["r"] <= pl["r"] + 1 and b["t"] >= pl["t"] - 1 and b["b"] <= pl["b"] + 1 for b in g["labels"]), len(g["labels"]))
            if g["title"]:
                check(f"{tag}: tiêu đề đồ thị không tràn khung", g["title"]["l"] >= pl["l"] - 1 and g["title"]["r"] <= pl["r"] + 1, (g["title"], pl))
            if OUT and (w, h) in ((1320, 815), (390, 844)):
                os.makedirs(OUT, exist_ok=True)
                page.locator("#plotCard").screenshot(path=os.path.join(OUT, f"{slug}_{w}.png"))
        check(f"@{w}x{h}: không có lỗi JavaScript", not errs, errs[:2])
        page.close()

    # ---- tương tác (màn hình lớn)
    page = browser.new_page(viewport={"width": 1320, "height": 815})
    page.goto(f"{BASE}/truc-quan/?template=eigen-2d")
    page.wait_for_selector("#plot .main-svg")
    page.wait_for_timeout(500)
    v0 = page.input_value("#animSlider")
    page.click("#btnPlay")
    check("Chạy: nút đổi thành Dừng", page.inner_text("#btnPlay").startswith("⏸") and page.get_attribute("#btnPlay", "aria-pressed") == "true")
    page.wait_for_timeout(600)
    v1 = page.input_value("#animSlider")
    check("Chạy: thanh trượt tiến theo hoạt hình", v1 != v0, (v0, v1))
    lbl = page.inner_text("#animLbl")
    check("Nhãn khớp vị trí thanh trượt", lbl == f"θ = {int(v1) * 5}°", (lbl, v1))
    page.click("#btnPlay")
    page.wait_for_timeout(100)
    v2 = page.input_value("#animSlider")
    page.wait_for_timeout(400)
    check("Dừng: thanh trượt đứng yên", page.input_value("#animSlider") == v2)
    page.fill("#animSlider", "0")
    page.dispatch_event("#animSlider", "input")
    page.wait_for_timeout(300)
    tip = page.evaluate("() => { const d = document.querySelector('#plot').data; return [d[4].x[1], d[4].y[1]]; }")
    check("Kéo về θ = 0°: vector v nằm ở (1, 0)", abs(tip[0] - 1) < 1e-3 and abs(tip[1]) < 1e-3, tip)
    chip = page.locator("#legend button").first
    name = chip.inner_text().strip()
    chip.click()
    page.wait_for_timeout(200)
    hidden = page.evaluate("(n) => document.querySelector('#plot').data.filter((t) => t.name === n).every((t) => t.visible === false)", name)
    check("Bấm chú giải: ẩn đường tương ứng", chip.get_attribute("aria-pressed") == "false" and hidden, name)
    chip.click()
    page.wait_for_timeout(200)
    check("Bấm lần nữa: hiện lại", chip.get_attribute("aria-pressed") == "true")
    page.goto(f"{BASE}/truc-quan/?template=linear-map-2d")
    page.wait_for_selector("#plot .main-svg")
    page.wait_for_timeout(500)
    page.fill("#animSlider", "0")
    page.dispatch_event("#animSlider", "input")
    page.wait_for_timeout(300)
    same = page.evaluate("() => { const d = document.querySelector('#plot').data; return d[2].x.length === d[0].x.length && d[2].x.every((v, i) => v === null || Math.abs(v - d[0].x[i]) < 1e-6); }")
    check("Biến đổi tại t = 0: lưới trùng lưới gốc (phép đồng nhất)", same)
    browser.close()

fails = results.count(False)
print(f"KẾT QUẢ: {len(results) - fails}/{len(results)} kiểm tra đạt" + (f", {fails} LỖI" if fails else ""))
sys.exit(1 if fails else 0)
