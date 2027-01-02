"""Flame Link: hiện một thông báo nhỏ trong game khi ở trong map mà không có Flame Link, và ngắm vào squire khi người chơi bấm Flame Link.

Phần tìm squire, đưa chuột và bấm phím ở tui_link_tu.py. File này đọc danh sách hiệu ứng trên nhân vật. Cách đọc dùng chung với Auto Flask (tui_flask.py).
Mã hiệu ứng theo poe2db: flame_link_source trên người đặt link, flame_link_target trên người nhận. Holyflame Link
cũng hiện tên Flame Link nên nhận mọi mã có chữ flame_link. CHƯA xác minh với game đang chạy.
Game đổi mã thì bật khung gỡ lỗi để xem tên các hiệu ứng, rồi sửa ở LINK.
"""
import ctypes, struct, threading, time

from tui_flask import MOC, DocFlask, so, thanh_phan
from tui_link_tu import KHONG_THAY, Ngam, Tay, TimSquire, la_squire
from tui_phim import CHIEU, o_phim
from tui_wisp import mau

LINK = "flame_link"
DOI_NV = tuple(80 + i * 16 for i in (6, 9))      # trạng thái màn hình đăng nhập và chọn nhân vật, tính từ gốc các trạng thái
DOC_LOI = (OSError, KeyError, struct.error)
THU = 5                                          # nút Xem thử hiện thông báo bấy nhiêu giây
# khóa: (tên, mặc định, nhỏ nhất, lớn nhất, chữ đi sau)
SO = {"cho": ("Báo sau", 1.0, 0, 30, "giây"), "an": ("Tự ẩn sau", 0, 0, 600, "giây, 0 là hiện tới khi có lại link"),
      "x": ("Vị trí ngang", 50, 0, 100, "% màn hình, 50 là ở giữa"), "y": ("Vị trí dọc", 22, 0, 100, "% màn hình, 0 là mép trên"),
      "co": ("Cỡ chữ", 20, 10, 60, "px")}
CO = (("nguon", "Link bạn đặt cho đồng đội hoặc minion", True), ("dich", "Link đồng đội đặt cho bạn", True),
      ("vao_map", "Báo cả khi vừa vào map mà chưa link", True))
CHU = {"nguon": "Mất Flame Link", "dich": "Mất Flame Link từ đồng đội", "chua": "Chưa có Flame Link"}
MAU = "#ff9d4d"


def cau_hinh(q=None):
    """Luôn trả đủ khóa với giá trị dùng được."""
    q = q if isinstance(q, dict) else {}
    r = {k: q[k] if isinstance(q.get(k), bool) else goc for k, _, goc in CO + (("debug", "", False), ("ngam", "", True))}
    r.update({k: so(q.get(k), goc, a, b, k != "cho") for k, (_, goc, a, b, _) in SO.items()})
    r["mau"] = mau(q.get("mau"), MAU)
    r["phim"] = q["phim"] if isinstance(q.get("phim"), str) and q["phim"] in CHIEU else "Chuột phải"
    r["ten"] = q["ten"].strip()[:200] if isinstance(q.get("ten"), str) and q["ten"].startswith("Metadata/Monsters/") else ""
    r["thu"] = so(q.get("thu"), 0, 0, 1e11, False)
    return r


# ---------- quyết định ----------

def dang_co(hu):
    """Các loại link đang có trong danh sách hiệu ứng."""
    return {"dich" if "target" in ten else "nguon" for ten in hu if LINK in ten}


class TheoDoi:
    """Nhớ đã từng có link nào, để chỉ báo khi thật sự mất."""
    def __init__(self):
        self.quen()

    def quen(self):
        self.tung, self.o_day, self.mat = set(), set(), {}      # o_day: link đã có ở khu này

    def khu_moi(self):
        """Sang khu khác thì đếm lại từ đầu, vẫn nhớ là đã có link."""
        self.mat.clear()
        self.o_day = set()

    def xet(self, cfg, co, gio):
        """Chữ cần báo, rỗng là không báo."""
        self.tung |= co
        self.o_day |= co
        mat = [k for k in ("nguon", "dich") if cfg[k] and k not in co and k in (self.tung if cfg["vao_map"] else self.o_day)]
        if cfg["vao_map"] and not self.tung and not co:
            mat = ["chua"]
        self.mat = {k: self.mat.get(k, gio) for k in mat}
        for k in mat:
            lau = gio - self.mat[k] - cfg["cho"]
            if lau >= 0 and (not cfg["an"] or lau < cfg["an"]):
                return CHU["chua" if k == "nguon" and k not in self.o_day else k]
        return ""


# ---------- đọc ----------

class DocLink:
    """c là ChiSo của overlay.py."""
    def __init__(self, c):
        self.c, self.bo, self.nv, self.khoa = c, DocFlask(c), 0, None

    def doc(self):
        """{"viec": "choi", "cho" hoặc "doi", "moi": vừa sang khu, "noi", "hu"}. "doi" là đang ở màn hình chọn nhân vật."""
        c, bo = self.c, self.bo
        g = c.ptr(c.goc)
        game, nay = c.ptr(g + 144), c.ptr(c.ptr(g + 24) - 16)
        if nay and nay != game and nay in [c.ptr(g + o) for o in DOI_NV]:
            return {"viec": "doi"}
        if not game or nay != game:
            return {"viec": "cho"}
        khu = c.ptr(game + MOC["khu"])
        nv = c.ptr(khu + MOC["nhan_vat"])
        if not nv:
            return {"viec": "cho"}
        moi = self.khoa != (khu, nv)
        if moi or c.ptr(bo.tp[b"Life"] + 8) != nv or c.ptr(bo.tp[b"Buffs"] + 8) != nv:
            self.khoa = None
            tp = thanh_phan(c, nv)
            if not tp.get(b"Life") or not tp.get(b"Buffs"):
                raise OSError("Chưa thấy nhân vật")
            bo.tp, self.khoa = tp, (khu, nv)
        if struct.unpack("<i", c.doc(bo.tp[b"Life"] + MOC["mau"], 4))[0] <= 0:
            return {"viec": "cho", "moi": moi}                 # đã chết
        return {"viec": "choi", "moi": moi, "game": game, "noi": bo.noi(game), "hu": bo.hieu_ung(nv)[0]}


# ---------- thông báo trong game ----------

class FlameLink:
    def __init__(self, lop, gui):
        self.lop, self.may, self.gui = lop, lop.may, gui
        self.cua, self.anh, self.chay, self.hien, self.cu = None, None, False, False, None
        lop.r.after(200, self.nhip)

    def bat(self):
        d = self.may.dat
        return d.get("hien", True) and (d.get("plugin") or {}).get("link", False)

    def luot(self, bo, td, cfg, gio):
        """Một vòng đọc, trả chữ cần hiện."""
        a = bo.doc()
        if a["viec"] == "doi":
            td.quen()
        if a.get("moi"):
            td.khu_moi()
        if a["viec"] != "choi":
            if self.tu:
                self.tu["ds"] = []
            return "", "Flame Link: chờ vào game"
        co = dang_co(a["hu"])
        self.tim_squire(a, co, cfg, gio)
        t = td.xet(cfg, co, gio)
        loi = ""
        if cfg["debug"]:
            ten = sorted(a["hu"], key=lambda t: ("link" not in t, t))
            loi = "Flame Link: %s\n%d hiệu ứng: %s" % ("đang có" if co else "không thấy", len(ten), ", ".join(ten[:40]))
        return "" if a["noi"] else t, loi                      # thị trấn và hideout thì không báo

    def tim_squire(self, a, co, cfg, gio):
        """Giữ sẵn danh sách squire để lúc người chơi bấm là ngắm được ngay."""
        t = self.tu
        if not t or gio < t["hen"] and not a["moi"]:
            return
        t["hen"], t["game"], t["biet"] = gio + .5, a["game"], t["biet"] or "nguon" in co
        if not cfg["ngam"]:
            t["ds"] = []
            return
        ds = t["tim"].quet(a["game"])
        t["ds"] = la_squire(ds, cfg["ten"])
        if not t["ds"] and "nguon" in co:                      # chưa biết squire nào thì xem ai đang mang link
            ten = next((s["ten"] for s in ds if t["tim"].co_link(s)), "")
            if ten:
                self.may.dat["link_cfg"] = {**cfg, "ten": ten}      # dùng ngay, không chờ server gửi lại
                self.gui(su="link_nho", ten=ten)

    def vua_bam(self, h):
        """Người chơi vừa bấm phím Flame Link lúc cửa sổ game h ở trước mặt."""
        t, kh = self.tu, self.may.m.khung(h)
        if not t or not t["game"] or not kh:
            return
        game, bo = t["game"], t["tim"].bo
        con = lambda: (self.bat() and getattr(self.may, "cat_dang", None) is None and not bo.tuy(lambda: bo.chat(game), True)
                       and not bo.tuy(lambda: bo.bang_lon(game), True))
        if bo.game() != game or not con():
            return
        self.may.link_ngam = True
        try:
            vi = t["ngam"].lam(t["tim"], game, h, kh, cau_hinh(self.may.dat.get("link_cfg"))["phim"], t["ds"], con)
        finally:
            self.may.link_ngam = False
        if vi and (vi != KHONG_THAY or t["biet"]):             # nhân vật chưa từng link thì đừng làm phiền
            self.vi = "Ngắm squire: " + vi, time.monotonic() + 3

    def canh_phim(self, tay, ngung):
        """Luồng riêng chỉ xem phím Flame Link, để bấm là ngắm ngay."""
        cu, nghi, q, cfg = True, 0, None, None
        while not ngung.wait(.008 if cfg and cfg["ngam"] else .1):
            try:
                if cfg is None or self.may.dat.get("link_cfg") is not q:
                    q = self.may.dat.get("link_cfg")
                    cfg = cau_hinh(q)
                nay = cfg["ngam"] and tay.dang_giu(cfg["phim"])
                if nay and not cu and time.monotonic() >= nghi:
                    h = tay.chuot.truoc()
                    if h:
                        self.vua_bam(h)
                        nghi = time.monotonic() + .4           # giữ phím thì Windows lặp lại, đừng ngắm liên tục
                cu = nay
            except DOC_LOI:
                cu = True
            except Exception as e:                             # lỗi lạ cũng phải hiện ra, đừng để luồng chết lặng
                cu, self.vi = True, ("Ngắm squire: " + (str(e) or type(e).__name__), time.monotonic() + 3)

    def doc(self):
        from overlay import ChiSo
        m, c, bo, td, self.tu, self.vi = self.may.m, None, None, TheoDoi(), None, ("", 0)
        tay, ngung = Tay(m), threading.Event()
        canh = threading.Thread(target=self.canh_phim, args=(tay, ngung), daemon=True)
        canh.start()
        try:
            while self.bat():
                nghi, kh, t, loi = .25, None, "", ""
                cfg = cau_hinh(self.may.dat.get("link_cfg"))
                try:
                    h = m.game()                               # game ở nền vẫn theo dõi, chỉ không hiện
                    if h:
                        kh = m.khung(h) if m.truoc() else None
                        pid = m.w.DWORD()
                        m.u.GetWindowThreadProcessId(h, ctypes.byref(pid))
                        if not c or c.pid != pid.value:
                            if c:
                                c.dong()
                                c = None
                            c = ChiSo(pid.value)
                            bo = DocLink(c)
                            td.quen()
                            self.tu = {"tim": TimSquire(c), "ngam": Ngam(tay), "ds": [], "game": 0, "biet": False, "hen": 0}
                        t, loi = self.luot(bo, td, cfg, time.monotonic())
                except DOC_LOI as e:                           # đang tải khu, hoặc game vừa cập nhật
                    loi = "Flame Link: " + (str(e) or type(e).__name__)
                    nghi = .5 if c else 3
                if 0 <= time.time() - cfg["thu"] < THU:
                    t = t or CHU["nguon"]
                    nghi = min(nghi, .25)
                if not cfg["debug"]:
                    loi = ""
                if time.monotonic() < self.vi[1]:
                    loi = "\n".join(filter(None, (self.vi[0], loi)))
                self.anh = (kh, t, loi, cfg["x"], cfg["y"], cfg["co"], cfg["mau"]) if kh and (t or loi) else None
                time.sleep(nghi)
        finally:
            ngung.set()
            canh.join()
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
            self.lop.r.after(150, self.nhip)

    def tao(self):
        tk = self.lop.tk
        c = self.cua = tk.Toplevel(self.lop.r, bg="#12161a")
        c.withdraw()
        c.overrideredirect(True)
        c.attributes("-topmost", True, "-alpha", .9)
        self.vien = tk.Frame(c, bg="#12161a")
        self.vien.pack(padx=1, pady=1)                         # hở 1 px cho nền cửa sổ lộ ra làm viền
        self.chu = tk.Label(self.vien, bg="#12161a")
        self.nho = tk.Label(self.vien, bg="#12161a", fg="#f0e6d2", justify="left", wraplength=620, font=("Segoe UI", -13))
        c.update_idletasks()
        u = self.may.m.u
        k = self.lop.chinh.kieu_cua(c)
        u.SetWindowLongW(k, -20, u.GetWindowLongW(k, -20) | 0x20)      # chuột đi xuyên qua

    def ve(self, anh):
        if not anh:
            if self.hien:
                self.cua.withdraw()
                self.hien = False
            self.cu = None
            return
        if anh == self.cu:
            return
        self.cu = anh
        (x, y, w, h), t, loi, px, py, co, m = anh
        if not self.cua:
            self.tao()
        c = self.cua
        c.configure(bg=m)
        self.chu.pack_forget()
        self.nho.pack_forget()
        if t:
            self.chu.configure(text=t, fg=m, font=("Segoe UI", -co, "bold"))
            self.chu.pack(padx=co // 2, pady=co // 5)
        if loi:
            self.nho.configure(text=loi)
            self.nho.pack(padx=8, pady=4)
        c.update_idletasks()
        a, b = c.winfo_reqwidth(), c.winfo_reqheight()
        c.geometry("%dx%d%+d%+d" % (a, b, x + max(0, w - a) * px // 100, y + max(0, h - b) * py // 100))
        if not self.hien:
            self.hien = True
            c.deiconify()
            c.attributes("-topmost", True)


# ---------- trang cài đặt ----------

def cai_dat(b, than, L, N, hang, px, d):
    cfg = cau_hinh(d.get("link_cfg"))
    dat = lambda **k: b.dat(link_cfg={**cau_hinh(b.d.get("link_cfg")), **k})
    MO, XANH = "#adbac4", "#7fd8c4"

    def tich(k, ten):
        h = hang()
        N(h, "Bật" if cfg[k] else "Tắt", lambda: dat(**{k: not cfg[k]}), cfg[k], width=4).pack(side="left", padx=(0, px(8)))
        L(h, ten).pack(side="left")

    def o(k):
        ten, _, a, z, don = SO[k]
        h = hang()
        L(h, ten, width=17, anchor="w").pack(side="left")
        b.o_so(h, "link_" + k, cfg[k], lambda v: dat(**{k: v}), a, z, don, nguyen=k != "cho")

    def luu(t):
        dat(phim=t)
        return ""
    L(than, "Ngắm vào squire", XANH, 14, True).pack(anchor="w")
    tich("ngam", "Bạn bấm Flame Link thì chuột tự nhảy vào squire")
    h = hang()
    L(h, "Phím Flame Link", width=17, anchor="w").pack(side="left")
    o_phim(h, "link_phim", cfg["phim"], luu, "chieu", bo=False, rong=12, co=-px(13)).f.pack(side="left")
    if cfg["ten"]:
        h = hang()
        N(h, "Quên squire này", lambda: dat(ten=""), phu=True).pack(side="left", padx=(0, px(8)))
        L(h, "Squire đã nhớ: " + cfg["ten"].rsplit("/", 1)[-1], MO, 12).pack(side="left")
    L(than, "Báo trong map", XANH, 14, True).pack(anchor="w", pady=(px(6), 0))
    for k, ten, _ in CO:
        tich(k, ten)
    L(than, "Thông báo", XANH, 14, True).pack(anchor="w", pady=(px(6), 0))
    for k in SO:
        o(k)

    def doi():
        from tkinter import colorchooser
        v = colorchooser.askcolor(cfg["mau"], parent=b.f.winfo_toplevel())[1]
        if v:
            dat(mau=v)
    h = hang()
    b.tk.Frame(h, bg=cfg["mau"], width=px(26), height=px(22)).pack(side="left", padx=(0, px(8)))
    N(h, "Đổi màu", doi).pack(side="left", padx=(0, px(8)))
    L(h, "Màu chữ và viền").pack(side="left")
    h = hang()
    N(h, "Xem thử", lambda: dat(thu=round(time.time(), 2))).pack(side="left", padx=(0, px(8)))
    N(h, "Về mặc định", lambda: b.dat(link_cfg=cau_hinh()), phu=True).pack(side="left")
    L(than, "Xem thử cần bật plugin và đang mở game. Trong thị trấn và hideout thì không báo.", MO, 12, wraplength=px(430)).pack(anchor="w")
    tich("debug", "Khung gỡ lỗi: ghi tên các hiệu ứng tool đọc được")
    L(than, "Phần ngắm tự di chuột và bấm lại phím thay bạn. Việc này có thể trái luật của game và làm tài khoản bị khóa.", "#ff8f70", 12, wraplength=px(430)).pack(anchor="w", pady=(px(6), 0))
