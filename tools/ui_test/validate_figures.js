// Kiểm tra dữ liệu hình của engine bằng chính Plotly.js (bản đi kèm trong dự án):
//  (1) Plotly.validate cho data/layout và (mẫu) từng khung hoạt hình; (2) Plotly.newPlot + animate thật trong jsdom.
// Dùng: python manage.py export_viz_figures --out /tmp/figs.json && node validate_figures.js /tmp/figs.json
const { JSDOM } = require('jsdom'); const fs = require('fs'); const path = require('path');
const BUNDLE = path.join(__dirname, '..', '..', 'visualization', 'static', 'visualization', 'plotly-cartesian.min.js');
const figs = JSON.parse(fs.readFileSync(process.argv[2] || '/tmp/figs.json', 'utf8'));
const dom = new JSDOM('<!DOCTYPE html><body><div id="p" style="width:700px;height:500px"></div></body>', { runScripts: 'outside-only', pretendToBeVisual: true });
const w = dom.window;
w.SVGElement.prototype.getBBox = () => ({ x: 0, y: 0, width: 50, height: 14 }); w.SVGElement.prototype.getComputedTextLength = () => 40;
w.HTMLCanvasElement.prototype.getContext = () => null; w.URL.createObjectURL = () => 'blob:x';
w.eval(fs.readFileSync(BUNDLE, 'utf8'));
let bad = 0, nframes = 0, ignored = 0, legendQuirk = 0;
// Plotly.validate tự bị lỗi nội bộ ("validateFunction") khi có khóa layout.legend mà dữ liệu chỉ còn một trace hiển thị (kể cả đồ thị
// chấm điểm bình thường); dựng thật bằng newPlot không bị. Khi gặp, kiểm tra lại phần còn lại KHÔNG có legend và ghi nhận.
function safeValidate(data, layout) {
  try { return w.Plotly.validate(data, layout) || []; } catch (e) {
    const { legend, ...rest } = layout || {}; legendQuirk++;
    return w.Plotly.validate(data, rest) || [];
  }
}
for (const f of figs) {
  try {
    const { data, layout, frames } = f.figure;
    // Trace cố ý ẩn (visible=false) hoặc cố ý rỗng không được Plotly xử lý thuộc tính: bỏ qua các cảnh báo đó.
    const skip = new Set(data.map((t, i) => (t.visible === false || (t.x && t.x.length === 0)) ? i : -1).filter((i) => i >= 0));
    // `args` của sliders/updatemenus là tham số tự do của animate: Plotly.validate báo "got reset" sai (cảnh báo giả đã biết).
    const errs = safeValidate(data, layout).filter((e) => !(e.container === 'data' && skip.has(e.trace)));
    for (const e of errs) { if ((e.path || []).includes('args')) { ignored++; continue; } bad++; console.log('LỖI', f.slug, e.msg, e.path); }
    const fl = frames || []; const sample = new Set([0, Math.floor(fl.length / 2), fl.length - 1]);
    for (const [fi, fr] of fl.entries()) {
      nframes++;
      if (fr.traces.length !== fr.data.length || fr.traces.some((i) => i >= data.length)) { bad++; console.log('LỖI cấu trúc khung', f.slug); continue; }
      if (!sample.has(fi)) continue;
      fr.traces.forEach((idx, k) => {
        const merged = Object.assign({}, data[idx], fr.data[k]);
        if (merged.visible === false || (merged.x && merged.x.length === 0)) return;
        for (const e of (w.Plotly.validate([merged], {}) || [])) { bad++; console.log('LỖI khung', f.slug, e.msg); }
      });
    }
  } catch (e) { bad++; console.log('NGOẠI LỆ validate', f.slug, String(e.message).slice(0, 120)); }
}
console.log(`Plotly.validate: ${figs.length} hình, ${nframes} khung hoạt hình: ${bad} lỗi (bỏ qua ${ignored} cảnh báo giả ở args của animate; ${legendQuirk} hình phải kiểm tra không kèm legend do lỗi nội bộ của Plotly.validate)`);
(async () => {
  let ok = 0, fail = 0;
  for (const f of figs) {
    const div = w.document.getElementById('p'); div.innerHTML = '';
    try {
      await w.Plotly.newPlot(div, { data: f.figure.data, layout: Object.assign({ width: 700, height: 500 }, f.figure.layout), frames: f.figure.frames || [], config: f.figure.config });
      if (f.figure.frames && f.figure.frames.length) await w.Plotly.animate(div, [f.figure.frames[3].name], { frame: { duration: 0, redraw: true }, transition: { duration: 0 }, mode: 'immediate' });
      ok++;
    } catch (e) { fail++; console.log('LỖI dựng', f.slug, String(e.message).slice(0, 100)); }
  }
  console.log(`Plotly.newPlot + animate trong jsdom: ${ok} thành công, ${fail} lỗi`);
  process.exit(bad || fail ? 1 : 0);
})();
