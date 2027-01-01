/* Đường đi act theo game: overlay (tui_may.py) đọc log, ở đây hiện thưởng còn sót và tự đánh dấu chặng đã qua. */
(() => {
'use strict';
const css = document.createElement('style');
css.textContent = `
.ta0{background:var(--panel);border:1px solid #40372b;border-image:var(--kh) 36/28px/3px stretch;padding:15px 18px;margin:0 0 16px;max-width:1500px;display:grid;gap:12px}.ta0 .h{display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center}.ta0 h2{margin:0;font:500 22px/1.2 Got,serif;color:var(--gold2)}.ta0 .h .go,.ta0 .h .btn{margin:0;height:42px}.ta0 p{margin:0;line-height:1.5}.ta0 select{height:38px;padding:0 10px;background:#110f0d;color:var(--text);border:1px solid var(--line);font:inherit}.ta0 label{display:flex;gap:7px;align-items:center;font-size:14px;color:var(--dim)}
.tal{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,430px),1fr));gap:8px}.tal li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 12px;align-items:center;background:#14110e;border:1px solid #352d24;border-left:4px solid #ffc46b;padding:9px 12px}.tal li.do{border-left-color:#ff8f70}.tal li.ok{border-left-color:#86e0ab}.tal b{display:block;font-size:16px}.tal small{color:var(--dim);font-size:13.5px;line-height:1.4}.tal .n{display:flex;gap:6px}.tal button{margin:0;height:34px;padding:0 11px;font-size:14px;white-space:nowrap}.ta0 summary{cursor:pointer;color:#e0c27a;font-size:15px}.ta0 details .tal{margin-top:10px}`;
css.textContent += '.tph{display:flex;flex-wrap:wrap;gap:8px}.ta0 .tph .btn{margin:0;height:40px;display:inline-flex;gap:9px;align-items:center}.tph .btn[aria-pressed=true]{border-color:var(--gold);background:#46371f}.tph kbd{font:600 12px system-ui,sans-serif;color:#c9ad74;border:1px solid #5d4a2b;padding:2px 6px}';
document.head.append(css);
let D = null, o = null, tk = 0, loi = '', dau = '', ky = '', mo = false;
const gon = t => t.toLowerCase().replace(/^the /, ''), ten0 = z => gon(z.replace(/ \(quay lại\)|: Memorial Gate/, ''));
/* đánh dấu chặng theo game: tới khu nào thì mọi chặng bắt buộc trước đó coi như xong */
function dongBo() {
  const v = D.nv; if (!v?.nay || !D.chay || !D.bat) return; const k = v.ten + v.nay + v.cap + D.thuong.filter(t => t.tt === 'xong').length; if (k === ky) return; ky = k;
  if (v.ten && lvS.nv && lvS.nv !== v.ten) lvS.xong = {}; if (v.ten) lvS.nv = v.ten;
  const n = +v.nay[0], a = LVA[n - 1], z = gon(v.nay.slice(2)); if (!a) return; const co = new Set(v.khu.map(x => +x[0]));
  for (const b of LVA) if (b.n < n && co.has(b.n)) lvDone(b, b.s.length - 1);
  const I = a.s.map((x, j) => [x, j]).filter(([x]) => x.z.split(/, | và /).some(t => ten0(t) === z)), j = (I.find(([, i]) => !lvS.xong[n + '-' + i]) || I.at(-1) || [])[1];
  if (j > 0) { const t = a.s.map((x, i) => [x, i]).filter(([x, i]) => i < j && (x.k === 'main' || x.k === 'town')).at(-1); if (t) lvDone(a, t[1]); }
  for (const t of D.thuong) if (t.tt === 'xong') LVA[t.act - 1].s.forEach((x, i) => { if (x.k === 'ghe' && t.khu.some(q => x.z.includes(q))) lvS.xong[t.act + '-' + i] = 1; });
  if (v.cap) lvS.lv = v.cap; if (lvS.act !== n) { lvS.act = n; lvChon = -1; } lvSave(); if (tab === 'lv') drawLv();
}
const dong = (t, lop, nut) => `<li class="${lop}"><span><b>${esc(t.chu)}</b><small>Act ${t.act}, ${esc(t.khu.join(' / '))}. ${esc(t.cach)}</small></span><span class="n">${nut}</span></li>`, n1 = (t, x, chu, c = 'btn') => `<button class="${c}" data-tt="${x}" data-id="${esc(t.id)}">${chu}</button>`;
function hinh() {
  if (loi) return `<div class="ta0"><p class="warn">${esc(loi)}</p></div>`; const v = D.nv, T = D.thuong || [], chinh = t => t.loai !== 'ban';
  if (!D.chay) return `<div class="ta0"><div class="h"><p style="flex:1;min-width:min(100%,380px)"><b>Muốn nhắc ngay trong game:</b> bấm icon <b>Overlay PoE</b>, nằm cạnh icon Tổng hợp PoE. Vào khu nào, khung nhỏ trong game báo ngay thưởng vĩnh viễn ở đó, chỗ nên rẽ và món còn sót. Tool chỉ đọc log của game.</p></div></div>`;
  const sot = T.filter(t => chinh(t) && (t.tt === 'thieu' || t.tt === 'sot')), ghe = T.filter(t => chinh(t) && t.tt === 'ghe'), ngo = T.filter(t => chinh(t) && t.tt === 'ngo'), ok = T.filter(t => t.tt === 'xong'), phu = T.filter(t => !chinh(t) && ['thieu', 'sot', 'ngo'].includes(t.tt));
  return `<div class="ta0"><div class="h"><h2>${!v || !v.khu.length ? 'Đang chờ vào game' : sot.length ? `Còn thiếu ${sot.length} thưởng` : ghe.length ? `${ghe.length} chỗ nên quay lại ghé` : ngo.length ? `${ngo.length} thưởng chưa chắc đã lấy` : 'Chưa sót thưởng nào'}</h2>${v?.khu.length ? `<p class="dim" style="flex:1">${esc(v.ten || 'Nhân vật mới')}${v.cap ? `, cấp ${v.cap}` : ''}${v.nay ? `, đang ở <b style="color:var(--gold2)">${esc(v.nay.slice(2))}</b>` : ''}</p>` : '<p class="dim" style="flex:1">Vào một khu bất kỳ là tool nhận ra.</p>'}
  ${D.ds.length > 1 ? `<label>Theo nhân vật<select data-c><option value="">Tự nhận ra</option>${D.ds.map(x => `<option value="${esc(x.ten)}" ${D.chon === x.ten ? 'selected' : ''}>${esc(x.ten)} (${esc(x.lop)} ${x.cap})</option>`).join('')}</select></label>` : ''}<label><input type="checkbox" data-n ${D.bat ? 'checked' : ''}> Nhắc trong game</label><button class="btn" data-cd>Tùy chọn</button></div>
  ${sot.length ? `<ul class="tal">${sot.map(t => dong(t, 'do', n1(t, 1, 'Đã lấy'))).join('')}</ul>` : ''}
  ${ghe.length ? `<p class="dim">Đi quá ngã rẽ rồi, nhớ quay lại ghé:</p><ul class="tal">${ghe.map(t => dong(t, '', n1(t, 1, 'Đã lấy'))).join('')}</ul>` : ''}
  ${ngo.length ? `<p class="dim">Đã đi qua, nhưng log không ghi nên tool chưa chắc:</p><ul class="tal">${ngo.map(t => dong(t, '', n1(t, 1, 'Đã lấy') + n1(t, 0, 'Chưa'))).join('')}</ul>` : ''}
  ${ok.length || phu.length ? `<details ${mo ? 'open' : ''}><summary>Đã lấy ${ok.length} thưởng${phu.length ? `, ${phu.length} bàn craft chưa mở` : ''}</summary><ul class="tal">${ok.map(t => dong(t, 'ok', n1(t, 0, 'Hiện lại'))).join('')}${phu.map(t => dong(t, '', n1(t, 1, 'Đã mở'))).join('')}</ul></details>` : ''}
  <div class="tph">${[['boss', 'Mẹo đánh boss'], ['duong', 'Thứ tự đi'], ['khu', 'Việc trong khu'], ['thuong', 'Thưởng còn thiếu'], ['exp', 'Farm exp ở đâu']].map(([k, t]) => `<button class="btn" data-tr="${k}" aria-pressed="${(D.trang || []).includes(k)}">${t}${D.phim?.[k] ? `<kbd>${esc(D.phim[k])}</kbd>` : ''}</button>`).join('')}</div>
  <p class="note" style="margin:0">Trong game, bấm phím ở trên để mở từng bảng, bấm lại để đóng. Lấy thưởng rồi mà vẫn bị nhắc thì bấm nút bánh răng cạnh khung, mục Thưởng. Điểm passive thì tool tự biết.</p></div>`;
}
function ve() { if (!o?.isConnected || !(D || loi)) return; const h = hinh(); if (h === dau && o.innerHTML) return; dau = h; o.innerHTML = h; }
async function nap() { try { D = await api('/api/act'); loi = ''; } catch (e) { loi = e.message; } ve(); if (!loi) dongBo(); }
const gui = async b => { try { D = await post('/api/act', b); loi = ''; } catch (e) { loi = e.message; } ve(); if (!loi) dongBo(); };
document.addEventListener('click', e => { const t = e.target.closest?.('#lvtheo button'); if (!t) return; const d = t.dataset; if ('cd' in d) return nap1('caidatlop.js').then(() => LopUI.mo('lv')); if (d.tr) return gui({ lam: 'trang', trang: d.tr }); if (d.id) gui({ lam: 'danh', id: d.id, xong: d.tt === '1' }); });
document.addEventListener('change', e => { const t = e.target; if (!t.closest?.('#lvtheo')) return; if ('c' in t.dataset) gui({ lam: 'chon', ten: t.value }); if ('n' in t.dataset) gui({ lam: 'nhac', co: t.checked }); });
document.addEventListener('toggle', e => { if (e.target.closest?.('#lvtheo')) mo = e.target.open; }, true);
window.ActUI = { ve: e => { o = e; if (D) ve(); if (!tk) { nap(); tk = setInterval(() => { if (tab !== 'lv') { clearInterval(tk); tk = 0; return; } if (!document.hidden && !o?.contains(document.activeElement?.closest?.('select'))) nap(); }, 2500); } } };
})();
