"""Overlay của Flip: theo file log của game để biết vào map / về nhà, nhìn phần túi đồ trên màn hình rồi hiện đồ vừa nhặt.

Phần đếm túi chỉ nhìn màn hình. Radar, Runecraft và chế độ Party có đọc bộ nhớ game (ChiSo trong overlay.py). Trong log chỉ giữ dòng đổi khu, chat và thứ khác bỏ qua.
Nói chuyện với tool qua stdin / stdout, mỗi dòng một JSON. Tool tắt thì cái này tự tắt.
"""
import math, struct
import ctypes, glob, json, os, queue, re, sys, threading, time

from tui_doc import COST_FARM, COT, HANG, KHU, O, RH, RT, RW, Loc, Mau, Nhat, Ruong, Theo, cho_o, co_luoi, doc_tui, khoi, giong, loc_ten, loc_tim, nghi
from tui_phim import ma_phim, o_phim
from tui_so import GoSo

HERE = os.path.dirname(os.path.abspath(__file__))
TEN = "Path of Exile 2"
TAC_GIA = "Onehandbadluck"
_in = threading.Lock()


def noi(**k):
    with _in:
        try:
            sys.stdout.write(json.dumps(k, ensure_ascii=False) + "\n")
            sys.stdout.flush()
        except (OSError, ValueError):
            os._exit(0)


class Man:
    """Tìm cửa sổ game và chụp phần túi đồ, chỉ dùng hàm có sẵn của Windows."""
    def __init__(self):
        from ctypes import wintypes as w
        self.w, self.u, self.g, self.k = w, ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32"), ctypes.WinDLL("kernel32")
        try:
            self.u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except (AttributeError, OSError):
            self.u.SetProcessDPIAware()
        u, g, k, P = self.u, self.g, self.k, ctypes.c_void_p
        u.FindWindowW.restype = u.GetForegroundWindow.restype = u.GetDC.restype = P
        u.FindWindowW.argtypes = [w.LPCWSTR, w.LPCWSTR]
        u.SetForegroundWindow.argtypes = [P]
        u.GetWindowTextW.argtypes = [P, w.LPWSTR, ctypes.c_int]
        u.GetClientRect.argtypes = [P, ctypes.POINTER(w.RECT)]
        u.ClientToScreen.argtypes = [P, ctypes.POINTER(w.POINT)]
        u.GetWindowThreadProcessId.argtypes = [P, ctypes.POINTER(w.DWORD)]
        u.GetDC.argtypes, u.ReleaseDC.argtypes, u.IsIconic.argtypes = [P], [P, P], [P]
        g.CreateCompatibleDC.restype = g.CreateDIBSection.restype = g.SelectObject.restype = P
        g.CreateCompatibleDC.argtypes = g.DeleteDC.argtypes = g.DeleteObject.argtypes = [P]
        g.SelectObject.argtypes = [P, P]
        g.CreateDIBSection.argtypes = [P, P, w.UINT, ctypes.POINTER(P), P, w.DWORD]
        g.StretchBlt.argtypes = [P] + [ctypes.c_int] * 4 + [P] + [ctypes.c_int] * 4 + [w.DWORD]
        g.SetStretchBltMode.argtypes, g.SetBrushOrgEx.argtypes = [P, ctypes.c_int], [P, ctypes.c_int, ctypes.c_int, P]
        k.OpenProcess.restype, k.OpenProcess.argtypes, k.CloseHandle.argtypes = P, [w.DWORD, w.BOOL, w.DWORD], [P]
        k.QueryFullProcessImageNameW.argtypes = [P, w.DWORD, w.LPWSTR, ctypes.POINTER(w.DWORD)]
        k.GetCurrentProcess.restype, k.SetPriorityClass.argtypes = P, [P, w.DWORD]
        k.SetPriorityClass(k.GetCurrentProcess(), 0x4000)      # nhường máy cho game

    def ten(self, h):
        b = ctypes.create_unicode_buffer(64)
        self.u.GetWindowTextW(h, b, 64)
        return b.value

    def truoc(self):
        """Cửa sổ game đang ở trước mặt, hoặc None."""
        h = self.u.GetForegroundWindow()
        if h and self.cua_minh(h):                             # vừa bấm vào bảng chỉnh của overlay: vẫn coi như đang ở trong game
            return self.u.FindWindowW(None, TEN)
        return h if h and self.ten(h) == TEN else None

    def cua_minh(self, h):
        pid = self.w.DWORD()
        self.u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        return pid.value == os.getpid()

    def ve_game(self):
        """Đóng bảng chỉnh thì trả cửa sổ về cho game."""
        h, g = self.u.GetForegroundWindow(), self.u.FindWindowW(None, TEN)
        if h and g and self.cua_minh(h):
            self.u.SetForegroundWindow(g)

    def game(self):
        return self.truoc() or self.u.FindWindowW(None, TEN)

    def khung(self, h):
        r, p = self.w.RECT(), self.w.POINT(0, 0)
        if self.u.IsIconic(h) or not self.u.GetClientRect(h, ctypes.byref(r)) or not self.u.ClientToScreen(h, ctypes.byref(p)):
            return None
        return (p.x, p.y, r.right, r.bottom) if r.right > 300 and r.bottom > 300 else None

    def thu_muc(self, h):
        """Thư mục cài game, lấy từ đường dẫn của chính cửa sổ game."""
        pid = self.w.DWORD()
        self.u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        p = self.k.OpenProcess(0x1000, False, pid.value)       # chỉ xin quyền xem tên file chạy
        if not p:
            return None
        try:
            b, n = ctypes.create_unicode_buffer(1024), self.w.DWORD(1024)
            return os.path.dirname(b.value) if self.k.QueryFullProcessImageNameW(p, 0, b, ctypes.byref(n)) else None
        finally:
            self.k.CloseHandle(p)

    def chup(self, x, y, w, h, W=COT * O, H=HANG * O):
        """Chụp một khung trên màn hình, co về W x H, trả RGB."""
        class BI(ctypes.Structure):
            _fields_ = [(n, t) for n, t in zip("size w h pl bit comp img xp yp used imp".split(), [ctypes.c_uint32, ctypes.c_int32, ctypes.c_int32, ctypes.c_uint16, ctypes.c_uint16] + [ctypes.c_uint32] * 6)]
        g, s = self.g, self.u.GetDC(None)
        d, bits = g.CreateCompatibleDC(s), ctypes.c_void_p()
        bi = BI(40, W, -H, 1, 24, 0, 0, 0, 0, 0, 0)
        b = g.CreateDIBSection(d, ctypes.byref(bi), 0, ctypes.byref(bits), None, 0)
        cu = g.SelectObject(d, b)
        try:
            g.SetStretchBltMode(d, 4)
            g.SetBrushOrgEx(d, 0, 0, None)
            if not g.StretchBlt(d, 0, 0, W, H, s, x, y, w, h, 0x00CC0020):
                return None
            n = (W * 3 + 3) // 4 * 4
            t = ctypes.string_at(bits, n * H)
            if n != W * 3:
                t = b"".join(t[i * n:i * n + W * 3] for i in range(H))
            r = bytearray(len(t))
            r[0::3], r[1::3], r[2::3] = t[2::3], t[1::3], t[0::3]
            return bytes(r)
        finally:
            g.SelectObject(d, cu)
            g.DeleteObject(b)
            g.DeleteDC(d)
            self.u.ReleaseDC(None, s)


def o_tui(kh, lech=(0, 0)):
    """Chỗ của lưới túi đồ, tính theo chiều cao cửa sổ và mép phải."""
    x, y, w, h = kh
    s = h / 1080
    return round(x + w - 650.25 * s + lech[0]), round(y + 590 * s + lech[1]), round(633 * s), round(263 * s)


def tep_log(m, h):
    d = m.thu_muc(h) if h else None
    ds = glob.glob(os.path.join(d, "logs", "*Client*.txt")) if d else []
    for g in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles")):
        if not ds and g:
            ds = glob.glob(os.path.join(g, "Grinding Gear Games", TEN, "logs", "*Client*.txt")) + glob.glob(os.path.join(g, "Steam", "steamapps", "common", TEN, "logs", "*Client*.txt"))
    if not ds:
        return None
    moi = max(ds, key=os.path.getmtime)                       # Client.txt có cả lịch sử, LatestClient.txt chỉ có lần chơi này
    dai = next((x for x in ds if os.path.basename(x) == "Client.txt" and os.path.getmtime(x) > os.path.getmtime(moi) - 300), None)
    return dai or moi


class DuongBoss:
    """Lưới PoE 2 có 23 ô trên 250 đơn vị thế giới, hai ô trong mỗi byte."""
    TY_LE = 23 / 250

    def __init__(self, c, a):
        t = a + 2368
        self.buoc = struct.unpack("<I", c.doc(t+304,4))[0]
        dau, cuoi = struct.unpack("<QQ", c.doc(t+208,16))
        if not (0 < self.buoc <= 8192 and 0 < cuoi-dau <= 32000000):
            raise OSError("Chưa tải địa hình")
        self.luoi = c.doc(dau, cuoi-dau)
        self.cao = len(self.luoi)//self.buoc
        self.duong, self.dich, self.luc = [], None, 0

    def di_duoc(self, x, y):
        if 0 <= x < 2*self.buoc and 0 <= y < self.cao:
            v = self.luoi[y*self.buoc + x//2]
            return (v >> (4*(x%2))) & 15 >= 1
        return False

    def gan(self, x, y):
        x, y = round(x*self.TY_LE/3)*3, round(y*self.TY_LE/3)*3
        for r in range(0, 61, 3):
            for i in range(-r, r+1, 3):
                for u,v in ((x+i,y+r),(x+i,y-r),(x+r,y+i),(x-r,y+i)):
                    if self.di_duoc(u,v):
                        return u,v

    def tim(self, dau, dich):
        import heapq
        if not dau or not dich:
            return []
        hang, cha, gia = [(0,0,dau)], {dau:None}, {dau:0}
        so = 0
        while hang and len(cha) < 90000:
            so += 1
            if so % 600 == 0:
                time.sleep(.001)
            _, g, p = heapq.heappop(hang)
            if g != gia[p]:
                continue
            if p == dich:
                ds = []
                while p:
                    ds.append(p)
                    p = cha[p]
                return ds[::-1]
            x,y = p
            for i,j in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
                q = u,v = x+3*i,y+3*j
                moi = g + (14 if i and j else 10)
                if moi >= gia.get(q, 10**9) or not self.di_duoc(u,v):
                    continue
                if not self.di_duoc(x+i,y+j) or not self.di_duoc(x+2*i,y+2*j):
                    continue
                gia[q], cha[q] = moi,p
                dx,dy = abs(u-dich[0]),abs(v-dich[1])
                heapq.heappush(hang,(moi+4*max(dx,dy)+min(dx,dy),moi,q))
        return []

    def theo(self, x, y, dich):
        gio = time.monotonic()
        ds = self.duong
        if ds:
            i = min(range(len(ds)), key=lambda n: (ds[n][0]-x*self.TY_LE)**2+(ds[n][1]-y*self.TY_LE)**2)
            lech = abs(ds[i][0]-x*self.TY_LE)+abs(ds[i][1]-y*self.TY_LE)
            if lech <= 12:
                self.duong = ds[i:]
            elif gio >= self.luc:
                self.duong = []
        if self.dich != dich or (not self.duong and gio >= self.luc):
            self.dich = dich
            self.duong = self.tim(self.gan(x,y),self.gan(*dich))
            self.luc = time.monotonic() + (1 if self.duong else 6)
        # Chỉ gửi các chỗ rẽ và đích tới canvas.
        ra = []
        for i,(u,v) in enumerate(self.duong):
            if 0 < i < len(self.duong)-1:
                a,b = self.duong[i-1]
                c,d = self.duong[i+1]
                if (u-a,v-b) == (c-u,d-v):
                    continue
            ra.append((u/self.TY_LE-x,v/self.TY_LE-y,0,"loi"))
        return ra




def so_gon(v):
    return f"{v:.1f}".removesuffix(".0")


DA_NO = set()      # (mã khu, tọa độ kíp) của các expedition đã nổ, giữ cả khi mở lại bộ đọc


STAT_NO, STAT_DT, STAT_DAY = 13235, 13236, 13449      # % bán kính nổ, % diện tích nổ (mod tablet), % tầm đặt thuốc của map


def mod_map(c, a):
    """Mọi chỉ số của map đang chạy, gồm mod của map, tablet và Atlas: {mã: giá trị}. Không đọc được thì None."""
    try:
        dau,cuoi = struct.unpack("<QQ",c.doc(a+360,16))
        n = cuoi-dau
        if not n:
            return {}
        if not 0<n<=32768 or n%8 or not 65536<=dau<1<<47:
            return None
        ra = {}
        for ma,v in struct.iter_unpack("<ii",c.doc(dau,n)):
            ra[ma] = ra.get(ma,0)+v
        return ra
    except (OSError,struct.error,TypeError,ValueError):
        return None


class QuetVung:
    """Một bộ đọc cho Radar và đồ rơi. Chỉ giữ thành phần của các đối tượng đang ở gần."""
    def __init__(self, c):
        self.c = c
        self.cache = {}
        self.tom_tat = ""
        self.cfg_rune = {}
        self.loi = ""
        self.tram_rune = {}
        self.tinh_lai = False
        self.khu = None
        self.cau_rune = self.ma_tuyen = None
        self.quen_khu()
        self.div, self.gia, self.cap = 0, {}, 0
        self.chi_rune = False
        self.tram = None
        self.moc_act = {}
        self.da_den = set()
        self.dang_di = None

    def chon_moc(self, x, y, ds):
        """Giữ đích đến khi tới gần, tránh đổi đường liên tục ở giữa hai mốc."""
        def khoang(m):
            return (m[0]-x)**2 + (m[1]-y)**2

        def uu_tien(m):
            ten = m[2].lower()
            if "passive" in ten or "spirit" in ten or " res)" in ten:
                return 0 if "start" in ten else 1
            return 2 if any(t in ten for t in ("boss","quest","arena","altar")) else 3

        for m in ds:
            if khoang(m) <= 170**2:
                self.da_den.add(m)
        con = [m for m in ds if m not in self.da_den]
        if self.dang_di not in con or any(uu_tien(m)<uu_tien(self.dang_di) for m in con):
            self.dang_di = min(con, key=lambda m:(uu_tien(m),khoang(m)), default=None)
        return self.dang_di

    def thanh_phan(self, e):
        c = self.c
        bang = c.ptr(c.ptr(e + 8) + 40)
        dau, cuoi = struct.unpack("<QQ", c.doc(bang + 40, 16))
        ds, het = struct.unpack("<QQ", c.doc(e + 16, 16))
        if not (0 < cuoi-dau <= 4096 and (cuoi-dau)%16 == 0 and 0 < het-ds <= 2048):
            raise OSError("Đang đổi khu")
        dia_chi = c.doc(ds, het-ds)
        return {c.doc(ten, 32).split(b"\0")[0]: struct.unpack_from("<Q", dia_chi, i*8)[0]
                for ten, i in struct.iter_unpack("<Qi4x", c.doc(dau, cuoi-dau))
                if 0 <= i < len(dia_chi)//8}

    def ten(self, e):
        c = self.c
        t = c.ptr(e+8)+8
        dai = min(160, c.ptr(t+16))
        return c.doc(c.ptr(t), dai*2).decode("utf-16le", "ignore")

    def mon(self, world):
        c = self.c
        e = c.ptr(world+40)
        tp = self.thanh_phan(e)
        if not tp.get(b"Base"):
            return None
        hang = c.ptr(tp[b"Base"]+16)
        ten = c.doc(c.ptr(hang+48), 192).decode("utf-16le", "ignore").split("\0")[0]
        sl = struct.unpack("<i", c.doc(tp[b"Stack"]+24, 4))[0] if tp.get(b"Stack") else 1
        if ten and len(ten) < 96 and ten.isprintable() and 0 < sl <= 100000:
            try:
                ma = self.ten(e)
            except OSError:
                ma = ""
            return ten, sl, ma

    def vi_tri(self, render):
        x, y, z = struct.unpack("<ff112xf", self.c.doc(render+312, 124))
        if not all(abs(v) < 1e7 for v in (x,y,z)):
            raise OSError("Đang đổi vị trí")
        return x,y,z

    def doi_tuong(self, e, radar):
        ten = self.ten(e)
        if not radar and "WorldItem" not in ten:
            return {}
        if self.cau_rune:
            from tui_rune import loai_moc
            loai = loai_moc(ten)
            if loai:
                tp = self.thanh_phan(e)
                if tp.get(b"Render"):
                    return {"loai":"rune:"+loai, "tp":tp, "luc":0}
            if self.chi_rune and "WorldItem" not in ten:
                return {}
        nhan = self.moc_act.get(ten.lower()) if radar else None
        if not nhan and not ten.startswith(("Metadata/Monsters/", "Metadata/Characters/", "Metadata/Chests/",
                               "Metadata/NPC/", "Metadata/MiscellaneousObjects/", "Metadata/Terrain/")):
            return {}
        tp = self.thanh_phan(e)
        if b"WorldItem" in tp:
            r = {"mon": self.mon(tp[b"WorldItem"])}
            if r["mon"] and tp.get(b"Render"):
                try:
                    r["mon"] += (self.vi_tri(tp[b"Render"])[:2],)
                except OSError:
                    pass
            return r
        if not tp.get(b"Render"):
            return {}
        if nhan:
            return {"loai":"act:"+nhan,"tp":tp}
        if b"Player" in tp:
            loai = "ban"
        elif b"Monster" in tp or ten.startswith("Metadata/Monsters/"):
            loai = "quai"
            if tp.get(b"ObjectMagicProperties"):
                do = struct.unpack("<i", self.c.doc(tp[b"ObjectMagicProperties"]+324,4))[0]
                loai = {1:"magic", 2:"rare", 3:"boss"}.get(do, loai)
            if tp.get(b"Positioned") and self.c.doc(tp[b"Positioned"]+480,1) == b"\x01":
                loai = "than"
        elif "Shrine" in ten or "Runestone" in ten:
            loai = "den"
        elif b"Chest" in tp:
            loai = "ruong"
        elif b"AreaTransition" in tp or "Portal" in ten or "Waypoint" in ten or "/Checkpoints/" in ten:
            loai = "cong"
        elif b"NPC" in tp:
            loai = "npc"
        else:
            return {}
        return {"loai":loai, "tp":tp}

    def dia_danh(self, a):
        """Đọc bảng ô địa hình một lần mỗi khu. Một đường dẫn có thể dùng cho nhiều ô."""
        c = self.c
        rong,cao,dau,cuoi = struct.unpack("<qqQQ", c.doc(a+2368+24,32))
        if not (rong > 0 and cao > 0 and 0 < rong*cao <= 100000 and cuoi-dau == rong*cao*56):
            return []
        tep, nhom = {}, {}
        # Các ô đặc trưng trong danh sách boss arena của bản GameHelper trên máy.
        moc = {"beacon_01":(0,0),"pillararena01":(0,0),"peak":(0,0),"overgrownruinarena_01":(4,4),
               "bosswall01":(4,0),"doryani_arena_01":(7,7),"auguryarena":(7,7),"springarena_01":(4,4),
               "sulphuriccaverns_boss_01":(9,9),"cairnbrecon":(1,1),"cenotesarena01":(5,6),
               "sumparena":(5,5),"villagearena_garrison":(5,7),"cccc_arenagate":(0,0),
               "arena_01":(8,13),"peakarena_01":(6,6),"oasisarena01":(7,13),
               "ccsm_01":(2,0),"boss_arenafloor":(2,1)}
        chinh = []
        for i,(p,ix,iy) in enumerate(struct.iter_unpack("<8xQ36xBB2x", c.doc(dau,cuoi-dau))):
            if not p:
                continue
            if p not in tep:
                try:
                    dc,so = struct.unpack("<Q8xI",c.doc(p+8,20))
                    ten = c.doc(dc, min(so,240)*2).decode("utf-16le","ignore").lower()
                except OSError:
                    ten = ""
                tep[p] = ten
            ten = tep[p]
            if self.moc_act:
                ten_moc = self.moc_act.get(f"{ten}x:{ix}-y:{iy}")
                if ten_moc:
                    chinh.append((250*(i%rong+.5),250*(i//rong+.5),"act:"+ten_moc))
                continue
            goc = ten.rsplit("/",1)[-1].split(".")[0]
            if moc.get(goc) == (ix,iy):
                chinh.append((250*(i%rong+.5),250*(i//rong+.5),"dau"))
            if goc in moc or any(k in ten for k in ("arena","bossroom","boss_room","bosswall","_boss_")):
                loai = "dau"
            elif "stairsup" in ten or "stairsdown" in ten:
                loai = "thang"
            elif "areatransition" in ten or "waypoint" in ten:
                loai = "cong"
            else:
                continue
            x,y = i%rong,i//rong
            nhom.setdefault((loai,p),set()).add((x,y))
        diem = []
        for (loai,_),ds in nhom.items():
            while ds:
                cum = [ds.pop()]
                for x,y in cum:
                    for o in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
                        if o in ds:
                            ds.remove(o)
                            cum.append(o)
                tx,ty = [250*(sum(cot)/len(cum)+.5) for cot in zip(*cum)]
                diem.append((tx,ty,loai))
        if chinh:
            diem = chinh + [d for d in diem if d[2] != "dau"]
        return sorted(diem, key=lambda d:d[2]!="dau")[:120]



    def ban_do(self, game):
        c = self.c
        cha = c.ptr(c.ptr(game+776)+2056)
        ds = c.ptr(cha+16)
        for lon, off in ((True,0),(False,8)):
            p = c.ptr(ds+off)
            # GameOffsets.UiElementBaseFuncs.IsVisibleChecker kiểm tra bit 11.
            if not c.ptr(p+360) & (1 << 11):
                continue
            dx,dy,bx,by = struct.unpack("<ffff", c.doc(p+848,16))
            zoom = struct.unpack("<f", c.doc(p+916,4))[0]
            if .02 <= zoom <= 5 and abs(dx+bx)<10000 and abs(dy+by)<10000:
                return lon,dx+bx,dy+by,zoom
        return None

    KE = ("lo_trinh","goi_y","doc_duoc","diem_trung","so_cot","so_dot","tong_dot","so_lan","so_bom","da_dat","gia_khoa","da_thay","da_cum","xa_hud","dat_goc","chuoi","dat_cum","da_xet","can_lai","cot_moi")

    def nho_moc(self, cot, cach):
        """Nhớ các mốc đã thấy trong khu. Mốc ở ngay gần mà không còn nữa thì quên, trừ kíp nổ."""
        co = dict(cot)
        # Quả vừa thấy ở lượt trước mà mất khi người chơi không đi xa thêm là đã nổ hoặc được hoàn tác, dù ở xa.
        mat = {i for i,d in self.bom_truoc.items() if i not in co and i in self.nho and cach(self.nho[i])<=d+.5}
        self.nho = {i:p for i,p in self.nho.items() if i in co or p[3]=="Detonator" or cach(p)>45 and i not in mat}
        self.bom_truoc = {i:cach(p) for i,p in co.items() if p[3]=="Placed"}
        self.nho.update(co)
        self.nho_tram.update(self.tram_rune)
        con = {p[:2] for p in self.nho.values()}
        self.nho_tram = {k:v for k,v in self.nho_tram.items() if k in con}
        self.tram_rune = self.nho_tram

    def chon_cum(self, kip, cach, day):
        """Mỗi expedition giữ tuyến riêng. Chỉ đổi khi đã rời bãi này và tới gần bãi khác hơn hẳn."""
        ma = self.cau_rune,tuple(sorted(self.cfg_rune.items()))
        if self.kip and self.ma_tuyen == self.cau_rune:
            self.ke[self.kip] = ma,{k:getattr(self,k) for k in self.KE}
        def gan(k):
            cu = self.ke.get(k)
            return min(map(cach,cu[1]["lo_trinh"] if cu and cu[0]==ma else [k]))
        moi = min(kip,key=gan,default=None)
        if moi == self.kip:
            return
        if self.kip in kip and not (gan(self.kip)>day*.5 and gan(moi)<gan(self.kip)*.7):
            return
        self.kip = moi
        self.can_lai = self.khong_net = ""
        self.ma_tuyen, self.cot_moi = None, frozenset()
        cu = self.ke.get(moi)
        if cu and cu[0]==ma:
            self.ma_tuyen = self.cau_rune
            for k,v in cu[1].items():
                setattr(self,k,v)

    tu_tam, mod, grand = False, None, False          # tu_tam: tự tính tầm theo map. mod: chỉ số của map. grand: bãi lớn

    def cong_mod(self, a, khu):
        """Tầm dây và bán kính nổ thật của map này, thay cho hai số gõ tay. Cách tính theo RunecraftHelper: bãi thường
        90 và 30, Grand Expedition (Logbook, hoặc bãi từ 13 quả) 108 và 37, rồi cộng phần trăm của mod map và tablet.
        Tablet tăng diện tích nổ nên bán kính chỉ tăng theo căn bậc hai. Bán kính bớt 1 ô để đặt hơi lệch vẫn trúng."""
        moi = mod_map(self.c,a)
        if moi is not None:                          # một lần đọc hỏng thì giữ số cũ, khỏi đổi tuyến
            self.mod = moi
        self.grand = self.grand or khu.lower().startswith("expeditionlogbook") or any(t[2]>=13 for t in self.dem)
        pd,pn,dt = (min(300,max(-80,(self.mod or {}).get(k,0))) for k in (STAT_DAY,STAT_NO,STAT_DT))
        pn = round(((1+pn/100)*(1+dt/100)**.5-1)*100)
        gd,gn = (108,37) if self.grand else (90,30)
        bom,so,_,_,*con = self.cau_rune
        self.cau_rune = (bom,max(so,15) if self.grand else so,round(gd*(1+pd/100),1),round(gn*(1+pn/100)-1,1),*con)
        self.phan_tram = pd,pn

    phan_tram = 0,0

    def chu_tam(self):
        """Lời ghi trên bản đồ khi tầm khác bãi thường."""
        if not self.tu_tam or not (self.grand or any(self.phan_tram)):
            return ""
        d,n = (" (%+d%%)" % v if v else "" for v in self.phan_tram)
        return "  •  "+("Grand  •  " if self.grand else "")+"Dây %g%s  •  Vùng nổ %g%s" % (self.cau_rune[2],d,self.cau_rune[3],n)

    def quen_khu(self):
        self.mod, self.grand, self.phan_tram = None, False, (0,0)
        self.nho, self.nho_tram, self.ke, self.kip, self.da_thay = {}, {}, {}, None, None
        self.noi, self.xa_hud, self.tinh_lai, self.can_lai, self.du_thuoc = [], False, False, "", 0
        self.dang_chon, self.so_dat, self.tong_qua = {}, 0, 0      # dòng đã bấm chọn ở từng cột, số quả đã đặt và tổng số quả của bãi
        self.tu_vet, self.tu_luc, self.tu_xong = None, 0, None     # tự tính: dấu vết của bãi, lúc được tính, dấu vết đã tính rồi
        self.ma_cum, self.cum, self.cot_le, self.bom_cua = None, {}, set(), {}
        self.canh, self.dat_goc, self.kip_no, self.bom_truoc = {}, set(), set(), {}
        self.tram_ct, self.chon, self.cao_cot, self.dia = {}, {}, {}, None
        self.co_dinh, self.tram_dc = {}, {}          # cột đã dùng Liquid Verisium: mọi dòng của bảng; địa chỉ trạm của từng cột
        self.kip_chua, self.dem, self.ly_do, self.khong_net = set(), [], "", ""
        self.da_toi, self.cot_moi = frozenset(), frozenset()          # cột người chơi đã tới gần mà vẫn không thấy kíp nào khác
        self.chuoi, self.dat_cum, self.da_xet, self.vet_chon = [], set(), 0, None

    def ma_no(self, kip):
        return self.khu[3] if self.khu else 0, kip[:2]

    def xem_no(self, game, cot, cach, day, tu):
        """Bãi đang theo đã nối xong hay đã nổ chưa, và mã các quả của bãi đó."""
        from tui_rune import CanhNo, dem_bom
        bom = {i:p for i,p in sorted(self.nho.items()) if p[3]=="Placed"}
        if self.kip in self.cum:
            thu_tu = [p for p in self.cum[self.kip] if p[3]=="Placed"]
        else:
            khac = {p for ds in self.cum.values() for p in ds}
            thu_tu = [p for p in bom.values() if p not in khac]
        qua = [i for p in thu_tu for i,q in bom.items() if q==p]
        canh = self.canh.setdefault(self.kip,CanhNo())
        if not qua and not canh.da:
            return "",qua
        bai = self.bai_cua(self.kip)
        if bai:
            hud = max(0,bai[2]-len(bai[3]))
            if len(bai[3])>len(set(qua)&set(dict(cot))):
                hud = None                       # game ghi đã đặt mà quả không còn thấy: đã nổ, hoặc đang đứng xa
        else:
            hud = dem_bom(self.c,game) if tu and cach((thu_tu or [self.kip])[-1])<=day else None
        co = dict(cot)
        mat_kip = self.kip in self.cum and cach(self.kip)<=45 and self.kip not in co.values()
        con_lai = self.so_bom-len(set(qua)-self.dat_goc) if self.ma_tuyen==self.cau_rune else None
        return canh.xet(set(qua),set(bom),hud,con_lai,mat_kip,time.monotonic(),self.kip[:2] in self.kip_chua and self.kip in co.values()),qua

    def bai_cua(self, kip):
        """Số liệu game ghi cho đúng bãi có kíp nổ này: (ô x, ô y, tổng số quả, [ô đã đặt]). None nếu không đọc được."""
        u,v = kip[0]*.092,kip[1]*.092
        gan = min(self.dem,key=lambda t:math.dist(t[:2],(u,v)),default=None)
        return gan if gan and math.dist(gan[:2],(u,v))<=20 else None

    def bao_ly_do(self, chu, cot, x, y, z):
        """Chưa chỉ được đường nối thì nói vì sao, chỉ khi có cột rune ở gần."""
        if chu and any(p[3] in ("Monolith","Remnant") and math.hypot(x-p[0],y-p[1])*.092<=self.cau_rune[2]*2 for _,p in cot):
            self.ly_do = chu
            self.net_rune = [(x,y,z,"lydo:Runecraft Helper  •  "+chu)]

    def ghi_so(self):
        """Ghi trạng thái Expedition vào cache\\expedition.txt để dò lỗi. Chỉ có tọa độ và số đếm, ghi lại khi có thay đổi."""
        gio = time.monotonic()
        if gio<getattr(self,"so_luc",0):
            return
        o = lambda p: [round(p[0]*.092),round(p[1]*.092)]
        from tui_rune import KHUNG
        ds = {"lý do":self.ly_do, "nét":len(self.net_rune), "tuyến":len(self.lo_trinh)-1 if self.ma_tuyen else None,
              "theo kíp":self.kip and o(self.kip), "cột đã cố định":[o(p)+["đọc được dòng" if len(self.tram_ct.get(p,(0,()))[1])==1 else "chưa đọc được dòng"] for p in sorted(self.co_dinh)], "chế độ":self.cfg_rune.get("mode"), "cần tính lại":self.can_lai, "lỗi":self.loi, "tầm":self.cau_rune and {"tự tính":self.tu_tam,"grand":self.grand,"dây":self.cau_rune[2],"nổ":self.cau_rune[3],"% dây, % nổ":self.phan_tram}, "chỉ số map":self.mod and sorted(self.mod.items()), "bộ đếm ở":getattr(self,"cho_bo_dem",None), "dò bộ đếm":KHUNG["do"], "game ghi":self.dem,
              "kíp":[[o(k),"đã bấm" if k[:2] in self.kip_no else "chưa bấm" if k[:2] in self.kip_chua else "?",
                      "coi là đã nổ" if self.ma_no(k) in DA_NO else "", {t:sum(p[3]==t for p in v) for t in ("Placed","Monolith","Remnant","Marker")}]
                     for k,v in self.cum.items()]}
        if ds!=getattr(self,"so_cu",None):
            self.so_cu, self.so_luc = ds, gio+2
            try:
                with open(os.path.join(HERE,"cache","expedition.txt"),"w",encoding="utf-8") as f:
                    json.dump(ds,f,ensure_ascii=False,indent=1)
            except OSError:
                pass

    def vong_dat(self):
        """Ma trận camera, nhân vật, các quả của tuyến, bán kính nổ và chữ ở chân cột, để vẽ dưới đất. Không có gì để vẽ thì None."""
        net = [p for p in self.net_rune if p[3].startswith("bom:")]
        if len(net)<2:
            return None
        from tui_flask import MOC
        from tui_wisp import MA_TRAN
        from tui_rune import loi_dong, mau_rune, so_quy
        try:
            mt = struct.unpack("<16f",self.c.doc(self.c.ptr(self.game+MOC["the_gioi"])+MA_TRAN,64))
            nv = self.vi_tri(self.render)
        except OSError:
            return None
        if not all(map(math.isfinite,mt)):
            return None
        chu = []
        for p,z in self.cot_bai.items() if self.hien_chon else ():
            c, thuong = self.lua_cot(p), self.thuong_cot(p)
            dong = []
            if c:
                i,_,dep,_ = c
                rune = dep["lan"] if "lan" in dep else dep["rune"]
                ten = "%d. %s" % (i,rune or (dep["rune"]+" đã lan rồi" if dep.get("rune") else loi_dong(len(dep["runes"]),so_quy([self.tram.ten[r] for r in dep["runes"]],self.cfg_rune)[0])))
                if p not in self.co_dinh:
                    da = self.dang_chon.get(p)
                    ten += "  ✓ đã chọn" if da and da[0]==dep["runes"] else " → %dx %s" % (dep["sl"],dep["mon"])
                dong.append((ten,mau_rune(rune,self.cfg_rune)))
                if i<=self.so_dat and not self.trung_cot(p):
                    dong.insert(0,("TRƯỢT","#ff3030"))
            elif p in self.cot_moi and self.so_dat<self.tong_qua:
                dong.append(("Cột mới thấy, bấm nút để tính lại","#60ff60"))
            elif not thuong:
                dong.append(("bỏ qua, "+("hết quả" if len(self.lo_trinh)>self.so_bom else "không với tới được"),"#909090"))
            if thuong:
                dong.append((thuong,"#ffe500"))
            chu.append((*p,z,tuple(dong)))
        return mt,nv,net,self.cau_rune[3],chu

    hien_chon = True
    cot_nhan, cot_bai = frozenset(), {}
    cot_moi = frozenset()                            # cột hiện ra sau khi đã tính đường

    gia_tu = 1                                       # hiện thưởng từ mấy divine, người chơi tự gõ. Cách chọn dòng và cách nối không theo số này

    def tot_cot(self, p, tu=None):
        """Thưởng đắt nhất của cột: (tên, số, giá theo Exalted). Chưa đạt mức người chơi gõ, hoặc chưa có giá thì None."""
        t = max(self.tram_ct.get(p,(0,()))[1],key=lambda t:(self.gia.get(t[1]) or 0)*t[2],default=None)
        v = t and (self.gia.get(t[1]) or 0)*t[2]
        return (t[1],t[2],v) if v and self.div and v>=self.div*(self.gia_tu if tu is None else tu)*.9999 else None

    def chu_gia(self, v):
        """Từ 1 divine thì ghi theo divine, dưới đó ghi theo Exalted."""
        if v>=self.div:
            return so_gon(v/self.div)+" div"
        return ("%.0f" % v if v>=10 else "%.2g" % v)+" ex"

    def thuong_cot(self, p):
        """Thưởng đáng kể của cột: "1x Divine Orb: 1 div"."""
        t = self.tot_cot(p)
        return "%dx %s: %s" % (t[1],t[0],self.chu_gia(t[2])) if t else ""

    def danh_sach(self):
        """Cho bảng Rune trên map: (các cột chưa nổ của khu này, dòng tóm tắt, lời nhắc). Mỗi cột là
        (quả thứ mấy hoặc 0, trạng thái, số wave, [(rune lan được, điểm)], rune tool định lan, thưởng, giá, giá theo divine).
        Cột trong tuyến theo thứ tự nổ, rồi tới các cột khác, rune cao điểm đứng trước."""
        no = {p[:2] for k,ds in self.cum.items() if self.ma_no(k) in DA_NO for p in ds}
        ra = []
        for p,(wave,lua) in self.tram_rune.items():
            if p in no:
                continue
            c = self.lua_cot(p) if self.ma_tuyen and p in self.cot_bai else None
            so = c[0] if c else 0
            tt = "trượt" if so and so<=self.so_dat and not self.trung_cot(p) else "✓" if so and so<=self.so_dat else                  "đã cố định" if p in self.co_dinh else "đã chọn" if self.dang_chon.get(p) else                  "mới thấy" if p in self.cot_moi else "không nối" if self.ma_tuyen and p in self.cot_bai and not so else ""
            rune = sorted(((r,self.cfg_rune.get(r,0)) for r in lua),key=lambda x:(-x[1],x[0]))
            t = self.tot_cot(p,0)                    # bảng có mức giá riêng, lọc lúc vẽ
            ra.append((so,tt,wave,tuple(rune),c and c[2].get("lan",c[2]["rune"]),"%dx %s" % (t[1],t[0]) if t else "",self.chu_gia(t[2]) if t else "",round(t[2]/self.div,4) if t else 0,p))
        ra.sort(key=lambda x:(x[0] or 999,-max((d for _,d in x[3]),default=0),-x[2],x[-1]))
        chan = "Đã đặt %d/%d quả  •  Nối %d/%d cột" % (self.so_dat,self.tong_qua,sum(x[0]>0 for x in ra),len(self.cot_bai)) if self.ma_tuyen and self.tong_qua else ""
        return tuple(x[:-1] for x in ra),chan,self.can_lai+", bấm nút để tính lại" if self.can_lai and self.ma_tuyen else ""

    def trung_cot(self, p):
        """Cột có nằm trong vùng nổ của quả nào đã đặt không."""
        return any(q[3]=="Placed" and math.dist(q[:2],p)*.092<=self.cau_rune[3]+1 for q in self.nho.values())

    def lua_cot(self, p):
        """Lựa chọn cho cột theo tuyến. Đang đặt dở mà cột đã bấm chọn dòng nào thì theo dòng đó, như RunecraftHelper."""
        c, da = self.chon.get(p), self.dang_chon.get(p)
        if c and da and p not in self.co_dinh and 0<self.so_dat<self.tong_qua and self.cfg_rune.get("mode")!=3:
            from tui_rune import chon_hai
            _,dep = chon_hai([da],self.tram_ct[p][0],self.tram.ten,self.gia,self.div,self.cfg_rune)
            return c[0],c[1],dep,c[3]
        return c

    def ct_party(self):
        """Các dòng của từng cột cho chế độ Đi party. Đang đặt dở mà cột đã bấm chọn thì chỉ còn dòng đó, các cột khác tính theo."""
        if not 0<self.so_dat<self.tong_qua:
            return self.tram_ct
        return {p:(v[0],[da]) if (da:=self.dang_chon.get(p)) and p not in self.co_dinh else v for p,v in self.tram_ct.items()}

    def goi_rune(self):
        """Cho phần đọc bảng Runeshape: chỗ người chơi, các dòng, lựa chọn và dòng đã cố định của từng cột, các cột đã cố định,
        địa chỉ trạm."""
        return (*self.cho,{p:(vang,[*self.co_dinh.get(p,ds)],self.lua_cot(p),ds[0][0] if p in self.co_dinh and len(ds)==1 else None)
                           for p,(vang,ds) in self.tram_ct.items()},
                frozenset(self.co_dinh),dict(self.tram_dc))

    def biet(self, p):
        """Đã biết gì về cột: chưa đọc, đọc được, đã cố định. Đổi thì có thể phải tính lại tuyến."""
        return 2 if p in self.co_dinh else int(p in self.tram_rune)

    def xet_co_dinh(self, obj, p, sm, tram, vang):
        """Cột đã dùng Liquid Verisium: chỉ còn đúng dòng đang có, nên đợt quái, rune và thưởng đều tính theo dòng đó."""
        self.tram_dc[p] = tram
        quay,ct = self.tram.da_quay(self.c,sm,tram)
        self.dang_chon[p] = ct if quay else self.tram.dang_chon(self.c,tram)
        if not quay:
            self.co_dinh.pop(p,None)
            return
        o,ds = self.tram_ct[p]
        self.co_dinh[p] = ds
        if ct:
            self.tram_ct[p] = o,[ct]
            runes,mon,sl = ct
            obj["lua"] = len(runes),{self.tram.ten[runes[i]]:mon for i in vang if i<len(runes)}
            g = (self.gia.get(mon) or 0)*sl
            obj["gia"] = (mon,g/self.div,len(runes),"") if self.div and g>=self.div else ""

    def nut_noi(self, kh):
        """Nút tính đường nối: (x trái, mép trên dòng số, rộng, chữ, có nên bấm không). Như nút Run của RunecraftHelper:
        hiện suốt từ lúc thấy trạm nổ tới lúc nổ, kể cả khi đã đặt hết thuốc."""
        from tui_rune import cho_nut
        gan = min((p for p in self.nho.values() if p[3]=="Detonator"),key=lambda p:math.dist(self.cho,p[:2]),default=None)
        if not kh or not gan or self.ma_no(gan) in DA_NO:
            self.cho_bo_dem = None
            return
        t = cho_nut(self.c,self.game,kh[2:])
        self.cho_bo_dem = t and [*t,*kh[2:]]
        if not t:                                    # không thấy bộ đếm: chỉ hiện khi đứng gần trạm nổ
            if math.dist(self.cho,gan[:2])*.092>40:
                return
            # Chỗ ô thuốc nằm trong game, đo từ ảnh thật: neo theo mép phải, cỡ theo chiều cao màn hình.
            t = round(kh[2]-.606*kh[3]),round(kh[3]*.852),round(kh[3]*.074)
        co = self.ma_tuyen is not None and self.ma_tuyen==self.cau_rune
        if self.du_thuoc>time.monotonic():
            return *t,"Đã đủ quả",False
        return *t,(self.can_lai+", tính lại" if self.can_lai.startswith("Có ") else "Tính lại") if co else "Tính đường",not co or bool(self.can_lai)

    def dia_hinh(self, day):
        from tui_rune import DiaHinh
        if self.duong is None:
            try:
                self.duong = DuongBoss(self.c,self.khu[0])
            except OSError:
                return None
        ngan = max(day*.9,day-3)                 # chừa ba ô để bấm hơi lệch vẫn nối được quả sau
        if not self.dia or self.dia[0]!=(id(self.duong),ngan):
            self.dia = (id(self.duong),ngan),DiaHinh(self.duong,ngan)
        return self.dia[1]

    def lech_tuyen(self, moi):
        """Quả thứ mấy phải nằm đúng chỗ thứ mấy của tuyến, lệch quá 4 ô là sai đường. Đặt hết thuốc rồi thì thôi."""
        if len(moi)>=self.so_bom:
            return False
        return any(i>=len(self.lo_trinh) or math.dist(self.nho[q][:2],self.lo_trinh[i][:2])*.092>4 for i,q in enumerate(moi,1))

    def ke_hoach(self, game, x, y, z, cot, gia):
        """Chốt tuyến theo tọa độ thế giới. Vùng tải, giá, HUD và vị trí người chơi
        không phải là lý do để thay tuyến khi đang nối dây."""
        from tui_rune import KHUNG, TEN_CHE_DO, bo_dem, buoc_toi, chia_cum, chon_chuoi, dem_bom, dat_bom, mau_rune
        _,so,day,no,uu,tu = self.cau_rune
        def cach(p):
            return math.hypot(x-p[0],y-p[1])*.092
        self.nho_moc(cot,cach)
        self.ly_do, self.cot_bai = "", {}
        KHUNG["can"] = any(p[3]=="Detonator" and p[:2] not in self.kip_no for p in self.nho.values()) or any(p[3]=="Placed" for p in self.nho.values())
        self.dem = bo_dem(self.c,game)[0] if tu else []
        if self.dem:                                 # quả đang nhớ từ xa mà game không còn ghi: đã được hoàn tác
            co = dict(cot)
            self.nho = {i:p for i,p in self.nho.items() if p[3]!="Placed" or i in co or any(
                math.dist((p[0]*.092,p[1]*.092),q)<=3 for t in self.dem for q in t[3])}
        # Thứ tự ID ổn định hơn thứ tự duyệt cây đối tượng.
        tat_ca = [p for _,p in sorted(self.nho.items())]
        that = [p for p in tat_ca if p[3]=="Detonator"]
        # Game ghi sẵn quả nào của kíp nào, chắc hơn là đoán theo khoảng cách.
        if self.dem:
            for p in tat_ca:
                if p[3]=="Placed":
                    o = p[0]*.092,p[1]*.092
                    k = next((k for k in that for t in [self.bai_cua(k)] if t and any(math.dist(o,q)<=3 for q in t[3])),None)
                    if k and self.bom_cua.get(p)!=k:
                        self.bom_cua[p], self.ma_cum = k, None
        self.da_toi |= {p[:2] for p in tat_ca if p[3] in ("Monolith","Remnant") and cach(p)<=60}
        if self.ma_cum != (tat_ca,day,self.da_toi):
            self.ma_cum = tat_ca,day,self.da_toi
            # Quả đặt đúng chỗ tuyến đang chỉ thì thuộc bãi đó, dù kíp của bãi khác có gần hơn.
            for p in tat_ca:
                if p[3]=="Placed" and p not in self.bom_cua and self.kip in that and self.ma_tuyen == self.cau_rune and any(
                        math.dist(p[:2],t[:2])*.092<=no/2 for t in self.lo_trinh[1:]):
                    self.bom_cua[p] = self.kip
            self.cum = chia_cum(tat_ca,day,cua=self.bom_cua,da_toi=self.da_toi)
        # Bãi lẻ chỉ có một Remnant thì bỏ qua, không nối. Hiện thêm Remnant thì thành bãi thường.
        le = {}
        for k,ds in self.cum.items():
            cot_k = [p for p in ds if p[3] in ("Monolith","Remnant")]
            if all(math.dist(p[:2],cot_k[0][:2])*.092<8 for p in cot_k):
                le[k] = cot_k
        self.cot_le = {p[:2] for ds in le.values() for p in ds}
        bom_le = {p for k in le for p in self.cum[k] if p[3]=="Placed"}
        that = [p for p in that if p not in le]
        # Bấm nổ rồi nhưng các quả nổ lần lượt: còn quả chưa nổ thì các cột sau vẫn chọn rune được, nên chưa ẩn.
        # Quả đầu nổ rồi thì dây đứt, nên xét theo kíp gần nhất chứ không theo dây.
        con_bom = [p for p in self.nho.values() if p[3]=="Placed"]
        kip_co = [k for k in self.cum if self.ma_no(k) not in DA_NO or k[:2] in self.kip_no]
        dang_no = {(self.bom_cua.get(p) or min(kip_co,key=lambda k:math.dist(k[:2],p[:2])))[:2] for p in con_bom} & self.kip_no if kip_co else set()
        # Expedition đã nổ thì không nối nữa. Bấm nút chỉ mở lại khi trong bãi đang có quả vừa đặt.
        dang_co = {p for _,p in cot}
        DA_NO.difference_update(self.ma_no(k) for k in that if k[:2] in dang_no)
        DA_NO.update(self.ma_no(k) for k in that if k[:2] in self.kip_no-dang_no)
        for k in that:
            # Lỡ tưởng đã nổ: kíp ghi rõ là chưa bấm và game còn thuốc cho bãi này thì chỉ lại.
            t = self.bai_cua(k)
            if self.ma_no(k) in DA_NO and k[:2] in self.kip_chua and k in dang_co and t and len(t[3])<t[2] and len(t[3])==sum(
                    p[3]=="Placed" and p in dang_co for p in self.cum.get(k,())):
                DA_NO.discard(self.ma_no(k))
                self.canh.pop(k,None)
        for k in [k for k in that+self.noi if self.ma_no(k) in DA_NO]:
            if self.tinh_lai and k[:2] not in self.kip_no and (k[:2] in self.kip_chua and k in dang_co and cach(k)<=day or any(p[3]=="Placed" and p in dang_co and cach(p)<=day for p in self.cum.get(k,()))):
                DA_NO.discard(self.ma_no(k))
                self.canh.pop(k,None)
        da_no = {k for k in that+self.noi if self.ma_no(k) in DA_NO}
        if any(cach(k)<=day for k in da_no):
            self.tinh_lai = False
        for k in da_no:                              # quả của bãi đã nổ không được tính sang bãi bên cạnh
            self.nho = {i:p for i,p in self.nho.items() if p[3]!="Placed" or p in dang_co or p not in self.cum.get(k,())}
        that = [p for p in that if p not in da_no]
        self.noi = [p for p in self.noi if p not in da_no]
        self.cot_le |= {p[:2] for k in da_no for p in self.cum.get(k,()) if p[3] in ("Monolith","Remnant")}
        self.chon_cum(that+self.noi,cach,day)
        qua = []
        if self.kip:
            tt,qua = self.xem_no(game,cot,cach,day,tu)
            if self.kip[:2] in dang_no:
                tt = ""
            if tt=="no":
                kip = self.kip
                DA_NO.add(self.ma_no(self.kip))
                self.ke.pop(self.kip,None)
                self.canh.pop(self.kip,None)
                self.kip = self.ma_tuyen = None
                self.chon = {}
                self.tinh_lai = False
                self.khong_net = ""
                self.cot_le |= {p[:2] for p in self.cum.get(kip,()) if p[3] in ("Monolith","Remnant")}
                return
            # Chỉ ẩn khi đã nổ. Nối xong hay vừa mất quả (hoàn tác) thì đường đã vẽ vẫn đứng yên.
            if tt=="cho":
                qua = [i for i in qua if i in dict(cot)]
            if tt=="xong" and self.ma_tuyen != self.cau_rune and not self.tinh_lai:
                self.khong_net = ""
                return
        if self.ma_tuyen == self.cau_rune and self.kip in that and not self.tinh_lai and self.kip[:2] not in dang_no:
            moi = [i for i in qua if i not in self.dat_goc]
            if any(i not in self.nho for i in self.dat_cum):
                self.can_lai = "Đã hoàn tác"         # quả làm gốc của tuyến không còn
            elif self.lech_tuyen(moi):
                self.can_lai = "Đặt lệch đường"
            elif self.can_lai in ("Đặt lệch đường","Đã hoàn tác"):
                self.can_lai = ""                    # đã hoàn tác quả sai hoặc đặt lại đúng chỗ
            self.da_xet = len(moi)
        thay = {(p[:2],self.biet(p[:2])) for p in tat_ca if p[3] in ("Monolith","Remnant")}
        ma_moc = frozenset(thay),frozenset(that)
        if self.ma_tuyen == self.cau_rune and not self.tinh_lai and ma_moc != self.da_thay and self.kip in that:
            # Chưa đặt quả nào: thấy thêm hay bớt Remnant của bãi này thì tính lại cho đủ.
            # Đã đặt rồi: chỉ tính lại nếu còn cọc chưa có chỗ, hoặc tuyến lỡ nhắm vào Remnant hóa ra thuộc bãi khác.
            self.da_thay = ma_moc
            cum = self.cum
            cua = {(p[:2],self.biet(p[:2])) for p in cum[self.kip] if p[3] in ("Monolith","Remnant")}
            khac = {p[:2] for k,ds in cum.items() if k!=self.kip for p in ds}
            if khac.intersection(self.diem_trung) or (cua!=self.da_cum and (
                    len(self.lo_trinh)-1<self.so_bom or not any(p[3]=="Placed" for p in cum[self.kip]))):
                self.can_lai = self.can_lai or "Cột đã thay đổi"
            # Cột ở xa chỉ hiện ra khi đi lại gần, có khi đã đặt vài quả. Còn thuốc thì báo ngay trên nút.
            self.cot_moi = frozenset(p for p,_ in cua)-{p for p,_ in self.da_cum}
            if self.cot_moi and self.da_xet<self.so_bom and (not self.can_lai or self.can_lai.startswith(("Cột đã","Có "))):
                self.can_lai = "Có %d cột mới" % len(self.cot_moi)
        if self.ma_tuyen == self.cau_rune and self.xa_hud and cach(self.lo_trinh[0])<=day:
            self.can_lai = self.can_lai or "Đã đọc được số thuốc"      # lúc tính còn đứng xa, chưa biết số thật
        bai = self.bai_cua(self.kip) if self.kip in that else None
        self.so_dat, self.tong_qua = len(qua), bai[2] if bai else so
        if self.kip in that:
            self.cot_bai = {p[:2]:p[2] for p in self.cum[self.kip] if p[3] in ("Monolith","Remnant")}
            # Tự tính như RunecraftHelper: chưa đặt quả nào và bãi đứng yên 1,5 giây. Logbook lớn thì đợi bấm nút.
            cu = self.ma_tuyen == self.cau_rune
            if self.can_lai=="Đã hoàn tác":
                self.tu_xong = None
            if self.cot_bai and not self.tinh_lai and not qua and self.tong_qua<13 and (not cu or self.can_lai):
                vet = self.kip,self.cau_rune,tuple(sorted(self.cfg_rune.items())),frozenset((p,self.biet(p)) for p in self.cot_bai),self.tong_qua,bool(bai),self.can_lai
                if vet!=self.tu_vet:
                    self.tu_vet, self.tu_luc = vet,time.monotonic()+1.5
                elif time.monotonic()>=self.tu_luc and vet!=self.tu_xong:
                    self.tu_xong, self.tinh_lai = vet,True
        if self.tinh_lai:
            self.du_thuoc = 0
            self.khong_net = ""
            moc = [self.kip]+self.cum[self.kip] if self.kip in that else []
            # Khi chưa từng thấy kíp, chỉ nối từ quả gần người chơi
            # nếu họ chủ động yêu cầu. Không nhảy sang mốc của bãi khác.
            noi_tiep = False
            if self.tinh_lai:
                gan = min((p for p in tat_ca if p[3]=="Placed" and p not in moc and p not in bom_le),key=cach,default=None)
                if gan and cach(gan)<=no and (not moc or min(map(cach,[p for p in moc if p[3] in ("Detonator","Placed")]))>day):
                    dau = (*gan[:3],"Detonator")
                    kip = [dau]+[p for p in tat_ca if p[3]=="Detonator"]
                    moc = [dau]+[
                        p for p in chia_cum([p for p in tat_ca if p[3]!="Placed"],day,kip)[dau] if
                        all(math.dist(p[:2],q[:2])*.092>no for q in tat_ca if q[3]=="Placed")]
                    noi_tiep = True
                    self.noi = [dau]
                    self.kip = dau
            if moc and len(moc)>1:
                bai = None if noi_tiep else self.bai_cua(self.kip)
                hud = max(0,bai[2]-len(bai[3])) if bai else dem_bom(self.c,game) if tu else None
                xa_hud = False
                # Đứng xa thì HUD có thể đang đếm cọc của expedition khác.
                if hud is not None and not noi_tiep and not bai:
                    dat = [p for p in moc if p[3]=="Placed"]
                    if cach((dat or moc)[-1 if dat else 0])>day:
                        hud, xa_hud = None, True
                    elif not dat and hud<min(5,so):
                        hud = min(5,so)
                dia = self.dia_hinh(day)
                if dia:
                    dia.lan_do = 0
                def tinh(cfg, dia):
                    return dat_bom(moc,hud if hud is not None else so,day,no,uu,self.duong,gia,
                                   tru_da_dat=hud is None,tram=self.tram_rune,cfg=cfg,dia=dia,ct=self.ct_party(),
                                   ten=self.tram.ten if self.tram else (),gia_mon=self.gia,div=self.div)
                net,trung,ds,cu = tinh(self.cfg_rune,dia)
                self.ghi_them = ""
                con_cot = any(p[3] in ("Monolith","Remnant") for p in ds)
                # Không ra tuyến nào thì nới dần, còn hơn là im lặng.
                if len(net)<2 and con_cot and hud!=0 and self.cfg_rune.get("mode")==1:
                    net,trung,ds,cu = tinh({**self.cfg_rune,"mode":2},dia)
                    self.ghi_them = "  •  Bãi không có rune đẹp, nối theo "+TEN_CHE_DO[2]
                if len(net)<2 and con_cot and hud!=0 and dia:
                    net,trung,ds,cu = tinh({**self.cfg_rune,"mode":2},None)
                    self.ghi_them = "  •  Chưa tính được địa hình, có thể vướng tường"
                self.khong_net = "" if len(net)>1 else "Đã đặt hết thuốc" if hud==0 else                     "Không tìm được chỗ đặt thuốc tới các cột còn lại" if con_cot else "Không có cột nào trong tầm dây"
                if hud==0:
                    self.du_thuoc = time.monotonic()+6       # nút báo đã đủ quả, đường đang vẽ giữ nguyên
                if len(net)>1:
                    self.can_lai = ""
                    self.lo_trinh = net
                    self.goi_y = {}
                    self.doc_duoc = len(self.tram_rune)
                    self.chuoi = ([] if noi_tiep else [p[:2] for p in moc if p[3]=="Placed"])+[t[:2] for t in net[1:]]
                    self.dat_cum, self.da_xet = (set() if noi_tiep else set(qua)), 0
                    self.cao_cot = {**self.cao_cot,**{p[:2]:p[2] for p in trung if p[3] in ("Monolith","Remnant")}}
                    self.ma_tuyen = self.cau_rune
                    self.dat_goc = {i for i,p in self.nho.items() if p[3]=="Placed"}
                    self.da_thay = ma_moc
                    self.da_cum = {(p[:2],self.biet(p[:2])) for p in moc if p[3] in ("Monolith","Remnant")}
                    self.xa_hud = xa_hud
                    self.tinh_lai, self.cot_moi = False, frozenset()
                    self.diem_trung = [p[:2] for p in trung]
                    self.so_cot = sum(p[3]=="Monolith" for p in trung),sum(p[3]=="Monolith" for p in ds)
                    self.so_dot,self.tong_dot = (sum(self.tram_rune[p[:2]][0] for p in t if p[:2] in self.tram_rune)
                                                  for t in (trung,ds))
                    self.so_lan = 0
                    self.so_bom = hud if hud is not None else max(0,so-cu)
                    self.da_dat = cu or int(noi_tiep)
                    self.gia_khoa = {}
            elif self.kip in that:
                self.khong_net = "Chưa thấy cột nào của trạm nổ này, đi lại gần các cột rồi bấm lại"
            self.tinh_lai = False
        if self.ma_tuyen != self.cau_rune:
            self.chon = {}
            if self.kip in that:
                self.bao_ly_do(self.khong_net or "Chưa tính đường, bấm nút ở trên ô thuốc",cot,x,y,z)
            elif not da_no and not that:
                self.bao_ly_do("Chưa thấy trạm nổ (Detonator), đi lại gần trạm",cot,x,y,z)
            return
        trong_bai = {p[:2] for p in self.cum.get(self.kip,tat_ca)}
        party = self.cfg_rune.get("mode")==3
        dong = {p:v for p,v in (self.ct_party() if party else self.tram_ct).items() if p in trong_bai}
        vet = party and (self.chuoi,{p:(v[0],tuple(v[1])) for p,v in dong.items()},no,dict(self.cfg_rune),self.div,
                         {mon:self.gia.get(mon) for v in dong.values() for _,mon,_ in v[1]})
        if not party or not self.chon or vet!=self.vet_chon:         # cả bãi tính chung khá tốn, chỉ tính lại khi có gì đổi
            self.chon = chon_chuoi(self.chuoi,dong,no,self.tram.ten if self.tram else [],self.gia,self.div,self.cfg_rune,self.co_dinh,
                                   {p:v[0] for p,v in self.tram_rune.items()})
            self.vet_chon = vet
        self.gia_khoa.update(gia)
        tien = sum(self.gia_khoa.get(p,0) for p in self.diem_trung)
        a,b = self.so_cot
        txt = f"{no};{day};{self.cfg_rune.get('tam',1)}|{TEN_CHE_DO.get(self.cfg_rune.get('mode'),'')}  •  {len(self.lo_trinh)-1}/{self.so_bom} quả  •  Cột {a}/{b}"
        txt += self.chu_tam()
        if b and not self.doc_duoc:
            txt += "   •   Chưa đọc được ô rune"
        txt += f"  •  Đợt quái {sum(len(c[2]['runes']) for c in self.chon.values()) if party and self.chon else self.so_dot}/{self.tong_dot}"
        if party:
            lan = [c[2]["lan"] for c in sorted(self.chon.values(),key=lambda c:c[0]) if self.cfg_rune.get(c[2]["lan"],0)>=max(1,self.cfg_rune.get("nguong",25))]
            if lan:
                txt += "  •  Lan "+", ".join(lan)
        elif tien and self.div:
            txt += f"  •  {so_gon(tien)}D"
        self.tom_tat = txt+getattr(self,"ghi_them","")+("  •  "+self.can_lai+", bấm nút để tính lại" if self.can_lai else "")
        # Vẽ cả tuyến cho tới khi bãi nổ. Quả đã đặt đánh dấu ✓, hoàn tác thì dấu tự mất.
        toi = buoc_toi(self.lo_trinh,[self.nho[i] for i in qua if i not in self.dat_goc and i in self.nho],no)
        self.net_rune = [(u,v,w,"bom:"+("+" if not i and self.da_dat else str(i)+"✓"*(0<i<=toi))) for i,(u,v,w,*_) in enumerate(self.lo_trinh)]
        for p,w in self.cot_bai.items():             # mỗi cột một nhãn: quả thứ mấy, rune nên lan, giá
            c = self.lua_cot(p)
            rune = c and c[2].get("lan",c[2]["rune"])
            ten = "%d %s" % (c[0],rune or "%d đợt" % len(c[2]["runes"])) if c else self.ten_cot(p)
            self.net_rune.append((*p,w,"goiy:%s|%s|%s" % (mau_rune(rune,self.cfg_rune) if c else "#909090",ten,self.gia_cot(p))))
        self.net_rune.append((*self.lo_trinh[0][:3],"kehoach:"+self.tom_tat))

    def ten_cot(self, p):
        """Chưa có tuyến thì ghi rune mạnh nhất cột này lan ra được, không có rune thì ghi số đợt quái."""
        lua = self.tram_rune.get(p)
        rune = lua and max(lua[1],key=lambda r:self.cfg_rune.get(r,0),default=None)
        return rune or (lua and "%d đợt" % lua[0]) or ""

    def gia_cot(self, p):
        t = self.tot_cot(p)
        return self.chu_gia(t[2]) if t else ""

    def vi_tri_nhanh(self):
        """Giữa hai lần đọc danh sách, chỉ cập nhật bản đồ, nhân vật và các dấu đang hiện."""
        c = self.c
        if c.ptr(self.game+656) != self.khu[0]:
            raise OSError("Đang chuyển khu")
        self.ban = self.ban_do(self.game)
        x,y,z = self.vi_tri(self.render)
        diem = []
        for render, loai in self.dong:
            try:
                u,v,w = self.vi_tri(render)
                diem.append((u-x,v-y,w-z,loai))
            except OSError:
                continue
        diem.extend((u-x,v-y,0,k) for u,v,k in self.tinh)
        diem.extend((u-x,v-y,w-z,k) for u,v,w,k in self.net_rune)
        return diem

    def quet(self, radar, da_dem, khu="", moc_act=None):
        c = self.c
        g = c.ptr(c.goc)
        game = c.ptr(g+144)
        dau,cuoi = struct.unpack("<QQ", c.doc(g+16,16))
        if not (0 < cuoi-dau <= 512 and game and c.ptr(cuoi-16) == game):
            raise OSError("Đang chuyển khu")
        if radar:
            try:
                self.ban = self.ban_do(game)
            except OSError:
                self.ban = None
        a = c.ptr(game+656)
        nv = c.ptr(a+1512)
        khoa = (a,nv,radar,c.ptr(a+1228) & 0xffffffff,khu, bool(self.cau_rune), self.chi_rune)
        if self.khu != khoa:
            self.ma_tuyen = None
            self.quen_khu()
            self.moc_act = moc_act or {}
            self.da_den.clear()
            self.dang_di = None
            self.cache = {}
            self.render = self.thanh_phan(nv)[b"Render"]
            try:
                self.dich = self.dia_danh(a) if radar and not self.chi_rune else []
            except OSError:
                self.dich = []
            self.duong = None
            self.thu_lai = time.monotonic()+4
            self.khu = khoa
        if radar and not self.chi_rune and not self.dich and time.monotonic() > self.thu_lai:
            self.thu_lai = time.monotonic()+30
            self.dich = self.dia_danh(a)
        if self.cau_rune and self.tu_tam:
            self.cong_mod(a,khu)
        x,y,z = self.vi_tri(self.render)
        self.cho = x,y
        self.con = set()
        da_dem = da_dem.setdefault(khoa[3],{"id":set(),"nam":{}})["id"] if da_dem is not None else ()      # mã món chỉ riêng trong một khu
        h,n = struct.unpack("<QI", c.doc(a+1872,12))
        if not 0 < n <= 8192:
            raise OSError("Chưa có đối tượng")
        todo, seen = [c.ptr(h+8)], {h}
        moi, diem, roi, gia_tram = {}, [], {}, {}
        cot_rune = []
        from tui_rune import mau_rune
        self.tram_rune = {}
        self.dong = []
        self.game = game
        while todo and len(seen) <= n+8:
            p = todo.pop()
            if p in seen:
                continue
            seen.add(p)
            try:
                l,r,i,e = struct.unpack("<Q8xQ8xI4xQ", c.doc(p,48))
                todo.extend((l,r))
                if not e or e == nv:
                    continue
                if i in da_dem:
                    self.con.add(i)
                    continue
                key = (i,e)
                obj = self.cache.get(key)
                if obj is None:
                    obj = self.doi_tuong(e, radar)
                if "mon" in obj and not obj["mon"]:
                    continue
                moi[key] = obj
                if obj.get("mon"):
                    roi[i] = obj["mon"]
                elif radar and obj:
                    tp = obj["tp"]
                    if tp.get(b"Life") and not any(c.doc(tp[b"Life"]+480,4)):
                        continue
                    if tp.get(b"Chest") and c.doc(tp[b"Chest"]+360,1) != b"\0":
                        continue
                    u,v,w = self.vi_tri(tp[b"Render"])
                    loai = obj["loai"]
                    if loai in ("rune:Monolith","rune:Remnant"):
                        if obj["luc"]<=time.monotonic():
                            from tui_rune import Monolith
                            self.tram = self.tram or Monolith()
                            try:
                                vang, dc = [], []
                                tt = self.tram.doc(c,tp.get(b"StateMachine"),e,vang,dc)
                            except (OSError,struct.error):
                                tt = None
                            obj["lua"] = (tt[0],self.tram.lua_chon(tt,self.cap,vang)) if tt else None
                            if tt:
                                self.tram_ct[round(u),round(v)] = tuple(sorted(set(vang))),self.tram.cong_thuc(tt,self.cap)
                            obj["gia"] = self.tram.thuong(tt,self.cap,self.gia,self.div,True)
                            if tt:
                                self.xet_co_dinh(obj,(round(u),round(v)),tp.get(b"StateMachine"),dc[0],vang)

                            obj["luc"] = time.monotonic()+.8
                        if obj["lua"]:
                            self.tram_rune[round(u),round(v)] = obj["lua"]
                        cho = round(u),round(v)
                        if obj["gia"]:
                            gia_tram[cho] = obj["gia"][1]
                        # Cột của bãi đang có tuyến đã có nhãn riêng.
                        if not (self.ma_tuyen and cho in self.cot_nhan):
                            lua = obj["lua"]
                            tot = lua and max(lua[1],key=lambda r:self.cfg_rune.get(r,0),default=None)
                            chu = "" if cho in self.cot_le else tot or (lua and "%d đợt" % lua[0]) or ""
                            loai += ":%s|%s|%s" % (mau_rune(tot,self.cfg_rune),chu,self.gia_cot(cho))
                    if loai=="rune:Detonator" and obj["luc"]<=time.monotonic():
                        from tui_rune import da_bam_no
                        obj["luc"] = time.monotonic()+.3
                        bam = da_bam_no(c,tp.get(b"StateMachine"))
                        (self.kip_no if bam else self.kip_chua).add((round(u),round(v))) if bam is not None else None
                        if bam is not False:
                            self.kip_chua.discard((round(u),round(v)))
                    if loai.startswith("rune:"):
                        cot_rune.append((i,(round(u),round(v),round(w),loai.split(":")[1])))
                    self.dong.append((tp[b"Render"],loai))
                    diem.append((u-x,v-y,w-z,loai))
            except (OSError, KeyError, struct.error):
                continue
        self.cache = moi
        self.net_rune = []
        if not self.cau_rune or not self.cau_rune[0]:
            self.ma_tuyen = None
        else:
            try:
                self.ke_hoach(game,x,y,z,cot_rune,gia_tram)
                self.loi = ""
            except (OSError,struct.error):
                raise
            except Exception as e:                   # lỗi lạ: hiện ra trên bản đồ và ghi lại, radar vẫn chạy
                from tui_rune import vet_loi
                self.loi, self.tinh_lai, self.ma_tuyen = vet_loi(e), False, None
                self.net_rune = [(x,y,z,"lydo:Runecraft Helper gặp lỗi, đã ghi vào cache\\expedition.txt  •  "+type(e).__name__)]
            self.cot_nhan = frozenset(self.cot_bai) if self.ma_tuyen else frozenset()
            if self.cum or self.loi:
                self.ghi_so()
        dich = [(u,v) for u,v,k in self.dich if k=="dau"]
        if self.moc_act:
            ds = self.dich + [(round(x+dx),round(y+dy),k) for dx,dy,_,k in diem if k.startswith("act:")]
            muc = self.chon_moc(x,y,ds)
            dich = [muc[:2]] if muc else []
        if dich:
            try:
                if self.duong is None:
                    self.duong = DuongBoss(c,a)
                den = min(dich,key=lambda p:(p[0]-x)**2+(p[1]-y)**2)
                loi = self.duong.theo(x,y,den)
                diem.extend(loi)
                if self.moc_act:
                    if not loi and len(ds)>1:
                        self.da_den.add(muc)
                    else:
                        diem.append((den[0]-x,den[1]-y,0,"den:"+muc[2][4:]))
            except OSError:
                pass
        diem.extend((u-x,v-y,0,k) for u,v,k in self.dich)
        self.tinh = [(dx+x,dy+y,k) for dx,dy,_,k in diem[len(self.dong):]]
        diem.extend((u-x,v-y,w-z,k) for u,v,w,k in self.net_rune)
        return diem,roi


TAM_NHAT, TAM_THA = 700, 80      # đơn vị tọa độ game: món biến mất trong tầm này là có người nhặt; món thả ra nằm sát chân


def ghi_roi(mp, roi, dem, loc=None, con=(), cho=None):
    """Cộng đồ vừa rơi vào map, mỗi món một lần. Món loot filter ẩn thì ghi riêng vào "an", không tính tiền.
    Món giống hệt món đã nhặt trong map mà hiện ra ngay dưới chân là đồ thả lại: ghi vào "nghi", không cộng lần nữa."""
    nam, nhat = dem["nam"], mp.setdefault("nhat",{})
    for i in [i for i in nam if i not in con]:
        ten,sl,vt = nam.pop(i)
        if cho and math.dist(vt,cho) <= TAM_NHAT:
            nhat[ten] = nhat.get(ten,0) + sl
    for i,(ten,sl,ma,*vt) in roi.items():
        if i not in dem["id"]:
            dem["id"].add(i)
            if vt:
                nam[i] = ten,sl,vt[0]
            o = mp["roi"] if loc is None or loc.hien(ten,ma,sl,mp.get("cap") or 0) else mp.setdefault("an",{})
            if vt and cho and nhat.get(ten,0) >= sl and math.dist(vt[0],cho) <= TAM_THA:
                nhat[ten] -= sl
                if o is mp["roi"]:
                    o = mp.setdefault("nghi",{})
            o[ten] = o.get(ten,0) + sl


def quet_vung(may):
    from overlay import ChiSo
    bo = None
    shift_cu = False
    doc_lai = tiep = 0
    while True:
        time.sleep(max(.001, tiep-time.monotonic()))
        gio = time.monotonic()
        tiep = gio + .2
        dat = may.dat
        plugin = dat.get("plugin") or {}
        radar = plugin.get("radar", False) and dat.get("hien", True)
        with may.khoa:
            mp = may.theo.map if not may.theo.nha else None
            party = may.dem_map(mp)
            dem = mp["dem"] if party else None
            if party == "moi":
                noi(su="vao", m=sach(mp), cu=may.theo.luu())
        rune = plugin.get("rune") and dat.get("hien",True) and (dat.get("rune_map",True) or dat.get("rune_bom",True) or dat.get("rune_ds",True))
        chi_rune = bool(rune and not radar)
        truoc = may.m.truoc() if radar or rune else None
        radar = bool(truoc)
        h = truoc or (may.m.game() if party else None)
        if not h or may.tt.get("nha"):
            may.diem, may.vong, may.nut_noi, may.bam_noi = [], None, None, 0
            doc_lai = 0
            if bo and not (radar or party):
                bo.c.dong()
                bo = None
            continue
        try:
            pid = may.m.w.DWORD()
            may.m.u.GetWindowThreadProcessId(h, ctypes.byref(pid))
            if not bo or bo.c.pid != pid.value:
                if bo:
                    bo.c.dong()
                bo = QuetVung(ChiSo(pid.value))
                doc_lai = 0
            if radar:
                tiep = gio + (.2 if chi_rune and not may.diem else 1/30)
            shift = False
            if rune and radar and getattr(may,"nut_noi",None):
                from tui_rune import cau_hinh
                ma = cau_hinh(dat.get("rune_cfg"))["phim"]
                shift = bool(ma and may.m.u.GetAsyncKeyState(ma)&0x8000)
            if shift and not shift_cu and getattr(may,"nut_noi",None) and not getattr(may,"bam_noi",0):
                may.bam_noi = 1
            shift_cu = shift
            if getattr(may,"bam_noi",0) and radar:
                may.bam_noi = 2
                bo.tinh_lai = bool(rune and dat.get("rune_bom",True))
                doc_lai = 0
            day_du = not radar or gio >= doc_lai or not bo.khu or not bo.khu[2]
            if day_du:
                khu = re.sub("^C_", "", may.tt.get("khu") or "")
                if rune:
                    from tui_rune import cau_hinh
                    cfg = cau_hinh(dat.get("rune_cfg"))
                    if bo.cfg_rune != cfg:
                        bo.cfg_rune = cfg
                        bo.ma_tuyen = None
                bo.div = dat.get("div_rune",0) if time.time()-dat.get("gia_rune_luc",0)<1800 else 0
                bo.cap, bo.gia = may.tt.get("cap",0), dat.get("gia_rune",{})
                bo.gia_tu = dat.get("rune_gia_tu",1)
                bo.chi_rune, bo.tu_tam = chi_rune and radar, dat.get("rune_tam",True)
                bo.cau_rune = (dat.get("rune_bom",True),dat.get("rune_so",5),dat.get("rune_day",90),
                               dat.get("rune_no",29),dat.get("rune_uu",True),dat.get("rune_hud",True)) if radar and rune else None
                diem, roi = bo.quet(radar, dem, khu, None if bo.chi_rune else may.moc_act.get(khu))
                if getattr(may,"bam_noi",0)==2:
                    may.bam_noi = 0
                if radar and rune and dat.get("rune_ds",True):
                    may.ds_rune = time.monotonic(),bo.danh_sach()
                may.nut_noi = bo.nut_noi(may.m.khung(h)) if radar and rune and dat.get("rune_bom",True) else None
                doc_lai = time.monotonic() + .16
            else:
                diem = bo.vi_tri_nhanh()
            with may.khoa:
                if mp is may.theo.map and not may.theo.nha:
                    may.ban = bo.ban if radar else None
                    may.diem = diem
                    bo.hien_chon = dat.get("rune_chon",True)
                    may.goi_rune = bo.goi_rune() if radar and rune else None
                    may.vong = bo.vong_dat() if radar and rune and dat.get("rune_dat",True) else None
                    if party and day_du and may.dem_map(mp):
                        ghi_roi(mp, roi, dem[bo.khu[3]], may.loc, bo.con, bo.cho)
                        cap_nhat = roi or not mp.get("da_quet")
                        mp["da_quet"] = True
                        if cap_nhat:
                            noi(su="roi", id=mp["id"], do=dict(mp["roi"]), an=dict(mp.get("an") or {}), nghi=dict(mp.get("nghi") or {}))
                            may.giu_farm()
        except (OSError, KeyError, struct.error):
            may.diem, may.vong, may.nut_noi, may.bam_noi = [], None, None, 0
            doc_lai = 0
            time.sleep(.2)


def phep_chieu(cao, lon, zoom):
    """Radar.Helper dùng đơn vị lưới và đường chéo theo tỉ lệ giao diện 2560 × 1600."""
    goc = .675442420521806
    cheo = math.hypot(2560,1600)*cao/1600
    he_so = cheo * zoom * (.187812 if lon else .748) / 240
    return math.cos(goc)*he_so, math.sin(goc)*he_so


def chieu_delta(dx,dy,dz,he_so):
    ngang,doc = he_so
    return (dx-dy)*.092*ngang, (dz/10.86957-(dx+dy)*.092)*doc


# Mỗi loại dấu trên radar có một công tắc riêng. Cài đặt radar_an giữ các loại đang tắt.
LOAI_RADAR = (("quai", "Quái thường"), ("magic", "Quái Magic"), ("rare", "Quái Rare"), ("boss", "Quái Unique"),
              ("than", "Đồng minh"), ("ban", "Người chơi"), ("npc", "NPC"), ("ruong", "Rương chưa mở"),
              ("den", "Shrine / Runestone"), ("cong", "Cổng / checkpoint"), ("thang", "Cầu thang"), ("dau", "Chữ Boss"),
              ("act", "Tên mốc trong Act"), ("loi", "Đường dẫn"))


def radar_an(d):
    """Các loại đang tắt. Chưa chọn lần nào thì theo hai công tắc cũ."""
    an = d.get("radar_an")
    if isinstance(an, list):
        return an
    return ([] if d.get("radar_quai", True) else ["quai", "magic", "than"]) + ([] if d.get("radar_do", True) else ["ruong"])


class Radar:
    MAU = {"act":"#f8f4dd", "loi":"#ffb1a0", "dau":"#ffa75b","thang":"#d7c5ff","than":"#b1dc9a","den":"#d6aaff","quai":"#ff6f60", "magic":"#6ca6ff", "rare":"#ffd85e", "boss":"#ff8d30",
           "ban":"#69f6b5", "npc":"#eee9ff", "ruong":"#efbe81", "cong":"#6ddcff"}

    def __init__(self, lop):
        self.lop = lop
        self.cua = self.ky = self.khung = self.vung = None
        self.dau = {}
        self.net = None
        self.lop.r.after(50, self.cap_nhat)

    def cap_nhat(self):
        m = self.lop.may
        plugin = m.dat.get("plugin") or {}
        bat = (plugin.get("radar") or plugin.get("rune")) and m.dat.get("hien", True)
        try:
            if bat and m.diem:
                h = m.m.truoc()
                self.nhip(m.m.khung(h) if h else None)
            elif self.cua and self.cua.state() != "withdrawn":
                self.cua.withdraw()
                self.ky = None
        finally:
            self.lop.r.after(16 if bat and m.diem else 150, self.cap_nhat)

    def nhip(self, kh):
        m = self.lop.may
        d = m.dat
        diem, ban = m.diem, m.ban
        plugin = d.get("plugin") or {}
        if not kh or not diem or not d.get("hien",True) or not (plugin.get("radar") or plugin.get("rune")):
            if self.cua:
                self.cua.withdraw()
            return
        if not self.cua:
            tk = self.lop.tk
            nen = "#010203"
            self.cua = tk.Toplevel(self.lop.r, bg=nen, bd=0, highlightthickness=0)
            self.cua.withdraw()
            self.cua.overrideredirect(True)
            self.cua.attributes("-topmost",True,"-transparentcolor",nen)
            self.canvas = tk.Canvas(self.cua,bg=nen,bd=0,highlightthickness=0)
            self.cua.update_idletasks()
            u = m.m.u
            h = self.lop.chinh.kieu_cua(self.cua)
            u.SetWindowLongW(h,-20,u.GetWindowLongW(h,-20)|0x20)
        x,y,w,h = kh
        if not ban:
            if self.vung is not None:
                self.canvas.place_forget()
                self.vung = self.ky = None
            return
        lon, shift_x, shift_y, zoom = ban
        size = h*402/1600
        W,H = (w,h) if lon else (round(size),round(size))
        le = h*10/1600
        tx,ty = (x,y) if lon else (round(x+w-size-le),round(y+le))
        ox = W/2 + shift_x + (.6 if lon else -5)
        oy = H/2 + shift_y + (.3 if lon else 0)
        he_so = phep_chieu(h if lon else size, lon, zoom)
        an = frozenset(radar_an(d))
        ky = (kh,lon,he_so,ox,oy,diem,d.get("rune_map",True),an)
        if self.ky != ky:
            self.ky = ky
            # Giữ cửa sổ trong suốt cố định để Windows không vẽ lại nền khi đổi bản đồ.
            if self.khung != kh:
                self.khung = kh
                self.cua.geometry(f"{w}x{h}{x:+d}{y:+d}")
            vung = (tx-x,ty-y,W,H)
            if self.vung != vung:
                self.vung = vung
                self.canvas.place(x=tx-x,y=ty-y,width=W,height=H)
            cv = self.canvas
            dung = {}
            def chieu(dx,dy,dz):
                u,v = chieu_delta(dx,dy,dz,he_so)
                return ox+u,oy+v

            # Quái di chuyển không làm vẽ lại kế hoạch Expedition đứng yên.
            ma_rune = (lon,W,H,ox,oy,he_so,d.get("rune_map",True),d.get("rune_mo",45),
                       tuple(p for p in diem if p[3].startswith(("bom:","rune:","kehoach:","goiy:","lydo:"))))
            doi_rune = ma_rune != getattr(self,"ma_rune",None)
            if doi_rune:
                cv.delete("tuyen_rune")
                self.ma_rune = ma_rune
            nhan_rune = []
            net = [chieu(u,v,z) for u,v,z,k in diem if k.startswith("bom:")]
            if net and doi_rune:
                from tui_rune import ve_ke_hoach
                chu = next((k[8:] for *_,k in diem if k.startswith("kehoach:")), "")
                so_bom = [k[4:] for *_,k in diem if k.startswith("bom:")]
                ve_ke_hoach(cv,net,chu,lon,he_so,W,H,so_bom[0]=="+",sum(t.endswith("✓") for t in so_bom),d.get("rune_mo",45))
            if lon and doi_rune and not net:
                chu = next((k[5:] for *_,k in diem if k.startswith("lydo:")), "")
                if chu:
                    from tui_rune import ghi_tren
                    ghi_tren(cv,chu,W,H)
            duong = [(ox,oy)] + [chieu(u,v,z) for u,v,z,k in diem if k=="loi" and k not in an]
            if len(duong)>1:
                if self.net is None:
                    self.net = cv.create_line(duong,fill="#ffb1a0",width=1.5,joinstyle="round")
                    cv.tag_lower(self.net)
                else:
                    cv.coords(self.net, *(v for xy in duong for v in xy))
            elif self.net is not None:
                cv.delete(self.net)
                self.net = None
            dich_act = next((k[4:] for _,_,_,k in diem if k.startswith("den:")), None)
            vi_tri_nhan = []
            for dx,dy,dz,k in diem:
                if k=="loi" or k.startswith("den:"):
                    continue
                if k in an or "act" in an and k.startswith("act:"):
                    continue
                a,b = chieu(dx,dy,dz)
                if k.startswith("goiy:"):
                    if doi_rune and d.get("rune_map",True) and (not lon or 0<a<W and 0<b<H):
                        mau,chu,gia = k[5:].split("|")
                        nhan_rune.append((a,b,chu,mau,gia))
                    continue
                if k.startswith(("bom:","kehoach:","lydo:")):
                    continue
                if k.startswith("rune:"):
                    if not doi_rune or not d.get("rune_map",True) or lon and not (0<a<W and 0<b<H):
                        continue
                    if k.startswith(("rune:Monolith","rune:Remnant")):
                        nhan = k[5:].partition(":")[2]
                        if nhan:
                            mau,chu,gia = nhan.split("|")
                            nhan_rune.append((a,b,chu,mau,gia))
                    elif lon and k not in ("rune:Detonator","rune:Placed","rune:Marker","rune:Chest"):
                        cv.create_text(a,b,text="•" if k=="rune:Marker" else k[5:],
                            font=("Segoe UI",9,"bold"),fill="#8cf7ea",tags="tuyen_rune")
                    continue
                if k.startswith("act:"):
                    ten = k[4:]
                    chon = ten == dich_act
                    if not chon and (not lon or not (0<a<W and 0<b<H)):
                        continue
                    if chon and not (0<a<W and 0<b<H):
                        a,b = W/2, H-25
                    a = min(W-94,max(94,a))
                    b = min(H-25,max(25,b-20))
                    for lech in (0,40,-40,80,-80,120,-120):
                        y_nhan = b+lech
                        if not 22 <= y_nhan <= H-22:
                            continue
                        if abs(a-ox)<96 and abs(y_nhan-oy)<28:
                            continue
                        if all(abs(a-u)>186 or abs(y_nhan-v)>38 for u,v in vi_tri_nhan):
                            b = y_nhan
                            break
                    vi_tri_nhan.append((a,b))
                    mau = "#ffdb70" if "passive" in ten.lower() or "spirit" in ten.lower() else "#f8f4dd"
                    ds = self.dau.setdefault(k, [])
                    i = dung.get(k,0)
                    dung[k] = i+2
                    if i == len(ds):
                        ds.append(cv.create_rectangle(0,0,1,1,fill="#131921",outline="#715633"))
                        ds.append(cv.create_text(a,b,text=ten,font=("Segoe UI",10,"bold"),width=172,justify="center",fill=mau))
                    cv.coords(ds[i+1],a,b)
                    x1,y1,x2,y2 = cv.bbox(ds[i+1])
                    cv.coords(ds[i],x1-4,y1-2,x2+4,y2+2)
                    if chon:
                        cv.tag_raise(ds[i])
                        cv.tag_raise(ds[i+1])
                    continue
                if not (0<a<W and 0<b<H):
                    continue
                r = 2 if k in ("quai","magic") else 5 if k in ("rare","boss") else 4
                nhan = k in ("dau","thang","den")
                toa_do = (a,b) if nhan else (a-r,b-r,a+r,b+r)
                ds = self.dau.setdefault(k, [])
                i = dung.get(k,0)
                dung[k] = i+1
                if i < len(ds):
                    cv.coords(ds[i], *toa_do)
                elif nhan:
                    ds.append(cv.create_text(a,b,text={"dau":"Boss","thang":"↗","den":"✦"}[k],
                                             fill=self.MAU[k],font=("Segoe UI",10,"bold")))
                else:
                    ve = cv.create_rectangle if k in ("ruong","cong") else cv.create_oval
                    ds.append(ve(*toa_do,fill=self.MAU[k],outline="#181818",tags=(k,)))
            for k,ds in self.dau.items():
                while len(ds)>dung.get(k,0):
                    cv.delete(ds.pop())
            cv.tag_raise("rare")
            cv.tag_raise("boss")
            if nhan_rune:
                from tui_rune import ve_nhan
                ve_nhan(cv,nhan_rune,W,H,lon,net)
            if ma_rune[-1]:
                cv.tag_raise("tuyen_rune")
        if self.cua.state()=="withdrawn":
            self.cua.deiconify()





class May:
    def __init__(self, dat):
        self.m, self.dat, self.ve = Man(), dat, queue.Queue()
        self.diem, self.ban = [], None
        self.theo = Theo(dat.get("cu"))
        self.giu_luc = 0
        self.mo_farm()
        self.log, self.cho_ten = None, False
        with open(os.path.join(HERE, "tui_act.json"), encoding="utf-8") as f:
            act = json.load(f)
            self.ma = act["ma"]
            self.moc_act = act.get("radar", {})
        self.nhat = Nhat(self.ma)
        self.khoa = threading.Lock()
        self.tt = {"game": False, "log": False, "tui": False, "khu": "", "cap": 0, "nha": True, "la": 0, "den": False, "co": ""}
        self.lech = dat.get("lech") if isinstance(dat.get("lech"), dict) else {}      # cỡ màn hình -> độ lệch đã dò
        self.lan, self.nghi_do, self.lech_r = 0, 0.0, (0, 0)
        self.hong = []
        self.loc, self.loc_ky, self.loc_luc = None, None, 0

    def bao(self, **k):
        moi = {**self.tt, **k}
        if moi != self.tt:
            self.tt = moi
            noi(su="tt", **moi)

    # ---- farm: chỉ đếm từ lúc bấm Bắt đầu farm
    def dem_map(self, mp):
        """Map này có đang được đếm đồ rơi không. Lần đầu thì mở sổ cho nó và trả "moi"."""
        tu = self.dat.get("farm_tu") or 0
        if not tu or not mp or mp["id"] < tu or not (self.dat.get("plugin") or {}).get("pm", True):
            return False
        if "roi" in mp:
            return True
        mp.update(party=True, roi={}, dem={})
        return "moi"

    def giu_farm(self, ngay=False):
        """Ghi các map đang farm ra đĩa, để tool mở lại giữa chừng không đếm lại đồ còn dưới đất."""
        if not ngay and time.monotonic() - self.giu_luc < 5:
            return
        self.giu_luc = time.monotonic()
        ds = [{**{k: v for k, v in m.items() if k in SACH + ("seed", "roi", "nghi", "nhat", "da_quet")}, "dem": [[k, sorted(v["id"]), [[i, *x] for i, x in v["nam"].items()]] for k, v in m["dem"].items()]} for m in self.theo.da.values() if "roi" in m]
        try:
            os.makedirs(os.path.dirname(GIU_FARM), exist_ok=True)
            with open(GIU_FARM + ".moi", "w", encoding="utf-8") as f:
                json.dump(ds, f, ensure_ascii=False)
            os.replace(GIU_FARM + ".moi", GIU_FARM)
        except OSError:
            pass

    def mo_farm(self):
        tu = self.dat.get("farm_tu") or 0
        try:
            with open(GIU_FARM, encoding="utf-8") as f:
                ds = json.load(f)
            for m in ds if tu else []:
                if m["id"] >= tu and m.get("seed"):
                    m["dem"] = {k: {"id": set(a), "nam": {i: (t, s, tuple(v)) for i, t, s, v in b}} for k, a, b in m["dem"]}
                    self.theo.da[m["khu"], m["seed"]] = m
        except (OSError, ValueError, KeyError, TypeError):
            pass

    def xem_loc(self):
        """Vài giây xem lại một lần: người chơi đổi filter trong game hoặc trên web thì đọc lại."""
        chon = str(self.dat.get("pm_loc") or "")
        if time.monotonic() < self.loc_luc and self.loc_ky and self.loc_ky[0] == chon:
            return
        self.loc_luc = time.monotonic() + 4
        try:
            tep, ly = loc_tim(chon)
            ky = chon, tep, os.path.getmtime(tep) if tep else ly
            if ky != self.loc_ky:
                self.loc, self.loc_ky = Loc(tep) if tep else None, ky
                self.bao(loc=[loc_ten(tep) if tep else "", ly])
        except (OSError, ValueError):
            self.loc, self.loc_ky = None, (chon, None, "hong")
            self.bao(loc=["", "hong"])

    # ---- log
    def lich_su(self, f, dai):
        """Đọc lại log cũ một lượt để biết từng nhân vật đã qua đâu, nhận gì. Tối đa 200 MB cuối."""
        self.nhat = Nhat(self.ma)
        f.seek(max(0, dai - 200_000_000))
        cuoi, du = None, b""
        while f.tell() < dai:
            b = du + f.read(min(4_000_000, dai - f.tell()))
            *dong, du = b.split(b"\n")
            for d in dong:
                if self.nhat.dong(d) and b"Generating level" in d:
                    pass
                if b"Generating level" in d:
                    cuoi = KHU.match(d.decode("utf-8", "replace")) or cuoi
        noi(su="nv", ds=self.nhat.xem())
        return cuoi, du

    def doi_khu(self, m, t):
        cap, khu, seed = int(m[1]), m[2], m[3] or ""
        self.cho_ten = True
        with self.khoa:
            truoc = self.theo.map if not self.theo.nha else None
            bo = self.theo.vung(khu, cap, seed, t)
            nha, mp, cho = self.theo.nha, self.theo.map, self.theo.cho
            self.diem = []
            if not nha:
                self.dem_map(mp)
            if bo and not bo.get("party"):
                noi(su="map", m=sach(bo), cu=self.theo.luu())
            if nha and truoc and cho:
                noi(su="ve", m=sach(cho), cu=self.theo.luu())
                self.giu_farm(True)
            elif not nha:
                noi(su="vao", m=sach(mp), cu=self.theo.luu())
        self.bao(khu=khu, cap=cap, nha=nha)

    def doc_log(self):
        f = None
        while True:
            try:
                h = self.m.game()
                self.bao(game=bool(h))
                self.xem_loc()
                if f is None:
                    self.log = tep_log(self.m, h)
                    if not self.log:
                        self.bao(log=False)
                        time.sleep(4)
                        continue
                    f = open(self.log, "rb")
                    cuoi, du = self.lich_su(f, os.path.getsize(self.log))
                    self.bao(log=True)
                    if cuoi:
                        if nghi(cuoi[2]):
                            self.bao(khu=cuoi[2], cap=int(cuoi[1]), nha=True)
                        else:
                            self.doi_khu(cuoi, time.time())
                if os.path.getsize(self.log) < f.tell():
                    f.close()
                    f = None
                    continue
                b = du + f.read()
                *dong, du = b.split(b"\n")
                doi = False
                for d in dong:
                    doi = self.nhat.dong(d) or doi
                    if b"[SCENE] Set Source [" in d:          # tên khu hiện trên màn hình, dòng ngay sau dòng đổi khu
                        n = d.split(b"Set Source [", 1)[1].split(b"]")[0].decode("utf-8", "replace")[:60]
                        if self.cho_ten and n[:1] != "(":
                            self.cho_ten = False
                            with self.khoa:
                                if not self.theo.nha and self.theo.map and not self.theo.map.get("ten"):
                                    self.theo.map["ten"] = n
                                    noi(su="vao", m=sach(self.theo.map), cu=self.theo.luu())
                        continue
                    m = KHU.match(d.decode("utf-8", "replace")) if b"Generating level" in d else None
                    if m:
                        self.doi_khu(m, time.time())
                if doi:
                    noi(su="nv", ds=self.nhat.xem())
            except OSError:
                f = None
            time.sleep(0.6)

    def phim(self):
        """Phím tắt do người chơi đặt. Chỉ giữ phím lúc game đang ở trước mặt, chuyển sang cửa sổ khác là trả lại ngay."""
        u, w = self.m.u, self.m.w
        m, dang, giu, bao = w.MSG(), {}, None, None

        def nha():
            for i in dang:
                u.UnregisterHotKey(None, i)
            dang.clear()

        def lay():
            hong = []
            for i, (viec, to) in enumerate(sorted((self.dat.get("phim") or {}).items()), 1):
                k = ma_phim(to)
                if not k:
                    continue
                if u.RegisterHotKey(None, i, 0x4000 | k[0], k[1]):
                    dang[i] = viec
                else:
                    hong.append(viec)
            return hong
        while True:
            can = json.dumps(self.dat.get("phim") or {}, sort_keys=True)
            truoc = bool(self.m.truoc())
            if giu != (can if truoc else None) or bao != can:
                nha()
                hong = lay()
                if bao != can:
                    bao = can
                    self.hong = hong
                    noi(su="phim_hong", hong=hong)
                giu = can if truoc else None
                if not truoc:
                    nha()
            while u.PeekMessageW(ctypes.byref(m), None, 0, 0, 1):
                if m.message == 0x0312 and m.wParam in dang:
                    v = dang[m.wParam]
                    if v == "an":
                        self.dat["hien"] = not self.dat.get("hien", True)
                        noi(su="hien", hien=self.dat["hien"])
                    elif v=="cat":
                        import tui_cat
                        tui_cat.doi(self)
                    elif v=="atlas":
                        self.mo_atlas=True
                    elif v == "chup":
                        self.xin_chup = True
                    elif v == "chinh":
                        self.ve.put({"chinh": True})
                    else:
                        if not self.dat.get("hien", True):
                            self.dat["hien"] = True
                            noi(su="hien", hien=True)
                        noi(su="phim", viec=v)
            time.sleep(.06)

    # ---- nhìn túi
    def do_luoi(self, kh):
        """Chưa biết chắc túi nằm đâu: xê dịch khung chụp để tìm chỗ giống lưới túi nhất. Trả độ lệch giữa vùng tốt nhất, hoặc None."""
        d = {}
        for dx in range(-10, 11, 2):
            for dy in range(-10, 11, 2):
                px = self.m.chup(*o_tui(kh, (dx, dy)))
                d[dx, dy] = co_luoi(px) if px else 0
        m = max(d.values())
        if m < .72:
            return None
        v = [k for k, x in d.items() if x >= m - .04]
        return round(sum(x for x, _ in v) / len(v)), round(sum(y for _, y in v) / len(v))

    def can_lai(self, kh, mau):
        """Tìm đúng từng điểm ảnh bằng chính hình các món trong túi. Trả True nếu chắc."""
        goc = self.do_luoi(kh)
        if goc is None:
            return False
        px = self.m.chup(*o_tui(kh, goc))
        o = []
        for r in range(HANG):
            for c in range(COT):
                k = khoi(px, COT * O, c * O, r * O, 13)
                tb = sum(k) / len(k)
                o.append((sum((x - tb) ** 2 for x in k) / len(k), c, r))
        o = [x for x in sorted(o, reverse=True) if x[0] > 600][:14]
        tot = {}
        for dx in range(-5, 6, 2):
            for dy in range(-5, 6, 2):
                lech = goc[0] + dx, goc[1] + dy
                px = self.m.chup(*o_tui(kh, lech))
                for _, c, r in o:
                    k = khoi(px, COT * O, c * O, r * O, 13)
                    s, j = max((giong(k, m[1], m[2]), j) for j, m in enumerate(mau.ds))
                    if s > tot.get((c, r), (0,))[0]:
                        tot[c, r] = s, j, lech
        ung = sorted(((s, j, c, r, l) for (c, r), (s, j, l) in tot.items() if s > .8), reverse=True)[:6]
        if len(ung) < 2:
            return False
        l0 = sorted(u[4][0] for u in ung)[len(ung) // 2], sorted(u[4][1] for u in ung)[len(ung) // 2]
        nhat = (-1, l0)
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                lech = l0[0] + dx, l0[1] + dy
                px = self.m.chup(*o_tui(kh, lech))
                s = sorted(giong(khoi(px, COT * O, c * O, r * O, 26), mau.ds[j][3], mau.ds[j][4]) for _, j, c, r, _ in ung)
                nhat = max(nhat, (s[len(s) // 2], lech))
        if nhat[0] < .88:
            return False
        self.lech[self.tt["co"]] = list(nhat[1])
        mau.nho.clear()
        noi(su="lech", lech=self.lech)
        return True

    def doc_ruong(self, ruong, px):
        k = ruong.tim(px, self.lech_r)
        if not k:
            return
        i, self.lech_r, tut = k
        cu, moi, che = self.rg.get(i) or {}, {}, 0
        doc = ruong.doc(px, i, self.lech_r, tut)
        for o, (n, s) in doc.items():
            if s is None:                                 # bị che thì giữ số lần trước
                if o in cu and cu[o][0] == n:
                    moi[o] = cu[o]
                else:
                    che += 1
            else:
                moi[o] = (n, s)
        if moi == cu and che == self.che_cu.get(i, 0):
            return
        self.rg[i], self.che_cu[i] = moi, che
        do = {}
        for n, s in moi.values():
            if s:
                do[n] = do.get(n, 0) + s
        noi(su="ruong", tab=ruong.tab[i]["ten"], do=do, che=che, ten=sorted({n for _, _, n in ruong.tab[i]["o"] if n} - {doc[o][0] for o in doc if doc[o][1] is None and o not in moi}))
        anh = {}
        for o, (n, s) in moi.items():
            if s:
                x, y, _ = ruong.tab[i]["o"][o]
                X, Y = cho_o(x, y, self.lech_r, tut)
                if 0 <= X <= RW - O and 0 <= Y <= RH - O:
                    anh[n] = b"".join(px[((Y + j) * RW + X) * 3:((Y + j) * RW + X + O) * 3] for j in range(O))
        self.ve.put({"anh": anh})

    def nhin(self):
        mau = Mau()
        ruong = Ruong(mau)
        self.rg, self.che_cu = {}, {}
        rcu = rgiu = None
        rluc = 0.0
        cu, giu, den = None, None, 0
        while True:
            time.sleep(0.45)
            try:
                h = self.m.truoc()
                kh = self.m.khung(h) if h else None
                if not kh or not self.theo.nha or not self.tt["log"] or not self.dat.get("tu_luu", True):
                    self.bao(tui=False)
                    cu = None
                    continue
                self.bao(co="%dx%d" % kh[2:])
                lech = self.lech.get(self.tt["co"])
                px = self.m.chup(*o_tui(kh, lech or (0, 0)))
                if not px:
                    continue
                den = den + 1 if max(px[::97]) < 3 else 0
                self.bao(den=den > 6)
                do = co_luoi(px)
                mo = do >= (.72 if lech else .4)
                self.bao(tui=do >= .72)
                if not mo:
                    cu = None
                    continue
                if px != cu:                              # đợi hai lần chụp giống hệt nhau mới đọc
                    cu = px
                    continue
                if px == giu:                             # túi không đổi thì ngó sang rương bên trái
                    if lech and time.time() - rluc > 1.5:
                        x, y, _, H = kh
                        s = H / 1080
                        r = self.m.chup(round(x + 8 * s), round(y + RT * s), round(648 * s), round(721 * s), RW, RH)
                        if r and r == rcu and r != rgiu:
                            rgiu, rluc = r, time.time()
                            self.doc_ruong(ruong, r)
                        rcu = r
                    continue
                giu = px
                if not lech:
                    if time.time() < self.nghi_do:
                        giu = None
                        continue
                    if self.can_lai(kh, mau):
                        cu = giu = None
                        continue
                    self.lan += 1
                    if self.lan > 4:                      # dò mãi không ra thì thưa bớt cho nhẹ máy
                        self.nghi_do = time.time() + 20
                    if do < .72:
                        continue
                ds, la = doc_tui(px, mau)
                with self.khoa:
                    ra = self.theo.tui(ds, la, time.time())
                    cu_luu = {"moc": self.theo.moc_nha}
                noi(su="tui", ds=[d[2:4] for d in ds], la=la, cu=cu_luu)
                self.bao(la=la)
                if ra and not ra.get("party"):
                    ra["mo"] = True
                    noi(su="map", m=sach(ra), cu=cu_luu)
                    anh = {}
                    for c, r, n, *_ in ds:
                        if n in ra["do"] and n not in anh:
                            anh[n] = b"".join(px[((r * O + j) * COT * O + c * O) * 3:((r * O + j) * COT * O + c * O + O) * 3] for j in range(O))
                    self.ve.put({"anh": anh})
            except OSError:
                time.sleep(2)


GIU_FARM = os.path.join(HERE, "cache", "farm_dang_dem.json")
SACH = ("id", "party", "khu", "cap", "phut", "do", "an", "nghi", "la", "chua", "tu", "kt", "ten", "mo")


def sach(m):
    if m.get("party"):
        m = {**m, "do":dict(m["roi"]), "an":dict(m.get("an") or {}), "nghi":dict(m.get("nghi") or {}), "mo":bool(m.get("da_quet")), "chua":not m.get("da_quet")}
    return {k: m[k] for k in SACH if k in m}


# ---------------------------------------------------------------- vẽ overlay
NEN, VANG, CHU, MO, XANH = "#14100c", "#e8c77c", "#ece4d6", "#a89c88", "#86e0ab"


def so_co(v):
    """Cỡ chữ theo phần trăm. Bản cũ ghi 'nho' hoặc 'vua'."""
    return v if isinstance(v, (int, float)) else {"vua": 130}.get(v, 100)


class Khung:
    """Một khung nổi. Chưa khóa thì nắm kéo được; khóa rồi thì đứng yên và chuột bấm xuyên qua. Góc phải có ổ khóa và dấu X."""
    def __init__(self, lop, ten, cua=None):
        tk = lop.tk
        self.lop, self.may, self.ten, self.r = lop, lop.may, ten, cua or tk.Toplevel(lop.r)
        self.d, self.gon, self.luc, self.dong = {"dau": "", "phu": "", "ds": [], "dong": [], "chan": ""}, False, time.time(), None
        self.hien, self.vt, self.keo, self.cu, self.giu, self.mo, self.xuyen = False, None, None, None, [], 0, None
        self.n = tk.Toplevel(lop.r)                            # hai nút nằm ở cửa sổ riêng nên khung khóa rồi vẫn bấm được
        for c, nen in ((self.r, "#5d4a2b"), (self.n, NEN)):
            c.withdraw()
            c.overrideredirect(True)
            c.attributes("-topmost", True)
            c.attributes("-alpha", .85)                        # đổi giữa mờ và không mờ là Tk thay cửa sổ khác, mất hết kiểu đặt ở kieu_cua nên hiện "tk" dưới taskbar
            c.configure(bg=nen)
            c.update_idletasks()
        self.f = tk.Frame(self.r, bg=NEN, padx=12, pady=8)
        self.f.pack(padx=1, pady=1)
        self.hwnd = self.kieu_cua(self.r)
        self.kieu_cua(self.n)
        for t, ham in (("<Button-1>", self.bam), ("<B1-Motion>", self.di), ("<ButtonRelease-1>", self.tha)):
            self.r.bind(t, ham)                                # gắn ở cửa sổ gốc là nhận được từ mọi chữ bên trong
        self.nk, self.nx = [tk.Label(self.n, bg=NEN, bd=0, cursor="hand2") for _ in range(2)]
        self.nx.configure(text="\ue711", fg=MO)
        for b, ham in ((self.nk, self.doi_khoa), (self.nx, self.tat)):
            b.pack(side="left")
            b.bind("<ButtonRelease-1>", lambda e, h=ham: h())
            b.bind("<Enter>", lambda e, b=b: b.configure(bg="#46371f"))
            b.bind("<Leave>", lambda e, b=b: b.configure(bg=NEN))

    def kieu_cua(self, c):
        u = self.may.m.u
        h = u.GetParent(c.winfo_id()) or c.winfo_id()
        u.SetWindowLongW(h, -20, u.GetWindowLongW(h, -20) | 0x80000 | 0x08000000 | 0x80)      # nhận chuột nhưng không giành cửa sổ với game
        return h

    def do_dam(self):
        return self.may.dat.get("mo") or 85

    @property
    def khoa(self):
        return self.ten in (self.may.dat.get("khoa") or [])

    def doi_khoa(self):
        k = [v for v in self.may.dat.get("khoa") or [] if v != self.ten]
        b = not self.khoa
        self.may.dat["khoa"] = k + [self.ten] if b else k
        if b and not (self.may.dat.get("cho") == "tu" if self.ten == "chinh" else self.ten in (self.may.dat.get("vt") or {})):
            self.nho()                                         # chưa kéo lần nào mà khóa: ghi luôn chỗ đang đứng
        noi(su="khoa", k=self.ten, khoa=b)
        self.keo = None

    def tat(self):
        """Dấu X: trang mở bằng phím thì đóng trang, khung nhắc thì ẩn tới khi có nội dung mới."""
        self.keo = None
        if self.ten == "chinh" or self.ten == "pm" and not self.d.get("ghim"):
            self.dong = self.d["dau"]
        elif self.ten == "pm":
            self.may.dat["pm_hien"] = False
            noi(su="phim", viec="pm")
        else:
            self.may.dat["trang"] = [v for v in self.may.dat.get("trang") or [] if v != self.ten]
            noi(su="phim", viec=self.ten)
        self.an()

    def bam(self, e):
        if not self.khoa:
            self.keo = [e.x_root - self.r.winfo_x(), e.y_root - self.r.winfo_y(), e.x_root, e.y_root, False]

    def di(self, e):
        k = self.keo
        if k and not self.khoa:
            k[4] = k[4] or abs(e.x_root - k[2]) + abs(e.y_root - k[3]) > 4      # bấm nhẹ một cái thì không tính là kéo
            if k[4]:
                self.vt = e.x_root - k[0], e.y_root - k[1]     # nhớ số của mình, hỏi lại cửa sổ lúc này có thể còn là chỗ cũ
                self.r.geometry("+%d+%d" % self.vt)
                self.dat_nut(*self.vt)

    def tha(self, e):
        k, self.keo = self.keo, None
        if k and k[4]:
            self.nho()

    def nho(self):
        x, y, W, H = self.lop.kh or (0, 0, self.r.winfo_screenwidth(), self.r.winfo_screenheight())
        w = self.r.winfo_width()
        vt = self.vt or (self.r.winfo_x(), self.r.winfo_y())
        trai, tren = vt[0] - x, vt[1] - y
        phai = trai + w / 2 > W / 2                             # gần mép nào thì bám mép đó, khung to nhỏ vẫn đúng chỗ
        xy = [1 if phai else 0, round(min(.95, max(0, ((W - trai - w) if phai else trai) / W)), 4), round(min(.95, max(0, tren / H)), 4)]
        if self.ten == "chinh":
            self.may.dat.update(cho="tu", xy=xy)
        else:
            self.may.dat["vt"] = {**(self.may.dat.get("vt") or {}), self.ten: xy}
        noi(su="cho_moi", k=self.ten, xy=xy)

    def nhan(self, x):
        if x != self.d:
            if self.dong is not None and x["dau"] != self.dong:
                self.dong = None                               # sang nội dung khác: khung đã bấm X hiện lại
            self.d, self.luc, self.gon, self.cu = x, time.time(), False, None

    def ve(self):
        """Vẽ lại khung. Cỡ chữ theo chiều cao màn hình game; để yên một lúc thì chỉ còn dòng chính."""
        tk, trang, d = self.lop.tk, self.ten not in ("chinh", "pm"), self.d
        k = max(.8, self.lop.cao / 1080) * so_co(self.may.dat.get("co")) / 100
        px = lambda v: max(9, round(v * k))
        rong = round((330 if trang else 280 if self.ten == "pm" else 270) * k)
        for w in self.f.winfo_children():
            w.destroy()
        self.f.configure(padx=px(9) - 1, pady=px(6) - 3)

        def L(cha, t, m, c=12, dam=False, gay=True):
            return tk.Label(cha, text=t, bg=NEN, fg=m, bd=0, pady=0, font=("Segoe UI", -px(c), "bold" if dam else "normal"), justify="left", **({"wraplength": rong} if gay else {}))
        self.giu = []
        for b in (self.nk, self.nx):
            b.configure(font=("Segoe MDL2 Assets", -px(12)), padx=px(4) - 4, pady=px(3) - 5)
        self.n.update_idletasks()
        f, hg = self.f, tk.Frame(self.f, bg=NEN)
        hg.pack(fill="x")
        tk.Frame(hg, bg=NEN, width=self.n.winfo_reqwidth() + 4, height=self.n.winfo_reqheight()).pack(side="right")      # chừa chỗ cho hai nút
        L(hg, d["dau"] if d["dau"] not in ("", "Tool đang theo") else "Khung nhắc", VANG, 13, True).pack(side="left")
        if d["phu"] and not self.gon and len(d["dau"]) + len(d["phu"]) < 40:
            L(hg, d["phu"], MO, 11).pack(side="left", padx=(px(8), 0))
        MAU = {"do": "#ff8f70", "cam": "#ffc46b", "vang": "#ffe39a", "mo": MO, "ok": XANH, "nay": VANG, "qua": "#7d7262", "chu": CHU}
        dong = ([d["nhac"]] if d.get("nhac") else []) + (d.get("dong") or [])
        for m, a, b in [x for x in dong if x[0] in ("do", "vang")][:2] if self.gon else dong[:12] if trang else dong[:4]:
            o = tk.Frame(f, bg=NEN)
            o.pack(fill="x", pady=(px(3) - 7 if px(3) > 9 else 2, 0))
            tk.Frame(o, bg=MAU.get(m, CHU), width=3).pack(side="left", fill="y", padx=(0, 6))
            t = tk.Frame(o, bg=NEN)
            t.pack(side="left", fill="x")
            L(t, a, MAU.get(m, CHU), 12, True).pack(anchor="w")
            if b and not self.gon:
                L(t, b, CHU if m in ("do", "nay") else MO, 11).pack(anchor="w")
        if d.get("ghim"):
            self.ve_pm(f, d, px, L)
        for n, s, g in [] if self.gon else d["ds"][:6]:
            o = tk.Frame(f, bg=NEN)
            o.pack(fill="x")
            if n in self.lop.anh:
                p = tk.PhotoImage(master=self.r, data=b"P6 %d %d 255 " % (O, O) + self.lop.anh[n]).subsample(3 if k < 1.25 else 2)
                self.giu.append(p)
                tk.Label(o, image=p, bg=NEN, bd=0).pack(side="left", padx=(0, 5))
            L(o, "%s x%d" % (n, s), CHU, 12, gay=False).pack(side="left")
            L(o, g, XANH if g else MO, 12, gay=False).pack(side="right", padx=(px(12), 0))
        if "nut" in d and not self.gon:
            b = L(f, "■  Dừng farm" if d["nut"] else "▶  Bắt đầu farm", "#0d1a17" if not d["nut"] else CHU, 12, True)
            b.configure(bg="#7fd8c4" if not d["nut"] else "#46371f", padx=px(10), pady=px(4), cursor="hand2")
            b.pack(anchor="w", pady=(px(6), 0))
            b.bind("<ButtonRelease-1>", lambda e: None if self.keo and self.keo[4] else noi(su="phim", viec="farm"))
        if d["chan"] and not self.gon:
            L(f, d["chan"], MO, 11).pack(anchor="w", pady=(2, 0))

    def phut(self):
        """Số phút đang ở trong map, tự tính tại đây để bảng chạy theo giờ thật."""
        x = self.d.get("dang")
        return int(x[2] + max(0, time.time() - x[1]) / 60) if x else None

    def ve_pm(self, f, d, px, L):
        """Phần riêng của bảng Profit map: đang ở đâu, tổng phiên, các map gần đây."""
        tk = self.lop.tk

        def ke():
            tk.Frame(f, bg="#3a2f20", height=1).pack(fill="x", pady=px(9) - 5)
        if d.get("dang"):
            o = tk.Frame(f, bg=NEN)
            o.pack(fill="x")
            L(o, "Đang ở " + d["dang"][0], CHU, 12, True, gay=False).pack(side="left")
            L(o, "%d phút" % self.phut(), MO, 12, gay=False).pack(side="right", padx=(px(12), 0))
        if d.get("so"):
            o = tk.Frame(f, bg=NEN)
            o.pack(fill="x", pady=(px(9) - 5, 0))
            cot = 3 if len(d["so"]) == 3 else 2
            for i in range(cot):
                o.columnconfigure(i, weight=1, uniform="so", minsize=px(88))
            for i, (t, v) in enumerate(d["so"]):
                c = tk.Frame(o, bg=NEN)
                c.grid(row=i // cot, column=i % cot, sticky="w", pady=(0, 2))
                L(c, t, MO, 11, gay=False).pack(anchor="w")
                L(c, v, mau_tien(v) if t.startswith("Lãi") else VANG, 15, True, gay=False).pack(anchor="w")
        if d.get("map"):
            ke()
            for ten, phut, tien in d["map"]:
                o = tk.Frame(f, bg=NEN)
                o.pack(fill="x")
                L(o, ten if len(ten) < 23 else ten[:21] + "\u2026", CHU, 12, gay=False).pack(side="left")
                co = tien[:1].isdigit() and tien != "0" or tien[:1] == "\u2212"
                L(o, tien, mau_tien(tien), 12, co, gay=False).pack(side="right", padx=(px(10), 0))
                L(o, phut, MO, 11, gay=False).pack(side="right", padx=(px(10), 0))
        if d["ds"]:
            ke()
            L(f, d.get("ten_ds", ""), MO, 11).pack(anchor="w")

    def dat_nut(self, x, y):
        self.n.geometry("+%d+%d" % (x + self.r.winfo_reqwidth() - self.n.winfo_reqwidth() - 3, y + 3))

    def an(self):
        if self.hien:
            self.hien = False
            self.r.withdraw()
            self.n.withdraw()

    def nhip(self, kh, co):
        """Vẽ lại nếu có gì đổi, đặt đúng chỗ, hiện hoặc ẩn."""
        dat, khoa = self.may.dat, self.khoa
        mo = min(99.9, max(30, self.do_dam())) / 100      # không để tròn 1, lý do ở __init__
        if mo != self.mo:
            self.mo = mo
            self.r.attributes("-alpha", mo)
            self.n.attributes("-alpha", mo)
        if khoa != self.xuyen:
            self.xuyen, u = khoa, self.may.m.u
            c = u.GetWindowLongW(self.hwnd, -20)
            u.SetWindowLongW(self.hwnd, -20, c | 0x20 if khoa else c & ~0x20)
            self.nk.configure(text="\ue72e" if khoa else "\ue785", fg=VANG if khoa else MO)
        cu = self.lop.cao, dat.get("co"), self.gon, self.lop.lan_anh, self.phut()
        if cu != self.cu and not self.keo:                     # đang kéo thì đợi thả tay rồi vẽ
            self.cu = cu
            self.ve()
        if not co:
            return self.an()
        if not self.keo:
            self.r.update_idletasks()
            vt = self.lop.cho_dat(self, kh, self.r.winfo_reqwidth(), self.r.winfo_reqheight())
            if vt != self.vt:
                self.vt = vt
                self.r.geometry("+%d+%d" % vt)
            self.dat_nut(*vt)
        if not self.hien:
            self.hien = True
            for c in (self.r, self.n):
                c.deiconify()
                c.attributes("-topmost", True)
            self.n.lift()


class BangCot(Khung):
    """Bảng Rune trên map, như bảng Monolith order của RunecraftHelper: mỗi dòng một cột Expedition chưa nổ.
    Dữ liệu do quet_vung để ở may.ds_rune. Kéo và khóa như các khung khác; dấu X là tắt hẳn bảng. Màu, mức giá, cỡ chữ ở rune_ds_cfg."""
    mac = [1, .005, .32]                                       # chưa kéo lần nào: mép phải, dưới minimap

    def __init__(self, lop):
        from tui_rune import cau_hinh_ds
        self.ch, self.goc, self.cfg = cau_hinh_ds, 0, cau_hinh_ds(None)
        super().__init__(lop, "rune_ds")
        for b in (self.nk, self.nx):
            b.bind("<Leave>", lambda e, b=b: b.configure(bg=self.cfg["nen"]))

    def do_dam(self):
        return self.cfg["mo"]

    def tat(self):
        self.keo = None
        self.may.dat["rune_ds"] = False
        noi(su="dat", d={"rune_ds": False})
        self.an()

    def nhip(self, kh, co):
        x = getattr(self.may, "ds_rune", None)
        co = bool(co and x and time.monotonic() - x[0] < 2 and x[1][0])      # một lần đọc hỏng thì giữ nguyên, khỏi chớp tắt
        if co:
            goc = self.may.dat.get("rune_ds_cfg")
            if goc != self.goc:
                self.goc, self.cfg = goc, self.ch(goc)
            self.nhan({"dau": "Rune trên map", "bang": x[1], "cfg": self.cfg})
        elif not self.hien:
            return
        super().nhip(kh, co)

    def ve(self):
        tk, g = self.lop.tk, self.cfg
        NEN, CHU, MO, VANG = g["nen"], g["chu"], g["phu"], g["dau"]
        k = max(.8, self.lop.cao / 1080) * g["co"] / 100
        px = lambda v: max(9, round(v * k))
        for w in self.f.winfo_children():
            w.destroy()
        self.f.configure(padx=px(9) - 1, pady=px(6) - 3, bg=NEN)
        self.n.configure(bg=NEN)

        def L(cha, t, m, c=12, dam=False):
            return tk.Label(cha, text=t, bg=NEN, fg=m, bd=0, padx=0, pady=0, font=("Segoe UI", -px(c), "bold" if dam else "normal"))
        for b in (self.nk, self.nx):
            b.configure(font=("Segoe MDL2 Assets", -px(12)), padx=px(4) - 4, pady=px(3) - 5, bg=NEN)
        self.n.update_idletasks()
        ds, chan, nhac = self.d.get("bang") or ((), "", "")
        tong = len(ds)
        if g["loc"]:                                           # 1: cột có thưởng đủ mức người chơi gõ; 2: thêm cột có rune đẹp
            ds = tuple(x for x in ds if x[7] >= g["tu"] or g["loc"] == 2 and any(d >= g["dep"] for _, d in x[3]))
        hg = tk.Frame(self.f, bg=NEN)
        hg.pack(fill="x")
        tk.Frame(hg, bg=NEN, width=self.n.winfo_reqwidth() + 4, height=self.n.winfo_reqheight()).pack(side="right")
        L(hg, "Rune trên map", VANG, 13, True).pack(side="left")
        L(hg, "%d/%d cột  •  %stừ %g div" % (len(ds), tong, "rune đẹp hoặc " if g["loc"] == 2 else "", g["tu"]) if g["loc"] else "%d cột" % tong, MO, 11).pack(side="left", padx=(8, 0))
        o = tk.Frame(self.f, bg=NEN)
        o.pack(fill="x")
        cot = [0, 1, 2] + ([3] if any(x[5] and x[7] >= g["tu"] for x in ds[:g["dai"]]) else [])
        for i, t in enumerate(("Quả", "Wave", "Rune lan được", "Thưởng")):
            if ds and i in cot:
                L(o, t, MO, 11).grid(row=0, column=i, sticky="w", padx=(0, px(12)))
        for n, (so, tt, wave, rune, chon, mon, gia, div) in enumerate(ds[:g["dai"]], 1):
            mo = tt in ("✓", "không nối")
            L(o, (str(so) if so else "–") + (" ✓" if tt == "✓" else ""), XANH if tt == "✓" else VANG if so else MO, 12, True).grid(row=n, column=0, sticky="w", padx=(0, px(12)))
            L(o, str(wave), MO if mo else CHU).grid(row=n, column=1, sticky="w", padx=(0, px(12)))
            f = tk.Frame(o, bg=NEN)
            f.grid(row=n, column=2, sticky="w", padx=(0, px(12)))
            hay = [x for x in rune if x[0] == chon] + [x for x in rune if x[0] != chon]      # rune tool định lan đứng đầu, chữ đậm
            for i, (r, d) in enumerate(hay[:3]):
                if i:
                    L(f, " | ", "#5b5145").pack(side="left")
                L(f, "%s %d" % (r, d) if g["diem"] else r, g["r75"] if d >= 75 else g["r50"] if d >= 50 else g["r1"] if d > 0 else MO, 12, r == chon).pack(side="left")
            if not rune:
                L(f, "không có rune", MO).pack(side="left")
            if tt and tt != "✓":
                L(f, "  " + tt, "#ff8f70" if tt == "trượt" else XANH if tt == "mới thấy" else MO, 11).pack(side="left")
            if mon and div >= g["tu"]:
                f = tk.Frame(o, bg=NEN)
                f.grid(row=n, column=3, sticky="ew", padx=(0, px(4)))
                L(f, gia, g["noi_mau"] if div >= g["noi"] else g["gia"], 12, div >= g["noi"]).pack(side="left")
                L(f, "  " + (mon if len(mon) < 27 else mon[:25] + "…"), MO, 11).pack(side="left")
        if not ds:
            L(self.f, "Chưa có cột nào đạt mức đã đặt", MO).pack(anchor="w")
        if len(ds) > g["dai"]:
            L(self.f, "và %d cột nữa" % (len(ds) - g["dai"]), MO, 11).pack(anchor="w")
        if chan:
            L(self.f, chan, MO, 11).pack(anchor="w", pady=(2, 0))
        if nhac:
            L(self.f, nhac, XANH, 12, True).pack(anchor="w")


class Lop:
    """Giữ các khung nổi trên game: khung nhắc tự hiện và mỗi trang một khung. Chỉ hiện khi game đang ở trước mặt."""
    def __init__(self, may):
        import tkinter as tk
        self.tk, self.may, self.anh, self.lan_anh = tk, may, {}, 0
        u = may.m.u
        u.GetParent.restype, u.GetParent.argtypes = ctypes.c_void_p, [ctypes.c_void_p]
        u.GetWindowLongW.argtypes, u.SetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int], [ctypes.c_void_p, ctypes.c_int, ctypes.c_long]
        self.r, self.kh, self.thu, self.cao = tk.Tk(), None, 0, 1080
        self.chinh = Khung(self, "chinh", self.r)
        self.chinh.d["dau"] = "Tool đang theo"
        self.pm = Khung(self, "pm")
        self.k = {"chinh": self.chinh, "pm": self.pm}
        self.b = BanhRang(self)
        from tui_cat import NutCat
        self.nut_cat = NutCat(self)
        self.radar = Radar(self)
        from tui_rune import BangRune, NutNoi, VongDat
        self.rune = BangRune(self, noi)
        self.vong = VongDat(self)
        self.nut_noi = NutNoi(self)
        self.bang_cot = BangCot(self)
        from tui_atlas import Atlas
        self.atlas = Atlas(self, noi)
        from tui_wisp import Wisp
        self.wisp = Wisp(self)
        from tui_nhat import NhatDo
        self.nhat = NhatDo(self, noi)
        from tui_gia import LootValue
        self.gia = LootValue(self, noi)
        from tui_link import FlameLink
        self.link = FlameLink(self, noi)
        from tui_macro import Macro
        self.macro = Macro(may)
        from tui_chup import Chup
        self.chup = Chup(self)
        self.r.after(200, self.nhip)

    @property
    def vt(self):
        return self.chinh.vt

    @property
    def hien(self):
        return self.chinh.hien

    def bat(self, p):
        return (self.may.dat.get("plugin") or {}).get(p, True)

    def cho_dat(self, k, kh, w, h):
        """Chỗ của một khung. Chưa kéo bao giờ thì khung nhắc ở mép đã chọn, các trang xếp thành cột ngay cạnh nó."""
        x, y, W, H = kh
        dat = self.may.dat
        cho, xy = dat.get("cho", "trai"), (dat.get("xy") or [0, .003, .3]) if k.ten == "chinh" else (dat.get("vt") or {}).get(k.ten) or getattr(k, "mac", None)
        ne = self.may.tt["tui"] and not k.khoa and dat.get("ne", True)      # mở túi, mở rương thì hai bên bị che, chỗ trống ở giữa
        if k.ten == "pm" and (ne or not xy):
            v, c = "", self.chinh
            if ne:
                vt = (x + (W - w) // 2, y + round(H * .02) + (c.r.winfo_reqheight() + 8 if c.hien and not c.khoa else 0))
            else:
                phai = cho == "phai" or cho == "tu" and (dat.get("xy") or [0])[0]
                vt = (x + W - w - 6 if phai else x + 6, y + round(H * .3 + 230 * max(.8, self.cao / 1080) * so_co(dat.get("co")) / 100))
        elif k.ten == "chinh":
            v = "giua" if ne else cho
            vt = (x + (W - w) // 2 if v == "giua" else x + 6 if v == "trai" else x + W - w - 6, y + round(H * (.02 if v == "giua" else .3)))
        else:
            v = "tu" if xy else ""
            if not xy and k.vt and k.hien:
                vt = k.vt                                      # đã xếp chỗ rồi thì giữ, không nhảy theo khung khác
            elif not xy:
                phai = cho == "phai" or cho == "tu" and (dat.get("xy") or [0])[0]
                buoc = round(310 * max(.8, self.cao / 1080) * so_co(dat.get("co")) / 100)
                cot, tren = buoc, y + round(H * .3)
                for o in self.k.values():
                    if o is not k and o.ten not in ("chinh", "pm") and o.hien and o.vt and o.ten not in (dat.get("vt") or {}):
                        tren = max(tren, o.vt[1] + o.r.winfo_reqheight() + 8)
                if tren + h > y + H:
                    cot, tren = buoc + w + 8, y + round(H * .3)
                vt = (x + W - 6 - cot - w if phai else x + 6 + cot, tren)
        if v == "tu":
            phai, rx, ry = xy
            vt = (x + (W - w - round(rx * W) if phai else round(rx * W)), y + round(ry * H))
        return max(x, min(vt[0], x + W - w)), max(y, min(vt[1], y + H - h))

    def nhip(self):
        try:
            self.mot_nhip()
        finally:
            self.r.after(200, self.nhip)

    def mot_nhip(self):
        c = self.chinh
        try:
            while True:
                x = self.may.ve.get_nowait()
                if "anh" in x:
                    self.anh.update(x["anh"])
                    self.lan_anh += 1
                    if len(self.anh) > 160:
                        self.anh = dict(list(self.anh.items())[-90:])
                elif "chinh" in x:
                    noi(su="chinh", chinh=x["chinh"])
                elif "bao" in x:
                    noi(su="bao_bang", loi=x["bao"])
                elif "thu" in x:
                    self.thu, c.gon, c.luc, c.dong = time.time() + 6, False, time.time(), None
                elif "pm" in x:
                    self.pm.nhan(x["pm"])
                elif "cac" in x:
                    for d in x["cac"]:
                        if d["trang"] not in self.k:
                            self.k[d["trang"]] = Khung(self, d["trang"])
                        self.k[d["trang"]].nhan(d)
                else:
                    c.nhan(x)
        except queue.Empty:
            pass
        dat = self.may.dat
        giay = dat.get("giay", 14)
        if not c.gon and giay and time.time() - c.luc > (giay + 11 if c.d["ds"] else giay):
            c.gon = True
        p = self.pm
        if not p.gon and giay and not p.d.get("ghim") and time.time() - p.luc > (giay + 11 if p.d["ds"] else giay):
            p.gon = True
        lv, pm = self.bat("lv"), self.bat("pm")
        try:
            h = self.may.m.truoc()
            kh = self.may.m.khung(h) if h else None
        except OSError:
            kh = None
        ep = time.time() < self.thu
        if not kh and ep:                                      # đang chỉnh từ trang web: vẫn hiện, tính theo cửa sổ game nếu có
            g = self.may.m.game()
            kh = g and self.may.m.khung(g) or (0, 0, self.r.winfo_screenwidth(), self.r.winfo_screenheight())
        self.kh = kh or self.kh
        if kh:
            self.cao = kh[3]
        hien = bool(kh) and dat.get("hien", True)
        co = hien and not (dat.get("an_map") and not self.may.tt["nha"] and not c.d.get("dong")) and c.d["dau"] not in ("", "Tool đang theo")
        if c.gon and "dong" in c.d and not any(x[0] in ("do", "vang") for x in c.d["dong"]):
            co = False                                         # khu này không còn gì để lấy thì ẩn hẳn
        c.nhip(kh, lv and bool(kh) and (co or ep) and c.dong is None)
        co = hien and not (dat.get("an_map") and not self.may.tt["nha"]) or bool(kh) and ep
        p.nhip(kh, pm and co and p.d["dau"] not in ("", "Tool đang theo") and p.dong is None and (dat.get("pm_hien", True) or not p.d.get("ghim")))
        tui = self.may.tt["tui"] and dat.get("ne", True)
        for ten, k in self.k.items():
            if k not in (c, p):                                # mở túi thì các trang tạm ẩn cho khỏi che, trừ khung đã khóa
                k.nhip(kh, lv and (hien or bool(kh) and ep) and ten in (dat.get("trang") or []) and bool(k.d["dau"]) and (k.khoa or not tui))
        self.bang_cot.nhip(kh, self.bat("rune") and hien and dat.get("rune_ds", True) and (self.bang_cot.khoa or not tui))
        self.b.nhip(kh)


def mau_tien(t):
    return "#ff8f70" if t[:1] == "\u2212" else XANH if t[:1].isdigit() and t != "0" else MO


VIEC = (("boss", "Mẹo đánh boss"), ("duong", "Thứ tự đi map"), ("khu", "Việc trong khu"), ("thuong", "Thưởng còn thiếu"), ("exp", "Farm exp ở đâu"))
PHIM_CUA = {"cat": (("cat","Cất đồ / Dừng"),), "atlas": (("atlas", "Tìm map & chỉ đường"),), "lv": VIEC, "pm": (("farm", "Bắt đầu, dừng farm"), ("pm", "Bật, tắt bảng")), "cd": (("an", "Ẩn, hiện overlay"), ("chinh", "Mở bảng này"), ("chup", "Chụp màn hình game"))}
PHIM_CUA["chup"] = PHIM_CUA["cd"][-1:]
TEN_PHIM = PHIM_CUA["lv"] + PHIM_CUA["pm"] + PHIM_CUA["cd"] + PHIM_CUA["atlas"] + PHIM_CUA["cat"]
CO_LV = (("nhac_act", "Nhắc thưởng ở khu mới", True), ("nhac_exp", "Báo khi bị trừ exp", True))
CO_PM = (("pm_bao", "Báo nhanh mỗi map", True), ("pm_do", "Hiện đồ rơi của map mới nhất", True), ("tu_luu", "Tự ghi rương vào Tài sản", True))
NHOM = {"hd": ("Hướng dẫn", ()), "macro": ("Macro click", ()), "cat": ("Cất đồ Stash", ()), "guong":("Grand Mirror",()), "nk_at":("Nhật ký Atlas",()), "atlas": ("Atlas", ()), "rune": ("Runecraft Helper", ()), "radar": ("Radar", ()), "wisp": ("Ritual Wisp Alert", ()), "nhat": ("Pickup Helper", ()), "gia": ("Loot Value", ()), "link": ("Flame Link", ()), "lv": ("Leveling", (("xem", "Xem nhanh"), ("thuong", "Thưởng"), ("lua", "Cài đặt"))), "pm": ("Profit map", (("chay", "Farm"), ("map", "Các map"), ("cost", "Cost")) + (("farm", "Cách farm"),) * COST_FARM + (("cpm", "Cài đặt"),)),
        "cd": ("Cài đặt chung", (("plug", "Plugin"), ("hinh", "Giao diện"), ("phim", "Phím tắt"), ("chup", "Chụp ảnh"), ("gioi", "Giới thiệu")))}
PLUGIN = (("macro","Macro click","Giữ Ctrl + chuột trái để click liên tục"), ("cat","Cất đồ Stash","Ctrl + click từng ô túi"), ("guong","Grand Mirror","Đang phát triển – Đừng dùng"), ("nk_at","Nhật ký Atlas","Ghi thay đổi trên máy"), ("atlas","Atlas","Bản đồ Endgame"), ("rune", "Runecraft Helper", "Expedition"), ("lv", "Leveling", "Thưởng, đường đi, boss, exp"), ("pm", "Profit map", "Tiền đồ từng map, mỗi giờ"),
          ("wisp", "Ritual Wisp Alert", "Vòng tầm của wisp"), ("nhat", "Pickup Helper", "Tự nhặt đồ dưới đất, lọc theo giá"), ("gia", "Loot Value", "Giá cạnh đồ dưới đất, trong Stash, Ritual"), ("link", "Flame Link", "Báo khi chưa có link, ngắm vào squire"),
          ("af", "Auto Flask", "Bình máu và mana"), ("radar", "Radar", "Quái, người chơi, rương và cổng"))
CO_GUONG = os.path.isfile(os.path.join(HERE, "tui_guong.py"))      # thiếu tệp này thì không hiện Grand Mirror và Nhật ký Atlas
PLUGIN = tuple(x for x in PLUGIN if CO_GUONG or x[0] not in ("guong","nk_at"))
CO = (("an_map", "Ẩn khi đang trong map", False), ("ne", "Né khi mở túi đồ", True), ("nut", "Hiện nút bánh răng (kéo để dời chỗ)", True))


TABLET = ("Breach", "Delirium", "Ritual", "Expedition", "Abyss", "Irradiated", "Overseer", "Temple", "Khác")


class BanhRang:
    def __init__(self, lop):
        import tkinter as tk
        self.tk, self.lop, self.may = tk, lop, lop.may
        self.nut_vt, self.keo = None, None
        self.n = self.cua_so(.6)
        self.banh = tk.Label(self.n, text="\u2699", bg=NEN, fg=VANG, bd=0, padx=4, pady=0, cursor="hand2")
        self.banh.pack()
        self.banh.bind("<Button-1>", self.bam)
        self.banh.bind("<B1-Motion>", self.di)
        self.banh.bind("<ButtonRelease-1>", self.tha)

    def bam(self, e):
        self.keo = [e.x_root - self.n.winfo_x(), e.y_root - self.n.winfo_y(), e.x_root, e.y_root, None]

    def di(self, e):
        k = self.keo
        if k and (k[4] or abs(e.x_root - k[2]) + abs(e.y_root - k[3]) > 4):      # bấm nhẹ một cái thì không tính là kéo
            k[4] = e.x_root - k[0], e.y_root - k[1]
            self.n.geometry("+%d+%d" % k[4])

    def tha(self, e):
        k, self.keo = self.keo, None
        if k and not k[4]:
            self.may.ve.put({"chinh": True})
        elif k:
            x, y, W, H = self.lop.kh or (0, 0, self.n.winfo_screenwidth(), self.n.winfo_screenheight())
            xy = [0] + [round(min(1, max(0, v)), 4) for v in ((k[4][0] - x) / W, (k[4][1] - y) / H)]
            self.may.dat["vt"] = {**(self.may.dat.get("vt") or {}), "banh": xy}
            self.nut_vt = None
            noi(su="cho_moi", k="banh", xy=xy)

    def cua_so(self, mo):
        c, u = self.tk.Toplevel(self.lop.r), self.may.m.u
        c.withdraw()
        c.overrideredirect(True)
        c.attributes("-topmost", True)
        c.attributes("-alpha", mo)
        c.configure(bg=NEN)
        c.update_idletasks()
        h = u.GetParent(c.winfo_id()) or c.winfo_id()
        u.SetWindowLongW(h, -20, u.GetWindowLongW(h, -20) | 0x80000 | 0x08000000 | 0x80)      # nhận chuột nhưng không giành cửa sổ với game
        return c

    def nhip(self, kh):
        d = self.may.dat
        if self.keo:
            return
        if kh and d.get("nut", True) and d.get("hien", True):
            x, y, W, H = kh
            co = max(13, round(16 * H / 1080))
            _, a, b = (d.get("vt") or {}).get("banh") or (0, .7, 0)      # mép trên, giữa thanh máu boss và bản đồ nhỏ; mép trái là khung party
            vt = (max(x, min(x + round(a * W), x + W - self.n.winfo_reqwidth())), max(y, min(y + round(b * H), y + H - self.n.winfo_reqheight())), co)
            if vt != self.nut_vt:
                self.nut_vt = vt
                self.banh.configure(font=("Segoe UI Symbol", -co))
                self.n.geometry("+%d+%d" % vt[:2])
            if self.n.state() == "withdrawn":
                self.n.deiconify()
                self.n.attributes("-topmost", True)
        elif self.n.state() != "withdrawn":
            self.n.withdraw()


NEN_BANG = "#12161a"


class GhiKhoa(dict):
    """Cài đặt và dữ liệu cho trang cài đặt, tự ghi trang đang vẽ đã đọc những khóa nào (doc). Duyệt cả bảng thì tính là đọc hết."""
    def __init__(self, *a):
        super().__init__(*a)
        self.doc = set()

    def get(self, k, v=None):
        self.doc.add(k)
        return super().get(k, v)

    def __getitem__(self, k):
        self.doc.add(k)
        return super().__getitem__(k)

    def __contains__(self, k):
        self.doc.add(k)
        return super().__contains__(k)

    def __iter__(self):
        self.doc.update(super().keys())
        return super().__iter__()

    def keys(self):
        self.doc.update(super().keys())
        return super().keys()

    def items(self):
        self.doc.update(super().keys())
        return super().items()

    def values(self):
        self.doc.update(super().keys())
        return super().values()


class Bang:
    """Nội dung các trang cài đặt trong cửa sổ Overlay PoE."""
    def __init__(self, cha, gui):
        import tkinter as tk
        self.tk, self.f, self.gui = tk, cha, gui
        self.nhom, self.muc = "cd", "plug"
        self.loi, self.chon = "", None
        self.trang, self.xoa = 0, None
        self.cg, self.cg_gui, self.go, self.dv = None, None, "", "div"
        self.cs, self.o = None, ""
        self.truoc = None                                    # lần farm trước đang mở xem
        self.so = GoSo(cha, self.ve)
        self.d, self.hong = GhiKhoa(), []
        self.da_ve, self.lan_ve = None, 0                    # da_ve: những gì trang đang hiện dựa vào
        cha.columnconfigure(0, weight=1)

    def nhan(self, d):
        """Dữ liệu mới từ tool. Chỉ vẽ lại khi thứ trang này đang dùng đã đổi, không thì để yên cho khỏi nháy."""
        self.nap(d)
        if self.da_ve is None or self.da_ve != self.dang_dung(self.da_ve[0]):
            self.ve()

    def nap(self, d):
        """Giữ nguyên bảng self.d, chỉ thay ruột: nút đang hiện còn giữ bảng này và phải thấy số mới."""
        self.d.clear()
        self.d.update(d)
        if d.get("pm"):
            self.d["pm"] = GhiKhoa(d["pm"])                  # số liệu farm đổi liên tục, trang nào dùng mục nào thì chỉ xét mục đó
        self.hong = d.get("hong") or []

    def dang_dung(self, khoa):
        af, pm = getattr(self, "flask", None), dict.get(self.d, "pm") or {}
        return khoa, {k: {m: dict.get(pm, m) for m in khoa[k]} if k == "pm" else dict.get(self.d, k) for k in khoa}, list(self.hong), self.loi, af and af.bat

    def dat(self, **k):
        self.loi = ""
        if "phim" not in k:
            if "plugin" in k:
                self.d["plugin"] = {**self.d.get("plugin", {}), **k["plugin"]}
            else:
                self.d.update(k)
        self.gui(su="dat", d=k)

    def chay(self, f):
        def lam():
            self.so.chot_het()
            n = self.lan_ve
            try:
                f()
            finally:
                if self.lan_ve == n:                         # việc vừa làm chưa tự vẽ lại
                    self.ve()
        self.f.after_idle(lam)

    def ve(self):
        self.lan_ve += 1
        self.d.doc = set()
        pm = dict.get(self.d, "pm")
        if isinstance(pm, GhiKhoa):
            pm.doc = set()
        try:
            self.ve_trang()
        finally:
            self.da_ve = self.dang_dung({k: frozenset(getattr(pm, "doc", ())) if k == "pm" else () for k in self.d.doc})

    def va(self, cu, moi):
        """Trang mới cùng khung với trang đang hiện thì chỉ chép chỗ khác sang trang đang hiện, rồi bỏ trang mới. Khác khung thì trả False."""
        import tui_phim
        if len(cu) != 1 or tui_phim.Nho.khoa is not None:    # ô phím đang chờ thì để nó tự chuyển sang trang mới
            return False
        cap = []

        def soi(a, b):
            if a.winfo_class() != b.winfo_class() or getattr(a, "ma", 0) != getattr(b, "ma", 0) or hasattr(a, "lenh") != hasattr(b, "lenh"):
                return False
            x, y = getattr(a, "o_phim", None), getattr(b, "o_phim", None)
            if (x and x.khoa) != (y and y.khoa):
                return False
            if a is not cu[0]:
                xep = [(w.winfo_manager(), {k: str(v) for k, v in getattr(w, w.winfo_manager() + "_info", dict)().items() if k != "in"}) for w in (a, b)]
                if xep[0] != xep[1]:
                    return False
            cap.append((a, b))
            m, n = a.winfo_children(), b.winfo_children()
            return bool(x) or len(m) == len(n) and all(map(soi, m, n))
        if not soi(cu[0], moi):
            return False
        for a, b in cap:
            if hasattr(a, "ghi"):                            # ô số: chữ đang gõ và con trỏ giữ nguyên
                self.so.gan(a, b.ma, b.v, b.ghi, b.a, b.b, b.nguyen, b.trong, b.xong)
                continue
            if getattr(a, "o_phim", None):
                a.o_phim.dat(b.o_phim.ten, b.o_phim.ghi)
                continue
            doi = [(y[0], y[-1]) for x, y in zip(a.tk.call(a._w, "configure"), b.tk.call(b._w, "configure")) if str(x[-1]) != str(y[-1])]
            if hasattr(a, "lenh"):
                a.lenh, a.nen, a.bat = b.lenh, b.nen, b.bat
            elif b.bind():                                   # việc khi bấm cũng theo trang mới
                for s in b.bind():
                    a.tk.call("bind", a._w, s, b.bind(s))
                a._tclCommands, b._tclCommands = b._tclCommands, a._tclCommands
            if doi:
                a.tk.call(a._w, "configure", *[v for x in doi for v in x])
        moi.destroy()
        self.sang_nut()
        return True

    def sang_nut(self):
        """Nút nằm sẵn dưới chuột thì sáng lên như lúc rê vào."""
        w = self.f.winfo_containing(*self.f.winfo_pointerxy())
        if not getattr(w, "bat", True):
            w.configure(bg="#374450")

    def thay(self, cu, moi):
        """Trang mới dựng xong mới hiện, đè đúng chỗ trang cũ rồi mới bỏ trang cũ, nên không có lúc nào trống."""
        moi.grid(row=0, column=0, sticky="new")
        moi.lift()

        def bo():
            for w in cu:
                w.destroy()
            if moi.winfo_exists():
                self.sang_nut()
        self.f.after_idle(bo)

    def ve_trang(self):
        tk, d, k = self.tk, self.d, self.f.winfo_fpixels("1i") / 96
        cg = self.cg if self.muc == "cong" else None
        if cg != self.cg_gui:
            self.cg_gui = cg
            self.gui(su="them_nghe", id=cg)
        px = lambda v: max(1, round(v * k))
        # Runecraft: cùng trang thì chỉ cập nhật chữ, màu và hàm bấm.
        trang = (self.muc,getattr(self,"trang_rune",0),getattr(self,"rune_page",0),getattr(self,"rune_sau",False) and (d.get("rune_cfg") or {}).get("mode",2),self.loi,k)
        giu = self.muc=="rune" and trang==getattr(self,"khung_cu",None)
        self.khung_cu = trang
        if not giu:
            self.so.nho()
            cu = self.f.winfo_children()
            self.o_rune = []
        chi = 0
        def tao(lop,cha,**o):
            nonlocal chi
            if self.muc!="rune":
                return lop(cha,**o)
            if giu:
                w,cu = self.o_rune[chi]
                if o!=cu:
                    w.configure(**o)
                    self.o_rune[chi] = w,o
            else:
                w = lop(cha,**o)
                self.o_rune.append((w,o))
            chi += 1
            return w

        self.px, self.tao_o = px, tao

        def L(cha, t, m=CHU, c=13, dam=False, nen=NEN_BANG, **o):
            return tao(tk.Label,cha, text=t, bg=nen, fg=m, bd=0, font=("Segoe UI", -px(c), "bold" if dam else "normal"), justify="left", **o)

        def N(cha, t, f, bat=False, phu=False, **o):
            nen, chu = ("#7fd8c4", "#0d1a17") if bat else ("#29333c", MO if phu else CHU)
            b = L(cha, t, chu, 13, bat, nen, padx=px(10), pady=px(5), cursor="hand2", **o)
            b.lenh, b.nen, b.bat = f,nen,bat
            if not giu:
                b.bind("<ButtonRelease-1>", lambda e: self.chay(b.lenh))
                b.bind("<Enter>", lambda e: None if b.bat else b.configure(bg="#374450"))
                b.bind("<Leave>", lambda e: b.configure(bg=b.nen))
            return b

        def hang(cha=None, **o):
            h = tao(tk.Frame,cha or than, bg=NEN_BANG)
            h.pack(fill="x", pady=px(3), **o)
            return h
        than = tao(tk.Frame,self.f, bg=NEN_BANG, padx=px(16), pady=px(10))
        tao(tk.Frame,than, bg="#2f3b46", height=1).pack(fill="x", pady=px(5))
        if NHOM[self.nhom][1]:                               # mục con: chữ có gạch chân, cho khác hàng trên
            h = hang()
            for m, t in NHOM[self.nhom][1]:
                nay = m == ("map" if self.muc in ("cong", "loot") else self.muc)
                o = tk.Frame(h, bg=VANG if nay else NEN_BANG)
                o.pack(side="left", padx=(0, px(14)))
                b = L(o, t, VANG if nay else MO, 13, nay, padx=px(2), pady=px(3), cursor="hand2")
                b.pack(pady=(0, 2))
                b.bind("<ButtonRelease-1>", lambda e, m=m: self.chay(lambda: self.__dict__.update(muc=m, chon=None, loi="", cs=None, o="", go="", trang=0, truoc=None)))
        if self.loi:
            L(than, self.loi, "#ff8f70", 12, wraplength=px(330)).pack(anchor="w", pady=px(3))
        try:
            getattr(self, "ve_" + self.muc)(than, L, N, hang, px, d)
        finally:
            if not giu and (self.muc == "rune" or not self.va(cu, than)):
                self.thay(cu, than)
        if not giu:
            self.so.tra()


    def ve_xem(self, than, L, N, hang, px, d):
        for i in range(0, len(VIEC), 2):
            h = hang()
            for v, t in VIEC[i:i + 2]:
                N(h, t, lambda v=v: self.gui(su="phim", viec=v), v in (d.get("trang") or []), width=15 if v in (d.get("trang") or []) else 17).pack(side="left", padx=(0, px(5)))
        L(than, "Bấm để mở, bấm lại để đóng.", MO, 12, wraplength=px(290)).pack(anchor="w", pady=(px(3), px(6)))

    def ve_thuong(self, than, L, N, hang, px, d):
        ds = d.get("thuong") or []
        if not ds:
            L(than, "Chưa có dữ liệu thưởng của nhân vật.", MO).pack(anchor="w")
            return
        self.trang = max(0, min(self.trang, (len(ds)-1)//7))
        for ma, act, chu, khu, tt, *_ in ds[self.trang*7:self.trang*7+7]:
            h = hang()
            xong = tt == "xong"
            N(h, "Đã nhận" if xong else "Đánh dấu",
              lambda ma=ma, xong=xong: self.gui(su="danh", id=ma, xong=not xong),
              xong, width=9).pack(side="right")
            L(h, f"Act {act} • {chu}\n{khu}", MO if xong else CHU, wraplength=px(310)).pack(side="left")
        h = hang()
        if self.trang:
            N(h, "Trước", lambda: setattr(self, "trang", self.trang-1)).pack(side="left")
        L(h, f"  {self.trang+1} / {(len(ds)+6)//7}  ").pack(side="left")
        if (self.trang+1)*7 < len(ds):
            N(h, "Sau", lambda: setattr(self, "trang", self.trang+1)).pack(side="left")

    def ve_co(self, L, N, hang, px, d, co):
        for khoa, t, m in co:
            bat = bool(d.get(khoa, m))
            h = hang()
            N(h, "Bật" if bat else "Tắt", lambda k=khoa, b=bat: self.dat(**{k: not b}), bat, width=3).pack(side="left", padx=(0, px(8)))
            L(h, t).pack(side="left")

    def ve_lua(self, than, L, N, hang, px, d):
        if not self.chon:
            self.ve_co(L, N, hang, px, d, CO_LV)
        self.ve_phim(than, L, N, hang, px, d)

    def ve_map(self, than, L, N, hang, px, d):
        """Các map của lần farm này. Xem loot, cộng thêm món, đọc sai thì xóa được ngay."""
        ds = (d.get("pm") or {}).get("map") or []
        for i, ten, phut, tien, them, loot, chay in self.lat(ds, 9, N, hang):
            h = hang()
            xoa = self.xoa == i

            def bo(i=i, xoa=xoa):
                self.xoa = None if xoa else i                # bấm lần hai mới xóa
                if xoa:
                    self.gui(su="xoa_map", id=i)
            if not chay:
                N(h, "Xóa thật?" if xoa else "Xóa", bo, xoa, phu=True).pack(side="right", padx=(px(5), 0))
            N(h, "+ %d món" % len(them) if them else "+ Tiền", lambda i=i: self.__dict__.update(muc="cong", cg=i, o="", go="", loi="", xoa=None)).pack(side="right", padx=(px(5), 0))
            N(h, "Xem loot", lambda i=i: self.__dict__.update(muc="loot", cg=i, trang=0, loi="", xoa=None)).pack(side="right", padx=(px(10), 0))
            L(h, tien, mau_tien(tien), 13, tien[:1] in "\u22120123456789").pack(side="right", padx=(px(10), 0))
            L(h, ten if len(ten) < 17 else ten[:15] + "\u2026", XANH if chay else CHU).pack(side="left")
            L(h, "đang chạy" if chay else "%d phút" % phut, MO, 12, padx=px(8)).pack(side="left")
        L(than, "+ Tiền: thêm base, unique hay món tool không tự tính được giá." if ds else "Chưa có map nào. Bấm Bắt đầu farm ở trang Farm rồi vào map.", MO, 12, wraplength=px(330)).pack(anchor="w", pady=(px(4), 0))

    def lat(self, ds, n, N, hang):
        """Một trang của danh sách dài, kèm nút lật."""
        k = (len(ds) + n - 1) // n
        self.trang = max(0, min(self.trang, k - 1))
        if k > 1:
            h = hang()
            for t, v in (("‹  Trước", -1), ("%d / %d" % (self.trang + 1, k), 0), ("Sau  ›", 1)):
                N(h, t, lambda v=v: setattr(self, "trang", max(0, self.trang + v)), phu=True).pack(side="left")
        return ds[self.trang * n:self.trang * n + n]

    def ve_tong(self, than, L, hang, px, x):
        """Số liệu tổng kết của một lần farm."""
        luoi = self.tk.Frame(than, bg=NEN_BANG)
        luoi.pack(fill="x", pady=px(4))
        for i, (t, v) in enumerate((("Số map", "%d" % x["map"]), ("Tổng loot", x["thu"]), ("Cost", x["cost"]), ("Lãi", x["lai"]), ("Lãi mỗi map", x["moi_map"]), ("Lãi mỗi giờ", x["moi_gio"]))):
            o = self.tk.Frame(luoi, bg=NEN_BANG)
            o.grid(row=i // 3, column=i % 3, sticky="w", padx=(0, px(26)), pady=px(3))
            L(o, t, MO, 12).pack(anchor="w")
            L(o, v, mau_tien(v) if t.startswith("Lãi") else VANG, 17, True).pack(anchor="w")
        L(than, "Bắt đầu %s, chạy %s." % (x["luc"], "%d giờ %d phút" % divmod(x["phut"], 60) if x["phut"] > 59 else "%d phút" % x["phut"]) + (" Trong tổng loot có %s bạn tự cộng." % x["them"] if x["them"] else ""), MO, 12, wraplength=px(430)).pack(anchor="w")

    def ve_loai(self, than, L, N, hang, ds):
        for n, s, t in self.lat(ds, 8, N, hang):
            h = hang()
            L(h, t, XANH, 13, True).pack(side="right")
            L(h, "%s  x%d" % (n, s)).pack(side="left")

    def ve_chay(self, than, L, N, hang, px, d):
        """Trang chính: bắt đầu, dừng, tổng kết."""
        x = d.get("pm") or {}
        chay, tong, truoc = x.get("farm_tu"), x.get("tong"), x.get("truoc") or []
        if self.truoc is not None and self.truoc < len(truoc):
            h = hang()
            N(h, "‹  Quay lại", lambda: self.__dict__.update(truoc=None, trang=0), phu=True).pack(side="left", padx=(0, px(10)))
            L(h, "Lần farm " + truoc[self.truoc]["luc"], VANG, 14, True).pack(side="left")
            self.ve_tong(than, L, hang, px, truoc[self.truoc])
            return self.ve_loai(than, L, N, hang, truoc[self.truoc]["loai"])
        h = hang()
        nut = lambda **k: self.gui(su="them", d={"lam": "farm_chay", **k})
        if chay:
            N(h, "■  Dừng farm và tổng kết", lambda: nut(bat=False), True).pack(side="left", padx=(0, px(8)))
            L(h, "Đang farm", XANH, 13, True).pack(side="left")
        else:
            N(h, "▶  Bắt đầu farm", lambda: nut(bat=True), True).pack(side="left", padx=(0, px(8)))
            if tong and x.get("buoi"):
                N(h, "Farm tiếp lần trước", lambda: nut(bat=True, tiep=True)).pack(side="left")
        h = hang()
        L(h, "Chỉ tính món từ").pack(side="left", padx=(0, px(6)))
        self.o_so(h, "loc", d.get("loc") or 0, lambda v: self.dat(loc=v), 0, 1000, "div một cái, 0 là tính hết", nguyen=False)
        if not chay:
            L(than, "Bấm Bắt đầu farm rồi chạy map. Tool đọc bộ nhớ game để đếm đồ rơi mà loot filter của bạn hiện, mỗi món một lần." if not tong else "Tổng kết lần farm gần nhất", MO if not tong else VANG, 12 if not tong else 14, bool(tong), wraplength=px(430)).pack(anchor="w", pady=(px(8), 0))
        if tong:
            self.ve_tong(than, L, hang, px, tong)
            h = hang()
            N(h, "Xem loot từng map", lambda: self.__dict__.update(muc="map", trang=0)).pack(side="left", padx=(0, px(5)))
            N(h, "Nhập cost", lambda: self.__dict__.update(muc="cost", o="", cs=None)).pack(side="left")
            if not chay:
                self.ve_loai(than, L, N, hang, tong["loai"])
        elif chay:
            L(than, "Vào map là tool bắt đầu đếm.", MO, 12).pack(anchor="w")
        if truoc and not chay:
            L(than, "Các lần farm trước", VANG, 13, True).pack(anchor="w", pady=(px(8), 0))
            for i, t in enumerate(truoc):
                h = hang()
                N(h, "Xem", lambda i=i: self.__dict__.update(truoc=i, trang=0)).pack(side="right")
                L(h, "%s   %d map   lãi %s" % (t["luc"], t["map"], t["lai"])).pack(side="left")
        if not chay and (tong or truoc):
            self.ve_xoa_het(L, N, hang, px)

    def ve_xoa_het(self, L, N, hang, px):
        """Xóa mọi map đã ghi. Hỏi lại một lần rồi mới xóa."""
        h = hang()
        if self.xoa != "het":
            return N(h, "Xóa hết dữ liệu farm", lambda: setattr(self, "xoa", "het"), phu=True).pack(side="left", pady=(px(8), 0))
        L(h, "Xóa mọi map, loot và tổng kết, cả trên trang web? Cost và cài đặt vẫn giữ.", "#ff8f70", 13, True, wraplength=px(430)).pack(anchor="w", pady=(px(8), px(4)))

        def xoa():
            self.__dict__.update(xoa=None, trang=0, truoc=None)
            self.gui(su="xoa_het")
        N(h, "Xóa hết", xoa).pack(side="left", padx=(0, px(6)))
        N(h, "Thôi", lambda: setattr(self, "xoa", None), True).pack(side="left")

    def ve_loot(self, than, L, N, hang, px, d):
        """Loot của một map: món được tính, món bị bỏ qua và vì sao."""
        m = next((x for x in (d.get("pm") or {}).get("map") or [] if x[0] == self.cg), None)
        if not m:
            self.muc = "map"
            return self.ve_map(than, L, N, hang, px, d)
        h = hang()
        N(h, "‹  Quay lại", lambda: self.__dict__.update(muc="map", trang=0), phu=True).pack(side="left", padx=(0, px(10)))
        L(h, m[1], VANG, 14, True).pack(side="left")
        L(h, m[3], mau_tien(m[3]), 14, True, padx=px(10)).pack(side="left")
        N(h, "+ Tiền", lambda: self.__dict__.update(muc="cong", o="", go="", loi="")).pack(side="right")
        Y = {"tinh": "", "them": "bạn tự cộng", "nghi": "nghi trùng, không tính", "bo": "bạn đã bỏ", "duoi": "dưới mức, không tính", "an": "filter ẩn, không tính"}
        for n, s, g, t, k in self.lat(m[5], 10, N, hang):
            h, co = hang(), k in ("tinh", "them")
            if k in ("tinh", "nghi", "bo"):
                N(h, "Bỏ" if k == "tinh" else "Tính", lambda n=n, k=k: self.gui(su="them", d={"lam": "bo" if k == "tinh" else "tinh", "id": self.cg, "mon": n, "nghi": k == "nghi"}), phu=True, width=4).pack(side="right", padx=(px(8), 0))
            L(h, t or "chưa có giá", XANH if co and t else MO, 13, co).pack(side="right")
            L(h, "%s  x%d" % (n if len(n) < 31 else n[:29] + "\u2026", s), CHU if co else MO).pack(side="left")
            L(h, Y[k] or (g + " một cái" if s > 1 and g else ""), MO, 11, padx=px(8)).pack(side="left")
        L(than, "Nghi trùng: món giống hệt món đã nhặt, hiện ra ngay dưới chân bạn, thường là đồ thả lại. Nếu là đồ rơi thật thì bấm Tính." if any(x[4] == "nghi" for x in m[5]) else "" if m[5] else "Chưa thấy món nào có giá.", MO, 12, wraplength=px(430)).pack(anchor="w", pady=(px(4), 0))

    def ve_cong(self, than, L, N, hang, px, d):
        """Cộng món tool không tự đếm được vào một map. Mục này mở thì Ctrl+C lên món trong game là tự thêm."""
        m = next((x for x in (d.get("pm") or {}).get("map") or [] if x[0] == self.cg), None)
        if not m:
            self.muc = "map"
            return self.ve_map(than, L, N, hang, px, d)
        h = hang()
        N(h, "Quay lại", lambda: self.__dict__.update(muc="map", o="", go="", loi=""), phu=True).pack(side="right", padx=(px(10), 0))
        L(h, "Cộng tiền vào " + m[1], VANG, 14, True).pack(side="left")
        L(than, "Rê chuột vào món, bấm Ctrl+C là tự thêm.", CHU, 12, wraplength=px(330)).pack(anchor="w", pady=(0, px(4)))
        lam = lambda **k: self.gui(su="them", d={"id": self.cg, **k})
        for i, (n, s, t) in enumerate(m[4]):
            h = hang()
            N(h, "Xóa", lambda i=i: (lam(lam="bo_them", i=i), self.__dict__.update(o="", go="")), phu=True).pack(side="right", padx=(px(5), 0))
            N(h, t or "nhập giá", lambda i=i: (self.__dict__.update(o="" if self.o == i else i, go=""), setattr(self.so, "mo", "tien%s" % self.o)), self.o == i).pack(side="right", padx=(px(10), 0))
            ten = n + (" x%d" % s if s > 1 else "")
            L(h, ten if len(ten) < 29 else ten[:27] + "\u2026").pack(side="left")
        sua = isinstance(self.o, int) and self.o < len(m[4])
        h = hang()

        def gui():
            if self.go == "":
                return
            lam(lam="gia_them", i=self.o, g=self.go, dv=self.dv) if sua else lam(lam="them", g=self.go, dv=self.dv)
            self.o = self.go = self.loi = ""
        self.o_so(h, "tien%s" % self.o, self.go, lambda v: setattr(self, "go", v), 0, 999999, rong=10, nguyen=False, trong=True, xong=gui)
        for v in ("chaos", "div", "mir"):
            N(h, v, lambda v=v: setattr(self, "dv", v), self.dv == v, width=5 if v == "chaos" else 3).pack(side="left", padx=(0, px(3)))
        N(h, "Đặt giá 1 cái" if sua else "Cộng", gui, self.go != "").pack(side="left", padx=(px(5), 0))
        L(than, "Hoặc gõ số tiền rồi nhấn Enter. Bấm giá để sửa.", MO, 12, wraplength=px(330)).pack(anchor="w", pady=(px(4), 0))

    def ve_cost(self, than, L, N, hang, px, d):
        """Giá map và từng loại tablet."""
        c = self.cs or json.loads(json.dumps((d.get("pm") or {}).get("cost") or {"map": 0, "map_dv": "chaos", "tab": []}))
        chu = lambda v: ("%g" % v).replace(".", ",")

        def doi(f):
            self.cs = json.loads(json.dumps(self.cs or c))
            f(self.cs)
            self.loi = ""

        def o_so(h, ma, v, ghi, rong=7, a=0, b=999999, don="", nguyen=False):
            self.o_so(h, ma, v, lambda v: doi(lambda c: ghi(c, v)), a, b, don, rong, nguyen=nguyen)

        def don_vi(h, nay, ghi):
            for v in ("chaos", "div", "mir"):
                N(h, v, lambda v=v: doi(lambda c: ghi(c, v)), nay == v).pack(side="left", padx=(0, px(3)))
        h = hang()
        L(h, "Giá 1 map", width=17, anchor="w").pack(side="left")
        o_so(h, "map", c["map"], lambda c, v: c.update(map=v))
        don_vi(h, c["map_dv"], lambda c, v: c.update(map_dv=v))
        if c["tab"]:
            L(than, "Tablet đang dùng: số lượng, giá 1 cái", VANG, 13, True).pack(anchor="w", pady=(px(8), 0))
        for i, x in enumerate(c["tab"]):
            h = hang()
            L(h, x["ten"], width=14, anchor="w").pack(side="left")
            o_so(h, "sl%d" % i, x["sl"], lambda c, v, i=i: c["tab"][i].update(sl=v), 3, 0, 20, "cái", True)
            o_so(h, "gia%d" % i, x["gia"], lambda c, v, i=i: c["tab"][i].update(gia=v), 6)
            don_vi(h, x["dv"], lambda c, v, i=i: c["tab"][i].update(dv=v))
            N(h, "✕", lambda i=i: doi(lambda c: c["tab"].pop(i)), phu=True).pack(side="left", padx=(px(5), 0))
        L(than, "Thêm loại tablet" if c["tab"] else "Bấm loại tablet bạn đang dùng", VANG, 13, True).pack(anchor="w", pady=(px(8), 0))
        co = [t for t in TABLET if t not in [x["ten"] for x in c["tab"]]]
        for i in range(0, len(co), 5):
            h = hang()
            for t in co[i:i + 5]:
                N(h, "+ " + t, lambda t=t: (doi(lambda c: c["tab"].append({"ten": t, "sl": 1, "gia": 0, "dv": c["tab"][-1]["dv"] if c["tab"] else "chaos", "dung": 10})), setattr(self.so, "mo", "gia%d" % len(c["tab"])))).pack(side="left", padx=(0, px(4)))
        if c["tab"]:
            h, dung = hang(), c["tab"][0]["dung"]
            L(h, "Mỗi tablet chạy được").pack(side="left", padx=(0, px(6)))
            o_so(h, "dung", dung, lambda c, v: [x.update(dung=v) for x in c["tab"]], 3, 1, 100, "map", True)
        ds = ([chu(c["map"]) + " " + c["map_dv"]] if c["map"] else []) + ["%d × %s %s / %d" % (x["sl"], chu(x["gia"]), x["dv"], x["dung"]) for x in c["tab"] if x["sl"] and x["gia"]]
        L(than, "Mỗi map tốn: " + (" + ".join(ds) or "chưa nhập"), VANG, 13, True, wraplength=px(430)).pack(anchor="w", pady=px(4))

        def gui(ca):
            x, self.cs = self.cs or c, None
            self.gui(su="cost", d={**x, "ca": ca})
            d.setdefault("pm", {})["cost"] = x
        h = hang()
        N(h, "Lưu, tính cho cả lần farm này", lambda: gui(True), True).pack(side="left", padx=(0, px(5)))
        N(h, "Lưu, tính từ map sau", lambda: gui(False)).pack(side="left")
        L(than, "Đổi tablet giữa chừng thì bấm nút thứ hai.", MO, 12, wraplength=px(430)).pack(anchor="w", pady=(px(4), 0))

    def ve_farm(self, than, L, N, hang, px, d):
        x = d.get("pm") or {}
        for f, ten in [["", "Chưa chọn"]] + (x.get("farm") or []):
            N(hang(), ten, lambda f=f: self.gui(su="farm", f=f), f == x.get("f", "")).pack(side="left")
        L(than, "Chọn để web so cách nào lời nhất. Thêm cách mới ở web.", MO, 12, wraplength=px(330)).pack(anchor="w", pady=(px(4), 0))

    def o_so(self, h, ma, v, ghi, a, b, don="", rong=7, **o):
        """Ô gõ số. Ngừng gõ, nhấn Enter hay bấm chỗ khác là nhận."""
        px = self.px
        e = self.tao_o(self.tk.Entry, h, width=rong, bg="#29333c", fg=VANG, insertbackground=CHU, bd=0, justify="center", font=("Segoe UI", -px(13), "bold"),
                       highlightthickness=1, highlightbackground="#4a5864", highlightcolor=XANH)
        self.so.gan(e, ma, v, ghi, a, b, **o)
        e.pack(side="left", ipady=px(4), padx=(0, px(6)))
        if don:
            self.tao_o(self.tk.Label, h, text=don, bg=NEN_BANG, fg=MO, bd=0, font=("Segoe UI", -px(12), "normal")).pack(side="left", padx=(0, px(8)))

    def nac(self, h, khoa, gia, a, b, don=""):
        self.o_so(h, khoa, gia, lambda v: self.dat(**{khoa: v}), a, b, don)

    def ve_cpm(self, than, L, N, hang, px, d):
        if not self.chon:
            self.ve_co(L, N, hang, px, d, CO_PM)
            h, ghim = hang(), d.get("pm_hien")
            N(h, "Bật" if ghim else "Tắt", lambda: self.gui(su="phim", viec="pm"), bool(ghim), width=3).pack(side="left", padx=(0, px(8)))
            L(h, "Bảng profit trong game").pack(side="left")
            h, theo = hang(), d.get("pm_loc") != "-"
            N(h, "Bật" if theo else "Tắt", lambda: self.dat(pm_loc="-" if theo else ""), theo, width=3).pack(side="left", padx=(0, px(8)))
            L(h, "Chỉ đếm đồ loot filter hiện").pack(side="left")
            if theo:
                L(than, d.get("loc_bao") or "Đang đọc filter…", MO, 12, wraplength=px(405)).pack(anchor="w")
            ds = d.get("league_ds") or []
            if ds:
                L(than, "Giá poe.ninja theo league" + (" • " + d["gia_bao"] if d.get("gia_bao") else ""), MO, 12, wraplength=px(405)).pack(anchor="w", pady=(px(6), 0))
                for i in range(0, min(len(ds), 8), 2):
                    h = hang()
                    for lg in ds[i:i + 2]:
                        N(h, lg, lambda lg=lg: self.dat(pm_league=lg), lg == d.get("league")).pack(side="left", padx=(0, px(5)))
            h, so = hang(), d.get("pm_so", 5)
            L(h, "Số map hiện", width=15, anchor="w").pack(side="left")
            self.nac(h, "pm_so", so, 0, 10, "map, 0 là không hiện")
        self.ve_phim(than, L, N, hang, px, d)

    def bat(self, ma):
        if ma == "af":
            return self.flask.bat
        return (self.d.get("plugin") or {}).get(ma, ma not in ("macro", "cat", "radar", "rune", "atlas", "guong", "nk_at", "wisp", "nhat", "gia", "link"))

    def ve_huong(self, *args):
        from tui_huong import ve
        ve(self, *args)

    def ve_macro(self, *args):
        from tui_macro import cai_dat
        cai_dat(self, *args)

    def ve_cat(self,*args):
        import tui_cat
        tui_cat.cai_dat(self,*args)

    def ve_guong(self,*args):
        from tui_guong import cai_dat
        cai_dat(self,*args)

    def ve_nk_at(self,*args):
        from tui_guong import cai_nhat
        cai_nhat(self,*args)

    def ve_atlas(self, *args):
        from tui_atlas import cai_dat
        cai_dat(self,*args)

    def ve_wisp(self, *args):
        from tui_wisp import cai_dat
        cai_dat(self, *args)

    def ve_nhat(self, *args):
        from tui_nhat import cai_dat
        cai_dat(self, *args)

    def ve_gia(self, *args):
        from tui_gia import cai_dat
        cai_dat(self, *args)

    def ve_link(self, *args):
        from tui_link import cai_dat
        cai_dat(self, *args)

    def ve_rune(self, than, L, N, hang, px, d):
        from tui_rune import bang_diem
        if bang_diem(self,than,L,N,hang,px,d):
            return
        self.ve_co(L, N, hang, px, d, (("rune_gia", "Giá thưởng theo dòng • Exalted / Divine", True),))
        L(than, "Giá poe.ninja theo league của Flip. Dấu ? là thiếu giá.", MO, 12).pack(anchor="w")
        L(than, "Expedition • Bản đồ", "#7fd8c4", 14, True).pack(anchor="w", pady=(12,0))
        self.ve_co(L, N, hang, px, d, (("rune_ds", "Bảng danh sách rune trên map", True),
            ("rune_map", "Tên rune và thưởng trên bản đồ", True)))
        h = hang()
        L(h, "Hiện thưởng từ").pack(side="left", padx=(0, px(8)))
        self.o_so(h, "rune_gia_tu", d.get("rune_gia_tu", 1), lambda v: self.dat(rune_gia_tu=v), 0, 1000, "divine, gõ 0 là hiện hết", nguyen=False)
        L(than, "Màu và mức giá của bảng danh sách: trang Bảng rune ở trên.", MO, 12).pack(anchor="w")
        self.ve_co(L, N, hang, px, d, (("rune_bom", "Đường nối thuốc trên bản đồ (Tab)", True),
            ("rune_dat", "Vòng và đường nối ngay dưới đất", True),
            ("rune_chon", "Bảng Runeshape: khung xanh và chữ CHỌN ở dòng nên bấm", True),
            ("rune_hud", "Tự đọc số thuốc còn lại", True),
            ("rune_tam", "Tự tính dây và vùng nổ theo map, tablet, Grand Expedition", True)))
        from tui_rune import cau_hinh, o_phim
        o_phim(self, than, L, N, hang, cau_hinh(d.get("rune_cfg"))["phim"])
        for k, t, mac, a, b in (*(() if d.get("rune_hud", True) else (("rune_so", "Tổng số quả", 5, 1, 30),)), *(() if d.get("rune_tam", True) else (("rune_day", "Độ dài dây", 90, 10, 180), ("rune_no", "Bán kính nổ", 29, 5, 80))), ("rune_mo", "Độ đậm phần nối (%)", 45, 15, 100)):
            h, v = hang(), d.get(k, mac)
            L(h, t, width=19, anchor="w").pack(side="left")
            self.nac(h, k, v, a, b, "%d tới %d" % (a, b))
        L(than, "Tới bãi là tool tự tính khi chưa đặt quả nào. Đặt lệch hay đổi ý thì bấm nút ở trên ô thuốc, nút xanh lá là nên bấm. Đường chỉ ẩn khi bãi đã nổ." + ("" if d.get("rune_tam", True) else " Grand Expedition thì gõ 15 quả, dây 108, bán kính 36."), MO, 12, wraplength=px(380)).pack(anchor="w")

    def ve_radar(self, than, L, N, hang, px, d):
        L(than, "Trong Act, đường dẫn ưu tiên Passive và Spirit. Mở Tab để xem các mốc.", MO, wraplength=px(380)).pack(anchor="w")
        L(than, "Bấm để bật, tắt từng loại hiện trên radar.", MO, 12).pack(anchor="w", pady=(px(8), px(3)))
        an = radar_an(d)
        luoi = self.tk.Frame(than, bg=NEN_BANG)
        luoi.pack(fill="x")
        nua = (len(LOAI_RADAR) + 1) // 2
        for i, (ma, ten) in enumerate(LOAI_RADAR):
            bat = ma not in an
            h = self.tk.Frame(luoi, bg=NEN_BANG)
            h.grid(row=i % nua, column=i // nua, sticky="w", padx=(0, px(18)), pady=px(3))
            N(h, "Bật" if bat else "Tắt", lambda ma=ma, bat=bat: self.dat(radar_an=an + [ma] if bat else [x for x in an if x != ma]),
              bat, width=3).pack(side="left", padx=(0, px(8)))
            dau = {"cong": "■", "ruong": "■", "den": "✦", "thang": "↗", "loi": "━"}.get(ma, "●")
            L(h, dau + "  " + ten, Radar.MAU[ma] if bat else MO).pack(side="left")

    def ve_plug(self, than, L, N, hang, px, d):
        for p, ten, y in PLUGIN:
            bat = self.bat(p)
            h = hang()
            N(h, "Bật" if bat else "Tắt", lambda p=p: self.gui(su="plugin", ma=p), bat, width=4).pack(side="left", padx=(0, px(10)))
            o = self.tk.Frame(h, bg=NEN_BANG)
            o.pack(side="left")
            L(o, ten, CHU if bat else MO, 14, True).pack(anchor="w")
            L(o, y, MO, 12).pack(anchor="w")
        self.tk.Frame(than, bg="#2f3b46", height=1).pack(fill="x", pady=px(9))
        h = hang()
        hien = d.get("hien", True)

        def an():
            d["hien"] = not hien
            self.gui(su="hien", hien=not hien)
        N(h, "Ẩn overlay" if hien else "Hiện overlay", an).pack(side="left", padx=(0, px(5)))
        N(h, "Tắt hẳn overlay", lambda: self.gui(su="viec", viec="tat"), phu=True).pack(side="left")

    def ve_hinh(self, than, L, N, hang, px, d):
        for khoa, t, gia, a, b, don in (("co", "Cỡ chữ", so_co(d.get("co")), 60, 180, "%, từ 60 tới 180"), ("mo", "Độ đậm", d.get("mo") or 85, 30, 100, "%, từ 30 tới 100"), ("giay", "Thu gọn sau", d.get("giay", 14), 0, 120, "giây, 0 là không thu")):
            h = hang()
            L(h, t, width=12, anchor="w").pack(side="left")
            self.nac(h, khoa, gia, a, b, don)
        h = hang()
        L(h, "Chỗ đặt", width=12, anchor="w").pack(side="left")
        for v, t in (("trai", "Trái"), ("giua", "Giữa"), ("phai", "Phải")):
            def cho(v=v):
                if "chinh" in (d.get("khoa") or []):
                    self.loi = "Khung nhắc đang khóa. Bấm ổ khóa ở góc khung để mở trước."
                    return
                self.dat(cho=v, vt={m: t for m, t in (d.get("vt") or {}).items() if m in (d.get("khoa") or []) + ["banh"]})
            N(h, t, cho, d.get("cho", "trai") == v).pack(side="left", padx=(0, px(4)))
        L(than, "Kéo khung để dời. Góc khung có ổ khóa và dấu X.", MO, 12, wraplength=px(300)).pack(anchor="w", pady=(px(2), px(6)))
        self.ve_co(L, N, hang, px, d, CO)

    def ve_gioi(self, than, L, N, hang, px, d):
        import capnhat
        L(than, "Tổng hợp PoE", VANG, 18, True).pack(anchor="w", pady=(px(4), 0))
        L(than, "Bản " + str(capnhat.so_ban(HERE) or "?"), MO, 12).pack(anchor="w")
        h = hang()
        L(h, "Tác giả: ", CHU, 14).pack(side="left")
        L(h, TAC_GIA, VANG, 14, True).pack(side="left")
        for t in ("Công cụ miễn phí cho người chơi Path of Exile: tìm kèo lời, tra cứu, theo dõi farm và overlay trong game.",
                  "Tool do người chơi làm, không thuộc và không được Grinding Gear Games bảo trợ. Có dùng Path of Building, giấy phép ghi trong DOC TRUOC.txt."):
            L(than, t, MO, 12, wraplength=px(405)).pack(anchor="w", pady=(px(5), 0))

    def ve_chup(self, *args):
        from tui_chup import cai_dat
        cai_dat(self, *args)

    def ve_phim(self, than, L, N, hang, px, d):
        """Mỗi việc một ô: bấm vào ô rồi nhấn phím là xong."""
        phim = d.get("phim") or {}
        for v, t in PHIM_CUA["chup" if self.muc == "chup" else self.nhom]:
            h = hang()
            L(h, t, width=18, anchor="w").pack(side="left")
            o_phim(h, "tat:" + v, phim.get(v) or "", lambda to, v=v: self.luu_phim(v, to), nen=NEN_BANG).f.pack(side="left")
            if v == "atlas":
                from tui_atlas import mo_ngoai
                N(h, "Mở luôn", lambda: mo_ngoai(self), True).pack(side="left", padx=(px(6), 0))
            if v in self.hong and phim.get(v):
                L(h, "bị chiếm", "#ff8f70", 12, padx=px(6)).pack(side="left")
        L(than, "Bấm vào ô rồi nhấn phím trên bàn phím, kèm Ctrl, Alt, Shift cũng được.", MO, 12).pack(anchor="w", pady=(px(3), 0))

    def luu_phim(self, v, to):
        """Trả lý do nếu phím đã có việc khác dùng."""
        trung = next((k for k, x in (self.d.get("phim") or {}).items() if to and x == to and k != v), None)
        if trung:
            return "%s đang dùng cho \"%s\". Nhấn phím khác." % (to, dict(TEN_PHIM).get(trung, trung))
        self.d["phim"] = {**(self.d.get("phim") or {}), v: to}
        self.dat(phim={v: to})
        return ""


def nghe(may):
    """Lệnh từ tool: cài đặt và chữ cần hiện."""
    for d in sys.stdin:
        try:
            x = json.loads(d)
        except ValueError:
            continue
        if "dat" in x:
            may.dat.update(x["dat"])
        if "ve" in x:
            may.ve.put(x["ve"])
    os._exit(0)


def main():
    dat = json.loads(sys.stdin.readline() or "{}")
    try:
        may = May(dat)
    except (AttributeError, OSError):
        noi(su="loi", loi="Overlay chỉ chạy trên Windows.")
        return
    threading.Thread(target=nghe, args=(may,), daemon=True).start()
    threading.Thread(target=may.doc_log, daemon=True).start()
    threading.Thread(target=quet_vung, args=(may,), daemon=True).start()
    threading.Thread(target=may.nhin, daemon=True).start()
    threading.Thread(target=may.phim, daemon=True).start()
    try:
        lop = Lop(may)
    except Exception as e:                                     # Python trên máy không có tkinter: vẫn ghi sổ, chỉ không có khung nổi
        noi(su="lop", co=False, loi=type(e).__name__)
        while True:
            time.sleep(60)
    noi(su="lop", co=True, loi="")
    lop.r.mainloop()


if __name__ == "__main__":
    main()
