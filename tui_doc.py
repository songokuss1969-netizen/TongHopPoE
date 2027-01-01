"""Đọc túi đồ từ ảnh: nhận ra món 1 ô và số lượng. Thuần Python, không cần cài gì. Ảnh vào là RGB, mỗi ô 52x52 px, 12 cột x 5 hàng."""
import json, math, os, re, struct, zlib

O, COT, HANG = 52, 12, 5
HERE = os.path.dirname(os.path.abspath(__file__))
NEN = (4, 4, 30)


def khoi(px, w, x0, y0, n):
    """Trung bình màu n x n khối của một ô: danh sách n*n*3 số."""
    b, ra, chia = O // n, [], (O // n) ** 2
    for by in range(n):
        t = [[0] * n, [0] * n, [0] * n]
        for y in range(by * b, by * b + b):
            i = ((y0 + y) * w + x0) * 3
            h = px[i:i + O * 3]
            for c in (0, 1, 2):
                k, tc = h[c::3], t[c]
                for bx in range(n):
                    tc[bx] += sum(k[bx * b:bx * b + b])
        for bx in range(n):
            ra += (t[0][bx] / chia, t[1][bx] / chia, t[2][bx] / chia)
    return ra


def giong(k, m, w):
    """Độ giống -1..1 giữa ô và mẫu, có trọng số, không phụ thuộc sáng tối."""
    sw = sx = sy = sxx = syy = sxy = 0.0
    for i, t in w:
        x, y = k[i], m[i]
        x1, y1, x2, y2 = k[i + 1], m[i + 1], k[i + 2], m[i + 2]
        sw += 3 * t
        sx += t * (x + x1 + x2)
        sy += t * (y + y1 + y2)
        sxx += t * (x * x + x1 * x1 + x2 * x2)
        syy += t * (y * y + y1 * y1 + y2 * y2)
        sxy += t * (x * y + x1 * y1 + x2 * y2)
    vx, vy = sxx - sx * sx / sw, syy - sy * sy / sw
    return (sxy - sx * sy / sw) / math.sqrt(vx * vy) if vx > 1 and vy > 1 else 0.0


def trong_so(a, n):
    """Bỏ góc trên trái (chỗ in số lượng) và góc dưới phải (chỗ in bậc)."""
    ra = []
    for i in range(n * n):
        x, y = i % n / n, i // n / n
        if (y < .34 and x < .56) or (y > .68 and x > .56) or x < .05 or y < .05 or x > .94 or y > .94:
            continue
        ra.append((i * 3, .15 + .85 * a[i] / 255))
    return ra


class Mau:
    def __init__(self, tep=None):
        with open(tep or os.path.join(HERE, "tui_mau.bin"), "rb") as f:
            b = f.read()
        n = struct.unpack("<I", b[4:8])[0]
        d = json.loads(b[8:8 + n].decode("utf-8"))
        px, self.ds, k = zlib.decompress(b[8 + n:]), [], 26 * 26 * 4
        self.so = {c: [(len(m[0]), net(m)) for m in v] for c, v in d["so"].items()}
        for j, ten in enumerate(d["ten"]):
            v = px[j * k:j * k + k]
            to = [0] * (26 * 26 * 3)
            for c in (0, 1, 2):
                to[c::3] = v[c::4]
            a = v[3::4]
            nho, an = [], []
            for y in range(0, 26, 2):
                for x in range(0, 26, 2):
                    q = (y * 26 + x, y * 26 + x + 1, y * 26 + x + 26, y * 26 + x + 27)
                    nho += [sum(to[i * 3 + c] for i in q) / 4 for c in (0, 1, 2)]
                    an.append(sum(a[i] for i in q) / 4)
            self.ds.append((ten, nho, trong_so(an, 13), to, trong_so(a, 26)))
        self.nho = {}

    def mon(self, px, w, x, y):
        """(tên hoặc None, độ giống, cách hạng nhì). None khi ô trống hoặc không chắc."""
        k = khoi(px, w, x, y, 13)
        if trong(k):
            return "", 0, 0
        s = sorted(((giong(k, m[1], m[2]), j) for j, m in enumerate(self.ds)), reverse=True)[:8]
        if s[0][0] < .6:
            return None, s[0][0], 0
        k2 = khoi(px, w, x, y, 26)
        t = sorted(((giong(k2, self.ds[j][3], self.ds[j][4]), j) for _, j in s), reverse=True)
        return self.ds[t[0][1]][0], t[0][0], t[0][0] - t[1][0]


def trong(k):
    """Ô không có gì: gần như một màu."""
    m = [sum(k[c::3]) / (len(k) / 3) for c in (0, 1, 2)]
    return sum((k[i] - m[i % 3]) ** 2 for i in range(len(k))) / len(k) < 260


def xam(px, w, x0, y0, rong, cao):
    ra = []
    for y in range(cao):
        i = ((y0 + y) * w + x0) * 3
        h = px[i:i + rong * 3]
        ra.append([min(h[j], h[j + 1], h[j + 2]) for j in range(0, rong * 3, 3)])
    return ra


def net(m):
    """Điểm cần so của một chữ số: nét trắng và viền đen sát quanh nét. Hình món ở xa nét thì bỏ qua."""
    ch, cw, ra = len(m), len(m[0]), []
    for y in range(ch):
        for x in range(cw):
            if m[y][x] or any(m[j][i] > 150 for j in range(max(0, y - 1), min(ch, y + 2)) for i in range(max(0, x - 1), min(cw, x + 2))):
                ra.append((x, y, m[y][x]))
    return ra


def khop(g, m, x, y):
    """Độ khớp giữa một chữ số và ảnh xám g tại (x, y)."""
    n = sa = sb = saa = sbb = sab = 0
    for i, j, a in m:
        b = g[y + j][x + i]
        n += 1
        sa += a
        sb += b
        saa += a * a
        sbb += b * b
        sab += a * b
    va, vb = saa - sa * sa / n, sbb - sb * sb / n
    return (sab - sa * sb / n) / math.sqrt(va * vb) if va > 1 and vb > 900 else 0


def doc_so(px, w, x0, y0, so):
    """Số lượng in ở góc trên trái. 0 nếu không thấy số."""
    g = xam(px, w, x0, y0, 52, 22)
    return tim_so(g, so, .74) or tim_so(g, so, .62) or 0


def tim_so(g, so, nguong):
    ung = []
    for c, m in so.items():
        for v in m:
            cw, v = v
            for y in range(0, 8):
                for x in range(0, 46 - cw):
                    d = khop(g, v, x, y)
                    if d > nguong:
                        ung.append((d, x, y, cw, c))
    ung.sort(reverse=True)
    chon = []
    for u in ung:
        if all(abs((u[1] + u[3] / 2) - (v[1] + v[3] / 2)) > (u[3] + v[3]) / 2 - 3.2 for v in chon) and all(abs(u[2] - v[2]) <= 3 for v in chon):
            chon.append(u)
    chon.sort(key=lambda u: u[1])
    while chon and chon[0][1] > 11:               # số luôn bắt đầu sát mép trái
        return 0
    ra = chon[:1]
    for u in chon[1:]:
        if u[1] - (ra[-1][1] + ra[-1][3]) > 2:
            break
        ra.append(u)
    return int("".join(u[4] for u in ra)) if ra else 0


def bac(px, w, x0, y0):
    """Bậc II / III in ở góc dưới phải: đếm vạch trắng đứng. 1 nếu không có."""
    g = xam(px, w, x0 + 22, y0 + 34, 28, 16)
    cot = []
    for x in range(28):
        dai = dem = 0
        for y in range(16):
            dem = dem + 1 if g[y][x] > 150 else 0
            dai = max(dai, dem)
        cot.append(dai >= 7)
    nhom, x = [], 0
    while x < 28:
        if cot[x]:
            d = x
            while x < 28 and cot[x]:
                x += 1
            nhom.append((d, x - d))
        x += 1
    cuoi = [n for n in nhom if n[1] <= 4]
    n = 1 if cuoi else 0
    for a, b in zip(reversed(cuoi[:-1]), reversed(cuoi)):
        if 3 <= b[0] - a[0] <= 8:
            n += 1
        else:
            break
    return n if n in (2, 3) else 1


NGUONG = .84


def doc_tui(px, mau, w=COT * O):
    """Trả (danh sách [cột, hàng, tên, số, độ giống], số ô có đồ mà chưa nhận ra)."""
    ra, la = [], 0
    for r in range(HANG):
        for c in range(COT):
            x, y = c * O, r * O
            o = b"".join(px[((y + j) * w + x) * 3:((y + j) * w + x + O) * 3] for j in range(O))
            k = zlib.crc32(o)
            v = mau.nho.get(k)
            if v is None:
                ten, d, cach = mau.mon(o, O, 0, 0)
                so = 0
                if ten and d >= NGUONG:
                    t = mau.ds and ten
                    if "|" in t:                 # cùng hình, khác bậc
                        t = t.split("|")[min(bac(o, O, 0, 0), t.count("|") + 1) - 1]
                    so = doc_so(o, O, 0, 0, mau.so)
                    v = (t, so, round(d, 3), round(cach, 3))
                else:
                    v = ("", 0, round(d, 3), 0) if ten == "" else (None, 0, round(d, 3), 0)
                if len(mau.nho) > 4000:
                    mau.nho.clear()
                mau.nho[k] = v
            if v[0]:
                ra.append([c, r, v[0], v[1], v[2], v[3]])
            elif v[0] is None:
                la += 1
    return ra, la


def co_luoi(px, w=COT * O):
    """Phần 0..1 các ô trông đúng là ô túi đồ: ô trống thấy vạch ngăn, ô có đồ thì nền xanh đen hoặc đỏ sẫm ở các góc."""
    def tb(x, y):
        a = [0, 0, 0]
        for j in range(3):
            i = ((y + j) * w + x) * 3
            for c in (0, 1, 2):
                a[c] += px[i + c] + px[i + c + 3] + px[i + c + 6]
        return a[0] / 9, a[1] / 9, a[2] / 9

    def nen(p):
        r, g, b = p
        return (r < 26 and g < 26 and 14 < b < 64 and b > r + 11 and b > g + 11) or (r > 26 and r < 90 and g < 16 and b < 20)
    n = xanh = 0
    for r in range(HANG):
        for c in range(COT):
            x, y = c * O, r * O
            goc = [tb(x + dx, y + dy) for dx, dy in ((45, 4), (4, 45), (45, 24), (4, 25), (24, 46))]
            k = sum(map(nen, goc))
            if k >= 2:
                n += 1
                xanh += 1
                continue
            if max(map(max, goc)) < 40:           # ô trống: tối, có vạch ngăn sáng hơn ở mép
                g = [max(sum(tb(x + d, y + yy)) for d in (O - 4, O - 2, O - 1)) if x + O + 2 < w else 99 for yy in (14, 36)]
                trongo = [sum(tb(x + 44, y + yy)) for yy in (14, 36)]
                n += all(u > v + 14 for u, v in zip(g, trongo))
    return n / (HANG * COT)


# ---------------------------------------------------------------- tab rương đặc biệt: mỗi món một chỗ cố định
RW, RH, RT = 640, 712, 118                       # ảnh chụp khung rương: 648 x 721 px ở 1080p, từ (8, 118)
RK = 640 / 648


def cho_o(x, y, lech=(0, 0), tut=0):
    """Góc trên trái của ô trong ảnh chụp rương. x, y là tâm ô ở 2560x1440; tut: rương nằm trong thư mục thì thấp hơn."""
    return round((x * .75 - 8) * RK - 26 + lech[0]), round(((y + tut) * .75 - RT) * RK - 26 + lech[1])


def xem_o(px, x, y, w=RW, h=RH):
    """'co' ô có đồ, 'trong' ô trống, 'che' ô bị khung chữ hay cửa sổ khác che."""
    if x < 4 or y < 4 or x + O + 4 > w or y + O + 4 > h:
        return "che"

    def tb(a, b, n=3):
        t = [0, 0, 0]
        for j in range(n):
            i = ((y + b + j) * w + x + a) * 3
            for k in range(n):
                for c in (0, 1, 2):
                    t[c] += px[i + k * 3 + c]
        return [v / (n * n) for v in t]
    goc = [tb(a, b) for a, b in ((45, 7), (7, 44), (45, 23), (7, 25), (25, 45), (44, 44))]
    xanh = sum(r < 34 and g < 34 and 17 < b < 66 and b > r + 9 and b > g + 9 for r, g, b in goc)

    def canh(d, doc):
        t = 0
        for v in range(12, 41, 4):
            i = ((y + v) * w + x + d) * 3 if doc else ((y + d) * w + x + v) * 3
            t += px[i] + px[i + 1] + px[i + 2]
        return t / 24
    trong_o = sorted(sum(g) / 3 for g in goc)[2]
    vien = sum(max(canh(d, doc) for d in ds) > trong_o + 9 for ds, doc in ((range(-3, 3), 1), (range(49, 55), 1), (range(-3, 3), 0), (range(49, 55), 0)))
    if vien < 3:
        return "che"
    return "co" if xanh >= 2 else "trong"


class Ruong:
    def __init__(self, mau, tep=None):
        with open(tep or os.path.join(HERE, "tui_ruong.json"), encoding="utf-8") as f:
            self.tab = json.load(f)
        self.mau, self.ten = mau, {n: j for j, m in enumerate(mau.ds) for n in m[0].split("|")}

    def diem(self, px, t, lech, tut):
        """Phần các ô có đồ mà hình đúng là món của ô đó, và số ô như vậy."""
        dung = co = 0
        tong = 0.0
        for x, y, n in t["o"]:
            if n not in self.ten:
                continue
            X, Y = cho_o(x, y, lech, tut)
            if xem_o(px, X, Y) != "co":
                continue
            co += 1
            m = self.mau.ds[self.ten[n]]
            d = giong(khoi(px, RW, X, Y, 13), m[1], m[2])
            dung += d > .72
            tong += max(0, d)
        return dung, co, tong

    def tim(self, px, doan=(0, 0)):
        """Đang mở tab nào: (số thứ tự, độ lệch, tụt), hoặc None."""
        tot = None
        for tut in (0, 47):
            for i, t in enumerate(self.tab):
                for lech in {tuple(doan), (0, 0)} | {(a, b) for a in (-3, 0, 3) for b in (-3, 0, 3)}:
                    d, co, tg = self.diem(px, t, lech, tut)
                    if d and d >= co * .3 and (not tot or tg > tot[0]):
                        tot = tg, i, lech, tut
        if not tot:
            return None
        _, i, l0, tut = tot
        m = max((self.diem(px, self.tab[i], (l0[0] + a, l0[1] + b), tut)[::-1], (l0[0] + a, l0[1] + b)) for a in (-2, -1, 0, 1, 2) for b in (-2, -1, 0, 1, 2))
        d, co, _ = self.diem(px, self.tab[i], m[1], tut)
        return (i, m[1], tut) if d >= min(3, co) and d >= co * .6 and (d >= 2 or m[0][0] > .88) else None

    def doc(self, px, i, lech, tut):
        """{số ô: (tên, số)}: số 0 là ô trống, None là bị che hoặc không đọc được."""
        ra = {}
        for k, (x, y, n) in enumerate(self.tab[i]["o"]):
            X, Y = cho_o(x, y, lech, tut)
            v = xem_o(px, X, Y)
            if v == "trong":
                ra[k] = (n, 0)
            elif v == "che":
                ra[k] = (n, None)
            else:
                ten = n
                if not n:
                    ten, d, _ = self.mau.mon(px, RW, X, Y)
                    if not ten or d < NGUONG:
                        continue
                    ten = ten.split("|")[0]
                ra[k] = (ten, doc_so(px, RW, X, Y, self.mau.so) or None)
        return ra


# ---------------------------------------------------------------- theo từng map
KHU = re.compile(r'^\S+ \S+ \d+ \S+ \[\w+ Client \d+\] Generating level (\d+) area "([^"]{1,80})"(?: with seed (\d+))?')


def nghi(khu):
    """Hideout hoặc thị trấn: chỗ cất đồ, không phải map."""
    k = khu.lower()
    return k.startswith("hideout") or "town" in k or "_hub" in k or k.startswith("lobby")


def cong_don(o):
    ra = {}
    for v in o.values():
        if v:
            ra[v[0]] = ra.get(v[0], 0) + max(1, v[1])
    return ra


class Theo:
    """Ghép lúc vào map, lúc về với hai lần nhìn túi đồ để ra đồ mới của map đó."""
    def __init__(self, cu=None):
        cu = cu or {}
        self.da = {}                                         # map vừa chạy: (khu, seed) thành map, để quay lại thì cộng tiếp chứ không đếm lại từ đầu
        self.nha, self.map = True, None                      # map đang chạy: {id, khu, cap, seed, tu, phut}
        self.moc = cu.get("moc")                             # túi đồ lúc rời nhà lần cuối: {tên: số}
        self.o, self.cho, self.khoa, self.t0 = {}, None, True, 0      # ô đang thấy, map đang chờ đọc túi, đã chốt chưa

    def luu(self):
        return {"moc": self.moc}

    def vung(self, khu, cap, seed, t):
        """Đổi khu. Trả về map vừa bỏ qua vì không mở túi (nếu có), để ghi giờ."""
        bo = None
        if nghi(khu):
            if not self.nha and self.map:
                self.map["phut"] += max(0, t - self.map["tu"]) / 60
                self.map["kt"] = t
                self.map.pop("goc", None)
                self.cho, self.khoa, self.t0, self.o = self.map, False, 0, {}
            self.nha = True
            return None
        if self.nha:
            if self.cho and not self.t0:                     # về nhà mà không mở túi
                bo = self.cho
            if self.o:
                self.moc = cong_don(self.o)
            if self.map and self.map["khu"] == khu and self.map["seed"] == seed:
                self.map["tu"] = t                           # vào lại đúng map cũ
                bo = None
            else:
                cu = self.da.pop((khu, seed), None) if seed else None
                self.map = {**cu, "tu": t} if cu else {"id": int(t * 1000), "khu": khu, "cap": cap, "seed": seed, "tu": t, "phut": 0, "do": {}, "la": 0}
                self.da[khu, seed] = self.map
                self.da = dict(list(self.da.items())[-8:])
            self.nha, self.cho = False, None
        return bo

    def tui(self, ds, la, t):
        """Vừa đọc xong túi khi ở nhà. Trả về map đã có đồ mới (có thể gọi nhiều lần cho cùng map), hoặc None."""
        moi = {(c, r): (n, s) for c, r, n, s, *_ in ds}
        if not self.nha:
            return None
        ra = None
        if self.cho and not self.khoa:
            if not self.t0:
                self.t0, self.dau = t, dict(moi)
            else:
                mat = any(k not in moi or moi[k][0] != v[0] or moi[k][1] < v[1] for k, v in self.dau.items())
                if mat or t - self.t0 > 20:
                    self.khoa = True                         # đã bắt đầu cất đồ
                else:
                    self.dau.update(moi)                     # ô lúc nãy bị khung chữ che
            if not self.khoa:
                sau, truoc = cong_don(self.dau), self.moc
                m = self.cho
                if truoc is None:
                    m["chua"] = True
                else:
                    lay = {n: s - truoc.get(n, 0) for n, s in sau.items() if s > truoc.get(n, 0)}
                    goc = m.setdefault("goc", dict(m["do"]))
                    m["do"] = {n: goc.get(n, 0) + lay.get(n, 0) for n in {**goc, **lay}}
                m["la"] = la
                ra = m
        self.o = moi
        self.moc_nha = cong_don(moi)
        return ra


# ---------------------------------------------------------------- loot filter: món nào filter của người chơi hiện dưới đất
COST_FARM = False      # phần Cách farm của Profit map đang tạm cất. Đổi thành True là hiện lại, sổ cũ vẫn còn nguyên
LOC_SO = {"Quality": 0, "Sockets": 0, "GemLevel": 0, "WaystoneTier": 0, "UnidentifiedItemTier": 0, "Width": 1, "Height": 1}
LOC_CO = {"Corrupted": False, "Mirrored": False, "TwiceCorrupted": False, "HasVaalUniqueMod": False, "AnyEnchantment": False, "Identified": True}
LOC_HANG = ("normal", "magic", "rare", "unique")
LOC_VE = re.compile(r"(Set|Play|Minimap|Custom|Disable|Enable)")
LOC_SS = {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, ">=": lambda a, b: a >= b}


def loc_lop(ma):
    """Class của món theo mã gốc trong game. Không rõ thì trả None."""
    p = ma.split("/")
    if len(p) < 4 or p[1] != "Items":
        return None
    if p[2] == "SoulCores":
        return "Augment"
    if p[2] == "Currency":
        return "Omen" if p[3].startswith("Omen") else "Stackable Currency" if re.match(r"Currency|Abyssal|Distilled|EndgameDistilled|Strongbox", p[3]) else None
    return "Support Gems" if p[2] in ("Gem", "Gems") and p[3].startswith("SupportGem") else None


class Loc:
    """Đọc file .filter rồi trả lời một món currency rơi ra có hiện tên dưới đất không. Khối đầu tiên khớp là khối quyết định, như trong game."""
    def __init__(self, tep):
        self.khoi, self.nho = [], {}
        self.doc(tep, 0)
        if not self.khoi:
            raise ValueError("không có luật nào")

    def doc(self, tep, sau):
        with open(tep, encoding="utf-8-sig", errors="replace") as f:
            dong = f.read(5_000_000).splitlines()
        k = None
        for d in dong:
            m = re.match(r'\s*([A-Za-z]+)((?:[^"#]|"[^"]*")*)', d)
            if not m:
                continue
            tu, gt = m[1], [a or b for a, b in re.findall(r'"([^"]*)"|([^\s"]+)', m[2])]
            if tu in ("Show", "Hide", "Minimal"):
                k = {"hien": tu != "Hide", "tiep": False, "dk": []}
                self.khoi.append(k)
            elif tu == "Import" and gt and sau < 4:
                try:
                    self.doc(os.path.join(os.path.dirname(tep), os.path.basename(gt[0])), sau + 1)
                except OSError:
                    pass
                k = None
            elif k is None:
                continue
            elif tu == "Continue":
                k["tiep"] = True
            elif not LOC_VE.match(tu):
                so = re.match(r"(==|!=|<=|>=|=|!|<|>)(.*)", gt[0]) if gt else None
                if so:
                    gt = ([so[2]] if so[2] else []) + gt[1:]
                k["dk"].append((tu, so[1] if so else "", [x.lower() for x in gt]))

    @staticmethod
    def chu(ten, ss, gt):
        ten = ten.lower()
        co = ten in gt if ss in ("==", "!=") else any(x in ten for x in gt)
        return not co if ss in ("!", "!=") else co

    def khop(self, dk, ten, lop, so, cap):
        ten_khop = False
        for tu, ss, gt in dk:
            if tu == "BaseType":
                if not self.chu(ten, ss, gt):
                    return False
                ten_khop = ss not in ("!", "!=")
        for tu, ss, gt in dk:
            if tu == "BaseType":
                continue
            if tu == "Class":                                  # chưa rõ class thì tin tên món ghi trong cùng khối
                if not (ten_khop if lop is None else self.chu(lop, ss, gt)):
                    return False
            elif tu in LOC_CO:
                if not gt or (gt[0] == "true") != LOC_CO[tu]:
                    return False
            elif tu == "Rarity":                               # currency tính là Normal
                if ss in LOC_SS:
                    if not gt or gt[0] not in LOC_HANG or not LOC_SS[ss](0, LOC_HANG.index(gt[0])):
                        return False
                elif ("normal" in gt) == (ss in ("!", "!=")):
                    return False
            elif tu in LOC_SO or tu in ("StackSize", "AreaLevel", "ItemLevel"):
                v = so if tu == "StackSize" else LOC_SO.get(tu, cap)
                n = [int(x) for x in gt if x.isdigit()]
                if not n or not (LOC_SS[ss](v, n[0]) if ss in LOC_SS else (v in n) != (ss in ("!", "!="))):
                    return False
            else:                                              # điều kiện chỉ dành cho trang bị, currency không có
                return False
        return True

    def hien(self, ten, ma="", so=1, cap=0):
        khoa = ten, so, cap
        if khoa not in self.nho:
            ra, lop = True, loc_lop(ma)
            for k in self.khoi:
                if self.khop(k["dk"], ten, lop, so, cap):
                    ra = k["hien"]
                    if not k["tiep"]:
                        break
            if len(self.nho) > 5000:
                self.nho.clear()
            self.nho[khoa] = ra
        return self.nho[khoa]


def loc_thu_muc():
    """Thư mục dữ liệu của game trong Documents, kể cả khi Documents đã dời sang ổ khác hoặc OneDrive."""
    nha, ds = os.path.expanduser("~"), []
    try:
        import ctypes
        b = ctypes.create_unicode_buffer(300)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, b) == 0:
            ds.append(b.value)
    except (ImportError, AttributeError, OSError):
        pass
    for d in ds + [os.path.join(nha, "Documents"), os.path.join(nha, "OneDrive", "Documents")]:
        p = os.path.join(d, "My Games", "Path of Exile 2")
        if os.path.isdir(p):
            return p


def loc_ten(tep):
    """Tên để hiện. Filter theo dõi trên web của game được lưu bằng mã, tên thật nằm trong file."""
    if not tep.endswith(".filter"):
        try:
            with open(tep, encoding="utf-8-sig", errors="replace") as f:
                m = re.search(r"^#name:(.+)$", f.read(2000), re.M)
            if m:
                return m[1].strip()[:60]
        except OSError:
            pass
    return os.path.basename(tep).removesuffix(".filter")[:60]


def loc_ds():
    """Các filter có trên máy: [giá trị để lưu, tên]."""
    d, ra = loc_thu_muc(), []
    for con, duoi in (("", ".filter"), ("OnlineFilters", "")):
        try:
            p = os.path.join(d or "", con)
            ra += [[con + "/" + n if con else n, loc_ten(os.path.join(p, n)) + (" (trên web game)" if con else " (file trên máy)")] for n in sorted(os.listdir(p)) if d and n.endswith(duoi) and os.path.isfile(os.path.join(p, n))]
        except OSError:
            pass
    return ra[:60]


def loc_tim(chon=""):
    """File filter cần dùng: theo lựa chọn, để trống thì theo filter game đang bật. Trả (đường dẫn hoặc None, lý do)."""
    d = loc_thu_muc()
    if chon == "-":
        return None, "tat"
    if not d:
        return None, "thieu"
    if chon:
        p = os.path.join(d, *[x for x in chon.split("/") if x not in ("", "..")][:2])
        return (p, "") if os.path.isfile(p) else (None, "thieu")
    try:
        with open(os.path.join(d, "poe2_production_Config.ini"), "rb") as f:
            b = f.read(2_000_000)
    except OSError:
        return None, "thieu"
    m = re.search(r"^item_filter=(.*)$", b.decode("utf-16" if b[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", "replace").replace("\r", ""), re.M)
    n = os.path.basename(m[1].strip().replace("\\", "/")) if m else ""
    if not n:
        return None, "khong"
    for p in (os.path.join(d, n), os.path.join(d, n + ".filter"), os.path.join(d, "OnlineFilters", n)):
        if os.path.isfile(p):
            return p, ""
    return None, "thieu"


# ---------------------------------------------------------------- đường đi act: đọc log để biết nhân vật nào, đã qua khu nào, đã nhận gì
LV_CAP = re.compile(r"\] : (\S{2,40}) \(([^)]{2,40})\) is now level (\d+)\s*$")
LV_NHAN = re.compile(r"\] : You have received (.{3,90}?)\.?\s*$")
LV_ACT = re.compile(r"^(?:C_)?G(\d)_")
LV_DAU = (b"Generating level", b"is now level", b"You have received", b"Set Source [", b"Async connecting")


class Nhat:
    """Nhật ký nhân vật, dựng từ log. Chỉ giữ năm loại dòng ở trên; chat bị bỏ qua."""
    def __init__(self, ma):
        self.ma, self.ds, self.nv, self.cho, self.luot = ma, {}, self.moi(), None, 0

    @staticmethod
    def moi():
        return {"ten": "", "lop": "", "cap": 0, "khu": [], "nhan": [], "luot": 0}

    def _vao(self, khoa):
        v = self.nv
        v["khu"] = [k for k in v["khu"] if k != khoa] + [khoa]     # thứ tự lần vào gần nhất
        v["nay"] = khoa
        self.luot += 1
        v["luot"] = self.luot

    def dong(self, d):
        """Nhận một dòng log (bytes). True nếu có gì đổi."""
        if not any(k in d for k in LV_DAU):
            return False
        s = d.decode("utf-8", "replace").rstrip()
        m = KHU.match(s)
        if m:
            self.cho = None
            a = LV_ACT.match(m[2])
            if not a:
                self.nv["nay"] = ""
                return True
            if m[2].endswith("G1_1") and (self.nv["cap"] > 5 or len(self.nv["khu"]) > 3 or any(k[0] != "1" for k in self.nv["khu"])):
                self.nv = self.moi()                              # bờ sông Act 1: nhân vật mới
            ten = self.ma.get(m[2].removeprefix("C_"))
            if ten:
                self._vao(a[1] + "|" + ten)
                return True
            self.cho = a[1]
            return False
        if "[SCENE] Set Source [" in s and self.cho:
            t = s.split("Set Source [", 1)[1].split("]")[0]
            if t and t[0] != "(":
                self._vao(self.cho + "|" + t[:60])
                self.cho = None
                return True
            return False
        if "Async connecting" in s:
            if self.nv["ten"]:                                    # về màn chọn nhân vật: chưa biết sẽ vào ai
                self.nv = {**self.moi(), "goc": self.nv["ten"]}
            return False
        m = LV_CAP.search(s)
        if m:
            ten, lop, cap = m[1], m[2], int(m[3])
            v = self.nv
            if v["ten"] and v["ten"] != ten:
                return False                                      # người khác trong nhóm lên cấp
            if not v["ten"]:
                cu = self.ds.get(ten)
                if cu and cu is not v:
                    cu["khu"] = [k for k in cu["khu"] if k not in v["khu"]] + v["khu"]
                    cu["nhan"] += v["nhan"]
                    cu["nay"], cu["luot"] = v.get("nay", ""), v["luot"]
                    v = self.nv = cu
                v["ten"] = ten
                v.pop("goc", None)
                self.ds[ten] = v
            v["lop"], v["cap"] = lop, cap
            return True
        m = LV_NHAN.search(s)
        if m:
            self.nv["nhan"].append([self.nv.get("nay", ""), m[1], list(self.nv["khu"])[-40:]])
            return True
        return False

    def xem(self):
        """Các nhân vật, người đang chơi đứng đầu. Vừa đăng nhập mà chưa lên cấp thì coi như vẫn là nhân vật lần trước."""
        v = self.nv
        ds = sorted((x for x in self.ds.values() if x is not v), key=lambda x: -x["luot"])
        if not v["ten"] and v.get("goc") in self.ds and "1|The Riverbank" not in v["khu"]:
            g = self.ds[v["goc"]]
            v = {**g, "khu": [k for k in g["khu"] if k not in v["khu"]] + v["khu"], "nhan": g["nhan"] + v["nhan"], "nay": v.get("nay", ""), "luot": v["luot"]}
            ds = [x for x in ds if x["ten"] != v["ten"]]
        return [{k: x.get(k, "") for k in ("ten", "lop", "cap", "khu", "nhan", "nay")} for x in [v] + ds[:11]]


def lv_thuong(nv, D, tay):
    """Trạng thái từng phần thưởng của một nhân vật: xong, thieu (chắc chắn chưa lấy), ngo (đã qua, log không ghi nên chưa chắc), sot (bỏ qua cả khu), ghe (đi quá ngã rẽ mà chưa vào), chua (chưa tới), mu (log không có đoạn đó)."""
    gon = lambda t: t.lower().removeprefix("the ")
    da = {}
    for i, k in enumerate(nv["khu"]):
        a, t = k.split("|", 1)
        da[a, gon(t)] = i
    act_nay = int((nv.get("nay") or (nv["khu"][-1] if nv["khu"] else "0"))[0] or 0)
    act_nay = max([act_nay] + [int(k[0]) for k in nv["khu"]])
    co_act = {int(k[0]) for k in nv["khu"]}
    vao = lambda r: max((da.get((str(r["act"]), gon(k)), -1) for k in r["khu"]), default=-1)
    xong = set()
    for noi, chu, truoc in nv["nhan"]:
        c = chu.lower()
        if "passive skill point" in c and "atlas" not in c and "weapon" not in c:
            if not re.match(r"2\b", c):
                continue
            loai = ("passive",)
        elif "spirit" in c:
            loai = ("spirit",)
        elif "resist" in c:
            loai = ("khang",)
        elif "charm" in c:
            loai = ("charm",)
        elif "life" in c or "mana" in c:
            loai = ("mau",)
        else:
            continue
        thu = {tuple([k[0], gon(k[2:])]): i for i, k in enumerate(truoc)}
        ung = [(max((thu.get((str(r["act"]), gon(k)), -1) for k in r["khu"]), default=-1), r["id"]) for r in D["thuong"] if r["loai"] in loai and r["id"] not in xong]
        ung = [u for u in ung if u[0] >= 0]
        if ung:
            xong.add(max(ung)[1])
    ra = []
    for r in D["thuong"]:
        if r["id"] in tay:
            t = "xong" if tay[r["id"]] else "thieu"
        elif r["id"] in xong:
            t = "xong"
        elif vao(r) >= 0:
            t = "thieu" if r["loai"] == "passive" else "ngo"
        elif r["act"] < act_nay:
            t = "sot" if r["act"] in co_act else "mu"
        else:
            t = "chua"
            A = D["act"][str(r["act"])]["khu"]
            z = A[r["khu"][0]]
            if r["act"] == act_nay and z["k"] == "ghe" and any((str(r["act"]), gon(k)) in da for k in z["ke"]) and max((A[k]["i"] for k in A if (str(r["act"]), gon(k)) in da), default=0) > z["i"]:
                t = "ghe"                                    # đã chạy quá ngã rẽ mà chưa vào
        ra.append({**r, "tt": t})
    return ra


def lv_cho(nv, D):
    """(số act, dữ liệu act, tên khu, dữ liệu khu) của chỗ đang đứng; None nếu không ở trong act."""
    if not nv or not nv.get("nay"):
        return None
    a, ten = nv["nay"].split("|", 1)
    A = D["act"].get(a)
    if not A:
        return None
    gon = lambda t: t.lower().removeprefix("the ")
    k = next((k for k in A["khu"] if gon(k) == gon(ten)), None)
    return int(a), A, k or ten, A["khu"].get(k) or {}


def lv_buoc(nv, A, a, khu):
    """Đang ở bước thứ mấy của act. Khu ghé nhiều lần thì lấy lần sau cùng mà chặng ngay trước đó đã qua."""
    gon = lambda t: t.lower().removeprefix("the ")
    da = {gon(k[2:]) for k in nv["khu"] if k[0] == str(a)}
    B = A["buoc"]
    ung = [i for i, b in enumerate(B) if any(gon(t) == gon(khu) for t in b["ten"])]
    ok = [i for i in ung if all(any(gon(t) in da for t in b["ten"]) for b in [x for x in B[:i] if x["k"] == "main"][-1:])]
    return max(ok or ung or [0])


VIEC = {"b": "Boss", "n": "Gặp", "q": "Làm", "g": "Thưởng", "w": "Chú ý"}
LV_TRANG = ("boss", "duong", "khu", "thuong", "exp")


def lv_trang(trang, nv, D, tay, map_ten=""):
    """Một trang mở bằng phím tắt: boss, duong (thứ tự đi), khu (việc trong khu), thuong (thưởng còn thiếu)."""
    c = lv_cho(nv, D)
    ra = lambda dau, phu, dong, chan="": {"dau": dau, "phu": phu, "ds": [], "dong": dong, "chan": chan, "trang": trang}
    if trang == "boss":
        if c:
            a, A, khu, z = c
            i = lv_buoc(nv, A, a, khu)
            ds, noi = z.get("boss") or [], khu
            if not ds:                                       # khu này không có boss thì báo trước con kế tiếp
                for b in A["buoc"][i + 1:]:
                    t = next((t for t in b["ten"] if b["k"] != "bo" and (A["khu"].get(t) or {}).get("boss")), None)
                    if t:
                        ds, noi = A["khu"][t]["boss"], t
                        break
            if not ds:
                return ra("Mẹo đánh boss", khu, [], "Không còn boss nào trong act này.")
            dong = []
            for b in ds:
                he = [x + " " + b[k] for x, k in (("Gây", "gay"), ("Yếu", "yeu"), ("Kháng", "khang")) if b[k]]
                dong.append(["do", b["ten"], "\n".join([". ".join(he)] * bool(he) + ["• " + m for m in b["meo"]])])
            return ra("Mẹo đánh boss", ("Sắp tới: " if noi != khu else "") + noi, dong)
        ds = next((v for k, v in D["map"].items() if map_ten and k.lower().removeprefix("the ") == map_ten.lower().removeprefix("the ")), None)
        if not ds:
            return ra("Mẹo đánh boss", map_ten, [], "Chưa có dữ liệu boss của chỗ này.")
        return ra("Mẹo đánh boss", map_ten, [["do", n, "\n".join("• " + m for m in t) or "Chưa có mẹo riêng"] for n, t in ds])
    if not c:
        return ra({"duong": "Thứ tự đi", "khu": "Khu này", "thuong": "Thưởng còn thiếu"}[trang], "", [], "Phần này chỉ có khi bạn đang chạy act.")
    a, A, khu, z = c
    B, i = A["buoc"], lv_buoc(nv, A, a, khu)
    R = lv_thuong(nv, D, tay)
    viec = lambda b: ". ".join("%s: %s" % (VIEC[k], t) if k in "bg" else t for k, t in b["c"])
    if trang == "duong":
        gon = lambda t: t.lower().removeprefix("the ")
        da = {gon(k[2:]) for k in nv["khu"] if k[0] == str(a)}
        dong = []
        for j in range(max(0, i - 1), len(B)):
            b = B[j]
            if b["k"] == "bo" and j != i:
                continue
            loai = "nay" if j == i else "qua" if j < i else "vang" if b["k"] == "ghe" else "chu"
            cap = ", cấp %d" % b["l"] if b["l"] else ""
            nhan = {"nay": "▶ ", "qua": "✓ "}.get(loai, "") + b["z"] + cap + (" (rẽ lấy thưởng)" if b["k"] == "ghe" else "")
            if j > i and b["k"] == "ghe" and any(gon(t) in da for t in b["ten"]):
                continue
            dong.append([loai, nhan, viec(b) if loai != "qua" else ""])
            if len(dong) == 8:
                break
        con = sum(b["k"] in ("main", "ghe") for b in B[i + 1:])
        return ra("Thứ tự đi, Act %d" % a, "còn %d khu" % con, dong, "" if len(dong) > 1 else "Hết act, qua act kế.")
    if trang == "khu":
        b = B[i] if any(t == khu for t in B[i]["ten"]) else None
        dong = [[{"b": "do", "g": "vang", "w": "cam"}.get(k, "chu"), "%s: %s" % (VIEC[k], t), ""] for k, t in (b["c"] if b else z.get("viec") or [])]
        dong += [["mo", "• " + m, ""] for m in z.get("meo") or []]
        ke = next((x for x in B[i + 1:] if x["k"] in ("main", "town")), None)
        return ra(khu, "khu cấp %d" % z["l"] if z.get("l") else "", dong, ("Đi tiếp: %s" % ke["z"] if ke else ""))
    sot = [r for r in R if r["loai"] != "ban" and r["tt"] in ("thieu", "sot", "ghe", "ngo")]
    sot.sort(key=lambda r: ({"thieu": 0, "sot": 0, "ghe": 1, "ngo": 2}[r["tt"]], -r["act"]))
    toi = [r for r in R if r["loai"] != "ban" and r["tt"] == "chua" and r["act"] == a]
    dong = [["cam" if r["tt"] != "ngo" else "mo", ("Chưa chắc: " if r["tt"] == "ngo" else "Thiếu: ") + r["chu"], "Act %d, %s" % (r["act"], " / ".join(r["khu"]))] for r in sot[:7]]
    dong += [["chu", "Sắp tới: " + r["chu"], " / ".join(r["khu"])] for r in toi[:max(2, 9 - len(dong))]]
    return ra("Thưởng, Act %d" % a, "đã lấy %d" % sum(r["tt"] == "xong" for r in R), dong, "Món nào lấy rồi: bấm bánh răng, mục Thưởng" if dong else "Đã lấy đủ thưởng tới lúc này.")


# ---------------------------------------------------------------- exp: lệch cấp thì game trừ bớt, chỉ chỗ farm lời nhất
EXP_QUAI = (17, 18, 20, 24, 31, 43, 57, 75, 96, 120, 150, 181, 219, 261, 308, 358, 416, 482, 549, 623, 704, 796, 881, 968, 1093, 1232, 1377, 1541, 1715, 1902, 2110, 2332, 2572, 2833, 3108, 3404, 3722, 4038, 4382, 4730, 5109, 5519, 5934, 6389, 6870, 7373, 7903, 8478, 9067, 9703, 10380, 11091, 11843, 12619, 13459, 14343, 15264, 16253, 17278, 18374, 19518, 20735, 22001, 23355, 24494, 25211, 26020, 28634, 31491, 34639, 38100, 41931, 46103, 50688, 55765, 61373, 67522, 74226, 81664, 100000)      # exp gốc của quái cấp 1 tới 80


def exp_nhan(nguoi, khu):
    """Phần exp còn nhận được (0 tới 1) do lệch cấp. Công thức theo mã nguồn Path of Building bản PoE 2."""
    q = khu - (khu - 70) * (khu - 69) / 2 * .06 if khu > 70 else khu      # quái trên cấp 70 được tính thấp hơn một chút
    lech = abs(nguoi - q) - 3 - nguoi // 16
    return ((nguoi + 5) / (nguoi + 5 + lech ** 2.5)) ** 1.5 if lech > 0 else 1.0


def exp_diem(nguoi, khu):
    return EXP_QUAI[min(khu, 80) - 1] * exp_nhan(nguoi, khu)


def exp_cho(nv, D, map_cap=0):
    """(cấp khu đang đứng hoặc 0, các chỗ farm xếp từ lời nhất: [tên, cấp khu, phần exp], có phải đang chơi map không)."""
    c, cap = lv_cho(nv, D), nv["cap"]
    nay = map_cap or (c[3].get("l") or 0 if c and c[3].get("k") != "town" else 0)
    if map_cap or c and c[2] == "The Ziggurat Refuge" or not c and (cap >= 65 or any(k[0] == "6" for k in nv["khu"])):
        ds, la_map = [["Waystone Tier %d" % t, 64 + t] for t in range(1, 16)], True
    else:
        gon = lambda t: t.lower().removeprefix("the ")
        da, la_map = {(k[0], gon(k[2:])) for k in nv["khu"]}, False
        ds = [[k, z["l"], z["k"] == "main"] for a, A in D["act"].items() for k, z in A["khu"].items() if z.get("l") and z["k"] != "town" and "Trial" not in k and (a, gon(k)) in da]
        if c:                                                # cộng thêm hai khu kế tiếp trên đường đi
            a, A, khu, _ = c
            ke = [t for b in A["buoc"][lv_buoc(nv, A, a, khu) + 1:] if b["k"] == "main" for t in b["ten"] if (A["khu"].get(t) or {}).get("l") and (str(a), gon(t)) not in da]
            ds += [[t, A["khu"][t]["l"], True] for t in list(dict.fromkeys(ke))[:2]]
        ds.sort(key=lambda x: not x[2])                      # cùng điểm thì ưu tiên khu trên đường chính
    ds = [[x[0], x[1], exp_nhan(cap, x[1])] for x in ds]
    return nay, sorted(ds, key=lambda x: -exp_diem(cap, x[1])), la_map


def exp_pt(x):
    return "%d%%" % (100 if x > .995 else max(1, min(99, round(x * 100))))


def exp_bao(nv, D, map_cap=0):
    """Dòng cảnh báo cho khung nổi. None nếu không bị trừ hoặc chưa biết cấp."""
    if not nv or not nv.get("cap"):
        return None
    nay, ds, _ = exp_cho(nv, D, map_cap)
    if not nay or exp_nhan(nv["cap"], nay) > .995:
        return None
    dau = "Exp chỉ còn %s: bạn cấp %d, khu cấp %d" % (exp_pt(exp_nhan(nv["cap"], nay)), nv["cap"], nay)
    if not ds or exp_diem(nv["cap"], ds[0][1]) < exp_diem(nv["cap"], nay) * 1.03:
        return ["mo", dau, "Đây đã là mức lời nhất ở cấp của bạn"]
    return ["do", dau, "Farm exp tốt nhất: %s, khu cấp %d, nhận %s" % (ds[0][0], ds[0][1], exp_pt(ds[0][2]))]


def exp_trang(nv, D, map_cap=0):
    """Trang Farm exp: mở được ở mọi chỗ, kể cả hideout lúc đang chọn Waystone."""
    ra = lambda phu, dong, chan: {"dau": "Farm exp", "phu": phu, "ds": [], "dong": dong, "chan": chan, "trang": "exp"}
    if not nv or not nv.get("cap"):
        return ra("", [], "Chưa biết cấp nhân vật. Lên một cấp là tool nhận ra.")
    cap = nv["cap"]
    nay, ds, la_map = exp_cho(nv, D, map_cap)
    dong = []
    if nay:
        n = exp_nhan(cap, nay)
        dong.append(["ok" if n > .995 else "do" if exp_bao(nv, D, map_cap)[0] == "do" else "mo", "Đang đứng: khu cấp %d, nhận %s exp" % (nay, exp_pt(n)), ""])
    dong += [["vang" if i == 0 else "chu", ("Tốt nhất: " if i == 0 else "Kế đó: ") + x[0], "Khu cấp %d, nhận %s exp" % (x[1], exp_pt(x[2]))] for i, x in enumerate(ds[:3])]
    chan, du = [], sorted(x[1] for x in ds if x[2] > .995)
    if la_map and du:
        chan.append("Khó quá thì hạ tier: từ Tier %d tới %d không bị trừ exp, nhưng tier thấp quái cho ít exp hơn." % (du[0] - 64, du[-1] - 64) if du[0] != du[-1] else "Chỉ Tier %d còn đủ exp." % (du[0] - 64))
    elif la_map:
        chan.append("Cấp này map nào cũng bị trừ exp, tier càng cao càng lời.")
    if cap >= 95:
        chan.append("Từ cấp 95 game còn trừ thêm ở mọi map, chưa tính trong số trên.")
    return ra("bạn cấp %d" % cap, dong, "\n".join(chan))


def lv_the(nv, D, tay, phim_boss=""):
    """Nội dung khung nổi cho khu đang đứng. None nếu không ở trong act."""
    if not nv.get("nay"):
        return None
    a, ten = nv["nay"].split("|", 1)
    A = D["act"].get(a)
    if not A:
        return None
    gon = lambda t: t.lower().removeprefix("the ")
    khop = next((k for k in A["khu"] if gon(k) == gon(ten)), None)
    z, lang = A["khu"].get(khop) or {}, gon(A["lang"]) == gon(ten) or (A["khu"].get(khop) or {}).get("k") == "town"
    R = lv_thuong(nv, D, tay)
    day = [r for r in R if khop in r["khu"] and r["act"] == int(a) and r["tt"] != "xong"]
    chinh = lambda r: r["loai"] != "ban"
    dong = [["do" if chinh(r) else "mo", r["chu"], r["cach"] + (". " + r["ghi"] if r.get("ghi") else "")] for r in day]
    if khop and not lang:
        for k in z["ke"]:
            for r in R:
                if r["act"] == int(a) and k in r["khu"] and r["tt"] in ("chua", "sot", "ghe") and chinh(r) and A["khu"][k]["k"] == "ghe":
                    dong.append(["vang", "Rẽ vào %s: %s" % (k, r["chu"]), r["cach"]])
    sot = [r for r in R if r not in day and chinh(r) and r["tt"] in ("thieu", "ngo", "sot", "ghe") and r["act"] in ((int(a), int(a) - 1) if lang or z.get("i", 9) <= 1 else (int(a),))]
    sot.sort(key=lambda r: (r["tt"] == "ngo", -r["act"]))
    for r in sot[:4 if lang or z.get("i", 9) <= 1 else 2]:
        if [1 for d in dong if r["chu"] in d[1] and r["khu"][0] in d[1]]:
            continue
        dong.append(["cam", {"ngo": "Đã lấy chưa? ", "ghe": "Nhớ ghé lấy "}.get(r["tt"], "Chưa lấy ") + r["chu"], "%s%s" % ("Act %d, " % r["act"] if r["act"] != int(a) else "", " / ".join(r["khu"]))])
    phu = "Act %s" % a + (", khu cấp %d" % z["l"] if z.get("l") else "") + (", bạn cấp %d" % nv["cap"] if nv.get("cap") else "")
    chan = []
    if not day and khop and not lang:
        chan.append("Khu này bỏ qua được." if z["k"] == "bo" else "Khu này không có thưởng vĩnh viễn." if not [r for r in R if khop in r["khu"] and r["act"] == int(a)] else "Thưởng ở đây đã lấy đủ.")
    chan += (z.get("meo") or [])[:2]
    if lang and not dong:
        chan.append("Chưa thấy bỏ sót thưởng nào.")
    chan = chan[:2]
    if any(r["tt"] in ("ngo", "thieu") for r in day + sot):
        chan.append("Đã lấy rồi thì bấm bánh răng, mục Thưởng")
    if phim_boss and z.get("boss"):
        chan.append("%s: mẹo đánh %s" % (phim_boss, z["boss"][-1]["ten"]))
    return {"dau": khop or ten, "phu": phu, "ds": [], "dong": dong[:6], "chan": "\n".join(chan), "nong": any(d[0] == "do" for d in dong)}
