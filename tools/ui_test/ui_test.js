const { JSDOM } = require('jsdom');
const BASE = process.argv[2];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function openPage(cookieHeader) {
  const res = await fetch(BASE + '/', { headers: cookieHeader ? { Cookie: cookieHeader } : {} });
  const html = await res.text();
  const dom = new JSDOM(html, { runScripts: 'dangerously', url: BASE + '/', pretendToBeVisual: true, beforeParse(win) {
    win.HTMLElement.prototype.scrollIntoView = () => {};
    win.fetch = (u, opts = {}) => {
      const headers = { ...(opts.headers || {}) };
      if (cookieHeader) headers.Cookie = cookieHeader;
      return fetch(new URL(u, BASE + '/'), { ...opts, headers });
    };
  } });
  const w = dom.window;
  await sleep(150);
  return w;
}
async function waitSolved(w) {
  for (let i = 0; i < 200; i++) {
    await sleep(50);
    if (!w.document.getElementById('solveBtn').disabled && w.document.getElementById('out').textContent.trim()) return;
  }
  throw new Error('hết thời gian chờ');
}
function types(w) { return [...w.document.querySelectorAll('#ptype option')].map((o) => o.value); }

(async () => {
  // ---------- A. mọi dạng bài, mọi ví dụ, qua API thật (khách chưa đăng nhập)
  const w = await openPage('');
  const doc = w.document;
  const list = types(w);
  console.log('Số dạng bài trong menu:', list.length, '| nhóm chương:', doc.querySelectorAll('#ptype optgroup').length);
  let total = 0, ok = 0; const fails = [];
  for (const t of list) {
    doc.getElementById('ptype').value = t;
    doc.getElementById('ptype').dispatchEvent(new w.Event('change'));
    const seen = new Set();
    for (let k = 0; k < 6; k++) {
      const snapshot = JSON.stringify([doc.getElementById('sel').value, [...doc.querySelectorAll('#fields [data-key]')].map((e) => e.value)]);
      if (seen.has(snapshot)) break;           // đã quay vòng hết các ví dụ
      seen.add(snapshot);
      doc.getElementById('out').textContent = '';
      doc.getElementById('solveBtn').click();
      await waitSolved(w);
      const out = doc.getElementById('out').textContent;
      total++;
      if (out.includes('Kiểm chứng — đạt')) ok++; else fails.push([t, snapshot.slice(0, 90), out.slice(0, 160)]);
      doc.getElementById('exampleBtn').click();
    }
  }
  console.log(`A. ví dụ giải qua giao diện + API: ${ok}/${total} đạt kiểm chứng`);
  fails.forEach((f) => console.log('   LỖI', f));
  // trường hợp lỗi nhập: thông báo tiếng Việt, không treo
  doc.getElementById('ptype').value = 'determinant';
  doc.getElementById('ptype').dispatchEvent(new w.Event('change'));
  doc.querySelector('#fields [data-key=matrix]').value = '1 2\n3';
  doc.getElementById('solveBtn').click(); await waitSolved(w);
  console.log('B. lỗi nhập hiển thị:', JSON.stringify(doc.getElementById('out').textContent.slice(0, 80)));
  // tương tác: đổi phép toán ma trận thì các ô nhập thay đổi
  doc.getElementById('ptype').value = 'matrix_expr'; doc.getElementById('ptype').dispatchEvent(new w.Event('change'));
  const keysOf = () => [...doc.querySelectorAll('#fields [data-key]')].map((e) => e.dataset.key).join(',');
  const sel = doc.getElementById('sel'); const res = {};
  for (const op of ['add', 'scale', 'lincomb', 'transpose', 'power']) { sel.value = op; sel.dispatchEvent(new w.Event('change')); res[op] = keysOf(); }
  console.log('C. ô nhập theo phép toán:', JSON.stringify(res));

  // ---------- D. đã đăng nhập: giải, lưu, xem lại từ lịch sử
  const jar = {};
  const eat = (r) => (r.headers.getSetCookie ? r.headers.getSetCookie() : []).forEach((c) => { const [kv] = c.split(';'); const [k, v] = kv.split('='); jar[k] = v; });
  const cookie = () => Object.entries(jar).map(([k, v]) => `${k}=${v}`).join('; ');
  let r = await fetch(BASE + '/tai-khoan/login/'); eat(r);
  const token = (await r.text()).match(/name="csrfmiddlewaretoken" value="([^"]+)"/)[1];
  r = await fetch(BASE + '/tai-khoan/login/', { method: 'POST', redirect: 'manual', headers: { 'Content-Type': 'application/x-www-form-urlencoded', Cookie: cookie(), Referer: BASE + '/tai-khoan/login/' },
    body: new URLSearchParams({ username: 'ui_test', password: 'ui-test-pw-1', role: 'student', csrfmiddlewaretoken: token }) });
  eat(r);
  console.log('D0. đăng nhập:', r.status, '| có phiên:', !!jar.sessionid);
  const w2 = await openPage(cookie());
  const d2 = w2.document;
  w2.document.cookie = 'csrftoken=' + jar.csrftoken;
  console.log('D1. có khung lịch sử:', !!d2.getElementById('hist'));
  d2.getElementById('ptype').value = 'system'; d2.getElementById('ptype').dispatchEvent(new w2.Event('change'));
  d2.getElementById('solveBtn').click(); await waitSolved(w2);
  const stepsFresh = d2.querySelectorAll('#out .step').length;
  const saveBtn = [...d2.querySelectorAll('#out button')].find((b) => b.textContent.startsWith('Lưu'));
  console.log('D2. bước hiển thị khi giải:', stepsFresh, '| nút Lưu bài:', !!saveBtn);
  saveBtn.click(); await sleep(600);
  console.log('D3. sau khi bấm lưu:', JSON.stringify(saveBtn.textContent));
  await sleep(300);
  const items = [...d2.querySelectorAll('#hist .hist-item')];
  console.log('D4. mục lịch sử:', items.length, '|', items[0] ? items[0].textContent.slice(0, 70) : '');
  d2.getElementById('out').textContent = '';
  items[0].click(); await sleep(700);
  const stepsReopened = d2.querySelectorAll('#out .step').length;
  const o2 = d2.getElementById('out').textContent;
  console.log('D5. mở lại từ CSDL: bước =', stepsReopened, '(giống lúc giải:', stepsReopened === stepsFresh, ') | kiểm chứng đạt:', o2.includes('Kiểm chứng — đạt'));
  // gợi ý trực quan hóa
  d2.getElementById('ptype').value = 'determinant'; d2.getElementById('ptype').dispatchEvent(new w2.Event('change'));
  d2.querySelector('#fields [data-key=matrix]').value = '2 0\n1 3';
  d2.getElementById('solveBtn').click(); await waitSolved(w2);
  const vl = d2.querySelector('#out a.viz-link');
  console.log('E. liên kết minh họa:', !!vl && vl.getAttribute('href').startsWith('truc-quan/?template=determinant-area'));
  process.exit(0);
})().catch((e) => { console.error('LỖI KIỂM THỬ:', e); process.exit(1); });
