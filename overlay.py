"""Overlay PoE: chỗ mở riêng cho overlay, không cần mở trang web.

Phần tính giá và giữ sổ vẫn là flip_poe2.py, dùng chung với web nên hai bên luôn thấy cùng một sổ:
web đang mở thì nối vào đó, chưa mở thì tự chạy ngầm. Đóng cửa sổ này là tắt overlay, web không bị ảnh hưởng.
Khung nổi trong game do tui_may.py vẽ.
"""
import math, re, struct
import ctypes, json, os, socket, subprocess, sys, threading, time, urllib.request, webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import capnhat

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
        self.p, self.cong, self.ma, self.muon, self.dong = None, 0, None, True, False
        self.tt, self.loi, self.viec, self.co = None, "", [], threading.Event()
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
        while self.viec:
            try:
                goi(c, "/api/theomap", self.viec.pop(0), 20)
            except urllib.error.HTTPError as e:
                if e.code != 400:
                    raise
                self.bao_bang = json.load(e).get("error", "Không lưu được cài đặt.")
        self.tt = goi(c, "/api/theomap?bang=1", cho=20)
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


def tien(ex, div):
    if div and ex >= div * .5:
        return ("%.1f div" % (ex / div)).replace(".", ",")
    return ("%.1f ex" % ex if ex < 10 else "%d ex" % round(ex)).replace(".", ",") if ex >= .05 else "0"


def tom(d, noi_loi=""):
    """Từ trạng thái ra chữ cho cửa sổ: (dòng lớn, màu, dòng giải thích, danh sách kiểm)."""
    if not d:
        return noi_loi or "Đang mở…", DO if noi_loi else MO, "Lần đầu có thể mất vài giây.", []
    if not d["chay"]:
        return "Overlay đang tắt", DO if d["loi"] else MO, d["loi"] or "Bấm Bật lại để dùng tiếp.", []
    t = d["tt"] or {}
    ds = [(bool(t.get("game")), "Thấy game đang mở" if t.get("game") else "Chưa thấy Path of Exile 2 đang mở"),
          (bool(t.get("log")), "Đọc được log đổi map" if t.get("log") else "Không tìm thấy file log của game" if t.get("game") else "Chờ game để đọc log"),
          (bool(d["moc"]) and not t.get("den"), "Màn hình chụp ra đen: đổi game sang Windowed Fullscreen" if t.get("den") else "Đã đọc được túi đồ" if d["moc"] else "Chưa thấy túi đồ: vào hideout, mở túi khoảng 20 giây")]
    if (d.get("dang") or d.get("dat", {})).get("party"):
        ds[-1] = (not (d.get("dang") or {}).get("chua"), "Party • Đếm đồ rơi trong vùng đã tải")
    if d["lop"] is False:
        ds.append((False, "Python trên máy thiếu tkinter nên không có khung nổi"))
    if not t.get("game"):
        return "Sẵn sàng, chờ game", XANH, "Mở game là khung nổi tự hiện.", ds
    if d["dang"] and d["dang"].get("party"):
        m = d["dang"]
        phu = "Đang chờ dữ liệu đồ rơi" if m.get("chua") else "Party • Đồ có giá: " + tien(m.get("thu",0), m.get("div",0))
        return "Đang ở " + m["ten"], VANG, phu, ds
    if d["dang"]:
        return "Đang ở " + d["dang"]["ten"], VANG, "Về hideout nhớ mở túi đồ trước khi cất.", ds
    return "Đang chạy cùng game", XANH, "Vào map là tool bắt đầu tính giờ.", ds


def phien(d):
    ds = [m for m in (d or {}).get("map", []) if m["id"] >= d["phien"]]
    if not ds:
        return "Phiên này chưa có map nào."
    div = next((m["div"] for m in reversed(ds) if m.get("div")), 0)
    thu = sum(m.get("thu") or 0 for m in ds)
    gio = max(.02, (max(m.get("kt") or m["tu"] for m in ds) - ds[0]["id"] / 1000) / 3600)
    return "Phiên này: %d map, nhặt được %s, mỗi giờ %s" % (len(ds), tien(thu, div), tien(thu / gio, div))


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
        self.binh = []
        self.man = self.cua = self.bo_doc = None
        self.bat = True
        self.cho = 0
        self.tom_tat = tk.StringVar(value="Auto Flask • Tắt")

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
        nut = (self.Gui * 2)(*(self.Gui(1, self.SuKien(phim=self.Phim(phim, 0, co, 0, 0)))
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
            self.bo_doc = None
        for b in self.binh:
            b.muc.set("—")

    def doc(self):
        if self.cua is None:
            return
        if not self.bat or not self.noi.muon or self.noi.dong or not (self.noi.tt or {}).get("chay"):
            self.ngat()
            self.trang_thai.set("Plugin đang tắt" if not self.bat else "Overlay đang tắt")
            return
        if not any(b.bat.get() for b in self.binh) and not self.cua.winfo_viewable():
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
        if not self.bo_doc or self.bo_doc.pid != pid.value:
            self.ngat()
            self.bo_doc = ChiSo(pid.value)
        hp, mana = self.bo_doc.lay()
        game = self.game() if hp is not None else None
        if game and game[:2] != (h, pid.value):
            game = None
        for b, muc in zip(self.binh, (hp, mana)):
            b.muc.set("—" if muc is None else str(muc) + "%")
        if not game:
            self.trang_thai.set("Tạm dừng • Chờ nhân vật hoặc đóng chat" if hp is None else "Tạm dừng • Quay lại cửa sổ game")
            return
        self.trang_thai.set("Đang theo dõi" if any(b.bat.get() for b in self.binh) else "Cả hai bình đang tắt")
        for b, muc in zip(self.binh, (hp, mana)):
            if not b.bat.get() or muc is None or not b.cau_hinh:
                continue
            nguong, phim, delay = b.cau_hinh
            if muc <= nguong and gio >= b.lan_bam + delay / 1000:
                b.lan_bam = gio
                if not self.bam(game, phim):
                    self.trang_thai.set("Chưa gửi được phím " + chr(phim))

    def doi_binh(self, b):
        nguong, phim, delay = [v.get().strip().upper() for v in b.gia_tri]
        hop_le = (nguong.isascii() and nguong.isdecimal() and len(nguong) <= 2 and 1 <= int(nguong) <= 99,
                  len(phim) == 1 and phim.isascii() and phim.isalnum(),
                  delay.isascii() and delay.isdecimal() and len(delay) <= 5 and 100 <= int(delay) <= 60000)
        for o, dung in zip(b.o, hop_le):
            o.configure(fg=CHU if dung else DO, bg=NEN2 if dung else "#50282b")
        b.cau_hinh = (int(nguong), ord(phim), int(delay)) if all(hop_le) else None
        loi = [i.ten for i in self.binh if not i.cau_hinh]
        self.huong_dan.configure(text=(", ".join(loi) + " tạm dừng • Nhập 1–99%, một chữ hoặc số, 100–60000 ms."
                                       if loi else "Sửa trực tiếp để áp dụng ngay. Bỏ tích để dừng từng bình."),
                                 fg=DO if loi else MO)
        self.tom_tat.set("Auto Flask • " + ("Bật" if self.bat and any(i.bat.get() for i in self.binh) else "Tắt"))

    def tao(self, cha):
        import tkinter as tk
        from types import SimpleNamespace
        self.khoi_tao_man()
        f = self.cua = tk.Frame(cha, bg=NEN, padx=14, pady=16)
        self.trang_thai = tk.StringVar(value="Đang đọc chỉ số…")

        def nhan(t, hang, cot, mau=CHU, **kw):
            tk.Label(f, text=t, bg=NEN, fg=mau, font=("Segoe UI", 10), **kw).grid(row=hang, column=cot, padx=8, pady=6)

        for i, ten in enumerate(("Bật", "Bình", "Hiện tại", "Ngưỡng %", "Phím", "Delay (ms)")):
            nhan(ten, 0, i, MO)
        self.huong_dan = tk.Label(f, bg=NEN, wraplength=430, justify="left")
        for hang, ten, mau, mac_dinh in ((1, "Life", DO, ("75","1","500")), (2, "Mana", "#86caff", ("30","2","500"))):
            b = SimpleNamespace(ten=ten, bat=tk.BooleanVar(), muc=tk.StringVar(value="—"),
                                o=[], gia_tri=[], lan_bam=-float("inf"), cau_hinh=None)
            self.binh.append(b)
            tk.Checkbutton(f, variable=b.bat, command=lambda b=b: self.doi_binh(b),
                           bg=NEN, activebackground=NEN, selectcolor=NEN2, fg=XANH).grid(row=hang, column=0)
            nhan(ten, hang, 1, mau)
            nhan("", hang, 2, mau, textvariable=b.muc)
            for col, gia_tri in enumerate(mac_dinh, 3):
                v = tk.StringVar(value=gia_tri)
                b.gia_tri.append(v)
                o = tk.Entry(f, textvariable=v, width=7, justify="center", bg=NEN2, fg=CHU,
                             insertbackground=CHU, font=("Segoe UI", 11))
                o.grid(row=hang, column=col, padx=6, pady=5)
                b.o.append(o)
                v.trace_add("write", lambda *args, b=b: self.doi_binh(b))
            self.doi_binh(b)
        tk.Label(f, textvariable=self.trang_thai, bg=NEN, fg=XANH).grid(row=3, columnspan=6, sticky="w", pady=(14,4))
        tk.Label(f, text="Ở mức ngưỡng hoặc thấp hơn, phím lặp theo delay. 500 ms = nửa giây.",
                 bg=NEN, fg=MO).grid(row=4, columnspan=6, sticky="w")
        self.huong_dan.grid(row=5, columnspan=6, sticky="w")
        self.nhip()



class CaiDat:
    def __init__(self, chu):
        self.chu, self.noi = chu, chu.noi
        self.cua = self.ky = self.lan = self.bao = None
        self.nut = {}
        self.trang = "cd"

    def tao(self):
        import tkinter as tk
        from tui_may import Bang, NEN_BANG
        p = self.cua = tk.Frame(self.chu.r, bg=NEN)
        self.chu.r.bind("<Escape>", lambda e: self.dong())
        trai = tk.Frame(p, bg=NEN2, padx=10, pady=14)
        trai.pack(side="left", fill="y")
        tk.Button(trai, text="‹  Quay lại", command=self.dong, bg=NEN2, fg=VANG, bd=0,
                  font=("Segoe UI", 11, "bold"), cursor="hand2").pack(anchor="w", padx=6, pady=(0,16))
        for ma, ten in (("cd", "Cài đặt chung"), ("lv", "Leveling"), ("pm", "Profit map"), ("af", "Auto Flask"), ("radar", "Radar"), ("rune", "Runecraft Helper")):
            if ma == "lv":
                tk.Label(trai, text="PLUGIN", fg=MO, bg=NEN2, font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=10, pady=(22,6))
            nut = tk.Button(trai, text=ten, command=lambda ma=ma: self.chon(ma), anchor="w",
                            font=("Segoe UI", 10, "bold"), width=15, padx=12, pady=9, bd=0,
                            activebackground=VIEN, activeforeground=CHU, cursor="hand2")
            nut.pack(fill="x", pady=2)
            self.nut[ma] = nut

        self.phai = tk.Frame(p, bg=NEN)
        self.phai.pack(side="left", fill="both", expand=True)
        self.tieu_de = tk.Label(self.phai, bg=NEN, fg=VANG, font=("Segoe UI", 14, "bold"), anchor="w")
        self.cong_tac = tk.Button(self.phai, command=self.doi, bd=0, padx=12, pady=6, cursor="hand2")
        self.tieu_de.pack(fill="x", padx=16, pady=(16,8))
        self.khung = tk.Frame(self.phai, bg=NEN_BANG)
        self.bang = Bang(self.khung, self.gui)
        self.bang.flask = self.chu.flask
        self.chon("cd")

    def doi(self, ma=None):
        ma = ma or self.trang
        if ma == "af":
            f = self.chu.flask
            f.bat = not f.bat
            if f.binh:
                f.doi_binh(f.binh[0])
        else:
            self.bang.dat(plugin={ma: not self.bang.bat(ma)})
        self.hien_cong_tac()
        self.bang.ve()

    def hien_cong_tac(self):
        if self.trang == "cd":
            self.cong_tac.place_forget()
            return
        bat = self.bang.bat(self.trang)
        self.cong_tac.configure(text="Đang bật • Tắt" if bat else "Đã tắt • Bật", bg=XANH if bat else VIEN,
                                fg=NEN if bat else CHU)
        self.cong_tac.place(relx=1, x=-16, y=14, anchor="ne")
        self.cong_tac.lift()

    def chon(self, ma):
        self.trang = ma
        self.hien_cong_tac()
        for k, nut in self.nut.items():
            nut.configure(bg=XANH if k == ma else NEN2, fg=NEN if k == ma else CHU)
        self.tieu_de.configure(text=self.nut[ma].cget("text"))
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
        b.nhom, b.muc = ma, {"cd":"plug", "lv":"lua", "pm":"cpm", "radar":"radar", "rune":"rune"}[ma]
        b.chon = b.xoa = b.cs = None
        b.o = b.loi = b.go = ""
        b.ve()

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
        else:
            self.noi.lam(lam={"xoa_map":"xoa", "farm":"chon_farm"}.get(su, su), **x)

    def mo(self):
        if self.cua is None:
            self.tao()
        self.chu.trang_chu.pack_forget()
        self.cua.pack(fill="both", expand=True)
        self.chu.r.minsize(self.chu.px(690), self.chu.px(500))
        self.chu.r.deiconify()
        self.chu.r.lift()
        self.chu.r.focus_force()
        self.ky = None
        self.cap_nhat(self.noi.tt)

    def dong(self):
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
        if self.cua is None or not self.cua.winfo_manager() or self.noi.viec:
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
            self.bang.d = dict(dat)
            self.bang.hong = dat.get("hong", [])
            self.hien_cong_tac()
            if self.trang != "af":
                self.bang.ve()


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
        self.tong = L(f, "", CHU)
        self.tong.pack(fill="x", pady=(px(14), px(14)))
        h = tk.Frame(f, bg=NEN)
        h.pack(fill="x")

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
        L(f, "Thu nhỏ cửa sổ này rồi chơi. Đóng lại là tắt overlay.", MO, 13).pack(fill="x", pady=(px(14), 0))
        g = tk.Frame(f, bg=NEN)
        g.pack(fill="x", pady=(px(8), 0))
        self.cap_chu = L(g, "", MO, 13, rong=px(225))
        self.cap_chu.pack(side="left")
        self.cap_nut = tk.Button(g, text="Kiểm tra cập nhật", command=lambda: self.cap_lam and self.cap_lam(), bd=0, relief="flat", cursor="hand2", font=("Segoe UI", -px(13)), padx=px(12), pady=px(6),
                                 bg="#29333c", fg=CHU, activebackground="#374450", activeforeground=CHU, disabledforeground="#67727b")
        self.cap_nut.pack(side="right")
        self.cap_chu.bind("<Button-1>", lambda e: self.cap_xem and self.cap_xem())
        self.cap_lam, self.cap_xem, self.ban = None, None, capnhat.so_ban(HERE)
        r.protocol("WM_DELETE_WINDOW", self.dong)
        self.ve()
        r.update_idletasks()
        r.geometry("+%d+%d" % ((r.winfo_screenwidth() - r.winfo_reqwidth()) // 2, (r.winfo_screenheight() - r.winfo_reqheight()) // 3))

    def web(self, sau=""):
        if self.noi.cong:
            webbrowser.open("http://127.0.0.1:%d/%s" % (self.noi.cong, sau))

    def xin(self, viec):
        self.noi.cap = viec
        self.noi.co.set()

    def mo_lai(self):
        """File overlay trên đĩa đã là bản mới: mở cửa sổ mới rồi đóng cửa sổ này."""
        try:
            subprocess.Popen([sys.executable, "-X", "utf8", os.path.join(HERE, "overlay.py"), "--mo-lai"], cwd=HERE, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError:
            return
        self.dong()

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

    def dong(self):
        self.r.withdraw()
        self.flask.ngat()
        self.noi.tat()
        self.r.destroy()

    def ve(self):
        d = self.noi.tt
        lon, mau, phu, ds = tom(d, self.noi.loi)
        ky = json.dumps([lon, phu, ds, phien(d) if d else "", bool(d and d["chay"]), self.noi.cong, bool(self.noi.viec)], default=str)
        if ky != self.ky:
            self.ky = ky
            self.lon.configure(text=lon, fg=mau)
            self.phu.configure(text=phu)
            for w in self.kiem.winfo_children():
                w.destroy()
            for ok, t in ds or [(None, "Đang chờ thông tin từ phần tính toán.")]:
                self.L(self.kiem, ("" if ok is None else "✓  " if ok else "•  ") + t, XANH if ok else MO, 14, bg=NEN2, rong=self.px(366)).pack(fill="x", pady=self.px(2))
            self.tong.configure(text=phien(d) if d else "")
            chay = bool(d and d["chay"])
            self.nb.configure(text="Tắt overlay" if chay or not d else "Bật lại", state="normal" if d and not self.noi.viec else "disabled")

            self.nw.configure(state="normal" if self.noi.cong else "disabled")
        self.cai_dat.cap_nhat(d)
        self.ve_cap()
        self.r.after(300, self.ve)


def mot_ban():
    """Bấm icon lần nữa thì đưa cửa sổ đang mở lên trước, không chạy hai overlay."""
    k, u = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("user32")
    k.CreateMutexW.restype = u.FindWindowW.restype = ctypes.c_void_p
    u.ShowWindow.argtypes, u.SetForegroundWindow.argtypes = [ctypes.c_void_p, ctypes.c_int], [ctypes.c_void_p]
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    for _ in range(40 if "--mo-lai" in sys.argv else 1):      # mở lại sau khi cập nhật: đợi cửa sổ cũ đóng hẳn
        mot_ban.giu = k.CreateMutexW(None, False, "TongHopPoE_Overlay_%d" % CONG)
        if ctypes.get_last_error() != 183:
            return True
        k.CloseHandle(mot_ban.giu)
        time.sleep(.25 if "--mo-lai" in sys.argv else 0)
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
