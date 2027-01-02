"""Đọc bảng Runeshape Combinations: nhìn hình rune trên từng dòng rồi tra công thức ra phần thưởng. Thuần Python."""
import base64, json, math, os, zlib
from operator import mul

HERE = os.path.dirname(os.path.abspath(__file__))
# khung chụp, tính ở 2560x1440: bắt đầu từ mép trái danh sách, co còn 2/3 nên mỗi rune cách nhau 36 px
KX, KY, KW, KH = 46, 180, 600, 924
W, H, BUOC, DAU = 400, 616, 36, 34.7


KHUNG_O = 28


class Rune:
    def __init__(self, tep=None):
        with open(tep or os.path.join(HERE, "tui_rune.json"), encoding="utf-8") as f:
            d = json.load(f)
        self.ten, self.ct, b, i = d["ten"], {}, zlib.decompress(base64.b64decode(d["mau"])), 0
        self.co = d["co"]
        self.mau = {c: [] for c in self.co}                   # cỡ -> [mẫu đã trừ trung bình, chia độ lớn]
        for _ in self.ten:
            for c in self.co:
                v = b[i:i + c * c]
                i += c * c
                tb = sum(v) / len(v)
                s = math.sqrt(sum((x - tb) ** 2 for x in v)) or 1
                self.mau[c].append([(x - tb) / s for x in v])
        for r, ten, so, loai in d["ct"]:
            self.ct.setdefault(tuple(r), []).append((ten, so))
        self.ma = {m: (tuple(r), ten, so) for m, (r, ten, so, _) in zip(d.get("ma", ()), d["ct"])}      # mã công thức trong game

    @staticmethod
    def net(px):
        """Độ đậm của nét mực: 255 trừ kênh màu tối nhất, nên nét đen, tím, vàng đều nổi trên giấy."""
        r, g, b = px[0::3], px[1::3], px[2::3]
        return bytes(255 - min(t) for t in zip(r, g, b))

    def o(self, n, cx, cy, c, dx, dy):
        """Mảnh c x c quanh tâm (cx, cy), kèm độ lớn sau khi trừ trung bình."""
        x, y = round(cx - c / 2 + dx), round(cy - c / 2 + dy)
        if x < 0 or y < 0 or x + c > W or y + c > H:
            return None, 0
        v = b"".join([n[(y + j) * W + x:(y + j) * W + x + c] for j in range(c)])
        s = sum(v)
        q = sum(map(mul, v, v)) - s * s / len(v)
        return v, math.sqrt(q) if q > 1 else 0

    def nhan(self, n, cx, cy):
        """Rune nào ở đây: (độ giống, số thứ tự, cách hạng nhì, dx, dy). Lượt đầu so nhanh cả 33, lượt sau dò kỹ 6 rune đứng đầu."""
        diem = {}
        for dx in (-1, 1):
            for dy in (-1, 1):
                v, s = self.o(n, cx, cy, 27, dx, dy)
                if s > 27 * 9:
                    for i, m in enumerate(self.mau[27]):
                        diem[i] = max(diem.get(i, 0), sum(map(mul, m, v)) / s)
        if not diem:
            return 0, -1, 0, 0, 0
        dau = sorted(diem, key=lambda i: -diem[i])[:6]
        ky = {i: (diem[i], 0, 0) for i in dau}
        for c in self.co:
            for dx in (-2, -1, 0, 1, 2):
                for dy in (-2, -1, 0, 1, 2):
                    v, s = self.o(n, cx, cy, c, dx, dy)
                    if s > c * 9:
                        for i in dau:
                            d = sum(map(mul, self.mau[c][i], v)) / s
                            if d > ky[i][0]:
                                ky[i] = d, dx, dy
        x = sorted(((d, i, a, b) for i, (d, a, b) in ky.items()), reverse=True)
        return x[0][0], x[0][1], x[0][0] - x[1][0], x[0][2], x[0][3]

    @staticmethod
    def khung(n, cx, cy):
        """Có khung ô ở đây không: viền đậm hơn dải giấy ngay bên trong. Trả mức chênh nhỏ thứ hai trong bốn cạnh."""
        def day(r, doc, dau):
            t = 0
            for k in range(-11, 12, 2):
                x, y = (cx + dau * r, cy + k) if doc else (cx + k, cy + dau * r)
                x, y = round(x), round(y)
                if not (0 <= x < W and 0 <= y < H):
                    return None
                t += n[y * W + x]
            return t / 12
        ra = []
        for doc in (True, False):
            for dau in (-1, 1):
                ngoai = [day(r, doc, dau) for r in (14, 15, 16, 17)]
                trong = [day(r, doc, dau) for r in (11.5, 12.5, 13)]
                if None in ngoai or None in trong:
                    continue
                ra.append(max(ngoai) - min(trong))
        return sorted(ra)[1] if len(ra) > 2 else 0

    def giay(self, px):
        """Nền có giống trang giấy không: sáng vừa, ngả vàng nâu."""
        dung = n = 0
        for y in range(20, H - 20, 29):
            for x in range(6, W - 6, 23):
                i = (y * W + x) * 3
                r, g, b = px[i:i + 3]
                n += 1
                dung += r >= g >= b - 4 and 60 < r and r - b < 120 and g > r * .72
        return dung / n

    def vang(self, px, cx, cy):
        """Khung vàng quanh ô: rune này sẽ lan sang các đợt sau."""
        dem = n = 0
        for k in range(-16, 17):
            for a, b in ((k, -17), (k, 17), (-17, k), (17, k), (k, -16), (k, 16), (-16, k), (16, k)):
                x, y = round(cx + a), round(cy + b)
                if 0 <= x < W and 0 <= y < H:
                    r, g, bl = px[(y * W + x) * 3:(y * W + x) * 3 + 3]
                    n += 1
                    dem += r > 145 and g > r * .55 and g < r * .88 and bl < r * .5
        return dem / n if n else 0

    def cot_dau(self, n, x0):
        """Các dòng có rune ở cột đầu: [(độ giống, y)]."""
        cot = []
        for y in range(18, H - 18, 2):
            v, s = self.o(n, x0, y, 27, 0, 0)
            cot.append((max(sum(map(mul, m, v)) for m in self.mau[27]) / s if s > 27 * 9 else 0, y))
        dong = []
        for d, y in sorted(cot, reverse=True):
            if d < .34:
                break
            if all(abs(y - q) > 30 for _, q in dong):
                dong.append((d, y))
        return dong

    lech = 0                     # chỗ thật của cột đầu so với chỗ đã đo, nhớ lại cho lần đọc sau

    def tim_dong(self, n):
        """Cột đầu lệch một điểm ảnh là so không ra, nên dò hai bên rồi canh lại theo dòng rõ nhất."""
        tot = [], 0
        for lech in dict.fromkeys((self.lech, 0, -2, 2, -4, 4, -6, 6, -8, 8)):
            tot = max(tot, (self.cot_dau(n, DAU + lech), lech), key=lambda t: sum(d for d, _ in t[0]))
            if tot[0] and max(tot[0])[0] >= .5:
                break
        dong, lech = tot
        if dong:
            dx = self.nhan(n, DAU + lech, max(dong)[1])[3]
            if dx:
                lech += dx
                dong = self.cot_dau(n, DAU + lech) or dong
            self.lech = lech
        return [y for _, y in dong], lech

    def co_khung(self, n, cx, cy):
        return max(self.khung(n, cx + dx, cy + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1))

    def doc(self, px):
        """[(y tâm dòng, [rune], rune lan hoặc None, [(tên thưởng, số)], chắc)]"""
        n = self.net(px)
        dong, lech = self.tim_dong(n)
        x0 = DAU + lech
        ra = []
        for y in sorted(dong):
            d, i, cach, dx, dy = self.nhan(n, x0, y)
            if d < .42 or cach < .04 or self.co_khung(n, x0 + dx, y + dy) < KHUNG_O:
                continue
            ds, diem, yy = [i], [d], y + dy
            lan = 0 if self.vang(px, x0 + dx, yy) > .2 else None
            mo = False
            for k in range(1, 10):
                cx = x0 + dx + k * BUOC
                if cx + 16 > W:
                    break
                v = self.vang(px, cx, yy) > .2
                vien = self.co_khung(n, cx, yy)
                if vien < KHUNG_O and not v:
                    break
                d, i, cach, _, _ = self.nhan(n, cx, yy)
                if (d < .4 or cach < .04) and not v and vien < 40:
                    mo = True
                    break
                ds.append(i if d >= .4 and cach >= .04 else -2)       # có ô nhưng chưa chắc rune nào
                diem.append(d)
                if v:
                    lan = k
            ct = self.ct.get(tuple(ds), [])
            if not ct and mo:                       # ô cuối mờ viền: tính là có ô, để công thức phân xử
                ds.append(-2)
            if not ct and -2 in ds and ds.count(-2) <= 2:               # đoán ô chưa chắc bằng công thức duy nhất khớp phần còn lại
                hop = [r for r in self.ct if len(r) == len(ds) and all(a == b or b == -2 for a, b in zip(r, ds))]
                if len(hop) == 1:
                    ds, ct = list(hop[0]), self.ct[hop[0]]
            ra.append((yy, ds, lan, ct, min(diem)))
        return ra

def gia_dong(ct, gia, div=0):
    if not ct:
        return ""
    ds = [gia.get(ten, 0) * so for ten, so in ct if gia.get(ten)]
    if not ds:
        return "?"
    doi = div and min(ds)>=div
    if doi:
        ds = [v/div for v in ds]
    def so(v):
        return ("%.2f" % v).rstrip("0").rstrip(".") if v >= .01 else "<0.01"
    return (so(min(ds)) + "–" if min(ds) != max(ds) else "") + so(max(ds)) + (" div" if doi else " ex") + (" ?" if len(ds)<len(ct) else "")


class BangNho:
    """Đọc bảng Runeshape Combinations thẳng từ giao diện trong bộ nhớ game, theo RunecraftHelper của GameHelper:
    công thức từng dòng và chỗ của dòng trên màn hình. Không nhìn hình nên con trỏ, hiệu ứng hay vị trí lệch không ảnh hưởng."""
    DUONG = 4599537, 5254899, 5254903, 5517041, 5254897      # cờ của từng khung, từ Game UI vào tới danh sách
    HIEN, DOI = 2048, 1024

    def __init__(self, c, ma):
        self.c, self.ma, self.chuoi, self.ten = c, ma, None, {}
        self.rong, self.rong_luc = False, 0          # danh sách tìm bằng cách dò rộng; lúc được dò rộng lần nữa

    def con(self, p):
        import struct
        a,b = struct.unpack("<QQ",self.c.doc(p+16,16))
        return struct.unpack("<%dQ" % ((b-a)//8),self.c.doc(a,b-a)) if 0<b-a<=32000 and (b-a)%8==0 else ()

    def co(self, p):
        return int.from_bytes(self.c.doc(p+360,4),"little")

    def tim(self, p, i=0):
        """Chuỗi khung từ đây vào danh sách. Khung ngoài cùng phải đang hiện, khung trong thì ưu tiên cái đang hiện."""
        if i==len(self.DUONG):
            return [] if any(self.cong_thuc(q) for q in self.con(p)) else None
        ung = []
        for q in self.con(p):
            try:
                f = self.co(q) if q else 0
            except OSError:
                continue
            if f&~self.HIEN==self.DUONG[i]&~self.HIEN and (i or f&self.HIEN):
                ung.append((not f&self.HIEN,q))
        for _,q in sorted(ung,key=lambda t:t[0]):        # khung đang hiện trước
            try:
                r = self.tim(q,i+1)
            except OSError:
                continue
            if r is not None:
                return [q]+r

    def tim_rong(self, ui):
        """Cờ của khung có lúc khác (danh sách dài có thanh cuộn) nên đường quen hụt: dò mọi khung đang hiện,
        gặp dòng có mã công thức thì khung chứa nó là danh sách."""
        import time
        hang, n = [(ui,[])], 0
        while hang and n<8000:
            p,duong = hang.pop(0)
            try:
                ds = self.con(p)
            except OSError:
                continue
            for i,q in enumerate(ds[:400]):
                n += 1
                if n%300==0:
                    time.sleep(.002)                 # nhường cho radar
                try:
                    if not q or not self.co(q)&self.HIEN:
                        continue
                    if len(duong)>=3 and i<40 and self.cong_thuc(q):
                        return duong
                except OSError:
                    continue
                if len(duong)<9 and len(ds)<=400:
                    hang.append((q,duong+[q]))

    def con_do(self, ui):
        """Chuỗi khung tìm được lần trước có còn đúng không."""
        cha = ui
        for i,q in enumerate(self.chuoi):
            f = self.co(q)
            if not self.rong and f&~self.HIEN!=self.DUONG[i]&~self.HIEN or not f&self.HIEN or self.c.ptr(q+184)!=cha:
                return False
            cha = q
        return True

    def cong_thuc(self, dong):
        """(các rune, thưởng, số) của một dòng, lấy theo mã công thức."""
        try:
            p = self.c.ptr(dong+1328)
            if not p:
                return
            p = self.c.ptr(p)
            if p not in self.ten:
                try:
                    s = self.c.doc(p,128)
                except OSError:
                    s = self.c.doc(p,64)
                s = s.decode("utf-16le","ignore").split("\0")[0]
                if s not in self.ma:
                    return
                self.ten[p] = self.ma[s]
            return self.ten[p]
        except OSError:
            return

    def cho(self, p, wh, cap=0):
        """(x, y, rộng, cao) trên cửa sổ game."""
        import struct
        if p in self.nho:
            return self.nho[p]
        b = self.c.doc(p,632)
        x,y,_,_ = struct.unpack_from("<4f",b,256)
        u,v = wh[0]/2560,wh[1]/1600
        u,v = {1:(u,u),2:(v,v),3:(u,v)}.get(b[370],(1,1))
        he = struct.unpack_from("<f",b,280)[0]
        u,v = u*he,v*he
        w,h = struct.unpack_from("<ff",b,624)
        x,y = x*u,y*v
        cha = struct.unpack_from("<Q",b,184)[0]
        if cha and cap<64:
            a,d,_,_ = self.cho(cha,wh,cap+1)
            x,y = x+a,y+d
            if struct.unpack_from("<I",b,360)[0]&self.DOI or cha==self.chuoi[-3]:      # danh sách cuộn
                (a,d),(m,n) = self.cuon[cha]
                x,y = x+a*m,y+d*n
        self.nho[p] = ra = x,y,w*u,h*v
        self.cuon[p] = struct.unpack_from("<ff",b,264),(u,v)
        if not all(map(math.isfinite,ra)):
            raise OSError("Tọa độ lỗi")
        return ra

    def doc(self, wh, gan=False):
        """gan: 1 là có cột ở gần, 2 là game ghi có cột đang mở bảng, khi đó mới dò rộng. [(y giữa dòng hoặc None nếu đang cuộn khuất, mép phải, cao, (các rune, thưởng, số), mép trái)]. Bảng đóng thì None."""
        c = self.c
        ui = c.ptr(c.ptr(c.ptr(c.goc)+144)+776)
        try:
            if self.chuoi and not self.con_do(ui):
                self.chuoi = None
        except OSError:
            self.chuoi = None
        if not self.chuoi:
            import time
            self.chuoi, self.rong = self.tim(ui) if ui else None, False
            if not self.chuoi and ui and gan and time.monotonic()>=self.rong_luc:
                self.chuoi = self.tim_rong(ui)
                self.rong = bool(self.chuoi)
                self.rong_luc = time.monotonic()+(.7 if gan>1 else 3)      # dò rộng khá tốn, không thấy bảng mở thì dò thưa
        if not self.chuoi:
            return
        self.nho, self.cuon = {}, {}
        _,tren,_,cao = self.cho(self.chuoi[-3],wh)
        ra = []
        for q in self.con(self.chuoi[-1]):
            ct = self.cong_thuc(q) if q and self.co(q)&self.HIEN else None
            if ct:
                x,y,w,h = self.cho(q,wh)
                giua = y+h/2
                ra.append((round(giua) if tren<=giua<=tren+cao else None,round(x+w),round(h),ct,round(x)))
        return ra


def vet_loi(e):
    """Tên lỗi và chỗ xảy ra, không có dữ liệu riêng."""
    t = e.__traceback__
    while t and t.tb_next:
        t = t.tb_next
    return "%s %s (%s:%s)" % (type(e).__name__,str(e)[:80],t.tb_frame.f_code.co_name if t else "?",t.tb_lineno if t else "?")


class BangRune:
    """Đọc bảng từ bộ nhớ game. Chỉ khi chưa lần nào đọc được kiểu đó mới nhìn hình. Tk chỉ vẽ kết quả."""
    def __init__(self, lop, gui):
        import threading
        self.lop, self.gui = lop, gui
        self.kq = self.cu = self.cua = None
        self.nguon = ""                              # vì sao chọn dòng đó, ghi vào cache để dò lỗi
        threading.Thread(target=self.doc, daemon=True).start()
        lop.r.after(150, self.ve)

    def mo_nho(self, h):
        """Bộ đọc của riêng luồng này cho cửa sổ game h."""
        import ctypes
        from overlay import ChiSo
        u = self.lop.may.m
        pid = u.w.DWORD()
        u.u.GetWindowThreadProcessId(h,ctypes.byref(pid))
        cu = getattr(self,"nho",None)
        if cu and cu.c.pid==pid.value:
            return cu
        if cu:
            cu.c.dong()
            self.nho = None
        self.nho = BangNho(ChiSo(pid.value),self.bo.ma)
        return self.nho

    def goi_kq(self, kh, x0, x1, tren, cao_dong, ds, d, gia, tat_ca=None):
        """ds: [(y giữa dòng tính từ tren, các rune, ô vàng, [(thưởng, số)])] của các dòng đang thấy, x0 và x1 là hai mép dòng.
        Trả về (khung game, x0, x1, tren, cao dòng, [(y, giá, màu giá, viền giá, rune, màu rune, viền rune, nên chọn)], [(lời ghi, màu)])."""
        if not ds:
            return None
        goi, div = getattr(self.lop.may,"goi_rune",None), d.get("div_rune",0)
        ten, cfg = self.bo.ten+["Bait"], cau_hinh(d.get("rune_cfg"))
        chon, loi, nhan, khoa = None, [], {}, None
        if d.get("rune_chon",True):
            chon, loi, nhan, khoa = chon_bang(ds,goi,ten,gia,div,cfg,tat_ca,self.dang_mo)
        self.nguon = "chọn %s, %s" % (chon,loi[0][0] if loi else "đã cố định" if khoa is not None else "không khớp cột nào hoặc chưa có tuyến")
        tien = [sum(gia.get(m,0)*n for m,n in ct) for _,_,_,ct in ds]
        co = sorted(v for v in tien if v>0)
        giua = co and (co[len(co)//2]+co[(len(co)-1)//2])/2
        ra = []
        for (yy,_,_,ct),v in zip(ds,tien):
            r,da,manh = nhan.get(yy,("",False,False))
            ra.append((yy, gia_dong(ct,gia,div) if d.get("rune_gia",True) else "",
                       "#9a9a9a" if not v or not div or v<div else "#55ff55" if v>=1.3*giua else "#ff4040" if v<=.7*giua else "#ffff55",
                       "#ffd700" if yy==khoa else "#55ff55" if div and v>=div and v==co[-1] else "",
                       r+" (đã có)"*da, "#9a9a9a" if da or not cfg.get(r,0) else "#ffcc4d",
                       "#ffcc4d" if manh else "", yy==chon))
        return kh, x0, x1, tren, cao_dong, ra, tuple(loi)

    def dang_mo(self, tram):
        """Trạm của cột có đang mở bảng không: khi mở, game gắn vào đó một con trỏ nằm trong tệp chạy của game."""
        n = getattr(self,"nho",None)
        try:
            return bool(tram and n and 0x7ff000000000<=n.c.ptr(tram+184)<1<<47)
        except OSError:
            return False

    def ghi_so(self, kieu, loi=""):
        """cache\\bang_rune.txt: đang đọc bảng bằng cách nào và được mấy dòng, để dò lỗi."""
        import time
        nay = kieu, loi+("  "+self.nguon if self.kq else ""), len(self.kq[5]) if self.kq else 0
        if nay==getattr(self,"so_cu",None) or time.monotonic()<getattr(self,"so_luc",0):
            return
        self.so_cu, self.so_luc = nay, time.monotonic()+.5
        ds = self.so = (getattr(self,"so",[])+["%s  %s  %d dòng  %s" % (time.strftime("%H:%M:%S"),kieu,nay[2],nay[1])])[-200:]
        try:
            with open(os.path.join(HERE,"cache","bang_rune.txt"),"w",encoding="utf-8") as f:
                f.write("\n".join(ds))
        except OSError:
            pass

    @staticmethod
    def giu_dong(cu, moi):
        """Con trỏ che một dòng thì vẫn giữ dấu của dòng đó, miễn là danh sách chưa cuộn hay đổi."""
        khop = [(a, b) for a in cu for b in moi if abs(a[0]-b[0]) <= 4]
        if len(khop) < len(moi) or any(a[1] != b[1] for a, b in khop):
            return moi
        return sorted(moi+[a for a in cu if all(abs(a[0]-b[0]) > 4 for b in moi)], key=lambda t: t[0])

    def doc(self):
        import time
        m = self.lop.may
        bo = cu = None
        nho_duoc, mo_luc, hong = False, 0, 0
        ds, gia_luc, co_cot, doc_luc, hut = [], 0, -9, 0, 0
        truoc = None
        while True:
            time.sleep(.06 if nho_duoc and self.kq else .2)
            d = m.dat
            if not ((d.get("plugin") or {}).get("rune") and d.get("hien",True)):
                self.kq = cu = None
                continue
            try:
                h = m.m.truoc()
                kh = m.m.khung(h) if h else None
                if not kh:
                    self.kq = cu = None
                    continue
                gio = time.monotonic()
                if gio >= gia_luc:
                    self.gui(su="rune_gia")
                    gia_luc = gio + (600 if d.get("gia_rune") else 60)
                if not (d.get("rune_gia",True) or d.get("rune_chon",True)):
                    self.kq = cu = None
                    continue
                self.bo = bo = bo or Rune()
                gia = d.get("gia_rune",{}) if time.time()-d.get("gia_rune_luc",0)<1800 else {}
                x,y,w,cao = kh
                loi = ""
                # Radar có lúc hụt cột một nhịp, nên vừa thấy cột trong 3 giây là vẫn coi như có.
                if any(k.startswith(("rune:Monolith","rune:Remnant")) for _,_,_,k in m.diem):
                    co_cot = gio
                goi = getattr(m,"goi_rune",None)
                gan = 0 if gio-co_cot>3 else 2 if goi and len(goi)>4 and any(map(self.dang_mo,goi[4].values())) else 1
                if gio>=mo_luc:
                    try:
                        bang = self.mo_nho(h).doc((w,cao),gan)
                        hong = 0
                    except Exception as e:
                        bang, loi, hong = None, "%s %s" % (type(e).__name__,str(e)[:60]), hong+1
                        if not getattr(self,"nho",None):
                            mo_luc = gio+5
                    if bang:
                        nho_duoc = True
                        thay = [t for t in bang if t[0] is not None]
                        if thay:
                            tren = y+min(t[0]-t[2] for t in thay)
                            self.kq = self.goi_kq(kh, x+min(t[4] for t in thay), x+max(t[1] for t in thay), tren, min(t[2] for t in thay),
                                                  [(y+t[0]-tren,list(t[3][0]),None,[t[3][1:]]) for t in thay], d, gia, {t[3][0] for t in bang})
                        else:
                            self.kq = None
                        self.ghi_so("bộ nhớ","dòng đầu %s, khung game %dx%d%s" % (bang[0][:3],w,cao,
                            ", dò rộng, cờ "+" ".join(map(str,map(self.nho.co,self.nho.chuoi))) if self.nho.rong else ""))
                        continue
                    if nho_duoc:                     # đọc hụt một nhịp thì giữ dấu cũ, bảng đóng thì ẩn
                        if not 0<hong<4:
                            self.kq = None
                        self.ghi_so("bộ nhớ",loi)
                        continue
                elif nho_duoc:
                    self.kq = None
                    continue
                # Từ đây trở xuống là nhìn hình, chỉ dùng khi bộ nhớ chưa đọc được lần nào.
                if not (d.get("rune_gia",True) or d.get("rune_chon",True)) or ((d.get("rune_map",True) or d.get("rune_bom",True)) and gio-co_cot > 3):
                    self.kq = cu = None
                    continue
                x,y,w,cao = kh
                k = cao / 1440
                trai, tren = x+round(KX*k), y+round(KY*k)
                bo = bo or Rune()
                px = m.m.chup(trai, tren, round(KW*k), round(KH*k), W, H)
                if not px or bo.giay(px) < .48:
                    self.kq = cu = None
                    continue
                mau = px[::97]
                doi = H*W if not cu or cu[0] != kh else sum(abs(a-b) > 30 for a,b in zip(mau,cu[1]))
                # Đổi nhiều là cuộn hay mở bảng khác: đọc ngay. Đổi ít là con trỏ hay hiệu ứng: thỉnh thoảng mới đọc.
                # Dấu cũ vẫn hiện trong lúc đọc, đọc hụt thì thử lại chứ chưa xóa ngay.
                # Còn đang động (mở bảng, cuộn, hay là cảnh game chứ không phải bảng) thì đợi đứng yên rồi mới đọc.
                yen = truoc and sum(abs(a-b) > 30 for a,b in zip(mau,truoc)) <= 60
                truoc = mau
                if (doi > 60 and (yen or gio-doc_luc > 1.5) and (hut < 3 or gio-doc_luc > 1)
                        or doi <= 60 and gio-doc_luc > (min(5,.4*2**hut) if hut else 1.5) and (hut or cu[1] != mau)):
                    moi = [(yy,r,v,ct) for yy,r,v,ct,_ in bo.doc(px) if ct]
                    if not cu or cu[0] != kh:
                        ds = []
                    hut = 0 if moi else hut+1
                    if moi:
                        ds = moi if doi > 60 else self.giu_dong(ds,moi)
                    elif hut > 1:
                        ds = []
                    cu, doc_luc = (kh, mau), time.monotonic()
                self.kq = self.goi_kq(kh, trai, trai+round(680*k), tren, round(62*k), [(round(yy*KH*k/H),r,v,ct) for yy,r,v,ct in ds], d, gia)
                if not ds and hut>=3 and gio-co_cot<=3:      # nói ra, đừng im lặng
                    self.kq = kh, trai, trai+round(680*k), tren, round(62*k), [], (("Chưa đọc được bảng này","#ffb060"),)
                self.ghi_so("nhìn hình",loi)
            except Exception as e:                   # lỗi lạ thì ghi lại rồi đọc tiếp, không để cả phần này tắt ngầm
                self.kq = cu = None
                if not isinstance(e,OSError):
                    self.ghi_so("lỗi",vet_loi(e))

    def ve(self):
        m, tk = self.lop.may, self.lop.tk
        try:
            q = self.kq
            h = m.m.truoc() if q else None
            if not h or m.m.khung(h) != q[0] or not (m.dat.get("plugin") or {}).get("rune"):
                if self.cu:
                    self.cua.withdraw()
                    self.cu = None
                return
            if self.cu == q:
                return
            _, x0,x1,y,h,ds,loi = q
            if not self.cua:
                c = self.cua = tk.Toplevel(self.lop.r, bg="#010203")
                c.withdraw()
                c.overrideredirect(True)
                c.attributes("-topmost", True, "-transparentcolor", "#010203")
                self.cv = tk.Canvas(c, bg="#010203", highlightthickness=0, bd=0)
                self.cv.pack(fill="both",expand=True)
                c.update_idletasks()
                u, p = m.m.u, self.lop.chinh.kieu_cua(c)
                u.SetWindowLongW(p,-20,u.GetWindowLongW(p,-20)|0x20)
            co = max(12,min(30,round(h*.42)))
            le = min(co*5,max(0,x0-q[0][0]))         # chỗ cho chữ CHỌN bên trái dòng
            day = (ds[-1][0] if ds else h)+h
            self.cua.geometry(f"{le+x1-x0+co*16}x{day+co*6}{x0-le:+d}{y:+d}")
            self.to(self.cv,le,le+x1-x0,h,co,day,ds,loi)
            self.cua.deiconify()
            self.cu = q
        finally:
            self.lop.r.after(60 if self.kq else 110,self.ve)

    @staticmethod
    def to(cv, x0, x1, h, co, day, ds, loi):
        """Như bảng của RunecraftHelper: giá nằm sát mép phải trong dòng, giá cao nhất viền xanh, rune lan ra ở ngay bên phải,
        dòng nên chọn có khung xanh lá và chữ CHỌN, lý do nằm dưới các dòng."""
        cv.delete("all")
        to_gia = max(12,min(40,round(h*.42)))
        def nhan(x, y, chu, mau, neo, co, vien="", nen="#101010", le=4):
            i = cv.create_text(x, y, text=chu, anchor=neo, fill=mau, font=("Segoe UI",-co,"bold"))
            a,b,c,e = cv.bbox(i)
            cv.tag_lower(cv.create_rectangle(a-le,b-1,c+le,e+1,fill=nen,outline=vien or nen,width=2 if vien else 1),i)
            return i,a,c
        for yy,gia,mau_gia,vien_gia,rune,mau_rune,vien_rune,chon in ds:
            o = h//2
            if chon:
                cv.create_rectangle(x0-3,yy-o-3,x1+3,yy+o+3,outline="#60ff60",width=4)
            if gia:
                nhan(x1-6,yy,gia,mau_gia,"e",to_gia,vien_gia)
            phai = x1+12
            if rune:
                i,_,c = nhan(x1+12,yy,rune,mau_rune,"w",to_gia,vien_rune or (vien_gia if not gia else ""))
                phai = c+12
            if chon:
                i = cv.create_text(0,0,text="CHỌN",font=("Segoe UI",-co,"bold"))
                a,_,c,_ = cv.bbox(i)
                cv.delete(i)
                # Sát mép màn hình thì viết ra bên phải dòng, không che các rune ở đầu dòng.
                trai = x0-12-(c-a)>=6
                nhan(x0-12 if trai else phai,yy,"CHỌN","#60ff60","e" if trai else "w",co,"","#104010")
        y = (ds[-1][0]+h//2 if ds else h)+10+co*2//3
        for t,mau in loi:
            nhan(x0+6,y,t,mau,"w",co,"","#0a0a0a",5)
            y += round(co*1.35)+7


def loai_moc(ten):
    if "Expedition2Encounter" in ten:
        return "Monolith"
    if "HeathHenge" in ten:
        return "Henge"
    if "Expedition" not in ten:
        return
    if ten.endswith("ExpeditionExplosive"):
        return "Placed"
    if ten.endswith("ExpeditionDetonator"):
        return "Detonator"
    if "Monolith" in ten or "Runecraft" in ten or "Runeshape" in ten:
        return "Monolith"
    if "ExpeditionMarker" in ten:
        return "Marker"
    if "Chest" in ten:
        return "Chest"
    if "Relic" in ten or "Remnant" in ten:
        return "Remnant"


class Monolith:
    def __init__(self):
        with open(os.path.join(HERE, "tui_rune.json"), encoding="utf8") as f:
            d = json.load(f)
        self.ten = d["ten"] + ["Bait"]
        self.ct = list(zip(d["ct"], d["cap_rune"]))
        self.ma = {m:(tuple(r),mon,sl) for m,(r,mon,sl,_) in zip(d.get("ma",()),d["ct"])}
        self.phu = {(r,p-1,n):cap for r,p,n,cap in d["o_rune"]}

    @staticmethod
    def doc(c, sm, e, vang=None, cho=None):
        import struct
        if not sm:
            return
        a,b = struct.unpack("<QQ",c.doc(sm+32,16))
        if not 0<b-a<=2048 or (b-a)%8:
            return
        for (p,) in struct.iter_unpack("<Q",c.doc(a,b-a)):
            if not p:
                continue
            try:
                tram = c.ptr(p)-160
                if tram<=0 or c.ptr(tram+16)!=e:
                    continue
                hang,nhom,so,vt = struct.unpack("<QQii",c.doc(tram+40,24))
                if not 1<=so<=16:
                    return
                if cho is not None:
                    cho.append(tram)
                if vang is not None:
                    try:
                        l,h = struct.unpack("<QQ",c.doc(tram+64,16))
                        if l and 0<h-l<=64 and (h-l)%4==0:
                            vang.extend(i for (i,) in struct.iter_unpack("<i",c.doc(l,h-l)) if 0<=i<so)
                    except (OSError,struct.error,KeyError):
                        pass
                if not hang:
                    return so,None,-1
                delta = hang-c.ptr(c.ptr(nhom+40))
                if 0<=delta<34*124 and delta%124==0 and 0<=vt<so:
                    return so,delta//124,vt
            except OSError:
                continue

    def da_quay(self, c, sm, tram):
        """Cột đã dùng Liquid Verisium thì rune cố định, không chọn được nữa. Trả về (đã quay chưa, dòng đang có)."""
        if not da_bam_no(c,sm,b"is_rerolled"):
            return False,None
        return True,self.dang_chon(c,tram)

    def dang_chon(self, c, tram):
        """Dòng người chơi đã bấm chọn ở cột này, chưa chọn thì None."""
        try:
            p = c.ptr(tram+96)
            p = p and c.ptr(p)
            if p:
                try:
                    s = c.doc(p,128)
                except OSError:
                    s = c.doc(p,64)
                return self.ma.get(s.decode("utf-16le","ignore").split("\0")[0])
        except OSError:
            pass

    def lua_chon(self,tt,cap,vang):
        so,r,vt = tt
        ra = {}
        for (runes,mon,sl,_),(thap,cao) in self.ct:
            n = len(runes)
            if n>so or (cap and cao and not thap<=cap<=cao):
                continue
            if r is not None:
                if vt>=n or runes[vt]!=(-1 if r==33 else r):
                    continue
                if n<so:
                    muc = self.phu.get((r,vt,n))
                    if muc is None or (cap and cap<muc):
                        continue
            for i in vang:
                if i<n:
                    ra.setdefault(self.ten[runes[i]],mon)
        return ra

    def cong_thuc(self,tt,cap):
        """Mọi dòng mà bảng Runeshape của cột này có thể đưa ra: [(các rune, thưởng, số lượng)]."""
        so,r,vt = tt
        ra = []
        for (runes,mon,sl,_),(thap,cao) in self.ct:
            n = len(runes)
            if n>so or (cap and cao and not thap<=cap<=cao):
                continue
            if r is not None:
                if vt>=n or runes[vt]!=(-1 if r==33 else r):
                    continue
                if n<so:
                    muc = self.phu.get((r,vt,n))
                    if muc is None or (cap and cap<muc):
                        continue
            ra.append((tuple(runes),mon,sl))
        return ra

    def thuong(self, tt, cap, gia, div, chi_tiet=False):
        """Thưởng đắt nhất từ 1 divine mà cột này có thể ra, tính cả số lượng và mọi loại thưởng (cả Divine Orb)."""
        if not tt or not div or div<=0:
            return ""
        so,r,vt = tt
        if r is None:
            return ""
        ds = []
        for (runes,mon,sl,_),(thap,cao) in self.ct:
            if (gia.get(mon) or 0)*sl<div:
                continue
            n = len(runes)
            if n>so or (cap and cao and not thap<=cap<=cao):
                continue
            if r is not None:
                if vt>=n or runes[vt] != (-1 if r==33 else r):
                    continue
                if n<so:
                    muc = self.phu.get((r,vt,n))
                    if muc is None or (cap and cap<muc):
                        continue
            ds.append((gia[mon]*sl,mon))
        if not ds:
            return ""
        v,mon = max(ds)
        if chi_tiet:
            return mon,v/div,so,self.ten[r]
        return mon+" • "+("%.2f" % (v/div)).rstrip("0").rstrip(".")+" div"


def so_quy(runes, cfg):
    """Dòng này có mấy rune đẹp, rồi tổng điểm của chúng. Bảng Điểm rune là nơi duy nhất quyết định rune nào đẹp."""
    d = [v for r in set(runes) if (v:=cfg.get(r,0))>=nguong_dep(cfg)]
    return len(d),sum(d)


def rune_vang(runes,vang,ten,cfg):
    """Rune mạnh nhất nằm ở ô vàng của một dòng: cái sẽ lan sang mọi cột nổ sau. Không có thì None."""
    return max((ten[runes[i]] for i in vang if i<len(runes)),key=lambda r:cfg.get(r,0),default=None)


def khoa_dong(runes,d,ten,cfg):
    """Thứ tự người dùng chốt cho các dòng cùng lan một rune, hoặc cùng không lan được rune đẹp nào: nhiều đợt quái nhất,
    bằng nhau thì nhiều rune đẹp nhất, vẫn bằng thì thưởng (d, từ 1 divine, dưới mức đó là 0), cuối cùng tới điểm rune."""
    n,quy = so_quy([ten[x] for x in runes if x is not None],cfg)
    return len(runes),n,d,quy,sum(cfg.get(ten[x],0) for x in set(runes) if x is not None)


def chon_hai(ds,vang,ten,gia,div,cfg,rune=None):
    """Hai dòng đáng bấm trong bảng Runeshape Combinations: (thưởng cao nhất, dòng nên chọn), thiếu thì None.
    rune đẹp: chỉ xét các dòng lan ra rune này. Không thì xét mọi dòng, và "vi" ghi dòng ấy thắng nhờ đâu.
    Cả hai đều xếp theo khoa_dong."""
    cao = dep = None
    nguong = nguong_dep(cfg)
    ngon = rune is not None and cfg.get(rune,0)>=nguong
    hang = []
    for runes,mon,sl in ds:
        d = gia.get(mon,0)*sl
        d = d if div and d>=div else 0
        v = rune_vang(runes,vang,ten,cfg)
        c = {"runes":runes,"mon":mon,"sl":sl,"rune":v if cfg.get(v,0)>=nguong else None,"div":d/div if div and div>0 else 0}
        if d>0 and (not cao or (d,len(runes),runes)>cao[0]):
            cao = (d,len(runes),runes),c
        khoa = (*khoa_dong(runes,d,ten,cfg),runes)
        if not ngon or v==rune:
            hang.append(khoa)
            if not dep or khoa>dep[0]:
                dep = khoa,c
    if dep and not ngon:
        dai, n, d, *_ = dep[0]
        bang = [k for k in hang if k[0]==dai]
        vi = loi_dong(dai,n)
        if len(hang)>1:
            vi += ", nhiều đợt nhất" if len(bang)==1 else ", nhiều rune đẹp nhất" if sum(k[1]==n for k in bang)==1 else \
                  ", thưởng cao nhất" if d>0 and sum(k[1:3]==(n,d) for k in bang)==1 else ""
        dep[1]["vi"] = KHONG_LAN+vi
    return cao and cao[1],dep and dep[1]


KHONG_LAN = "Không có rune đẹp mới để lan: "


def loi_dong(dai, n):
    return "%d đợt quái, %s" % (dai,"%d rune đẹp" % n if n else "không có rune đẹp")


def nguong_dep(cfg):
    """Rune từ mấy điểm là rune đẹp."""
    return max(1,cfg.get("nguong",25))


def rune_manh(ds,vang,ten,cfg):
    """Chưa có tuyến: rune mạnh nhất cột này lan ra được, bằng điểm thì theo dòng dài hơn."""
    ra = max(((cfg.get(r,0),len(d[0]),r) for d in ds for r in [rune_vang(d[0],vang,ten,cfg)] if r),default=(0,0,None))
    return ra[2] if ra[0]>0 else None


class Chuoi:
    """Mỗi cột nên lan rune nào, tính như ExpSmallCharge của RunecraftHelper: rune nên lấy sớm vì nó nhân vào mọi đợt quái sau,
    cột cuối thì cần dòng dài."""
    TRONG = 5, (), False                             # cột chưa đọc được

    def __init__(self, cot, khoa, ten, cfg, o=None, thay=None):
        """cot: {tọa độ: (vị trí rune vàng, các dòng)}, khoa: các cột đã cố định, o: {tọa độ: số ô},
        thay: {tọa độ: rune của dòng sẽ bấm khi cột không lan được rune đẹp nào}. Cột có trong đó thì lan được rune đẹp là lan."""
        self.thay, self.dep = thay or {}, nguong_dep(cfg)/100
        self.cot, self.manh = {}, 1+cfg.get("cong",50)/100
        giu = set()
        for p,(v,ds) in cot.items():
            dai = {}
            for r,_,_ in ds:
                x = rune_vang(r,v,ten,cfg)
                if x:
                    dai[x] = max(len(r),dai.get(x,0))
            du = max([1]+[len(r) for r,_,_ in ds]+([] if p in khoa else [(o or {}).get(p,0)]))
            self.cot[p] = du,[(r,dai[r],cfg.get(r,0)/100) for r in sorted(dai,key=ten.index) if cfg.get(r,0)>0],p in khoa
            if p in khoa:
                giu |= dai.keys()
        self.giu = giu                               # rune của cột đã cố định: cột khác lan cái khác

    def dot(self, p):
        return self.cot.get(p,self.TRONG)[0]

    def no(self, tt, cot, lay):
        """Một quả nổ trúng các cột này. Các cột nổ cùng một quả không lan sang nhau."""
        lan,them,lai,manh = tt
        truoc, sau = them, lai
        for p in cot:
            du,rune,khoa = self.cot.get(p,self.TRONG)
            con = max(0,sau-du)
            tot, chon, tang, diem = du*(1+truoc), None, 0, {}
            if p in self.thay:                       # chọn dòng: có rune đẹp để lan thì luôn lan, không so với dòng dài
                tot = -1
            for r,n,d in rune:
                if r in lan or not khoa and r in self.giu or p in self.thay and d<self.dep:
                    continue
                n = min(du,n)
                diem[r] = d
                d *= self.manh if manh else 1
                dang = n*(1+truoc+d)+con*.7*(d+(.1*min(5,con//5) if r=="Power" else 0))
                if dang>tot:
                    tot, chon, tang = dang,r,d
            if p in self.thay and diem.get(chon,0)<self.dep:    # không lan rune đẹp: rune lan ra là của dòng thay thế
                chon = self.thay[p] if self.thay[p] in {r for r,_,_ in rune}-lan else None
                tang = next((d for r,_,d in rune if r==chon),0)*(self.manh if manh else 1)
            if chon:
                lan = lan|{chon}
                them += tang
                manh = manh or chon=="Power"
            lai -= du
            lay[p] = chon
        return lan,them,lai,manh

    def di(self, chuoi, no):
        """Cho nổ lần lượt từng tọa độ. Trả về {tọa độ cột: (quả thứ mấy, rune nên lan)}."""
        con, lay = set(self.cot), {}
        tt = frozenset(),0.,sum(map(self.dot,con)),False
        for i,t in enumerate(chuoi,1):
            c = sorted(p for p in con if math.dist(t[:2],p)*.092<=no+.001)
            con.difference_update(c)
            o = {}
            tt = self.no(tt,c,o)
            lay.update({p:(i,x) for p,x in o.items()})
        return lay


class Party:
    """Mục tiêu của chế độ Đi party, dùng chung cho đường nối và dòng CHỌN: tổng mọi đợt quái của cả bãi,
    mỗi đợt nhân với các rune đang có trong đợt đó. Trong một cột, mỗi đợt thêm một rune của dòng theo thứ tự trái sang phải.
    Rune ở ô vàng lan sang mọi cột nổ sau, cùng một rune không cộng dồn, Power làm các rune khác mạnh thêm.
    Chỉ rune đẹp mới được tính là lan. Cột có dòng lan được rune đẹp mới thì luôn chọn trong các dòng đó, dòng nào thì tùy cả bãi.
    Không có, hoặc không còn cột nào nổ sau, thì chọn theo khoa_dong: nhiều đợt quái, rồi nhiều rune đẹp, rồi thưởng."""
    def __init__(self, tram, ct, ten, gia, div, cfg):
        """tram: {tọa độ: (số ô, {rune vàng: thưởng})}, ct: {tọa độ: (vị trí rune vàng, các dòng)}, cột có ct thì theo ct."""
        self.diem = {r:v/100 for r,v in cfg.items() if r in DIEM_RUNE and v>=nguong_dep(cfg)}
        self.them = 1+cfg.get("cong",50)/100
        self.dong, self.nho, self.nho_buoc, self.khoa = {}, {}, {}, {}
        for p,(o,lua) in (tram or {}).items():
            self.dong[p] = [(((r,)+(None,)*(o-1)),r if r in self.diem else None,0) for r in lua] or [((None,)*o,None,0)]
        for p,(vang,ds) in (ct or {}).items():
            if ds:
                self.dong[p] = [(tuple(ten[x] for x in r),v if (v:=rune_vang(r,vang,ten,cfg)) in self.diem else None,
                                 min(1000,x) if div and div>0 and (x:=gia.get(mon,0)*sl/div)>=1 else 0) for r,mon,sl in ds]
                self.khoa[p] = [khoa_dong(r,x[2],ten,cfg) for (r,_,_),x in zip(ds,self.dong[p])]
        self.dai = {p:max(len(r) for r,_,_ in ds) for p,ds in self.dong.items()}

    def dot(self, p):
        return self.dai.get(p,5)

    def suc(self, lan):
        s = sum(self.diem[r] for r in lan)
        m = self.diem.get("Power",0) if "Power" in lan else 0
        return m+(s-m)*(self.them if m else 1)

    def lua(self, p, lan, da=None):
        """Các dòng đáng xét khi những rune này đã lan tới: [(điểm, các rune đã lan sau đó, số thứ tự dòng)].
        da: các rune không cần lan nữa, kể cả từ cột nổ cùng quả. True là sau quả này không còn cột nào."""
        da = lan if da is None else da
        ra = self.nho.get((p,lan,da))
        if ra is None:
            khoa = self.khoa.get(p)
            tot = {}
            for i,(runes,vang,_) in enumerate(self.dong.get(p) or [((None,)*5,None,0)]):
                v = vang if vang and da is not True and vang not in da else None
                k = khoa[i] if khoa else (len(runes),)
                if v not in tot or k>tot[v][0]:
                    tot[v] = k,i
            if len(tot)>1:
                tot.pop(None,None)
            ra = []
            for vang,(_,i) in tot.items():
                runes,_,tien = (self.dong.get(p) or [((None,)*5,None,0)])[i]
                co, v, s = lan, tien*1e-6, self.suc(lan)
                for r in runes:
                    if r in self.diem and r not in co:
                        co = co|{r}
                        s = self.suc(co)
                    v += 1+s
                ra.append((v,lan|{vang} if vang else lan,i))
            ra.sort(key=lambda e:-e[0])
            self.nho[p,lan,da] = ra
        return ra

    def no(self, tia, cot, con, giu=6):
        """Một quả nổ trúng các cột này, chúng không lan sang nhau. tia: ((điểm, rune đã lan, các dòng đã chọn), ...).
        con: còn khoảng bao nhiêu đợt quái nổ sau. Giữ lại vài cách chọn hứa hẹn nhất."""
        khoa = tia,cot,con,giu
        ra = self.nho_buoc.get(khoa)
        if ra is None:
            gop = {}
            for v,lan,duong in tia:
                ds = [(v,lan,duong)]
                for p in cot:
                    ds = [(a+x,b|sau,d+((p,i),)) for a,b,d in ds for x,sau,i in self.lua(p,lan,b if con>0 else True)]
                    if len(ds)>giu*4:
                        ds = sorted(ds,key=lambda e:-e[0]-self.suc(e[1])*con)[:giu*4]
                for e in ds:
                    if e[1] not in gop or e[0]>gop[e[1]][0]:
                        gop[e[1]] = e
            ra = self.nho_buoc[khoa] = tuple(sorted(gop.values(),key=lambda e:(-e[0]-self.suc(e[1])*con,-e[0]))[:giu])
        return ra


def chon_party(chuoi,cot,no,ten,gia,div,cfg,o=None):
    """Dòng nên bấm ở mỗi cột để cả chuỗi được nhiều đợt quái mang rune đẹp nhất. Trả về như chon_chuoi."""
    P = Party({p:(n,{}) for p,n in (o or {}).items()},cot,ten,gia,div,cfg)
    con, nhom = set(cot), []
    for i,t in enumerate(chuoi,1):
        c = tuple(sorted(p for p in con if math.dist(t[:2],p)*.092<=no+.001 and cot[p][1]))
        con.difference_update(c)
        if c:
            nhom.append((i,c))
    tia = (0,frozenset(),()),
    sau = [0]
    for _,c in reversed(nhom):
        sau.append(sau[-1]+sum(map(P.dot,c)))
    sau = sau[-2::-1]
    for (_,c),s in zip(nhom,sau):
        tia = P.no(tia,c,s,120)
    chon = dict(max(tia,key=lambda e:e[0])[2])
    so = {i:sum(len(cot[p][1][chon[p]][0]) for p in c) for i,c in nhom}
    ra, lan = {}, frozenset()
    nguong = nguong_dep(cfg)
    for i,c in nhom:
        moi = set()
        for p in c:
            vang,ds = cot[p][:2]
            runes,mon,sl = ds[chon[p]]
            v = rune_vang(runes,vang,ten,cfg)
            v = v if cfg.get(v,0)>=nguong else None
            dep = {"runes":runes,"mon":mon,"sl":sl,"rune":v,"lan":v if v not in lan and v not in moi else None,
                   "div":gia.get(mon,0)*sl/div if div and div>0 else 0}
            n = sum(x for j,x in so.items() if j>i)
            loi = loi_dong(len(runes),khoa_dong(runes,0,ten,cfg)[1])
            if not v and n:
                loi = KHONG_LAN+loi
            if dep["lan"] and n:
                loi += ", lan %s cho %d đợt sau" % (v,n)
            elif lan:
                loi += ", hưởng %d rune đã lan" % len(lan)
            dep["vi"] = loi
            ra[p] = i,chon_hai(ds,vang,ten,gia,div,cfg)[0],dep,lan
            if dep["lan"]:
                moi.add(v)
        lan |= moi
    return ra


def chon_mot(ds,vang,ten,gia,div,cfg):
    """Dòng nên bấm khi chưa có tuyến."""
    if not ds or cfg.get("mode")!=3:
        return chon_hai(ds,vang,ten,gia,div,cfg,rune_manh(ds,vang,ten,cfg))[1]
    i = Party(None,{0:(vang,ds)},ten,gia,div,cfg).no(((0,frozenset(),()),),(0,),20)[0][2][0][1]     # coi như còn chừng 20 đợt nổ sau
    runes,mon,sl = ds[i]
    v = rune_vang(runes,vang,ten,cfg)
    v = v if cfg.get(v,0)>=nguong_dep(cfg) else None
    loi = loi_dong(len(runes),khoa_dong(runes,0,ten,cfg)[1])
    return {"runes":runes,"mon":mon,"sl":sl,"rune":v,"div":0,"vi":loi+", lan "+v if v else KHONG_LAN+loi}


def chon_chuoi(chuoi,cot,no,ten,gia,div,cfg,khoa=(),o=None):
    """Mỗi cột nên lan rune nào, theo đúng thứ tự nổ. chuoi: tọa độ từng quả.
    Trả về {tọa độ: (quả thứ mấy, dòng thưởng cao, dòng nên chọn, các rune cột khác đã lan trước)}."""
    if cfg.get("mode")==3:
        return chon_party(chuoi,cot,no,ten,gia,div,cfg,o)
    thay = {p:c["rune"] for p,(v,ds) in cot.items() for c in chon_hai(ds,v,ten,gia,div,cfg)[1:] if c}
    lay = Chuoi(cot,khoa,ten,cfg,o,thay).di(chuoi,no)
    ra = {}
    for p,(i,rune) in lay.items():
        cao,dep = chon_hai(cot[p][1],cot[p][0],ten,gia,div,cfg,rune)
        if dep:
            dep["lan"] = rune                        # None: dòng này không lan thêm rune mới
            ra[p] = i,cao,dep,frozenset(r for q,(j,r) in lay.items() if q!=p and r and (j<i or j==i and r!=rune))
    return ra


def mau_rune(r, cfg):
    d = cfg.get(r,0)
    return "#ffc833" if d>=75 else "#d880ff" if d>=50 else "#e0e0e0"


def cot_mo(goi, thay, du, mo=None):
    """Bảng đang mở là của cột nào. thay: bộ rune các dòng, du: thay đã gồm cả dòng cuộn khuất.
    mo(địa chỉ trạm): game có ghi trạm này đang mở bảng không; không có thì lấy cột khớp các dòng, gần người chơi nhất."""
    x,y,cot,*them = goi
    trung = {p:len(thay&{r for r,_,_ in ds}) for p,(_,ds,*_) in cot.items()}
    nhieu = max(trung.values(),default=0)
    if mo and them:
        dang = [p for p,n in trung.items() if n and mo(them[1].get(p))]
        if len(dang)==1:
            return dang[0]
    hop = [p for p,n in trung.items() if n==nhieu and n>=(.8*len(thay) if du else len(thay)) and n]
    return min(hop,key=lambda p:math.dist(p,(x,y)),default=None)


def chon_bang(dong,goi,ten,gia,div,cfg,tat_ca=None,mo=None):
    """dong: [(y, các rune, vị trí vàng, [(thưởng, số)])] đọc từ bảng đang mở.
    goi: (x, y, {tọa độ: (vị trí vàng, các dòng, lựa chọn theo tuyến)}, các cột đã cố định, ...).
    Trả về (y dòng nên chọn, [(lời ghi, màu)], {y: (rune lan ra, đã có rồi, mạnh nhất)}, y dòng đã cố định)."""
    goi = goi or (0,0,{})
    p = cot_mo(goi,tat_ca or {tuple(d[1]) for d in dong},bool(tat_ca),mo)
    loi, da, dep, khoa = [], frozenset(), None, None
    y_cua = lambda r: next((d[0] for d in dong if tuple(d[1])==tuple(r)),None)
    if p is not None:
        vang,ds,c,*ct = goi[2][p]
        co_dinh = len(goi)>3 and p in goi[3]
        toi = not c and any(v[2] for v in goi[2].values())
        if c:
            dep = c[2]
            da = c[3] if len(c)>3 else da
        else:
            dep = chon_mot(ds,vang,ten,gia,div,cfg)
        if toi:
            loi.append(("Tuyến không tới cột này, chọn dòng nào cũng được","#909090"))
        elif co_dinh:
            khoa = y_cua(ct[0]) if ct and ct[0] else None
        elif dep:
            n, lan = len(dep["runes"]), dep.get("lan",dep["rune"])
            loi.append((("Quả %d: " % c[0] if c else "")+(dep["vi"] if "vi" in dep else
                        "%d đợt quái, lan %s sang các cột nổ sau" % (n,lan) if c else "%d đợt quái, rune đẹp %s" % (n,lan)),
                        mau_rune(lan,cfg)))
        if co_dinh:
            dep = None                               # đã dùng Liquid Verisium: không còn gì để chọn
    else:                                            # không đọc được cột: chọn theo các dòng đang thấy
        vang = [v for v in {d[2] for d in dong} if v is not None]
        ds = [(tuple(r),mon,sl) for _,r,_,ct in dong for mon,sl in ct]
        dep = chon_mot(ds,vang,ten,gia,div,cfg)
        if dep and "vi" in dep:
            loi.append((dep["vi"],mau_rune(dep["rune"],cfg)))
    y = y_cua(dep["runes"]) if dep else None
    if dep and y is None:
        loi.append(("Cuộn bảng: %dx %s" % (dep["sl"],dep["mon"]),"#60ff60"))
    co = {}
    for d in dong:
        r = rune_vang(d[1],vang,ten,cfg)
        if r:
            co[d[0]] = r,r in da
    tot = max((cfg.get(r,0) for r,x in co.values() if not x),default=0)
    return y,loi,{k:(r,x,not x and nguong_dep(cfg)<=tot==cfg.get(r,0)) for k,(r,x) in co.items()},khoa


class DiaHinh:
    """Từ điểm này kéo dây tới điểm kia có được không, tính theo quãng đường đi bộ vòng qua tường như RunecraftHelper."""
    NHIEU = 30           # số lần dò đường dài tối đa cho một lần tính tuyến

    def __init__(self, luoi, day, B=3):
        self.B, self.luoi, self.tho = B, luoi, None
        self.di, self.day, self.nut, self.vung_gan, self.vung_xa, self.nho, self.ke = luoi.di_duoc, day, {}, {}, {}, {}, {}
        self.lan_do, self.dem_gan = 0, {}

    def toi(self, a, b, tran):
        """Quãng đường từ nút a tới nút b, None nếu dài hơn tran."""
        import heapq
        hang, gia, xong, ke = [(math.dist(a,b),0,a)], {a:0}, set(), self.ke
        while hang:
            _,g,p = heapq.heappop(hang)
            if p==b:
                return g
            if p in xong:
                continue
            xong.add(p)
            for q,d in ke.get(p) or self.canh(p):
                d += g
                if q not in xong and d<gia.get(q,1e9):
                    f = d+math.dist(q,b)
                    if f<=tran+.01:
                        gia[q] = d
                        heapq.heappush(hang,(f,d,q))

    def o(self, p):
        """Nút lưới thưa gần điểm này nhất mà đứng được. None nếu quanh đó toàn tường."""
        x,y = round(p[0]*.092),round(p[1]*.092)
        if (x,y) not in self.nut:
            B, ra = self.B, None
            for r in (B,2*B,24):
                u,v = round(x/B)*B,round(y/B)*B
                ds = [((i-x)**2+(j-y)**2,(i,j)) for i in range(u-r,u+r+1,B) for j in range(v-r,v+r+1,B) if self.di(i,j)]
                thay = [d for d in ds if self.thang((x,y),d[1])]
                if thay or ds and r==24:
                    ra = min(thay or ds)[1]
                    break
            self.nut[x,y] = ra
        return self.nut[x,y]

    def thang(self, a, b):
        """Đi thẳng từ ô a tới ô b không vướng tường. Ô đầu được bỏ qua vì kíp nổ hay đứng trên ô chặn."""
        x,y = a
        u,v = b
        dx,dy,i,j = abs(u-x),abs(v-y),1 if u>x else -1,1 if v>y else -1
        e, di = dx-dy, self.di
        while (x,y)!=(u,v):
            f = 2*e
            if f>-dy:
                e -= dy
                x += i
            if f<dx:
                e += dx
                y += j
            if not di(x,y):
                return False
        return True

    def canh(self, p):
        """Các nút kề đi tới được, chỉ dò địa hình một lần cho mỗi nút."""
        B, di = self.B, self.di
        x,y = p
        ra = self.ke[p] = [((x+B*i,y+B*j),B*(1.4143 if i and j else 1)) for i,j in
            ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1))
            if all([di(x+k*i,y+k*j) for k in range(1,B+1)]) and (not (i and j) or di(x+i,y) and di(x,y+j))]
        return ra

    def lan(self, goc, tran):
        """{nút: (quãng đường, nút trước)} quanh goc trong tầm tran."""
        import heapq, time
        xong, hang, gia, ke = {}, [(0,goc,None)], {goc:0}, self.ke
        while hang:
            g,p,cha = heapq.heappop(hang)
            if p in xong:
                continue
            xong[p] = g,cha
            if len(xong)%2000==0:
                time.sleep(.001)
            for q,d in ke.get(p) or self.canh(p):
                d += g
                if d<=tran and q not in xong and d<gia.get(q,1e9):
                    gia[q] = d
                    heapq.heappush(hang,(d,q,p))
        return xong

    def duoc(self, a, b):
        """a, b theo tọa độ thế giới."""
        p,q = (round(a[0]*.092),round(a[1]*.092)),(round(b[0]*.092),round(b[1]*.092))
        if math.dist(p,q)>self.day+1:
            return False
        if (p,q) not in self.nho:
            ok = self.thang(p,q)
            if not ok:
                s,t = self.o(a),self.o(b)
                if s and t:
                    if s not in self.vung_gan and t in self.vung_gan:      # đi về như nhau, dùng lại lần dò từ đầu kia
                        g = self.vung_gan[t].get(s)
                        ok = bool(g) and g[0]+math.dist(t,q)<=self.day
                    else:
                        self.dem_gan[s] = n = self.dem_gan.get(s,0)+1
                        if s not in self.vung_gan and n<4:      # ít khi hỏi tới: chỉ dò về phía đích
                            g = self.toi(s,t,self.day)
                        else:
                            if s not in self.vung_gan:
                                self.vung_gan[s] = self.lan(s,self.day)
                            g = (self.vung_gan[s].get(t) or (None,))[0]
                        ok = g is not None and g+math.dist(t,q)<=self.day
            self.nho[p,q] = ok
        return self.nho[p,q]

    def duong(self, a, b, tran):
        """Đường đi bộ từ a tới b, [(x, y)] theo tọa độ thế giới. Rỗng nếu không tới được trong quãng đường tran."""
        if self.tho is None:                     # đường dài dò trên lưới thưa gấp đôi cho nhanh
            self.tho = DiaHinh(self.luoi,self.day,6)
        s,t = self.tho.o(a),self.tho.o(b)
        if not s or not t:
            return []
        # Đường hai chiều như nhau, nên dùng lại lần dò từ đầu kia nếu đã có.
        for u,v,nguoc in ((s,t,True),(t,s,False)):
            ds = self.vung_xa.get(u,(0,{}))[1]
            if v in ds:
                break
        else:
            if self.vung_xa.get(s,(0,))[0]>=tran or self.vung_xa.get(t,(0,))[0]>=tran or self.lan_do>=self.NHIEU:
                return []
            self.lan_do += 1
            ds, v, nguoc = self.tho.lan(s,tran), t, True
            self.vung_xa[s] = tran,ds
        ra = []
        while v in ds:
            ra.append((v[0]/.092,v[1]/.092))
            v = ds[v][1]
        return ra[::-1] if nguoc else ra


def ve_nhan(cv, ds, w, h, lon, tranh=()):
    """Nhãn ở từng cột: bản đồ lớn ghi số quả, rune và giá từ 1 divine; minimap chỉ có chấm vàng và giá, ngoài tầm thì bám mép.
    Giá là chữ đen trên nền vàng cho dễ thấy. Nhãn nằm trên chấm, vì GameHelper ghi giá của nó ngay dưới chấm.
    ds: [(x, y, chữ, màu, giá)]."""
    o = [(a-9,b-9,a+9,b+9) for a,b in tranh]           # né số thứ tự của từng quả
    for x,y,ten,mau,gia in ds:
        if not lon:
            if not gia:
                continue
            ten, mau, x, y = "", "#ffe500", max(4,min(w-4,x)), max(4,min(h-4,y))
        ma = []
        for t,m in ((ten,mau),(gia,"#101010")):
            if t:
                ma.append(cv.create_text(0,0,text=t,anchor="nw",fill=m,font=("Segoe UI",-12,"bold"),tags="tuyen_rune"))
        if not ma:
            continue
        cv.create_oval(x-4,y-4,x+4,y+4,fill=mau,outline="",tags="tuyen_rune")
        co = [cv.bbox(i) for i in ma]
        rong, cao = sum(c-a for a,_,c,_ in co)+4*len(co), max(d-b for _,b,_,d in co)
        a, len_tren = x-rong/2, y-7-cao>=2
        b = y-7-cao if len_tren else y+5
        if not lon:
            a, b = max(2,min(w-rong-2,a)), max(2,min(h-cao-2,b))
        for _ in range(12):
            de = next((t for t in o if a<t[2] and a+rong>t[0] and b<t[3] and b+cao>t[1]),None)
            if not de:
                break
            b = de[1]-cao-1 if len_tren else de[3]+1
            if b<2:                                 # hết chỗ phía trên thì xếp xuống dưới chấm
                len_tren, b = False, y+5
        o.append((a,b,a+rong,b+cao))
        cv.create_rectangle(a,b,a+rong,b+cao,fill="#101010",outline="#ffe500" if gia and lon else "",width=2,tags="tuyen_rune")
        for i,(u,_,v,_) in zip(ma,co):
            if gia and i==ma[-1]:
                cv.create_rectangle(a,b,a+v-u+4,b+cao,fill="#ffe500",outline="",tags="tuyen_rune")
            cv.coords(i,a+2,b)
            cv.tag_raise(i)
            a += v-u+4


def doc_bai(c, cho, chu=0):
    """Các bãi ghi trong bộ điều khiển Expedition mà con trỏ ở cho trỏ tới: [(ô x, ô y của kíp, tổng số quả, [ô đã đặt])]."""
    import struct
    bai = []
    try:
        q = c.ptr(cho)
        if not q or struct.unpack("<i",c.doc(q+48,4))[0]!=51 or chu and c.ptr(q+72)!=chu:
            return []
        a,b = struct.unpack("<QQ",c.doc(q+608,16))
        if not 0<b-a<=1792 or (b-a)%112:
            return []
        for s in range(a,b,112):
            x,y = struct.unpack("<ii",c.doc(s+88,8))
            tong = c.doc(s+104,1)[0]
            u,v = struct.unpack("<QQ",c.doc(s+64,16))
            if not (0<x<=100000 and 0<y<=100000 and 1<=tong<=64 and 0<=v-u<=8*tong and (v-u)%8==0):
                continue
            o = struct.unpack("<%di" % ((v-u)//4),c.doc(u,v-u)) if v>u else ()
            bai.append((x,y,tong,list(zip(o[::2],o[1::2]))))
    except (OSError,struct.error):
        return []
    return bai


def bai_may_chu(c, game):
    """Không có bộ đếm trên màn hình thì lấy bộ điều khiển từ dữ liệu máy chủ của khu, cùng mốc với RunecraftHelper."""
    if not KHUNG["can"]:
        return []
    try:
        sv = c.ptr(c.ptr(game+656)+1480)
    except OSError:
        return []
    return next((b for o in (10032,9624,9752) if sv for b in [doc_bai(c,sv+o,sv)] if b),[])


KHUNG = {"duong":(103,10,17),"luc":0,"can":False,"do":None}       # khung chứa các bộ đếm thuốc trong Game UI. can: đang ở bãi, đáng đi tìm


def tim_khung(c, ui, con):
    """Bộ đếm không nằm ở chỗ quen thì tìm theo hình dáng, như TryGetExpeditionWidget của RunecraftHelper:
    ba khung con, trong đó khung giữa chứa dòng số và nút hoàn tác. Chỉ đi qua khung đang hiện. Trả về đường tới khung cha."""
    import struct
    con_that, xet = con, {"xét":0,"lỗi đọc":0,"ẩn":[]}
    KHUNG["do"] = xet
    def con(p):                                      # một khung đọc hỏng thì bỏ khung đó, không bỏ cả nhánh
        try:
            return con_that(p) if p else ()
        except (OSError,struct.error):
            xet["lỗi đọc"] += 1
            return ()
    def hien(p):
        try:
            return bool(p and c.ptr(p+360)&2048)
        except OSError:
            return False
    def giong(w):
        a = con(w)
        if len(a)!=3 or not all(a[:2]) or not con(a[0]):
            return False
        b = con(a[1])
        d = con(b[0]) if b else ()
        return 2<=len(d)<=8 and bool(d[0]) and 2<=len(con(d[0]))<=4
    for i,a in enumerate(con(ui)):
        for j,b in enumerate(con(a)[:64] if hien(a) else ()):
            for k,d in enumerate(con(b)[:64] if hien(b) else ()):
                if not hien(d):
                    continue
                xet["xét"] += 1
                w = next((w for w in con(d)[:8] if giong(w)),None)
                if w and any(hien(w) and giong(w) for w in con(d)[:8]):
                    return i,j,k
                if w and len(xet["ẩn"])<5:
                    xet["ẩn"].append([i,j,k])


def bo_dem(c, game, luu=None):
    """Bộ đếm thuốc trên màn hình: ([(ô x, ô y của kíp nổ, tổng số quả, [ô đã đặt])], [số đang hiện]).
    Map có hai bãi thì game hiện hai bộ đếm, nên phải biết số nào của bãi nào. Phần đầu lấy từ bộ điều khiển
    Expedition gắn với khung bộ đếm, như RunecraftHelper của GameHelper. Không đọc được thì rỗng."""
    import struct, re, time
    def con(p):
        a,b = struct.unpack("<QQ",c.doc(p+16,16))
        return struct.unpack("<%dQ" % ((b-a)//8),c.doc(a,b-a)) if 0<b-a<=32768 and (b-a)%8==0 else ()
    def di(p, duong):
        for i in duong:
            ds = con(p)
            if i>=len(ds) or not ds[i] or not c.ptr(ds[i]+360)&2048:
                return
            p = ds[i]
        return p
    def chu(p):
        for off in (1168,856):
            buf,n,cap = struct.unpack("<16sQQ",c.doc(p+off,32))
            if 0<n<=cap and n<=18:
                raw = buf[:2*n] if cap<8 else c.doc(struct.unpack_from("<Q",buf)[0],2*n)
                m = re.fullmatch(r"\s*([0-9]{1,2})(?:\s*/\s*[0-9]{1,2})?\s*",raw.decode("utf-16le"))
                if m and int(m[1])<=30:
                    return int(m[1])
    bai, so = [], []
    try:
        ui = c.ptr(game+776)
        khung = di(ui,KHUNG["duong"])
        ds = con(khung)[:8] if khung else ()
        if KHUNG["can"] and not any(w and c.ptr(w+360)&2048 and di(w,(1,0,0)) for w in ds) and time.monotonic()>=KHUNG["luc"]:
            KHUNG["luc"] = time.monotonic()+2
            duong = tim_khung(c,ui,con)
            if duong:
                KHUNG["duong"] = duong
                ds = con(di(ui,duong))[:8]
    except (OSError,struct.error):
        return bai, so
    for w in ds:
        try:
            if not w or not c.ptr(w+360)&2048:
                continue
            hang = di(w,(1,0,0))
            if not hang:
                continue
            p = di(hang,(0,))
            try:
                v = chu(p) if p else None
            except (OSError,struct.error,UnicodeError):
                v = None
        except (OSError,struct.error):
            continue
        if v is not None:
            so.append(v)
        if luu is not None:
            luu.append((w,hang))
        if bai:
            continue
        bai = doc_bai(c,w+864)
    return bai or bai_may_chu(c,game), so


def cho_nut(c, game, wh):
    """Chỗ đặt nút như nút Run của RunecraftHelper: thẳng mép trái và rộng bằng bộ đếm thuốc, nằm sát trên dòng số.
    Trả về (x trái, mép trên dòng số, rộng) trên cửa sổ game, không thấy bộ đếm thì None."""
    import struct
    luu = []
    bo_dem(c,game,luu)
    g = BangNho(c,{})
    g.chuoi, g.nho, g.cuon = (0,0,0), {}, {}
    o = []
    for w,hang in luu:
        try:
            a,_,r,_ = g.cho(w,wh)
            y = g.cho(hang,wh)[1]
        except (OSError,struct.error):
            continue
        if r>=8 and 0<=a and a+r<=wh[0] and 0<y<wh[1]:
            o.append((a,y,a+r))
    if o:
        x = min(t[0] for t in o)
        return round(x),round(min(t[1] for t in o)),round(max(t[2] for t in o)-x)


class NutNoi:
    """Nút nằm ngay trên bộ đếm thuốc, như nút Run của RunecraftHelper. Dữ liệu do quet_vung để ở may.nut_noi."""
    def __init__(self, lop):
        self.lop, self.may, self.cua, self.cu = lop, lop.may, None, None
        lop.r.after(300,self.nhip)

    def bam(self):
        if not getattr(self.may,"bam_noi",0):
            self.may.bam_noi = 1
            self.may.m.ve_game()
            self.ve()

    def ve(self):
        m, v = self.may, getattr(self.may,"nut_noi",None)
        h = m.m.truoc() if v else None
        kh = m.m.khung(h) if h else None
        if not kh:
            if self.cu:
                self.cua.withdraw()
                self.cu = None
            return
        x,y,rong,chu,gap = v
        if getattr(m,"bam_noi",0):
            chu,gap = "Đang tính…",False
        nay = kh,x,y,rong,chu,gap
        if nay==self.cu:
            return
        if not self.cua:
            self.cua = self.lop.b.cua_so(.95)
            self.nut = self.lop.tk.Button(self.cua,command=self.bam,bd=0,padx=0,pady=0,takefocus=False,cursor="hand2")
            self.nut.place(relx=0,rely=0,relwidth=1,relheight=1)
        s = kh[3]/1440
        vua = max(rong,round(84*s),round(len(chu)*12*s) if len(chu)>12 else 0)      # lời dài thì nút rộng thêm, vẫn cân giữa bộ đếm
        x, rong = x-(vua-rong)//2, vua
        co = max(10,min(round(20*s),round(rong/(len(chu)*.58+.6))))
        cao = max(round(34*s),co+8)
        # Xanh lá: tuyến đã cũ, nên bấm. Xám: đường đang vẽ còn đúng, bấm vẫn được.
        nen,net = ("#338c33","#ffffff") if gap else ("#26323c","#c9d6df")
        self.nut.configure(text=chu,bg=nen,fg=net,activebackground=nen,activeforeground=net,font=("Segoe UI",-co,"bold"))
        u = kh[0]+max(0,min(kh[2]-rong,x))
        self.cua.geometry(f"{rong}x{cao}{u:+d}{kh[1]+max(0,y-cao-max(3,round(5*s))):+d}")
        if not self.cu:
            self.cua.deiconify()
            self.cua.attributes("-topmost",True)
        self.cu = nay

    def nhip(self):
        try:
            self.ve()
        except OSError:
            pass
        finally:
            self.lop.r.after(120,self.nhip)


def dem_bom(c, game):
    """Số thuốc còn lại. Hiện hai bộ đếm thì không biết số nào của bãi nào nên trả None."""
    so = bo_dem(c,game)[1]
    return so[0] if len(so)==1 else None


def chia_cum(moc,day,goc=None,cua=None,da_toi=()):
    """Chia các mốc về đúng expedition: {kíp nổ: [quả đã đặt theo thứ tự, rồi các mốc]}.
    Mỗi kíp lan dần sang mốc sát nhất, nên hai bãi cạnh nhau tách ở khoảng trống giữa chúng.
    Quả đã đặt cũng kéo theo các mốc quanh nó. Cột cách hơn một đoạn dây thì nhờ quả bắc cầu vẫn tới được, nên khi chỉ có
    một kíp thì nhận tới hai đoạn dây. Xa hơn, hoặc nằm giữa cả bãi mốc quái mà người chơi chưa tới gần (da_toi),
    thì là của expedition chưa thấy kíp, bỏ ra ngoài."""
    def xa(a,b):
        return math.hypot(a[0]-b[0],a[1]-b[1])*.092
    kip = goc or [p for p in moc if p[3]=="Detonator"]
    ra = {k:[] for k in kip}
    if not ra:
        return ra
    # Dây đã nối: quả mới thuộc bãi có quả cuối gần nó nhất.
    cuoi = {k:k for k in kip}
    for p in moc:
        if p[3]=="Placed":
            k = (cua or {}).get(p)
            if k not in ra:
                k = min(kip,key=lambda k:xa(cuoi[k],p))
            if 0<xa(cuoi[k],p)<=day+2:
                cuoi[k] = p
                ra[k].append(p)
    gan = {}
    for p in moc:
        if p[3] not in ("Detonator","Placed"):
            gan[p] = min((min(xa(q,p) for q in [k]+ra[k])+xa(k,p)*.1,n) for n,k in enumerate(kip))
    while gan:
        p = min(gan,key=gan.get)
        if gan[p][0]-.1*xa(kip[gan[p][1]],p)>day:
            p = min((q for q in gan if q[3] in ("Monolith","Remnant")),key=gan.get,default=None) if len(kip)==1 else None
            if not p or gan[p][0]-.1*xa(kip[0],p)>2*day:
                break
        d,n = gan.pop(p)
        k = kip[n]
        cot = sum(q[3] in ("Monolith","Remnant") for q in ra[k])
        # Mới có một Remnant thì dễ là bãi lẻ, nên nghi ngờ sớm hơn.
        if cot and d-.1*xa(k,p)>day*(.55 if cot==1 else .7):
            # Qua một khoảng trống rộng mà gặp cả bãi mốc quái: đó là expedition khác, kíp chưa hiện.
            nhom, cho = [p], [p]
            while cho:
                a = cho.pop()
                for q in [q for q in gan if q not in nhom and xa(a,q)<=day/2]:
                    nhom.append(q)
                    cho.append(q)
            if sum(q[3]=="Marker" for q in nhom)>(3 if cot==1 else 7) and not any(q[:2] in da_toi for q in nhom):
                for q in nhom:
                    gan.pop(q,None)
                continue
        ra[k].append(p)
        for q in gan:
            moi = xa(p,q)+.1*xa(k,q),n
            if moi<gan[q]:
                gan[q] = moi
    return ra


def dat_bom(moc, so, day, no, uu, luoi, gia, tru_da_dat=False, tram=None, cfg=None, dia=None, ct=None, ten=(), gia_mon=None, div=0):
    """Bỏ phần các quả đã đặt lo rồi, xếp các quả còn lại và trả về mục tiêu thực sự trúng."""
    def xa(a,b):
        return math.hypot(a[0]-b[0],a[1]-b[1])*.092
    def trong(p):
        x,y = round(p[0]*.092),round(p[1]*.092)
        # Chừa hai ô quanh điểm đặt để bấm hơi lệch vẫn đặt được.
        return not luoi or all(luoi.di_duoc(x+i,y+j) for i,j in ((0,0),(2,0),(-2,0),(0,2),(0,-2)))
    dau = moc[0]
    da_dat = [p for p in moc if p[3]=="Placed"]
    cu = []
    # Các quả đã đặt được truyền vào theo thứ tự ID, tránh quay về
    # một quả cũ chỉ vì nó nằm gần hơn ở khúc dây vòng lại.
    for p in da_dat:
        if xa(dau,p)<=day+2:
            cu.append(p)
            dau = p
    if tru_da_dat:
        so = max(0,so-len(cu))
    dich = [p for p in moc if p[3] not in ("Detonator","Placed") and
            xa(p,dau)<=so*day+no and all(xa(p,q)>no for q in cu)]
    goc = (*dau[:3],"Detonator")
    cfg = cfg or cau_hinh(None)
    party = None
    if cfg["mode"]==3:
        # Các quả đã đặt nổ trước: tính luôn rune mà cột của chúng lan ra.
        party = Party(tram,ct,ten,gia_mon or {},div,cfg)
        xong, nhom = set(), []
        for q in cu:
            c = tuple(sorted(p[:2] for p in moc if p[3] in ("Monolith","Remnant") and p[:2] not in xong and xa(p,q)<=no+.001))
            xong.update(c)
            nhom.append(c)
        party.dau = (0,frozenset(),()),
        con = sum(party.dot(p[:2]) for p in dich if p[3] in ("Monolith","Remnant"))
        for c in nhom:
            party.dau = party.no(party.dau,c,con)
        party.dau = tuple((v,lan,()) for v,lan,_ in party.dau)
    net = xep_bom(goc,dich,so,day,no,gia,tram or {},cfg,trong,rune_da_lan(moc,day,no,tram or {},cfg),uu,dia)
    # Cột còn bỏ sót mà nằm trong tầm thì tìm kỹ thêm một lượt. Bãi lớn chỉ xét vài cột gần tuyến nhất.
    sot = {p for p in dich if p[3] in ("Monolith","Remnant") and all(xa(p,b)>no+.001 for b in net[1:])} if cfg["mode"]!=1 else ()
    if so>7:
        sot = set(sorted(sot,key=lambda p:min(xa(p,b) for b in net))[:5])
    if sot and not party:
        net = xep_bom(goc,dich,so,day,no,gia,tram or {},cfg,trong,rune_da_lan(moc,day,no,tram or {},cfg),uu,dia,None,[net],sot)
    if party:                                        # tuyến chấm từng cột chỉ là điểm xuất phát, rồi sửa theo mục tiêu cả bãi
        net = xep_bom(goc,dich,so,day,no,gia,tram or {},cfg,trong,(),uu,dia,party,[net],sot)
    trung = {p for p in dich if any(xa(p,b)<=no+.001 for b in net[1:])}
    return net,trung,dich,len(cu)


def da_bam_no(c, sm, can=b"activated"):
    """Kíp nổ đã được bấm chưa: trạng thái "activated" của đối tượng, như bản RunecraftHelper của GameHelper.
    None: không đọc được."""
    import struct
    try:
        a,b = struct.unpack("<QQ",c.doc(sm+352,16))
        n = (b-a)//8
        if not 0<n<=256:
            return
        gia, ten = struct.unpack(f"<{n}q",c.doc(a,n*8)), c.ptr(c.ptr(sm+344)+16)
        for i,v in enumerate(gia):
            buf,dai,cap = struct.unpack("<16sQQ",c.doc(ten+i*192,32))
            if dai==len(can) and (buf[:dai] if cap<16 else c.doc(struct.unpack_from("<Q",buf)[0],dai))==can:
                return v != 0
    except (OSError,struct.error,TypeError):
        pass


class CanhNo:
    """Theo một expedition để biết lúc nào nối xong và lúc nào đã nổ. Quả đặt theo mã đối tượng trong game."""
    CHO = 3          # quả biến mất phải kéo dài từng này giây mới coi là nổ
    CHO_KIP = 10     # kíp nổ vẫn ghi là chưa bấm thì phải lâu hơn hẳn: hoàn tác cũng làm quả biến mất

    def __init__(self):
        self.da, self.thay_hud, self.xong, self.luc = set(), False, False, None

    def xet(self, qua, con, hud, con_lai, mat_kip, gio, chua=False):
        """qua: mã các quả của bãi này. con: mã mọi quả còn thấy. hud: số quả còn lại, None là không đọc được.
        con_lai: số quả còn lại tính theo tuyến. mat_kip: đứng sát mà kíp nổ không còn.
        chua: kíp nổ đang thấy và ghi là chưa bấm.
        Trả về "no" (đã nổ), "cho" (vừa mất quả, chờ xem), "xong" (đã nối hết) hoặc ""."""
        self.da |= qua
        nay = self.da & con
        if hud is not None:
            self.thay_hud, self.luc = True, None
            self.xong = bool(nay) and hud == 0
            if hud:
                self.da = nay                    # bấm hoàn tác thì số quả còn lại tăng lên, không phải nổ
            return "xong" if self.xong else ""
        mat = len(self.da)-len(nay)
        # Nổ thì bộ đếm tắt và quả biến mất. Chưa từng đọc được bộ đếm thì đòi mất từ hai quả.
        if mat >= (1 if self.thay_hud else 2) or mat_kip and self.thay_hud and self.da:
            self.luc = gio if self.luc is None else self.luc
            return "no" if gio-self.luc >= (self.CHO_KIP if chua else self.CHO) else "cho"
        self.luc = None
        self.xong = self.xong and self.thay_hud or con_lai is not None and con_lai <= 0
        return "xong" if self.xong else ""


def buoc_toi(net, qua, no):
    """Đã đặt tới quả thứ mấy của tuyến. Quả đặt lệch quá nửa bán kính nổ thì không tính."""
    toi = 0
    for p in qua:
        d,i = min(((math.dist(p[:2],t[:2])*.092,i) for i,t in enumerate(net[1:],1)),default=(no,0))
        if d <= no/2:
            toi = max(toi,i)
    return toi


def hinh_dat(vong, w, h):
    """Hình vẽ dưới đất trên cửa sổ game: [(loại, các điểm, màu, nét, chữ)]. Camera đọc sai thì trả rỗng."""
    from tui_wisp import chieu
    mt, nv, net, no, chon = vong
    p = chieu(mt,*nv,w,h)
    if not p or not (.03*w < p[0] < .97*w and .03*h < p[1] < .97*h):
        return []                                # nhân vật luôn ở trong màn hình
    def doan(ds):
        ra, nay = [], []
        for q in [chieu(mt,*d,w,h) for d in ds]+[None]:
            if q and -4*w < q[0] < 5*w and -4*h < q[1] < 5*h:
                nay.append(q)
                continue
            if len(nay)>1 and max(a for a,_ in nay)>0 and min(a for a,_ in nay)<w and max(b for _,b in nay)>0 and min(b for _,b in nay)<h:
                ra.append(nay)
            nay = []
        return ra
    def tron(t,r):
        return doan([(t[0]+r*math.cos(i*math.pi/24),t[1]+r*math.sin(i*math.pi/24),t[2]) for i in range(49)])
    ra = []
    for a,b in zip(net,net[1:]):
        for ds in doan([tuple(u+(v-u)*i/24 for u,v in zip(a[:3],b[:3])) for i in range(25)]):
            ra.append(("day",ds,"#62ead4",1,""))
    # Quả đã đặt vẫn vẽ, màu tối và có dấu ✓. Quả phải đặt kế tiếp màu vàng.
    ke = next((i for i,t in enumerate(net) if i and not t[3].endswith("✓")),0)
    def mau(i):
        return "#ffdf6b" if i==ke else "#4b8a80" if net[i][3].endswith("✓") else "#62ead4"
    for i,t in enumerate(net[1:],1):
        for ds in tron(t,no/.092):
            ra.append(("vong",ds,mau(i),2 if i==ke else 1,""))
    for i,t in enumerate(net[1:],1):
        q = chieu(mt,*t[:3],w,h)
        if q and 0<q[0]<w and 0<q[1]<h:
            ra.append(("so",[q],mau(i),2 if i==ke else 1,"✓" if t[3].endswith("✓") else t[3][4:]))
    for u,v,z,chu in chon:
        q = chieu(mt,u,v,z,w,h)
        if q and 0<q[0]<w and 0<q[1]<h:
            ra.append(("chon",[q],"",1,chu))
    return ra


class VongDat:
    """Cửa sổ trong suốt phủ lên game, vẽ vòng đặt thuốc ngay trên mặt đất. Dữ liệu do quet_vung để ở may.vong."""
    def __init__(self, lop):
        self.lop, self.cua, self.cu, self.co, self.dam = lop, None, None, None, None
        lop.r.after(200,self.nhip)

    def nhip(self):
        m = self.lop.may
        v = getattr(m,"vong",None)
        try:
            h = m.m.truoc() if v else None
            kh = m.m.khung(h) if h else None
            self.ve(kh,v if kh else None)
        except OSError:
            self.ve(None,None)
        finally:
            self.lop.r.after(25 if v else 150,self.nhip)

    def ve(self, kh, v):
        ds = hinh_dat(v,kh[2],kh[3]) if v else []
        bang = self.lop.rune.kq                          # bảng Runeshape đang mở: chữ dưới đất nằm sau bảng thì không hiện đè lên
        if bang:
            ds = [x for x in ds if x[0] not in ("so","chon") or x[1][0][0]-(130 if x[0]=="chon" else 0)>bang[2]-kh[0] or x[1][0][1]>.73*kh[3]]
        if not ds:
            if self.cu:
                self.cua.withdraw()
                self.cu = None
            return
        if self.cu == (kh,ds) and self.dam==self.lop.may.dat.get("rune_mo",45):
            return
        if not self.cua:
            tk, nen = self.lop.tk, "#010203"
            c = self.cua = tk.Toplevel(self.lop.r,bg=nen)
            c.withdraw()
            c.overrideredirect(True)
            c.attributes("-topmost",True,"-transparentcolor",nen)
            self.cv = tk.Canvas(c,bg=nen,bd=0,highlightthickness=0)
            self.cv.pack(fill="both",expand=True)
            c.update_idletasks()
            u, k = self.lop.may.m.u, self.lop.chinh.kieu_cua(c)
            u.SetWindowLongW(k,-20,u.GetWindowLongW(k,-20)|0x20)
        if self.co != kh:
            self.co = kh
            self.cua.geometry(f"{kh[2]}x{kh[3]}{kh[0]:+d}{kh[1]:+d}")
        self.to(self.cv,ds)
        dam = self.lop.may.dat.get("rune_mo",45)
        if self.dam!=dam:
            self.dam = dam
            self.cua.attributes("-alpha",max(15,min(100,dam))/100)
        if not self.cu:
            self.cua.deiconify()
        self.cu = kh,ds

    @staticmethod
    def to(cv, ds):
        cv.delete("all")
        for loai,p,mau,net,chu in ds:
            if loai not in ("so","chon"):
                cv.create_line(p,fill=mau,width=net)
                continue
            (a,b), r = p[0], 10
            if loai=="chon":
                b += 20
                for t,mau in chu:                    # mỗi dòng chữ một màu, như nhãn chân cột của RunecraftHelper
                    i = cv.create_text(a,b,text=t,fill=mau,anchor="n",font=("Segoe UI",-14,"bold"))
                    x,y,u,v = cv.bbox(i)
                    cv.tag_lower(cv.create_rectangle(x-4,y-1,u+4,v+1,fill="#0c0c0c",outline=""),i)
                    b = v+4
                continue
            cv.create_oval(a-r,b-r,a+r,b+r,fill="#10292b",outline=mau,width=net)
            cv.create_text(a,b,text=chu,fill="white",font=("Segoe UI",-13,"bold"))


def nhat(mau, dam):
    """Pha màu về xám tối. Canvas trên bản đồ dùng chung với Radar nên không làm trong suốt riêng được."""
    k = .25+.75*max(15,min(100,dam))/100
    return "#"+"".join("%02x" % round(int(mau[i:i+2],16)*k+38*(1-k)) for i in (1,3,5))


def ve_ke_hoach(cv,net,chu,lon,he_so,w,h,tiep=False,xong=0,dam=45):
    """Vòng liền: vùng nổ của từng quả. Vòng đứt: tầm dây, quả kế phải nằm trong vòng đó.
    xong: số quả đã đặt, vẫn vẽ nhưng tối màu và có dấu ✓."""
    def mau(i):
        return "#ffdf6b" if i==xong+1 else "#4b8a80" if 0<i<=xong else "#62ead4"
    tag = "tuyen_rune"
    so,_,txt = chu.partition("|")
    so = [float(v) for v in so.split(";")] if so else []
    no,day,tam = (so+[0,0,0])[:3]
    def vong(p,r,mau,day_net,**k):
        rx,ry = [r*math.sqrt(2)*v for v in he_so]
        cv.create_oval(p[0]-rx,p[1]-ry,p[0]+rx,p[1]+ry,outline=mau,width=day_net,tags=tag,**k)
    if day and tam:
        for p in net[xong:xong+1] if tam==1 and xong<len(net)-1 else net[:-1] if tam==2 else ():
            vong(p,day,nhat("#e0a94e",dam*.6),1,dash=(2,6))
    if no:
        for i,p in enumerate(net[1:],1):
            vong(p,no,nhat(mau(i),dam),1)
    if len(net)>1:
        cv.create_line(net,fill=nhat("#62ead4",dam),width=1,tags=tag)
        r = 7 if lon else 5
        for i,(a,b) in enumerate(net):
            cv.create_oval(a-r,b-r,a+r,b+r,fill="#10292b",outline=nhat(mau(i),dam),tags=tag)
            cv.create_text(a,b,text=("✓" if i<=xong else str(i)) if i else ("+" if tiep else "D"),fill="white",font=("Segoe UI",r,"bold"),tags=tag)
    if txt and lon:
        ghi_tren(cv,txt,w,h)


def ghi_tren(cv, txt, w, h):
    """Dòng chữ ở phía trên bản đồ lớn: tóm tắt tuyến, hoặc vì sao chưa chỉ được."""
    tag = "tuyen_rune"
    i = cv.create_text(w/2,h*.12,text=txt,fill="#ffdf93",font=("Segoe UI",-14,"bold"),tags=tag)
    a,b,c,d = cv.bbox(i)
    cv.create_rectangle(a-12,b-6,c+12,d+6,fill="#111a20",outline="#9e7940",tags=tag)
    cv.tag_raise(i)


# Điểm chuỗi độc lập với giá bán của phần thưởng.
DIEM_RUNE = dict.fromkeys("Adaptive Arcane Bloodletting Celestial Cold Cyclonic Earth Electrocuting Fire Gasp Lightning Momentum Moon Prismatic Protective Rage Sky Stone Tempest Tidal Toxic Vision Ward".split(),10)
DIEM_RUNE.update(Opulent=100,Bond=75,Death=75,Power=75,Oath=50,Time=50,Soul=25,Rebirth=20,Life=5,Bait=0,Wisdom=0)
DIEM_CU = dict(Life=25,Rebirth=50)                    # mức gốc trước khi người dùng chê Life: cài đặt cũ còn lưu mức này thì đổi theo mức mới
DIEM_RUNE = dict(sorted(DIEM_RUNE.items(),key=lambda a:(-a[1],a[0])))
CAU = dict(mode=2,nguong=25,cot=20,o=5,gia=10,cuoi=7,cong=50,tam=1,phim=160,diem_ban=2)      # phim: phím tính đường, mã Windows, Shift trái như RunecraftHelper


def cau_hinh(q):
    g = {**CAU,**DIEM_RUNE}
    if isinstance(q,dict):
        cu = {} if q.get("diem_ban")==2 else DIEM_CU
        for k,v in q.items():
            if k in g and k!="diem_ban" and type(v) is int and cu.get(k)!=v:
                g[k] = min({"mode":3,"cuoi":16,"tam":2,"phim":254}.get(k,100),max(0,v))
    return g


# Chế độ nối: (mã mode, tên, làm gì). Tên này cũng hiện trong dòng tóm tắt trên bản đồ.
CHE_DO = ((2,"Cân bằng","Lấy rune đẹp trước để lan sang đợt sau, rồi tới cột nhiều quái và thưởng đắt. Hợp với đa số người chơi."),
          (1,"Ưu tiên rune","Chỉ tới cột có rune đẹp, bỏ qua giá thưởng. Bãi không có rune đẹp thì nối theo Cân bằng."),
          (0,"Ưu tiên thưởng","Tới cột thưởng đắt và nhiều quái, không xét rune."),
          (3,"Đi party","Cho rune đẹp nổ sớm rồi lan sang thật nhiều wave quái. Dòng CHỌN cũng tính theo cả bãi. Thưởng từ 1 divine chỉ xét khi ngang nhau, bỏ qua rương."))
TEN_CHE_DO = {m:t for m,t,_ in CHE_DO}
# (khóa, tên, các chế độ có dùng)
DIEM_NOI = (("nguong","Rune từ mấy điểm là đẹp",(0,1,2,3)),
            ("cong","Rune Power tăng thêm (%)",(1,2,3)),
            ("cot","Điểm cho mỗi cột",(0,2)),
            ("o","Điểm cho mỗi đợt quái",(0,2)),
            ("gia","Điểm cho mỗi Divine",(0,2)),
            ("cuoi","Cột cuối nên có mấy đợt",(0,2)))


def ten_phim(ma):
    from tui_nhat import TEN_MA
    return {0:"Không dùng",160:"Shift trái",161:"Shift phải"}.get(ma) or TEN_MA.get(ma,"?")


def o_phim(b,than,L,N,hang,ma):
    """Ô phím tính đường. Trang này giữ nguyên ô cũ khi cập nhật, nên ô phím cũng vậy."""
    from tui_phim import o_phim as o, GIU
    h = hang()
    L(h,"Phím tính đường",width=19,anchor="w").pack(side="left")
    def ghi(ten):
        b.dat(rune_cfg={**cau_hinh(b.d.get("rune_cfg")),"phim":GIU.get(ten,0)})
    ten = ten_phim(ma) if ma else ""
    if getattr(h,"o_phim",None):
        h.o_phim.dat(ten,ghi)
    else:
        h.o_phim = o(h,"rune",ten,ghi,"giu",nen=than.cget("bg"),trong="Không dùng")
        h.o_phim.f.pack(side="left")


# Bảng Rune trên map: {khóa: (tên, mặc định, nhỏ nhất, lớn nhất, đơn vị)}
DS_SO = {"tu":("Mức thưởng từ",1,0,1000,"divine, gõ 0 là hiện hết"),
         "dep":("Rune đẹp từ",25,1,100,"điểm, theo trang Điểm rune"),
         "noi":("Tô nổi từ",1,0,1000,"divine"),
         "co":("Cỡ chữ",100,60,250,"%, từ 60 tới 250"),
         "mo":("Độ đậm của bảng",85,30,100,"%, từ 30 tới 100"),
         "dai":("Hiện nhiều nhất",14,3,40,"cột")}
DS_MAU = {"r75":("Rune từ 75 điểm","#ffc833"),"r50":("Rune từ 50 điểm","#d880ff"),"r1":("Rune dưới 50 điểm","#8cbfff"),"phu":("Chữ phụ, rune 0 điểm","#a89c88"),
          "gia":("Giá thưởng","#ece4d6"),"noi_mau":("Giá được tô nổi","#ffe500"),"dau":("Tiêu đề, số quả","#e8c77c"),"chu":("Số wave","#ece4d6"),"nen":("Nền bảng","#14100c")}


def cau_hinh_ds(q):
    """Cài đặt của bảng Rune trên map, luôn đủ khóa với giá trị dùng được."""
    from tui_wisp import mau
    q = q if isinstance(q,dict) else {}
    r = {"diem":q.get("diem") is not False,"loc":q["loc"] if type(q.get("loc")) is int and 0<q["loc"]<3 else 0}      # loc 0 mọi cột, 1 đủ mức thưởng, 2 rune đẹp hoặc đủ mức thưởng
    for k,(_,mac,a,b,_) in DS_SO.items():
        v = q.get(k)
        v = min(b,max(a,v)) if type(v) in (int,float) and v==v else mac
        r[k] = round(v,4) if k in ("tu","noi") else int(v)
    r.update({k:mau(q.get(k),mac) for k,(_,mac) in DS_MAU.items()})
    return r


def bang_ds(b,than,L,N,hang,px,d):
    """Trang Bảng rune: mọi thứ của bảng Rune trên map nằm ở đây."""
    cfg = cau_hinh_ds(d.get("rune_ds_cfg"))
    def dat(**k):
        b.dat(rune_ds_cfg={**cau_hinh_ds(b.d.get("rune_ds_cfg")),**k})
    def so(k):
        ten,_,a,z,don = DS_SO[k]
        h = hang()
        L(h,ten,width=17,anchor="w").pack(side="left")
        b.o_so(h,"ds_"+k,cfg[k],lambda v:dat(**{k:v}),a,z,don,nguyen=k not in ("tu","noi"))
    b.ve_co(L,N,hang,px,d,(("rune_ds","Bảng danh sách rune trên map",True),))
    h = hang()
    N(h,"Bật" if cfg["diem"] else "Tắt",lambda v=not cfg["diem"]:dat(diem=v),cfg["diem"],width=3).pack(side="left",padx=(0,px(8)))
    L(h,"Ghi điểm cạnh tên rune").pack(side="left")
    L(than,"Hiện những cột nào","#7fd8c4",14,True).pack(anchor="w",pady=(px(8),0))
    h = hang()
    for v,t in enumerate(("Tất cả","Chỉ thưởng cao","Rune đẹp hoặc thưởng cao")):
        N(h,("✓  " if v==cfg["loc"] else "")+t,lambda v=v:dat(loc=v),v==cfg["loc"]).pack(side="left",padx=(0,px(8)))
    so("tu")
    so("dep")
    L(than,("Cột nào cũng hiện, thưởng thấp hơn mức này thì không ghi giá.","Cột có thưởng thấp hơn mức này bị ẩn hẳn khỏi bảng.","Chỉ hiện cột có rune đẹp, hoặc có thưởng đủ mức. Cột còn lại bị ẩn.")[cfg["loc"]],"#9eb1bf",12).pack(anchor="w")
    so("noi")
    L(than,"Màu","#7fd8c4",14,True).pack(anchor="w",pady=(px(8),0))
    L(than,"Bấm vào tên để đổi màu.","#9eb1bf",12).pack(anchor="w")
    luoi = b.tao_o(b.tk.Frame,than,bg=than.cget("bg"))         # tao_o: vẽ lại thì dùng lại ô cũ, không sinh ô thừa
    luoi.pack(fill="x")
    for i,(k,(ten,_)) in enumerate(DS_MAU.items()):
        def doi(k=k):
            from tkinter import colorchooser
            v = colorchooser.askcolor(cfg[k],parent=b.f.winfo_toplevel())[1]
            if v:
                dat(**{k:v})
        h = b.tao_o(b.tk.Frame,luoi,bg=than.cget("bg"))
        h.grid(row=i//2,column=i%2,sticky="w",padx=(0,px(14)),pady=px(2))
        b.tao_o(b.tk.Frame,h,bg=cfg[k],width=px(24),height=px(24),highlightthickness=1,highlightbackground="#4a5864").pack(side="left",padx=(0,px(6)))
        N(h,ten,doi).pack(side="left")
    L(than,"Khung bảng","#7fd8c4",14,True).pack(anchor="w",pady=(px(8),0))
    for k in ("co","mo","dai"):
        so(k)
    N(hang(),"Về mặc định",lambda:b.dat(rune_ds_cfg=cau_hinh_ds(None)),phu=True).pack(side="left")
    return True


def bang_diem(b,than,L,N,hang,px,d):
    trang = getattr(b,"trang_rune",0)
    cfg = cau_hinh(d.get("rune_cfg"))
    mode = cfg["mode"]
    h = hang()
    for i,t in enumerate(("Hiển thị","Điểm rune","Cách nối","Bảng rune")):
        N(h,t,lambda j=i:setattr(b,"trang_rune",j),i==trang).pack(side="left",padx=(0,5))
    def dat(k,v):
        b.dat(rune_cfg={**cau_hinh(b.d.get("rune_cfg")),k:v})
    if trang==3:
        return bang_ds(b,than,L,N,hang,px,d)
    if trang!=2:
        h = hang()
        L(h,"Đang nối theo: "+TEN_CHE_DO[mode],"#7fd8c4",13,True).pack(side="left")
        N(h,"Đổi",lambda:setattr(b,"trang_rune",2)).pack(side="left",padx=8)
    if not trang:
        return False
    if trang==1:
        page = getattr(b,"rune_page",0)
        h = hang()
        for j in range(5):
            N(h,str(j+1),lambda j=j:setattr(b,"rune_page",j),page==j).pack(side="left",padx=2)
        N(h,"Mặc định",lambda:b.dat(rune_cfg={**cfg,**DIEM_RUNE})).pack(side="right")
        ds = [(k,k) for k in list(DIEM_RUNE)[8*page:8*page+8]]
        L(than,"Gõ điểm từ 0 tới 100, càng cao càng được ưu tiên. 0 là bỏ qua.","#9eb1bf",12).pack(anchor="w")
    else:
        if getattr(b,"rune_sau",False):
            h = hang()
            N(h,"‹  Quay lại",lambda:setattr(b,"rune_sau",False)).pack(side="left",padx=(0,10))
            L(h,"Chỉnh điểm cho chế độ "+TEN_CHE_DO[mode],"#7fd8c4",13,True).pack(side="left")
            L(than,"Không bắt buộc. Điểm cao hơn thì được ưu tiên hơn.","#9eb1bf",12).pack(anchor="w")
            ds = [x[:2] for x in DIEM_NOI if mode in x[2]]
        else:
            L(than,"Chọn một cách nối","#efd28f",14,True).pack(anchor="w",pady=(8,2))
            for m,t,y in CHE_DO:
                h = hang()
                N(h,("✓  " if m==mode else "")+t,lambda m=m:dat("mode",m),m==mode,width=17).pack(side="left",padx=(0,10),anchor="n")
                L(h,("Đang dùng. " if m==mode else "")+y,"#eef2f4" if m==mode else "#9eb1bf",12,wraplength=px(290)).pack(side="left")
            h = hang()
            h.pack_configure(pady=(12,3))
            L(h,"Vòng tầm dây",width=14,anchor="w").pack(side="left")
            for i,t in enumerate(("Tắt","Quả kế tiếp","Mọi quả")):
                N(h,t,lambda j=i:dat("tam",j),cfg["tam"]==i).pack(side="left",padx=(0,4))
            h = hang()
            N(h,"Chỉnh điểm cho chế độ này",lambda:setattr(b,"rune_sau",True)).pack(side="left")
            L(h,"Không bắt buộc","#9eb1bf",12).pack(side="left",padx=8)
            return True
    for k,t in ds:
        h = hang()
        L(h,t,width=18 if trang==1 else 25,anchor="w").pack(side="left")
        b.o_so(h,"rune_"+k,cfg[k],lambda v,k=k:dat(k,v),0,16 if k=="cuoi" else 100,rong=5)
        N(h,"Bỏ qua" if trang==1 else "Đặt lại",lambda k=k:dat(k,0 if trang==1 else CAU[k])).pack(side="left",padx=6)
    return True


def xep_bom(goc,dich,so,day,no,gia,tram,cfg,trong,lan0=(),uu=True,dia=None,party=None,mam=(),rong=()):
    """Chọn tâm nổ cho cả chuỗi cùng lúc: rune đáng lan đi trước, Remnant nhiều đợt quái theo sau.
    Mỗi ô của Remnant là một đợt quái. Quái ở cọc đầu lâu (Marker) không rơi đồ nên không tính.
    Dựng nhiều tuyến song song rồi sửa từng quả (dời, chèn, bỏ) đến khi điểm không tăng nữa.
    mam: các tuyến có sẵn để sửa tiếp, rong: các cột chúng bỏ sót, thử thêm chỗ đặt quanh đó rồi chen vào."""
    import time
    mode = cfg["mode"]
    day = dia.day if dia else day*.999
    R = no+.001
    def xa(a,b):
        return math.hypot(a[0]-b[0],a[1]-b[1])*.092
    def toi_duoc(a,b):
        """Kéo dây từ a tới b được: đủ dài và không bị địa hình chặn."""
        return xa(a,b)<=day and (not dia or dia.duoc(a,b))
    def la_cot(p):
        return p[3] in ("Monolith","Remnant")
    def rune(p):
        if not mode or not la_cot(p) or p[:2] not in tram:
            return []
        return sorted(((cfg.get(r,0),r=="Power",r) for r in tram[p[:2]][1] if cfg.get(r,0)>0),reverse=True)
    def dot(p):
        if party:
            return party.dot(p[:2])
        return tram[p[:2]][0] if p[:2] in tram else 5
    def rieng(p):
        """Điểm của riêng mốc này, chưa kể rune lan."""
        if mode==3:
            return 20*dot(p) if la_cot(p) else 0
        if not la_cot(p):
            return 1                                      # rương: chỉ ghé khi thừa thuốc
        if p[:2] in tram:
            o = tram[p[:2]][0]
            g = gia.get(p[:2],0)
            # Cột có thưởng từ 1 divine đáng ghé hơn hẳn một cột thường.
            return 0 if mode==1 else cfg["cot"]+o*cfg["o"]+cfg["gia"]*g+(40 if g>=1 and cfg["gia"] else 0)
        if mode==1 and tram:
            return 0
        return (45 if uu else 20)+min(600,gia.get(p[:2],0)*100)
    nguong = max(1,cfg["nguong"]) if mode in (1,3) else 0
    moc = sorted({p for p in dich if p[3] in ("Monolith","Remnant","Chest")},key=lambda p:(xa(goc,p),p))[:300]
    ru = [rune(p) for p in moc]
    rg = [rieng(p) for p in moc]
    dang = [v>0 or bool(r and r[0][0]>=nguong) for v,r in zip(rg,ru)]
    moc, ru, rg = ([x for x,d in zip(ds,dang) if d] for ds in (moc,ru,rg))
    if not moc or so<1:
        return [goc]
    m_cot = sum(1<<i for i,p in enumerate(moc) if la_cot(p))
    m_le = sum(1<<i for i,p in enumerate(moc) if p[3]=="Chest" and rg[i])
    # Xét cột trong một quả theo đúng thứ tự phần ghi chú trên bản đồ.
    bit = sorted((i for i,p in enumerate(moc) if la_cot(p)),key=lambda i:moc[i])
    o_luoi, Rt = {}, R/.092
    for i,p in enumerate(moc):
        o_luoi.setdefault((p[0]//Rt,p[1]//Rt),[]).append((p[0],p[1],1<<i))
    def phu(t):
        """Các mốc nằm trong vùng nổ tại t, mỗi mốc một bit. Chỉ xem các ô lưới sát bên."""
        m, x, y = 0, t[0], t[1]
        u, v = x//Rt, y//Rt
        for a in (u-1,u,u+1):
            for b in (v-1,v,v+1):
                for p,q,n in o_luoi.get((a,b),()):
                    if (p-x)**2+(q-y)**2<=Rt*Rt:
                        m |= n
        return m
    nhe = {}
    def uoc(m):
        """Ước lượng nhanh giá trị một vùng nổ, để chọn tâm đáng xét."""
        if m not in nhe:
            nhe[m] = sum(rg[i]+(ru[i][0][0]*3 if ru[i] else 0) for i in range(len(moc)) if m>>i&1)
        return nhe[m]
    def ganh(t):
        """Dời tâm vướng tường hay vướng cột đá sang chỗ đứng được gần nhất mà vẫn phủ tốt."""
        if trong(t):
            return t
        for r in (2,4,7,11,16,22):
            if r>=no:
                break
            ds = [(t[0]+r*math.cos(k*math.pi/8)/.092,t[1]+r*math.sin(k*math.pi/8)/.092,t[2]) for k in range(16)]
            ds = [p for p in ds if trong(p)]
            if ds:
                return max(ds,key=lambda p:uoc(phu(p)))
    # Tâm nổ: tại mốc, giữa hai mốc, và hai giao điểm của hai vòng nổ.
    tho = [p[:3] for p in moc]
    sat = no*.97
    for i,a in enumerate(moc):
        for b in sorted((b for b in moc[i+1:] if 0<xa(a,b)<2*sat),key=lambda b:-xa(a,b))[:10]:
            x,y = b[0]-a[0],b[1]-a[1]
            d = math.hypot(x,y)
            h = math.sqrt(max(0,(sat/.092)**2-d*d/4))/d
            for k in (0,h,-h):
                tho.append(((a[0]+b[0])/2-y*k,(a[1]+b[1])/2+x*k,(a[2]+b[2])/2))
    # Quanh mỗi cột còn đặt được ở mép vòng nổ: lệch về phía các cột khác thì dây với xa thêm được cả bán kính.
    rong_i = [i for i in bit if moc[i] in rong]
    m_rong = sum(1<<i for i in rong_i)
    for r in (.93,.55):
        for i in rong_i:
            p = moc[i]
            tho += [(p[0]+r*no*math.cos(k*math.pi/8)/.092,p[1]+r*no*math.sin(k*math.pi/8)/.092,p[2]) for k in range(16)]
    theo = {}
    for n,t in enumerate(tho):
        if n%150==149:
            time.sleep(.001)
        m = phu(t)
        cho = (8 if so<8 else 4) if m&m_rong else 2
        if not m or len(theo.get(m,()))>=cho:
            continue
        t = ganh(t)
        if t is None:
            continue
        m = phu(t)
        cu = theo.setdefault(m,[])
        if m and len(cu)<cho and all(xa(t,c)>no*.5 for c in cu):
            cu.append(t)
    # Mỗi vùng nổ góp hai chỗ trước, các chỗ thừa xếp sau để không chen mất vùng khác.
    hang = sorted(((n//2,-uoc(m),xa(goc,t),t,m) for m,ds in theo.items() if m for n,t in enumerate(ds)))
    tam = [(t,m) for *_,t,m in hang]
    # Ngoài các tâm tốt nhất toàn bãi, mỗi mốc luôn còn ít nhất hai tâm để không bỏ sót góc nào.
    chon, dem = tam[:140], {}
    for t,m in chon:
        for i in range(len(moc)):
            dem[i] = dem.get(i,0)+(m>>i&1)
    for e in tam[140:]:
        if len(chon)>=230:
            break
        if any(e[1]>>i&1 and dem.get(i,0)<2 for i in range(len(moc))):
            chon.append(e)
            for i in range(len(moc)):
                dem[i] = dem.get(i,0)+(e[1]>>i&1)
    tam = chon
    if not tam:
        return [goc]

    def no_qua(tt,m,k):
        """Cho nổ quả thứ k. tt = (điểm, đã phủ, rune đã lan, tổng điểm rune, thưởng cột kết)."""
        v,da,lan,luc,_ = tt
        m &= ~da
        if not m:
            return v,da,lan,luc,0
        v += (m&m_le).bit_count()
        ket = 0
        if m&m_cot:
            co = "Power" in lan
            truoc = luc
            for i in bit:
                if not m>>i&1:
                    continue
                # Rune đã lan có mặt trong mọi đợt của Remnant này.
                v += rg[i]+truoc*dot(moc[i])*(.07 if mode==3 else .2)
                if mode!=3:
                    o = tram[moc[i][:2]][0] if moc[i][:2] in tram else 0
                    if mode!=1 and cfg["cuoi"] and o>=cfg["cuoi"]:
                        ket += o*cfg["o"]
                for d,_,r in ru[i]:
                    if r not in lan:
                        luc += d*(1+cfg["cong"]/100 if co else 1)
                        lan = lan|{r}
                        break
            v += (luc-truoc)*(1+2*(so-k+1)/so if mode==3 else 6 if mode==1 else 1.5)
        return v,da|m,lan,luc,ket
    tong = {1<<i:dot(moc[i]) for i in bit}
    tb = sum(tong.values())/max(1,len(tong))
    def dot_trong(m):
        n = 0
        while m:
            n += tong[m&-m]
            m &= m-1
        return n
    def no_party(tt,m,k):
        """Như no_qua nhưng theo mục tiêu chung với dòng CHỌN. tt = (điểm, đã phủ, các cách chọn, điểm kể cả phần sẽ lan, 0)."""
        v,da,tia,_,_ = tt
        m &= ~da
        da |= m
        # Ước số đợt còn nổ sau: các cột chưa phủ, nhưng mỗi quả còn lại chỉ tới được chừng một cột rưỡi.
        con = round(min(dot_trong(m_cot&~da),(so-k)*1.5*tb))
        if m&m_cot:
            tia = party.no(tia,tuple(moc[i][:2] for i in bit if m>>i&1),con)
            tia = tuple((x,lan,()) for x,lan,_ in tia)
        return max(e[0] for e in tia),da,tia,max(e[0]+party.suc(e[1])*con for e in tia),0
    if party:
        no_qua = no_party
    dau = (0,0,party.dau,0,0) if party else (0,0,frozenset(lan0),sum(cfg.get(r,0) for r in lan0) if mode else 0,0)
    def cham(net):
        tt = dau
        for k,(_,m) in enumerate(net,1):
            tt = no_qua(tt,m,k)
        # Điểm bằng nhau thì lấy tuyến ít quả, dây ngắn.
        dai = sum(xa(a,b) for a,b in zip([goc]+[t for t,_ in net],[t for t,_ in net]))
        return tt[0]+tt[4]-.01*len(net)-.0001*dai-.006*sum(mep(t,m) for t,m in net if m&m_cot)
    nho_mep = {}
    def mep(t,m):
        """Cột nằm sát mép vòng nổ tới đâu (0 là giữa, 1 là mép). Điểm bằng nhau thì đặt gần cột, bấm lệch một chút vẫn trúng."""
        if (t,m) not in nho_mep:
            nho_mep[t,m] = max(min(xa(t,moc[i]) for i in bit if m>>i&1)/no,.5*max(xa(t,moc[i]) for i in bit if m>>i&1)/no)**2
        return nho_mep[t,m]
    def noi(a,b,con):
        """Các quả bắc cầu từ a tới b, né chỗ không đứng được và ghé qua mốc ven đường. None nếu không tới."""
        if dia and con>0 and xa(a,b)<=day:
            return noi_vong(a,b,con)
        ra = noi_thang(a,b,con)
        return noi_vong(a,b,con) if ra is None and dia else ra
    def noi_vong(a,b,con):
        """Bắc cầu theo đường đi bộ vòng qua tường."""
        if toi_duoc(a,b):
            return []
        ds = dia.duong(a,b,min((con+1)*day,2.5*xa(a,b)+day))
        ra, i = [], 0
        while ds and not toi_duoc(a,b):
            if len(ra)>=con:
                return None
            # Nút xa nhất trên đường mà dây còn với tới và đặt được.
            j = next((j for j in range(min(len(ds)-1,i+int(day/3)+1),i,-1) if trong(ds[j]) and toi_duoc(a,ds[j])),None)
            if j is None:
                return None
            i, a = j, (*ds[j],a[2]+(b[2]-a[2])*j/len(ds))
            ra.append((a,phu(a)))
        return ra if ds else None
    def noi_thang(a,b,con):
        ra = []
        while not toi_duoc(a,b):
            if len(ra)>=con:
                return None
            d = xa(a,b)
            toi = (con-len(ra))*day                       # còn từng này quả thì phải tới gần b tới đâu
            hop = [(t,m) for t,m in tam if xa(t,b)<=min(toi,d-day*.55) and toi_duoc(a,t)]
            for goc_lech in (0,.25,-.25,.5,-.5,.8,-.8):
                g = math.atan2(b[1]-a[1],b[0]-a[0])+goc_lech
                for s in (1,.85):
                    t = (a[0]+math.cos(g)*day*s/.092,a[1]+math.sin(g)*day*s/.092,a[2]+(b[2]-a[2])*min(1,day*s/d))
                    if xa(t,b)<=min(toi,d-day*.2) and trong(t) and toi_duoc(a,t):
                        hop.append((t,None))
            if not hop:
                return None
            # Bắc cầu không được tốn thêm quả so với đi thẳng, rồi mới ưu tiên phủ được nhiều.
            it = min(math.ceil(xa(t,b)/day-1e-6) for t,_ in hop)
            hop = [(t,phu(t) if m is None else m) for t,m in hop if math.ceil(xa(t,b)/day-1e-6)==it]
            c = max(hop,key=lambda e:(uoc(e[1]),-xa(e[0],b)))
            ra.append(c)
            a = c[0]
        return ra

    # 1. Dựng tuyến: giữ các tuyến tốt nhất theo từng số quả đã dùng.
    tang = [[] for _ in range(so+1)]
    tang[0] = [(0,[],dau)]
    hay = []
    cau = {}
    for k in range(so):
        gop = {}
        for v,net,tt in tang[k]:
            khoa = net[-1][0][:2] if net else goc[:2],tt[1],tt[2]
            if khoa not in gop or gop[khoa][0]<v:
                gop[khoa] = (v,net,tt)
        tia = sorted(gop.values(),key=lambda e:-e[0])
        # Không để mọi chỗ trống bị chiếm bởi biến thể của cùng một tuyến.
        giu, cung = [], {}
        for e in tia:
            x = e[1][-1][0][:2] if e[1] else goc[:2]
            if cung.get(x,0)<3:
                cung[x] = cung.get(x,0)+1
                giu.append(e)
            if len(giu)>=14:
                break
        time.sleep(.001)
        for v,net,tt in giu:
            a = net[-1][0] if net else goc
            hop = []
            for j,(t,m) in enumerate(tam):
                if not m&~tt[1]:
                    continue
                if toi_duoc(a,t):
                    hop.append((no_qua(tt,m,k+1),net+[(t,m)],k+1))
                elif j<40 and xa(a,t)<=(so-k)*day:
                    key = a[:2],j
                    if key not in cau:
                        cau[key] = noi(a,t,so-k-1)
                    them = cau[key]
                    if them is None or k+len(them)+1>so:
                        continue
                    x = tt
                    for i,(_,mm) in enumerate(them+[(t,m)],k+1):
                        x = no_qua(x,mm,i)
                    hop.append((x,net+them+[(t,m)],k+len(them)+1))
            for x,n,kk in sorted(hop,key=lambda e:-e[0][0])[:30]:
                # Rune đã lan còn sinh lời ở các quả sau, nên tính trước một phần để chọn tuyến.
                tang[kk].append((x[3] if party else x[0]+x[3]*(so-kk)*(.35 if mode!=3 else .8),n,x))
        hay += [e[1] for e in giu[:3]]
    hay += [e[1] for e in sorted(tang[so],key=lambda e:-e[2][0]-e[2][4])[:4]]
    hay += [[(t,phu(t)) for t in n[1:]] for n in mam]
    hay = sorted((n for n in hay if n),key=cham,reverse=True)

    def noi_nho(a,b,con):
        """Như noi, nhớ kết quả vì cùng một đoạn được hỏi nhiều lần."""
        key = a[:2],b[:2]
        if key not in cau_xa or cau_xa[key][0]<con and cau_xa[key][1] is None:
            cau_xa[key] = con,noi(a,b,con)
        ra = cau_xa[key][1]
        return ra if ra is not None and len(ra)<=con else None
    cau_xa = {}
    def chen_xa(net,thu):
        """Chen một cột còn bỏ sót vào giữa tuyến rồi bắc cầu lại hai bên, vì thêm cột thường phải dời cả quả bắc cầu."""
        da, khung = 0, []
        for t,m in net:
            if m&~da&m_cot:
                khung.append((t,m))
            da |= m
        for i in rong_i:
            if da>>i&1:
                continue
            for e in [e for e in tam if e[1]>>i&1][:8 if so<8 else 4]:
                for k in range(len(khung)+1):
                    n, a = [], goc
                    for x in khung[:k]+[e]+khung[k:]:
                        them = noi_nho(a,x[0],so-len(n)-1) if len(n)<so else None
                        if them is None:
                            break
                        n += them+[x]
                        a = x[0]
                    else:
                        thu(n)

    # 2. Sửa từng quả trên vài tuyến đứng đầu.
    def sua(net):
        v = cham(net)
        for _ in range(12):
            tot = None
            time.sleep(.001)
            def thu(n):
                nonlocal v,tot
                x = cham(n)
                if x>v+.001:
                    v,tot = x,n
            def thay(truoc,sau):
                """Thử đặt thêm một quả giữa hai đoạn, chỉ xét tâm có mốc mà các quả khác chưa phủ."""
                a = truoc[-1][0] if truoc else goc
                b = sau[0][0] if sau else None
                da = 0
                for _,m in truoc+sau:
                    da |= m
                for e in tam:
                    if e[1]&~da and toi_duoc(a,e[0]) and (b is None or toi_duoc(e[0],b)):
                        thu(truoc+[e]+sau)
            for i in range(len(net)):
                thay(net[:i],net[i+1:])
                a = net[i-1][0] if i else goc
                if i+1==len(net) or toi_duoc(a,net[i+1][0]):
                    it = net[:i]+net[i+1:]
                    thu(it)
                    for k in range(len(it)+1):
                        if k!=i:
                            thay(it[:k],it[k:])
            if rong_i:
                chen_xa(net,thu)
            if len(net)<so:
                for k in range(len(net)+1):
                    thay(net[:k],net[k:])
            # Đảo chiều một đoạn: cho rune mạnh nổ trước Remnant nhiều đợt.
            for i in range(len(net)):
                for j in range(i+1,len(net)):
                    n = net[:i]+net[i:j+1][::-1]+net[j+1:]
                    if all(toi_duoc(n[k-1][0] if k else goc,n[k][0]) for k in range(i,min(j+2,len(n)))):
                        thu(n)
            if tot is None:
                break
            net = tot
        return v,net
    xet = []
    for n in hay:
        if n not in xet:
            xet.append(n)
        if len(xet)==(5 if party else 2):
            break
    if not xet:
        return [goc]
    v,net = max((sua(n) for n in xet),key=lambda e:e[0])
    # 3. Còn thừa thuốc: bắc cầu từ quả cuối sang chỗ chưa phủ, đến khi hết thuốc hoặc hết chỗ đáng nổ.
    while len(net)<so:
        da, hop = 0, []
        for _,m in net:
            da |= m
        for e in tam:
            if e[1]&~da:
                them = noi(net[-1][0],e[0],so-len(net)-1)
                if them is not None:
                    n = net+them+[e]
                    hop.append(((cham(n)-v)/(len(them)+1),n))
        hop = max(hop,key=lambda e:e[0],default=(0,None))
        if hop[0]<=.01:
            break
        v,net = sua(hop[1])
    while net and not net[-1][1]:
        net.pop()
    return [goc]+[t for t,_ in net]


def rune_da_lan(moc,day,no,tram,cfg):
    """Rune đã lấy bởi các quả đã đặt, để không tính lại lần nữa."""
    def xa(a,b):
        return math.hypot(a[0]-b[0],a[1]-b[1])*.092
    dau, lan, xong = moc[0], [], set()
    for b in moc:
        if b[3]!="Placed" or xa(dau,b)>day+2:
            continue
        dau = b
        for p in sorted(p for p in moc if p[:2] in tram and p[3] in ("Monolith","Remnant")):
            if p in xong or xa(p,b)>no:
                continue
            xong.add(p)
            r = max((r for r in tram[p[:2]][1] if r not in lan and cfg.get(r,0)>0),
                    key=lambda r:(cfg[r],r=="Power"),default=None)
            if r:
                lan.append(r)
    return lan
