// Kiểm thử giao diện trang Trực quan hóa bằng jsdom + Plotly thật (nạp từ /static/), qua máy chủ Django thật.
const { JSDOM } = require('jsdom');
const BASE = process.argv[2];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const results = []; let failed = 0;
function check(name, cond, extra) { results.push([cond, name]); if (!cond) { failed++; console.log('   ✘', name, extra !== undefined ? JSON.stringify(extra).slice(0, 200) : ''); } }

async function waitFor(fn, ms = 6000) { const t0 = Date.now(); while (Date.now() - t0 < ms) { try { const v = fn(); if (v) return v; } catch (e) { /* chờ tiếp */ } await sleep(40); } throw new Error('hết thời gian chờ: ' + fn.toString().slice(0, 90)); }

async function openViz(search = '', cookie = '', csrf = '') {
  const url = BASE + '/truc-quan/' + search;
  const res = await fetch(url, { headers: cookie ? { Cookie: cookie } : {} });
  const html = await res.text();
  const calls = [];
  const dom = new JSDOM(html, { runScripts: 'dangerously', resources: 'usable', url, pretendToBeVisual: true, beforeParse(win) {
    win.HTMLElement.prototype.scrollIntoView = () => {};
    win.SVGElement.prototype.getBBox = () => ({ x: 0, y: 0, width: 50, height: 14 });
    win.SVGElement.prototype.getComputedTextLength = () => 40;
    win.HTMLCanvasElement.prototype.getContext = () => null;
    win.URL.createObjectURL = () => 'blob:x';
    win.prompt = () => null;
    win.fetch = async (u, opts = {}) => {
      const headers = { ...(opts.headers || {}) }; if (cookie) headers.Cookie = cookie;
      const abs = new URL(u, url);
      const r = await fetch(abs, { ...opts, headers });
      calls.push({ path: abs.pathname, method: opts.method || 'GET', status: r.status, body: opts.body });
      return r;
    };
  } });
  const w = dom.window; if (csrf) w.document.cookie = 'csrftoken=' + csrf;
  w.__calls = calls;
  await waitFor(() => w.Plotly && w.document.querySelectorAll('#list2d .tpl').length > 0, 15000);
  return w;
}
const $ = (w, id) => w.document.getElementById(id);
const area = (tr) => { let s = 0; for (let i = 0; i < tr.x.length - 1; i++) s += tr.x[i] * tr.y[i + 1] - tr.x[i + 1] * tr.y[i]; return Math.abs(s) / 2; };
const plotReady = (w) => $(w, 'plot').data && $(w, 'plot').data.length > 0 && !$(w, 'plot').classList.contains('loading');
const factsText = (w) => $(w, 'facts').textContent;
const inputs = (w) => [...w.document.querySelectorAll('#controls input[type=number]')];
async function setNum(w, el, v) { el.value = String(v); el.dispatchEvent(new w.Event('input', { bubbles: true })); }
const renders = (w) => w.__calls.filter((c) => c.path.endsWith('/viz/render/') && c.method === 'POST');

(async () => {
  // ---------------- A. danh sách mẫu và vẽ lần đầu (khách)
  let w = await openViz();
  const b2 = [...w.document.querySelectorAll('#list2d .tpl')], b3 = [...w.document.querySelectorAll('#list3d .tpl')];
  check('A1. có 6 mẫu 2D', b2.length === 6, b2.length);
  check('A2. mẫu 3D hiển thị "sắp có" và bị khóa', b3.length >= 3 && b3.every((b) => b.disabled && b.textContent.includes('sắp có')), b3.length);
  await waitFor(() => plotReady(w));
  check('A3. mẫu đầu tiên tự được chọn và vẽ', $(w, 'plot').data.length > 0 && factsText(w).length > 0);
  check('A4. không có thông báo lỗi', $(w, 'alert').hidden === true);
  check('A5. thanh topbar có nút đăng nhập với hai vai trò', /Sinh viên/.test(w.document.querySelector('.tb').textContent) && /Giảng viên/.test(w.document.querySelector('.tb').textContent));
  check('A6. dùng Plotly cục bộ (không CDN)', [...w.document.scripts].some((s) => (s.src || '').includes('/static/visualization/plotly-cartesian.min.js')) && ![...w.document.scripts].some((s) => (s.src || '').includes('cdn.plot.ly')));

  // ---------------- B. từng mẫu 2D
  const withFrames = new Set(['linear-map-2d', 'eigen-2d', 'determinant-area']);
  for (const b of b2) {
    const slug = b.dataset.slug; b.click();
    await waitFor(() => w.document.querySelector('#list2d .tpl[aria-current=true]').dataset.slug === slug && plotReady(w) && factsText(w).length > 0);
    const gd = $(w, 'plot'); const animVisible = !$(w, 'anim').hidden; const chips = $(w, 'legend').querySelectorAll('button').length;
    check(`B. ${slug}: vẽ được, có số liệu, ${withFrames.has(slug) ? 'có hàng hoạt hình' : 'không có hàng hoạt hình'}, chú giải HTML`,
      gd.data.length >= 3 && animVisible === withFrames.has(slug) && chips >= 2 && $(w, 'alert').hidden && $(w, 'prompts').children.length >= 3 && !(gd.layout.sliders || []).length, { n: gd.data.length, animVisible, chips });
  }

  // ---------------- C. tương tác: đổi tham số thì hình và số liệu đổi ngay
  w.document.querySelector('#list2d .tpl[data-slug="determinant-area"]').click();
  await waitFor(() => plotReady(w) && /det A/.test(factsText(w)));
  const gdD = $(w, 'plot'); const ins = inputs(w);
  check('C0. ma trận 2×2 có 4 ô nhập', ins.length === 4, ins.length);
  const n0 = renders(w).length;
  for (const [el, v] of [[ins[0], 3], [ins[1], 0], [ins[2], 0], [ins[3], 2]]) await setNum(w, el, v);
  await waitFor(() => /det A\s*6/.test(factsText(w).replace(/\n/g, '')) && plotReady(w));
  check('C1. A = diag(3, 2): det = 6 và diện tích hình bình hành = 6', Math.abs(area(gdD.data[1]) - 6) < 1e-6, area(gdD.data[1]));
  for (const [el, v] of [[ins[0], 1], [ins[1], 2], [ins[2], 2], [ins[3], 4]]) await setNum(w, el, v);
  await waitFor(() => /suy biến/.test(factsText(w)) && plotReady(w));
  check('C2. hai cột cùng phương: diện tích 0 và báo suy biến', area(gdD.data[1]) < 1e-9);
  const rng = w.document.querySelector('#controls input[type=range]'); rng.value = 2; rng.dispatchEvent(new w.Event('input', { bubbles: true }));
  await waitFor(() => inputs(w)[0].value === '2');
  check('C3. kéo thanh trượt cập nhật ô số', inputs(w)[0].value === '2');
  check('C4. mỗi lần chỉnh gọi máy chủ để lấy JSON (không vẽ ở máy chủ)', renders(w).length > n0 && renders(w).every((c) => c.status === 200));

  // ---------------- D. gõ liên tục: gộp yêu cầu và kết quả cuối đúng
  await waitFor(() => plotReady(w)); const nBefore = renders(w).length;
  for (let v = 1; v <= 25; v++) await setNum(w, inputs(w)[3], v);
  await waitFor(() => plotReady(w) && /det A\s*46/.test(factsText(w).replace(/\n/g, '')));
  check('D1. 25 lần gõ liên tiếp chỉ gửi vài yêu cầu (gộp)', renders(w).length - nBefore <= 6, renders(w).length - nBefore);
  check('D2. kết quả cuối khớp giá trị cuối (A = [[2,2],[2,25]] → det = 46)', /det A\s*46/.test(factsText(w).replace(/\n/g, '')));

  // ---------------- E. lỗi nhập
  const prevData = JSON.stringify($(w, 'plot').data.length);
  await setNum(w, inputs(w)[0], 150);
  await waitFor(() => !$(w, 'alert').hidden);
  check('E1. giá trị 150 bị từ chối bằng thông báo tiếng Việt', /không quá 100/.test($(w, 'alert').textContent), $(w, 'alert').textContent);
  check('E2. hình cũ vẫn còn', JSON.stringify($(w, 'plot').data.length) === prevData);
  await setNum(w, inputs(w)[0], 1); await waitFor(() => $(w, 'alert').hidden);
  check('E3. sửa lại thì thông báo biến mất', $(w, 'alert').hidden);

  // ---------------- G. nút chức năng
  $(w, 'btnReset').click(); await waitFor(() => plotReady(w) && inputs(w)[0].value === '2' && inputs(w)[3].value === '3');
  check('G1. Đặt lại khôi phục mặc định (A = [[2,0],[1,3]])', inputs(w).map((e) => e.value).join(',') === '2,0,1,3', inputs(w).map((e) => e.value));
  const rev0 = $(w, 'plot').layout.uirevision; $(w, 'btnRefit').click(); await waitFor(() => $(w, 'plot').layout.uirevision !== rev0);
  check('G2. Căn khung lại đổi uirevision', $(w, 'plot').layout.uirevision !== rev0);
  let copied = ''; Object.defineProperty(w.navigator, 'clipboard', { value: { writeText: async (t) => { copied = t; } }, configurable: true });
  $(w, 'btnLink').click(); await waitFor(() => copied);
  check('G3. liên kết sao chép chứa mẫu và tham số', copied.includes('template=determinant-area') && decodeURIComponent(copied).includes('"A":[[2,0],[1,3]]'), copied);
  let png = null; w.Plotly.downloadImage = (gd, o) => { png = o; };
  $(w, 'btnPng').click(); check('G4. Tải ảnh PNG gọi Plotly ở trình duyệt', png && png.format === 'png' && png.filename === 'determinant-area', png);

  // ---------------- F. liên kết chia sẻ
  w = await openViz('?template=eigen-2d&params=' + encodeURIComponent('{"A":[[0,-1],[1,0]]}'));
  await waitFor(() => plotReady(w) && /Trị riêng phức/.test(factsText(w)));
  check('F1. mở liên kết: đúng mẫu và tham số', w.document.querySelector('#list2d .tpl[aria-current=true]').dataset.slug === 'eigen-2d' && inputs(w).map((e) => e.value).join(',') === '0,-1,1,0');
  w = await openViz('?template=eigen-2d&params=' + encodeURIComponent('{khong hop le'));
  await waitFor(() => plotReady(w));
  check('F2. tham số hỏng trong liên kết: báo lỗi và dùng mặc định', /không hợp lệ/.test($(w, 'alert').textContent) || inputs(w).map((e) => e.value).join(',') === '2,1,1,2', $(w, 'alert').textContent);
  for (const bad of ['khong-co', 'vector-3d']) {
    w = await openViz('?template=' + bad); await waitFor(() => plotReady(w));
    check(`F3. mẫu "${bad}" không dùng được: chuyển về mẫu đầu tiên`, w.document.querySelector('#list2d .tpl[aria-current=true]').dataset.slug === 'vector-2d3d');
  }
  w = await openViz('?template=linear-map-2d&params=' + encodeURIComponent('{"A":[[999,0],[0,1]]}'));
  await waitFor(() => !$(w, 'alert').hidden);
  check('F4. tham số vượt giới hạn trong liên kết: máy chủ từ chối, giao diện báo lỗi', /không quá 100/.test($(w, 'alert').textContent), $(w, 'alert').textContent);

  // ---------------- H. đã đăng nhập
  const jar = {}; const eat = (r) => (r.headers.getSetCookie ? r.headers.getSetCookie() : []).forEach((c) => { const [kv] = c.split(';'); const i = kv.indexOf('='); jar[kv.slice(0, i)] = kv.slice(i + 1); });
  const cookie = () => Object.entries(jar).map(([k, v]) => `${k}=${v}`).join('; ');
  let r = await fetch(BASE + '/tai-khoan/login/?role=student'); eat(r);
  const token = (await r.text()).match(/name="csrfmiddlewaretoken" value="([^"]+)"/)[1];
  r = await fetch(BASE + '/tai-khoan/login/', { method: 'POST', redirect: 'manual', headers: { 'Content-Type': 'application/x-www-form-urlencoded', Cookie: cookie(), Referer: BASE + '/tai-khoan/login/' },
    body: new URLSearchParams({ username: 'ui_test', password: 'ui-test-pw-1', role: 'student', csrfmiddlewaretoken: token }) }); eat(r);
  check('H0. đăng nhập sinh viên thành công', r.status === 302 && !!jar.sessionid, r.status);
  w = await openViz('?template=eigen-2d', cookie(), jar.csrftoken);
  await waitFor(() => plotReady(w));
  check('H1. có nút Lưu cấu hình và khung cấu hình đã lưu', !!$(w, 'btnSave') && !!$(w, 'saved'));
  check('H2. topbar hiện tên tài khoản và nút đăng xuất', /ui_test/.test(w.document.querySelector('.tb').textContent) && !!w.document.querySelector('.tb form[action$="/logout/"]'));
  await waitFor(() => w.__calls.some((c) => c.path.endsWith('/viz/track/')));
  check('H3. mở mẫu thì ghi hoạt động VIEW_VISUAL', w.__calls.find((c) => c.path.endsWith('/viz/track/')).status === 200);
  await setNum(w, inputs(w)[1], 3); await waitFor(() => plotReady(w) && /3/.test(factsText(w)));
  $(w, 'btnSave').click(); await waitFor(() => w.document.querySelectorAll('#saved .saved-item').length === 1);
  check('H4. lưu cấu hình: xuất hiện trong danh sách', w.document.querySelectorAll('#saved .saved-item').length === 1);
  await setNum(w, inputs(w)[1], 0); await waitFor(() => plotReady(w));
  w.document.querySelector('#saved .saved-item button.open').click();
  await waitFor(() => inputs(w)[1].value === '3' && plotReady(w));
  check('H5. bấm cấu hình đã lưu: khôi phục đúng tham số', inputs(w)[1].value === '3');
  w.dispatchEvent(new w.Event('pagehide'));
  await waitFor(() => w.__calls.some((c) => c.path.endsWith('/viz/session/')));
  const ses = w.__calls.find((c) => c.path.endsWith('/viz/session/'));
  check('H6. rời trang: gửi phiên tương tác (số lần chỉnh, thời lượng)', ses.status === 201 && JSON.parse(ses.body).n_interactions >= 1, ses);
  w.document.querySelector('#saved .saved-item button.del').click();
  await waitFor(() => w.document.querySelectorAll('#saved .saved-item').length === 0);
  check('H7. xóa cấu hình', w.document.querySelectorAll('#saved .saved-item').length === 0);

  // ---------------- I. từ trang giải toán sang trực quan hóa
  const sp = await (await fetch(BASE + '/')).text();
  check('I1. trang giải toán có topbar và liên kết sang trực quan hóa', sp.includes('class="tb"') && sp.includes('truc-quan/?template='));

  const ok = results.filter((x) => x[0]).length;
  console.log(`\nKẾT QUẢ: ${ok}/${results.length} kiểm tra đạt${failed ? ', ' + failed + ' LỖI' : ''}`);
  process.exit(failed ? 1 : 0);
})().catch((e) => { console.error('LỖI KIỂM THỬ:', e.message); process.exit(2); });
