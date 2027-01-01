/* Tự nghĩ đường craft từ base Normal: ghép thử nhiều chuỗi bước, chạy trên máy craft, giữ chuỗi tốn ít tiền nhất cho một lần trúng */
(G => {
'use strict';
const M = typeof module !== 'undefined' && module.exports ? require('./maycraft.js') : G.MC;
const BAC = ['', 'Greater ', 'Perfect '], XUONG = { weapon: 'Jawbone', armour: 'Rib', jewellery: 'Collarbone', jewel: 'Cranium' }, LICHO = { Ulaman: 'Omen of the Sovereign', Amanamu: 'Omen of the Liege', Kurgal: 'Omen of the Blackblooded' };
const moOm = (a, m) => a.filter(Boolean).map(x => 'Omen of ' + x).concat(m || []);

function chuanBi(b, il, muon, need, gia, baseEx) {
  const it0 = M.moi(b, il), k = M.kho(b), W = muon.map(w => ({ line: w.id || w.line, re: w.re, level: w.level || 0, label: w.label || (w.id || w.line || '').replace(/\n/g, ' / ').replace(/^\+?#%? (to |increased )?(?=\S)/, ''), k: w.k }));
  for (const w of W) { const co = a => a.find(x => x.m.l <= il && M.khop({ m: x.m, v: M.lan(x.m) }, w)); const t = co(k.th), d = co(k.ds); w.th = !!t; w.ds = !!d; w.k = (t || d)?.m.k ?? w.k; w.li = d ? d.m.n.replace(/^of |'s$/g, '') : ''; w.es = []; w.pf = []; }
  for (const v of M.V.values()) if (v.e) for (const t of v.e.to) { if (!M.hop(it0, t)) continue; const m = M.modEs(t); for (const w of W) if (M.khop({ m, v: M.lan(m) }, w) || M.khop({ m, v: M.lan(m) }, { ...w, level: 0 }) && m.l >= w.level) { (['lesser', 'normal', 'greater'].includes(v.e.h) ? w.es : w.pf).push(v.n); if (w.k == null) w.k = m.k; } }
  return { it0, b, il, W, need, gia, baseEx, bone: XUONG[M.nhom(b.c)], loi: W.filter(w => !w.th && !w.ds && !w.es.length && !w.pf.length) };
}
/* một đường craft = một bộ lựa chọn */
function ngauGen(C) { const c = a => a[Math.floor(Math.random() * a.length)], F = truong(C), g = {}; for (const k in F) g[k] = c(F[k]); return g; }
function truong(C) {
  const { W } = C, es = [], pf = [], nT = W.filter(w => w.th).length; W.forEach((w, i) => { w.es.forEach(n => es.push(i + '|' + n)); w.pf.forEach(n => pf.push(i + '|' + n)); });
  return { s: ['ma', 'ma', ...(C.b.c !== 'Jewel' ? ['al'] : []), ...(es.length ? ['es', 'es'] : [])], k1: nT > 1 ? [0, 1, 2] : [0, 1], g1: [0, 1, 2], g2: [0, 1, 2], g3: [0, 1, 2], gr: [0, 1], so: [0, 1], gate: [0, 1], es: es.length ? es : [''], bone: C.bone ? W.some(w => w.ds && !w.th) ? [1, 2] : [0, 0, 1, 2] : [0], pf: pf.length ? ['', ...pf] : [''], cuoi: [0, 0, 1, 2, 3] };
}
function dungBuoc(C, g) {
  const { W, need } = C, n = W.length, P = W.filter(w => w.k === 0), S = W.filter(w => w.k === 1), dk1 = w => ({ line: w.line, re: w.re, level: w.level, label: w.label }), thieu = a => a.length ? { any: a.map(w => ({ not: dk1(w) })) } : null, B = [];
  const chuaDu = { not: { want: need } }, tP = thieu(P), tS = thieu(S), chiP = tP && { all: [tP, ...S.map(dk1), { open: 'prefix' }], label: S.length ? 'đủ suffix, còn thiếu prefix' : 'chỗ prefix trống' }, chiS = tS && { all: [tS, ...P.map(dk1), { open: 'suffix' }], label: P.length ? 'đủ prefix, còn thiếu suffix' : 'chỗ suffix trống' };
  const theoBen = (dungF, ten) => g.so ? [{ if: chiP || { want: 99 }, steps: [dungF('Sinistral ' + ten)], else: [{ if: chiS || { want: 99 }, steps: [dungF('Dextral ' + ten)], else: [dungF('')] }] }].map(gon) : [dungF('')];
  const gon = s => { if (s.if.want === 99) return s.else[0].if ? gon(s.else[0]) : s.else[0]; const e = s.else[0]; if (e.if?.want === 99) s.else = e.else; else if (e.if) s.else = [gon(e)]; if (!P.length || !S.length) { if (s.if.all?.length === 2 && s.if.all[0].any) s.if = { ...s.if }; } return s; };
  const esW = g.s === 'es' && g.es ? W[+g.es.split('|')[0]] : null, khac = W.filter(w => w !== esW && w.th), T = BAC[g.g1] + 'Orb of Transmutation', A = BAC[g.g1] + 'Orb of Augmentation';
  if (g.s === 'al') { const k = Math.min(g.k1 + 1, khac.length, need); B.push({ repeat: 250, until: k ? { want: k } : { free: 1 }, steps: [{ use: 'Fresh base' }, { use: 'Orb of Alchemy' }] }); if (k) B.push({ need: { want: k } }); }
  else {
    const k = Math.min(g.k1, khac.length); let un = null; if (k === 1) un = khac.length > 1 ? { any: khac.map(dk1), label: khac.map(w => w.label).join(' hoặc ') } : dk1(khac[0]); else if (k === 2) { const a = []; khac.forEach((x, i) => khac.slice(i + 1).forEach(y => { if (!(x.k === y.k)) a.push({ all: [dk1(x), dk1(y)] }); })); un = a.length ? { any: a, label: 'một prefix và một suffix cần' } : null; if (!un) return null; }
    if (un) { B.push({ repeat: 400, until: un, steps: [{ use: 'Fresh base' }, { use: T }, { if: { not: un }, steps: [{ use: A }] }] }, { need: un }); if (k === 1) B.push({ if: { all: [{ any: [{ open: 'prefix' }, { open: 'suffix' }] }], label: 'món mới có một mod' }, steps: [{ use: A, opt: true }] }); } else B.push({ use: T }, { use: A });
    if (esW) B.push({ use: g.es.split('|')[1] }, { need: dk1(esW) });
    else { B.push(...theoBen(o => ({ use: BAC[g.g2] + 'Regal Orb', omens: moOm([o]) }), 'Coronation')); if (g.gate && need > 1) B.push({ need: { want: Math.min(need, k + 1) } }); }
  }
  if (g.bone) { const li = W.find(w => w.ds && !w.th), x = o => ({ use: (g.bone > 1 && C.bone !== 'Cranium' ? 'Ancient ' : 'Preserved ') + C.bone, omens: moOm([o]).concat(li && LICHO[li.li] && ['Jawbone', 'Collarbone'].includes(C.bone) ? [LICHO[li.li]] : []) });
    B.push(...(li ? [x(li.k ? 'Dextral Necromancy' : 'Sinistral Necromancy')] : theoBen(x, 'Necromancy')), { use: 'Well of Souls', omens: g.g3 === 2 ? ['Omen of Abyssal Echoes'] : [] }); if (li && need === n) B.push({ need: dk1(li) }); }
  const ex = { if: { all: [chuaDu, { free: 1 }], label: 'còn chỗ trống và chưa đủ mod cần' }, steps: theoBen(o => ({ use: BAC[g.g3] + 'Exalted Orb', omens: moOm([g.gr ? 'Greater Exaltation' : '', o]) }), 'Exaltation') };
  const nEx = g.gr ? 2 : 4; B.push({ repeat: nEx, until: { any: [{ want: need }, { not: { free: 1 } }], label: 'đủ mod cần hoặc hết chỗ trống' }, steps: ex.steps });
  if (g.pf) { const [i, ten] = g.pf.split('|'); B.push({ if: { all: [{ not: dk1(W[+i]) }], label: 'chưa có ' + W[+i].label }, steps: [{ use: ten }] }); }
  if (g.cuoi === 1 || g.cuoi === 2) B.push({ repeat: 6, until: { want: need }, steps: [{ use: BAC[g.g3] + 'Chaos Orb', omens: g.cuoi === 2 ? ['Omen of Whittling'] : [] }] });
  if (g.cuoi === 3) B.push({ repeat: 4, until: { want: need }, steps: [{ use: 'Orb of Annulment' }, ...theoBen(o => ({ use: BAC[g.g3] + 'Exalted Orb', omens: moOm([o]) }), 'Exaltation')] });
  return B;
}
const khoaG = g => JSON.stringify([g.s, g.k1, g.g1, g.s === 'ma' ? g.g2 : 0, g.g3, g.gr, g.so, g.s === 'ma' ? g.gate : 0, g.s === 'es' ? g.es : '', g.bone, g.pf, g.cuoi]);
function mayChay(C, g) {
  const steps = dungBuoc(C, g); if (!steps) return null; const dau = M.moi(C.b, C.il), S = { dau, trang: dau, steps, want: C.W.map(w => ({ line: w.line, re: w.re, level: w.level })), need: C.need, dem: {}, rune: {} };
  return { g, S, steps, n: 0, ok: 0, diem: 0, them(ms, max) { const t = performance.now(); while (this.n < max && performance.now() - t < ms) { const r = M.chay(S); this.n++; if (r.ok) { this.ok++; this.diem++; } else this.diem += .125 ** Math.max(1, C.need - r.n) * .8; } return this; },
    get moi() { let c = steps[0].repeat ? 0 : C.baseEx; for (const [k, v] of Object.entries(S.dem)) { const x = k === 'base' ? C.baseEx : C.gia(k); if (x == null) return null; c += x * v / this.n; } return c; }, get diemTien() { const c = this.moi; return c == null || !this.diem ? 1e18 : (c + .01) / (this.diem / this.n); }, get tien() { const c = this.moi; return c == null || !this.ok ? null : c / (this.ok / this.n); } };
}
/* tìm: bốc ngẫu nhiên, rồi sửa dần từng lựa chọn của những đường tốt nhất. Gọi buoc() nhiều lần tới khi xong */
function tim(C, giay = 9) {
  const F = truong(C), het = performance.now() + giay * 1000, da = new Map(), bat = performance.now(); let N = 0, cuoi = null, top = [], bat2 = 0;
  const thu = g => { const k = khoaG(g); if (da.has(k)) return; const x = mayChay(C, g); da.set(k, x); if (x) { x.them(14, 60); N++; } };
  const xep = () => [...da.values()].filter(Boolean).sort((a, b) => a.diemTien - b.diemTien);
  let chot = null;
  return { get so() { return N; }, get phan() { return Math.min(1, (performance.now() - bat) / (giay * 1250)); }, buoc(ms = 30) { const t = performance.now(); while (performance.now() - t < ms) {
    if (performance.now() < het - giay * 380) { if (N < 90 || Math.random() < .25) thu(ngauGen(C)); else { if (!top.length || Math.random() < .08) { top = xep().slice(0, 14); top.forEach(x => x.them(12, 400)); } const x = top[Math.floor(Math.random() ** 1.6 * top.length)]; if (!x) { thu(ngauGen(C)); continue; } const g = { ...x.g }, ks = Object.keys(F), k = ks[Math.floor(Math.random() * ks.length)]; g[k] = F[k][Math.floor(Math.random() * F[k].length)]; thu(g); } }
    else { if (!cuoi) cuoi = xep().slice(0, 40); const con = cuoi.filter(x => x.n < 6000); if (!con.length || performance.now() > het) { if (!chot) { chot = this.kq(); for (const x of chot) { x.n = x.ok = x.diem = 0; x.S.dem = {}; } bat2 = performance.now(); } const it = chot.filter(x => x.n < 4000); if (!it.length || performance.now() - bat2 > giay * 250) return true; it.sort((a, b) => a.n - b.n)[0].them(25, 4000); continue; } const i = Math.floor(Math.random() ** 1.5 * con.length); con.sort((a, b) => a.diemTien - b.diemTien)[i].them(25, 6000); } } return false; },
  kq() { if (chot) return chot.filter(x => x.ok && x.moi != null).sort((x, y) => x.tien - y.tien); const r = [], thay = new Set(), a = (cuoi || xep().slice(0, 40)).filter(x => x.ok >= 3 && x.moi != null).sort((x, y) => x.tien - y.tien); for (const x of a) { const kieu = [x.g.s, x.g.s === 'es' ? x.g.es : '', !!x.g.bone, x.g.pf, x.g.cuoi && 1].join(); if (thay.has(kieu)) continue; thay.add(kieu); r.push(x); if (r.length >= 6) break; } return r; } };
}
const TENB = { ma: 'Orb of Transmutation tới khi trúng, rồi Regal', al: 'Orb of Alchemy', es: 'Essence' };
const ten = x => { const g = x.g, a = [g.s === 'es' ? g.es.split('|')[1] : g.s === 'al' ? 'Orb of Alchemy' : BAC[g.g1] + 'Orb of Transmutation']; if (g.bone) a.push('Abyssal Bone'); a.push((g.gr ? 'Greater Exaltation' : BAC[g.g3] + 'Exalted Orb')); if (g.pf) a.push(g.pf.split('|')[1]); if (g.cuoi) a.push(['', 'Chaos Orb', 'Omen of Whittling', 'Annulment'][g.cuoi]); return a.join(' + '); };
const parts = x => Object.entries(x.S.dem).filter(([k]) => k !== 'base').map(([k, v]) => [k, v / x.n]).filter(([, v]) => v >= .01).sort((a, b) => b[1] - a[1]);
const API = { chuanBi, tim, ten, parts, dungBuoc, truong, mayChay, TENB }; if (typeof module !== 'undefined' && module.exports) module.exports = API; else G.KE = API;
})(typeof window !== 'undefined' ? window : globalThis);
