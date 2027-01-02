"""Đọc bảng Runeshape Combinations: nhìn hình rune trên từng dòng rồi tra công thức ra phần thưởng. Thuần Python."""
import base64, json, math, os, zlib
from operator import mul

HERE = os.path.dirname(os.path.abspath(__file__))
# khung chụp, tính ở 2560x1440: bắt đầu từ mép trái danh sách, co còn 2/3 nên mỗi rune cách nhau 36 px
KX, KY, KW, KH = 46, 180, 600, 924
W, H, BUOC, DAU = 400, 616, 36, 34.7


KHUNG = 28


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
            if d < .42 or cach < .04 or self.co_khung(n, x0 + dx, y + dy) < KHUNG:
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
                if vien < KHUNG and not v:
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


class BangRune:
    """Chỉ nhận dạng lại khi danh sách thay đổi. Tk chỉ vẽ kết quả."""
    def __init__(self, lop, gui):
        import threading
        self.lop, self.gui = lop, gui
        self.kq = self.cu = self.cua = None
        threading.Thread(target=self.doc, daemon=True).start()
        lop.r.after(150, self.ve)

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
        ds, gia_luc, co_cot, doc_luc, hut = [], 0, -9, 0, 0
        truoc = None
        while True:
            time.sleep(.2)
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
                # Radar có lúc hụt cột một nhịp, nên vừa thấy cột trong 3 giây là vẫn coi như có.
                if any(k.startswith(("rune:Monolith","rune:Remnant")) for _,_,_,k in m.diem):
                    co_cot = gio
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
                gia = d.get("gia_rune",{}) if time.time()-d.get("gia_rune_luc",0)<1800 else {}
                cao, dep, chu, loi = None, None, "", []
                if ds and d.get("rune_chon",True):
                    cao, dep, chu, loi = chon_bang(ds,getattr(m,"goi_rune",None),bo.ten+["Bait"],gia,d.get("div_rune",0),cau_hinh(d.get("rune_cfg")))
                self.kq = (kh, trai+round(690*k), tren, k,
                           [(yy, gia_dong(ct,gia,d.get("div_rune",0)) if d.get("rune_gia",True) else "", yy==cao, chu if yy==dep else "") for yy,_,_,ct in ds], tuple(loi)) if ds else None
            except (OSError, ValueError, KeyError, IndexError):
                self.kq = cu = None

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
            _, x,y,k,ds,loi = q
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
            self.cua.geometry(f"{max(300,round(460*k))}x{round(KH*k)}{x:+d}{y:+d}")
            cv = self.cv
            cv.delete("all")
            co = max(12,round(18*k))
            for yy, t, cao, dep in ds:
                # Vàng: thưởng cao. Xanh: rune đẹp. Một dòng đạt cả hai thì có cả hai màu.
                x = 6
                for chu, nen, mau in ((("★ "+(t or "Thưởng")) if cao else t, "#ffd24a" if cao else "#121b22", "#1d1603" if cao else "#adbac4"),
                                      (dep and "◆ "+dep, "#58c8ff", "#04151f")):
                    if not chu:
                        continue
                    i = cv.create_text(x, round(yy*KH*k/H), text=chu, anchor="w", fill=mau, font=("Segoe UI",-co,"bold"))
                    a,b,c,e = cv.bbox(i)
                    cv.tag_lower(cv.create_rectangle(a-4,b-1,c+4,e+1,fill=nen,outline="#735633" if nen=="#121b22" else nen))
                    x = c+12
            if loi:
                i = cv.create_text(6, round(ds[-1][0]*KH*k/H)+round(30*k)+6, text="\n".join(loi), anchor="nw",
                    fill="#bff7d6", font=("Segoe UI",-co,"bold"))
                a,b,c,e = cv.bbox(i)
                cv.tag_lower(cv.create_rectangle(a-4,b-2,c+4,e+2,fill="#121b22",outline="#3f8f66"))
            self.cua.deiconify()
            self.cu = q
        finally:
            self.lop.r.after(110,self.ve)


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
        self.phu = {(r,p-1,n):cap for r,p,n,cap in d["o_rune"]}

    @staticmethod
    def doc(c, sm, e, vang=None):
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
        if not tt or not div or div<=0:
            return ""
        so,r,vt = tt
        if r is None:
            return ""
        ds = []
        for (runes,mon,sl,loai),(thap,cao) in self.ct:
            if loai != 1 or (gia.get(mon) or 0)<div:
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
            ds.append((gia[mon],mon))
        if not ds:
            return ""
        v,mon = max(ds)
        if chi_tiet:
            return mon,v/div,so,self.ten[r]
        return mon+" • "+("%.2f" % (v/div)).rstrip("0").rstrip(".")+" div"


def chon_hai(ds,vang,ten,gia,div,cfg,lan=()):
    """Hai dòng đáng bấm trong bảng Runeshape Combinations: (thưởng cao nhất, rune đẹp nhất), thiếu thì None.
    Rune đẹp là rune ở ô vàng, sẽ lan sang các cột nổ sau. Rune đã lan hay dưới Ngưỡng rune thì coi như không có,
    khi đó lấy dòng dài nhất vì mỗi rune là một đợt quái."""
    cao = dep = None
    for runes,mon,sl in ds:
        d = gia.get(mon,0)*sl
        v,r = max(((cfg.get(ten[runes[i]],0),ten[runes[i]]) for i in vang if i<len(runes) and ten[runes[i]] not in lan),default=(0,None))
        if v<max(1,cfg.get("nguong",25)):
            v,r = 0,None
        c = {"runes":runes,"mon":mon,"sl":sl,"rune":r,"div":d/div if div and div>0 else 0}
        if d>0 and (not cao or (d,len(runes),runes)>cao[0]):
            cao = (d,len(runes),runes),c
        khoa = v,len(runes),sum(cfg.get(ten[x],0) for x in set(runes)),d,runes
        if not dep or khoa>dep[0]:
            dep = khoa,c
    return cao and cao[1],dep and dep[1]


def chon_chuoi(chuoi,cot,no,ten,gia,div,cfg):
    """Đi theo đúng thứ tự nổ của tuyến, chọn dòng cho từng cột. cot: {tọa độ: (vị trí rune vàng, các dòng)}.
    Trả về {tọa độ: (quả thứ mấy, dòng thưởng cao, dòng rune đẹp)}."""
    con, ra, lan = set(cot), {}, set()
    for i,t in enumerate(chuoi,1):
        for p in sorted(p for p in con if math.dist(t[:2],p)*.092<=no+.001):
            con.discard(p)
            cao,dep = chon_hai(cot[p][1],cot[p][0],ten,gia,div,cfg,lan)
            if dep:
                ra[p] = i,cao,dep
                if dep["rune"]:
                    lan.add(dep["rune"])
    return ra


def chu_rune(c):
    return c["rune"] or "%d đợt quái" % len(c["runes"])


def chu_cot(cao, dep):
    """Chữ nhỏ ở chân cột: rune đẹp và thưởng từ 1 divine."""
    ds = [dep["rune"]] if dep and dep["rune"] else []
    if cao and cao["div"]>=1:
        ds.append(("%.1f" % cao["div"]).removesuffix(".0")+" div")
    return " • ".join(ds)


def chon_bang(dong,goi,ten,gia,div,cfg):
    """dong: [(y, các rune, vị trí vàng, [(thưởng, số)])] đọc từ bảng đang mở.
    goi: (x, y, {tọa độ: (vị trí vàng, các dòng, lựa chọn theo tuyến)}).
    Trả về (y dòng thưởng cao, y dòng rune đẹp, chữ của dòng rune đẹp, [lời ghi])."""
    thay = {tuple(d[1]) for d in dong}
    x,y,cot = goi or (0,0,{})
    hop = [p for p,(_,ds,_) in cot.items() if ds and thay<={r for r,_,_ in ds}]
    loi = []
    if hop:
        vang,ds,c = cot[min(hop,key=lambda p:math.dist(p,(x,y)))]
        if c:
            loi.append("Quả %d" % c[0])
        elif any(v[2] for v in cot.values()):
            loi.append("Tuyến không tới cột này")
        cao,dep = c[1:] if c else chon_hai(ds,vang,ten,gia,div,cfg)
    else:                                # không đọc được cột: chọn theo các dòng đang thấy
        vang = [v for v in {d[2] for d in dong} if v is not None]
        cao,dep = chon_hai([(tuple(r),mon,sl) for _,r,_,ct in dong for mon,sl in ct],vang,ten,gia,div,cfg)
    def tim(c,t):
        if not c:
            return None
        y = next((d[0] for d in dong if tuple(d[1])==c["runes"]),None)
        if y is None:
            loi.append("Cuộn bảng • %s: %dx %s" % (t,c["sl"],c["mon"]))
        return y
    a,b = tim(cao,"Thưởng cao"),tim(dep,"Rune đẹp")
    return a,b,chu_rune(dep) if dep else "",loi


class DiaHinh:
    """Từ điểm này kéo dây tới điểm kia có được không, tính theo quãng đường đi bộ vòng qua tường như RunecraftHelper."""
    NHIEU = 30           # số lần dò đường dài tối đa cho một lần tính tuyến

    def __init__(self, luoi, day, B=3):
        self.B, self.luoi, self.tho = B, luoi, None
        self.di, self.day, self.nut, self.vung_gan, self.vung_xa, self.nho, self.ke = luoi.di_duoc, day, {}, {}, {}, {}, {}
        self.lan_do = 0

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
                    if s not in self.vung_gan:
                        self.vung_gan[s] = self.lan(s,self.day)
                    g = self.vung_gan[s].get(t)
                    ok = bool(g) and g[0]+math.dist(t,q)<=self.day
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


def ten_gon(r,cfg):
    """Tên tắt của rune đẹp (đạt Ngưỡng rune), rỗng nếu không đáng hiện."""
    if not r or cfg.get(r,0)<max(1,cfg.get("nguong",25)):
        return ""
    return (r if len(r)<6 else r[:3]).lower()


def ve_nhan(cv, ds, w, h, tranh=()):
    """Nhãn ngắn cạnh cột. Cùng một cột thì gộp, và né số thứ tự của mìn."""
    gop = []
    for x,y,ten in ds:
        cu = next((g for g in gop if abs(g[0]-x)<2 and abs(g[1]-y)<2),None)
        if not cu:
            gop.append([x,y,[ten]])
        elif ten.endswith("D"):
            cu[2].append(ten)
        else:
            cu[2].insert(0,ten)
    o = [(a,b,9,9) for a,b in tranh]
    for x,y,ten in sorted(gop,key=lambda p:p[1]):
        ten = " ".join(ten)
        i = cv.create_text(0,0,text=ten,font=("Segoe UI",-12,"bold"),
                           fill="#68f5ca" if ten.endswith("D") else "#ffe392",tags="tuyen_rune")
        a,b,c,d = cv.bbox(i)
        u,v = (c-a)/2+2,(d-b)/2
        xx = max(u+1,min(w-u-1,x))
        yy = min((z for z in range(round(v)+1,int(h-v),2)
                  if all(abs(z-t)>=v+r+1 or abs(xx-s)>=u+l for s,t,l,r in o)),
                 key=lambda z:abs(z-y+v+5),default=max(v,min(h-v,y)))
        o.append((xx,yy,u,v))
        if abs(yy-y)>v+8:
            cv.create_line(x,y,xx,yy,fill="#ffce6d",tags="tuyen_rune")
        cv.create_oval(x-2,y-2,x+2,y+2,fill="#ffda67",outline="#26190e",tags="tuyen_rune")
        cv.create_rectangle(xx-u,yy-v,xx+u,yy+v,fill="#171c22",outline="",tags="tuyen_rune")
        cv.coords(i,xx,yy)
        cv.tag_raise(i)


def dem_bom(c, game):
    """Bộ đếm Expedition. Phân biệt hết thuốc với không đọc được HUD."""
    import struct, re
    try:
        p = c.ptr(game+776)
        for i in (103,10,17,1,1,0,0,0):
            a,b = struct.unpack("<QQ", c.doc(p+16,16))
            if not i*8 < b-a <= 32768:
                return
            p = c.ptr(a+i*8)
            if not p or not c.ptr(p+360)&2048:
                return
        for off in (1168,856):
            buf,n,cap = struct.unpack("<16sQQ",c.doc(p+off,32))
            if 0<n<=cap and n<=18:
                raw = buf[:2*n] if cap<8 else c.doc(struct.unpack_from("<Q",buf)[0],2*n)
                m = re.fullmatch(r"\s*([0-9]{1,2})(?:\s*/\s*[0-9]{1,2})?\s*",raw.decode("utf-16le"))
                if m and int(m[1])<=30:
                    return int(m[1])
    except (OSError,struct.error,UnicodeError):
        return None


def chia_cum(moc,day,goc=None,cua=None):
    """Chia các mốc về đúng expedition: {kíp nổ: [quả đã đặt theo thứ tự, rồi các mốc]}.
    Mỗi kíp lan dần sang mốc sát nhất, nên hai bãi cạnh nhau tách ở khoảng trống giữa chúng.
    Mốc cách mọi bãi hơn một đoạn dây là của expedition chưa thấy kíp, bỏ ra ngoài."""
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
            gan[p] = min((xa(k,p)*1.1,n) for n,k in enumerate(kip))
    while gan:
        p = min(gan,key=gan.get)
        d,n = gan.pop(p)
        k = kip[n]
        if d-.1*xa(k,p)>day:
            break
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
            if sum(q[3]=="Marker" for q in nhom)>(3 if cot==1 else 7):
                for q in nhom:
                    gan.pop(q,None)
                continue
        ra[k].append(p)
        for q in gan:
            moi = xa(p,q)+.1*xa(k,q),n
            if moi<gan[q]:
                gan[q] = moi
    return ra


def dat_bom(moc, so, day, no, uu, luoi, gia, tru_da_dat=False, tram=None, cfg=None, dia=None):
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
    net = xep_bom(goc,dich,so,day,no,gia,tram or {},cfg,trong,rune_da_lan(moc,day,no,tram or {},cfg),uu,dia)
    trung = {p for p in dich if any(xa(p,b)<=no+.001 for b in net[1:])}
    return net,trung,dich,len(cu)


def da_bam_no(c, sm):
    """Kíp nổ đã được bấm chưa: trạng thái "activated" của đối tượng, như bản RunecraftHelper của GameHelper."""
    import struct
    try:
        a,b = struct.unpack("<QQ",c.doc(sm+352,16))
        n = (b-a)//8
        if not 0<n<=256:
            return False
        gia, ten = struct.unpack(f"<{n}q",c.doc(a,n*8)), c.ptr(c.ptr(sm+344)+16)
        for i,v in enumerate(gia):
            buf,dai,cap = struct.unpack("<16sQQ",c.doc(ten+i*192,32))
            if dai==9 and (buf[:9] if cap<16 else c.doc(struct.unpack_from("<Q",buf)[0],9))==b"activated":
                return v != 0
    except (OSError,struct.error,TypeError):
        pass
    return False


class CanhNo:
    """Theo một expedition để biết lúc nào nối xong và lúc nào đã nổ. Quả đặt theo mã đối tượng trong game."""
    CHO = 1          # quả biến mất phải kéo dài từng này giây mới coi là nổ

    def __init__(self):
        self.da, self.thay_hud, self.xong, self.luc = set(), False, False, None

    def xet(self, qua, con, hud, con_lai, mat_kip, gio):
        """qua: mã các quả của bãi này. con: mã mọi quả còn thấy. hud: số quả còn lại, None là không đọc được.
        con_lai: số quả còn lại tính theo tuyến. mat_kip: đứng sát mà kíp nổ không còn.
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
            return "no" if gio-self.luc >= self.CHO else "cho"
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
    for i,t in enumerate(net[1:]):
        mau = "#62ead4" if i else "#ffdf6b"
        for ds in tron(t,no/.092):
            ra.append(("vong",ds,mau,1 if i else 2,""))
    for i,t in enumerate(net[1:]):
        q = chieu(mt,*t[:3],w,h)
        if q and 0<q[0]<w and 0<q[1]<h:
            ra.append(("so",[q],"#62ead4" if i else "#ffdf6b",1,t[3][4:]))
    for u,v,z,chu in chon:
        q = chieu(mt,u,v,z,w,h)
        if q and 0<q[0]<w and 0<q[1]<h:
            ra.append(("chon",[q],"#ffe392",1,chu))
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
                i = cv.create_text(a,b+20,text=chu,fill=mau,anchor="n",justify="center",font=("Segoe UI",-13,"bold"))
                x,y,u,v = cv.bbox(i)
                cv.tag_lower(cv.create_rectangle(x-5,y-2,u+5,v+2,fill="#121b22",outline=""),i)
                continue
            cv.create_oval(a-r,b-r,a+r,b+r,fill="#10292b",outline=mau,width=net)
            cv.create_text(a,b,text=chu,fill="white",font=("Segoe UI",-13,"bold"))


def nhat(mau, dam):
    """Pha màu về xám tối. Canvas trên bản đồ dùng chung với Radar nên không làm trong suốt riêng được."""
    k = .25+.75*max(15,min(100,dam))/100
    return "#"+"".join("%02x" % round(int(mau[i:i+2],16)*k+38*(1-k)) for i in (1,3,5))


def ve_ke_hoach(cv,net,chu,lon,he_so,w,h,tiep=False,dau=0,dam=45):
    """Vòng liền: vùng nổ của từng quả. Vòng đứt: tầm dây, quả kế phải nằm trong vòng đó."""
    tag = "tuyen_rune"
    so,_,txt = chu.partition("|")
    so = [float(v) for v in so.split(";")] if so else []
    no,day,tam = (so+[0,0,0])[:3]
    def vong(p,r,mau,day_net,**k):
        rx,ry = [r*math.sqrt(2)*v for v in he_so]
        cv.create_oval(p[0]-rx,p[1]-ry,p[0]+rx,p[1]+ry,outline=mau,width=day_net,tags=tag,**k)
    if day and tam:
        for p in net[:1] if tam==1 else net[:-1]:
            vong(p,day,nhat("#e0a94e",dam*.6),1,dash=(2,6))
    if no:
        for i,p in enumerate(net[1:],1):
            vong(p,no,nhat("#ffdf6b" if i==1 else "#62ead4",dam),1)
    if len(net)>1:
        cv.create_line(net,fill=nhat("#62ead4",dam),width=1,tags=tag)
        r = 7 if lon else 5
        for i,(a,b) in enumerate(net):
            cv.create_oval(a-r,b-r,a+r,b+r,fill="#10292b",outline=nhat("#ffdf6b" if i==1 else "#62ead4",dam),tags=tag)
            cv.create_text(a,b,text=str(i+dau) if i else ("+" if tiep else "D"),fill="white",font=("Segoe UI",r,"bold"),tags=tag)
    if txt and lon:
        i = cv.create_text(w/2,h*.12,text=txt,fill="#ffdf93",font=("Segoe UI",-14,"bold"),tags=tag)
        a,b,c,d = cv.bbox(i)
        cv.create_rectangle(a-12,b-6,c+12,d+6,fill="#111a20",outline="#9e7940",tags=tag)
        cv.tag_raise(i)


# Điểm chuỗi độc lập với giá bán của phần thưởng.
DIEM_RUNE = dict.fromkeys("Adaptive Arcane Bloodletting Celestial Cold Cyclonic Earth Electrocuting Fire Gasp Lightning Momentum Moon Prismatic Protective Rage Sky Stone Tempest Tidal Toxic Vision Ward".split(),10)
DIEM_RUNE.update(Opulent=100,Bond=75,Death=75,Power=75,Oath=50,Rebirth=50,Time=50,Life=25,Soul=25,Bait=0,Wisdom=0)
DIEM_RUNE = dict(sorted(DIEM_RUNE.items(),key=lambda a:(-a[1],a[0])))
CAU = dict(mode=2,nguong=25,cot=20,o=5,gia=10,cuoi=7,cong=50,tam=1)


def cau_hinh(q):
    g = {**CAU,**DIEM_RUNE}
    if isinstance(q,dict):
        for k,v in q.items():
            if k in g and type(v) is int:
                g[k] = min({"mode":3,"cuoi":16,"tam":2}.get(k,100),max(0,v))
    return g


def bang_diem(b,than,L,N,hang,px,d):
    trang = getattr(b,"trang_rune",0)
    cfg = cau_hinh(d.get("rune_cfg"))
    h = hang()
    for i,t in enumerate(("Hiển thị","Rune","Monolith")):
        N(h,t,lambda j=i:setattr(b,"trang_rune",j),i==trang).pack(side="left",padx=(0,5))
    if not trang:
        return False
    def dat(k,v):
        b.dat(rune_cfg={**cau_hinh(b.d.get("rune_cfg")),k:v})
    if trang==1:
        page = getattr(b,"rune_page",0)
        h = hang()
        for j in range(5):
            N(h,str(j+1),lambda j=j:setattr(b,"rune_page",j),page==j).pack(side="left",padx=2)
        N(h,"Mặc định",lambda:b.dat(rune_cfg={**cfg,**DIEM_RUNE})).pack(side="right")
        ds = [(k,k) for k in list(DIEM_RUNE)[8*page:8*page+8]]
        L(than,"Gõ điểm từ 0 tới 100. 0 điểm là bỏ qua.","#9eb1bf",12).pack(anchor="w")
    else:
        h = hang()
        for i,t in enumerate(("Monolith","Rune","Rune + Monolith","Party")):
            N(h,t,lambda j=i:dat("mode",j),cfg["mode"]==i).pack(side="left",padx=(0,4))
        h = hang()
        L(h,"Vòng tầm dây",width=18,anchor="w").pack(side="left")
        for i,t in enumerate(("Tắt","Quả đầu","Mọi quả")):
            N(h,t,lambda j=i:dat("tam",j),cfg["tam"]==i).pack(side="left",padx=(0,4))
        ds = [("nguong","Ngưỡng rune"),("cot","Điểm mỗi cột"),("o","Điểm mỗi ô"),("gia","Điểm mỗi Divine"),("cuoi","Số ô cột kết"),("cong","Power tăng (%)")]
        if cfg["mode"]==3:
            ds = [ds[0],ds[-1]]
        L(than,"Party • Lấy rune mạnh sớm, rồi tới Remnant nhiều đợt quái. Bỏ qua giá và rương." if cfg["mode"]==3 else "Rune mạnh đi trước để lan sang các đợt sau. Mỗi ô là một đợt quái. Không tính quái ở cọc đầu lâu.","#9eb1bf",12,wraplength=px(370)).pack(anchor="w")
    for k,t in ds:
        h = hang()
        L(h,t,width=18,anchor="w").pack(side="left")
        b.o_so(h,"rune_"+k,cfg[k],lambda v,k=k:dat(k,v),0,16 if k=="cuoi" else 100,rong=5)
        N(h,"Bỏ qua" if trang==1 else "Đặt lại",lambda k=k:dat(k,0 if trang==1 else CAU[k])).pack(side="left",padx=6)
    return True


def xep_bom(goc,dich,so,day,no,gia,tram,cfg,trong,lan0=(),uu=True,dia=None):
    """Chọn tâm nổ cho cả chuỗi cùng lúc: rune đáng lan đi trước, Remnant nhiều đợt quái theo sau.
    Mỗi ô của Remnant là một đợt quái. Quái ở cọc đầu lâu (Marker) không rơi đồ nên không tính.
    Dựng nhiều tuyến song song rồi sửa từng quả (dời, chèn, bỏ) đến khi điểm không tăng nữa."""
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
    theo = {}
    for n,t in enumerate(tho):
        if n%150==149:
            time.sleep(.001)
        m = phu(t)
        if not m or len(theo.get(m,()))>1:
            continue
        t = ganh(t)
        if t is None:
            continue
        m = phu(t)
        cu = theo.setdefault(m,[])
        if m and len(cu)<2 and all(xa(t,c)>no*.5 for c in cu):
            cu.append(t)
    tam = sorted(((t,m) for m,ds in theo.items() if m for t in ds),key=lambda e:(-uoc(e[1]),xa(goc,e[0]),e[0]))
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
    dau = (0,0,frozenset(lan0),sum(cfg.get(r,0) for r in lan0) if mode else 0,0)
    def cham(net):
        tt = dau
        for k,(_,m) in enumerate(net,1):
            tt = no_qua(tt,m,k)
        # Điểm bằng nhau thì lấy tuyến ít quả, dây ngắn.
        dai = sum(xa(a,b) for a,b in zip([goc]+[t for t,_ in net],[t for t,_ in net]))
        return tt[0]+tt[4]-.01*len(net)-.0001*dai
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
                tang[kk].append((x[0]+x[3]*(so-kk)*(.35 if mode!=3 else .8),n,x))
        hay += [e[1] for e in giu[:3]]
    hay += [e[1] for e in sorted(tang[so],key=lambda e:-e[2][0]-e[2][4])[:4]]
    hay = sorted((n for n in hay if n),key=cham,reverse=True)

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
        if len(xet)==2:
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
