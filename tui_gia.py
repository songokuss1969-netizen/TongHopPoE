"""Loot Value: ghi giá cạnh đồ dưới đất, trong Stash, túi đồ, thưởng Ritual và Currency Exchange.

Theo plugin LootValue của GameHelper. Giá do server gửi sang (gia_mon), cùng bảng poe.ninja với Profit map. Chỉ đọc bộ nhớ, không bấm gì.
Mốc lấy từ bản GameHelper đi kèm trên máy. CHƯA xác minh với game đang chạy: MOC_GIA. Game cập nhật làm lệch mốc thì sửa ở đó.
"""
import ctypes, math, re, struct, threading, time

from tui_flask import MOC, so, thanh_phan
from tui_nhat import MOC_NHAT, NHAN, DocNhan, DocNhat
from tui_wisp import DAT, MA_TRAN, NEN, chieu, mau

MOC_GIA = {"mon": 1248, "trai": 1808, "phai": 1816, "ritual": (76, 13), "doi": (114, 20, 6)}      # ritual, doi: đi theo số thứ tự con từ gốc giao diện
DOC_LOI = (OSError, KeyError, IndexError, struct.error)
CHO = (("dat", "Đồ dưới đất", True), ("ruong", "Đồ trong Stash", True), ("tui", "Đồ trong túi", False), ("ritual", "Thưởng Ritual", True), ("doi", "Currency Exchange (đồ bạn đang có)", True))
TICH = (("ten_uni", "Ghi tên unique chưa giám định (nhận theo hình)", True), ("re_an", "Ẩn giá trong các ô khi đang rê vào một món", True), ("debug", "Hiện khung gỡ lỗi trong game", False))
DON = {"chaos": "Chaos", "ex": "Exalted", "div": "Divine"}
SO = {"tu": ("Chỉ hiện từ", 1, 0, 100000), "noi": ("Tô nổi từ", 10, 0, 100000), "co": ("Cỡ chữ dưới đất", 15, 8, 48), "co_noi": ("Cỡ chữ tô nổi", 19, 8, 64),
      "co_o": ("Cỡ chữ trong ô đồ", 13, 8, 32), "mo": ("Độ đậm", 90, 30, 100), "dat_y": ("Dời lên xuống, dưới đất", 0, -50, 50),
      "o_x": ("Dời ngang, trong ô", 3, -50, 50), "o_y": ("Dời lên xuống, trong ô", -2, -50, 50)}
LE = ("tu", "noi")                                            # số lẻ được
MAU = {"mau": ("Màu chữ", "#ffeb8c"), "mau_noi": ("Màu tô nổi", "#66ff66")}


def cau_hinh(q=None):
    """Luôn trả đủ khóa với giá trị dùng được."""
    q = q if isinstance(q, dict) else {}
    r = {k: q[k] if isinstance(q.get(k), bool) else goc for k, _, goc in CHO + TICH + (("dam", "", True),)}
    r["dv"] = q["dv"] if q.get("dv") in ("tu_doi", *DON) else "tu_doi"
    r["dvm"] = q["dvm"] if q.get("dvm") in tuple(DON) else "chaos"
    r.update({k: so(q.get(k), goc, a, b, k not in LE) for k, (_, goc, a, b) in SO.items()})
    r.update({k: mau(q.get(k), goc) for k, (_, goc) in MAU.items()})
    return r


# ---------- giá ----------

def khoa(t):
    return re.sub("[^a-z0-9]+", "", t.lower())


def doc_nhan(t):
    """Chữ trên nhãn ra (tên, số lượng, 0 là nhãn không ghi)."""
    t = t.split("\n")[0].strip()
    m = re.match(r"(\d{1,6})\s*x\s+(.+)", t, re.I)
    n, t = (int(m[1]), m[2]) if m else (0, t)
    return re.sub(r"^Superior\s+", "", t.strip()), n


def ten_hinh(p):
    """Tên tệp hình của món: Art/2DItems/Belts/Uniques/Mageblood.dds ra mageblood."""
    return khoa(re.split(r"[/\\]", p)[-1].rsplit(".", 1)[0])


class Gia:
    """Bảng giá server gửi sang, mọi giá tính bằng Exalted."""
    def __init__(self, q=None):
        q = q if isinstance(q, dict) else {}
        self.ban = {khoa(n): v for n, v in (q.get("ban") or {}).items()}
        self.he = {"ex": 1, "chaos": self.ban.get("chaosorb", 0), "div": q.get("div") or 0}
        self.hinh, self.dau = {}, {}
        for ten, base, ex, hinh in q.get("unique") or []:
            self.hinh.setdefault(ten_hinh(hinh), []).append((ten, khoa(base), ex))

    def mon(self, ten):
        return self.ban.get(khoa(ten), 0)

    def cao(self, k):
        """Giá cao nhất của các món có tên bắt đầu bằng k. Nhãn có thể ghi thêm cấp, như Uncut Skill Gem (Level 19)."""
        if k not in self.dau:
            self.dau[k] = max((v for n, v in self.ban.items() if n.startswith(k)), default=0) if len(k) > 3 else 0
        return self.dau[k]

    def unique(self, hinh, base):
        """(tên, giá) theo hình của món, hoặc None. Đúng base thì lấy giá base đó, không thì lấy giá thấp nhất, như Profit map."""
        k = ten_hinh(hinh)
        ds = k and (self.hinh.get(k) or self.hinh.get(k[3:] if k.startswith("the") else "the" + k))
        if not ds:
            return None
        return min([x for x in ds if x[1] == khoa(base)] or ds, key=lambda x: x[2])[::2]

    def cua(self, m):
        """(tên unique hoặc rỗng, giá một cái) của một món đã đọc. 0 là chưa có giá."""
        u = self.unique(m.get("hinh", ""), m["ten"]) if m["hiem"] == 3 else None
        return u or ("", 0 if m["hiem"] in (1, 2, 3) else self.mon(m["ten"]))

    def muc(self, cfg, k):
        """Mức người dùng đặt, đổi ra Exalted. Chưa biết tỉ giá thì coi như vô cùng, đừng hiện bừa."""
        he = self.he[cfg["dvm"]]
        return cfg[k] * he * .995 if he else math.inf

    def chu(self, ex, dv):
        h = self.he
        if dv == "tu_doi":
            dv = "div" if h["div"] and ex >= h["div"] * .5 else "chaos" if h["chaos"] else "ex"
        v = ex / h[dv] if h[dv] else 0
        t = ("%.0f" if v >= 100 else "%.1f" if v >= .1 else "%.2f") % v
        return (t.rstrip("0").rstrip(".") if "." in t else t).replace(".", ",") + {"chaos": "c", "ex": " ex", "div": " div"}[dv]


# ---------- đọc ----------

class DocGia(DocNhan):
    """Nhãn đồ dưới đất và các ô đồ trên giao diện, kèm giá. bo là DocNhat."""
    NHO = 10                                                  # giữ thông tin một món trong ô bao nhiêu giây trước khi đọc lại

    def __init__(self, bo):
        super().__init__(bo)
        self.tam, self.nho_o, self.cum, self.hen_du, self.mon_o = {}, {}, [], 0, {}

    def moi(self):
        """Bắt đầu một nhịp đọc: trong một nhịp, mỗi khung giao diện chỉ đọc một lần."""
        self.tam, self.nho_o = {}, {}

    def khoi(self, p):
        if p not in self.tam:
            b = b""
            for n in (MOC_GIA["mon"] + 8, 640):
                b = self.bo.tuy(lambda: self.c.doc(p, n), b"")
                if b:
                    break
            hien = b and struct.unpack_from("<Q", b, 8)[0] == p and struct.unpack_from("<I", b, MOC_NHAT["ui_co"])[0] & 2048
            self.tam[p] = b if hien else None
        return self.tam[p]

    def o(self, p, w, h, sau=0):
        if p not in self.nho_o:
            self.nho_o[p] = super().o(p, w, h, sau)
        return self.nho_o[p]

    def ui(self, game):
        ui = self.c.ptr(game + MOC_NHAT["ui"])
        if not ui or self.c.ptr(ui + 8) != ui:
            raise OSError("Chưa có giao diện")
        return ui

    # ----- dưới đất

    def mot(self, e):
        """Như DocNhan.mot, kèm hình của unique và chỗ nằm."""
        c = self.c
        if "WorldItem" not in self.bo.duong(e):
            return None
        tp = thanh_phan(c, e)
        p = c.ptr(tp[b"WorldItem"] + MOC_NHAT["mon"])
        return {**self.bo.mot_mon(p, thanh_phan(c, p)), "r": tp[b"Render"]}, tp[b"Render"]

    def quet_nhan(self, ui, can, gio):
        """[(khung, chữ)] của các nhãn đang hiện mà can(chữ) nhận. Nhớ cụm chứa nhãn để đa số lần quét khỏi duyệt cả giao diện."""
        du = gio >= self.hen_du
        da = {self.bo.tuy(lambda: self.c.ptr(ui + o), 0) for o in NHAN["bo"]}
        hang = [(p, (p,)) for p in (self.con(self.c.doc(ui, 40)) if du else self.cum)]
        ra, cum = [], []
        for p, cha in hang:
            if p in da or len(da) > 20000:
                continue
            da.add(p)
            b = self.khoi(p)
            if not b:
                continue
            t = self.chu(b, p)
            if t and can(t):
                ra.append((p, t))
                if cha[0] not in cum:
                    cum.append(cha[0])
            hang += [(q, (*cha, q)[-4:]) for q in self.con(b)]      # cụm: cách nhãn ba đời
        if du:
            self.cum, self.hen_du = cum, gio + (4 if cum else 1)
        return ra

    def chieu(self, game, ds, w, h):
        """Chỗ của từng món trên màn hình, theo camera."""
        c = self.c
        mt = struct.unpack("<16f", c.doc(c.ptr(game + MOC["the_gioi"]) + MA_TRAN, 64))
        return [chieu(mt, *struct.unpack("<ff", c.doc(m["r"] + MOC["vi_tri"], 8)), struct.unpack("<f", c.doc(m["r"] + DAT, 4))[0], w, h) for m in ds]

    def dat(self, game, gia, cfg, w, h, gio):
        """Nhãn dưới đất đáng hiện giá: [{"p", "t": chữ nhãn, "ex", "ten": tên unique cần ghi, "ngo": chưa chắc}]."""
        ds, tu = [{**m, "k": khoa(m["ten"])} for m in self.do(game)], gia.muc(cfg, "tu")
        for m in ds:
            m["u"], m["ex"] = gia.cua(m)
        self.so_dat = len(ds)
        thuong = [m for m in ds if not m["u"] and m["hiem"] not in (1, 2, 3)]
        uni = [m for m in ds if m["u"]]
        if not any(max(m["ex"], gia.cao(m["k"])) * m["so"] >= tu for m in thuong) and not any(m["ex"] >= tu for m in uni):
            self.cum, self.hen_du = [], 0
            return []
        goc = tuple({m["k"] for m in thuong if len(m["k"]) > 3})
        ten_u, base_u = {khoa(m["u"]): m for m in uni}, {m["k"] for m in uni}

        def can(t):
            k = khoa(doc_nhan(t)[0])
            return k in ten_u or k in base_u or k in gia.ban and k.startswith(goc)
        ra, cho = [], {}
        for p, t in self.quet_nhan(self.ui(game), can, gio):
            ten, sl = doc_nhan(t)
            k = khoa(ten)
            if k in ten_u:
                m = ten_u[k]
                ra.append({"p": p, "t": t, "ex": m["ex"], "ten": "", "ngo": False})
                uni = [x for x in uni if x is not next((y for y in uni if y["u"] == m["u"]), None)]      # đã giám định, khỏi xét lại theo base
            elif k in gia.ban and k not in base_u:
                if not sl:
                    nhom = {m["so"] for m in thuong if k.startswith(m["k"])}
                    sl = nhom.pop() if len(nhom) == 1 else 1
                ra.append({"p": p, "t": t, "ex": gia.ban[k] * sl, "ten": "", "ngo": False})
            else:
                cho.setdefault(k, []).append((p, t))
        for k, nhan in cho.items():                           # unique chưa giám định: nhãn chỉ ghi base
            cung = [m for m in uni if m["k"] == k] + [m for m in ds if m["k"] == k and not m["u"]]
            if len({(m["u"], m["ex"]) for m in cung}) == 1:
                cap = [(n, cung[0], False) for n in nhan]
            else:                                             # lẫn với món khác cùng base: nhãn nào gần món nào hơn thì là của món đó
                try:
                    noi = self.chieu(game, cung, w, h)
                except DOC_LOI:
                    continue
                xa = sorted((math.hypot(g[0] + g[2] / 2 - q[0], g[1] + g[3] / 2 - q[1]), i, j) for i, (p, _) in enumerate(nhan) if (g := self.o(p, w, h))
                            for j, q in enumerate(noi) if q)
                cap, da_i, da_j = [], set(), set()
                for _, i, j in xa:
                    if i not in da_i and j not in da_j:
                        da_i.add(i), da_j.add(j)
                        cap.append((nhan[i], cung[j], True))
            ra += [{"p": p, "t": t, "ex": m["ex"], "ten": m["u"], "ngo": ngo} for (p, t), m, ngo in cap if m["u"]]
        return [x for x in ra if x["ex"] >= tu]

    # ----- ô đồ

    def mon_cua(self, p, gio):
        """Món ở địa chỉ p, hoặc None khi đó không phải món đồ. Số lượng luôn đọc mới."""
        c = self.c
        try:
            dau = c.doc(p, 32)
            cu = self.mon_o.get(p)
            if not cu or cu[0] != dau or gio > cu[1]:
                m, chong = None, 0
                if self.bo.duong(p).startswith("Metadata/Items"):
                    tp = thanh_phan(c, p)
                    m, chong = self.bo.mot_mon(p, tp), tp.get(b"Stack", 0)
                if len(self.mon_o) > 3000:
                    self.mon_o.clear()
                cu = self.mon_o[p] = dau, gio + self.NHO, m, chong
            _, _, m, chong = cu
            if not m or not m["ten"]:
                return None
            sl = struct.unpack("<i", c.doc(chong + MOC_NHAT["so"], 4))[0] if chong else 1
            return {**m, "so": sl if 0 < sl <= 1000000 else 1}
        except DOC_LOI:
            return None

    @staticmethod
    def lech_cuon(ray, nut, cao):
        """Danh sách đã cuộn bao nhiêu điểm ảnh, tính theo chỗ của nút cuộn trên thanh ray."""
        di, du = ray[3] - nut[3], cao - ray[3]
        return min(1, max(0, (nut[1] - ray[1]) / di)) * du if di > 0 and du > 0 else 0

    def cuon(self, con, w, h):
        """(khung chứa đồ, (thanh ray, nút, chiều cao nội dung)) nếu các khung con này là một danh sách cuộn được."""
        if len(con) < 3:
            return None
        b = self.khoi(con[2])
        nut = b and self.con(b)
        if not nut:
            return None
        nd, ray, n = (self.o(p, w, h) for p in (con[1], con[2], nut[0]))
        ti = max(1, h / 1440)
        if (not nd or not ray or not n or not 4 <= ray[2] <= 64 * ti or ray[3] < 40 or not 2 <= n[2] <= ray[2] * 1.5 or not 8 <= n[3] < ray[3]
                or nd[3] <= ray[3] + 1 or ray[0] < nd[0] or n[1] < ray[1] - 2 or n[1] + n[3] > ray[1] + ray[3] + 2):
            return None
        return con[1], (con[2], nut[0], nd[3])

    def cac_o(self, goc, w, h, gio):
        """Mọi ô có đồ trong một bảng: [{"o": (x, y, rộng, cao), "cuon", "mon"}]."""
        khung = self.o(goc, w, h)
        if not khung:
            return []
        hang, da, ung = [(goc, 0, None)], set(), {}
        for p, cha, cuon in hang:
            if p in da or len(da) > 5000:
                continue
            da.add(p)
            b = self.khoi(p)
            if not b:
                continue
            con = self.con(b)
            x = self.cuon(con, w, h)
            hang += [(q, p, x[1] if x and q == x[0] else cuon) for q in con]
            m = struct.unpack_from("<Q", b, MOC_GIA["mon"])[0] if len(b) >= MOC_GIA["mon"] + 8 else 0
            if m > 65535:
                ung.setdefault(m, []).append((p, cha, cuon))
        ra, ti = [], max(1, h / 1440)
        for m, ds in ung.items():
            for p, cha, cuon in ds:
                g, c = self.o(p, w, h), cha and self.o(cha, w, h)
                if c and min(c[2:4]) >= 20 and min(c[2:4]) <= 160 * ti and max(c[2:4]) <= 256 * ti:
                    g = c                                     # khung cha mới là cả ô
                if not g or g[2] <= 0 or g[3] <= 0:
                    continue
                x, y = g[0] + g[2] / 2, g[1] + g[3] / 2
                if not khung[0] <= x <= khung[0] + khung[2] or not cuon and not khung[1] <= y <= khung[1] + khung[3]:
                    continue
                mon = self.mon_cua(m, gio)
                if mon:
                    ra.append({"o": g[:4], "cuon": cuon, "mon": mon})
                break
        return ra

    def ritual(self, ui):
        """Lưới thưởng Ritual đang mở, hoặc 0."""
        p = self.bo.con(ui, MOC_GIA["ritual"])
        b = p and self.bo.hien(p) and self.khoi(p)
        return p if b and 1 <= len(self.con(b)) <= 32 else 0

    def san(self, ui, w, h):
        """Các ô món đang có ở Currency Exchange: [(khung số lượng, tên, số)]."""
        goc = self.bo.con(ui, MOC_GIA["doi"])
        if not goc or not self.bo.hien(goc):
            return []

        def con(p):
            b = self.khoi(p)
            return self.con(b) if b else []

        def doc(p):
            b = self.khoi(p)
            return self.chu(b, p) if b else ""
        ra, khung = [], self.o(goc, w, h)
        for nhom in con(con(goc)[1]) if khung and len(con(goc)) > 1 else ():
            for dong in con(nhom):
                for o in con(dong)[1:]:
                    x = con(o)
                    so_o = con(x[1]) if len(x) > 1 else []
                    if not so_o:
                        continue
                    ten, n = doc(x[0]).split("\n")[0].strip(), re.sub(r"\D", "", doc(so_o[0]))[:9]
                    g = self.o(x[1], w, h)
                    if len(ten) > 1 and n and int(n) and g and khung[0] <= g[0] + g[2] / 2 <= khung[0] + khung[2] and khung[1] <= g[1] + g[3] / 2 <= khung[1] + khung[3]:
                        ra.append((g[:4], ten, int(n)))
        return ra


# ---------- gộp thành nhãn để vẽ ----------

def trong(x, y, g):
    return g[0] <= x <= g[0] + g[2] and g[1] <= y <= g[1] + g[3]


class Nhip:
    """Một vòng đọc: quét đồ theo chu kỳ, còn chỗ đứng của nhãn thì tính lại mỗi lần gọi."""
    def __init__(self, dn):
        self.dn, self.hen, self.dat, self.o, self.san, self.che, self.cu = dn, {}, [], [], [], [], None
        self.loi = ""

    def den(self, k, gio, nghi):
        if gio < self.hen.get(k, 0):
            return False
        self.hen[k] = gio + nghi
        return True

    def quet(self, game, gia, cfg, w, h, gio):
        dn, bo = self.dn, self.dn.bo
        ui = dn.ui(game)
        if self.den("dat", gio, .25):
            self.dat = []
            bang = [bo.tuy(lambda: (p := bo.c.ptr(ui + MOC_GIA[k])) and bo.hien(p) and dn.o(p, w, h), None) for k in ("trai", "phai")]
            self.che = [g for g in bang if g]
            lon = any(bo.tuy(lambda: (p := bo.c.ptr(ui + dau)) and (p := bo.con(p, ds)) and bo.hien(p), False) for dau, *ds in MOC_NHAT["bang"][2:])
            lon = lon or any(bo.tuy(lambda: (p := bo.con(ui, ds)) and bo.hien(p), False) for ds in MOC_NHAT["bang_con"])
            if cfg["dat"] and not lon:                         # bản đồ, cây passive... che kín màn hình thì nhãn dưới đất không thấy nữa
                try:
                    self.dat, self.loi = dn.dat(game, gia, cfg, w, h, gio), ""
                except DOC_LOI as e:                           # hỏng phần dưới đất thì các ô đồ vẫn chạy
                    self.loi = str(e) or type(e).__name__
        goc = {k: bo.tuy(lambda: (p := bo.c.ptr(ui + MOC_GIA[m])) and bo.hien(p) and p, 0) if cfg[k] else 0 for k, m in (("ruong", "trai"), ("tui", "phai"))}
        goc["ritual"] = bo.tuy(lambda: dn.ritual(ui), 0) if cfg["ritual"] else 0
        if goc != self.cu:                                     # vừa mở hay đóng bảng thì quét ngay
            self.cu, self.hen["o"] = goc, 0
        if self.den("o", gio, .75):
            self.o, self.san = [], []
            for p in goc.values():
                for x in dn.cac_o(p, w, h, gio) if p else ():
                    u, ex = gia.cua(x["mon"])
                    self.o.append({**x, "ex": ex * x["mon"]["so"]})
            if cfg["doi"]:
                self.san = [(g, gia.mon(ten) * n) for g, ten, n in bo.tuy(lambda: dn.san(ui, w, h), [])]

    def nhan(self, gia, cfg, w, h, chuot):
        """[(x, y, neo, chữ, cỡ, đậm, màu)], tính theo cửa sổ game."""
        dn, ra = self.dn, []
        tu, noi = gia.muc(cfg, "tu"), gia.muc(cfg, "noi")
        for x in self.dat:
            b = dn.khoi(x["p"])
            g = b and dn.chu(b, x["p"]) == x["t"] and dn.o(x["p"], w, h)
            if not g or not 0 < g[2] < w * .6 or not 4 < g[3] < h * .2:
                continue
            X, Y = g[0] + g[2] / 2, g[1] + g[3] / 2
            if not (0 < X < w and 0 < Y < h) or any(trong(X, Y, c) for c in self.che):
                continue
            t, to = gia.chu(x["ex"], cfg["dv"]) + ("?" if x["ngo"] else ""), x["ex"] >= noi
            if x["ten"] and cfg["ten_uni"]:
                t = x["ten"] + "  " + t
            co = cfg["co_noi" if to else "co"]
            phai = g[0] + g[2] + 6 + len(t) * co * .6 < w      # sát mép phải thì ghi sang bên trái nhãn
            ra.append((round(g[0] + g[2] + 6 if phai else g[0] - 6), round(Y + cfg["dat_y"]), "w" if phai else "e", t, co, to and cfg["dam"], cfg["mau_noi" if to else "mau"]))
        o, lech = [], {}
        for x in self.o:
            (a, b, r, c), cuon = x["o"], x["cuon"]
            if cuon:
                if cuon not in lech:
                    ray, nut = dn.o(cuon[0], w, h), dn.o(cuon[1], w, h)
                    lech[cuon] = (dn.lech_cuon(ray, nut, cuon[2]), ray[1], ray[1] + ray[3]) if ray and nut else None
                if not lech[cuon]:
                    continue
                b -= lech[cuon][0]
                if not lech[cuon][1] <= b + c / 2 <= lech[cuon][2]:
                    continue
            o.append(((a, b, r, c), x["ex"]))
        if cfg["re_an"] and chuot and any(trong(*chuot, g) for g, _ in o):
            o = []
        for g, ex in o + self.san:
            if ex and ex >= tu:
                to = ex >= noi
                ra.append((round(g[0] + cfg["o_x"]), round(g[1] + g[3] + cfg["o_y"]), "sw", gia.chu(ex, cfg["dv"]), cfg["co_o"], to and cfg["dam"], cfg["mau_noi" if to else "mau"]))
        return ra


# ---------- chạy trong overlay ----------

class LootValue:
    """Luồng đọc và cửa sổ trong suốt phủ lên game. gui là hàm noi của tui_may.py."""
    def __init__(self, lop, gui):
        self.lop, self.may, self.gui = lop, lop.may, gui
        self.cua, self.anh, self.chay, self.hien, self.khung, self.do = None, None, False, False, None, []
        self.cu, self.hoi_luc, self.ban = None, 0, (None, Gia())
        lop.r.after(200, self.nhip)

    def bat(self):
        d = self.may.dat
        return d.get("hien", True) and (d.get("plugin") or {}).get("gia", False)

    def gia(self, gio):
        """Bảng giá mới nhất. Năm phút hỏi server một lần, chưa có giá thì mỗi phút."""
        q = self.may.dat.get("gia_mon")
        if not self.hoi_luc or gio - self.hoi_luc > (300 if (q or {}).get("ban") else 60):
            self.hoi_luc = gio
            self.gui(su="gia_can")
        if self.ban[0] is not q:
            self.ban = q, Gia(q)
        return self.ban[1]

    def go_loi(self, nhip, gia, n):
        q = self.may.dat.get("gia_mon") or {}
        cu = (time.time() - q["luc"]) / 60 if q.get("luc") else 0
        return "Loot Value\nGiá: %d món, %d hình unique%s%s\nDưới đất: %d món, %d nhãn có giá\nÔ đồ: %d, có giá %d • Exchange: %d\nĐang ghi: %d nhãn%s" % (
            len(gia.ban), len(gia.hinh), " • %d phút trước" % cu if gia.ban else " • đang tải", "\n" + q["loi"] if q.get("loi") else "",
            getattr(nhip.dn, "so_dat", 0), len(nhip.dat), len(nhip.o), sum(x["ex"] > 0 for x in nhip.o), len(nhip.san), n, "\n" + nhip.loi if nhip.loi else "")

    def luot(self, nhip, game, kh, gio, cfg, gia):
        """Một vòng đọc, trả danh sách nhãn."""
        w, h = kh[2:]
        nhip.dn.moi()
        try:
            nhip.quet(game, gia, cfg, w, h, gio)
        except DOC_LOI as e:
            nhip.loi = str(e) or type(e).__name__
        p = self.may.m.w.POINT()
        chuot = (p.x - kh[0], p.y - kh[1]) if self.may.m.u.GetCursorPos(ctypes.byref(p)) else None
        return nhip.nhan(gia, cfg, w, h, chuot)

    def doc(self):
        from overlay import ChiSo
        m, c, nhip = self.may.m, None, None
        try:
            while self.bat():
                nghi = .2
                try:
                    h = m.truoc()
                    kh = m.khung(h) if h else None
                    if not kh:
                        self.anh = None
                    else:
                        pid = m.w.DWORD()
                        m.u.GetWindowThreadProcessId(h, ctypes.byref(pid))
                        if not c or c.pid != pid.value:
                            if c:
                                c.dong()
                                c = None
                            c = ChiSo(pid.value)
                            nhip = Nhip(DocGia(DocNhat(c)))
                        gio = time.monotonic()
                        cfg, gia = cau_hinh(self.may.dat.get("gia_cfg")), self.gia(gio)
                        ds = self.luot(nhip, nhip.dn.bo.game(), kh, gio, cfg, gia)
                        self.anh = kh, ds, cfg["mo"], self.go_loi(nhip, gia, len(ds)) if cfg["debug"] else ""
                        nghi = .03 if ds else .1
                except DOC_LOI as e:                           # đang tải khu, chưa vào nhân vật, hoặc game vừa cập nhật
                    d = self.may.dat.get("gia_cfg")
                    self.anh = (kh, [], 90, "Loot Value: " + (str(e) or type(e).__name__)) if kh and isinstance(d, dict) and d.get("debug") else None
                    nghi = .5 if c else 3
                time.sleep(nghi)
        finally:
            if c:
                c.dong()
            self.anh, self.chay = None, False

    def nhip(self):
        try:
            if self.bat() and not self.chay:
                self.chay = True
                threading.Thread(target=self.doc, daemon=True).start()
            self.ve(self.anh if self.bat() else None)
        finally:
            self.lop.r.after(30 if self.hien else 150, self.nhip)

    def tao(self, mo):
        tk = self.lop.tk
        c = self.cua = tk.Toplevel(self.lop.r, bg=NEN)
        c.withdraw()
        c.overrideredirect(True)
        c.attributes("-topmost", True, "-transparentcolor", NEN, "-alpha", mo)      # đặt trước kieu_cua, đặt sau thì Tk dựng lại cửa sổ và mất kiểu
        self.mo = mo
        self.cv = tk.Canvas(c, bg=NEN, bd=0, highlightthickness=0)
        self.cv.pack(fill="both", expand=True)
        c.update_idletasks()
        u = self.may.m.u
        k = self.lop.chinh.kieu_cua(c)
        u.SetWindowLongW(k, -20, u.GetWindowLongW(k, -20) | 0x20)      # chuột đi xuyên qua

    def ve(self, anh):
        if not anh or not anh[1] and not anh[3]:
            if self.hien:
                self.cua.withdraw()
                self.hien = False
            self.cu = None
            return
        if anh == self.cu:
            return
        self.cu = anh
        kh, ds, mo, loi = anh
        mo = min(.99, mo / 100)
        if not self.cua:
            self.tao(mo)
        if mo != self.mo:
            self.mo = mo
            self.cua.attributes("-alpha", mo)
        if kh != self.khung or not self.hien:
            self.khung = kh
            self.cua.geometry("%dx%d%+d%+d" % (kh[2], kh[3], kh[0], kh[1]))
        if loi:
            ds = ds + [(round(kh[2] * .5), round(kh[3] * .12), "n", loi, 13, False, "#f0e6d2")]
        cv = self.cv
        while len(self.do) < len(ds):
            self.do.append((cv.create_rectangle(0, 0, 0, 0, fill="#12161a", outline=""), cv.create_text(0, 0)))
        for (nen, c), (x, y, neo, t, co, dam, m) in zip(self.do, ds):
            cv.coords(c, x, y)
            cv.itemconfigure(c, text=t, anchor=neo, fill=m, font=("Segoe UI", -co, "bold" if dam else "normal"), state="normal")
            a, b, u, v = cv.bbox(c)
            cv.coords(nen, a - 3, b, u + 3, v)
            cv.itemconfigure(nen, state="normal")
        for nen, c in self.do[len(ds):]:
            cv.itemconfigure(nen, state="hidden")
            cv.itemconfigure(c, state="hidden")
        if not self.hien:
            self.hien = True
            self.cua.deiconify()


# ---------- trang cài đặt ----------

def cai_dat(b, than, L, N, hang, px, d):
    cfg = cau_hinh(d.get("gia_cfg"))
    dat = lambda **k: b.dat(gia_cfg={**cau_hinh(b.d.get("gia_cfg")), **k})
    MO, XANH = "#adbac4", "#7fd8c4"
    the = getattr(b, "the_gia", "chung")
    h = hang()
    for ma, ten in (("chung", "Hiện giá"), ("chu", "Chữ và màu")):
        N(h, ten, lambda ma=ma: setattr(b, "the_gia", ma), the == ma).pack(side="left", padx=(0, px(5)))

    def tich(ds):
        for k, ten, _ in ds:
            h = hang()
            N(h, "Bật" if cfg[k] else "Tắt", lambda k=k: dat(**{k: not cfg[k]}), cfg[k], width=4).pack(side="left", padx=(0, px(8)))
            L(h, ten).pack(side="left")

    def o(k, don, rong=21):
        ten, _, a, z = SO[k]
        h = hang()
        L(h, ten, width=rong, anchor="w").pack(side="left")
        b.o_so(h, "gia_" + k, cfg[k], lambda v: dat(**{k: v}), a, z, don, nguyen=k not in LE)

    def chon(ten, k, ds):
        h = hang()
        L(h, ten, width=12, anchor="w").pack(side="left")
        for ma, t in ds:
            N(h, t, lambda ma=ma: dat(**{k: ma}), cfg[k] == ma).pack(side="left", padx=(0, px(4)))
    if the == "chung":
        L(than, "Ghi giá cạnh món đồ", XANH, 14, True).pack(anchor="w")
        tich(CHO)
        L(than, "Mức giá", XANH, 14, True).pack(anchor="w", pady=(px(6), 0))
        don = DON[cfg["dvm"]]
        o("tu", don + " cả chồng, 0 là hiện hết", 12)
        o("noi", don + " cả chồng", 12)
        chon("Gõ mức theo", "dvm", DON.items())
        chon("Ghi giá theo", "dv", (("tu_doi", "Tự đổi"), *DON.items()))
        L(than, "Tự đổi: từ nửa Divine thì ghi div, dưới nữa thì ghi chaos (c).", MO, 12).pack(anchor="w")
        L(than, "Giá poe.ninja, cùng bảng với Profit map" + (" • " + d["league"] if d.get("league") else "") + (" • " + d["gia_bao"] if d.get("gia_bao") else "") + ". Đổi league ở Profit map, mục Cài đặt.",
          MO, 12, wraplength=px(430)).pack(anchor="w", pady=(px(6), 0))
    else:
        for k in ("co", "co_noi", "co_o", "mo", "dat_y", "o_x", "o_y"):
            _, _, a, z = SO[k]
            o(k, ("%, " if k == "mo" else "px, ") + "từ %d tới %d" % (a, z))
        tich((("dam", "In đậm chữ tô nổi", True),) + TICH)
        for k, (ten, _) in MAU.items():
            def doi(k=k):
                from tkinter import colorchooser
                v = colorchooser.askcolor(cfg[k], parent=b.f.winfo_toplevel())[1]
                if v:
                    dat(**{k: v})
            h = hang()
            b.tk.Frame(h, bg=cfg[k], width=px(26), height=px(22)).pack(side="left", padx=(0, px(8)))
            N(h, "Đổi màu", doi).pack(side="left", padx=(0, px(8)))
            L(h, ten).pack(side="left")
        N(hang(), "Về mặc định", lambda: b.dat(gia_cfg=cau_hinh()), phu=True).pack(side="left")
    L(than, "Plugin này chỉ đọc bộ nhớ của game, không bấm gì, nhưng dùng vẫn có thể làm tài khoản bị khóa.", "#ff8f70", 12, wraplength=px(405)).pack(anchor="w", pady=(px(6), 0))
