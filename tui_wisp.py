"""Ritual Wisp Alert: vẽ vòng tròn tầm quanh wisp của Ritual, đổi màu khi nhân vật ở trong tầm.

Chỉ đọc bộ nhớ. Mốc lấy từ GameOffsets của bản GameHelper đi kèm trên máy.
CHƯA xác minh với game đang chạy: MA_TRAN và DAT. Game cập nhật làm lệch mốc thì sửa ở đây.
"""
import ctypes, math, struct, threading, time

from tui_flask import MOC, so, thanh_phan

WISP = "metadata/monsters/leagueritual/ritualwispdaemon"
MA_TRAN = 152 + 248      # WorldData > camera > ma trận thế giới ra màn hình
DAT = 432                # Render > độ cao mặt đất
ESCAPE = 80 + 3 * 16     # trạng thái đang mở menu Escape, tính từ gốc các trạng thái
O = 10.869565            # một ô lưới bằng bấy nhiêu đơn vị thế giới
MET = 10                 # một mét bằng mười ô
DOAN = 36
NEN = "#010203"
SO = {"r": ("Bán kính", 3.0, .5, 10, .5, " m"), "net": ("Độ dày nét", 2.0, .5, 10, .5, " px"),
      "x": ("Lệch X", 0.0, -500, 500, 5, ""), "y": ("Lệch Y", 0.0, -500, 500, 5, ""), "z": ("Lệch cao", 0.0, -500, 500, 5, "")}
MAU = {"trong": ("Màu khi ở trong tầm", "#00ff00"), "ngoai": ("Màu khi ở ngoài tầm", "#ffe600")}


def mau(v, goc):
    if not isinstance(v, str) or len(v) != 7 or v[0] != "#" or any(c not in "0123456789abcdef" for c in v[1:].lower()):
        return goc
    return "#010204" if v == NEN else v.lower()      # trùng màu nền thì cửa sổ coi là trong suốt


def cau_hinh(q=None):
    """Luôn trả đủ khóa với giá trị dùng được."""
    q = q if isinstance(q, dict) else {}
    r = {"an": q["an"] if isinstance(q.get("an"), bool) else False}
    r.update({k: so(q.get(k), goc, a, b, False) for k, (_, goc, a, b, _, _) in SO.items()})
    r.update({k: mau(q.get(k), goc) for k, (_, goc) in MAU.items()})
    return r


# ---------- tính ----------

def chieu(mt, x, y, z, w, h):
    """Điểm thế giới ra màn hình. Điểm nằm sau camera thì trả None."""
    a, b, _, d = (mt[i] * x + mt[4 + i] * y + mt[8 + i] * z + mt[12 + i] for i in range(4))
    if d <= 1e-6:
        return None
    a, b = (a / d + 1) * w / 2, (1 - b / d) * h / 2
    return (a, b) if abs(a) < 1e6 and abs(b) < 1e6 else None


def vong(mt, x, y, z, r, w, h):
    """Các đoạn thẳng trên màn hình của một vòng tròn nằm ngang."""
    ds = [chieu(mt, x + r * math.cos(i * 2 * math.pi / DOAN), y + r * math.sin(i * 2 * math.pi / DOAN), z, w, h) for i in range(DOAN)]
    ds = [p for p in ds if p]
    return [(*p, *q) for p, q in zip(ds, ds[1:] + ds[:1]) if math.dist(p, q) < 500]


def trong_tam(nv, wisp, met):
    """Nhân vật có ở trong tầm không, tính theo ô lưới."""
    return int(math.hypot(nv[0] - wisp[0], nv[1] - wisp[1]) / O) <= met * MET


def ve_gi(a, cfg, w, h):
    """[(màu, các đoạn thẳng)] từ kết quả vừa đọc."""
    return [(cfg["trong" if trong_tam(a["nv"], p, cfg["r"]) else "ngoai"],
             vong(a["mt"], p[0] + cfg["x"], p[1] + cfg["y"], p[2] + cfg["z"], cfg["r"] * MET * O, w, h)) for p in a["wisp"]]


# ---------- đọc ----------

class DocWisp:
    """c là ChiSo của overlay.py."""
    QUET = .5          # bao lâu duyệt lại cả danh sách đối tượng một lần

    def __init__(self, c):
        self.c, self.khoa, self.ten, self.ds, self.hen = c, None, {}, {}, 0

    def la_wisp(self, e):
        c = self.c
        t = c.ptr(e + 8) + 8
        return WISP in c.doc(c.ptr(t), min(160, c.ptr(t + 16)) * 2).decode("utf-16le", "ignore").lower()

    def tim(self, khu, nv):
        c = self.c
        h, n = struct.unpack("<QI", c.doc(khu + MOC["doi_tuong"], 12))
        if not 0 < n <= 8192:
            raise OSError("Chưa có đối tượng")
        todo, da, ten, ds = [c.ptr(h + 8)], {h}, {}, {}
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
                ten[k] = self.ten[k] if k in self.ten else self.la_wisp(e)
                if ten[k]:
                    ds[k] = self.ds.get(k) or thanh_phan(c, e)[b"Render"]
            except (OSError, KeyError, struct.error):
                continue
        self.ten, self.ds = ten, ds

    def doc(self, gio):
        """{"dung": đang mở menu Escape, "nv", "mt", "wisp"} hoặc None khi chưa vào game."""
        c = self.c
        g = c.ptr(c.goc)
        game, cuoi = c.ptr(g + 144), c.ptr(g + 24)
        nay = c.ptr(cuoi - 16)
        if not game or nay not in (game, c.ptr(g + ESCAPE)):
            return None
        khu = c.ptr(game + MOC["khu"])
        nv = c.ptr(khu + MOC["nhan_vat"])
        if self.khoa != (khu, nv):
            self.ten, self.ds, self.hen = {}, {}, 0
            self.render = thanh_phan(c, nv)[b"Render"]
            self.khoa = khu, nv
        if gio >= self.hen:
            self.tim(khu, nv)
            self.hen = gio + self.QUET
        wisp = []
        for (i, e), render in list(self.ds.items()):
            try:
                ma, hong = struct.unpack("<IB", c.doc(e + MOC["id"], 5))
                if ma != i or hong & 1 or c.ptr(render + 8) != e:
                    del self.ds[i, e]
                    continue
                x, y = struct.unpack("<ff", c.doc(render + MOC["vi_tri"], 8))
                z = struct.unpack("<f", c.doc(render + DAT, 4))[0]
            except OSError:
                del self.ds[i, e]
                continue
            if all(abs(v) < 1e7 for v in (x, y, z)):
                wisp.append((x, y, z))
        mt = struct.unpack("<16f", c.doc(c.ptr(game + MOC["the_gioi"]) + MA_TRAN, 64)) if wisp else ()
        if not all(map(math.isfinite, mt)):
            raise OSError("Camera chưa hợp lệ")
        return {"dung": nay != game, "nv": struct.unpack("<ff", c.doc(self.render + MOC["vi_tri"], 8)), "mt": mt, "wisp": wisp}


# ---------- khung vẽ trong game ----------

class Wisp:
    def __init__(self, lop):
        self.lop, self.may = lop, lop.may
        self.cua, self.anh, self.chay, self.net, self.hien = None, None, False, [], False
        lop.r.after(200, self.nhip)

    def bat(self):
        d = self.may.dat
        return d.get("hien", True) and (d.get("plugin") or {}).get("wisp", False)

    def doc(self):
        """Luồng đọc. Kết quả để ở self.anh: (khung cửa sổ game, dữ liệu, cài đặt)."""
        from overlay import ChiSo
        m, c, bo = self.may.m, None, None
        try:
            while self.bat():
                nghi = .2
                try:
                    cfg = cau_hinh(self.may.dat.get("wisp_cfg"))
                    h = m.truoc() if cfg["an"] else m.game()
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
                            bo = DocWisp(c)
                        a = bo.doc(time.monotonic())
                        co = a and a["wisp"] and not (cfg["an"] and a["dung"])
                        self.anh = (kh, a, cfg) if co else None
                        nghi = .025 if co else .1
                except (OSError, KeyError, struct.error):
                    self.anh = None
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
            self.lop.r.after(25 if self.anh else 150, self.nhip)

    def ve(self, anh):
        if not anh:
            if self.hien:
                self.cua.withdraw()
                self.hien = False
            return
        (x, y, w, h), a, cfg = anh
        if not self.cua:
            tk = self.lop.tk
            c = self.cua = tk.Toplevel(self.lop.r, bg=NEN)
            c.withdraw()
            c.overrideredirect(True)
            c.attributes("-topmost", True, "-transparentcolor", NEN)
            self.cv = tk.Canvas(c, bg=NEN, bd=0, highlightthickness=0)
            self.cv.pack(fill="both", expand=True)
            c.update_idletasks()
            u = self.may.m.u
            k = self.lop.chinh.kieu_cua(c)
            u.SetWindowLongW(k, -20, u.GetWindowLongW(k, -20) | 0x20)
        self.cua.geometry(f"{w}x{h}{x:+d}{y:+d}")
        ds = [(mau, d) for mau, cac in ve_gi(a, cfg, w, h) for d in cac]
        while len(self.net) < len(ds):
            self.net.append(self.cv.create_line(0, 0, 0, 0))
        for i, (mau, d) in zip(self.net, ds):
            self.cv.coords(i, *d)
            self.cv.itemconfigure(i, fill=mau, width=cfg["net"], state="normal")
        for i in self.net[len(ds):]:
            self.cv.itemconfigure(i, state="hidden")
        if not self.hien:
            self.hien = True
            self.cua.deiconify()


# ---------- trang cài đặt ----------

def cai_dat(b, than, L, N, hang, px, d):
    cfg = cau_hinh(d.get("wisp_cfg"))
    dat = lambda **k: b.dat(wisp_cfg={**cfg, **k})
    L(than, "Vẽ vòng tầm quanh wisp của Ritual. Đứng trong vòng thì vòng đổi màu.", "#adbac4", 12, wraplength=px(405)).pack(anchor="w", pady=(0, px(6)))
    h = hang()
    N(h, "Bật" if cfg["an"] else "Tắt", lambda: dat(an=not cfg["an"]), cfg["an"], width=4).pack(side="left", padx=(0, px(8)))
    L(h, "Ẩn khi game ở nền hoặc đang mở menu Escape").pack(side="left")
    for k, (ten, _, a, z, buoc, don) in SO.items():
        h, v = hang(), cfg[k]
        L(h, ten, width=12, anchor="w").pack(side="left")
        N(h, "\u2212", lambda k=k, v=max(a, v - buoc): dat(**{k: v}), width=2).pack(side="left")
        L(h, ("%g" % v).replace(".", ",") + don, "#e9c46a", 13, True, width=9).pack(side="left")
        N(h, "+", lambda k=k, v=min(z, v + buoc): dat(**{k: v}), width=2).pack(side="left")
    for k, (ten, _) in MAU.items():
        def chon(k=k):
            from tkinter import colorchooser
            v = colorchooser.askcolor(cfg[k], parent=b.f.winfo_toplevel())[1]
            if v:
                dat(**{k: v})
        h = hang()
        b.tk.Frame(h, bg=cfg[k], width=px(26), height=px(22)).pack(side="left", padx=(0, px(8)))
        N(h, "Đổi màu", chon).pack(side="left", padx=(0, px(8)))
        L(h, ten).pack(side="left")
    N(hang(), "Về mặc định", lambda: b.dat(wisp_cfg=cau_hinh()), phu=True).pack(side="left")
    L(than, "Plugin này đọc bộ nhớ của game, dùng có thể làm tài khoản bị khóa.", "#ff8f70", 12, wraplength=px(405)).pack(anchor="w", pady=(px(6), 0))
