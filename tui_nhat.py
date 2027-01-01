"""Pickup Helper: đang giữ phím mà chuột nằm trên món cần nhặt thì bấm chuột trái hộ.

Không tự di chuột, không tự chạy khi không giữ phím. Mốc lấy từ GameOffsets của bản GameHelper đi kèm trên máy.
CHƯA xác minh với game đang chạy: MOC_NHAT. Game cập nhật làm lệch mốc thì sửa ở đó.
"""
import ctypes, math, struct, threading, time

from tui_flask import MOC, chu, so, thanh_phan
from tui_wisp import O

MOC_NHAT = {
    "chuot": (752, 1008, 168),                 # InGameState > chỗ giữ đối tượng dưới chuột > đối tượng
    "ui": 776, "ui_con": 16, "ui_cha": 184, "ui_co": 360,
    "bang": ((1808,), (1816,), (1992, 0), (1912, 0), (1968,), (1976,), (2440, 0), (1904, 2)),      # trái, phải, bản đồ, cây atlas, hai bảng cắt gem, Sekhemas, cây passive
    "bang_con": ((64, 0), (114, 20, 6, 1)),    # Temple Console, Currency Exchange: đi theo số thứ tự con
    "mon": 40, "ten": 16, "ten_chu": 48, "ma": 24, "so": 24, "do_hiem": 148,
}
HIEM = ("Normal", "Magic", "Rare", "Unique")
NHOM = ("Amulets", "Armours", "Belts", "Breach", "Currency", "Djinn Barya (Trial of Sekhemas)", "Expedition", "Flasks", "Gems", "Jewels",
        "Quivers", "Rings", "SoulCores", "Tablets", "Ultimatum (Chaos Trials)", "Waystones", "Weapons")
DOI_NHOM = {"toweraugment": "Tablets", "brequel": "Breach", "ultimatum": "Ultimatum (Chaos Trials)", "sanctum": "Djinn Barya (Trial of Sekhemas)"}
NHOM_GOC = ("Currency", "Gems", "Tablets", "Waystones", "SoulCores", "Djinn Barya (Trial of Sekhemas)", "Ultimatum (Chaos Trials)", "Breach", "Jewels")
PHIM = {**{"F%d" % i: 0x6F + i for i in range(1, 13)}, "Insert": 0x2D, "Delete": 0x2E, "Home": 0x24, "End": 0x23, "PgUp": 0x21, "PgDn": 0x22,
        "Shift": 0x10, "Ctrl": 0x11, "Alt": 0x12, "Chuột 4": 5, "Chuột 5": 6, **{c: ord(c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"}}
SO = {"xa": ("Xa nhất", 50, 0, 300, 10, " ô"), "cho": ("Chờ trước khi bấm", 80, 0, 500, 10, " ms"),
      "nghi": ("Nghỉ giữa hai lần", 120, 20, 500, 20, " ms"), "lai": ("Nghỉ với cùng món", 600, 100, 2000, 100, " ms")}
SO_MON, SO_NHOM = 300, 60


def chuoi(v, n=100):
    return v.strip()[:n] if isinstance(v, str) and v.strip().isprintable() else ""


def cau_hinh(q=None):
    """Luôn trả đủ khóa với giá trị dùng được."""
    q = q if isinstance(q, dict) else {}
    co = lambda k, goc: q[k] if isinstance(q.get(k), bool) else goc
    r = {"chan": co("chan", True), "debug": co("debug", False)}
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


def vi_sao_dung(mon, cfg, giu, bang):
    """Điều đang chặn việc bấm, hoặc chuỗi rỗng khi được bấm. bang: có bảng lớn đang mở."""
    if not mon:
        return "Chuột không nằm trên món nào"
    if not giu:
        return "Chưa giữ phím " + cfg["giu"]
    if cfg["chan"] and bang:
        return "Đang mở bảng lớn"
    if cfg["xa"] and mon["xa"] > cfg["xa"]:
        return "Món ở quá xa"
    return "" if vi_sao_nhat(mon, cfg) else "Món không có trong bộ lọc"


class Nhip:
    """Xét lúc nào được bấm. Giờ tính bằng giây."""
    def __init__(self):
        self.cho, self.toi, self.luc, self.cuoi = None, 0, -math.inf, None

    def xet(self, khoa, cfg, gio):
        """khoa: món đang được phép nhặt, hoặc None. True là bấm ngay."""
        if khoa is None:
            self.cho = None
        elif self.cho != khoa:
            self.cho, self.toi = khoa, gio + cfg["cho"] / 1000
        elif gio >= self.toi and gio - self.luc >= cfg["nghi"] / 1000:
            self.cho = None
            return not (khoa == self.cuoi and gio - self.luc < cfg["lai"] / 1000)
        return False

    def bam(self, khoa, gio):
        self.luc, self.cuoi = gio, khoa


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
        except OSError:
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
        nv = c.ptr(c.ptr(game + MOC["khu"]) + MOC["nhan_vat"])
        xa = 0
        if tp.get(b"Render"):
            (x, y), (u, v) = (struct.unpack("<ff", c.doc(r + MOC["vi_tri"], 8)) for r in (thanh_phan(c, nv)[b"Render"], tp[b"Render"]))
            xa = math.hypot(x - u, y - v) / O
            if not xa < 1e6:
                raise OSError("Vị trí chưa hợp lệ")
        return {**self.giu[1], "khoa": khoa, "xa": int(xa)}

    def mot_mon(self, e, tp):
        c, M = self.c, MOC_NHAT
        duong = self.tuy(lambda: self.duong(e), "")
        ma = ten = ""
        if tp.get(b"Base"):
            ma = self.tuy(lambda: chu(c, c.ptr(c.ptr(tp[b"Base"] + M["ma"]))), "")
            ten = self.tuy(lambda: chu(c, c.ptr(c.ptr(tp[b"Base"] + M["ten"]) + M["ten_chu"])), "")
        so_mon = self.tuy(lambda: struct.unpack("<i", c.doc(tp[b"Stack"] + M["so"], 4))[0], 1) if tp.get(b"Stack") else 1
        hiem = self.tuy(lambda: struct.unpack("<i", c.doc(tp[b"Mods"] + M["do_hiem"], 4))[0], -1) if tp.get(b"Mods") else 0
        return {"ma": ma, "ten": ten or ma, "duong": duong, "nhom": nhom_cua(duong), "hiem": hiem, "so": max(1, so_mon)}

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


# ---------- chạy trong overlay ----------

class Chuot:
    """Đọc phím và bấm chuột trái. m là Man của tui_may.py."""
    def __init__(self, m):
        self.m, u, w = m, m.u, m.w
        u.GetAsyncKeyState.argtypes, u.GetAsyncKeyState.restype = [ctypes.c_int], ctypes.c_short
        u.GetCursorPos.argtypes = [ctypes.POINTER(w.POINT)]
        u.WindowFromPoint.argtypes, u.WindowFromPoint.restype = [w.POINT], w.HWND
        u.GetAncestor.argtypes, u.GetAncestor.restype = [w.HWND, w.UINT], w.HWND
        u.mouse_event.argtypes, u.mouse_event.restype = [w.DWORD, w.DWORD, w.DWORD, w.DWORD, ctypes.c_size_t], None

    def giu(self, ma):
        return bool(self.m.u.GetAsyncKeyState(ma) & 0x8000)

    def truoc(self):
        """Cửa sổ game khi đúng nó ở trước mặt. Bảng của overlay đang ở trước thì không tính."""
        from tui_may import TEN
        h = self.m.u.GetForegroundWindow()
        return h if h and self.m.ten(h) == TEN else None

    def bam(self, h, ma):
        """Bấm một lần tại chỗ chuột đang đứng. Xét lại game, phím và chỗ chuột ngay trước khi bấm."""
        u, p = self.m.u, self.m.w.POINT()
        kh = self.m.khung(h)
        if not kh or not u.GetCursorPos(ctypes.byref(p)) or not (kh[0] <= p.x < kh[0] + kh[2] and kh[1] <= p.y < kh[1] + kh[3]):
            return False
        if u.GetAncestor(u.WindowFromPoint(p), 2) != h:               # chuột đang trên cửa sổ khác, như khung của overlay
            return False
        if self.truoc() != h or not self.giu(ma) or self.giu(1):      # đang tự bấm chuột thì thôi
            return False
        u.mouse_event(2, 0, 0, 0, 0)
        try:
            time.sleep(.001)
        finally:
            u.mouse_event(4, 0, 0, 0, 0)
        return True


class NhatDo:
    """Luồng đọc và khung nhỏ báo trong game. gui là hàm noi của tui_may.py."""
    def __init__(self, lop, gui):
        self.lop, self.may, self.gui = lop, lop.may, gui
        self.cua, self.chu, self.bao, self.chay, self.tam = None, "", ("", 0), False, None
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

    def nho(self, **x):
        self.may.dat["nhat_cfg"] = them(self.may.dat.get("nhat_cfg"), x)      # dùng ngay, không chờ server gửi lại
        self.gui(su="nhat_them", **x)

    def luot(self, bo, chuot, nhip, h, gio):
        """Một vòng: đọc món dưới chuột, thêm whitelist nếu bấm phím thêm, bấm chuột nếu đủ điều kiện."""
        cfg = self.cfg()
        game = bo.game()
        try:
            mon = bo.mon(game)
        except (OSError, KeyError, struct.error):
            mon = None
        if mon and mon["nhom"] and mon["nhom"] not in NHOM and mon["nhom"] not in cfg["biet"] and len(cfg["biet"]) < SO_NHOM:
            self.nho(nhom=mon["nhom"])
        phim = chuot.giu(PHIM[cfg["them"]])
        if phim and not self.da_them and mon and mon["ma"]:
            day = len(cfg["mon"]) >= SO_MON and mon["ma"] not in cfg["mon"]
            if not day:
                self.nho(ma=mon["ma"], ten=mon["ten"])
            self.bao = "Whitelist đã đủ %d món, xóa bớt rồi thêm." % SO_MON if day else "Đã thêm vào whitelist: " + mon["ten"], gio + 2.5
        self.da_them = phim
        giu = chuot.giu(PHIM[cfg["giu"]])
        bang = bo.bang_lon(game) if mon and (giu and cfg["chan"] or cfg["debug"]) else False
        vi = vi_sao_dung(mon, cfg, giu, bang)
        if not vi and bo.c.lay()[0] is None:
            vi = "Đang chat hoặc nhân vật đã chết"
        if nhip.xet(None if vi else mon["khoa"], cfg, gio) and chuot.bam(h, PHIM[cfg["giu"]]):
            nhip.bam(mon["khoa"], gio)
        self.chu = self.mo_ta(mon, cfg, vi, bang) if cfg["debug"] else ""
        return giu

    def mo_ta(self, mon, cfg, vi, bang):
        if not mon:
            return vi
        return "%s x%d\nMã: %s\nĐường dẫn: %s\nNhóm: %s • Độ hiếm: %s • Xa: %d ô\nBảng lớn: %s • Bộ lọc: %s\n%s" % (
            mon["ten"] or "?", mon["so"], mon["ma"] or "?", mon["duong"] or "?", mon["nhom"] or "?", HIEM[mon["hiem"]] if 0 <= mon["hiem"] < 4 else "?", mon["xa"],
            "đang mở" if bang else "không", vi_sao_nhat(mon, cfg) or "không khớp", vi or "Đủ điều kiện nhặt")

    def doc(self):
        from overlay import ChiSo
        m, c, bo, nhip = self.may.m, None, None, Nhip()
        chuot, self.da_them = Chuot(m), True
        try:
            while self.bat():
                nghi = .2
                try:
                    h = chuot.truoc()
                    if not h:
                        nhip.cho, self.chu = None, ""
                    else:
                        pid = m.w.DWORD()
                        m.u.GetWindowThreadProcessId(h, ctypes.byref(pid))
                        if not c or c.pid != pid.value:
                            if c:
                                c.dong()
                                c = None
                            c = ChiSo(pid.value)
                            bo = DocNhat(c)
                        nghi = .01 if self.luot(bo, chuot, nhip, h, time.monotonic()) else .05
                except (OSError, KeyError, struct.error) as e:
                    nhip.cho, self.chu = None, str(e)
                    nghi = .2 if c else 3
                time.sleep(nghi)
        finally:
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
            t = self.bao[0] if time.monotonic() < self.bao[1] else self.chu if self.cfg()["debug"] else ""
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
        if self.nhan.cget("text") != t:
            self.nhan.configure(text=t)
        self.cua.update_idletasks()
        x, y, w, h = kh
        self.cua.geometry("%+d%+d" % (x + (w - self.cua.winfo_reqwidth()) // 2, y + round(h * .72)))
        if self.cua.state() == "withdrawn":
            self.cua.deiconify()


# ---------- trang cài đặt ----------

def cai_dat(b, than, L, N, hang, px, d):
    cfg = cau_hinh(d.get("nhat_cfg"))
    dat = lambda **k: b.dat(nhat_cfg={**cfg, **k})
    the = getattr(b, "the_nhat", "chung")
    h = hang()
    for ma, ten in (("chung", "Chung"), ("loc", "Bộ lọc"), ("mon", "Whitelist (%d)" % len(cfg["mon"]))):
        N(h, ten, lambda ma=ma: b.__dict__.update(the_nhat=ma, trang=0, xoa=None, o=""), the == ma).pack(side="left", padx=(0, px(5)))
    if the == "chung" and b.o in ("giu", "them"):
        khoa = b.o
        L(than, "Phím giữ để nhặt" if khoa == "giu" else "Phím thêm món dưới chuột vào whitelist", "#e9c46a", 14, True).pack(anchor="w", pady=px(4))
        bang = b.tk.Frame(than, bg=than.cget("bg"))
        bang.pack(anchor="w")
        for i, ten in enumerate(PHIM):
            def chon(ten=ten):
                if ten == cfg["them" if khoa == "giu" else "giu"]:
                    b.loi = "Phím này đang dùng cho việc kia."
                    return
                dat(**{khoa: ten})
                b.o = ""
            N(bang, ten, chon, cfg[khoa] == ten, width=6).grid(row=i // 7, column=i % 7, padx=1, pady=1)
        return N(hang(), "Quay lại", lambda: setattr(b, "o", ""), phu=True).pack(side="left")
    if the == "chung":
        L(than, "Rê chuột lên món rồi giữ phím: tool bấm chuột trái hộ nếu món có trong bộ lọc. Tool không tự di chuột.", "#adbac4", 12, wraplength=px(405)).pack(anchor="w", pady=px(4))
        for k, ten in (("giu", "Phím giữ để nhặt"), ("them", "Phím thêm whitelist")):
            h = hang()
            L(h, ten, width=20, anchor="w").pack(side="left")
            N(h, cfg[k], lambda k=k: setattr(b, "o", k), width=10).pack(side="left")
        for k, (ten, _, a, z, buoc, don) in SO.items():
            h, v = hang(), cfg[k]
            L(h, ten, width=20, anchor="w").pack(side="left")
            N(h, "\u2212", lambda k=k, v=max(a, v - buoc): dat(**{k: v}), width=2).pack(side="left")
            L(h, "%d%s" % (v, don) if v or k != "xa" else "không giới hạn", "#e9c46a", 13, True, width=13).pack(side="left")
            N(h, "+", lambda k=k, v=min(z, v + buoc): dat(**{k: v}), width=2).pack(side="left")
        for k, ten in (("chan", "Không nhặt khi đang mở bảng lớn (túi, rương, bản đồ, cây passive)"), ("debug", "Hiện khung gỡ lỗi trong game")):
            h = hang()
            N(h, "Bật" if cfg[k] else "Tắt", lambda k=k: dat(**{k: not cfg[k]}), cfg[k], width=4).pack(side="left", padx=(0, px(8)))
            L(h, ten).pack(side="left")
        L(than, "Plugin này đọc bộ nhớ của game và tự bấm chuột, dùng có thể làm tài khoản bị khóa.", "#ff8f70", 12, wraplength=px(405)).pack(anchor="w", pady=(px(6), 0))
    elif the == "loc":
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
