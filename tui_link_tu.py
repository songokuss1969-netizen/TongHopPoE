"""Ngắm giúp: người chơi bấm Flame Link thì tìm squire và đưa chuột vào đúng nó. Dùng trong tui_link.py.

Nhận squire theo thứ tự: đường dẫn đã nhớ (cfg["ten"]), rồi đồng minh có chữ squire trong đường dẫn. Cả hai đều không thấy
thì lúc người chơi tự link bằng tay, đồng minh đang mang hiệu ứng flame_link được nhớ lại.
CHƯA xác minh với game đang chạy: tên đường dẫn của squire, KHUNG (chiều cao model), và game có báo đồng minh dưới chuột hay không.
"""
import ctypes, math, struct, time

from tui_flask import MOC, chu, thanh_phan, vec
from tui_nhat import MOC_NHAT, Chuot, DocNhat
from tui_phim import CHIEU, DI_CHUYEN
from tui_wisp import DAT, MA_TRAN, chieu

KHUNG = 332                 # Render > chiều cao model
NGAM = (.5, .75, .3, .1)    # nhắm lần lượt ở chừng này phần chiều cao của squire
NUT = {2: (8, 16, 0), 4: (32, 64, 0), 5: (128, 256, 1), 6: (128, 256, 2)}      # nút chuột: cờ nhấn, cờ thả, số nút
KHONG_THAY = "chưa thấy squire"
DOC_LOI = (OSError, KeyError, struct.error)


def sach(ten):
    """Đường dẫn bỏ phần cấp @69 ở cuối."""
    return ten.split("@")[0].strip()


class TimSquire:
    """Đồng minh còn sống quanh nhân vật. c là ChiSo của overlay.py."""
    def __init__(self, c):
        self.c, self.bo, self.cache, self.khoa = c, DocNhat(c), {}, None

    def mot(self, e):
        ten = self.bo.duong(e)
        if not ten.startswith("Metadata/Monsters/"):
            return None
        tp = thanh_phan(self.c, e)
        return (sach(ten), tp) if all(tp.get(k) for k in (b"Render", b"Life", b"Positioned")) else None

    def quet(self, game):
        """[{"e", "ten", "tp"}]"""
        c = self.c
        khu = c.ptr(game + MOC["khu"])
        nv = c.ptr(khu + MOC["nhan_vat"])
        if self.khoa != (khu, nv):
            self.cache, self.khoa = {}, (khu, nv)
        h, n = struct.unpack("<QI", c.doc(khu + MOC["doi_tuong"], 12))
        if not 0 < n <= 8192:
            raise OSError("Chưa có đối tượng")
        todo, da, moi, ra = [c.ptr(h + 8)], {h}, {}, []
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
                m = moi[k] = self.cache[k] if k in self.cache else self.mot(e)
                if m and self.song({"e": e, "tp": m[1]}) and c.doc(m[1][b"Positioned"] + MOC["phe"], 1) == b"\x01":
                    ra.append({"e": e, "ten": m[0], "tp": m[1]})
            except DOC_LOI:
                continue
        self.cache = moi
        return ra

    def song(self, s):
        c, life = self.c, s["tp"][b"Life"]
        return c.ptr(life + 8) == s["e"] and struct.unpack("<i", c.doc(life + MOC["mau"], 4))[0] > 0

    def cho(self, render):
        """(x, y, z mặt đất, chiều cao model)"""
        c = self.c
        x, y = struct.unpack("<ff", c.doc(render + MOC["vi_tri"], 8))
        z, cao = struct.unpack("<f", c.doc(render + DAT, 4))[0], struct.unpack("<f", c.doc(render + KHUNG, 4))[0]
        if not all(abs(v) < 1e7 for v in (x, y, z)):
            raise OSError("Vị trí chưa hợp lệ")
        return x, y, z, cao if 20 < cao < 600 else 150

    def co_link(self, s):
        """Đồng minh này có đang mang hiệu ứng link không."""
        c = self.c
        if not s["tp"].get(b"Buffs"):
            return False
        for (p,) in struct.iter_unpack("<Q", vec(c, s["tp"][b"Buffs"] + MOC["hieu_ung"], 8, 256)):
            dn = c.ptr(p + 8) if p else 0
            if dn and "flame_link" in chu(c, c.ptr(dn)).lower():
                return True
        return False

    def duoi(self, game):
        """Đối tượng game báo đang nằm dưới chuột, 0 là không có."""
        p = game
        try:
            for o in MOC_NHAT["chuot"]:
                p = self.c.ptr(p + o)
                if not p:
                    return 0
        except OSError:
            return 0
        return p

    def nhan_vat(self, game):
        c = self.c
        nv = c.ptr(c.ptr(game + MOC["khu"]) + MOC["nhan_vat"])
        return thanh_phan(c, nv)[b"Render"]

    def ma_tran(self, game):
        mt = struct.unpack("<16f", self.c.doc(self.c.ptr(game + MOC["the_gioi"]) + MA_TRAN, 64))
        if not all(map(math.isfinite, mt)):
            raise OSError("Camera chưa hợp lệ")
        return mt


def la_squire(ds, ten):
    """Những đồng minh được coi là squire. ten: đường dẫn đã nhớ."""
    return [s for s in ds if ten and s["ten"] == ten] or [s for s in ds if "squire" in s["ten"].lower()]


def trong_man(p, w, h):
    """Điểm nằm trong phần chơi, không sát mép và không trên thanh kỹ năng."""
    return bool(p) and w * .03 < p[0] < w * .97 and h * .05 < p[1] < h * .82


class Tay:
    """Chuột và phím thật. Mọi lần bấm đều xét lại: game còn ở trước mặt và còn được làm tiếp."""
    def __init__(self, m):
        self.m, self.chuot = m, Chuot(m)

    def dang_giu(self, phim):
        return self.chuot.giu(CHIEU[phim])

    def cho_chuot(self):
        p = self.m.w.POINT()
        return (p.x, p.y) if self.m.u.GetCursorPos(ctypes.byref(p)) else None

    def tra(self, p):
        if p:
            self.m.u.SetCursorPos(*p)

    def dua(self, h, con, x, y):
        return self.chuot.dua(h, con, x, y)

    def bam(self, h, con, phim):
        """Người chơi còn đang giữ phím, nên thả ra trước rồi mới bấm lại. Trả lý do không bấm, rỗng là đã bấm."""
        u, vk = self.m.u, CHIEU[phim]
        if self.chuot.truoc() != h or not con():
            return "vừa dừng hoặc rời game"
        if vk in NUT:
            p = self.m.w.POINT()
            tren = u.GetAncestor(u.WindowFromPoint(p), 2) if u.GetCursorPos(ctypes.byref(p)) else None
            if tren != h:
                return "có cửa sổ khác che squire"
            xuong, len_, so = NUT[vk]
            gui = lambda tha: u.mouse_event(len_ if tha else xuong, 0, 0, so, 0)
        else:
            co, quet = 1 if vk in DI_CHUYEN.values() else 0, u.MapVirtualKeyW(vk, 0)
            gui = lambda tha: u.keybd_event(vk, quet, co | 2 * tha, 0)
        gui(True)
        time.sleep(.02)
        gui(False)
        try:
            time.sleep(.03)
        finally:
            gui(True)
        return ""


class Ngam:
    """Người chơi vừa bấm phím Flame Link: đưa chuột vào squire rồi bấm lại phím đó giúp, xong trả chuột về chỗ cũ.
    Lần bấm của người chơi đã vào game ở chỗ chuột cũ, nên phải bấm lại khi chuột đã ở đúng squire. ngu: hàm chờ, để bài thử thay được."""
    def __init__(self, tay, ngu=time.sleep):
        self.tay, self.ngu = tay, ngu

    def hinh(self, tim, game, s, phan, w, h):
        """Điểm trên màn hình ở phần cao `phan` của squire."""
        x, y, z, cao = tim.cho(s["tp"][b"Render"])
        return chieu(tim.ma_tran(game), x, y, z - cao * phan, w, h)      # trục cao của game hướng xuống

    def gan(self, tim, game, ds):
        """Squire còn sống gần nhân vật nhất, hoặc None."""
        x, y = tim.cho(tim.nhan_vat(game))[:2]
        cach = lambda s: math.hypot(*(a - b for a, b in zip(tim.cho(s["tp"][b"Render"])[:2], (x, y))))
        return min((s for s in ds if tim.song(s)), key=cach, default=None)

    def lam(self, tim, game, h, kh, phim, ds, con):
        """Một lần bấm. ds: các squire đã biết. Trả câu cần báo, rỗng là xong."""
        s = self.gan(tim, game, ds)
        if not s:
            return KHONG_THAY
        if tim.duoi(game) == s["e"]:                           # người chơi đã trỏ trúng, không cần giúp
            return ""
        w, cao = kh[2:]
        cu = self.tay.cho_chuot()
        try:
            return self.ngam(tim, game, h, phim, con, s, w, cao)
        finally:
            self.ngu(.03)
            self.tay.tra(cu)

    def ngam(self, tim, game, h, phim, con, s, w, cao):
        khac = False
        for phan in NGAM:
            p = self.hinh(tim, game, s, phan, w, cao)          # squire có thể đang chạy nên tính lại mỗi lần
            if not trong_man(p, w, cao):
                continue
            loi = self.tay.dua(h, con, round(p[0]), round(p[1]))
            if loi:
                return loi
            self.ngu(.04)
            duoi = tim.duoi(game)
            if duoi == s["e"]:
                return self.tay.bam(h, con, phim)
            khac = khac or bool(duoi)
        if khac:
            return "có con khác che squire, bấm lại lần nữa"
        p = self.hinh(tim, game, s, NGAM[0], w, cao)           # game không báo gì dưới chuột: bấm theo vị trí tính được
        if not trong_man(p, w, cao):
            return "squire đang ở ngoài màn hình"
        loi = self.tay.dua(h, con, round(p[0]), round(p[1]))
        self.ngu(.04)
        return loi or self.tay.bam(h, con, phim)
