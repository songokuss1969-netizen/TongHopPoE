"""Macro click: giữ Ctrl và giữ chuột trái thì bấm chuột trái liên tục, thả một trong hai là dừng.

Tool tự nhả chuột sau mỗi lần bấm, nên GetAsyncKeyState không cho biết ngón tay còn giữ hay không.
Vì vậy đọc Raw Input: sự kiện từ chuột thật có mã thiết bị, sự kiện do phần mềm gửi thì mã là 0.
Chỉ đăng ký Raw Input lúc đang giữ Ctrl trong game. Không chặn, không sửa chuột thật. Không đọc bộ nhớ game.
"""
import ctypes, threading, time

MS, MS_A, MS_B = 50, 20, 1000


def cau_hinh(q=None):
    ms = q.get("ms") if isinstance(q, dict) else None
    return {"ms": int(min(MS_B, max(MS_A, ms))) if type(ms) in (int, float) and ms == ms else MS}


class RawMouse(ctypes.Structure):
    # RAWINPUT của chuột: RAWINPUTHEADER rồi RAWMOUSE
    _fields_ = [("loai", ctypes.c_uint32), ("co", ctypes.c_uint32), ("may", ctypes.c_void_p), ("wp", ctypes.c_size_t),
                ("kieu", ctypes.c_uint16), ("_", ctypes.c_uint16), ("nut", ctypes.c_uint16), ("banh", ctypes.c_uint16), ("tho", ctypes.c_uint32),
                ("x", ctypes.c_int32), ("y", ctypes.c_int32), ("them", ctypes.c_uint32)]


class ThietBi(ctypes.Structure):
    _fields_ = [("trang", ctypes.c_uint16), ("ma", ctypes.c_uint16), ("co", ctypes.c_uint32), ("cua", ctypes.c_void_p)]


DAU = RawMouse.kieu.offset


class ChuotThat:
    """Ngón tay có đang giữ chuột trái không. Tạo và dùng trong cùng một luồng."""
    def __init__(self):
        from ctypes import wintypes as w
        P = ctypes.c_void_p
        u = self.u = ctypes.WinDLL("user32", use_last_error=True)      # bản riêng, khỏi đụng argtypes của Man
        u.CreateWindowExW.restype = P
        u.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD] + [ctypes.c_int] * 4 + [P] * 4
        u.RegisterRawInputDevices.argtypes = [ctypes.POINTER(ThietBi), w.UINT, w.UINT]
        u.GetRawInputData.argtypes = [P, w.UINT, P, ctypes.POINTER(w.UINT), w.UINT]
        u.GetRawInputData.restype = w.UINT
        u.PeekMessageW.argtypes = [ctypes.POINTER(w.MSG), P, w.UINT, w.UINT, w.UINT]
        u.DispatchMessageW.argtypes, u.DispatchMessageW.restype = [ctypes.POINTER(w.MSG)], ctypes.c_ssize_t
        self.msg, self.uint = w.MSG(), w.UINT
        self.giu, self.lan = False, 0
        self.cua = u.CreateWindowExW(0, "STATIC", None, 0, 0, 0, 0, 0, P(-3), None, None, None)      # cửa sổ chỉ nhận tin, không hiện
        if not self.cua:
            raise ctypes.WinError(ctypes.get_last_error())

    def dang_ky(self, co, cua):
        if not self.u.RegisterRawInputDevices(ctypes.byref(ThietBi(1, 2, co, cua)), 1, ctypes.sizeof(ThietBi)):
            raise ctypes.WinError(ctypes.get_last_error())

    def mo(self):
        self.giu = False
        self.dang_ky(0x100, self.cua)          # RIDEV_INPUTSINK: nhận cả khi game ở trước mặt

    def dong(self):
        try:
            self.dang_ky(1, None)              # RIDEV_REMOVE
        finally:
            self.doc()
            self.giu = False

    def doc(self):
        """Nhận hết sự kiện đang chờ rồi cập nhật giu. lan tăng mỗi lần nhấn xuống."""
        u, m = self.u, self.msg
        while u.PeekMessageW(ctypes.byref(m), None, 0, 0, 1):
            if m.message == 0x00FF:
                r, n = RawMouse(), self.uint(ctypes.sizeof(RawMouse))
                if u.GetRawInputData(m.lParam, 0x10000003, ctypes.byref(r), ctypes.byref(n), DAU) == ctypes.sizeof(r) and r.loai == 0 and r.may:
                    if r.nut & 1:
                        self.giu, self.lan = True, self.lan + 1
                    if r.nut & 2:
                        self.giu = False
            u.DispatchMessageW(ctypes.byref(m))
        return self.giu


class Macro:
    def __init__(self, may):
        self.may = may
        self.nghi, self.gio = time.sleep, time.perf_counter
        threading.Thread(target=self.chay, daemon=True).start()

    def bat(self):
        """Cất đồ Stash tự giữ Ctrl để bấm, lúc đó macro đứng yên."""
        d = self.may.dat
        return d.get("hien", True) and (d.get("plugin") or {}).get("macro", False) and getattr(self.may, "cat_dang", None) is None

    def chay(self):
        chuot = that = None
        while True:
            try:
                if not self.bat():
                    self.nghi(.25)
                    continue
                if that is None:
                    from tui_nhat import Chuot
                    chuot, that = Chuot(self.may.m), ChuotThat()
                self.canh(chuot, that)
            except OSError:                    # không đăng ký được chuột: lát nữa thử lại
                self.nghi(2)

    def du(self, chuot, h):
        """Còn đúng Ctrl (không kèm Shift, Alt) và game còn ở trước mặt."""
        return self.bat() and chuot.giu(17) and not chuot.giu(16) and not chuot.giu(18) and chuot.truoc() == h

    def canh(self, chuot, that):
        """Chờ Ctrl. Chuột trái phải nhấn sau Ctrl: đang giữ chuột để đi mà chạm Ctrl thì không tính."""
        trai = True
        while self.bat():
            h = chuot.truoc()
            if not h:
                trai = True
                self.nghi(.1)
                continue
            nay = chuot.giu(1)
            if self.du(chuot, h):
                self.phien(chuot, that, h, nay and not trai)
                nay = True
            trai = nay
            self.nghi(.008)

    def phien(self, chuot, that, h, vua):
        """Từ lúc nhấn Ctrl tới lúc thả. vua: chuột trái vừa nhấn cùng lúc với Ctrl, trước khi kịp đăng ký."""
        that.mo()
        try:
            that.giu = vua and chuot.giu(1)
            while self.du(chuot, h):
                if that.doc():
                    self.lien(chuot, that, h)
                self.nghi(.004)
        finally:
            that.dong()

    def lien(self, chuot, that, h):
        """Lần bấm đầu là của chính người dùng, macro bấm tiếp từ lần thứ hai."""
        lan = that.lan
        while True:
            het = self.gio() + cau_hinh(self.may.dat.get("macro_cfg"))["ms"] / 1000
            while True:
                if not self.du(chuot, h) or not that.doc() or that.lan != lan:
                    return
                con = het - self.gio()
                if con <= 0:
                    break
                self.nghi(min(con, .005))
            chuot.bam(h, 17)                   # tự bỏ qua khi chuột ở ngoài game hoặc trên khung của overlay


def cai_dat(b, than, L, N, hang, px, d):
    ms = cau_hinh(d.get("macro_cfg"))["ms"]
    dat = lambda v: b.dat(macro_cfg=cau_hinh({"ms": v}))
    L(than, "Giữ Ctrl rồi giữ chuột trái: tool bấm chuột trái liên tục. Thả một trong hai là dừng.", "#adbac4", 12, wraplength=px(405)).pack(anchor="w", pady=(0, px(6)))
    h = hang()
    L(h, "Delay mỗi click", width=14, anchor="w").pack(side="left")
    b.o_so(h, "macro_ms", ms, dat, MS_A, MS_B, "ms, từ %d tới %d" % (MS_A, MS_B), nguyen=True)
    h = hang()
    for v in (30, 50, 75, 100, 150, 200):
        N(h, str(v), lambda v=v: dat(v), v == ms).pack(side="left", padx=(0, px(4)))
    L(than, "Số nhỏ thì bấm nhanh hơn. %d ms là khoảng %d click mỗi giây." % (ms, round(1000 / ms)), "#adbac4", 12, wraplength=px(405)).pack(anchor="w", pady=(px(4), 0))
    L(than, "Chỉ chạy khi game ở trước mặt.", "#bbc8d1", 12, wraplength=px(405)).pack(anchor="w", pady=(px(6), 0))
