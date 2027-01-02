"""Ô đặt phím bằng cách nhấn phím, dùng chung cho mọi trang cài đặt của Overlay PoE.

Chỗ nào cần đặt phím thì gọi o_phim(), không tự viết ô khác và không đưa danh sách phím cho người dùng chọn.
Bốn kiểu:
  to_hop  phím tắt của overlay, có thể kèm Ctrl, Alt, Shift
  mot     một phím mà tool sẽ gửi vào game (Auto Flask)
  chieu   phím của một chiêu mà tool sẽ gửi vào game, nhận cả nút chuột phải, giữa và nút bên
  giu     một phím hay nút chuột mà người chơi giữ trong game, Ctrl, Alt, Shift cũng được
"""
import ctypes

DAU = {"`": 0xC0, "-": 0xBD, "=": 0xBB, "[": 0xDB, "]": 0xDD, "\\": 0xDC, ";": 0xBA, "'": 0xDE, ",": 0xBC, ".": 0xBE, "/": 0xBF}
CHU_SO = {c: ord(c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"}
F = {"F%d" % i: 0x6F + i for i in range(1, 13)}
DI_CHUYEN = {"Insert": 0x2D, "Delete": 0x2E, "Home": 0x24, "End": 0x23, "PgUp": 0x21, "PgDn": 0x22}
# Phím dùng một mình được làm phím tắt. Phải khớp TM_TO trong flip_poe2.py và PHIM trong caidatlop.js.
PHIM_LE = {**DI_CHUYEN, "PrintScreen": 0x2C, "Pause": 0x13, "ScrollLock": 0x91, **{"Num%d" % i: 0x60 + i for i in range(10)}}
MOT = {**CHU_SO, **DAU, **F, **DI_CHUYEN, "Space": 0x20, "Tab": 9, **{"Num%d" % i: 0x60 + i for i in range(10)}}
CHIEU = {**MOT, "Chuột phải": 2, "Chuột giữa": 4, "Chuột 4": 5, "Chuột 5": 6}
GIU = {**F, **DI_CHUYEN, "Shift": 0x10, "Ctrl": 0x11, "Alt": 0x12, "Chuột 4": 5, "Chuột 5": 6, "Space": 0x20, "Tab": 9,
       **{"Num %d" % i: 0x60 + i for i in range(10)}, **CHU_SO, **DAU}
MA_GIU = {v: k for k, v in GIU.items()}
PHU = {0x10: "Shift", 0x11: "Ctrl", 0x12: "Alt"}
GOC_PHU = {0xA0: 0x10, 0xA1: 0x10, 0xA2: 0x11, 0xA3: 0x11, 0xA4: 0x12, 0xA5: 0x12}
CHO, HUY, BO = "cho", "huy", "bo"
NEN, NEN_CHO, VIEN, VIEN_CHO, CHU, LOI, MO = "#29333c", "#3b3420", "#4a5965", "#efd28f", "#e9eef2", "#ff8f70", "#adbac4"


def ma_phim(t):
    """'Ctrl+Alt+B' -> (mã phím giữ, mã phím bấm) cho RegisterHotKey."""
    *giu, k = str(t or "").split("+")
    mod = sum({"Alt": 1, "Ctrl": 2, "Shift": 4}.get(x, 0) for x in giu)
    if k.upper() in CHU_SO or k in DAU:
        return (mod, CHU_SO.get(k.upper()) or DAU[k]) if mod else None
    m = F.get(k) or PHIM_LE.get(k)
    return (mod, m) if m else None


def ten_mot(v):
    """Tên chuẩn của phím gửi vào game, sai thì trả chuỗi rỗng."""
    v = v.strip().lower() if isinstance(v, str) else ""
    return next((k for k in MOT if k.lower() == v), "") if v else ""


def doc(kieu, ma, giu=(), bo=True):
    """Người dùng vừa nhấn phím có mã Windows `ma` trong lúc giữ các phím `giu`.
    Trả (CHO|HUY|BO, "") hoặc ("", lý do không nhận) hoặc ("nhan", tên phím)."""
    goc = GOC_PHU.get(ma, ma)
    if ma == 0x1B:
        return HUY, ""
    if ma == 8:
        return (BO, "") if bo else ("", "Ô này phải có một phím. Nhấn phím khác, hoặc Esc để giữ phím cũ.")
    if kieu == "giu":
        return ("nhan", MA_GIU[goc]) if goc in MA_GIU else ("", "Game không dùng được phím này. Nhấn phím khác.")
    if goc in PHU:
        return CHO, ""
    if kieu == "chieu" and ma in (2, 4, 5, 6):
        return "nhan", next(k for k, v in CHIEU.items() if v == ma)
    if ma in (4, 5, 6):
        return "", "Chỗ này không dùng nút chuột được. Nhấn một phím trên bàn phím."
    if ma in (0x5B, 0x5C):
        return "", "Phím Windows đã dành cho Windows. Nhấn phím khác."
    if kieu in ("mot", "chieu"):
        ten = next((k for k, v in MOT.items() if v == ma), "")
        if not ten:
            return "", "Tool không gửi được phím này vào game. Nhấn phím khác."
        return ("", "Chỗ này chỉ nhận một phím, không kèm %s." % "+".join(giu)) if giu else ("nhan", ten)
    ten = next((k for ds in (CHU_SO, DAU, F, PHIM_LE) for k, v in ds.items() if v == ma), "")
    if not ten:
        return "", "Phím này không làm phím tắt được. Nhấn phím khác."
    if not giu and (ten in CHU_SO or ten in DAU):
        return "", "Chỉ %s thì sẽ mất phím đó trong game. Giữ thêm Ctrl, Alt hoặc Shift rồi nhấn %s." % (ten, ten)
    return "nhan", "+".join([t for t in ("Ctrl", "Alt", "Shift") if t in giu] + [ten])


def tu_su_kien(e):
    """Mã Windows và các phím đang giữ của một sự kiện Tk."""
    ma = e.keycode
    if ma == 0x10 and e.keysym == "Shift_R":
        ma = 0xA1
    return ma, [t for t, b in (("Ctrl", 4), ("Alt", 0x20000), ("Shift", 1)) if e.state & b]


def hoi_windows():
    """Hàm trả các mã đang được giữ, hoặc None. Cần cho nút bên của chuột và phím mà Windows không báo cho cửa sổ."""
    if not hasattr(ctypes, "WinDLL"):
        return None
    u = ctypes.WinDLL("user32")
    u.GetAsyncKeyState.argtypes, u.GetAsyncKeyState.restype = [ctypes.c_int], ctypes.c_short
    return lambda ds: {m for m in ds if u.GetAsyncKeyState(m) & 0x8000}


class Nho:
    """Ô nào đang chờ phím. Trang vẽ lại giữa chừng thì ô mới cùng khóa chờ tiếp."""
    khoa = None
    o = None
    loi = {}


def dung():
    """Thôi chờ phím."""
    o, Nho.khoa, Nho.o = Nho.o, None, None
    if o is not None:
        o.hien()


class OPhim:
    """Một ô: hiện phím đang đặt, bấm vào thì chờ, nhấn phím là nhận ngay."""

    def __init__(self, cha, khoa, ten, ghi, kieu, bo, rong, co, nhac, nen, trong):
        import tkinter as tk
        self.khoa, self.ten, self.ghi, self.kieu, self.bo, self.trong = khoa, ten, ghi, kieu, bo, trong
        self.f = tk.Frame(cha, bg=nen)
        self.f.o_phim = self
        self.w = tk.Label(self.f, bg=NEN, fg=CHU, width=rong, font=("Segoe UI", co), pady=4, bd=0, cursor="hand2", highlightthickness=1, highlightbackground=VIEN,
                          highlightcolor=VIEN, takefocus=1)
        self.w.pack(side="left")
        self.nhac = nhac or tk.Label(self.f, bg=nen, fg=MO, font=("Segoe UI", -12 if co < 0 else 9), justify="left", anchor="w", wraplength=210)
        if not nhac:
            self.nhac.pack(side="left", padx=(8, 0))
        w = self.w
        w.bind("<Button-1>", self.bam)
        w.bind("<KeyPress>", self.phim)
        w.bind("<KeyRelease>", self.tha)
        w.bind("<Map>", lambda e: w.focus_set() if self.dang else None)      # ô chưa hiện thì Tk chưa giao tiêu điểm
        w.bind("<FocusOut>", lambda e: w.after(50, self.mat))
        goc = w.winfo_toplevel()
        if not getattr(goc, "co_o_phim", False):                  # bấm ra ngoài ô là thôi chờ
            goc.co_o_phim = True
            goc.bind("<Button-1>", lambda e: dung() if Nho.o is not None and e.widget is not Nho.o.w else None, "+")
        self.hien()
        if self.dang:
            self.bat_dau()

    @property
    def dang(self):
        return Nho.khoa == self.khoa

    def con(self):
        try:
            return bool(self.w.winfo_exists())
        except Exception:
            return False

    def hien(self, giu=()):
        if not self.con():
            return
        d, loi = self.dang, Nho.loi.get(self.khoa, "")
        self.w.configure(text=("+".join(giu) + "+…" if giu else "Nhấn phím…") if d else self.ten or self.trong, bg=NEN_CHO if d else NEN,
                         fg=VIEN_CHO if d else CHU, highlightbackground=VIEN_CHO if d else VIEN, highlightcolor=VIEN_CHO if d else VIEN)
        self.nhac.configure(text=loi or ("Esc: hủy" + ("  •  Backspace: bỏ phím" if self.bo else "") if d else ""), fg=LOI if loi else MO)

    def dat(self, ten, ghi):
        """Trang giữ nguyên ô cũ và chỉ đổi giá trị."""
        self.ten, self.ghi = ten, ghi
        self.hien()

    def bam(self, e=None):
        if self.dang:
            dung()
        else:
            self.bat_dau()
        return "break"

    def bat_dau(self):
        cu = Nho.o
        if not self.dang:
            Nho.loi.clear()
        Nho.khoa, Nho.o = self.khoa, self
        if cu is not None and cu is not self:
            cu.hien()
        self.w.focus_set()
        self.hien()
        hoi = hoi_windows()
        if hoi:
            ds = [m for m in range(2 if self.kieu == "chieu" else 4, 0xE0) if m != 3 and m not in (7, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5) and m not in PHU]
            self.xem(hoi, ds, hoi(ds))

    def xem(self, hoi, ds, cu):
        if not self.con() or Nho.o is not self:
            return
        if self.w.focus_displayof() is self.w:
            nay = hoi(ds)
            for m in nay - cu:
                phu = hoi(PHU)
                self.nhan(m, [t for k, t in ((0x11, "Ctrl"), (0x12, "Alt"), (0x10, "Shift")) if k in phu])
                break
            cu = nay
        self.w.after(25, lambda: self.xem(hoi, ds, cu))

    def mat(self):
        if self.con() and Nho.o is self and self.w.focus_displayof() is not self.w:      # sang cửa sổ khác
            dung()

    def phim(self, e):
        if not self.dang:
            return self.bat_dau() or "break" if e.keysym in ("Return", "space") else None
        ma, giu = tu_su_kien(e)
        if ma not in (0xE5, 0xE7):                                # bộ gõ tiếng Việt đang xử lý, chưa phải phím thật
            self.nhan(ma, giu)
        return "break"

    def tha(self, e):
        if self.dang:
            ma, giu = tu_su_kien(e)
            if ma == 0x2C:                                        # Windows chỉ báo PrintScreen lúc thả
                self.nhan(ma, giu)
            elif GOC_PHU.get(ma, ma) in PHU:
                self.hien([t for t in giu if t != PHU[GOC_PHU.get(ma, ma)]])
            return "break"

    def nhan(self, ma, giu=()):
        if Nho.o is not self:
            return
        kq, x = doc(self.kieu, ma, giu, self.bo)
        if kq == CHO:
            ds = {*giu, PHU[GOC_PHU.get(ma, ma)]}
            return self.hien([t for t in ("Ctrl", "Alt", "Shift") if t in ds])
        if kq == HUY:
            Nho.loi.clear()
            return dung()
        if kq in ("nhan", BO):
            moi = x if kq == "nhan" else ""
            x = "" if moi == self.ten else self.ghi(moi) or ""    # ghi trả lý do nếu chỗ dùng phím không nhận
            if not x:
                self.ten = moi
                Nho.loi.clear()
                return dung()
        Nho.loi = {self.khoa: x}
        self.hien()


def o_phim(cha, khoa, ten, ghi, kieu="to_hop", bo=True, rong=16, co=-13, nhac=None, nen="#12181e", trong="Không đặt"):
    """Ô đặt phím. khoa: tên riêng của ô. ten: phím đang đặt. ghi(tên phím mới, rỗng là bỏ) lưu lại và trả lý do nếu không nhận.
    Trả OPhim, tự xếp chỗ bằng .f.pack() hoặc .f.grid(). nhac: nhãn có sẵn để hiện hướng dẫn và lý do."""
    return OPhim(cha, khoa, ten, ghi, kieu, bo, rong, co, nhac, nen, trong)
