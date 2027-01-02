"""Overlay PoE: chỗ mở riêng cho overlay, không cần mở trang web.

Phần tính giá và giữ sổ vẫn là flip_poe2.py, dùng chung với web nên hai bên luôn thấy cùng một sổ:
web đang mở thì nối vào đó, chưa mở thì tự chạy ngầm. Bấm X là ẩn xuống khay cạnh đồng hồ, overlay vẫn chạy.
Thoát hẳn (nút trong cửa sổ hoặc chuột phải ở khay) mới tắt overlay, web không bị ảnh hưởng.
Khung nổi trong game do tui_may.py vẽ.
"""
import math, re, struct
import ctypes, json, os, socket, subprocess, sys, threading, time, urllib.request, webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import capnhat
from tui_phim import DI_CHUYEN, MOT, o_phim

CONG = int(os.environ.get("FLIP_PORT", "8765"))
TEN = "Overlay PoE"
NEN, NEN2, VIEN, CHU, MO, VANG, XANH, DO = "#12161a", "#1b2229", "#2f3b46", "#e8e2d6", "#97a1a9", "#efd28f", "#7fd8c4", "#ff9a80"
MANG = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def goi(cong, duong, than=None, cho=6):
    q = urllib.request.Request("http://127.0.0.1:%d%s" % (cong, duong), None if than is None else json.dumps(than).encode(), {"X-Flip": "1", "Content-Type": "application/json"})
    with MANG.open(q, timeout=cho) as r:
        return json.load(r)


def co_nghe(cong):
    """Cổng trống thì Windows đợi 2 giây mới báo, nên gõ cửa thật nhanh trước khi hỏi."""
    with socket.socket() as s:
        s.settimeout(.15)
        return s.connect_ex(("127.0.0.1", cong)) == 0


class Noi:
    """Giữ liên lạc với phần tính toán. Chạy ở luồng riêng, cửa sổ chỉ đọc self.tt."""
    def __init__(self):
        self.bao_bang = None
        self.p, self.cong, self.ma, self.muon, self.dong = None, 0, None, "--tat" not in sys.argv, False
        self.tt, self.loi, self.viec, self.co = None, "", [], threading.Event()
        self.dang = False                        # đang gửi việc đi: self.tt còn là số cũ
        self.da_hoi = False
        self.info, self.cap, self.cap_loi = {}, "", ""      # cap: "" | "hoi" | "cai", việc cập nhật đang chờ làm

    def tim(self):
        ban = capnhat.so_ban(HERE)
        for c in ([self.cong] if self.cong else []) + list(range(CONG, CONG + 10)):
            if not co_nghe(c):
                continue
            try:
                d = goi(c, "/api/info", cho=2)
            except (OSError, ValueError):
                continue
            if isinstance(d, dict) and d.get("ban") == ban and d.get("pid"):
                return c, d["pid"]
        return 0, None

    def mo(self):
        if self.p is None or self.p.poll() is not None:
            self.p = subprocess.Popen([sys.executable, "-X", "utf8", os.path.join(HERE, "flip_poe2.py"), "--no-browser", "--nen", "--cha", str(os.getpid())], cwd=HERE,
                                      stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        for _ in range(60):
            if self.dong:
                return 0, None
            c, ma = self.tim() if _ % 2 == 0 else (0, None)
            if c:
                return c, ma
            if self.p.poll() is not None:
                break
            time.sleep(.5)
        return 0, None

    def lam(self, **k):
        self.viec.append(k)
        self.co.set()

    def bat(self, b):
        self.muon = b
        self.lam(lam="bat", bat=b, cua="overlay")

    def nhip(self):
        c, ma = 0, None
        try:
            if self.cong and co_nghe(self.cong):
                self.info = goi(self.cong, "/api/info", cho=4)
                ma = self.info.get("pid")
                c = self.cong if ma else 0
        except (OSError, ValueError):
            pass
        if not c:
            self.tt = None
            c, ma = self.tim()
            if not c:
                c, ma = self.mo()
        if not c:
            self.cong, self.loi = 0, "Chưa chạy được phần tính toán. Đang thử lại."
            return
        self.cong = c
        if ma != self.ma:                    # vừa nối, hoặc bên kia vừa mở lại: bật khung nổi lại nếu đang muốn bật
            self.ma = ma
            if self.muon:
                goi(c, "/api/theomap", {"lam": "bat", "bat": True, "cua": "overlay"}, 20)
        self.dang = bool(self.viec)
        while self.viec:
            try:
                goi(c, "/api/theomap", self.viec.pop(0), 20)
            except urllib.error.HTTPError as e:
                if e.code != 400:
                    raise
                self.bao_bang = json.load(e).get("error", "Không lưu được cài đặt.")
        self.tt = goi(c, "/api/theomap?bang=1", cho=20)
        self.dang = False
        self.loi = ""
        if self.cap:
            viec, self.cap_loi = self.cap, ""
            try:
                self.info = goi(c, "/api/update", {viec: True}, 300)
                self.cap_loi = (self.info.get("cap_nhat") or {}).get("loi") or ""
                self.da_hoi = True
            except (OSError, ValueError):
                self.cap_loi = "không nối được"
            finally:
                self.cap = ""

    def chay(self):
        while not self.dong:
            try:
                self.nhip()
            except (OSError, ValueError) as e:
                self.loi = "" if self.tt else "Đang nối lại."
                print(type(e).__name__)
            self.co.wait(1.5)
            self.co.clear()

    def tat(self):
        self.dong = True
        self.co.set()
        if self.cong:
            try:
                goi(self.cong, "/api/theomap", {"lam": "bat", "bat": False}, 6)
            except (OSError, ValueError):
                pass

    def nap_lai(self):
        """Phần tính toán do trang web mở thì không tắt theo overlay: nhờ nó tự mở lại rồi đợi nó lên."""
        try:
            cu = goi(self.cong, "/api/info", cho=3) if self.cong else {}
            if not cu or cu.get("nen"):
                return
            goi(self.cong, "/api/update", {"mo_lai": True}, 5)
        except (OSError, ValueError):
            return
        het = time.time() + 10
        while time.time() < het:
            time.sleep(.3)
            try:
                if co_nghe(self.cong) and goi(self.cong, "/api/info", cho=2).get("pid") != cu.get("pid"):
                    return
            except (OSError, ValueError):
                pass


def tom(d, noi_loi=""):
    """Từ trạng thái ra chữ cho cửa sổ: (dòng lớn, màu, dòng giải thích, danh sách kiểm)."""
    if not d:
        return noi_loi or "Đang mở…", DO if noi_loi else MO, "Lần đầu có thể mất vài giây.", []
    if not d["chay"]:
        return "Overlay đang tắt", DO if d["loi"] else MO, d["loi"] or "Bấm Bật lại để dùng tiếp.", []
    t = d["tt"] or {}
    ds = [(bool(t.get("game")), "Thấy game đang mở" if t.get("game") else "Chưa thấy Path of Exile 2 đang mở"),
          (bool(t.get("log")), "Đọc được log đổi map" if t.get("log") else "Không tìm thấy file log của game" if t.get("game") else "Chờ game để đọc log"),
          (bool(d["moc"]) and not t.get("den"), "Màn hình chụp ra đen: đổi game sang Windowed Fullscreen" if t.get("den") else "Đã đọc được túi đồ" if d["moc"] else "Chưa thấy túi đồ: cần cho mục Tài sản, vào hideout mở túi khoảng 20 giây")]
    if d["lop"] is False:
        ds.append((False, "Python trên máy thiếu tkinter nên không có khung nổi"))
    if not t.get("game"):
        return "Sẵn sàng, chờ game", XANH, "Mở game là khung nổi tự hiện.", ds
    if d["dang"]:
        return "Đang ở " + d["dang"]["ten"], VANG, "Chỉnh từng plugin trong Cài đặt chung.", ds
    return "Đang chạy cùng game", XANH, "Chỉnh từng plugin trong Cài đặt chung.", ds


class ChiSo:
    """PoE 2, bố cục GameOffsets của bản GameHelper đi kèm trên máy."""
    def __init__(self, pid):
        from ctypes import wintypes as w
        self.pid = pid
        self.k = k = ctypes.WinDLL("kernel32", use_last_error=True)
        p = ctypes.c_void_p
        k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        k.OpenProcess.restype = p
        k.ReadProcessMemory.argtypes = [p, p, p, ctypes.c_size_t, p]
        k.K32EnumProcessModules.argtypes = [p, p, w.DWORD, p]
        k.CloseHandle.argtypes = [p]
        self.h = k.OpenProcess(0x410, False, pid)
        if not self.h:
            raise OSError("Không đọc được tiến trình PoE 2")
        try:
            self.goc = self.tim_game()
            self.nhan_vat = self.life = 0
        except Exception:
            self.dong()
            raise

    def dong(self):
        if self.h:
            self.k.CloseHandle(self.h)
            self.h = None

    def doc(self, dia_chi, n):
        buf = ctypes.create_string_buffer(n)
        if not self.k.ReadProcessMemory(self.h, dia_chi, buf, n, None):
            raise OSError("Đang chờ dữ liệu game")
        return buf.raw

    def ptr(self, dia_chi):
        return int.from_bytes(self.doc(dia_chi, 8), "little")

    def tim_game(self):
        base = ctypes.c_void_p()
        n = ctypes.c_ulong()
        if not self.k.K32EnumProcessModules(self.h, ctypes.byref(base), 8, ctypes.byref(n)) or not base.value:
            raise OSError("Không đọc được module PoE 2")
        dau = base.value
        pe = dau + int.from_bytes(self.doc(dau + 60, 4), "little")
        header = self.doc(pe, 24)
        so = int.from_bytes(header[6:8], "little")
        bang = pe + 24 + int.from_bytes(header[20:22], "little")
        mau = re.compile(rb"\x48\x39\x2d....\x0f\x85....\xb9....\xe8....\x48\x8b\xf8\x48\x89\x44\x24\x50", re.S)
        for i in range(min(so, 96)):
            muc = self.doc(bang + i * 40, 40)
            if not muc.startswith(b".text\0"):
                continue
            size, rva = struct.unpack_from("<II", muc, 8)
            for j in range(0, size, 1048576):
                dc = dau + rva + j
                data = self.doc(dc, min(1048606, size - j))
                khop = mau.search(data)
                if khop:
                    return dc + khop.start() + 7 + struct.unpack_from("<i", data, khop.start()+3)[0]
        raise OSError("Chưa nhận diện được phiên bản PoE 2")

    def tim_life(self, nv):
        bang = self.ptr(self.ptr(nv + 8) + 40)
        dau, cuoi = struct.unpack("<QQ", self.doc(bang + 40, 16))
        ds, het = struct.unpack("<QQ", self.doc(nv + 16, 16))
        if not (0 < cuoi-dau <= 4096 and 0 < het-ds <= 2048 and (cuoi-dau) % 16 == 0):
            raise OSError("Chưa thấy nhân vật")
        for ten, i in struct.iter_unpack("<Qi4x", self.doc(dau, cuoi-dau)):
            if 0 <= i < (het-ds)//8 and self.doc(ten, 5) == b"Life\0":
                return self.ptr(ds + 8*i)
        raise OSError("Chưa thấy Life")

    @staticmethod
    def ty_le(data, offset):
        flat, pct = struct.unpack_from("<ii", data, offset + 16)
        tong, hien = struct.unpack_from("<ii", data, offset + 44)
        toi_da = tong - flat - math.ceil(tong * pct / 10000)
        if not (0 <= flat <= tong <= 100000000 and 0 <= pct <= 10000 and 0 <= hien <= tong):
            raise OSError("Chỉ số chưa hợp lệ")
        return min(100, round(hien * 100 / toi_da)) if toi_da > 0 else None

    def lay(self):
        g = self.ptr(self.goc)
        game = self.ptr(g + 80 + 4*16)
        dau, cuoi = struct.unpack("<QQ", self.doc(g + 16, 16))
        if not (0 < cuoi-dau <= 512 and game and self.ptr(cuoi - 16) == game):
            return None, None
        chat = self.ptr(self.ptr(game + 776) + 1640)
        if not chat or self.ptr(chat + 360) & (1 << 18):
            return None, None
        nv = self.ptr(self.ptr(game + 656) + 1512)
        if not nv:
            return None, None
        if nv != self.nhan_vat or not self.life or self.ptr(self.life + 8) != nv:
            self.life = self.tim_life(nv)
            self.nhan_vat = nv
        data = self.doc(self.life, 576)
        if struct.unpack_from("<Q", data, 8)[0] != nv or struct.unpack_from("<i", data, 480)[0] <= 0:
            return None, None
        return self.ty_le(data, 432), self.ty_le(data, 520)



class AutoFlask:
    TEP_GAME = {"pathofexile.exe", "pathofexile_x64.exe", "pathofexilesteam.exe",
                "pathofexile_x64steam.exe", "pathofexile2.exe", "pathofexile2steam.exe",
                "pathofexileegs.exe", "pathofexile_x64egs.exe", "pathofexile2egs.exe"}

    def __init__(self, r, noi):
        self.r, self.noi = r, noi
        import tkinter as tk
        from types import SimpleNamespace
        import tui_flask
        self.tf = tui_flask
        self.man = self.cua = self.bo_doc = self.doc_flask = self.quai = None
        self.cho = self.lan_gui = 0
        self.tom_tat = tk.StringVar(value="Auto Flask • Tắt")
        self.trang_thai = tk.StringVar(value="Đang đọc chỉ số…")
        self.ly_do, self.vua_bam = tk.StringVar(), tk.StringVar()
        self.cfg = tui_flask.cau_hinh()
        self.chay_luat, self.kq_luat, self.tt = tui_flask.ChayLuat(tui_flask.SO_LUAT), [], None
        self.dang_chay = self.da_nap = self.da_sua = False
        self.hen_luu = None
        self.binh = []
        for ma, ten, mau in (("life", "Life", DO), ("mana", "Mana", "#86caff")):
            b = SimpleNamespace(ma=ma, ten=ten, mau=mau, bat=tk.BooleanVar(), muc=tk.StringVar(value="—"), charge=tk.StringVar(value="—"),
                                xet_charge=tk.BooleanVar(), xet_tac_dung=tk.BooleanVar(), giu_lai=tk.StringVar(),
                                o=[], o_giu=None, gia_tri=[tk.StringVar() for _ in range(3)], lan_bam=-float("inf"), dung=True, soat=tui_flask.SoatPhim())
            self.binh.append(b)
        self.v_thu, self.v_hideout, self.v_tu_bat = (tk.BooleanVar() for _ in range(3))
        self.do_vao_o()

    @property
    def bat(self):
        return self.cfg["chay"]

    @bat.setter
    def bat(self, v):
        self.cfg["chay"] = bool(v)
        self.luu_sau()

    def khoi_dong(self):
        """Bắt đầu vòng đọc, chỉ một lần: khi mở trang Auto Flask, hoặc lúc mở overlay nếu người dùng chọn tự bật lại."""
        if not self.dang_chay:
            self.khoi_tao_man()
            self.dang_chay = True
            self.nhip()

    # cài đặt: self.cfg là bản đang dùng, các ô nhập chỉ để sửa nó
    def do_vao_o(self):
        self.dang_do = True
        for b in self.binh:
            c = self.cfg["binh"][b.ma]
            for v, x in zip(b.gia_tri, (c["nguong"], c["phim"], c["cho"])):
                v.set(str(x))
            b.bat.set(c["bat"])
            b.xet_charge.set(c["xet_charge"])
            b.xet_tac_dung.set(c["xet_tac_dung"])
            b.giu_lai.set(str(c["giu_lai"]))
        for v, k in ((self.v_thu, "thu"), (self.v_hideout, "hideout"), (self.v_tu_bat, "tu_bat")):
            v.set(self.cfg[k])
        self.dang_do = False

    def cap_nhat(self, d):
        """Nạp cài đặt đã lưu đúng một lần, khi vừa nối được với phần tính toán."""
        if self.da_nap or not d or not isinstance(d.get("dat"), dict):
            return
        self.da_nap = True
        if self.da_sua:                      # đã sửa trước khi nối được thì giữ bản vừa sửa
            return self.luu_sau()
        cfg = self.tf.cau_hinh(d["dat"].get("flask_cfg"))
        self.cfg = cfg if cfg["tu_bat"] else self.tf.tat_het(cfg)
        self.do_vao_o()
        for b in self.binh:
            self.doi_binh(b)
        if self.cua is not None:
            self.ve_luat()
        if self.bat and self.co_bat():
            self.khoi_dong()

    def co_bat(self):
        return any(b.bat.get() for b in self.binh) or any(l["bat"] for l in self.cfg["luat"])

    def luu_sau(self):
        """Ngừng sửa nửa giây mới lưu."""
        self.da_sua = True
        if self.hen_luu:
            self.r.after_cancel(self.hen_luu)
        self.hen_luu = self.r.after(500, self.luu)

    def luu(self):
        self.hen_luu = None
        if self.da_nap:
            self.noi.lam(lam="dat", flask_cfg=json.loads(json.dumps(self.cfg)))

    def chot(self):
        """Đóng cửa sổ: gửi nốt cài đặt chưa kịp lưu, vì luồng Noi sắp dừng."""
        if self.hen_luu:
            self.r.after_cancel(self.hen_luu)
            self.hen_luu = None
        elif not any("flask_cfg" in v for v in list(self.noi.viec)):
            return
        if self.da_nap and self.noi.cong:
            try:
                goi(self.noi.cong, "/api/theomap", {"lam": "dat", "flask_cfg": self.cfg}, 4)
            except (OSError, ValueError):
                pass

    def khoi_tao_man(self):
        from tui_may import Man
        self.man = Man()
        u, w = self.man.u, self.man.w
        u.GetCursorPos.argtypes = [ctypes.POINTER(w.POINT)]
        u.GetAsyncKeyState.argtypes = [ctypes.c_int]
        u.GetAsyncKeyState.restype = ctypes.c_short

        class Phim(ctypes.Structure):
            _fields_ = [("vk", w.WORD), ("scan", w.WORD), ("flags", w.DWORD),
                        ("time", w.DWORD), ("extra", ctypes.c_size_t)]

        class Chuot(ctypes.Structure):
            _fields_ = [("x", w.LONG), ("y", w.LONG), ("data", w.DWORD),
                        ("flags", w.DWORD), ("time", w.DWORD), ("extra", ctypes.c_size_t)]

        class SuKien(ctypes.Union):
            _fields_ = [("phim", Phim), ("chuot", Chuot)]

        class Gui(ctypes.Structure):
            _fields_ = [("loai", w.DWORD), ("su_kien", SuKien)]

        self.Gui, self.SuKien, self.Phim = Gui, SuKien, Phim
        u.SendInput.argtypes = [w.UINT, ctypes.POINTER(Gui), ctypes.c_int]
        u.SendInput.restype = w.UINT

    def game(self):
        m = self.man
        h = m.u.GetForegroundWindow()
        if not h or m.ten(h) not in ("Path of Exile", "Path of Exile 2"):
            return None
        pid = m.w.DWORD()
        m.u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        p = m.k.OpenProcess(0x1000, False, pid.value)
        if not p:
            return None
        try:
            tep = ctypes.create_unicode_buffer(1024)
            n = m.w.DWORD(len(tep))
            if not m.k.QueryFullProcessImageNameW(p, 0, tep, ctypes.byref(n)):
                return None
        finally:
            m.k.CloseHandle(p)
        khung = m.khung(h)
        if khung and os.path.basename(tep.value).lower() in self.TEP_GAME:
            return h, pid.value, khung
        return None

    def bam(self, game, phim):
        u = self.man.u
        if self.game() != game or any(u.GetAsyncKeyState(k) & 0x8000
                                      for k in (0x10, 0x11, 0x12, 0x5B, 0x5C, phim)):
            return False
        roi = phim in DI_CHUYEN.values()      # cụm Insert, Home… phải kèm cờ này, không thì Windows hiểu là phím số bên phải
        nut = (self.Gui * 2)(*(self.Gui(1, self.SuKien(phim=self.Phim(phim, 0, co | roi, 0, 0)))
                               for co in (0, 2)))
        if u.GetForegroundWindow() != game[0]:
            return False
        gui = u.SendInput(2, nut, ctypes.sizeof(self.Gui))
        if gui == 1:
            u.SendInput(1, ctypes.byref(nut[1]), ctypes.sizeof(self.Gui))
        return gui == 2

    def nhip(self):
        try:
            self.doc()
        except OSError as e:
            self.trang_thai.set(str(e))
            self.cho = time.monotonic() + 1
            self.ngat()
        finally:
            self.r.after(50, self.nhip)

    def ngat(self):
        if self.bo_doc:
            self.bo_doc.dong()
            self.bo_doc = self.doc_flask = None
        if self.quai:
            self.quai.tat()
            self.quai = None
        self.tt, self.kq_luat = None, []
        self.chay_luat.quen()
        for b in self.binh:
            b.muc.set("—")
            b.charge.set("—")
        self.ly_do.set("")

    def doc(self):
        if not self.bat or not self.noi.muon or self.noi.dong or not (self.noi.tt or {}).get("chay"):
            self.ngat()
            self.trang_thai.set("Plugin đang tắt" if not self.bat else "Overlay đang tắt")
            return
        if not self.co_bat() and not (self.cua is not None and self.cua.winfo_viewable()):
            self.ngat()
            return
        gio = time.monotonic()
        if gio < self.cho:
            return
        h = self.man.u.FindWindowW(None, "Path of Exile 2")
        if not h:
            self.ngat()
            self.trang_thai.set("Chờ Path of Exile 2")
            return
        pid = self.man.w.DWORD()
        self.man.u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        pid = pid.value
        if not self.bo_doc or self.bo_doc.pid != pid:
            self.ngat()
            self.bo_doc = ChiSo(pid)
            self.doc_flask = self.tf.DocFlask(self.bo_doc)
        can_quai = any(d["loai"] == "quai" for l in self.cfg["luat"] if l["bat"] for d in l["dk"]) or self.dang_sua_quai()
        if can_quai and not self.quai:
            self.quai = self.tf.LuongQuai(lambda: ChiSo(pid))
        elif not can_quai and self.quai:
            self.quai.tat()
            self.quai = None
        tt = self.tt = self.doc_flask.doc(gio)
        if tt is None:
            self.chay_luat.quen()
            self.kq_luat = []
            for b in self.binh:
                b.muc.set("—")
            self.trang_thai.set("Tạm dừng • Chờ nhân vật hoặc đóng chat")
            self.ly_do.set("")
            return
        if self.quai:
            tt["quai"] = self.quai.lay(gio)
        self.xet(tt, gio, (h, pid))

    def xet(self, tt, gio, cua_so):
        """Từ trạng thái vừa đọc: cập nhật chữ trên trang, rồi bấm nhiều nhất một phím."""
        uong, cau = [], []
        for b, o, muc in zip(self.binh, tt["binh"], (tt["hp"], tt["mana"])):
            o = o or {"trong": False, "charge": None, "moi_lan": None, "dang_co": self.co_hieu_ung(tt, b)}
            b.muc.set("—" if muc is None else str(muc) + "%")
            b.charge.set("trống" if o["trong"] else "?" if o["charge"] is None else "%d / %d%s" % (o["charge"], o["moi_lan"], " •" if o["dang_co"] else ""))
            nen, vi = self.tf.nen_uong({**self.cfg["binh"][b.ma], "lan_bam": b.lan_bam}, {**o, "muc": muc}, gio)
            soat = b.soat.xem(o["charge"], o["dang_co"], gio)
            if b.bat.get() and not b.dung:
                nen, vi = False, "Ô nhập chưa đúng"
            elif b.bat.get() and o["trong"]:
                nen, vi = False, "Ô bình trống"
            elif b.bat.get() and soat:
                nen, vi = False, soat
            if nen:
                uong.append(b)
            if b.bat.get():
                cau.append(b.ten + ": " + (vi or "sẽ uống"))
        self.kq_luat = [self.chay_luat.xet(i, l, tt, gio) for i, l in enumerate(self.cfg["luat"])]
        self.ly_do.set(" • ".join(cau) + ("\nKhông đọc được: %s. Bình thiếu dữ liệu vẫn uống theo ngưỡng và delay." % ", ".join(tt["thieu"]) if tt["thieu"] else ""))
        dung = self.vi_sao_dung(tt)
        if dung:
            self.chay_luat.quen()
            self.trang_thai.set("Tạm dừng • " + dung)
            return
        if not self.co_bat():
            self.trang_thai.set("Mọi bình và luật đang tắt")
            return
        game = self.game()
        if not game or game[:2] != cua_so:
            self.trang_thai.set("Tạm dừng • Quay lại cửa sổ game")
            return
        self.trang_thai.set("Đang chạy thử • Chỉ báo, không bấm phím" if self.cfg["thu"] else "Đang theo dõi")
        if gio < self.lan_gui + .1:
            return
        if uong:
            b = uong[0]
            phim = self.cfg["binh"][b.ma]["phim"]
            if self.gui_phim(game, phim, "%s %s" % (b.ten, b.muc.get()), gio):
                b.lan_bam = gio
                if not self.cfg["thu"]:
                    b.soat.bam(gio)
            return
        for i, (l, kq) in enumerate(zip(self.cfg["luat"], self.kq_luat)):
            if self.chay_luat.nen_bam(i, l, kq, gio):
                if self.gui_phim(game, l["phim"], l["ten"], gio):
                    self.chay_luat.lan_bam[i] = gio
                return

    def co_hieu_ung(self, tt, b):
        """Đọc được hiệu ứng mà không đọc được món thì vẫn biết bình có đang tác dụng không."""
        return None if tt.get("binh_co") is None else self.binh.index(b) in tt["binh_co"]

    def vi_sao_dung(self, tt):
        noi = tt["noi"]
        if noi is None:                      # không đọc được tên khu thì dựa vào log mà tui_may.py đang đọc
            t = (self.noi.tt or {}).get("tt") or {}
            noi = ("hideout" if "hideout" in str(t.get("khu") or "").lower() else "tran") if t.get("nha") else ""
        if noi == "tran":
            return "Đang ở thị trấn"
        if noi == "hideout" and not self.cfg["hideout"]:
            return "Đang ở hideout"
        if "grace_period" in (tt["hieu_ung"] or {}):
            return "Vừa vào khu, nhân vật còn được bảo vệ"
        return ""

    def gui_phim(self, game, phim, vi, gio):
        if self.cfg["thu"]:
            self.vua_bam.set("Chạy thử %s: sẽ bấm phím %s (%s)" % (time.strftime("%H:%M:%S"), phim, vi))
        elif self.bam(game, MOT[phim]):
            self.vua_bam.set("Vừa bấm %s: phím %s (%s)" % (time.strftime("%H:%M:%S"), phim, vi))
        else:
            self.trang_thai.set("Chưa gửi được phím " + phim)
            return False
        self.lan_gui = gio
        return True

    def doi_binh(self, b):
        """Một ô của bình vừa đổi: đúng hết thì dùng ngay và hẹn lưu, sai thì bình đó tạm dừng."""
        if self.dang_do:
            return
        nguong, phim, delay = [v.get().strip() for v in b.gia_tri]
        phim = self.tf.phim_dung(phim)
        giu = b.giu_lai.get().strip()
        hop_le = (nguong.isascii() and nguong.isdecimal() and len(nguong) <= 2 and 1 <= int(nguong) <= 99,
                  delay.isascii() and delay.isdecimal() and len(delay) <= 5 and 100 <= int(delay) <= 60000,
                  giu.isascii() and giu.isdecimal() and len(giu) <= 3 and int(giu) <= 200)
        for o, dung in zip(b.o + ([b.o_giu] if b.o_giu else []), hop_le):
            o.configure(fg=CHU if dung else DO, bg=NEN2 if dung else "#50282b")
        b.dung = all(hop_le) and bool(phim)
        cu = self.cfg["binh"][b.ma]
        moi = {**cu, "bat": b.bat.get(), "xet_charge": b.xet_charge.get(), "xet_tac_dung": b.xet_tac_dung.get()}
        if b.dung:
            moi.update(nguong=int(nguong), phim=phim, cho=int(delay), giu_lai=int(giu))
        if moi != cu:
            if moi["phim"] != cu["phim"] or moi["bat"] and not cu["bat"]:
                b.soat = self.tf.SoatPhim()
            self.cfg["binh"][b.ma] = moi
            self.luu_sau()
        self.ve_huong_dan()

    def luu_phim(self, b, ten):
        b.gia_tri[1].set(ten)                # ô đang theo dõi biến này nên tự áp dụng và lưu

    def doi_chung(self):
        for v, k in ((self.v_thu, "thu"), (self.v_hideout, "hideout"), (self.v_tu_bat, "tu_bat")):
            self.cfg[k] = v.get()
        self.luu_sau()

    def ve_huong_dan(self):
        self.tom_tat.set("Auto Flask • " + ("Bật" if self.bat and self.co_bat() else "Tắt"))
        if self.cua is None:
            return
        loi = [i.ten for i in self.binh if not i.dung]
        c = self.cfg["binh"]
        trung = c["life"]["phim"] == c["mana"]["phim"]
        self.huong_dan.configure(text=(", ".join(loi) + " tạm dừng • Gõ 1–99%, 100–60000 ms, charge giữ lại 0–200."
                                       if loi else "Life và Mana đang dùng chung phím %s." % c["life"]["phim"] if trung
                                       else "Số thì gõ, phím thì bấm vào ô rồi nhấn phím. Tool tự lưu. Bỏ tích để dừng từng bình."),
                                 fg=DO if loi or trung else MO)

    # ---------- trang cài đặt ----------

    def chu(self, cha, t="", mau=CHU, **kw):
        import tkinter as tk
        return tk.Label(cha, text=t, bg=NEN, fg=mau, font=("Segoe UI", 10), **kw)

    def nut(self, cha, t, lam, chinh=False):
        import tkinter as tk
        return tk.Button(cha, text=t, command=lam, bd=0, padx=10, pady=4, cursor="hand2", font=("Segoe UI", 9, "bold" if chinh else "normal"),
                         bg=XANH if chinh else VIEN, fg=NEN if chinh else CHU, activebackground=VIEN, activeforeground=CHU)

    def tich(self, cha, t, bien, lam):
        import tkinter as tk
        return tk.Checkbutton(cha, text=t, variable=bien, command=lam, bg=NEN, fg=CHU, activebackground=NEN, activeforeground=CHU, selectcolor=NEN2, highlightthickness=0,
                              font=("Segoe UI", 10), anchor="w")

    def o_nhap(self, cha, bien, rong):
        import tkinter as tk
        return tk.Entry(cha, textvariable=bien, width=rong, justify="center", bg=NEN2, fg=CHU, insertbackground=CHU, font=("Segoe UI", 11))

    def tao(self, cha):
        import tkinter as tk
        ngoai = self.cua = tk.Frame(cha, bg=NEN, padx=14, pady=8)
        h = tk.Frame(ngoai, bg=NEN)
        h.pack(fill="x", pady=(0, 6))
        self.the = {}
        for ma, ten in (("binh", "Hai bình"), ("luat", "Luật tự đặt")):
            self.the[ma] = self.nut(h, ten, lambda ma=ma: self.sang(ma)), tk.Frame(ngoai, bg=NEN)
            self.the[ma][0].pack(side="left", padx=(0, 6))
        f = self.the["binh"][1]
        bang = tk.Frame(f, bg=NEN)
        bang.pack(anchor="w")
        for i, ten in enumerate(("Bật", "Bình", "Hiện tại", "Charge", "Ngưỡng %", "Phím", "Delay (ms)")):
            self.chu(bang, ten, MO).grid(row=0, column=i, padx=5, pady=4)
        self.huong_dan = tk.Label(f, bg=NEN, font=("Segoe UI", 9), wraplength=480, justify="left")
        self.nhac_phim = tk.Label(f, bg=NEN, font=("Segoe UI", 9), wraplength=480, justify="left")
        them = tk.Frame(f, bg=NEN)
        for hang, b in enumerate(self.binh, 1):
            lam = lambda *a, b=b: self.doi_binh(b)
            self.tich(bang, "", b.bat, lam).grid(row=hang, column=0)
            self.chu(bang, b.ten, b.mau).grid(row=hang, column=1)
            self.chu(bang, "", b.mau, textvariable=b.muc, width=6).grid(row=hang, column=2)
            self.chu(bang, "", textvariable=b.charge, width=10).grid(row=hang, column=3)
            b.o_phim = o_phim(bang, "af:" + b.ma, b.gia_tri[1].get(), lambda t, b=b: self.luu_phim(b, t), "mot", False, 10, 10, self.nhac_phim, NEN)
            b.gia_tri[1].trace_add("write", lam)
            b.o_phim.f.grid(row=hang, column=5, padx=5, pady=4)
            for col, v, rong in ((4, b.gia_tri[0], 6), (6, b.gia_tri[2], 7)):
                o = self.o_nhap(bang, v, rong)
                o.grid(row=hang, column=col, padx=5, pady=4)
                b.o.append(o)
                v.trace_add("write", lam)
            b.giu_lai.trace_add("write", lam)
            self.chu(them, b.ten, b.mau).grid(row=hang, column=0, padx=(0, 6))
            self.tich(them, "Đủ charge mới uống", b.xet_charge, lam).grid(row=hang, column=1)
            self.tich(them, "Chờ hết tác dụng", b.xet_tac_dung, lam).grid(row=hang, column=2)
            self.chu(them, "Giữ lại").grid(row=hang, column=3, padx=(6, 2))
            b.o_giu = self.o_nhap(them, b.giu_lai, 4)
            b.o_giu.grid(row=hang, column=4)
        self.nhac_phim.pack(anchor="w", padx=5)
        self.chu(f, "", XANH, textvariable=self.trang_thai).pack(anchor="w", pady=(2, 0))
        tk.Label(f, textvariable=self.ly_do, bg=NEN, fg=CHU, font=("Segoe UI", 9), wraplength=480, justify="left").pack(anchor="w")
        tk.Label(f, textvariable=self.vua_bam, bg=NEN, fg=VANG, font=("Segoe UI", 9), wraplength=480, justify="left").pack(anchor="w")
        self.huong_dan.pack(anchor="w", pady=(2, 6))
        self.tich(f, "Chạy thử: chỉ báo lúc nào sẽ bấm, không bấm phím", self.v_thu, self.doi_chung).pack(anchor="w")
        self.tich(f, "Chạy cả trong hideout", self.v_hideout, self.doi_chung).pack(anchor="w")
        self.tich(f, "Tự bật lại khi mở overlay (không chọn thì bình và luật luôn tắt lúc mở)", self.v_tu_bat, self.doi_chung).pack(anchor="w")
        mo = self.nut(f, "Tùy chọn từng bình  ▾", lambda: them.pack_forget() if them.winfo_manager() else them.pack(anchor="w", pady=6))
        mo.pack(anchor="w", pady=(6, 0))
        self.tao_luat(self.the["luat"][1])
        for b in self.binh:
            self.doi_binh(b)
        self.sang("binh")
        self.khoi_dong()

    def sang(self, ma):
        for k, (nut, trang) in self.the.items():
            nut.configure(bg=XANH if k == ma else VIEN, fg=NEN if k == ma else CHU)
            trang.pack_forget()
        self.the[ma][1].pack(fill="both", expand=True)

    # ---------- luật tự đặt ----------

    def tao_luat(self, f):
        import tkinter as tk
        self.sua, self.xem_hu, self.dau = None, False, []
        self.chu(f, "", XANH, textvariable=self.trang_thai).pack(anchor="w")
        tk.Label(f, textvariable=self.vua_bam, bg=NEN, fg=VANG, font=("Segoe UI", 9), wraplength=480, justify="left").pack(anchor="w")
        cuon = tk.Canvas(f, bg=NEN, highlightthickness=0, width=500, height=360)
        thanh = tk.Scrollbar(f, command=cuon.yview)
        cuon.configure(yscrollcommand=thanh.set)
        thanh.pack(side="right", fill="y")
        cuon.pack(side="left", fill="both", expand=True)
        self.than = tk.Frame(cuon, bg=NEN)
        o = cuon.create_window(0, 0, window=self.than, anchor="nw")
        cuon.bind("<Configure>", lambda e: cuon.itemconfigure(o, width=e.width))
        self.than.bind("<Configure>", lambda e: cuon.configure(scrollregion=(0, 0, e.width, e.height)))

        def lan(e):
            if cuon.winfo_viewable() and self.than.winfo_height() > cuon.winfo_height():
                cuon.yview_scroll(-1 if e.delta > 0 else 1, "units")
        cuon.bind_all("<MouseWheel>", lan, "+")
        self.ve_luat()
        self.ve_dau()

    def dang_sua_quai(self):
        """Đang mở một luật có điều kiện quái để sửa thì cũng quét, để dấu đúng sai hiện được."""
        l = self.luat_sua() if self.cua is not None and self.cua.winfo_viewable() else None
        return bool(l) and any(d["loai"] == "quai" for d in l["dk"])

    def luat_sua(self):
        return self.cfg["luat"][self.sua] if self.sua is not None and self.sua < len(self.cfg["luat"]) else None

    def doi_luat(self, ve=True):
        """Luật vừa đổi: các mốc "đúng liên tục" đếm lại từ đầu."""
        self.chay_luat.quen()
        self.kq_luat = []
        self.luu_sau()
        self.ve_huong_dan()
        if ve:
            self.ve_luat()

    def ve_luat(self):
        for w in self.than.winfo_children():
            w.destroy()
        self.dau = []
        if self.luat_sua() is None:
            self.sua = None
            self.ve_ds_luat()
        else:
            self.ve_sua_luat(self.luat_sua())

    def ve_ds_luat(self):
        import tkinter as tk
        f, ds = self.than, self.cfg["luat"]
        tk.Label(f, text="Luật bấm phím khi mọi điều kiện đều đúng. Hai bình luôn được xét trước.", bg=NEN, fg=MO, font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 6))
        for i, l in enumerate(ds):
            h = tk.Frame(f, bg=NEN)
            h.pack(fill="x", pady=2)
            v = tk.BooleanVar(value=l["bat"])
            o = self.tich(h, "", v, lambda l=l, v=v: (l.update(bat=v.get() and bool(l["dk"]) and bool(l["phim"])), self.doi_luat()))
            o.v = v
            o.pack(side="left")
            dau = self.chu(h, "•", MO, width=2)
            dau.pack(side="left")
            self.dau.append((i, None, dau))
            self.chu(h, l["ten"], width=22, anchor="w").pack(side="left")
            self.chu(h, "Phím " + (l["phim"] or "?"), VANG, width=8).pack(side="left")
            self.nut(h, "Sửa", lambda i=i: self.mo_luat(i)).pack(side="left", padx=4)
            self.nut(h, "Xóa", lambda i=i: self.xoa_luat(i)).pack(side="left")
            loi = self.tf.canh_bao(l, self.cfg)
            if loi:
                tk.Label(f, text=loi, bg=NEN, fg=DO, font=("Segoe UI", 9), wraplength=460, justify="left").pack(anchor="w", padx=28)
        if len(ds) < self.tf.SO_LUAT:
            self.nut(f, "+ Thêm luật", self.them_luat, True).pack(anchor="w", pady=8)

    def them_luat(self):
        self.cfg["luat"].append({"ten": "Luật %d" % (len(self.cfg["luat"]) + 1), "phim": "3", "nghi": 1.0, "bat": False, "dk": []})
        self.chay_luat.lan_bam[len(self.cfg["luat"]) - 1] = -math.inf
        self.sua = len(self.cfg["luat"]) - 1
        self.doi_luat()

    def xoa_luat(self, i):
        del self.cfg["luat"][i]
        del self.chay_luat.lan_bam[i]
        self.chay_luat.lan_bam.append(-math.inf)
        self.doi_luat()

    def mo_luat(self, i):
        self.sua = i
        self.ve_luat()

    def o_luat(self, cha, goc, rong, doc):
        """Ô nhập của luật. doc(chữ) trả True nếu nhận; sai thì tô đỏ và giữ giá trị cũ."""
        import tkinter as tk
        v = tk.StringVar(value=str(goc))
        o = self.o_nhap(cha, v, rong)
        o.v = v

        def doi(*_):
            dung = doc(v.get().strip())
            o.configure(fg=CHU if dung else DO, bg=NEN2 if dung else "#50282b")
            if dung:
                self.doi_luat(False)
                self.ve_canh_bao()
        v.trace_add("write", doi)
        return o

    def ve_canh_bao(self):
        if self.luat_sua() and self.nhac.winfo_exists():
            self.nhac.configure(text=self.tf.canh_bao(self.luat_sua(), self.cfg))

    def so_luat(self, d, k, han, nguyen):
        def doc(t):
            try:
                x = self.tf.so(float(t.replace(",", ".")), None, *han, nguyen)
            except ValueError:
                x = None
            if x is not None:
                d[k] = x
            return x is not None
        return doc

    def ve_sua_luat(self, l):
        import tkinter as tk
        f = self.than

        def dat(k, x, dung=True):
            if dung:
                l[k] = x
            return dung
        h = tk.Frame(f, bg=NEN)
        h.pack(fill="x", pady=4)
        self.nut(h, "‹ Danh sách", lambda: self.mo_luat(None)).pack(side="left", padx=(0, 10))
        self.chu(h, "Tên").pack(side="left")
        self.o_luat(h, l["ten"], 10, lambda t: dat("ten", t, 0 < len(t) <= 30)).pack(side="left", padx=4)
        self.chu(h, "Phím").pack(side="left")
        nhac = tk.Label(f, bg=NEN, font=("Segoe UI", 9), wraplength=470, justify="left")
        o_phim(h, "luat:%d" % self.sua, l["phim"], lambda t: (l.update(phim=t), self.doi_luat(False), self.ve_canh_bao()) and "", "mot", False, 9, 10, nhac, NEN).f.pack(side="left", padx=4)
        self.chu(h, "Nghỉ").pack(side="left")
        self.o_luat(h, l["nghi"], 5, self.so_luat(l, "nghi", (.1, 60), False)).pack(side="left", padx=4)
        self.chu(h, "giây").pack(side="left")
        self.nhac = tk.Label(f, bg=NEN, fg=DO, font=("Segoe UI", 9), wraplength=470, justify="left")
        nhac.pack(anchor="w")
        self.nhac.pack(anchor="w")
        self.ve_canh_bao()
        for j, d in enumerate(l["dk"]):
            self.ve_dk(f, l, j, d)
        h = tk.Frame(f, bg=NEN)
        h.pack(fill="x", pady=8)
        if len(l["dk"]) < self.tf.SO_DK:
            m = tk.Menubutton(h, text="+ Thêm điều kiện", bg=XANH, fg=NEN, font=("Segoe UI", 9, "bold"), padx=10, pady=4, cursor="hand2")
            m.menu = m["menu"] = tk.Menu(m, tearoff=0)
            for loai, (ten, _) in self.tf.DIEU_KIEN.items():
                m.menu.add_command(label=ten, command=lambda loai=loai: (l["dk"].append(self.tf.doc_dk({"loai": loai})), self.doi_luat()))
            m.pack(side="left", padx=(0, 6))
        self.nut(h, "Hiệu ứng đang có", self.doi_xem_hu).pack(side="left")
        if self.xem_hu:
            hu = (self.tt or {}).get("hieu_ung")
            tk.Label(f, text="Chưa đọc được hiệu ứng nào. Vào game rồi bấm lại." if not hu else "Bấm một tên để đưa vào luật:", bg=NEN, fg=MO, font=("Segoe UI", 9)).pack(anchor="w")
            for ten, (con, chong) in sorted((hu or {}).items()):
                t = ten + ("  x%d" % chong if chong > 1 else "") + ("" if con > 99999 else "  %.1f giây" % con)
                x = tk.Label(f, text=t, bg=NEN, fg=VANG, cursor="hand2", font=("Segoe UI", 9))
                x.pack(anchor="w", padx=8)
                x.bind("<Button-1>", lambda e, ten=ten: self.chon_hu(l, ten))

    def doi_xem_hu(self):
        self.xem_hu = not self.xem_hu
        self.ve_luat()

    def chon_hu(self, l, ten):
        """Điền vào điều kiện hiệu ứng còn trống, không có thì thêm điều kiện mới."""
        d = next((d for d in l["dk"] if d["loai"] in ("hieu_ung", "sap_het") and not d["ten"]), None)
        if d:
            d["ten"] = ten[:80]
        elif len(l["dk"]) < self.tf.SO_DK:
            l["dk"].append(self.tf.doc_dk({"loai": "hieu_ung", "ten": ten}))
        self.xem_hu = False
        self.doi_luat()

    def ve_dk(self, f, l, j, d):
        import tkinter as tk
        ten, ds = self.tf.DIEU_KIEN[d["loai"]]
        h = tk.Frame(f, bg=NEN, highlightthickness=1, highlightbackground=VIEN, padx=6, pady=4)
        h.pack(fill="x", pady=2)
        tren, duoi = tk.Frame(h, bg=NEN), tk.Frame(h, bg=NEN)
        tren.pack(fill="x")
        duoi.pack(fill="x")
        dau = self.chu(tren, "•", MO, width=2)
        dau.pack(side="left")
        self.dau.append((self.sua, j, dau))
        self.chu(tren, ten, VANG).pack(side="left", padx=(0, 6))
        for k, kieu, _, han, sau in ds:
            if kieu == "chon":
                v = tk.StringVar(value=han[d[k]])
                o = tk.OptionMenu(tren, v, *han, command=lambda x, k=k, han=han: (d.update({k: han.index(x)}), self.doi_luat(False), self.ve_canh_bao()))
                o.v = v
                o.configure(bg=NEN2, fg=CHU, activebackground=VIEN, activeforeground=CHU, bd=0, highlightthickness=0, font=("Segoe UI", 9))
            elif kieu == "chu":
                o = self.o_luat(tren, d[k], 18, lambda t, k=k, han=han: len(t) <= han and (d.update({k: t.lower()}) or True))
            else:
                o = self.o_luat(tren, d[k], 4, self.so_luat(d, k, han, kieu == "so"))
            o.pack(side="left", padx=2)
            if sau:
                self.chu(tren, sau).pack(side="left")
        self.chu(duoi, "Đúng liên tục trong", MO).pack(side="left", padx=(26, 2))
        self.o_luat(duoi, d["giu"], 4, self.so_luat(d, "giu", (0, 5), False)).pack(side="left")
        self.chu(duoi, "giây", MO).pack(side="left", padx=2)
        self.nut(duoi, "Bỏ", lambda: (l["dk"].pop(j), l.update(bat=l["bat"] and bool(l["dk"])), self.doi_luat())).pack(side="right")

    def ve_dau(self):
        """Dấu đúng sai ngay lúc này cạnh mỗi luật và điều kiện."""
        for i, j, w in self.dau:
            kq = self.kq_luat[i] if i < len(self.kq_luat) else None
            dung = None if not kq or j is not None and j >= len(kq) else all(kq) if j is None else kq[j]
            t, mau = ("•", MO) if dung is None else ("✓", XANH) if dung else ("✕", DO)
            if w.cget("text") != t:
                w.configure(text=t, fg=mau)
        self.r.after(250, self.ve_dau)


class CaiDat:
    def __init__(self, chu):
        self.chu, self.noi = chu, chu.noi
        self.cua = self.ky = self.lan = self.bao = self.ct_cu = None
        self.nut = {}
        self.trang = "cd"

    def tao(self):
        import tkinter as tk
        from tui_may import Bang, CO_GUONG, NEN_BANG
        p = self.cua = tk.Frame(self.chu.r, bg=NEN)
        self.chu.r.bind("<Escape>", lambda e: self.dong())
        trai = tk.Frame(p, bg=NEN2, padx=10, pady=14)
        trai.pack(side="left", fill="y")
        tk.Button(trai, text="‹  Quay lại", command=self.dong, bg=NEN2, fg=VANG, bd=0,
                  font=("Segoe UI", 11, "bold"), cursor="hand2").pack(anchor="w", padx=6, pady=(0,16))
        for ma, ten in (("cd", "Cài đặt chung"), ("hd", "Hướng dẫn"), ("lv", "Leveling"), ("pm", "Profit map"), ("af", "Auto Flask"), ("radar", "Radar"), ("rune", "Runecraft Helper"), ("atlas", "Atlas"), ("guong", "Grand Mirror\nĐang phát triển\nĐừng dùng"), ("nk_at", "Nhật ký Atlas"), ("wisp", "Ritual Wisp Alert"), ("nhat", "Pickup Helper"), ("gia", "Loot Value"), ("link", "Flame Link"), ("cat", "Cất đồ Stash"), ("macro", "Macro click")):
            if ma in ("guong","nk_at") and not CO_GUONG:
                continue
            if ma == "lv":
                tk.Label(trai, text="PLUGIN", fg=MO, bg=NEN2, font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=10, pady=(22,6))
            nut = tk.Button(trai, text=ten, command=lambda ma=ma: self.chon(ma), anchor="w",
                            font=("Segoe UI", 10, "bold"), width=15, padx=12, pady=4, bd=0,
                            activebackground=VIEN, activeforeground=CHU, cursor="hand2")
            nut.pack(fill="x", pady=2)
            self.nut[ma] = nut
        tk.Button(trai, text="Auto Flip  ↗", command=self.chu.auto_flip, anchor="w", font=("Segoe UI", 10, "bold"), width=15, padx=12, pady=4, bd=0,
                  bg=NEN2, fg=CHU, activebackground=VIEN, activeforeground=CHU, cursor="hand2").pack(fill="x", pady=2)      # nằm trên trang web, mở bằng trình duyệt

        self.phai = tk.Frame(p, bg=NEN)
        self.phai.pack(side="left", fill="both", expand=True)
        self.tieu_de = tk.Label(self.phai, bg=NEN, fg=VANG, font=("Segoe UI", 14, "bold"), anchor="w")
        self.cong_tac = tk.Button(self.phai, command=self.doi, bd=0, padx=12, pady=6, cursor="hand2")
        self.cach_dung = tk.Button(self.phai, text="Cách dùng", command=lambda: self.huong_dan(self.trang), bd=0, padx=12, pady=6, cursor="hand2",
                                   bg=VIEN, fg=VANG, activebackground=NEN2, activeforeground=VANG)
        self.tieu_de.pack(fill="x", padx=16, pady=(16,8))
        self.khung = tk.Frame(self.phai, bg=NEN_BANG)
        self.bang = Bang(self.khung, self.gui)
        self.bang.flask = self.chu.flask
        self.bang.mo_trang = set(self.nut) - {"cd", "hd"}
        self.chon("cd")

    def doi(self, ma=None):
        self.bang.so.chot_het()
        ma = ma or self.trang
        if ma == "af":
            f = self.chu.flask
            f.bat = not f.bat
            f.doi_binh(f.binh[0])
        else:
            self.bang.dat(plugin={ma: not self.bang.bat(ma)})
        self.hien_cong_tac()
        self.bang.ve()

    def hien_cong_tac(self):
        nay = self.trang, self.trang not in ("cd", "hd") and self.bang.bat(self.trang), self.chu.flask.cua
        if nay == self.ct_cu:                    # không đổi thì đừng đụng, xếp lại là nháy
            return
        self.ct_cu = nay
        if self.trang in ("cd", "hd"):
            self.cong_tac.place_forget()
            self.cach_dung.place_forget()
            return
        bat = self.bang.bat(self.trang)
        self.cong_tac.configure(text="Đang bật • Tắt" if bat else "Đã tắt • Bật", bg=XANH if bat else VIEN,
                                fg=NEN if bat else CHU)
        self.cong_tac.place(relx=1, x=-16, y=14, anchor="ne")
        self.cong_tac.lift()
        self.cach_dung.place(relx=1, x=-26 - self.cong_tac.winfo_reqwidth(), y=14, anchor="ne")
        self.cach_dung.lift()

    def chon(self, ma):
        self.bang.so.chot_het()
        self.trang = ma
        self.hien_cong_tac()
        for k, nut in self.nut.items():
            nut.configure(bg=XANH if k == ma else NEN2, fg=NEN if k == ma else CHU)
        self.tieu_de.configure(text="Grand Mirror" if ma=="guong" else self.nut[ma].cget("text"))
        self.ngung_nghe()
        if ma == "af":
            self.khung.pack_forget()
            if self.chu.flask.cua is None:
                self.chu.flask.tao(self.phai)
            self.chu.flask.cua.pack(fill="both", expand=True)
            return
        if self.chu.flask.cua is not None:
            self.chu.flask.cua.pack_forget()
        self.khung.pack(fill="both", expand=True)
        b = self.bang
        b.nhom, b.muc = ma, {"cd":"plug", "hd":"huong", "lv":"lua", "pm":"chay", "radar":"radar", "rune":"rune", "atlas":"atlas", "guong":"guong", "nk_at":"nk_at", "wisp":"wisp", "nhat":"nhat", "gia":"gia", "link":"link", "cat":"cat", "macro":"macro"}[ma]
        b.chon = b.xoa = b.cs = b.truoc = None
        b.trang = 0
        b.o = b.loi = b.go = ""
        b.huong = None
        b.ve()

    def huong_dan(self, ma=None):
        """Mở trang Hướng dẫn, có mã thì vào thẳng bài của plugin đó."""
        self.mo()
        self.chon("hd")
        self.bang.huong = ma
        self.bang.ve()

    def ngung_nghe(self):
        if self.bang.cg_gui is not None:
            self.gui(su="them_nghe", id=None)
            self.bang.cg_gui = None
            self.bang.muc = "map"

    def gui(self, su, **x):
        if su == "viec":
            self.noi.bat(False)
        elif su == "phim":
            self.noi.lam(lam="trang", trang=x["viec"])
        elif su in ("dat", "cost"):
            self.noi.lam(lam=su, **x["d"])
        elif su == "them":
            self.noi.lam(**x["d"])
        elif su == "hien":
            self.noi.lam(lam="dat", **x)
        elif su == "plugin":
            self.doi(x["ma"])
        elif su == "mo_trang":
            self.bang.f.after_idle(lambda: self.chon(x["ma"]))
        else:
            self.noi.lam(lam={"xoa_map":"xoa", "farm":"chon_farm"}.get(su, su), **x)

    def mo(self, trang=None, an=False):
        if self.chu.cu_roi and self.chu.r.state() == "withdrawn" and self.chu.mo_lai(True, "cd"):
            return
        if self.cua is None:
            self.tao()
        if trang in self.nut:
            self.chon(trang)
        self.chu.trang_chu.pack_forget()
        self.cua.pack(fill="both", expand=True)
        self.chu.r.minsize(self.chu.px(690), self.chu.px(500))
        if not an:
            self.chu.r.deiconify()
            self.chu.r.lift()
            self.chu.r.focus_force()
        self.ky = None
        self.cap_nhat(self.noi.tt)

    def dong(self):
        self.bang.so.chot_het()
        self.ngung_nghe()
        self.cua.pack_forget()
        self.chu.r.minsize(1,1)
        self.chu.trang_chu.pack(fill="both", expand=True)

    def cap_nhat(self, d):
        if not d:
            return
        extra = d.get("bang") or {}
        lan = extra.get("mo_bang", 0)
        can_mo = self.lan is not None and lan and lan != self.lan
        self.lan = lan
        if can_mo:
            self.mo()
            return
        if self.cua is None or not self.cua.winfo_manager() or self.noi.viec or self.noi.dang:
            return
        dat = {**d.get("dat", {}), **extra}
        if self.noi.bao_bang:
            self.bang.loi, self.noi.bao_bang = self.noi.bao_bang, None
            self.ky = None
        if extra.get("bao_bang") and self.bao != extra["bao_bang"]:
            self.bao = extra["bao_bang"]
            self.bang.loi = self.bao[1]
        if dat != self.ky:
            self.ky = dat
            if self.trang == "af":
                self.bang.nap(dat)
            else:
                self.bang.nhan(dat)
            self.hien_cong_tac()


class Khay:
    """Biểu tượng cạnh đồng hồ. Có cửa sổ ẩn và luồng riêng; việc người dùng bấm nằm trong self.viec: mo, doi, lai, thoat."""
    LOP = "FlipKhay_%d" % CONG
    BAM, MO = 0x8001, 0x8002                 # BAM: Windows báo chuột trên biểu tượng; MO: icon ngoài desktop được bấm lần nữa

    def __init__(self, hinh, ten, tt):
        self.hinh, self.ten, self.tt = hinh, ten, tt
        self.viec, self.co, self.h, self.da_nhac = [], False, None, False
        self.xong = threading.Event()
        self.luong = threading.Thread(target=self.chay, daemon=True)
        self.luong.start()
        self.xong.wait(3)

    def chay(self):
        try:
            self.dung()
        except (AttributeError, OSError) as e:
            self.co = False
            print(type(e).__name__)
        self.xong.set()

    def dung(self):
        from ctypes import wintypes as w
        P = ctypes.c_void_p
        u, s, k = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("shell32"), ctypes.WinDLL("kernel32")
        HAM = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, P, w.UINT, w.WPARAM, w.LPARAM)

        class Lop(ctypes.Structure):
            _fields_ = [("style", w.UINT), ("ham", HAM), ("a", ctypes.c_int), ("b", ctypes.c_int), ("inst", P), ("icon", P), ("tro", P), ("nen", P), ("menu", w.LPCWSTR), ("ten", w.LPCWSTR)]

        class Tin(ctypes.Structure):         # NOTIFYICONDATAW
            _fields_ = [("cb", w.DWORD), ("h", P), ("id", w.UINT), ("co", w.UINT), ("tin", w.UINT), ("icon", P), ("ten", w.WCHAR * 128), ("tt", w.DWORD), ("mat", w.DWORD),
                        ("nd", w.WCHAR * 256), ("han", w.UINT), ("tieu_de", w.WCHAR * 64), ("loai", w.DWORD), ("guid", ctypes.c_byte * 16), ("to", P)]
        for h, tra, ds in ((k.GetModuleHandleW, P, [w.LPCWSTR]), (u.DefWindowProcW, ctypes.c_ssize_t, [P, w.UINT, w.WPARAM, w.LPARAM]), (u.RegisterClassW, w.ATOM, [P]),
                           (u.CreateWindowExW, P, [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD] + [ctypes.c_int] * 4 + [P] * 4), (u.DestroyWindow, w.BOOL, [P]),
                           (u.LoadImageW, P, [P, w.LPCWSTR, w.UINT, ctypes.c_int, ctypes.c_int, w.UINT]), (u.LoadIconW, P, [P, P]), (u.CreatePopupMenu, P, []), (u.DestroyMenu, w.BOOL, [P]),
                           (u.AppendMenuW, w.BOOL, [P, w.UINT, ctypes.c_size_t, w.LPCWSTR]), (u.SetMenuDefaultItem, w.BOOL, [P, w.UINT, w.UINT]),
                           (u.TrackPopupMenu, ctypes.c_int, [P, w.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, P, P]), (u.SetForegroundWindow, w.BOOL, [P]),
                           (u.PostMessageW, w.BOOL, [P, w.UINT, w.WPARAM, w.LPARAM]), (u.GetMessageW, ctypes.c_int, [P, P, w.UINT, w.UINT]), (u.DispatchMessageW, ctypes.c_ssize_t, [P]),
                           (s.Shell_NotifyIconW, w.BOOL, [w.DWORD, P])):
            h.restype, h.argtypes = tra, ds
        self.u = u
        inst = k.GetModuleHandleW(None)
        lai = u.RegisterWindowMessageW("TaskbarCreated")      # Explorer vừa mở lại: khay trống trơn, phải đặt biểu tượng lại
        icon = u.LoadImageW(None, self.hinh, 1, u.GetSystemMetrics(49), u.GetSystemMetrics(50), 0x10) or u.LoadIconW(None, 32512)

        def gui(viec, co=7, **x):
            t = Tin(cb=ctypes.sizeof(Tin), h=self.h, id=1, co=co, tin=self.BAM, icon=icon, ten=self.ten, **x)
            return bool(s.Shell_NotifyIconW(viec, ctypes.byref(t)))
        self.bao = lambda tieu_de, nd: gui(1, 0x10, tieu_de=tieu_de, nd=nd, loai=1)

        def menu():
            d, m, p = self.tt(), u.CreatePopupMenu(), w.POINT()
            u.AppendMenuW(m, 0, 1, "Mở cửa sổ")
            u.AppendMenuW(m, 0 if d else 1, 2, "Tắt overlay" if not d or d["chay"] else "Bật lại overlay")
            u.AppendMenuW(m, 0x800, 0, None)
            u.AppendMenuW(m, 0, 4, "Khởi động lại")
            u.AppendMenuW(m, 0, 3, "Thoát hẳn")
            u.SetMenuDefaultItem(m, 1, 0)
            u.GetCursorPos(ctypes.byref(p))
            u.SetForegroundWindow(self.h)                     # thiếu dòng này thì bấm ra ngoài menu không tự đóng
            n = u.TrackPopupMenu(m, 0x100 | 0x80 | 0x2, p.x, p.y, 0, self.h, None)
            u.PostMessageW(self.h, 0, 0, 0)
            u.DestroyMenu(m)
            if n:
                self.viec.append({1: "mo", 2: "doi", 3: "thoat", 4: "lai"}[n])

        def ham(h, tin, a, b):
            if tin == self.BAM:
                if b == 0x202:
                    self.viec.append("mo")
                elif b == 0x205:
                    menu()
            elif tin == self.MO:
                self.viec.append("mo")
            elif tin == lai:
                self.co = gui(0)
            elif tin == 0x10:                                 # WM_CLOSE, do tat() gửi
                gui(2)
                self.co = False
                u.DestroyWindow(h)
            elif tin == 2:
                u.PostQuitMessage(0)
            else:
                return u.DefWindowProcW(h, tin, a, b)
            return 0
        self.ham = HAM(ham)                                   # giữ lại, mất là Windows gọi vào chỗ trống
        u.RegisterClassW(ctypes.byref(Lop(ham=self.ham, inst=inst, ten=self.LOP)))
        self.h = u.CreateWindowExW(0, self.LOP, self.ten + " khay", 0, 0, 0, 0, 0, None, None, inst, None)
        if not self.h:
            raise OSError("khay")
        self.co = gui(0)
        self.xong.set()
        m = w.MSG()
        while u.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
            u.DispatchMessageW(ctypes.byref(m))

    def nhac(self, tieu_de, nd):
        if not self.da_nhac:
            self.da_nhac = True
            self.bao(tieu_de, nd)

    def tat(self):
        if self.h:
            self.u.PostMessageW(self.h, 0x10, 0, 0)
            self.luong.join(2)


class CuaSo:
    def __init__(self, noi):
        import tkinter as tk
        self.noi, self.r, self.ky = noi, tk.Tk(), None
        r = self.r
        r.title(TEN)
        r.configure(bg=NEN)
        r.resizable(False, False)
        try:
            r.iconbitmap(default=os.path.join(HERE, "overlay.ico"))
        except tk.TclError:
            pass
        k = r.winfo_fpixels("1i") / 96
        px = lambda v: max(1, round(v * k))
        self.px = px

        def L(cha, t="", m=CHU, c=14, dam=False, **o):
            return tk.Label(cha, text=t, bg=o.pop("bg", NEN), fg=m, font=("Segoe UI", -px(c), "bold" if dam else "normal"), justify="left", anchor="w", wraplength=o.pop("rong", px(396)), **o)
        self.L = L
        f = self.trang_chu = tk.Frame(r, bg=NEN, padx=px(22), pady=px(18))
        f.pack(fill="both")
        self.lon = L(f, "Đang mở…", MO, 23, True)
        self.lon.pack(fill="x")
        self.phu = L(f, "", MO)
        self.phu.pack(fill="x", pady=(px(2), px(12)))
        self.kiem = tk.Frame(f, bg=NEN2, padx=px(14), pady=px(10), highlightthickness=1, highlightbackground=VIEN)
        self.kiem.pack(fill="x")
        h = tk.Frame(f, bg=NEN)
        h.pack(fill="x", pady=(px(14), 0))

        def N(t, lam, chinh=False):
            b = tk.Button(h, text=t, command=lam, bd=0, relief="flat", cursor="hand2", font=("Segoe UI", -px(14), "bold" if chinh else "normal"), padx=px(14), pady=px(8),
                          bg=XANH if chinh else "#29333c", fg="#0d1a17" if chinh else CHU, activebackground="#a4eadb" if chinh else "#374450", activeforeground="#0d1a17" if chinh else CHU, disabledforeground="#67727b")
            b.pack(side="left", padx=(0, px(8)))
            return b
        self.nb = N("Tắt overlay", self.doi, True)

        self.nw = N("Mở trang web", self.web)
        self.flask = AutoFlask(r, noi)
        self.cai_dat = CaiDat(self)
        N("Cài đặt chung", self.cai_dat.mo)
        N("Hướng dẫn", self.cai_dat.huong_dan)
        h = tk.Frame(f, bg=NEN)
        h.pack(fill="x", pady=(px(8), 0))
        self.na = N("Auto Flip (mở trang web)", self.auto_flip)
        a = tk.Frame(f, bg=NEN)
        a.pack(fill="x", pady=(px(14), 0))
        L(a, "Bấm X để ẩn xuống cạnh đồng hồ, overlay vẫn chạy.", MO, 13, rong=px(270)).pack(side="left")
        tk.Button(a, text="Thoát hẳn", command=self.dong, bd=0, relief="flat", cursor="hand2", font=("Segoe UI", -px(13)), padx=px(12), pady=px(6),
                  bg="#29333c", fg=CHU, activebackground="#374450", activeforeground=CHU).pack(side="right")
        g = tk.Frame(f, bg=NEN)
        g.pack(fill="x", pady=(px(8), 0))
        self.cap_chu = L(g, "", MO, 13, rong=px(225))
        self.cap_chu.pack(side="left")
        self.cap_nut = tk.Button(g, text="Kiểm tra cập nhật", command=lambda: self.cap_lam and self.cap_lam(), bd=0, relief="flat", cursor="hand2", font=("Segoe UI", -px(13)), padx=px(12), pady=px(6),
                                 bg="#29333c", fg=CHU, activebackground="#374450", activeforeground=CHU, disabledforeground="#67727b")
        self.cap_nut.pack(side="right")
        self.cap_chu.bind("<Button-1>", lambda e: self.cap_xem and self.cap_xem())
        self.cap_lam, self.cap_xem, self.ban = None, None, capnhat.so_ban(HERE)
        self.ma_dau = self.ma_nay = self.dau_ma()          # mã lúc mở cửa sổ này; file đổi sau đó thì cửa sổ thành bản cũ
        self.cu_roi, self.dem_ma, self.thanh_moi = False, 0, None
        r.protocol("WM_DELETE_WINDOW", self.an)
        self.khay = Khay(os.path.join(HERE, "overlay.ico"), TEN, lambda: self.noi.tt)
        self.nghe_khay()
        if "--an" in sys.argv and self.khay.co:          # lúc bấm Khởi động lại cửa sổ đang ẩn thì vẫn ẩn
            r.withdraw()
            self.khay.nhac("Đã khởi động lại", "Overlay đang chạy bằng bản mới nhất trên máy.")
        self.ve()
        r.update_idletasks()
        r.geometry("+%d+%d" % ((r.winfo_screenwidth() - r.winfo_reqwidth()) // 2, (r.winfo_screenheight() - r.winfo_reqheight()) // 3))
        if "--trang" in sys.argv[:-1]:                     # mở lại thì về đúng trang đang xem
            self.cai_dat.mo(sys.argv[sys.argv.index("--trang") + 1], r.state() == "withdrawn")

    def web(self, sau=""):
        if self.noi.cong:
            webbrowser.open("http://127.0.0.1:%d/%s" % (self.noi.cong, sau))

    def auto_flip(self):
        self.web("#autoflip")

    def xin(self, viec):
        self.noi.cap = viec
        self.noi.co.set()

    @staticmethod
    def dau_ma():
        return capnhat.stamp([n for n in capnhat.FILES if n.endswith(".py")])

    def soi_ma(self):
        """Tool tự cập nhật hoặc có file mới chép vào thì cửa sổ này vẫn chạy mã cũ, thiếu mục mới. Thấy vậy thì báo ngay trên cùng, ở mọi trang."""
        self.dem_ma += 1
        if self.cu_roi or self.dem_ma % 10:                  # khoảng 3 giây soi một lần
            return
        m = self.dau_ma()
        if m != self.ma_dau and m == self.ma_nay:            # hai lần soi giống nhau: chép xong rồi
            self.cu_roi = True
            import tkinter as tk
            px = self.px
            t = self.thanh_moi = tk.Frame(self.r, bg=VANG, padx=px(14), pady=px(8))
            tk.Label(t, text="Đã có bản mới, cửa sổ này còn là bản cũ.", bg=VANG, fg="#0d1a17", font=("Segoe UI", -px(14), "bold")).pack(side="left")
            tk.Button(t, text="Mở lại ngay", command=self.mo_lai, bd=0, relief="flat", cursor="hand2", font=("Segoe UI", -px(14), "bold"), padx=px(12), pady=px(5),
                      bg="#0d1a17", fg=VANG, activebackground="#29333c", activeforeground=VANG).pack(side="right", padx=(px(12), 0))
            hien = self.trang_chu if self.trang_chu.winfo_manager() else self.cai_dat.cua
            t.pack(side="top", fill="x", before=hien)
        self.ma_nay = m

    def mo_lai(self, hien=False, trang=None):
        """Tắt hết rồi mở lại bằng mã trên đĩa. Cửa sổ mới được gọi trước, nó tự đợi cửa sổ này đóng hẳn. Không mở lại được thì giữ nguyên bản đang chạy."""
        ten = "overlay.py"
        try:
            for ten in sorted(os.listdir(HERE)):
                if ten.endswith(".py") and not ten.startswith("thu_"):
                    with open(os.path.join(HERE, ten), encoding="utf-8") as f:
                        compile(f.read(), ten, "exec")
            them = (["--an"] if self.r.state() == "withdrawn" and not hien else []) + ([] if self.noi.muon else ["--tat"])
            cd = self.cai_dat
            if trang or cd.cua is not None and cd.cua.winfo_manager():
                if cd.cua is not None:
                    cd.bang.so.chot_het()
                them += ["--trang", trang or cd.trang]
            subprocess.Popen([sys.executable, "-X", "utf8", os.path.join(HERE, "overlay.py"), "--mo-lai"] + them, cwd=HERE, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, SyntaxError, ValueError):
            if self.khay.co:
                self.khay.bao("Chưa khởi động lại được", "File %s đang lỗi hoặc chưa chép xong. Bản đang chạy vẫn giữ nguyên." % ten)
            return False
        self.dong(True)
        return True

    def ve_cap(self):
        n = self.noi
        u, nay = n.info.get("cap_nhat") or {}, n.info.get("ban")
        KT, hoi, xem = "Kiểm tra cập nhật", lambda: self.xin("hoi"), None      # nút này lúc nào cũng hiện
        if n.cap or u.get("dang"):
            chu, mau, nut, lam = ("Đang hỏi bản mới…" if n.cap == "hoi" else "Đang cài bản mới, overlay sẽ tắt một lát…"), MO, KT, None
        elif nay and nay != self.ban:
            chu, mau, nut, lam = "Đã có bản %s. Mở lại cửa sổ này để dùng." % nay, VANG, "Mở lại", self.mo_lai
        elif n.cap_loi:
            chu, mau, nut, lam = "Chưa cập nhật được: %s." % n.cap_loi, DO, "Thử lại", lambda: self.xin("hoi")
        elif u.get("ban"):
            chu, mau, nut, lam = "Có bản mới %s." % u["ban"], VANG, "Cập nhật", lambda: self.xin("cai")
        elif not nay:
            chu, mau, nut, lam = "Bản %s" % self.ban, MO, KT, None
        elif not u.get("co_nguon"):               # máy của chủ tool: không có nơi tải, mở trang patch notes
            chu, mau, nut, lam = "Bản %s, bản gốc của tool." % self.ban, MO, KT, lambda: self.web("#capnhat")
        elif n.da_hoi:
            chu, mau, nut, lam = "Bản %s, mới nhất." % self.ban, XANH, KT, hoi
        elif u.get("vua"):
            chu, mau, nut, lam, xem = "Vừa lên bản %s. Xem có gì mới" % nay, XANH, KT, hoi, lambda: self.web("#capnhat")
        else:
            chu, mau, nut, lam = "Bản %s" % self.ban, MO, KT, hoi
        self.cap_lam, self.cap_xem = lam, xem
        ky = (chu, nut, bool(lam))
        if ky != getattr(self, "ky_cap", None):
            self.ky_cap = ky
            self.cap_chu.configure(text=chu, fg=mau, cursor="hand2" if xem else "")
            self.cap_nut.configure(text=nut, state="normal" if lam else "disabled")

    def doi(self):
        d = self.noi.tt
        if d:
            self.nb.configure(state="disabled")
            self.noi.bat(not d["chay"])

    def an(self):
        """Nút X: ẩn cửa sổ, overlay vẫn chạy. Không có biểu tượng ở khay thì chỉ thu nhỏ, để còn chỗ bấm mở lại."""
        if self.cai_dat.cua is not None:
            self.cai_dat.bang.so.chot_het()
            self.cai_dat.ngung_nghe()
        if not self.khay.co:
            self.r.iconify()
            return
        self.r.withdraw()
        self.khay.nhac("Overlay vẫn đang chạy", "Bấm biểu tượng này để mở lại cửa sổ. Bấm chuột phải để tắt hẳn.")

    def hien(self):
        if self.cu_roi and self.r.state() == "withdrawn" and self.mo_lai(True):      # đang ẩn mà có bản mới: mở thẳng bản mới
            return
        self.r.deiconify()
        self.r.lift()
        self.r.focus_force()

    def nghe_khay(self):
        """Khay chạy ở luồng riêng, tk chỉ được gọi từ luồng này."""
        while self.khay.viec:
            v = self.khay.viec.pop(0)
            if v == "thoat":
                self.dong()
                return
            if v == "lai":
                if self.mo_lai():
                    return
            elif v == "mo":
                self.hien()
            elif v == "doi" and not self.noi.viec:
                self.doi()
        self.r.after(100, self.nghe_khay)

    def dong(self, lai=False):
        self.r.withdraw()
        self.khay.tat()
        self.flask.ngat()
        self.flask.chot()
        self.noi.tat()
        if lai:
            self.noi.nap_lai()
        self.r.destroy()

    def ve(self):
        d = self.noi.tt
        lon, mau, phu, ds = tom(d, self.noi.loi)
        ky = json.dumps([lon, phu, ds, bool(d and d["chay"]), self.noi.cong, bool(self.noi.viec)], default=str)
        if ky != self.ky:
            self.ky = ky
            self.lon.configure(text=lon, fg=mau)
            self.phu.configure(text=phu)
            for w in self.kiem.winfo_children():
                w.destroy()
            for ok, t in ds or [(None, "Đang chờ thông tin từ phần tính toán.")]:
                self.L(self.kiem, ("" if ok is None else "✓  " if ok else "•  ") + t, XANH if ok else MO, 14, bg=NEN2, rong=self.px(366)).pack(fill="x", pady=self.px(2))
            chay = bool(d and d["chay"])
            self.nb.configure(text="Tắt overlay" if chay or not d else "Bật lại", state="normal" if d and not self.noi.viec else "disabled")

            self.nw.configure(state="normal" if self.noi.cong else "disabled")
            self.na.configure(state="normal" if self.noi.cong else "disabled")
        self.flask.cap_nhat(d)
        self.cai_dat.cap_nhat(d)
        self.ve_cap()
        self.soi_ma()
        self.r.after(300, self.ve)


def mot_ban():
    """Bấm icon lần nữa thì đưa cửa sổ đang mở lên trước, không chạy hai overlay."""
    k, u = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("user32")
    k.CreateMutexW.restype = u.FindWindowW.restype = ctypes.c_void_p
    u.ShowWindow.argtypes, u.SetForegroundWindow.argtypes = [ctypes.c_void_p, ctypes.c_int], [ctypes.c_void_p]
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    for _ in range(160 if "--mo-lai" in sys.argv else 1):      # mở lại sau khi cập nhật: đợi cửa sổ cũ đóng hẳn
        mot_ban.giu = k.CreateMutexW(None, False, "TongHopPoE_Overlay_%d" % CONG)
        if ctypes.get_last_error() != 183:
            return True
        k.CloseHandle(mot_ban.giu)
        time.sleep(.25 if "--mo-lai" in sys.argv else 0)
    u.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
    h = u.FindWindowW(Khay.LOP, None)
    if h:                                    # cửa sổ có thể đang ẩn ở khay: nhờ chính nó hiện ra
        u.AllowSetForegroundWindow(-1)
        u.PostMessageW(h, Khay.MO, 0, 0)
        return False
    h = u.FindWindowW("TkTopLevel", TEN)
    if h:
        u.ShowWindow(h, 9)
        u.SetForegroundWindow(h)
    return False


def main():
    if os.name != "nt":
        return print("Overlay chỉ chạy trên Windows.")
    if not mot_ban():
        return
    try:
        ctypes.WinDLL("shell32").SetCurrentProcessExplicitAppUserModelID("TongHopPoE.Overlay")
        ctypes.WinDLL("shcore").SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    noi = Noi()
    c = CuaSo(noi)
    threading.Thread(target=noi.chay, daemon=True).start()
    c.r.mainloop()


if __name__ == "__main__":
    main()
