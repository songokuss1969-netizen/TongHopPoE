"""Pickup Helper: tự đưa chuột tới từng món dưới đất và bấm nhặt, khi đang giữ phím hoặc sau khi nhấn phím để bật.

Chỉ nhặt món vừa có nhãn đang hiện trong game (tức loot filter không ẩn) vừa khớp cài đặt của người dùng.
Lọc theo giá thì dùng chung bảng giá với Loot Value (tui_gia.py), Loot Value tắt vẫn có giá.
Mốc lấy từ GameOffsets của bản GameHelper đi kèm trên máy, cách tìm nhãn theo plugin LootValue của nó.
CHƯA xác minh với game đang chạy: MOC_NHAT và NHAN. Game cập nhật làm lệch mốc thì sửa ở đó.
"""
import ctypes, math, re, struct, threading, time

from tui_flask import MOC, chu, so, thanh_phan
from tui_phim import GIU as PHIM, o_phim
from tui_wisp import O

MOC_NHAT = {
    "chuot": (752, 1008, 168),                 # InGameState > chỗ giữ đối tượng dưới chuột > đối tượng
    "ui": 776, "ui_con": 16, "ui_cha": 184, "ui_co": 360,
    "bang": ((1808,), (1816,), (1992, 0), (1912, 0), (1968,), (1976,), (2440, 0), (1904, 2)),      # trái, phải, bản đồ, cây atlas, hai bảng cắt gem, Sekhemas, cây passive
    "bang_con": ((64, 0), (114, 20, 6, 1)),    # Temple Console, Currency Exchange: đi theo số thứ tự con
    "mon": 40, "ten": 16, "ten_chu": 48, "ma": 24, "so": 24, "do_hiem": 148, "hinh": 40,
}
NHAN = {"vt": 256, "lech": 264, "phong": 280, "kieu": 370, "kt": 624, "chu": (856, 1168), "bo": (1808, 1816, 1640)}      # bo: túi, rương, chat
HIEM = ("Normal", "Magic", "Rare", "Unique")
NHOM = ("Amulets", "Armours", "Belts", "Breach", "Currency", "Djinn Barya (Trial of Sekhemas)", "Expedition", "Flasks", "Gems", "Jewels",
        "Quivers", "Rings", "SoulCores", "Tablets", "Ultimatum (Chaos Trials)", "Waystones", "Weapons")
DOI_NHOM = {"toweraugment": "Tablets", "brequel": "Breach", "ultimatum": "Ultimatum (Chaos Trials)", "sanctum": "Djinn Barya (Trial of Sekhemas)"}
NHOM_GOC = ("Currency", "Gems", "Tablets", "Waystones", "SoulCores", "Djinn Barya (Trial of Sekhemas)", "Ultimatum (Chaos Trials)", "Breach", "Jewels")
TEN_MA = {v: k for k, v in PHIM.items()}
SO = {"xa": ("Xa nhất", 50, 0, 300, 10, " ô"), "cho": ("Chờ trước khi bấm", 80, 0, 500, 10, " ms"),
      "nghi": ("Nghỉ giữa hai món", 120, 20, 500, 20, " ms"), "lai": ("Chờ rồi bấm lại cùng món", 600, 100, 2000, 100, " ms")}
SO_MON, SO_NHOM = 300, 60
DON_GIA, GIA_MAX = {"chaos": "Chaos", "div": "Divine"}, 100000
HONG = 2                                                   # chế độ bật tắt: chừng này món liền không nhặt được thì tự tắt, như khi túi đầy


def chuoi(v, n=100):
    return v.strip()[:n] if isinstance(v, str) and v.strip().isprintable() else ""


def cau_hinh(q=None):
    """Luôn trả đủ khóa với giá trị dùng được."""
    q = q if isinstance(q, dict) else {}
    co = lambda k, goc: q[k] if isinstance(q.get(k), bool) else goc
    r = {"chan": co("chan", True), "debug": co("debug", False), "bat_tat": co("bat_tat", False), "loc_gia": co("loc_gia", False),
         "gia_tu": so(q.get("gia_tu"), 1, 0, GIA_MAX, False), "gia_dv": q["gia_dv"] if q.get("gia_dv") in tuple(DON_GIA) else "chaos"}
    for k, goc in (("giu", "F5"), ("them", "Insert")):
        r[k] = q[k] if isinstance(q.get(k), str) and q[k] in PHIM else goc
    if r["giu"] == r["them"]:
        r["them"] = "Insert" if r["giu"] != "Insert" else "F5"
    r.update({k: so(q.get(k), goc, a, b) for k, (_, goc, a, b, _, _) in SO.items()})
    r["hiem"] = [k for k in HIEM if isinstance(q.get("hiem"), list) and k in q["hiem"]]
    for k, goc in (("biet", ()), ("nhom", NHOM_GOC)):
        r[k] = list(dict.fromkeys(filter(None, map(chuoi, q[k] if isinstance(q.get(k), list) else goc))))[:SO_NHOM]
    r["biet"] = [k for k in r["biet"] if k not in NHOM]
    ds = q.get("mon") if isinstance(q.get("mon"), dict) else {}
    r["mon"] = {chuoi(k, 200): chuoi(v) or chuoi(k, 200) for k, v in list(ds.items())[:SO_MON] if chuoi(k, 200)}
    return r


def them(cfg, x):
    """Thêm món vào whitelist hoặc ghi nhớ một nhóm mới gặp. Server gọi khi overlay báo."""
    cfg = cau_hinh(cfg)
    if chuoi(x.get("ma"), 200):
        cfg["mon"][chuoi(x["ma"], 200)] = chuoi(x.get("ten"))
    if chuoi(x.get("nhom")):
        cfg["biet"].append(chuoi(x["nhom"]))
    return cau_hinh(cfg)


# ---------- quyết định ----------

def nhom_cua(duong):
    """Nhóm của món theo đường dẫn gốc trong game."""
    if not duong.startswith("Metadata/Items/"):
        return ""
    t = duong[15:].split("/")[0]
    return DOI_NHOM.get(t.lower(), t)


def vi_sao_nhat(mon, cfg):
    """Lý do nên nhặt, hoặc chuỗi rỗng. Mã gốc và tên nhóm không phân biệt hoa thường."""
    if mon["ma"] and mon["ma"].lower() in {k.lower() for k in cfg["mon"]}:
        return "whitelist"
    if mon["nhom"] and mon["nhom"].lower() in {k.lower() for k in cfg["nhom"]}:
        return "nhóm " + mon["nhom"]
    if 0 <= mon["hiem"] < 4 and HIEM[mon["hiem"]] in cfg["hiem"]:
        return "độ hiếm " + HIEM[mon["hiem"]]
    return ""


def gia_chong(mon, gia, nhan=None):
    """Giá cả chồng tính bằng Exalted, 0 là chưa có giá. gia là lớp Gia của tui_gia.py.
    nhan: chữ trên nhãn, cần cho món mà giá tùy theo cấp ghi trên nhãn, như Uncut Skill Gem (Level 19). Không đưa nhãn thì lấy cấp đắt nhất."""
    from tui_gia import doc_nhan, khoa
    ex = gia.cua(mon)[1]
    if not ex and mon["hiem"] not in (1, 2, 3):
        k = khoa(mon["ten"])
        t = khoa(doc_nhan(nhan)[0]) if nhan is not None else ""
        ex = gia.cao(k) if nhan is None else gia.ban.get(t, 0) if k and t.startswith(k) else 0
    return ex * mon["so"]


def chu_gia(cfg):
    from tui_so import chu_so
    return "%s %s" % (chu_so(cfg["gia_tu"]), DON_GIA[cfg["gia_dv"]])


def ly_do(mon, cfg, gia, nhan=None):
    """Như vi_sao_nhat, nhưng đang lọc theo giá thì chỉ xét giá."""
    if not cfg["loc_gia"]:
        return vi_sao_nhat(mon, cfg)
    ex = gia_chong(mon, gia, nhan)
    return "giá " + gia.chu(ex, "tu_doi") if ex and ex >= gia.muc({"dvm": cfg["gia_dv"], "tu": cfg["gia_tu"]}, "tu") else ""


def go_duoc(ten):
    """Phím gõ ra được chữ: đang gõ chat thì không tính."""
    return len(ten) == 1 or ten in ("Space", "Shift") or ten.startswith("Num ")


def khop_ten(chu_nhan, ten):
    """Tên món có trong chữ của một nhãn, hoặc chuỗi rỗng. Nhãn có thể kèm số lượng, tên riêng hay chữ Superior. Tên dài xét trước."""
    chu_nhan = chu_nhan.lower()
    if len(chu_nhan) <= 160:
        for t in sorted(ten, key=len, reverse=True):
            if t.lower() in chu_nhan and re.search(r"(?<!\w)%s(?!\w)" % re.escape(t.lower()), chu_nhan):
                return t
    return ""


class Nham:
    """Nhắm từng nhãn: đưa chuột tới, chờ game nhận món, bấm, chờ nhãn mất rồi sang món kế. Giờ tính bằng giây."""
    LAN = 5            # bấm chừng này lần mà nhãn còn nguyên thì bỏ qua một lúc, như khi túi đầy

    def __init__(self):
        self.dau()

    def dau(self):
        """Quên hết, như lúc mới bấm phím."""
        self.bo, self.nghi, self.chu, self.hong = {}, 0, "", 0      # hong: số món liền nhau bấm mãi không được
        self.tha()

    def tha(self):
        self.p, self.lan, self.toi, self.luc = None, 0, None, -math.inf

    def bo_qua(self, gio, lau, chu):
        self.bo[self.p], self.chu = gio + lau, chu
        self.tha()

    def chon(self, ds, gio, w, h):
        """Nhãn gần nhân vật nhất, tính theo giữa màn hình."""
        self.bo = {p: g for p, g in self.bo.items() if g > gio}
        ds = [n for n in ds if n["p"] not in self.bo]
        return min(ds, key=lambda n: math.hypot(n["x"] - w / 2, n["y"] - h / 2), default=None)

    def buoc(self, gio, cfg, w, h, ds, xem, duoi, dua, bam, hop):
        """Một nhịp. ds: nhãn vừa quét. xem(p): nhãn đó lúc này hoặc None. duoi(): món game báo đang nằm dưới chuột.
        dua(x, y) và bam() trả lý do không làm được, rỗng là xong. hop(món, chữ trên nhãn): món khớp bộ lọc."""
        n = None
        if self.p:
            n = xem(self.p)
            if not n:
                if self.lan:
                    self.nghi, self.chu, self.hong = gio + cfg["nghi"] / 1000, "đã nhặt", 0
                    self.tha()
                else:
                    self.bo_qua(gio, 1, "Nhãn vừa biến mất")
                return
        elif gio < self.nghi:
            return
        else:
            n = self.chon(ds, gio, w, h)
            n = n and xem(n["p"])
            if not n:
                return
            self.p = n["p"]
        loi = dua(n["x"], n["y"])
        if loi:
            return self.bo_qua(gio, 2, loi)
        if self.toi is None:
            self.toi, self.chu = gio + cfg["cho"] / 1000, "đang nhặt " + n["ten"]
        if gio < self.toi or gio - self.luc < cfg["lai"] / 1000:
            return
        if self.lan >= self.LAN:
            self.hong += 1
            return self.bo_qua(gio, 5, "Bấm %d lần chưa nhặt được %s, có thể túi đầy" % (self.LAN, n["ten"]))
        mon = duoi()
        if mon:
            khop = hop(mon, n["chu"])
            if not khop or cfg["xa"] and mon["xa"] > cfg["xa"]:      # đúng là món của nhãn này mà không cần nhặt thì lâu sau mới ngó lại
                return self.bo_qua(gio, 30 if not khop and mon["ten"] == n["ten"] else 3, "%s dưới chuột không khớp cài đặt" % (mon["ten"] or "Món"))
        elif gio < self.toi + .15:
            return
        elif not n["chac"] or n["y"] > h * .85:                # game không báo món nào: chỉ bấm khi chữ trên nhãn đã đủ chắc và không sát thanh kỹ năng
            return self.bo_qua(gio, 3, "Chưa chắc nhãn %s là món cần nhặt" % n["ten"])
        loi = bam()
        if loi:
            return self.bo_qua(gio, 2, loi)
        self.lan, self.luc = self.lan + 1, gio


# ---------- đọc ----------

class DocNhat:
    """c là ChiSo của overlay.py."""
    def __init__(self, c):
        self.c, self.giu = c, (None, None)

    def game(self):
        c = self.c
        g = c.ptr(c.goc)
        game = c.ptr(g + 144)
        if not game or c.ptr(c.ptr(g + 24) - 16) != game:
            raise OSError("Chưa vào game")
        return game

    def duong(self, e):
        c = self.c
        t = c.ptr(e + 8) + 8
        return c.doc(c.ptr(t), min(160, c.ptr(t + 16)) * 2).decode("utf-16le", "ignore")

    def tuy(self, ham, thieu):
        try:
            return ham()
        except (OSError, KeyError, struct.error):          # đọc hụt một phần thì dùng giá trị thay, đừng bỏ cả món
            return thieu

    def mon(self, game):
        """Món dưới chuột, hoặc None."""
        c, p = self.c, game
        for o in MOC_NHAT["chuot"]:
            p = c.ptr(p + o)
            if not p:
                return None
        ma, hong = struct.unpack("<IB", c.doc(p + MOC["id"], 5))
        if hong & 1:
            return None
        tp = thanh_phan(c, p)
        mon = c.ptr(tp[b"WorldItem"] + MOC_NHAT["mon"]) if tp.get(b"WorldItem") else 0
        if not mon and not tp.get(b"Base"):
            return None
        khoa = ma or mon or p, mon or p
        if self.giu[0] != khoa or not self.giu[1]["ma"]:
            self.giu = khoa, self.mot_mon(mon or p, thanh_phan(c, mon) if mon else tp)
        return {**self.giu[1], "khoa": khoa, "xa": self.tuy(lambda: self.cach(game, tp), 0)}

    def cach(self, game, tp):
        """Số ô từ nhân vật tới món."""
        c = self.c
        nv = c.ptr(c.ptr(game + MOC["khu"]) + MOC["nhan_vat"])
        (x, y), (u, v) = (struct.unpack("<ff", c.doc(r + MOC["vi_tri"], 8)) for r in (thanh_phan(c, nv)[b"Render"], tp[b"Render"]))
        xa = math.hypot(x - u, y - v) / O
        if not xa < 1e6:
            raise OSError("Vị trí chưa hợp lệ")
        return int(xa)

    def chat(self, game):
        """Ô chat đang mở. Cùng mốc với ChiSo.lay."""
        c = self.c
        return bool(c.ptr(c.ptr(c.ptr(game + MOC_NHAT["ui"]) + 1640) + 360) & 1 << 18)

    def mot_mon(self, e, tp):
        c, M = self.c, MOC_NHAT
        duong = self.tuy(lambda: self.duong(e), "")
        ma = ten = ""
        if tp.get(b"Base"):
            ma = self.tuy(lambda: chu(c, c.ptr(c.ptr(tp[b"Base"] + M["ma"]))), "")
            ten = self.tuy(lambda: chu(c, c.ptr(c.ptr(tp[b"Base"] + M["ten"]) + M["ten_chu"])), "")
        so_mon = self.tuy(lambda: struct.unpack("<i", c.doc(tp[b"Stack"] + M["so"], 4))[0], 1) if tp.get(b"Stack") else 1
        hiem = self.tuy(lambda: struct.unpack("<i", c.doc(tp[b"Mods"] + M["do_hiem"], 4))[0], -1) if tp.get(b"Mods") else 0
        r = {"ma": ma, "ten": ten or ma, "duong": duong, "nhom": nhom_cua(duong), "hiem": hiem, "so": max(1, so_mon)}
        if hiem == 3 and tp.get(b"RenderItem"):               # unique nhận ra giá nhờ hình
            r["hinh"] = self.tuy(lambda: self.duong_hinh(c.ptr(tp[b"RenderItem"] + M["hinh"])), "")
        return r

    def duong_hinh(self, dc):
        """Đường dẫn hình, dài hơn mức chu() của tui_flask đọc được."""
        for n in (400, 200, 100):
            b = self.tuy(lambda: self.c.doc(dc, n), b"")
            if b:
                t = b.decode("utf-16le", "ignore").split("\0")
                return t[0] if len(t) > 1 and t[0].isprintable() else ""
        return ""

    def hien(self, p):
        """Một khung giao diện đang hiện: nó và mọi khung cha đều bật cờ hiện."""
        c, M = self.c, MOC_NHAT
        for _ in range(64):
            if c.ptr(p + 8) != p or not c.ptr(p + M["ui_co"]) & 2048:
                return False
            p = c.ptr(p + M["ui_cha"])
            if not p:
                return True
        return False

    def con(self, p, ds):
        c = self.c
        for i in ds:
            dau, cuoi = struct.unpack("<QQ", c.doc(p + MOC_NHAT["ui_con"], 16))
            if not dau or i * 8 >= cuoi - dau:
                return 0
            p = c.ptr(dau + i * 8)
            if not p:
                return 0
        return p

    def bang_lon(self, game):
        """Có bảng lớn nào đang mở không."""
        c = self.c
        ui = c.ptr(game + MOC_NHAT["ui"])
        if not ui or c.ptr(ui + 8) != ui:
            raise OSError("Chưa có giao diện")
        for dau, *ds in MOC_NHAT["bang"]:
            if self.tuy(lambda: (p := c.ptr(ui + dau)) and (p := self.con(p, ds)) and self.hien(p), False):
                return True
        return any(self.tuy(lambda: (p := self.con(ui, ds)) and self.hien(p), False) for ds in MOC_NHAT["bang_con"])



class DocNhan:
    """Đồ đang nằm dưới đất và nhãn của chúng trên màn hình. bo là DocNhat."""
    def __init__(self, bo):
        self.bo, self.c, self.cache, self.khu, self.nhanh, self.hen = bo, bo.c, {}, None, [], 0

    def mot(self, e):
        """(món, Render) khi đối tượng là món dưới đất."""
        c, bo = self.c, self.bo
        if "WorldItem" not in bo.duong(e):
            return None
        tp = thanh_phan(c, e)
        mon = c.ptr(tp[b"WorldItem"] + MOC_NHAT["mon"])
        return bo.mot_mon(mon, thanh_phan(c, mon)), tp[b"Render"]

    def do(self, game):
        """[món], mỗi món kèm số ô tới nhân vật."""
        c = self.c
        khu = c.ptr(game + MOC["khu"])
        nv = c.ptr(khu + MOC["nhan_vat"])
        if self.khu != (khu, nv):
            self.cache, self.khu, self.nhanh, self.hen = {}, (khu, nv), [], 0
        x, y = struct.unpack("<ff", c.doc(thanh_phan(c, nv)[b"Render"] + MOC["vi_tri"], 8))
        h, n = struct.unpack("<QI", c.doc(khu + MOC["doi_tuong"], 12))
        if not 0 < n <= 8192:
            raise OSError("Chưa có đối tượng")
        todo, da, moi, ra = [c.ptr(h + 8)], {h}, {}, []
        while todo and len(da) <= n + 8:
            p = todo.pop()
            if p in da:
                continue
            da.add(p)
            try:
                l, r, i, e = struct.unpack("<Q8xQ8xI4xQ", c.doc(p, 48))
                todo += l, r
                if not e or e == nv:
                    continue
                k = i, e
                m = self.cache[k] if k in self.cache else self.mot(e)
                moi[k] = m
                if not m or c.doc(e + MOC["id"] + 4, 1)[0] & 1:
                    continue
                u, v = struct.unpack("<ff", c.doc(m[1] + MOC["vi_tri"], 8))
                xa = math.hypot(x - u, y - v) / O
                if xa < 1e6 and m[0]["ten"]:
                    ra.append({**m[0], "xa": int(xa)})
            except (OSError, KeyError, struct.error):
                continue
        self.cache = moi
        return ra

    def khoi(self, p):
        """Dữ liệu của một khung giao diện đang hiện, hoặc None."""
        b = b""
        for n in (1200, 640):                                 # khung nhỏ nằm sát cuối vùng nhớ thì đọc ngắn lại
            b = self.bo.tuy(lambda: self.c.doc(p, n), b"")
            if b:
                break
        if not b or struct.unpack_from("<Q", b, 8)[0] != p or not struct.unpack_from("<I", b, MOC_NHAT["ui_co"])[0] & 2048:
            return None
        return b

    def chu(self, b, p):
        for o in NHAN["chu"]:
            if len(b) < o + 32:
                continue
            dc, _, dai, le, cho, le2 = struct.unpack_from("<QQiiii", b, o)
            if le or le2 or not 0 < dai <= 2048 or cho < dai:
                continue
            s = b[o:o + dai * 2] if cho < 8 else self.bo.tuy(lambda: self.c.doc(dc, dai * 2), b"")
            s = s.decode("utf-16le", "ignore").split("\0")[0].strip()
            if s:
                return s
        return ""

    def quet(self, game, ten, gio):
        """{địa chỉ khung: tên món} của mọi nhãn đang hiện có tên trong ten. Nhớ nhánh vừa thấy nhãn để lần sau khỏi duyệt cả giao diện."""
        c, M = self.c, MOC_NHAT
        ui = c.ptr(game + M["ui"])
        if not ui or c.ptr(ui + 8) != ui:
            raise OSError("Chưa có giao diện")
        du = gio >= self.hen
        da = {self.bo.tuy(lambda: c.ptr(ui + o), 0) for o in NHAN["bo"]}
        hang = [(p, p) for p in (self.con(c.doc(ui, 40)) if du else self.nhanh)]
        ra, nhanh = {}, []
        for p, goc in hang:
            if p in da or len(da) > 20000:
                continue
            da.add(p)
            b = self.khoi(p)
            if not b:
                continue
            t = self.chu(b, p)
            k = t and khop_ten(t, ten)
            if k:
                ra[p] = k
                if goc not in nhanh:
                    nhanh.append(goc)
            hang += [(q, goc) for q in self.con(b)]
        if du:
            self.nhanh, self.hen = nhanh, gio + (1 if nhanh else .3)
        return ra

    def con(self, b):
        dau, cuoi = struct.unpack_from("<QQ", b, MOC_NHAT["ui_con"])
        dai = cuoi - dau
        if not dau or not 0 < dai <= 8 * 8192 or dai % 8:
            return []
        return [p for p, in struct.iter_unpack("<Q", self.bo.tuy(lambda: self.c.doc(dau, dai), b"")) if p]

    def ti_le(self, b, w, h):
        k, s = b[NHAN["kieu"]], struct.unpack_from("<f", b, NHAN["phong"])[0]
        x, y = w / 2560, h / 1600
        a, b = {1: (x, x), 2: (y, y), 3: (x, y)}.get(k, (1, 1))
        return a * s, b * s

    def o(self, p, w, h, sau=0):
        """(x, y, rộng, cao) theo điểm ảnh trong cửa sổ game, hoặc None khi khung hay một khung cha đang ẩn."""
        b = self.khoi(p) if sau < 64 else None
        if not b:
            return None
        sx, sy = self.ti_le(b, w, h)
        x, y = struct.unpack_from("<ff", b, NHAN["vt"])
        x, y = x * sx, y * sy
        cha = struct.unpack_from("<Q", b, MOC_NHAT["ui_cha"])[0]
        if cha:
            g = self.o(cha, w, h, sau + 1)
            if not g:
                return None
            x, y = x + g[0], y + g[1]
            if struct.unpack_from("<I", b, MOC_NHAT["ui_co"])[0] & 1024:
                x, y = x + g[4], y + g[5]
        u, v = struct.unpack_from("<ff", b, NHAN["lech"])
        rong, cao = struct.unpack_from("<ff", b, NHAN["kt"])
        r = x, y, rong * sx, cao * sy, u * sx, v * sy
        return r if all(abs(i) < 1e6 for i in r) else None

    def nhan(self, p, ten, w, h):
        """Nhãn lúc này: giữa nhãn, tên món và chữ trên nhãn. None khi đã mất, đổi chữ, hay tâm nằm sát mép màn hình."""
        b = self.khoi(p)
        dong = self.chu(b, p) if b else ""
        t = dong and khop_ten(dong, ten)
        g = t and self.o(p, w, h)
        if not g or not 0 < g[2] < w * .6 or not 4 < g[3] < h * .2:
            return None
        x, y = g[0] + g[2] / 2, g[1] + g[3] / 2
        if not (8 < x < w - 8 and 8 < y < h - 8):
            return None
        return {"p": p, "ten": t, "x": round(x), "y": round(y), "chu": dong}


# ---------- chạy trong overlay ----------

class Chuot:
    """Đọc phím và bấm chuột trái. m là Man của tui_may.py. ma ở dua và bam: mã phím phải còn đang giữ, hoặc hàm cho biết còn được làm tiếp."""
    def __init__(self, m):
        self.m, u, w = m, m.u, m.w
        u.GetAsyncKeyState.argtypes, u.GetAsyncKeyState.restype = [ctypes.c_int], ctypes.c_short
        u.GetCursorPos.argtypes = [ctypes.POINTER(w.POINT)]
        u.WindowFromPoint.argtypes, u.WindowFromPoint.restype = [w.POINT], w.HWND
        u.GetAncestor.argtypes, u.GetAncestor.restype = [w.HWND, w.UINT], w.HWND
        u.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
        u.mouse_event.argtypes, u.mouse_event.restype = [w.DWORD, w.DWORD, w.DWORD, w.DWORD, ctypes.c_size_t], None

    def giu(self, ma):
        return bool(self.m.u.GetAsyncKeyState(ma) & 0x8000)

    def con(self, ma):
        return ma() if callable(ma) else self.giu(ma)

    def truoc(self):
        """Cửa sổ game khi đúng nó ở trước mặt. Bảng của overlay đang ở trước thì không tính."""
        from tui_may import TEN
        h = self.m.u.GetForegroundWindow()
        return h if h and self.m.ten(h) == TEN else None

    def dua(self, h, ma, x, y):
        """Đưa chuột tới một điểm trong cửa sổ game. Trả lý do không đưa, rỗng là xong."""
        u, p, kh = self.m.u, self.m.w.POINT(), self.m.khung(h)
        if not kh or self.truoc() != h or not self.con(ma):
            return "Vừa dừng hoặc rời game"
        x, y = kh[0] + x, kh[1] + y
        if u.GetCursorPos(ctypes.byref(p)) and abs(p.x - x) < 2 and abs(p.y - y) < 2:
            return ""
        return "" if u.SetCursorPos(x, y) else "Windows không cho đưa chuột"

    def bam(self, h, ma):
        """Bấm một lần tại chỗ chuột đang đứng. Trả lý do không bấm, rỗng là đã bấm."""
        u, p = self.m.u, self.m.w.POINT()
        kh = self.m.khung(h)
        if not kh or not u.GetCursorPos(ctypes.byref(p)) or not (kh[0] <= p.x < kh[0] + kh[2] and kh[1] <= p.y < kh[1] + kh[3]):
            return "Chuột đang ở ngoài cửa sổ game"
        tren = u.GetAncestor(u.WindowFromPoint(p), 2)
        if tren != h:                                                 # bấm lúc này là bấm vào cửa sổ kia, như khung của overlay
            return ("Có cửa sổ khác che món này: " + (self.m.ten(tren) if tren else "")).rstrip(": ")
        if self.truoc() != h or not self.con(ma):
            return "Vừa dừng hoặc rời game"
        u.mouse_event(2, 0, 0, 0, 0)
        try:
            time.sleep(.001)
        finally:
            u.mouse_event(4, 0, 0, 0, 0)
        return ""


class NhatDo:
    """Luồng đọc và khung nhỏ báo trong game. gui là hàm noi của tui_may.py."""
    def __init__(self, lop, gui):
        self.lop, self.may, self.gui = lop, lop.may, gui
        self.cua, self.chu, self.bao, self.chay, self.tam = None, "", ("", 0), False, None
        self.da_ve = None
        self.quanh = ((), {}, {}, 0)
        self.dang, self.go_chat = False, False                # dang: chế độ bật tắt đang bật. go_chat: đang gõ chat bằng phím ra chữ
        lop.r.after(200, self.nhip)

    def bat(self):
        d = self.may.dat
        return d.get("hien", True) and (d.get("plugin") or {}).get("nhat", False)

    def cfg(self):
        """Cài đặt đã soát, chỉ soát lại khi server gửi bản khác."""
        q = self.may.dat.get("nhat_cfg")
        if self.tam is None or self.tam[0] is not q:
            self.tam = q, cau_hinh(q)
        return self.tam[1]

    def gia(self, gio):
        """Bảng giá của Loot Value. Nó tự hỏi server, kể cả khi Loot Value đang tắt."""
        return self.lop.gia.gia(gio)

    def tat(self, vi=""):
        """Tắt chế độ bật tắt và báo trong game."""
        if self.dang:
            self.dang = False
            self.bao = "Pickup Helper: ĐÃ TẮT" + (", " + vi if vi else ""), time.monotonic() + (5 if vi else 1.5)

    def xem_phim(self, chuot, cu):
        """Chế độ bật tắt: nhấn phím là đổi. cu: lần trước phím đã nhấn xuống rồi. Trả trạng thái phím lúc này."""
        cfg = self.cfg()
        if not cfg["bat_tat"]:
            self.dang = False
            return True
        if not chuot.truoc():
            self.tat("vì rời cửa sổ game")
            return True
        nay = chuot.giu(PHIM[cfg["giu"]])
        if nay and not cu and not self.go_chat:
            if self.dang:
                self.tat()
            else:
                self.bao, self.dang = ("", 0), True
        return nay

    def canh_phim(self, chuot, ngung):
        """Luồng riêng chỉ xem phím, để lúc đang đọc bộ nhớ vẫn dừng được ngay."""
        cu = True
        while not ngung.wait(.01 if self.cfg()["bat_tat"] else .1):
            cu = self.xem_phim(chuot, cu)

    def nho(self, **x):
        self.may.dat["nhat_cfg"] = them(self.may.dat.get("nhat_cfg"), x)      # dùng ngay, không chờ server gửi lại
        self.gui(su="nhat_them", **x)

    def luot(self, bo, chuot, nham, h, gio):
        """Một vòng: thêm whitelist nếu bấm phím thêm, tìm và nhặt đồ nếu đang giữ phím hoặc đang bật. Trả True khi cần chạy vòng kế ngay."""
        cfg = self.cfg()
        bat_tat = cfg["bat_tat"]
        ma = (lambda: self.dang) if bat_tat else PHIM[cfg["giu"]]
        giu = self.dang if bat_tat else chuot.giu(ma)
        dau = "Pickup Helper: " + ("ĐANG BẬT, nhấn %s để tắt\n" % cfg["giu"] if bat_tat and giu else "")
        try:
            game = bo.game()
        except OSError:
            self.chu = dau + "chưa đọc được game, chưa vào nhân vật hoặc game vừa cập nhật" if giu or cfg["debug"] else ""
            nham.tha()
            return giu
        self.go_chat = bool(bat_tat and go_duoc(cfg["giu"]) and bo.tuy(lambda: bo.chat(game), False))
        gia = self.gia(gio) if cfg["loc_gia"] else None
        doc_mon = lambda: bo.tuy(lambda: bo.mon(game), None)
        phim = chuot.giu(PHIM[cfg["them"]])
        mon = doc_mon() if cfg["debug"] or phim and not self.da_them else None
        if phim and not self.da_them:
            if mon and mon["ma"]:
                day = len(cfg["mon"]) >= SO_MON and mon["ma"] not in cfg["mon"]
                if not day:
                    self.nho(ma=mon["ma"], ten=mon["ten"])
                self.bao = "Whitelist đã đủ %d món, xóa bớt rồi thêm." % SO_MON if day else "Đã thêm vào whitelist: " + mon["ten"], gio + 2.5
            else:
                self.bao = "Chuột không nằm trên món nào nên chưa thêm được", gio + 2.5
        self.da_them = phim
        vi = ""
        if giu:
            vi = self.nhat(bo, chuot, nham, h, gio, cfg, game, ma, doc_mon, gia)
            if bat_tat and nham.hong >= HONG:
                self.tat("%d món liền không nhặt được, có thể túi đầy" % HONG)
                giu, vi = False, ""
        else:
            nham.dau()
            self.quanh = (), {}, {}, 0
        self.chu = "\n".join(filter(None, (dau + vi if vi else "", self.mo_ta(mon, cfg, gia) if cfg["debug"] else "")))
        return bool(giu and (not bat_tat or nham.p))

    def nhat(self, bo, chuot, nham, h, gio, cfg, game, ma, doc_mon, gia):
        """Phần chạy khi đang giữ phím hoặc đang bật. Trả một câu hiện trong game."""
        bat_tat = cfg["bat_tat"]
        if getattr(self.may, "cat_dang", None) is not None:
            nham.tha()
            return "đang cất đồ vào Stash nên tạm nghỉ"
        if getattr(self.may, "link_ngam", False):              # Flame Link đang mượn chuột
            nham.tha()
            return ""
        if (cfg["chan"] or bat_tat) and bo.tuy(lambda: bo.bang_lon(game), False):
            nham.tha()
            return "đang mở bảng lớn nên " + ("tạm nghỉ, đóng bảng là nhặt tiếp" if bat_tat else "không nhặt")
        if (bat_tat or go_duoc(cfg["giu"])) and bo.tuy(lambda: bo.chat(game), False):
            nham.tha()
            return "đang gõ chat nên " + ("tạm nghỉ" if bat_tat else "không nhặt")
        if gia and not gia.he[cfg["gia_dv"]]:
            nham.tha()
            loi = (self.may.dat.get("gia_mon") or {}).get("loi")
            return "chưa có bảng giá nên chưa nhặt. " + (loi or "Đang tải từ poe.ninja")
        kh = chuot.m.khung(h)
        if not kh:
            return "không thấy cửa sổ game"
        w, cao = kh[2:]
        dn = bo.nhan
        mon, nhan, xet, hen = self.quanh
        hop = lambda m, chu=None: ly_do(m, cfg, gia, chu)
        duoc = lambda m, chu=None: hop(m, chu) and not (cfg["xa"] and m["xa"] > cfg["xa"])
        if gio >= hen:
            mon = dn.do(game)
            for m in mon:
                if m["nhom"] and m["nhom"] not in NHOM and m["nhom"] not in cfg["biet"] and len(cfg["biet"]) < SO_NHOM:
                    self.nho(nhom=m["nhom"])
                    cfg = self.cfg()
            ten = {m["ten"] for m in mon if duoc(m)}
            nhan = dn.quet(game, {m["ten"] for m in mon}, gio) if ten else {}      # khớp với mọi tên, để "Orb" không nhận nhầm nhãn của món tên dài hơn
            nhan = {p: t for p, t in nhan.items() if t in ten}
            xet = {}
            self.quanh = mon, nhan, xet, gio + (.25 if bat_tat and not nhan else .15)
        tat_ca = {m["ten"] for m in mon}

        def xem(p):
            """Nhãn lúc này. duoc: có món đáng nhặt mang nhãn này. chac: mọi món có thể mang nhãn này đều đáng nhặt."""
            n = dn.nhan(p, tat_ca, w, cao)
            if not n or n["ten"] != nhan.get(p, n["ten"]):
                return None
            k = n["ten"], n["chu"]
            if k not in xet:
                cung = [m for m in mon if m["ten"] == n["ten"]]
                sl = re.match(r"(\d{1,6})\s*x\s", n["chu"], re.I)      # nhãn ghi số lượng thì chỉ xét chồng đúng số đó
                cung = sl and [m for m in cung if m["so"] == int(sl[1])] or cung
                kq = [bool(duoc(m, n["chu"])) for m in cung]
                xet[k] = any(kq), all(kq)
            n["duoc"], n["chac"] = xet[k]
            return n
        ds = [] if nham.p else [n for n in map(xem, nhan) if n and n["duoc"]]
        nham.buoc(gio, cfg, w, cao, ds, xem, doc_mon, lambda x, y: chuot.dua(h, ma, x, y), lambda: chuot.bam(h, ma), hop)
        if nham.p or ds:
            return nham.chu
        if nhan and nham.bo:
            return nham.chu
        if not mon:
            return "không có món nào dưới đất quanh đây"
        if gia and not any(map(hop, mon)):
            thieu = sum(not gia_chong(m, gia) for m in mon)
            return "%d món quanh đây, không món nào từ %s trở lên" % (len(mon), chu_gia(cfg)) + (" (%d món chưa có giá)" % thieu if thieu else "")
        if not any(map(hop, mon)):
            return "%d món quanh đây đều không có trong Bộ lọc của plugin" % len(mon)
        if not any(map(duoc, mon)):
            return "món cần nhặt ở xa hơn %d ô" % cfg["xa"]
        return "có món khớp nhưng không thấy nhãn: loot filter đang ẩn, hoặc nhãn ngoài màn hình"

    def mo_ta(self, mon, cfg, gia):
        """Khung gỡ lỗi."""
        ds, nhan = self.quanh[:2]
        dau = "Dưới đất: %d món • khớp Bộ lọc: %d • nhãn thấy: %d" % (len(ds), sum(bool(ly_do(m, cfg, gia)) for m in ds), len(nhan))
        if gia:
            dau += "\nBảng giá: %d món • chỉ nhặt từ %s" % (len(gia.ban), chu_gia(cfg))
        if not mon:
            return dau + "\nChuột không nằm trên món nào"
        return "%s\n%s x%d\nMã: %s\nĐường dẫn: %s\nNhóm: %s • Độ hiếm: %s • Xa: %d ô\nBộ lọc: %s" % (
            dau, mon["ten"] or "?", mon["so"], mon["ma"] or "?", mon["duong"] or "?", mon["nhom"] or "?", HIEM[mon["hiem"]] if 0 <= mon["hiem"] < 4 else "?", mon["xa"],
            ly_do(mon, cfg, gia) or "không khớp") + ("\nGiá cả chồng: %s" % (gia.chu(x, "tu_doi") if (x := gia_chong(mon, gia)) else "chưa có") if gia else "")

    def doc(self):
        from overlay import ChiSo
        m, c, bo, nham = self.may.m, None, None, Nham()
        chuot, self.da_them = Chuot(m), True
        self.dang, self.go_chat, ngung = False, False, threading.Event()
        canh = threading.Thread(target=self.canh_phim, args=(chuot, ngung), daemon=True)
        canh.start()
        try:
            while self.bat():
                nghi = .2
                try:
                    h = chuot.truoc()
                    if not h:
                        nham.tha()
                        self.chu = ""
                    else:
                        pid = m.w.DWORD()
                        m.u.GetWindowThreadProcessId(h, ctypes.byref(pid))
                        if not c or c.pid != pid.value:
                            if c:
                                c.dong()
                                c = None
                            c = ChiSo(pid.value)
                            bo = DocNhat(c)
                            bo.nhan = DocNhan(bo)
                        nghi = .01 if self.luot(bo, chuot, nham, h, time.monotonic()) else .05
                except Exception as e:            # lỗi lạ cũng phải hiện ra, đừng để luồng chết lặng
                    nham.tha()
                    self.chu = "Pickup Helper: " + (str(e) or type(e).__name__)
                    nghi = .2 if c else 3
                time.sleep(nghi)
        finally:
            ngung.set()
            canh.join()                                       # hai luồng cùng xem phím thì một lần nhấn thành hai
            self.dang = False
            if c:
                c.dong()
            self.chu, self.chay = "", False

    def nhip(self):
        try:
            if self.bat() and not self.chay:
                self.chay = True
                threading.Thread(target=self.doc, daemon=True).start()
            self.ve()
        finally:
            self.lop.r.after(100, self.nhip)

    def ve(self):
        t, kh = "", None
        if self.bat():
            kh = self.may.m.truoc() and self.may.m.khung(self.may.m.truoc())
            t = self.bao[0] if time.monotonic() < self.bao[1] else self.chu
        if not kh or not t:
            if self.cua and self.cua.state() != "withdrawn":
                self.cua.withdraw()
            return
        if not self.cua:
            tk = self.lop.tk
            c = self.cua = tk.Toplevel(self.lop.r, bg="#12161a")
            c.withdraw()
            c.overrideredirect(True)
            c.attributes("-topmost", True, "-alpha", .9)
            self.nhan = tk.Label(c, bg="#12161a", fg="#f0e6d2", font=("Segoe UI", -13), justify="left", padx=10, pady=6, wraplength=420)
            self.nhan.pack()
            c.update_idletasks()
            u = self.may.m.u
            k = self.lop.chinh.kieu_cua(c)
            u.SetWindowLongW(k, -20, u.GetWindowLongW(k, -20) | 0x20)
        mau = "#7fe08a" if self.dang else "#f0e6d2"           # xanh lá: chế độ bật tắt đang bật
        if (t, mau) != self.da_ve:
            self.da_ve = t, mau
            self.nhan.configure(text=t, fg=mau)
        self.cua.update_idletasks()
        x, y, w, h = kh
        self.cua.geometry("%+d%+d" % (x + (w - self.cua.winfo_reqwidth()) // 2, y + round(h * .72)))
        if self.cua.state() == "withdrawn":
            self.cua.deiconify()


# ---------- trang cài đặt ----------

def luu_phim(b, khoa, ten):
    """Lưu phím vừa nhấn, trả lý do nếu phím đó đang dùng cho việc kia."""
    cfg = cau_hinh(b.d.get("nhat_cfg"))
    if ten == cfg["them" if khoa == "giu" else "giu"]:
        return "%s đang dùng cho việc kia. Nhấn phím khác." % ten
    b.dat(nhat_cfg={**cfg, khoa: ten})
    return ""


def cai_dat(b, than, L, N, hang, px, d):
    cfg = cau_hinh(d.get("nhat_cfg"))
    dat = lambda **k: b.dat(nhat_cfg={**cau_hinh(b.d.get("nhat_cfg")), **k})
    the = getattr(b, "the_nhat", "chung")
    h = hang()
    for ma, ten in (("chung", "Chung"), ("loc", "Bộ lọc"), ("mon", "Whitelist (%d)" % len(cfg["mon"]))):
        N(h, ten, lambda ma=ma: b.__dict__.update(the_nhat=ma, trang=0, xoa=None, o=""), the == ma).pack(side="left", padx=(0, px(5)))
    if the == "chung":
        bat_tat = cfg["bat_tat"]
        L(than, "Tool tự đưa chuột tới từng món dưới đất rồi bấm nhặt, món gần trước. Chỉ nhặt món mà loot filter của bạn đang hiện và khớp Bộ lọc ở đây. Không nhặt thì dòng chữ trong game cho biết lý do.", "#adbac4", 12, wraplength=px(405)).pack(anchor="w", pady=px(4))
        h = hang()
        L(h, "Cách dùng phím", width=20, anchor="w").pack(side="left")
        for v, ten in ((False, "Giữ để nhặt"), (True, "Nhấn để bật / tắt")):
            N(h, ten, lambda v=v: dat(bat_tat=v), bat_tat == v).pack(side="left", padx=(0, px(4)))
        L(than, "Nhấn một lần là bật, nhấn lần nữa là tắt. Đang bật thì trong game có dòng chữ xanh. Mở bảng lớn hay gõ chat thì tạm nghỉ. Rời cửa sổ game, hoặc %d món liền không nhặt được, thì tự tắt." % HONG if bat_tat else "Giữ phím thì nhặt, thả phím là dừng.",
          "#adbac4", 12, wraplength=px(405)).pack(anchor="w")
        for k, ten in (("giu", "Phím bật / tắt" if bat_tat else "Phím giữ để nhặt"), ("them", "Phím thêm món dưới chuột")):
            h = hang()
            L(h, ten, width=20, anchor="w").pack(side="left")
            o_phim(h, "nhat:" + k, cfg[k], lambda v, k=k: luu_phim(b, k, v), "giu", False, nen=than.cget("bg")).f.pack(side="left")
        L(than, "Bấm vào ô rồi nhấn phím muốn dùng, hoặc nút bên của chuột.", "#adbac4", 12).pack(anchor="w")
        for k, (ten, _, a, z, _, don) in SO.items():
            h = hang()
            L(h, ten, width=20, anchor="w").pack(side="left")
            b.o_so(h, k, cfg[k], lambda v, k=k: dat(**{k: v}), a, z, don.strip() + (", 0 là không giới hạn" if k == "xa" else ", từ %d tới %d" % (a, z)))
        for k, ten in (("chan", "Không nhặt khi đang mở bảng lớn (túi, rương, bản đồ, cây passive)"),) * (not bat_tat) + (("debug", "Hiện khung gỡ lỗi trong game"),):
            h = hang()
            N(h, "Bật" if cfg[k] else "Tắt", lambda k=k: dat(**{k: not cfg[k]}), cfg[k], width=4).pack(side="left", padx=(0, px(8)))
            L(h, ten).pack(side="left")
        L(than, "Plugin này đọc bộ nhớ của game, tự di và bấm chuột, rủi ro khóa tài khoản cao hơn các plugin khác.", "#ff8f70", 12, wraplength=px(405)).pack(anchor="w", pady=(px(6), 0))
    elif the == "loc":
        h = hang()
        N(h, "Bật" if cfg["loc_gia"] else "Tắt", lambda: dat(loc_gia=not cfg["loc_gia"]), cfg["loc_gia"], width=4).pack(side="left", padx=(0, px(8)))
        L(h, "Chỉ nhặt món đáng giá", "#7fd8c4", 14, True).pack(side="left")
        if cfg["loc_gia"]:
            h = hang()
            L(h, "Giá từ").pack(side="left", padx=(0, px(8)))
            b.o_so(h, "nhat_gia_tu", cfg["gia_tu"], lambda v: dat(gia_tu=v), 0, GIA_MAX, nguyen=False)
            for v, ten in DON_GIA.items():
                N(h, ten, lambda v=v: dat(gia_dv=v), cfg["gia_dv"] == v).pack(side="left", padx=(0, px(4)))
            L(h, "trở lên").pack(side="left", padx=(px(4), 0))
            for t, m in (("Tính giá cả chồng. Ví dụ 5 viên, mỗi viên 1 Chaos, là 5 Chaos.", "#adbac4"),
                         ("Món chưa có giá thì KHÔNG nhặt: đồ trắng, Magic, Rare và mọi thứ poe.ninja không ghi giá.", "#e9c482"),
                         ("Đang lọc theo giá thì Độ hiếm, Nhóm món và Whitelist tạm không dùng. Tắt lọc giá là dùng lại như cũ.", "#adbac4"),
                         ("Giá poe.ninja, cùng bảng với Loot Value, không cần bật Loot Value" + (" • " + d["league"] if d.get("league") else "") + (" • " + d["gia_bao"] if d.get("gia_bao") else "") + ". Đổi league ở Profit map, mục Cài đặt.", "#adbac4")):
                L(than, t, m, 12, wraplength=px(405)).pack(anchor="w", pady=(px(4), 0))
            return
        L(than, "Bật thì gõ mức giá, món rẻ hơn hoặc chưa có giá sẽ không nhặt.", "#adbac4", 12).pack(anchor="w")

        def doi(k, v):
            dat(**{k: [x for x in cfg[k] if x != v] if v in cfg[k] else cfg[k] + [v]})
        for k, ten, ds, cot in (("hiem", "Độ hiếm", HIEM, 4), ("nhom", "Nhóm món", sorted([*NHOM, *cfg["biet"]], key=str.lower), 2)):
            L(than, ten, "#7fd8c4", 14, True).pack(anchor="w", pady=(px(6), px(2)))
            bang = b.tk.Frame(than, bg=than.cget("bg"))
            bang.pack(anchor="w")
            for i, v in enumerate(ds):
                N(bang, v, lambda k=k, v=v: doi(k, v), v in cfg[k], width=9 if cot == 4 else 27).grid(row=i // cot, column=i % cot, padx=px(2), pady=px(2))
        L(than, "Sáng là nhặt. Món khớp một trong các mục là nhặt. Gặp nhóm mới trong game thì tool tự thêm vào đây.", "#adbac4", 12, wraplength=px(405)).pack(anchor="w", pady=(px(4), 0))
    else:
        L(than, "Trong game, rê chuột lên món rồi bấm %s để thêm." % cfg["them"], "#adbac4", 12).pack(anchor="w", pady=px(4))
        if cfg["loc_gia"]:
            L(than, "Đang lọc theo giá nên Whitelist tạm không dùng. Tắt ở trang Bộ lọc.", "#e9c482", 12, wraplength=px(405)).pack(anchor="w")
        ds, moi = sorted(cfg["mon"].items(), key=lambda x: x[1].lower()), 9
        b.trang = max(0, min(b.trang, (len(ds) - 1) // moi))
        for ma, ten in ds[b.trang * moi:b.trang * moi + moi]:
            h = hang()
            N(h, "Xóa", lambda ma=ma: dat(mon={k: v for k, v in cfg["mon"].items() if k != ma}), phu=True).pack(side="right")
            L(h, ten if len(ten) < 46 else ten[:44] + "…").pack(anchor="w")
            L(h, ma if len(ma) < 60 else "…" + ma[-58:], "#7d8b96", 11).pack(anchor="w")
        if len(ds) > moi:
            h = hang()
            N(h, "Trước", lambda: setattr(b, "trang", b.trang - 1)).pack(side="left")
            L(h, "  %d / %d  " % (b.trang + 1, (len(ds) + moi - 1) // moi)).pack(side="left")
            N(h, "Sau", lambda: setattr(b, "trang", b.trang + 1)).pack(side="left")
