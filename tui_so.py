"""Ô gõ số bằng bàn phím, dùng chung cho mọi trang cài đặt của Overlay PoE."""
import re


def doc_so(s):
    """'1,2' và '1.2' đều là 1.2. Chưa thành số thì trả None."""
    s = s.strip().replace(",", ".")
    return float(s) if re.fullmatch(r"-?(\d+\.?\d*|\.\d+)", s) else None


def chu_so(v):
    if v in ("", None):
        return ""
    t = "%.4f" % v
    return (t.rstrip("0").rstrip(".") or "0").replace(".", ",").replace("-0", "0" if not float(t) else "-0")


def dung_kieu(s, am, nguyen):
    """Chỉ cho gõ thứ có thể thành số."""
    return bool(re.fullmatch(("-?" if am == "1" else "") + r"\d{0,6}" + ("" if nguyen == "1" else r"([.,]\d{0,4})?"), s))


class GoSo:
    """Giữ các ô số của một trang. Trang vẽ lại giữa lúc đang gõ thì chữ, con trỏ và tiêu điểm vẫn còn."""
    CHO = 700                                                # ngừng gõ chừng này mili giây là áp dụng

    def __init__(self, goc, ve=lambda: None):
        self.goc, self.ve = goc, ve
        self.ds, self.cu, self.hen, self.mo = {}, None, None, None
        self.vua = None                                      # ô vừa được giao tiêu điểm
        # mo: ô cần đặt con trỏ vào sau khi vẽ
        self.kt = goc.register(dung_kieu)

    def gan(self, e, ma, v, ghi, a=0, b=999999, nguyen=True, trong=False, xong=None):
        """Biến một Entry thành ô số. Gọi lại trên ô cũ thì chỉ cập nhật. trong: được để trống. xong: việc khi nhấn Enter."""
        moi = not hasattr(e, "ghi")
        sach = moi or not self.ban(e)
        e.ghi, e.a, e.b, e.nguyen, e.trong, e.xong = ghi, a, b, nguyen, trong, xong
        if moi or sach and v != e.v:
            e.v = v
            self.dien(e, chu_so(v))
        self.ds[ma], e.ma = e, ma
        if moi:
            e.mau = e.cget("fg")
            e.configure(validate="key", validatecommand=(self.kt, "%P", "1" if a < 0 else "0", "1" if nguyen else "0"))
            e.bind("<KeyRelease>", lambda _: self.go(e))
            for p in ("<Return>", "<KP_Enter>"):
                e.bind(p, lambda _: self.enter(e))
            e.bind("<FocusOut>", lambda _: self.goc.after(1, lambda: self.chot(e, True) and self.ve()))      # chờ cú bấm chuột xong hẳn rồi mới vẽ lại
        return e

    @staticmethod
    def dien(e, s):
        e.delete(0, "end")
        e.insert(0, s)

    @staticmethod
    def doc(e):
        s = e.get().strip()
        return "" if not s and e.trong else doc_so(s)

    def ban(self, e):
        """Chữ trong ô khác giá trị đang dùng."""
        return self.doc(e) != e.v

    def huy(self):
        if self.hen:
            self.goc.after_cancel(self.hen)
        self.hen = None

    def go(self, e):
        v = self.doc(e)
        e.configure(fg=e.mau if v == "" or v is not None and e.a <= v <= e.b else "#ff8f70")
        self.huy()
        if self.ban(e):
            self.hen = self.goc.after(self.CHO, lambda: self.chot(e) and self.ve())

    def enter(self, e):
        doi = self.chot(e, True)
        if e.xong:
            e.xong()
        if doi or e.xong:
            self.ve()

    def chot(self, e, cuoi=False):
        """Áp dụng chữ trong ô. cuoi: đã gõ xong, số ngoài khoảng được kéo về mức gần nhất, ô trống lấy lại số cũ."""
        if self.ds.get(e.ma) is not e or not e.winfo_exists():     # ô của trang cũ sắp bị thay: ô mới đã giữ chữ đang gõ
            return False
        self.huy()
        v = self.doc(e)
        if v is None or v != "" and not e.a <= v <= e.b:
            if not cuoi:
                return False
            v = e.v if v is None else min(e.b, max(e.a, v))
            self.dien(e, chu_so(v))
            e.configure(fg=e.mau)
        if v != "" and v is not None and e.nguyen:
            v = int(v)
        if v == e.v:
            return False
        e.v = v
        e.ghi(v)
        return True

    def chot_het(self):
        """Trước khi làm việc khác: số vừa gõ phải được nhận đã."""
        return any([self.chot(e, True) for e in list(self.ds.values()) if e.winfo_exists() and self.ban(e)])

    def nho(self):
        """Gọi trước khi xóa trang để vẽ lại."""
        self.huy()
        self.cu = None
        try:
            nay = self.goc.focus_lastfor()              # cả khi người chơi đang ở cửa sổ game
        except KeyError:                                     # đang mở menu thả xuống
            nay = None
        e = self.ds.get(self.vua)
        if e and not e.winfo_ismapped():                     # vẽ hai lần liền: ô chưa kịp hiện nên tk chưa giao tiêu điểm
            nay = e
        for ma, e in self.ds.items():
            if e is nay:
                self.cu = ma, e.get(), e.index("insert"), self.ban(e)
        self.ds = {}

    def tra(self):
        """Gọi sau khi vẽ xong."""
        cu, self.cu, mo, self.mo = self.cu, None, self.mo, None
        self.vua = mo if mo in self.ds else cu and cu[0]
        if mo in self.ds:
            e = self.ds[mo]
            e.focus_set()
            e.select_range(0, "end")
            e.icursor("end")
        elif cu and cu[0] in self.ds:
            e = self.ds[cu[0]]
            if cu[3] or (doc_so(cu[1]) if cu[1] else "") == e.v:      # đang gõ dở, hoặc "1," vừa được nhận là 1
                self.dien(e, cu[1])
            e.focus_set()
            e.icursor(cu[2])
            if cu[3]:
                self.go(e)
