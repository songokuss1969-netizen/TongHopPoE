"""Chụp màn hình game bằng phím tắt: ảnh vào clipboard để dán (Ctrl+V) và lưu một tệp PNG trong thư mục anh_chup.

Chụp đúng phần cửa sổ game trên màn hình nên có cả khung của overlay. Không đọc bộ nhớ game, không gửi ảnh đi đâu.
"""
import ctypes, glob, os, struct, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
THU_MUC = os.path.join(HERE, "anh_chup")
GIU_LAI = 50
PNG = bytes.fromhex("06f47c55041ad3119a730000f81ef32e")      # CLSID bộ ghi PNG có sẵn trong Windows
P = ctypes.c_void_p


def ten_tep(luc=None):
    goc = os.path.join(THU_MUC, time.strftime("chup_%Y%m%d_%H%M%S", time.localtime(luc)))
    ten, i = goc + ".png", 2
    while os.path.exists(ten):
        ten, i = "%s_%d.png" % (goc, i), i + 1
    return ten


def don():
    """Chỉ giữ các ảnh mới nhất do chính tool chụp."""
    for t in sorted(glob.glob(os.path.join(glob.escape(THU_MUC), "chup_*.png")), key=os.path.getmtime)[:-GIU_LAI]:
        try:
            os.remove(t)
        except OSError:
            pass


class May:
    """Các hàm Windows, bản riêng để khỏi đụng argtypes của Man."""
    def __init__(self):
        from ctypes import wintypes as w
        u, g, k, a = [ctypes.WinDLL(t, use_last_error=True) for t in ("user32", "gdi32", "kernel32", "gdiplus")]
        self.u, self.g, self.k, self.a = u, g, k, a
        I, D = ctypes.c_int, w.DWORD
        for f, ra, vao in ((u.GetDC, P, [P]), (u.ReleaseDC, I, [P, P]), (u.OpenClipboard, I, [P]), (u.SetClipboardData, P, [w.UINT, P]),
                           (u.RegisterClipboardFormatW, w.UINT, [w.LPCWSTR]), (u.DestroyWindow, I, [P]),
                           (u.CreateWindowExW, P, [D, w.LPCWSTR, w.LPCWSTR, D] + [I] * 4 + [P] * 4),
                           (g.CreateCompatibleDC, P, [P]), (g.SelectObject, P, [P, P]), (g.DeleteDC, I, [P]), (g.DeleteObject, I, [P]),
                           (g.CreateDIBSection, P, [P, P, w.UINT, ctypes.POINTER(P), P, D]), (g.BitBlt, I, [P] + [I] * 4 + [P, I, I, D]),
                           (k.GlobalAlloc, P, [w.UINT, ctypes.c_size_t]), (k.GlobalLock, P, [P]), (k.GlobalUnlock, I, [P]), (k.GlobalFree, P, [P]),
                           (a.GdiplusStartup, I, [ctypes.POINTER(ctypes.c_size_t), P, P]), (a.GdiplusShutdown, None, [ctypes.c_size_t]),
                           (a.GdipCreateBitmapFromGdiDib, I, [P, P, ctypes.POINTER(P)]), (a.GdipSaveImageToFile, I, [P, w.LPCWSTR, P, P]), (a.GdipDisposeImage, I, [P])):
            f.restype, f.argtypes = ra, vao

    def chup(self, x, y, w, h):
        """Trả (đầu, điểm ảnh) dạng DIB 24 bit."""
        u, g = self.u, self.g
        dau = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, (w * 3 + 3) // 4 * 4 * h, 0, 0, 0, 0)
        s, bits = u.GetDC(None), P()
        d = g.CreateCompatibleDC(s)
        b = g.CreateDIBSection(d, dau, 0, ctypes.byref(bits), None, 0)
        cu = b and g.SelectObject(d, b)
        try:
            if not b or not g.BitBlt(d, 0, 0, w, h, s, x, y, 0x40CC0020):      # SRCCOPY | CAPTUREBLT: lấy cả cửa sổ trong suốt của overlay
                raise OSError("Windows không cho chụp màn hình")
            g.GdiFlush()
            return dau, ctypes.string_at(bits, (w * 3 + 3) // 4 * 4 * h)
        finally:
            if b:
                g.SelectObject(d, cu)
                g.DeleteObject(b)
            g.DeleteDC(d)
            u.ReleaseDC(None, s)

    def luu(self, dau, diem, tep):
        ma, anh = ctypes.c_size_t(), P()
        if self.a.GdiplusStartup(ctypes.byref(ma), struct.pack("@IPii", 1, 0, 0, 0), None):
            raise OSError("không mở được bộ ghi PNG")
        try:
            loi = self.a.GdipCreateBitmapFromGdiDib(dau, diem, ctypes.byref(anh))
            if not loi:
                loi = self.a.GdipSaveImageToFile(anh, tep, PNG, None)
                self.a.GdipDisposeImage(anh)
            if loi:
                raise OSError("không ghi được tệp ảnh")
        finally:
            self.a.GdiplusShutdown(ma)

    def chep(self, cac):
        """Đặt các (mã định dạng, dữ liệu) vào clipboard."""
        u, k = self.u, self.k
        cua = u.CreateWindowExW(0, "STATIC", None, 0, 0, 0, 0, 0, P(-3), None, None, None)      # clipboard cần một cửa sổ làm chủ
        try:
            for _ in range(20):                                # chương trình khác có thể đang giữ clipboard
                if u.OpenClipboard(cua):
                    break
                time.sleep(.03)
            else:
                return False
            try:
                u.EmptyClipboard()
                duoc = False
                for ma, d in cac:
                    o = k.GlobalAlloc(2, len(d))
                    q = o and k.GlobalLock(o)
                    if not q:
                        continue
                    ctypes.memmove(q, d, len(d))
                    k.GlobalUnlock(o)
                    if u.SetClipboardData(ma, o):
                        duoc = True                            # từ đây Windows giữ vùng nhớ này
                    else:
                        k.GlobalFree(o)
                return duoc
            finally:
                u.CloseClipboard()
        finally:
            if cua:
                u.DestroyWindow(cua)


def lam(w, kh):
    """Chụp khung kh, trả (chụp được, chữ báo)."""
    try:
        dau, diem = w.chup(*kh)
    except OSError as e:
        return False, "Chưa chụp được: %s." % e
    if max(diem[::997]) < 4:
        return False, "Ảnh đen hết. Vào phần hình ảnh của game, chọn Windowed Fullscreen."
    tep = png = None
    try:
        os.makedirs(THU_MUC, exist_ok=True)
        tep = ten_tep()
        w.luu(dau, diem, tep)
        with open(tep, "rb") as f:
            png = f.read()
        don()
    except OSError:
        tep = None
    cac = [(8, dau + diem)]
    if png:
        cac.insert(0, (w.u.RegisterClipboardFormatW("PNG"), png))
    if w.chep(cac):
        return True, "Đã chụp. Sang khung chat, bấm Ctrl+V để dán." + ("" if tep else " Chưa lưu được tệp.")
    return bool(tep), "Đã lưu ảnh, nhưng clipboard đang bận. Bấm phím chụp lại." if tep else "Chưa lưu được ảnh. Bấm phím chụp lại."


class Chup:
    """Nhận yêu cầu từ luồng phím tắt (may.xin_chup). Thông báo cũ được ẩn trước khi chụp nên không lọt vào ảnh."""
    def __init__(self, lop):
        self.lop, self.may = lop, lop.may
        self.cua = self.w = self.ra = None
        self.dang, self.het, self.hien = False, 0, False
        lop.r.after(300, self.nhip)

    def nhip(self):
        cho = 50
        try:
            if self.ra:
                (duoc, chu), self.ra = self.ra, None
                self.bao(chu, duoc)
            if self.hien and time.time() > self.het:
                self.an()
            if getattr(self.may, "xin_chup", False) and not self.dang:
                if self.hien:
                    self.an()
                    cho = 80                                   # chờ màn hình vẽ lại không còn thông báo
                else:
                    self.may.xin_chup = False
                    h = self.may.m.truoc()
                    kh = self.may.m.khung(h) if h else None
                    if kh:
                        self.dang = True
                        threading.Thread(target=self.viec, args=(kh,), daemon=True).start()
        finally:
            self.lop.r.after(cho, self.nhip)

    def viec(self, kh):
        ra = False, "Chưa chụp được. Bấm phím chụp lại."
        try:
            self.w = self.w or May()
            ra = lam(self.w, kh)
        finally:
            self.ra, self.dang = ra, False

    def an(self):
        self.hien = False
        self.cua.withdraw()
        self.cua.update_idletasks()

    def bao(self, chu, duoc):
        kh = self.lop.kh
        if not kh:
            return
        if not self.cua:
            self.cua = self.lop.b.cua_so(.94)
            self.chu = self.lop.tk.Label(self.cua, bg="#12161a", bd=0, padx=16, pady=9)
            self.chu.pack()
            u = self.may.m.u
            h = u.GetParent(self.cua.winfo_id()) or self.cua.winfo_id()
            u.SetWindowLongW(h, -20, u.GetWindowLongW(h, -20) | 0x20)      # chuột bấm xuyên qua
        x, y, W, H = kh
        self.chu.configure(text=chu, fg="#7fd8c4" if duoc else "#ffb779", font=("Segoe UI", -max(14, round(17 * H / 1080)), "bold"), wraplength=round(W * .6))
        self.cua.update_idletasks()
        self.cua.geometry("+%d+%d" % (x + (W - self.cua.winfo_reqwidth()) // 2, y + round(H * .12)))
        self.cua.deiconify()
        self.cua.attributes("-topmost", True)
        self.hien, self.het = True, time.time() + (2.5 if duoc else 6)


def cai_dat(b, than, L, N, hang, px, d):
    if not b.chon:
        L(than, "Đang ở trong game, nhấn phím này để chụp màn hình game. Ảnh có cả khung của overlay.", "#adbac4", 12, wraplength=px(405)).pack(anchor="w", pady=(0, px(6)))
    b.ve_phim(than, L, N, hang, px, d)
    if b.chon:
        return

    def mo():
        try:
            os.makedirs(THU_MUC, exist_ok=True)
            os.startfile(THU_MUC)
        except OSError:
            b.loi = "Chưa mở được thư mục ảnh: " + THU_MUC
    L(than, "Chụp xong, sang khung chat bấm Ctrl+V là dán được ngay.", "#7fd8c4", 13, True, wraplength=px(405)).pack(anchor="w", pady=(px(8), px(4)))
    N(hang(), "Mở thư mục ảnh", mo).pack(side="left")
    L(than, "Tool giữ %d ảnh mới nhất, ảnh cũ hơn tự xóa. Ảnh chỉ nằm trên máy bạn." % GIU_LAI, "#adbac4", 12, wraplength=px(405)).pack(anchor="w", pady=(px(4), 0))
