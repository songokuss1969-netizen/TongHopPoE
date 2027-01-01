/* Mục Farm ra tiền: cách farm, cây Atlas bấm được, hàng đáng săn, sổ farm. Dùng chung hàm của giaodien.html */
(() => {
'use strict';
const css = document.createElement('style');
css.textContent = `
#fa{max-width:1640px}#fa .dim{color:var(--dim)}#fa .fsg button{height:42px;padding:0 19px;font-size:15px}.sth th,.sth td{text-align:left!important}.fsg{margin:0 0 16px;width:max-content;max-width:100%}
.fbg{display:grid;grid-template-columns:1.12fr 1fr 1fr;gap:14px;margin:0 0 18px}.fto{position:relative;text-align:left;color:var(--text);font:inherit;padding:19px 21px;border:1px solid #6d5631;border-image:var(--ks) 36/30px/4px stretch;background:linear-gradient(130deg,#4a3517,#1c1916 64%);cursor:pointer;min-width:0;display:grid;align-content:start;gap:4px}.fto:hover{background:linear-gradient(130deg,#5d441f,#221e19 66%)}.fto .st{position:absolute;right:20px;top:13px;font:500 34px/1 Got,serif;color:#8d6c3a}.fto b{font:500 21px/1.2 Got,serif;color:var(--gold2);padding-right:34px}.fto .tien{font:500 37px/1.15 Got,serif;color:#86e0ab}.fto .tien small{font:400 14px BVP,sans-serif;color:var(--dim)}.fto p{margin:0;font-size:13.5px;color:#cfc5b2}
.fgr{display:grid;grid-template-columns:repeat(auto-fill,minmax(322px,1fr));gap:14px}
.fcd{display:flex;flex-direction:column;background:var(--panel);border:1px solid #40372b;border-image:var(--kh) 36/28px/3px stretch;padding:16px 17px 14px;min-width:0}.fcd .dau{display:flex;justify-content:space-between;gap:12px}.fcd h3{margin:0;font-size:16.5px;line-height:1.3;text-wrap:balance}.fcd .so{text-align:right;flex:none}.fcd .so b{display:block;font:500 25px/1 Got,serif;color:#86e0ab;white-space:nowrap}.fcd .so b.am{color:var(--bad)}.fcd .so b.ko{color:var(--dim);font-size:16px}.fcd .so small{color:var(--dim);font-size:12px}
.fnh{display:flex;gap:6px;flex-wrap:wrap;margin:9px 0 10px}.fnh i{font-style:normal;font-size:12px;line-height:1;padding:4px 7px;border:1px solid #6b5c40;color:#d9cfbd}.fnh .do{border-color:#3f7d58;color:#a5e6c0}.fnh .noi{border-color:#8a6a35;color:#ecc987}.fcd dl{display:grid;grid-template-columns:auto minmax(0,1fr);gap:4px 11px;margin:0 0 11px;font-size:13.5px}.fcd dt{color:var(--dim)}.fcd dd{margin:0}
.flo{display:flex;flex-wrap:wrap;gap:5px;margin:0 0 13px}.flo .v{width:42px;height:42px;display:grid;place-items:center;background:radial-gradient(#2b241b,#0f0d0b 74%);border:1px solid #3a3126}.flo .v .ico,.flo .v img{width:36px;height:36px;object-fit:contain;margin:0}.fnu{display:flex;gap:8px;margin-top:auto}.fnu>*{flex:1;margin:0;justify-content:center;white-space:nowrap;height:36px;padding:0 8px;display:inline-flex;align-items:center;text-decoration:none}
.fhd{margin:24px 0 11px;font:500 22px Got,serif;color:var(--gold2)}.fct table{margin:6px 0 4px}.fct td{vertical-align:middle}.fct .ico,.fct img{width:34px;height:34px;object-fit:contain}
.atk{display:grid;grid-template-columns:minmax(230px,290px) minmax(0,1fr) minmax(270px,330px);gap:14px;align-items:start}.atk .o{background:var(--panel);border:1px solid #40372b;border-image:var(--kh) 36/28px/3px stretch;padding:14px 15px;min-width:0}.atk h3{margin:0 0 9px;font:500 18px/1.2 Got,serif;color:var(--gold2)}
.ath{display:grid;gap:5px;max-height:690px;overflow:auto;margin:0 -5px;padding:0 5px}.ath button{text-align:left;border:1px solid #352d24;background:#141210;color:var(--text);font:inherit;font-size:14px;padding:8px 11px;cursor:pointer}.ath button small{display:block;color:var(--dim);font-size:12.5px;line-height:1.35}.ath button:hover{border-color:var(--gold)}.ath button[aria-pressed=true]{border-color:#c79a52;background:linear-gradient(90deg,#3b2d17,#1b1611)}
.atn{display:flex;gap:7px;flex-wrap:wrap;margin:0 0 11px;align-items:center}.atn button{height:34px;margin:0}.atc{display:flex;flex-wrap:wrap;border:1px solid #40372b;background:#110f0d;margin:0 0 11px}.atc button{flex:1 0 auto;border:0;border-right:1px solid #2c261f;background:none;color:#c9bfad;font:inherit;font-size:14px;padding:6px 10px;cursor:pointer}.atc button small{display:block;color:var(--dim);font-size:12px}.atc button[aria-selected=true]{background:linear-gradient(#3b2d17,#2a2114);color:var(--gold2);box-shadow:inset 0 -2px var(--gold)}
.ats{display:block;width:100%;height:min(690px,74vh);background:radial-gradient(circle at 50% 50%,#2a2118,#0b0908 74%);border:1px solid #40372b;touch-action:none;cursor:grab}.ats.keo{cursor:grabbing}.ats .d{fill:none;stroke:#5b4c35;stroke-width:9}.ats .d.co{stroke:#7be3a2;stroke-width:15;filter:drop-shadow(0 0 9px #2fae68)}.ats .n{cursor:pointer}.ats .n .nen{fill:#1a1511;stroke:#8d7447;stroke-width:9}.ats .n .loi{fill:#6b5a3c}.ats .n:hover .nen{stroke:#fff}.ats .n.co .nen{fill:#123a24;stroke:#86f0b0;stroke-width:13}.ats .n.co .loi{fill:#9ff5c1}.ats .n.key .nen{stroke:#f3c55f}.ats .n.moi .nen{stroke:#fff;stroke-width:18}.ats .n.g .nen{fill:#4a2413;stroke:#ff9f5e}.ats .n:focus{outline:none}.ats .n:focus-visible .nen{stroke:#fff}.ats text{font:700 62px BVP,sans-serif;fill:#ffe7ae;text-anchor:middle;dominant-baseline:central;pointer-events:none}
.atd{min-height:196px}.atd p{margin:5px 0;font-size:13.5px;color:#aab0ff}.atd .ch{display:grid;gap:5px;margin-top:9px}.atd .ch button{text-align:left;border:1px solid #40372b;background:#110f0d;color:#cfc5b2;font:inherit;font-size:13px;line-height:1.4;padding:7px 10px;cursor:pointer}.atd .ch button[aria-pressed=true]{border-color:#86f0b0;background:#10291b;color:#d3ffe3}
.atl{list-style:none;padding:0;margin:0;max-height:392px;overflow:auto;font-size:13.5px}.atl li{border-top:1px solid #29231c}.atl button{display:grid;grid-template-columns:25px minmax(0,1fr);gap:8px;width:100%;text-align:left;border:0;background:none;color:inherit;font:inherit;padding:7px 2px;cursor:pointer}.atl button:hover{background:#241e17}.atl .s{display:grid;place-items:center;width:23px;height:23px;border:1px solid #8d6c3a;color:var(--gold2);font-size:12px}.atl .xg .s{background:#1f7a48;border-color:#86f0b0;color:#fff}.atl small{display:block;color:var(--dim);line-height:1.35}
.hsg{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:10px}.hs{display:grid;grid-template-columns:62px minmax(0,1fr);gap:13px;align-items:center;background:var(--panel);border:1px solid #352d24;padding:11px 13px}.hs .ico,.hs img,.hs>svg{width:60px;height:60px;object-fit:contain;margin:0}.hs b{display:block;line-height:1.25}.hs .gia{font-weight:600;color:var(--gold2)}.hs p{margin:3px 0 0;font-size:13px;line-height:1.4;color:var(--dim)}.hs p button{border:0;background:none;color:#e0c27a;font:inherit;padding:0;text-decoration:underline;text-underline-offset:3px;cursor:pointer;text-align:left}
.sof{display:grid;grid-template-columns:minmax(290px,370px) minmax(0,1fr);gap:16px;align-items:start}.sof form{display:grid;gap:11px;background:var(--panel);border:1px solid #40372b;border-image:var(--kh) 36/28px/3px stretch;padding:17px}.sof label{display:grid;gap:4px;font-size:13px;color:var(--dim)}.sof input,.sof select,.ffl input,.ffl select{height:38px;padding:0 11px;background:#110f0d;color:var(--text);border:1px solid var(--line);border-radius:4px;font:inherit;min-width:0;width:100%}.sof .hai{display:grid;grid-template-columns:1fr 1fr;gap:11px}.dho{display:flex;align-items:center;gap:12px;border:1px solid #352d24;background:#110f0d;padding:10px 13px}.dho b{font:500 30px/1 Got,serif;color:var(--gold2);font-variant-numeric:tabular-nums;flex:1}.dho button{margin:0;height:36px}.sth{overflow-x:auto}.sth .x{border:0;background:none;color:var(--dim);font-size:18px;cursor:pointer}
.ffl{display:flex;gap:10px 14px;flex-wrap:wrap;align-items:flex-end;margin:0 0 14px}.ffl label{display:grid;gap:4px;font-size:13px;color:var(--dim)}.ffl .ck{display:flex;align-items:center;gap:7px;height:38px;color:var(--text);font-size:14px}.ffl .ck input{width:auto;height:auto}
#fa .fsb{background:var(--panel);border:1px solid #40372b;border-image:var(--kh) 36/28px/3px stretch;padding:5px 8px;overflow-x:auto}#fa .fsb table{background:none;border:0}#fa .lk{border:0;background:none;color:#e0c27a;font:inherit;font-weight:600;padding:0;text-decoration:underline;text-underline-offset:3px;cursor:pointer;text-align:left}.fsb td{padding:9px 11px;vertical-align:middle}.fsb table{width:100%}@media(max-width:1240px){.atk{grid-template-columns:minmax(0,1fr) minmax(260px,310px)}.atk>.o:first-child{grid-column:1/-1}.ath{grid-template-columns:repeat(auto-fill,minmax(210px,1fr));max-height:230px}}@media(max-width:820px){.fbg,.atk,.sof{grid-template-columns:minmax(0,1fr)}.fgr,.hsg{grid-template-columns:minmax(0,1fr)}.ats{height:62vh}}`;
document.head.append(css);

const E = () => $('#fa'), so1 = x => fmt(+(+x).toPrecision(3));
let D = null, loi = '', muc = 'cach', dang = 0, loc = { kho: 5, do: false, von: '' };
const gia = (ex, n) => ex == null ? '' : n === 'Divine Orb' ? so1(ex) + ' ex' : D?.div && ex >= D.div * .1 ? so1(ex / D.div) + ' div' : so1(ex) + ' ex';
const anh = l => anhMon(l.n, l.base);
const vaGia = () => { if (!D || !GIA || GIA.game !== 'poe2') return; D.div = GIA.div; for (const r of D.farm) for (const l of r.loot) { const x = GIA.m.get(l.n); if (x?.id && x.p != null) { l.gia = x.p; l.d1 = x.d1 == null ? null : x.d1 * 100; l.d7 = x.d7 == null ? null : x.d7 * 100; } } };
async function tai() { if (dang) return; dang = 1; try { D = await api('/api/farm?game=poe2'); loi = ''; await napGia().then(vaGia).catch(() => { }); } catch (e) { loi = e.message; } dang = 0; if (tab === 'fa') ve(); }

/* ================= CÁCH FARM ================= */
const nhan = r => `<div class="fnh"><i class="${r.do ? 'do' : 'noi'}" title="${r.do ? 'Farm of Exile đo và tính' : 'Con số do người làm video tự nói'}">${r.do ? 'Có trang đo' : r.dph == null ? 'Chưa có số' : 'Người chơi tự nói'}</i>${r.kho ? `<i>Độ khó ${r.kho}/5</i>` : ''}${r.map ? `<i>Mẫu ${fmt(r.map)} map</i>` : ''}${r.dv ? '<i class="noi">Dịch vụ, tiền từ người khác</i>' : ''}</div>`;
const tuiLoot = r => `<div class="flo">${r.loot.slice(0, 7).map(l => `<span class="v" title="${esc(l.n)}${l.gia ? ', ' + gia(l.gia, l.n) : ''}">${anh(l)}</span>`).join('')}</div>`;
function theF(r) {
  return `<article class="fcd"><div class="dau"><h3>${esc(r.name)}</h3><div class="so">${r.dph == null ? '<b class="ko">chưa rõ</b>' : `<b class="${r.dph < 0 ? 'am' : ''}">${so1(r.dph)} div</b><small>mỗi giờ</small>`}</div></div>${nhan(r)}<dl>${r.build ? `<dt>Build</dt><dd>${esc(r.build)}</dd>` : ''}${r.von ? `<dt>Vốn</dt><dd>${esc(r.von)}</dd>` : ''}</dl>${tuiLoot(r)}<div class="fnu"><button class="go" data-ct="${esc(r.id)}">Chuẩn bị gì</button>${r.huong.length ? `<button class="btn" data-hu="${esc(r.huong[0])}">Cây Atlas</button>` : ''}<button class="btn" data-so="${esc(r.id)}">Ghi sổ</button></div></article>`;
}
function veCach() {
  const a = D.farm.filter(r => (!loc.do || r.do) && (r.kho == null ? loc.kho === 5 || !r.do : r.kho <= loc.kho)), lai = a.filter(r => r.dph == null || r.dph > 0), top = lai.filter(r => r.do && r.dph && !r.dv).slice(0, 3), con = lai.filter(r => !top.includes(r)), lo = a.filter(r => r.dph != null && r.dph <= 0);
  return `<div class="ffl"><label>Build của bạn chịu được<select id="fkho">${[[5, 'Mọi độ khó'], [4, 'Tới khó 4/5'], [3, 'Tới khó 3/5'], [2, 'Tới khó 2/5']].map(([v, t]) => `<option value="${v}"${loc.kho === v ? ' selected' : ''}>${t}</option>`).join('')}</select></label><label class="ck"><input type="checkbox" id="fdo"${loc.do ? ' checked' : ''}>Chỉ cách có trang đo</label></div>
  ${top.length ? `<div class="fbg">${top.map((r, i) => `<button class="fto" data-ct="${esc(r.id)}"><span class="st">${i + 1}</span><b>${esc(r.name)}</b><span class="tien">${so1(r.dph)} div <small>mỗi giờ</small></span><p>${esc(r.build || '')}</p><p class="dim">Vốn: ${esc(r.von || 'không ghi')}</p>${tuiLoot(r)}</button>`).join('')}</div>` : ''}
  <div class="fgr">${con.map(theF).join('') || '<p class="note">Không có cách nào hợp bộ lọc.</p>'}</div>${lo.length ? `<h2 class="fhd">Đang lỗ, đừng làm</h2><div class="fgr">${lo.map(theF).join('')}</div>` : ''}
  <p class="note" style="margin-top:16px">Số liệu và mức chuẩn bị đọc từ <a href="https://poe2markethunter.com/#farm" target="_blank" rel="noopener">poe2markethunter.com</a> của DivineRapier-NK, họ gom từ Farm of Exile và video người chơi. Div mỗi giờ là của họ, build bạn chậm hơn thì ít hơn. Farm thật rồi đếm bằng Sổ profit để biết số của mình.</p>`;
}
function chiTiet(r) {
  const o = (t, v) => v ? `<dt>${t}</dt><dd>${esc(v)}</dd>` : '';
  $('#dlg').innerHTML = `<div class="top"><h2>${esc(r.name)}</h2><button id="x" class="btn">Đóng</button></div><div class="fct">${nhan(r)}<h3>Chuẩn bị</h3><dl>${o('Build', r.build)}${o('Vốn', r.von)}${o('Waystone', r.way)}${o('Tablet', r.tab)}${o('Atlas', r.cay)}</dl>
  ${r.loot.length ? `<h3>Đồ bán được</h3><div class="wrap"><table><thead><tr><th>Món</th><th>Giá</th><th>24 giờ</th><th>7 ngày</th></tr></thead><tbody>${r.loot.map(l => `<tr><td><span class="it">${anh(l)}<span>${esc(l.n)}</span></span></td><td>${gia(l.gia, l.n) || '–'}</td><td>${l.d1 == null ? '–' : pct(l.d1 / 100)}</td><td>${l.d7 == null ? '–' : pct(l.d7 / 100)}</td></tr>`).join('')}</tbody></table></div>` : ''}
  <h3>Xem cách làm</h3><div>${r.nguon.map(n => `<a href="${esc(n.u)}" target="_blank" rel="noopener">${esc(n.t || n.a || 'Nguồn')}</a>${n.a ? ` <span class="dim">${esc(n.a)}</span>` : ''}${nutYT(n.u) || '<br>'}`).join('')}</div>
  <p style="display:flex;gap:9px;flex-wrap:wrap"><a class="go" style="text-decoration:none;display:inline-flex;align-items:center" href="https://poe2markethunter.com/#farm/${encodeURIComponent(r.id)}" target="_blank" rel="noopener">Hướng dẫn từng bước ở trang nguồn</a>${r.huong.length ? `<button class="btn" data-hu="${esc(r.huong[0])}">Mở cây Atlas cho cách này</button>` : ''}</p></div>`;
  $('#dlg').oninput = null; $('#x').onclick = () => $('#dlg').close(); $('#dlg').querySelector('[data-hu]')?.addEventListener('click', e => { $('#dlg').close(); moHuong(e.target.dataset.hu); }); $('#dlg').showModal();
}

/* ================= CÂY ATLAS ================= */
const TEN = { Generic: 'Cây chính', Breach: 'Breach', Ritual: 'Ritual', Delirium: 'Delirium', Expedition: 'Expedition', Abyss: 'Abyss', Incursion: 'Incursion' };
let A = null, KE = null, GOC = {}, cay = 'Generic', lay = new Map(), xem = null, hu = null, buoc = 0, chayT = 0, vb = null, moiN = null;   // lay: node -> ô đã chọn (hoặc 0)
const LUU = 'flip_atlas';
let hA = null; const napA = () => hA ||= napA0();
async function napA0() {
  try { A = await (await fetch('/atlas.json')).json(); KE = {}; for (const [a, b] of A.day) { (KE[a] ||= []).push(b); (KE[b] ||= []).push(a); } for (const [k, n] of Object.entries(A.node)) if (n.k === 3) GOC[n.t] = k; try { for (const [k, v] of JSON.parse(localStorage[LUU] || '[]')) if (A.node[k]) lay.set(k, +v || 0); } catch { } } catch { hA = null; A = null; loi = 'Không đọc được file atlas.json.'; }
  if (tab === 'fa') ve();
}
const luuA = () => { try { localStorage[LUU] = JSON.stringify([...lay]); } catch { } };
const diem = t => [...lay.keys()].filter(k => A.node[k].t === t && A.node[k].k !== 3).length;
const trongCay = t => Object.keys(A.node).filter(k => A.node[k].t === t);
function duong(den) {                                   // đường ngắn nhất từ phần đã lấy tới node muốn lấy
  const t = A.node[den].t, tu = new Map(); let q = [GOC[t], ...[...lay.keys()].filter(k => A.node[k].t === t)]; q.forEach(k => tu.set(k, null));
  while (q.length) { const s = []; for (const k of q) { if (k === den) { const r = []; let x = k; while (x && tu.get(x) !== undefined) { r.push(x); x = tu.get(x); } return r.filter(y => y !== GOC[t]); } for (const y of KE[k] || []) if (!tu.has(y)) { tu.set(y, k); s.push(y); } } q = s; } return [];
}
function bam(k) {
  const n = A.node[k]; xem = k; moiN = null; dungChay(); if (n.k === 3) return veAt();
  if (lay.has(k)) { lay.delete(k); const con = new Set([GOC[n.t]]), q = [GOC[n.t]]; while (q.length) for (const y of KE[q.pop()] || []) if (lay.has(y) && !con.has(y)) { con.add(y); q.push(y); } for (const x of [...lay.keys()]) if (A.node[x].t === n.t && !con.has(x)) lay.delete(x); }
  else for (const x of duong(k)) if (!lay.has(x)) lay.set(x, 0);
  hu = null; luuA(); veAt();
}
const dungChay = () => { clearInterval(chayT); chayT = 0; };
const huong = () => D?.huong.find(h => h.id === hu);
const lo = () => { const h = huong(); return h ? cay === h.cay ? h.phu : cay === 'Generic' ? h.chinh : [] : []; };
const oChon = k => { const h = huong(); return h ? h.chonc[k] ?? h.chonp[k] ?? 0 : 0; };
function toi(n) { const R = lo().filter(([k]) => A.node[k]); buoc = Math.max(0, Math.min(R.length, n)); for (const k of trongCay(cay)) lay.delete(k); R.slice(0, buoc).forEach(([k]) => lay.set(k, oChon(k))); moiN = buoc ? R[buoc - 1][0] : null; xem = moiN || xem; luuA(); veAt(); }
function moHuong(id) { if (!A) { napA().then(() => A ? moHuong(id) : (muc = 'atlas', ve())); return; } hu = id; muc = 'atlas'; const h = huong(); if (h) { cay = h.cay && h.phu.length ? h.cay : 'Generic'; if (A) for (const [r] of [[h.chinh], [h.phu]]) { for (const [k] of r) if (A.node[k]) { for (const x of trongCay(A.node[k].t)) lay.delete(x); break; } r.forEach(([k]) => A.node[k] && lay.set(k, oChon(k))); } buoc = lo().length; } vb = null; xem = null; moiN = null; luuA(); draw(); scrollTo(0, 0); }
function khung() { const a = trongCay(cay).map(k => A.node[k]), x = a.map(n => n.x), y = a.map(n => n.y), p = 190, x0 = Math.min(...x) - p, y0 = Math.min(...y) - p; return [x0, y0, Math.max(...x) + p - x0, Math.max(...y) + p - y0]; }
function duongVe([a, b, r, cx, cy]) {
  const p = A.node[a], q = A.node[b], co = (lay.has(a) || p.k === 3) && (lay.has(b) || q.k === 3) ? ' co' : '';
  if (!r) return `<path class="d${co}" d="M${p.x} ${p.y}L${q.x} ${q.y}"/>`; const s = (p.x - cx) * (q.y - cy) - (p.y - cy) * (q.x - cx) > 0 ? 1 : 0; return `<path class="d${co}" d="M${p.x} ${p.y}A${r} ${r} 0 0 ${s} ${q.x} ${q.y}"/>`;
}
function nutVe(k, key) {
  const n = A.node[k], co = lay.has(k), R = [26, 48, 68, 74][n.k], c = `n${co ? ' co' : ''}${n.k === 3 ? ' g' : ''}${key.has(k) ? ' key' : ''}${moiN === k ? ' moi' : ''}`;
  const h = n.k === 2 ? `<path class="nen" d="M${n.x} ${n.y - R}l${R} ${R}l-${R} ${R}l-${R} -${R}z"/>` : `<circle class="nen" cx="${n.x}" cy="${n.y}" r="${R}"/>`;
  return `<g class="${c}" data-n="${k}" tabindex="${n.k ? 0 : -1}" role="button" aria-label="${esc(n.n)}"><title>${esc(n.n)}</title>${h}${co && n.o ? `<text x="${n.x}" y="${n.y + 3}">${lay.get(k) + 1}</text>` : n.k === 1 ? `<path class="loi" d="M${n.x} ${n.y - 23}l23 23l-23 23l-23 -23z"/>` : `<circle class="loi" cx="${n.x}" cy="${n.y}" r="${n.k === 0 ? 8 : 24}"/>`}</g>`;
}
function ctNode() {
  const n = xem && A.node[xem]; if (!n) return `<h3>${huong() ? 'Bấm Tiếp để tăng từng điểm' : 'Bấm một node để lấy'}</h3><p style="color:var(--dim)">Bấm node nào thì cây tự lấy đường ngắn nhất tới đó. Bấm lại để bỏ. Kéo để di chuyển, lăn chuột để phóng to. Node hình thoi là node lớn, có số thì phải chọn một ô bên trong.</p>`;
  return `<h3>${esc(n.n)}</h3>${n.s.map(t => `<p>${esc(t)}</p>`).join('')}${n.o ? `<div class="ch">${n.o.map((o, i) => `<button data-o="${i}" aria-pressed="${lay.has(xem) && lay.get(xem) === i}"><b>${i + 1}. ${esc(o.n)}</b><br>${o.s.map(esc).join('<br>')}</button>`).join('')}</div>` : ''}`;
}
function veAtlas() {
  if (!A) { napA(); return `<p class="note">${loi || 'Đang tải cây Atlas…'}</p>`; }
  const h = huong(), R = lo(), key = new Set(h?.key || []), lon = (R.length ? R.map(x => x[0]) : trongCay(cay).filter(k => lay.has(k))).filter(k => A.node[k]?.k > 0 && A.node[k].k < 3); vb ||= khung();
  return `<div class="atk"><div class="o"><h3>Hướng farm có sẵn</h3><div class="ath"><button data-hut="" aria-pressed="${!h}">Tự tăng<small>Cây của bạn, tool nhớ lại lần sau</small></button>${D.huong.map(x => `<button data-hut="${esc(x.id)}" aria-pressed="${hu === x.id}">${esc(x.name)}<small>${esc(x.cho || '')}${x.master.name ? '. Master ' + esc(x.master.name) : ''}</small></button>`).join('')}</div></div>
  <div class="o"><div class="atc" role="tablist">${Object.keys(TEN).map(t => `<button role="tab" data-cay="${t}" aria-selected="${cay === t}">${TEN[t]}<small>${diem(t)} điểm</small></button>`).join('')}</div>
  <div class="atn">${R.length ? `<button class="go" id="atT">Tiếp</button><button class="btn" id="atL">Lùi</button><button class="btn" id="atC">${chayT ? 'Dừng' : 'Tự chạy'}</button><button class="btn" id="atH">Lấy hết</button><span class="dim">Bước ${buoc}/${R.length}</span>` : h ? '<span class="dim">Hướng này không dùng cây này.</span>' : ''}<button class="btn" id="atX" style="margin-left:auto">Xóa cây này</button></div>
  <svg class="ats" viewBox="${vb.join(' ')}" role="group" aria-label="Cây Atlas ${TEN[cay]}">${A.day.filter(e => A.node[e[0]].t === cay).map(duongVe).join('')}${trongCay(cay).map(k => nutVe(k, key)).join('')}</svg></div>
  <div class="o"><div class="atd">${ctNode()}</div>${h?.master.picks.length ? `<h3 style="margin-top:14px">Master ${esc(h.master.name)}</h3><p style="margin:0;font-size:13.5px">${h.master.picks.map(esc).join(', ')}</p>` : ''}<h3 style="margin-top:14px">${R.length ? 'Node lớn theo thứ tự' : 'Node lớn đã lấy'}</h3><ol class="atl">${lon.map((k, i) => { const n = A.node[k], o = lay.has(k) ? lay.get(k) : oChon(k); return `<li><button class="${lay.has(k) ? 'xg' : ''}" data-xem="${k}"><span class="s">${i + 1}</span><span>${esc(n.n)}<small>${n.o ? `Ô ${o + 1}: ${esc(n.o[o]?.s.join('. ') || '')}` : esc(n.s.join('. '))}</small></span></button></li>`; }).join('') || '<li><p class="note">Chưa lấy node nào.</p></li>'}</ol></div></div>
  <p class="note" style="margin-top:14px">Vị trí, tên và công dụng node lấy từ dữ liệu game (RePoE). Thứ tự tăng của từng hướng đọc từ poe2markethunter.com${D.ngay ? ', cập nhật ' + D.ngay.split('-').reverse().join('/') : ''}.${h ? ' Nguồn của hướng này: ' + h.nguon.slice(0, 4).map(n => `<a href="${esc(n.u)}" target="_blank" rel="noopener">${esc(n.a || n.t || 'nguồn')}</a>`).join(', ') + '.' : ''}</p>`;
}
function veAt() { const y = scrollY, a = E().querySelector('.ath')?.scrollTop, b = E().querySelector('.atl')?.scrollTop; ve(); if (a) E().querySelector('.ath').scrollTop = a; if (b) E().querySelector('.atl').scrollTop = b; scrollTo(0, y); }
function ganKeo() {
  const s = E().querySelector('.ats'); if (!s) return; let k = null, di = 0; const ti = () => { const r = s.getBoundingClientRect(); return Math.max(vb[2] / r.width, vb[3] / r.height); };
  s.onpointerdown = e => { k = [e.clientX, e.clientY, vb[0], vb[1]]; di = 0; };
  s.onpointermove = e => { if (!k) return; const t = ti(), dx = e.clientX - k[0], dy = e.clientY - k[1]; if (Math.abs(dx) + Math.abs(dy) > 5 && !di) { di = 1; s.classList.add('keo'); s.setPointerCapture(e.pointerId); } if (di) { vb = [k[2] - dx * t, k[3] - dy * t, vb[2], vb[3]]; s.setAttribute('viewBox', vb.join(' ')); } };
  s.onpointerup = s.onpointercancel = () => { k = null; s.classList.remove('keo'); };
  s.onclick = e => { if (di) { di = 0; return; } const n = e.target.closest('.n'); if (n) bam(n.dataset.n); };
  s.onkeydown = e => { const n = e.target.closest('.n'); if (n && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); bam(n.dataset.n); } };
  s.addEventListener('wheel', e => { e.preventDefault(); const f = e.deltaY > 0 ? 1.15 : .87, g = khung(), w = vb[2] * f; if (w > g[2] * 1.25 || w < g[2] * .2) return; const r = s.getBoundingClientRect(), px = (e.clientX - r.left) / r.width, py = (e.clientY - r.top) / r.height; vb = [vb[0] + vb[2] * (1 - f) * px, vb[1] + vb[3] * (1 - f) * py, w, vb[3] * f]; s.setAttribute('viewBox', vb.join(' ')); }, { passive: false });
}

/* ================= HÀNG ĐÁNG SĂN ================= */
let sq = '', sx = 'gia';
function veHang() {
  const m = new Map(); for (const r of D.farm) for (const l of r.loot) if (l.gia) { const x = m.get(l.n) || m.set(l.n, { ...l, f: [] }).get(l.n); if (!x.f.includes(r)) x.f.push(r); }
  const q = sq.toLowerCase(), tang = l => l.d7 ?? l.d1 ?? -999, a = [...m.values()].filter(l => !q || l.n.toLowerCase().includes(q) || l.f.some(r => r.name.toLowerCase().includes(q))).sort((x, y) => sx === 'tang' ? tang(y) - tang(x) : y.gia - x.gia);
  return `<div class="ffl"><label>Tìm món hoặc cách farm<input id="hsq" value="${esc(sq)}" placeholder="vd: omen, abyss"></label><label>Xếp theo<select id="hsx"><option value="gia"${sx === 'gia' ? ' selected' : ''}>Đắt trước</option><option value="tang"${sx === 'tang' ? ' selected' : ''}>Đang tăng giá trước</option></select></label></div><div class="hsg" id="hsl">${a.map(l => `<div class="hs">${anh(l)}<div><b>${esc(l.n)}</b><span class="gia">${gia(l.gia, l.n)}</span> ${l.d7 != null ? pct(l.d7 / 100) + ' <small class="dim">7 ngày</small>' : l.d1 != null ? pct(l.d1 / 100) + ' <small class="dim">24 giờ</small>' : ''}<p>Farm bằng: ${l.f.slice(0, 3).map(r => `<button data-ct="${esc(r.id)}">${esc(r.name)}</button>`).join(', ')}${l.f.length > 3 ? ` và ${l.f.length - 3} cách nữa` : ''}</p></div></div>`).join('') || '<p class="note">Không có món nào khớp.</p>'}</div><p class="note" style="margin-top:14px">Giá currency khớp theo giờ trên sàn. Giá unique là giá đang treo, bản rẻ nhất, chưa chắc bán được đúng giá đó.</p>`;
}

/* ================= UNIQUE FARM ================= */
let uq = '', ux = 'gia', um = '';
const giaU = u => u.gia, tb = n => { let t = 0, chua = 0, chac = 0; for (const l of n.roi) { if (l.pt == null || l.gia == null) { chua++; continue; } const v = l.pt / 100 * l.gia; t += v; if (l.pt >= 50) chac += v; } return { t, chua, chac }; }, veVe = n => n.ve.reduce((s, e) => s == null || e.gia == null ? null : s + e.gia * e.q, 0);
const chuTl = u => u.tl || 'chưa ai công bố tỉ lệ';
function dongSan() {
  const q = uq.toLowerCase(), a = D.san.mon.filter(u => (!um || u.noi.includes(um)) && (!q || (u.n + ' ' + (u.base || '') + ' ' + u.noi.map(i => D.san.noi.find(n => n.id === i)?.name || '').join(' ')).toLowerCase().includes(q))).sort((x, y) => ux === 'tang' ? (y.d7 ?? -999) - (x.d7 ?? -999) : (y.gia ?? -1) - (x.gia ?? -1));
  return a.map(u => `<div class="hs">${anhMon(u.n, u.base)}<div><b>${esc(u.n)}</b><span class="gia">${u.gia == null ? 'chưa có giá' : gia(u.gia)}</span> ${u.d7 != null ? pct(u.d7 / 100) + ' <small class="dim">7 ngày</small>' : ''}<p>${esc(u.base || '')}${u.tin ? `, ${fmt(u.tin)} tin treo` : ''}</p><p>Farm ở: ${u.noi.map(i => D.san.noi.find(n => n.id === i)).filter(Boolean).map(n => `<button data-noi="${esc(n.id)}">${esc(n.name)}</button>`).join(', ') || 'rơi khắp nơi, không có chỗ riêng'}</p><p>${esc(chuTl(u))}.${u.ok ? '' : ' <span class="down">Chỗ rơi chưa xác nhận.</span>'}</p></div></div>`).join('') || '<p class="note">Không có unique nào khớp.</p>';
}
function veSan() {
  if (!D.san?.noi.length) return '<p class="warn">Chưa đọc được dữ liệu nơi rơi unique. Thử lại sau ít phút.</p>';
  const N = D.san.noi.map(n => { const b = tb(n), v = veVe(n); return { n, ...b, v, du: v == null || !b.t ? null : b.t - v }; }).filter(x => x.n.roi.length).sort((x, y) => (y.du ?? -9e9) - (x.du ?? -9e9));
  return `<h2 class="fhd" style="margin-top:0">Đánh con nào thì đáng tiền vé</h2><div class="sth fsb"><table><thead><tr><th>Đánh ở đâu</th><th>Vé mỗi lần</th><th>Đồ rơi trung bình</th><th>Dư sau vé</th><th>Món đáng tiền nhất</th></tr></thead><tbody>${N.map(({ n, t, v, du, chac }) => { const m = n.roi.filter(l => l.gia != null).sort((a, b) => b.gia - a.gia)[0]; return `<tr><td><button class="lk" data-noi="${esc(n.id)}">${esc(n.name)}</button></td><td>${!n.ve.length ? '<span class="dim">không cần vé</span>' : v == null ? '–' : `<span class="it">${n.ve[0] ? anhMon(n.ve[0].n) : ''}<span>${gia(v)}</span></span>`}</td><td>${t ? gia(t) : '<span class="dim">chưa có tỉ lệ</span>'}${t && chac < t * .3 ? '<small class="dim"> đa phần nằm ở món hiếm</small>' : ''}</td><td>${du == null ? '–' : `<b class="${du > 0 ? 'up' : 'down'}">${du < 0 ? '-' : '+'}${gia(Math.abs(du))}</b>`}</td><td>${m ? `<span class="it">${anhMon(m.n, m.base)}<span>${esc(m.n)} <span class="dim">${gia(m.gia)}${m.pt != null ? ', ' + so1(m.pt) + '%' : ''}</span></span></span>` : '–'}</td></tr>`; }).join('')}</tbody></table></div>
  <p class="note">Trung bình lấy tỉ lệ rơi do cộng đồng ước tính nhân giá giờ này, chưa cộng omen, xương và đồ thường. Món hiếm kéo số trung bình lên, nên đa số lần đánh sẽ được ít hơn.</p>
  <h2 class="fhd">Unique nào, săn ở đâu</h2><div class="ffl"><label>Tìm unique, base hoặc boss<input id="uq" value="${esc(uq)}" placeholder="vd: mageblood, kulemak"></label><label>Chỗ rơi<select id="um"><option value="">Mọi chỗ</option>${D.san.noi.map(n => `<option value="${esc(n.id)}"${um === n.id ? ' selected' : ''}>${esc(n.name)}</option>`).join('')}</select></label><label>Xếp theo<select id="ux"><option value="gia">Đắt trước</option><option value="tang"${ux === 'tang' ? ' selected' : ''}>Tăng giá 7 ngày trước</option></select></label></div><div class="hsg" id="usl">${dongSan()}</div>
  <p class="note" style="margin-top:14px">Chỗ rơi và tỉ lệ đọc từ poe2markethunter.com, họ gom từ PoE2DB, Conquest Capped và người chơi. GGG không công bố tỉ lệ rơi. Giá là giá treo rẻ trên poe.ninja.</p>`;
}
function xemNoi(id) {
  const n = D.san.noi.find(x => x.id === id); if (!n) return; const v = veVe(n), b = tb(n), mon = D.san.mon.filter(u => u.noi.includes(id));
  $('#dlg').oninput = null; $('#dlg').innerHTML = `<div class="top"><h2>${esc(n.name)}</h2><button id="x" class="btn">Đóng</button></div><div class="fct">${n.o ? `<p>${esc(n.o)}</p>` : ''}<h3>Vé vào</h3>${n.ve.length ? `<p>${n.ve.map(e => `<span class="it">${anhMon(e.n)}<span>${fmt(e.q)} ${esc(e.n)} <span class="dim">${e.gia == null ? 'chưa có giá' : gia(e.gia * e.q)}</span></span></span>`).join('<br>')}</p>` : '<p>Không cần vé.</p>'}
  ${n.roi.length ? `<h3>Đồ rơi</h3><div class="wrap"><table><thead><tr><th>Món</th><th>Tỉ lệ</th><th>Giá</th></tr></thead><tbody>${[...n.roi].sort((x, y) => (y.gia ?? -1) - (x.gia ?? -1)).map(l => `<tr><td><span class="it">${anhMon(l.n, l.base)}<span>${esc(l.n)}<br><small class="dim">${esc(l.base || '')}</small></span></span></td><td>${l.chac ? 'chắc chắn' : l.pt == null ? 'chưa rõ' : so1(l.pt) + '%'}</td><td>${l.gia == null ? '–' : gia(l.gia)}</td></tr>`).join('')}</tbody></table></div><p class="note">Trung bình ${gia(b.t)} mỗi lần${v == null ? '' : `, vé ${gia(v)}`}.${b.chua ? ` Còn ${b.chua} món chưa tính vì thiếu tỉ lệ hoặc giá.` : ''}</p>` : mon.length ? `<h3>Unique rơi ở đây</h3><p>${mon.map(u => `<span class="it">${anhMon(u.n, u.base)}<span>${esc(u.n)} <span class="dim">${u.gia == null ? '' : gia(u.gia)}</span></span></span>`).join('<br>')}</p>` : ''}
  ${n.nguon.length ? `<h3>Đọc cách đánh</h3><p>${n.nguon.map(x => `<a href="${esc(x.u)}" target="_blank" rel="noopener">${esc(x.t || x.u)}</a>`).join('<br>')}</p>` : ''}</div>`;
  $('#x').onclick = () => $('#dlg').close(); if (!$('#dlg').open) $('#dlg').showModal();
}
/* ================= CHUNG ================= */
function ve() {
  gan(); if (f.game.value !== 'poe2') { E().innerHTML = '<p class="note">Mục này chỉ có cho PoE 2. Bấm PoE 2 ở góc trên bên trái để xem.</p>'; return; }
  if (!D) { E().innerHTML = loi ? `<p class="warn">${esc(loi)}</p><button class="btn" id="ftl">Thử lại</button>` : '<p class="note">Đang đọc dữ liệu farm…</p>'; if (!loi) tai(); return; }
  E().innerHTML = `<div class="seg fsg" role="group" aria-label="Mục farm">${[['cach', 'Cách farm'], ['atlas', 'Cây Atlas'], ['san', 'Unique farm'], ['hang', 'Hàng đáng săn']].map(([k, t]) => `<button data-m="${k}" aria-pressed="${muc === k}">${t}</button>`).join('')}</div>${(D.warnings || []).map(w => `<p class="warn">${esc(w)}</p>`).join('')}${{ cach: veCach, atlas: veAtlas, hang: veHang, san: veSan }[muc]()}`;
  document.body.classList.toggle('ban', muc === 'atlas'); if (muc === 'atlas') ganKeo();
}
function gan() {
  const e0 = E(); if (e0.dataset.g) return; e0.dataset.g = 1;
  e0.addEventListener('click', e => {
    const t = e.target.closest('button'); if (!t) return; const d = t.dataset;
    if (d.m) { muc = d.m; dungChay(); return ve(); } if (d.ct) return chiTiet(D.farm.find(r => r.id === d.ct)); if (d.hu) { return moHuong(d.hu); }
    if (d.so) return toiMuc('sf', () => { if (!window.SoUI) return 0; SoUI.chon(d.so); return 1; }); if (d.noi) return xemNoi(d.noi);
    if (d.hut != null) { dungChay(); if (d.hut) return moHuong(d.hut); hu = null; return veAt(); }
    if (d.cay) { dungChay(); cay = d.cay; vb = null; xem = moiN = null; buoc = lo().filter(([k]) => lay.has(k)).length; return veAt(); }
    if (d.xem) { xem = moiN = d.xem; return veAt(); }
    if (d.o != null) { for (const x of duong(xem)) if (!lay.has(x)) lay.set(x, 0); lay.set(xem, +d.o); luuA(); return veAt(); }
    ({ ftl: () => { loi = ''; ve(); }, atT: () => { dungChay(); toi(buoc >= lo().length ? 1 : buoc + 1); }, atL: () => { dungChay(); toi(buoc - 1); }, atH: () => { dungChay(); toi(1e9); }, atX: () => { dungChay(); for (const k of trongCay(cay)) lay.delete(k); buoc = 0; moiN = xem = null; luuA(); veAt(); },
      atC: () => { if (chayT) { dungChay(); return veAt(); } if (buoc >= lo().length) buoc = 0; chayT = setInterval(() => { if (tab !== 'fa' || muc !== 'atlas' || buoc >= lo().length) { dungChay(); if (tab === 'fa') veAt(); return; } toi(buoc + 1); }, 420); toi(buoc + 1); },
    })[t.id]?.();
  });
  e0.addEventListener('change', e => { const i = e.target.id; if (i === 'fkho') { loc.kho = +e.target.value; ve(); } if (i === 'fdo') { loc.do = e.target.checked; ve(); } if (i === 'hsx') { sx = e.target.value; ve(); } if (i === 'um') { um = e.target.value; $('#usl').innerHTML = dongSan(); } if (i === 'ux') { ux = e.target.value; $('#usl').innerHTML = dongSan(); } });
  e0.addEventListener('input', e => { if (e.target.id === 'uq') { uq = e.target.value; $('#usl').innerHTML = dongSan(); } if (e.target.id === 'hsq') { sq = e.target.value; const c = e.target.selectionStart; ve(); $('#hsq').focus(); $('#hsq').setSelectionRange(c, c); } });
}
const sanSang = fn => { if (!D) return 0; fn(); return 1; };
window.FarmUI = { ve, xem: id => sanSang(() => { muc = 'cach'; ve(); chiTiet(D.farm.find(r => r.id === id)); }), san: n => sanSang(() => { muc = 'san'; uq = n; um = ''; ve(); }) };
})();
