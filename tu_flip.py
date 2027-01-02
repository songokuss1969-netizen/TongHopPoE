"""Currency Exchange. Chỉ chạy phiên người dùng bật, không tiếp tục lệnh dở sau khi khởi động lại."""
import ctypes,threading,time,re

khoa=threading.Lock()
dung=threading.Event()
tt=dict(chay=False,bao="Chưa chạy",nhatky=[])


def bao(s):
    with khoa:
        tt.update(bao=s,nhatky=(tt["nhatky"]+[time.strftime("%H:%M:%S  ")+s])[-30:])


def danh_sach(q):
    ds=q.get("keo")
    if not isinstance(ds,list) or not 1<=len(ds)<=10:
        raise ValueError("Chọn từ 1 đến 10 kèo.")
    for k,tren in (("vong",100),("phut",240),("vang",100000000),("von",1000000)):
        if type(q.get(k))!=int or not 1<=q[k]<=tren:
            raise ValueError("Kiểm tra số vòng, thời gian, vốn và vàng tối đa.")
    ra=[]
    for c in ds:
        if not isinstance(c,dict) or c.get("kind") not in ("maker","loop"):
            raise ValueError("Chỉ hỗ trợ kèo đổi vòng.")
        p,a=c.get("ten"),c.get("so")
        if not isinstance(p,list) or not isinstance(a,list) or len(p)!=len(a) or not 3<=len(p)<=6:
            raise ValueError("Kèo thiếu dữ liệu.")
        if not all(isinstance(t,str) and re.fullmatch("[A-Za-z0-9 '.,():+/-]{2,90}",t) for t in p):
            raise ValueError("Tên currency không hợp lệ.")
        if not all(type(v)==int and 1<=v<=99999 for v in a) or p[0]!=p[-1] or a[-1]<=a[0] or a[0]>q["von"]:
            raise ValueError("Kèo không sinh lời hoặc vượt vốn cho mỗi vòng.")
        if p[0]!=ds[0]["ten"][0]:
            raise ValueError("Chọn các kèo dùng cùng currency vốn.")
        for i in range(len(a)-1):
            if p[i]==p[i+1]:
                raise ValueError("Trùng currency.")
            ra.append((p[i],a[i],p[i+1],a[i+1]))
    return ra


def phien(q,san,ghi=bao):
    ds=danh_sach(q)
    vang=q["vang"]
    for v in range(q["vong"]):
        for j,buoc in enumerate(ds):
            san.kiem()
            ten,n,mon,m=buoc
            ghi(f"Vòng {v+1} · bước {j+1}/{len(ds)} · {n} {ten} → {m} {mon}")
            phi=san.dien(buoc)
            if phi>vang or phi<0:
                raise ValueError("Vượt ngân sách vàng. Chưa gửi bước này.")
            san.kiem()
            if q.get("thu",True) is not False:
                ghi(f"Đã kiểm tra bước đầu, phí {phi:,} vàng. Chưa đặt lệnh.")
                return
            san.dat(buoc,phi)
            vang-=phi
            ghi(f"Đã bấm đặt một lần. Đang chờ khớp đủ · còn {vang:,} vàng trong hạn mức.")
            san.nhan(buoc,q["phut"]*60)
            ghi(f"Đã nhận {mon}.")
    ghi("Hoàn thành số vòng đã chọn.")


def chay(q):
    san=None
    try:
        bao("Mở Currency Exchange ở cửa sổ trước trong 60 giây. Esc để dừng.")
        san=San()
        phien(q,san)
    except Exception as e:
        bao("Dừng · "+str(e)[:160]+". Kiểm tra lệnh trên sàn trước khi chạy lại.")
    finally:
        if san:
            san.c.dong()
        with khoa:
            tt["chay"]=False


def api(q):
    with khoa:
        if q.get("lam")=="chay":
            if tt["chay"]:
                raise ValueError("Phiên đang chạy.")
            danh_sach(q)
            dung.clear()
            tt.update(chay=True,bao="Đang mở",nhatky=[])
            threading.Thread(target=chay,args=(q,),daemon=True).start()
        elif q.get("lam")=="dung":
            dung.set()
        return dict(tt)


class San:
    def __init__(self):
        from tui_may import Man
        from tui_nhat import Chuot
        from overlay import ChiSo
        from tui_atlas_doc import Doc
        self.m=Man()
        self.ch=Chuot(self.m)
        self.u=self.m.u
        end=time.monotonic()+60
        while not self.ch.truoc():
            self.cho(.1)
            if time.monotonic()>end:
                raise ValueError("Chưa vào game")
        self.h=self.ch.truoc()
        pid=self.m.w.DWORD()
        self.u.GetWindowThreadProcessId(self.h,ctypes.byref(pid))
        self.c=ChiSo(pid.value)
        self.d=Doc(self.c)

    def cho(self,t):
        if dung.wait(t) or self.ch.giu(27):
            raise ValueError("Đã yêu cầu dừng")

    def truoc(self):
        self.cho(0)
        if self.ch.truoc()!=self.h or self.m.khung(self.h)!=self.kh:
            raise ValueError("Đã rời game hoặc đổi kích thước")

    def o(self,*path):
        p=self.root
        for i in path:
            p=self.d.con(p)[i]
            if not self.d.co(p)&2048:
                raise ValueError("Ô giao dịch bị ẩn")
        return p

    def chu(self,p):
        return (self.d.chuoi(self.d.doc(p+1168,32)) or self.d.chuoi(self.d.doc(p+856,32)) or "").strip()

    def doc(self,*path):
        return self.chu(self.o(*path))

    def kiem(self,chon=False):
        self.kh=self.m.khung(self.h)
        self.truoc()
        d=self.d
        d.wh=self.kh[2:]
        d.nho={}
        self.root=d.con(d.goc_ui()[1])[125]
        if not d.co(self.root)&2048 or self.doc(1,1)!="Currency Exchange" or self.doc(6)!="I Want" or self.doc(9)!="I Have":
            raise ValueError("Hãy mở Currency Exchange")
        if bool(d.co(d.con(self.root)[21])&2048)!=chon:
            raise ValueError("Kiểm tra bảng chọn currency")

    def bam(self,p,ctrl=False):
        self.truoc()
        u=self.u
        x,y,w,h=self.d.vt(p)
        a,b,r,s=self.kh
        x,y=round(x+w/2),round(y+h/2)
        if not (w>0 and h>0 and 0<x<r and 0<y<s and u.SetCursorPos(a+x,b+y)):
            raise ValueError("Sai tọa độ")
        self.cho(.06)
        self.truoc()
        pt=self.m.w.POINT()
        if not u.GetCursorPos(ctypes.byref(pt)) or (pt.x,pt.y)!=(a+x,b+y) or u.GetAncestor(u.WindowFromPoint(pt),2)!=self.h:
            raise ValueError("Chuột đã di chuyển hoặc game bị che")
        if any(self.ch.giu(k) for k in (1,16,17,18)):
            raise ValueError("Hãy thả chuột và phím bổ trợ")
        if ctrl:
            u.keybd_event(17,0,0,0)
        try:
            u.mouse_event(2,0,0,0,0)
            u.mouse_event(4,0,0,0,0)
        finally:
            if ctrl:
                u.keybd_event(17,0,2,0)
        self.cho(.25)

    def go(self,p,s):
        self.bam(p)
        key=self.u.keybd_event
        self.truoc()
        key(17,0,0,0)
        try:
            key(65,0,0,0)
            key(65,0,2,0)
        finally:
            key(17,0,2,0)
        for a in str(s).lower():
            self.cho(.025)
            self.truoc()
            k=self.u.VkKeyScanW(ord(a))
            if not 0<=k<256:
                raise ValueError("Không gõ được "+a)
            key(k,0,0,0)
            key(k,0,2,0)
        self.cho(.35)

    def tim(self,p,ten,sau=7):
        if not self.d.co(p)&2048:
            return
        if self.chu(p).casefold()==ten.casefold():
            yield p
        if sau:
            for q in self.d.con(p):
                yield from self.tim(q,ten,sau-1)

    def chon(self,i,ten):
        if self.doc(i,0)==ten:
            return
        self.bam(self.o(i))
        self.kiem(True)
        if self.doc(21,3)!=self.doc(i-1):
            raise ValueError("Sai chiều đổi")
        self.bam(self.o(21,5,2,1,0))
        self.go(self.o(21,4,0),ten)
        self.kiem(True)
        ds=list(self.tim(self.o(21,6,1),ten))
        if self.doc(21,4,0).casefold()!=ten.casefold() or len(ds)!=1:
            raise ValueError("Không xác định được "+ten)
        self.bam(ds[0])
        self.kiem()
        if self.doc(i,0)!=ten:
            raise ValueError("Chọn sai currency")

    def trong(self):
        return self.doc(18)=="0/10" and not self.d.con(self.o(19,2))

    def mau(self):
        return self.doc(10,0),int(self.doc(8).replace(",","")),self.doc(7,0),int(self.doc(5).replace(",",""))

    def phi(self,b):
        self.kiem()
        if not self.trong() or self.mau()!=b or self.doc(16,0).lower()!="place order":
            raise ValueError("Sai tên, số lượng hoặc có lệnh khác")
        return int(self.doc(15).replace(",",""))

    def dien(self,b):
        if not self.trong():
            raise ValueError("Chỉ chạy khi danh sách lệnh trống")
        a,n,t,m=b
        if self.doc(10,0)==t:
            self.bam(self.o(10),True)
            self.kiem()
        self.chon(7,t)
        self.chon(10,a)
        self.go(self.o(8),n)
        self.go(self.o(5),m)
        return self.phi(b)

    def dat(self,b,phi):
        if self.phi(b)!=phi:
            raise ValueError("Phí thay đổi")
        self.bam(self.o(16))

    def nhan(self,b,sec):
        end=time.monotonic()+sec
        while time.monotonic()<end:
            for _ in range(10):
                self.cho(.1)
                self.truoc()
            self.kiem()
            ds=self.d.con(self.o(19,2))
            if len(ds)!=1 or self.doc(18)!="1/10":
                if self.trong() and end-time.monotonic()>sec-5:
                    continue
                raise ValueError("Không xác nhận được lệnh duy nhất")
            p=ds[0]
            if not any(list(self.tim(p,t)) for t in ("Order Completed","Completed","Order Complete")):
                continue
            if not all(list(self.tim(p,str(t))) or isinstance(t,int) and list(self.tim(p,f"{t:,}")) for t in b):
                raise ValueError("Không đối chiếu được lệnh đã khớp")
            self.bam(p,True)
            self.cho(.8)
            self.kiem()
            if not self.trong():
                raise ValueError("Chưa nhận đủ")
            return
        raise ValueError("Hết thời gian chờ, giữ nguyên lệnh")

