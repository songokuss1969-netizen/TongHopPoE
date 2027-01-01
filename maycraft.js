/* Máy craft PoE 2: chỉ tính toán, không vẽ gì. Dữ liệu ở craft.json.
   Chỗ nào GGG không công bố thì dùng số ước và ghi rõ trong UOC. */
(function (G) {
'use strict';
const UOC = { ruongMoiVien: 2, lichNang: 500 };           // % quality mỗi catalyst; trọng số một dòng riêng của Abyss
const NUM = /\((-?[\d.]+)-(-?[\d.]+)\)|(-?\d+(?:\.\d+)?)/g;
const mau = t => t.replace(/\((-?[\d.]+)-(-?[\d.]+)\)|-?\d+(?:\.\d+)?/g, '#').replace(/\+#/g, '+#');
let D = null; const POOL = new Map(), BN = new Map();

function nap(d) {
  D = d; POOL.clear(); BN.clear(); for (const b of d.base) BN.set(b.n, b);
  for (const k of ['mods', 'ds', 'cor', 'bf']) for (const m of d[k]) { m.f = mau(m.t); m.d = k; }
  for (const e of d.es) for (const t of e.to) t.f = mau(t.x);
  return d;
}
// loại lỗ mà rune nhận cho từng loại đồ
const LORUNE = { 'Body Armour': ['body armour', 'armour'], Helmet: ['helmet', 'armour'], Gloves: ['gloves', 'armour'], Boots: ['boots', 'armour'], TowerShield: ['tower shield', 'shield', 'armour'], Targe: ['targe', 'shield', 'armour'], CrestShield: ['crest shield', 'shield', 'armour'], Buckler: ['buckler', 'shield', 'armour'], Focus: ['focus', 'armour'], Wand: ['wand', 'caster'], Staff: ['staff', 'caster'], Sceptre: ['sceptre', 'caster'], Warstaff: ['quarterstaff', 'weapon'], TrapTool: ['trap', 'weapon'], 'One Hand Sword': ['one hand sword', 'sword', 'weapon'], 'Two Hand Sword': ['two hand sword', 'sword', 'weapon'] };
const loRune = c => LORUNE[c] || (['Jewel', 'Ring', 'Amulet', 'Belt', 'Quiver'].includes(c) ? [] : [c.toLowerCase(), 'weapon']);
const chuRune = (b, n) => { const r = D.rune?.[n]; if (!r) return []; for (const k of loRune(b.c)) if (r.s[k]) return r.s[k]; return []; };
const WEAPON = new Set(['One Hand Sword', 'Two Hand Sword', 'One Hand Axe', 'Two Hand Axe', 'One Hand Mace', 'Two Hand Mace', 'Spear', 'Claw', 'Dagger', 'Warstaff', 'Flail', 'Wand', 'Staff', 'Bow', 'Crossbow', 'Sceptre', 'TrapTool', 'Talisman']);
const CASTER = new Set(['Wand', 'Staff', 'Sceptre']), JEWELRY = new Set(['Ring', 'Amulet']);
const nhom = c => c === 'Jewel' ? 'jewel' : WEAPON.has(c) || c === 'Quiver' ? 'weapon' : JEWELRY.has(c) || c === 'Belt' ? 'jewellery' : 'armour';
const okTag = (b, m) => { for (const [t, v] of m.s) if (b.t.includes(t)) return v > 0; return false; };

// Mọi dòng một base có thể ra, tính sẵn một lần
function kho(b) {
  let k = POOL.get(b.n);
  if (k) return k;
  const pg = D.trang[b.p] || {}, uoc = D.uoc.includes(b.p);
  const get = (list, w) => list.filter(m => okTag(b, m)).map(m => ({ m, w: w ? (pg[m.i] ?? m.w) : UOC.lichNang, u: uoc || !!m.u && pg[m.i] == null }));
  k = { th: get(D.mods, 1), ds: get(D.ds), cor: get(D.cor), bf: get(D.bf) };
  // bậc: T1 là dòng cấp cao nhất trong cùng một loại trên chính base này
  const by = {};
  for (const x of k.th) (by[x.m.k + x.m.f] = by[x.m.k + x.m.f] || []).push(x);
  for (const a of Object.values(by)) { a.sort((x, y) => y.m.l - x.m.l); a.forEach((x, i) => { x.b = i + 1; x.nb = a.length; }); }
  k.id = new Map(k.th.map(x => [x.m.i, x]));
  POOL.set(b.n, k);
  return k;
}

let rnd = Math.random;
const R = n => Math.floor(rnd() * n), one = a => a[R(a.length)];
function lan(m) {                                      // quay số cho một dòng
  const v = []; m.t.replace(/\((-?[\d.]+)-(-?[\d.]+)\)/g, (_, a, b) => {
    const dp = Math.max((a.split('.')[1] || '').length, (b.split('.')[1] || '').length), k = 10 ** dp, x = Math.round(+a * k), y = Math.round(+b * k);
    v.push((Math.min(x, y) + R(Math.abs(y - x) + 1)) / k); return ''; });
  return v;
}
const chu = (m, v, he = 1) => { let i = 0; return m.t.replace(/\((-?[\d.]+)-(-?[\d.]+)\)/g, () => { const x = v[i++]; return he === 1 ? x : +(x * he).toFixed(x % 1 ? 2 : 0); }); };
const dong = (m, o) => Object.assign({ m, v: lan(m) }, o);

const moi = (b, il, o) => Object.assign({ b, il, r: 0, mods: [], q: 0, qt: '', cor: false, enc: [], so: 0, ru: [] }, o);
const chep = it => ({ ...it, mods: it.mods.map(x => ({ ...x })), enc: it.enc.slice(), ru: it.ru.slice() });
const ben = x => x.m ? x.m.k : x.k;
function hanMuc(it) {
  const h = it.b.c === 'Jewel' ? 2 : 3, L = it.r === 2 ? [h, h] : it.r === 1 ? [1, 1] : [0, 0];
  if (it.r === 2) for (const t of [...it.b.m, ...it.mods.filter(x => x.m && (x.m._al ??= / allowed/.test(x.m.t))).map(x => chu(x.m, x.v))]) for (const m of t.matchAll(/([+-]\d) (Prefix|Suffix) Modifiers? allowed/g)) L[m[2] === 'Prefix' ? 0 : 1] += +m[1];
  return L;
}
const trong = it => { const L = hanMuc(it); for (const x of it.mods) L[ben(x)]--; return [Math.max(0, L[0]), Math.max(0, L[1])]; };
const craftMax = it => 1 + (it.ru.includes("Astrid's Creativity") ? 1 : 0);

const SAN = new WeakMap(); function locSan(src, il, min) {  // danh sách đã bỏ mod quá cao hoặc quá thấp, tách sẵn prefix và suffix
  let c = SAN.get(src); if (!c) SAN.set(src, c = new Map()); const k = il * 1000 + min; let r = c.get(k); if (!r) c.set(k, r = [0, 1].map(b => src.filter(x => x.m.k === b && x.m.l <= il && x.m.l >= min))); return r;
}
function loc(it, o = {}) {                              // các dòng đang có thể ra
  const g = new Set(); for (const x of it.mods) if (x.m && x !== o.bo) for (const y of x.m.g) g.add(y);
  const t = o.side == null ? trong(it) : [o.side === 0 ? 1 : 0, o.side === 1 ? 1 : 0];
  if (o.chi != null) t[1 - o.chi] = 0;
  const src = locSan(o.src || kho(it.b).th, it.il, o.min || 0), out = [], gs = [...g];
  for (let k = 0; k < 2; k++) if (t[k]) for (const x of src[k]) {
    const mg = x.m.g; let tr = false; for (let i = 0; i < mg.length && !tr; i++) for (let j = 0; j < gs.length; j++) if (gs[j] === mg[i]) { tr = true; break; } if (tr) continue;
    if (o.tag && !x.m.c.some(y => o.tag.has(y))) continue;
    out.push(o.he && x.m.c.includes(o.he[0]) ? { ...x, w: x.w * o.he[1] } : x);
  }
  return out;
}
function boc(a) { let s = 0; for (const x of a) s += x.w; if (!s) return null; let r = rnd() * s; for (const x of a) if ((r -= x.w) < 0) return x.m; return a[a.length - 1].m; }
function them(it, o, ex) { const m = boc(loc(it, o)); if (!m) return null; const x = dong(m, ex); it.mods.push(x); return x; }

const LICH = { 'Omen of the Sovereign': 'Ulaman', 'Omen of the Liege': 'Amanamu', 'Omen of the Blackblooded': 'Kurgal' };
const heTheoQ = q => q <= 20 ? 1 + 4 * q / 20 : 5 + 2.5 * Math.min(1, (q - 20) / 20);      // wiki: 20% gấp 5, 40% gấp 7,5
const tuDo = (it, side) => it.mods.filter(x => !x.fr && (side == null || ben(x) === side));
const bo = (it, x) => { it.mods.splice(it.mods.indexOf(x), 1); return x; };

/* ---- bảng viên: n tên, nh nhóm, can(it,O) trả lý do không dùng được, go(it,O,o) làm trên bản sao ---- */
const V = new Map(), OM = new Map();
const add = (n, nh, can, go, x) => V.set(n, Object.assign({ n, nh, can, go }, x));
const cap3 = (goc, muc, can, go) => ['', 'Greater ', 'Perfect '].forEach((p, i) => add(p + goc, 'tien', it => (muc[i] && it.il < muc[i] ? `Cần item level từ ${muc[i]}.` : '') || can(it), (it, O, o) => go(it, O, o, muc[i]), { bac: i + 1, min: muc[i], goc }));
const cam = it => it.cor ? 'Món đã corrupted.' : '';
const canRare = it => cam(it) || (it.r !== 2 ? 'Cần đồ rare.' : '');
const chiBen = (O, k) => O.has(`Omen of Sinistral ${k}`) ? 0 : O.has(`Omen of Dextral ${k}`) ? 1 : null;
const tagOf = it => new Set(it.mods.flatMap(x => x.m ? x.m.c : []));

cap3('Orb of Transmutation', [0, 44, 70], it => cam(it) || (it.r ? 'Chỉ dùng cho đồ Normal.' : ''), (it, O, o, min) => { it.r = 1; return them(it, { min }) ? '' : 'Không còn dòng nào ra được.'; });
cap3('Orb of Augmentation', [0, 44, 70], it => cam(it) || (it.r !== 1 ? 'Cần đồ magic.' : it.mods.length > 1 ? 'Đồ magic đã đủ hai dòng.' : ''), (it, O, o, min) => them(it, { min }) ? '' : 'Không còn dòng nào ra được.');
add('Orb of Alchemy', 'tien', it => cam(it) || (it.r === 2 ? 'Chỉ dùng cho đồ Normal hoặc magic.' : ''), (it, O) => {
  it.r = 2; it.mods = it.mods.filter(x => x.fr); const c = chiBen(O, 'Alchemy');
  while (c != null && trong(it)[c] && it.mods.length < 4) if (!them(it, { chi: c })) break;
  while (it.mods.length < 4) if (!them(it, {})) break; });
cap3('Regal Orb', [0, 35, 50], it => cam(it) || (it.r !== 1 ? 'Cần đồ magic.' : ''), (it, O, o, min) => {
  it.r = 2; return them(it, { min, chi: chiBen(O, 'Coronation'), tag: O.has('Omen of Homogenising Coronation') ? tagOf(it) : null }) ? '' : 'Không còn dòng nào ra được.'; });
cap3('Exalted Orb', [0, 35, 50], it => canRare(it) || (trong(it)[0] + trong(it)[1] ? '' : 'Đồ đã đầy dòng.'), (it, O, o, min) => {
  const c = chiBen(O, 'Exaltation'); let he = null;
  if (c != null && !trong(it)[c]) return c ? 'Suffix đã đầy.' : 'Prefix đã đầy.';
  if (O.has('Omen of Catalysing Exaltation')) { if (!it.q || !it.qt) return 'Cần có quality từ Catalyst trước.'; he = [it.qt, heTheoQ(it.q)]; it.q = 0; it.qt = ''; }
  const tag = O.has('Omen of Homogenising Exaltation') ? tagOf(it) : null;
  if (!them(it, { min, chi: c, tag, he })) return 'Không còn dòng nào ra được.';
  if (O.has('Omen of Greater Exaltation')) them(it, { min, chi: c, tag, he }); });
cap3('Chaos Orb', [0, 35, 50], it => canRare(it) || (tuDo(it).length ? '' : 'Không có dòng nào bỏ được.'), (it, O, o, min) => {
  let a = tuDo(it, chiBen(O, 'Erasure')); if (!a.length) return 'Không có dòng nào bên đó để bỏ.';
  if (O.has('Omen of Whittling')) { const lv = x => x.m ? x.m.l : 0, t = Math.min(...a.map(lv)); a = a.filter(x => lv(x) === t); }
  bo(it, one(a)); return them(it, { min }) ? '' : 'Không còn dòng nào ra được.'; });
add('Orb of Annulment', 'tien', it => cam(it) || (tuDo(it).length ? '' : 'Không có dòng nào bỏ được.'), (it, O) => {
  const n = O.has('Omen of Greater Annulment') ? 2 : 1, c = chiBen(O, 'Annulment');
  for (let i = 0; i < n; i++) { let a = tuDo(it, c); if (O.has('Omen of Light')) a = a.filter(x => x.ds); if (!a.length) { if (!i) return 'Không có dòng phù hợp để bỏ.'; break; } bo(it, one(a)); } });
add('Divine Orb', 'tien', it => cam(it) || (it.mods.some(x => x.m && !x.fr && x.v.length) ? '' : 'Không có số nào để quay lại.'), it => { for (const x of it.mods) if (x.m && !x.fr) x.v = lan(x.m); });
add('Fracturing Orb', 'tien', it => canRare(it) || (it.mods.some(x => x.fr) ? 'Món đã có dòng fractured.' : it.mods.filter(x => x.m && !x.ds).length < 4 ? 'Cần ít nhất 4 dòng fracture được (dòng desecrated không tính).' : ''), it => { one(it.mods.filter(x => x.m && !x.ds)).fr = 1; });
const oMax = b => b.c === 'Body Armour' || /^Two Hand|Warstaff|^Bow|Crossbow|^Staff|Talisman/.test(b.c) ? 2 : ['jewel', 'jewellery'].includes(nhom(b.c)) || b.c === 'Quiver' ? 0 : 1;
add("Artificer's Orb", 'tien', it => cam(it) || (!oMax(it.b) ? 'Loại đồ này không có lỗ.' : it.so >= oMax(it.b) ? 'Đã đủ lỗ.' : ''), it => { it.so++; });
add('Vaal Orb', 'tien', cam, (it, O, o) => {
  const k = O.has('Omen of Corruption') ? 1 + R(3) : R(4); it.cor = true; o.vaal = k;
  if (k === 1) { const n = 1 + R(3); for (let i = 0; i < n; i++) { const a = tuDo(it).filter(x => x.m); if (!a.length) break; const x = bo(it, one(a)); if (!them(it, { side: ben(x) })) it.mods.push(x); } }
  if (k === 2) { const m = boc(kho(it.b).cor.filter(x => x.m.l <= it.il)); if (m) it.enc.push(dong(m)); }
  if (k === 3) { if (CASTER.has(it.b.c)) it.q = Math.max(0, Math.min(23, it.q + R(21) - 10)); else if (oMax(it.b)) it.so++; } });

/* quality */
const qMax = it => { let q = 20; for (const t of [...it.b.m, ...it.mods.filter(x => x.m).map(x => chu(x.m, x.v))]) { const m = /([+-]\d+)% to Maximum Quality/i.exec(t); if (m) q += +m[1]; } return Math.min(50, q); };
const dungQ = (n, ok, dv) => add(n, 'q', it => cam(it) || (!ok(it.b.c) ? 'Không hợp loại đồ này.' : it.q >= qMax(it) ? 'Quality đã tối đa.' : ''), it => { it.q = Math.min(qMax(it), it.q + dv); });
dungQ("Blacksmith's Whetstone", c => WEAPON.has(c) && !CASTER.has(c), 5); dungQ("Armourer's Scrap", c => nhom(c) === 'armour', 5); dungQ("Arcanist's Etcher", c => CASTER.has(c), 5);

/* xương + giếng */
const XUONG = { weapon: 'Jawbone', armour: 'Rib', jewellery: 'Collarbone', jewel: 'Cranium' };
for (const [nh, x] of Object.entries(XUONG)) for (const [p, min, tran] of [['Gnawed', 0, 64], ['Preserved', 0, 0], ['Ancient', 40, 0]]) {
  if (nh === 'jewel' && p !== 'Preserved') continue;
  add(`${p} ${x}`, 'ds', it => canRare(it) || (nhom(it.b.c) !== nh ? 'Không hợp loại đồ này.' : tran && it.il > tran ? `Chỉ dùng cho item level tới ${tran}.` : it.mods.some(y => y.ds) ? 'Món đã có dòng desecrated.' : ''), (it, O) => {
    const c = chiBen(O, 'Necromancy'); let side, t = trong(it);
    const an = it.mods.find(y => y.m && /Abyssal Lord/i.test(y.m.t));
    if (an) { side = ben(an); bo(it, an); }
    else if (c != null) { side = c; if (!t[c]) { const a = tuDo(it, c); if (!a.length) return 'Bên đó toàn dòng fractured.'; bo(it, one(a)); } }
    else if (t[0] + t[1]) side = t[0] && t[1] ? R(2) : t[0] ? 0 : 1;
    else { const a = tuDo(it); if (!a.length) return 'Không có dòng nào bỏ được.'; side = ben(bo(it, one(a))); }
    let li = ''; for (const n in LICH) if (O.has(n)) li = LICH[n];
    it.mods.push({ un: 1, ds: 1, k: side, min, li: nh === 'jewel' || nh === 'armour' ? '' : li }); }, { bac: { Gnawed: 1, Preserved: 2, Ancient: 3 }[p], min, xuong: 1 });
}
function baDong(it) {                                    // 3 lựa chọn ở Well of Souls
  const u = it.mods.find(x => x.un), k = kho(it.b), o = { side: u.k, min: u.min, bo: u };
  const rieng = loc(it, { ...o, src: k.ds }).filter(x => !u.li || x.m.n.includes(u.li)), thuong = loc(it, o);
  const out = [], bn = a => a.filter(x => !out.some(m => m.f === x.m.f));
  const m0 = boc(rieng); if (m0) out.push(m0);
  while (out.length < 3) { const m = boc(bn([...thuong, ...rieng])); if (!m) break; out.push(m); }
  return out.sort(() => rnd() - .5);
}
add('Well of Souls', 'ban', it => it.mods.some(x => x.un) ? '' : 'Chưa có dòng desecrated nào đang ẩn.', (it, O, o) => {
  let a = o.ba || baDong(it); if (!a.length) return 'Không có dòng nào ra được.';
  let m = o.chon ? o.chon(a, it) : a[0];
  if (!m && O.has('Omen of Abyssal Echoes')) { a = baDong(it); m = o.chon(a, it, 1); }
  m = m || a[0]; const i = it.mods.findIndex(x => x.un); it.mods[i] = dong(m, { ds: 1 }); }, { mienphi: 1 });

/* essence, alloy, liquid */
const hop = (it, t) => t.c.includes(it.b.c) && (!t.b.length || t.b.includes(it.b.n));
// essence cho con số không trùng tier nào thì coi như tier cao nhất mà con số thấp nhất của nó với tới
const soDau = t => { const r = /\((-?[\d.]+)-(-?[\d.]+)\)|(\d+(?:\.\d+)?)/.exec(t); return r ? Math.min(...[r[1], r[2], r[3]].filter(x => x != null).map(Number)) : null; };
function bacEs(t, a) { if (!a) return 1; const v = soDau(t.x); if (v == null) return 1; let l = 1; for (const m of D.mods) if (m.f === t.f && m.y === a.y && m.k === a.k && soDau(m.t) <= v && m.l > l) l = m.l; return l; }
function modEs(t) { if (t.mo) return t.mo; const a = D.mods.find(m => m.t === t.x) || D.mods.find(m => m.y === t.y && m.f === t.f); return t.mo = { i: 'es:' + t.x, n: a ? a.n : 'của Essence', k: t.k < 0 ? 0 : t.k, l: a && a.t === t.x ? a.l : bacEs(t, a), y: t.y, g: a ? a.g : [t.y || t.x], t: t.x, f: t.f, c: a ? a.c : [], s: [], d: 'es' }; }
const trungNhom = (x, m) => x.m && x.m.g.some(g => m.g.includes(g));
const chan = (it, t, thay) => { const a = it.mods.filter(x => trungNhom(x, modEs(t))); return a.length > 1 || a.some(x => !thay || x.fr); };
add("Hinekora's Lock", 'tien', it => cam(it) || (it.lock ? 'Món đang được Lock.' : ''), it => { it.lock = 1 + Math.floor(Math.random() * 2 ** 31); });
function napEs() {
  for (const [n, r] of Object.entries(D.rune || {})) add(n, 'ru', it => !chuRune(it.b, n).length ? 'Không hợp loại đồ này.' : it.ru.length >= it.so ? (it.so ? 'Đã hết lỗ trống.' : "Chưa có lỗ, dùng Artificer's Orb trước.") : r.l && it.ru.filter(x => x === n).length >= r.l ? `Mỗi món chỉ gắn ${r.l} viên này.` : it.cor && r.z === 'Rune' ? 'Món đã corrupted.' : '', it => { it.ru.push(n); }, { rune: r });
  for (const e of D.es) {
    const thay = !['lesser', 'normal', 'greater'].includes(e.h), z = e.z === 'alloy' ? 'al' : e.z === 'emotion' ? 'al' : 'es';
    const chonT = it => { const a = e.to.filter(t => hop(it, t)); return a; };
    add(e.n, z, it => cam(it) || (!chonT(it).length ? 'Không hợp loại đồ này.' : thay ? it.r !== 2 ? 'Cần đồ rare.' : '' : it.r !== 1 ? 'Cần đồ magic.' : '') || (it.mods.filter(x => x.cr).length >= craftMax(it) ? 'Món đã có dòng từ essence, alloy hoặc liquid.' : '')
      || (chonT(it).every(t => chan(it, t, thay)) ? 'Món đã có dòng cùng nhóm.' : ''), (it, O) => {
      const t = one(chonT(it).filter(t => !chan(it, t, thay))), m = modEs(t);
      if (thay) {
        const c = chiBen(O, 'Crystallisation'), full = !trong(it)[m.k]; let a = tuDo(it, c);
        const tr = a.filter(x => trungNhom(x, m)); if (tr.length) a = tr; else if (full) a = a.filter(x => ben(x) === m.k);
        if (!a.length && (full || it.mods.some(x => trungNhom(x, m)))) return 'Không có dòng nào bỏ được để lấy chỗ.';
        if (a.length) bo(it, one(a));
      } else it.r = 2;
      it.mods.push(dong(m, { cr: 1, fr: /Fractured/.test(e.e) ? 1 : 0 })); }, { bac: { lesser: 1, normal: 2, greater: 3, perfect: 4, corrupted: 5 }[e.h], e, xem: it => chonT(it).map(t => t.x) });
  }
  for (const c of D.cat) add(c.n, 'q', it => cam(it) || (c.r ? it.b.c !== 'Jewel' : !JEWELRY.has(it.b.c) ? 'Chỉ dùng cho nhẫn và dây chuyền.' : '') && 'Không hợp loại đồ này.' || (it.qt === c.g && it.q >= qMax(it) ? 'Quality đã tối đa.' : ''), it => { if (it.qt !== c.g) { it.q = 0; it.qt = c.g; } it.q = Math.min(qMax(it), it.q + UOC.ruongMoiVien); }, { cat: c.g });
}

/* Forgemark, Bloodmark, bàn Reforge */
const FM = { weapon: ['Crimson Iron', 'Sanguine Iron', 'Sovereign Iron'], armour: ['Scarlet Hide', 'Incurable Hide', 'Undying Hide'], jewellery: ['Vermilion Gold', 'Auric Gold', 'Eternal Gold'] };
const nhomFM = c => c === 'Belt' ? 'armour' : nhom(c);
for (const [nh, a] of Object.entries(FM)) a.forEach((n, i) => add(n, 'fm', it => canRare(it) || (nhomFM(it.b.c) !== nh ? 'Không hợp loại đồ này.' : !i && it.il > 64 ? 'Chỉ dùng cho item level tới 64.' : [0, 35, 50][i] > it.il ? `Cần item level từ ${[0, 35, 50][i]}.` : tuDo(it).some(x => !x.fm) ? '' : 'Không có dòng nào đặt Forgemark được.'), (it, O, o) => {
  const x = o.dich != null ? it.mods[o.dich] : null; if (!x || x.fr || x.fm) return 'Chọn một dòng chưa bị khóa.'; it.mods[o.dich] = { fm: 1, k: ben(x), min: [0, 35, 50][i] }; }, { bac: i + 1, dich: 1 }));
for (const [n, ok] of [['Bloodvial of Komaki', c => WEAPON.has(c)], ['Bloodvial of Eldra', c => nhom(c) === 'armour'], ['Bloodvial of Rithva', c => JEWELRY.has(c)], ['Bloodvial of Sevira', c => c === 'Amulet' || c === 'Belt']])
  add(n, 'fm', it => canRare(it) || (!ok(it.b.c) ? 'Không hợp loại đồ này.' : it.mods.some(x => x.bl) ? 'Món đã có Bloodmark.' : tuDo(it, 1).some(x => !x.fm) ? '' : 'Cần một suffix chưa khóa để thay.'), (it, O, o) => {
    const x = o.dich != null ? it.mods[o.dich] : null; if (!x || x.fr || x.fm || ben(x) !== 1) return 'Chọn một suffix chưa bị khóa.'; it.mods[o.dich] = { fm: 2, bl: 1, k: 1, min: 0 }; }, { dich: 1, ben: 1 });
const banRe = (it) => { for (let i = 0; i < it.mods.length; i++) { const x = it.mods[i]; if (!x.fm) continue; const m = boc(loc(it, { side: x.k, min: x.min, bo: x, src: x.fm === 2 ? kho(it.b).bf : null })); if (m) it.mods[i] = dong(m, { fr: 1, bl: x.bl }); } };
add('Reforging Bench', 'ban', it => it.mods.some(x => x.fm) ? '' : 'Chưa có Forgemark hay Bloodmark nào.', banRe, { mienphi: 1 });

/* ---- omen: dùng kèm viên nào ---- */
const omen = (ns, rx) => ns.forEach(n => OM.set(n, { n, rx }));
omen(['Omen of Greater Exaltation', 'Omen of Sinistral Exaltation', 'Omen of Dextral Exaltation', 'Omen of Homogenising Exaltation', 'Omen of Catalysing Exaltation'], /Exalted Orb$/);
omen(['Omen of Sinistral Coronation', 'Omen of Dextral Coronation', 'Omen of Homogenising Coronation'], /Regal Orb$/);
omen(['Omen of Whittling', 'Omen of Sinistral Erasure', 'Omen of Dextral Erasure'], /Chaos Orb$/);
omen(['Omen of Sinistral Annulment', 'Omen of Dextral Annulment', 'Omen of Greater Annulment', 'Omen of Light'], /Annulment$/);
omen(['Omen of Sinistral Alchemy', 'Omen of Dextral Alchemy'], /Alchemy$/);
omen(['Omen of Sinistral Necromancy', 'Omen of Dextral Necromancy', ...Object.keys(LICH)], /(Jawbone|Rib|Collarbone|Cranium)$/);
omen(['Omen of Abyssal Echoes'], /Well of Souls$/);
omen(['Omen of Sinistral Crystallisation', 'Omen of Dextral Crystallisation'], /^Perfect Essence|Alloy$|^Essence of (Hysteria|Delirium|Horror|Insanity|the Abyss|the Breach|the Sanguar)$|^Bloodbound|Liquid/);
omen(['Omen of Corruption'], /Vaal Orb$/);

const TEN2 = { "Forgemaster's Bench": 'Reforging Bench' };
function dung(it, ten, om = [], o = {}) {
  ten = TEN2[ten] || ten; const v = V.get(ten); if (!v) return { loi: 'Bàn craft chưa làm được viên này.', la: 1 };
  const l = v.can(it, om); if (l) return { loi: l };
  const O = new Set(om.filter(n => OM.get(n)?.rx.test(ten))), k = chep(it), khoa = it.lock && ten !== "Hinekora's Lock";
  if (khoa) { let h = it.lock; for (const c of ten + [...O].sort().join()) h = Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0; rnd = () => { h = h + 0x6D2B79F5 | 0; let t = Math.imul(h ^ h >>> 15, 1 | h); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  let loi; try { loi = v.go(k, O, o); } finally { if (khoa) rnd = Math.random; }
  if (khoa) delete k.lock;
  return loi ? { loi } : { it: k, omen: [...O], v, o };
}

/* ---- so dòng, điều kiện ---- */
const thoat = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), RXS = new Map();
function rxDong(l) { let r = RXS.get(l); if (!r) RXS.set(l, r = new RegExp('^' + thoat(l).replace(/#/g, '-?[\\d.]+') + '$', 'i')); return r; }
function rxRe(l) { let r = RXS.get('re ' + l); if (!r) { try { r = new RegExp(l, 'i'); } catch { r = /$^/; } RXS.set('re ' + l, r); } return r; }
function khop(x, w) {
  if (!x.m) return false; const m = x.m;
  if (w.level && m.l < w.level && !(m.d === 'es' && m.l === 1)) return false;
  if (w.fr && !x.fr) return false;
  if (w.id) return m.k === w.k && m.f === w.id;
  if (w.line && w.re && !rxDong(w.line).test(chu(m, x.v))) return rxRe(w.re).test(m.f);
  if (w.line) return /\d/.test(w.line) ? rxDong(w.line).test(chu(m, x.v)) : m.f.toLowerCase() === w.line.toLowerCase();
  return !!w.re && rxRe(w.re).test(m.f);
}
function trung(it, want) {                               // mỗi dòng muốn ăn một dòng khác nhau
  const dg = new Array(it.mods.length).fill(-1), vis = [];
  const thu = i => { for (let j = 0; j < it.mods.length; j++) if (!vis[j] && khop(it.mods[j], want[i])) { vis[j] = 1; if (dg[j] < 0 || thu(dg[j])) { dg[j] = i; return true; } } return false; };
  let n = 0; want.forEach((_, i) => { vis.length = 0; if (thu(i)) n++; });
  return { n, dg };
}
function dps(it, fin) {
  const p = it.b.v.physical; if (!p) return 0; let inc = 0, a = 0, as = 0;
  for (const x of it.mods) if (x.m) for (const t of chu(x.m, x.v).split('\n')) { let r;
    if (r = /^([\d.]+)% increased Physical Damage$/.exec(t)) inc += +r[1]; else if (r = /^Adds ([\d.]+) to ([\d.]+) Physical Damage$/.exec(t)) a += (+r[1] + +r[2]) / 2; else if (r = /^([\d.]+)% increased Attack Speed$/.exec(t)) as += +r[1]; }
  for (const n of it.ru) for (const t of chuRune(it.b, n)) { const r = /^([\d.]+)% increased (Physical Damage|Attack Speed)$/.exec(t); if (r) r[2][0] === 'P' ? inc += +r[1] : as += +r[1]; }
  const q = Math.max(it.q, fin?.quality || 0); for (const n of fin?.runes || []) if (n === 'Greater Iron Rune') inc += 18;
  return ((p[0] + p[1]) / 2 + a) * (1 + inc / 100) * (1 + q / 100) * it.b.v.attacksPerSecond * (1 + as / 100);
}
function dk(it, c, S) {
  if (!c) return true;
  if (c.not) return !dk(it, c.not, S);
  if (c.all) return c.all.every(x => dk(it, x, S));
  if (c.any) return c.any.some(x => dk(it, x, S));
  if (c.open) return trong(it)[c.open === 'prefix' ? 0 : 1] > 0;
  if (c.free) { const t = trong(it); return t[0] + t[1] >= c.free; }
  if (c.ds) return it.mods.some(x => x.ds);
  if (c.mark) return it.mods.some(x => x.fm);
  if (c.rune) return it.ru.includes(c.rune);
  if (c.want != null) return trung(it, S.want).n >= c.want;
  if (c.prop) { if (c.prop.key !== 'pdps') { S.la = 'điều kiện ' + c.prop.key; return true; } return dps(it, c.prop.finish) >= c.prop.min; }
  if (c.line || c.re) return it.mods.filter(x => khop(x, c)).length >= (c.count || 1);
  S.la = 'điều kiện lạ'; return true;
}
const rac = (it, S, side) => { const g = trung(it, S.want).dg, a = it.mods.map((x, i) => i).filter(i => g[i] < 0 && !it.mods[i].fr && !it.mods[i].fm && !it.mods[i].un && (side == null || ben(it.mods[i]) === side)); return a.length ? a[0] : null; };
function dich(it, on, S, side) {
  if (on === 'desecrated') { const i = it.mods.findIndex(x => x.ds); return i < 0 ? null : i; }
  if (on && typeof on === 'object') { const i = it.mods.findIndex(x => khop(x, on)); return i < 0 ? null : i; }
  return rac(it, S, side);
}

/* ---- chạy một chuỗi bước ---- */
class Dung extends Error { }
function chay(S) {                                       // S: base, il, start, steps, want, need, must, dem
  let it = chep(S.dau), n = 0;
  const tru = (t, k = 1) => { S.dem[t] = (S.dem[t] || 0) + k; };
  const lam = s => {
    if (++n > 6000) throw new Dung();
    if (s.steps && s.if) return (dk(it, s.if, S) ? s.steps : s.else || []).forEach(lam);
    if (s.repeat) { for (let i = 0; i < s.repeat && !dk(it, s.until, S); i++) s.steps.forEach(lam); return; }
    if (s.need) { if (dk(it, s.need, S)) return; for (let i = 0; s.redo && i < (s.max || 1); i++) { s.redo.forEach(lam); if (dk(it, s.need, S)) return; } throw new Dung(); }
    if (!s.use) return;
    if (s.unless && dk(it, s.unless, S)) return;
    if (s.use === 'Fresh base') { it = chep(S.trang || S.dau); if (S.nk) S.nk.push({ u: s.use, om: [], it }); tru('base'); return; }
    if (S.rune[s.use]) { if (it.ru.length < it.so) { it.ru.push(s.use); tru(s.use); } return; }
    for (let k = 0; k < (s.times || 1); k++) {
      const v = V.get(TEN2[s.use] || s.use); if (!v) { if (!s.opt) S.la = s.use; return; }
      const o = { chon: (a, x, cuoi) => {
        const thu = m => { const y = chep(x), i = y.mods.findIndex(z => z.un); y.mods[i] = dong(m, { ds: 1 }); return y; };
        if (s.pick) { const m = a.find(z => khop({ m: z, v: lan(z) }, s.pick)); if (m) return m; }
        const goc = trung(x, S.want).n, d = a.map(m => trung(thu(m), S.want).n), t = Math.max(...d);
        if (!cuoi && t <= goc) return null; return a[d.indexOf(t)]; } };
      if (v.dich) { o.dich = dich(it, s.on, S, v.ben); if (o.dich == null) return; }
      const r = dung(it, s.use, s.omens || [], o);
      if (r.loi) return;
      it = r.it; if (S.nk) S.nk.push({ u: s.use, om: r.omen, it, dich: o.dich }); if (!v.mienphi) tru(s.use); r.omen.forEach(x => tru(x));
    }
  };
  let ok = true; try { S.steps.forEach(lam); } catch (e) { if (!(e instanceof Dung)) throw e; ok = false; }
  const g = trung(it, S.want), must = S.want.every((w, i) => !w.must || g.dg.includes(i));
  return { it, ok: ok && g.n >= S.need && must, n: g.n };
}
function monDau(sim) {                                   // món lúc mới mua của một công thức
  const b = BN.get(sim.base); if (!b) return null; const it = moi(b, sim.item_level || 82), k = kho(b);
  for (const s of sim.start || []) { if (s.off) continue;
    const a = [...k.th, ...k.ds].filter(x => khop({ m: x.m, v: x.m.t.includes('(') ? lan(x.m) : [], fr: 1 }, { ...s, level: 0 })).sort((x, y) => x.m.l - y.m.l);
    let m = (a.find(x => x.m.l >= (s.level || 1)) || a[a.length - 1])?.m;
    if (!m) { const e = D.es.flatMap(e => e.to).find(t => hop(it, t) && khop({ m: modEs(t), v: lan(modEs(t)), fr: 1 }, { ...s, level: 0 })); m = e && modEs(e); }
    if (!m) return null; it.mods.push(dong(m, { fr: s.fr ? 1 : 0 })); }
  const p = it.mods.filter(x => ben(x) === 0).length, s = it.mods.length - p;
  it.r = { normal: 0, magic: 1, rare: 2 }[sim.rarity] ?? (!it.mods.length ? 0 : p < 2 && s < 2 ? 1 : 2);
  return it;
}
function chuanBi(sim) {
  const dau = monDau(sim); if (!dau) return { la: 'món bắt đầu' };
  const S = { dau, trang: moi(dau.b, dau.il), steps: sim.steps || [], want: sim.want || [], need: sim.need || (sim.want || []).length, dem: {}, rune: { "Astrid's Creativity": 1, 'Greater Iron Rune': 1 } };
  const di = a => { for (const s of a || []) { if (s.use && s.use !== 'Fresh base' && !S.rune[s.use] && !V.has(TEN2[s.use] || s.use) && !s.opt) S.la = s.use; di(s.steps); di(s.else); di(s.redo); } }; di(S.steps);
  if (!S.steps.length || !S.want.length) S.la = 'thiếu bước';
  return S;
}
const API = { chuRune, modEs, hop, nap: d => { nap(d); napEs(); }, V, OM, FM, BN, UOC, nhom, kho, loc, moi, chep, trong, hanMuc, qMax, ben, chu, dung, baDong, trung, khop, dps, chay, chuanBi, dong, lan, mau, oMax, WEAPON, CASTER, JEWELRY, get D() { return D; }, seed: f => { rnd = f || Math.random; } };
if (typeof module !== 'undefined' && module.exports) module.exports = API; else G.MC = API;
})(typeof window !== 'undefined' ? window : globalThis);
