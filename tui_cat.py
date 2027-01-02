"""Cất đồ theo yêu cầu, chỉ bấm sau khi người dùng yêu cầu."""
import ctypes
import threading
import time
from tui_doc import O, co_luoi

# Mặt nạ chữ STASH và INVENTORY trên nền vàng từ ảnh giao diện tiếng Anh.
RUONG=(48,13329784368,13300535392,13296865472,13338874240,13322752384,13326424464,13296996592)
TUI=(8,1846032739896711240,663931442480842952,519745885928982984,440932889254003272,447688294575312460,461271658012018764,487576232477589580)


def cau_hinh(q):
    q=q if isinstance(q,dict) else {}
    ms=q.get("ms")
    ds=q.get("giu")
    return {"ms":min(500,max(50,ms)) if type(ms) is int else 100,
            "giu":sorted({i for i in ds if type(i) is int and 0<=i<60}) if isinstance(ds,list) else []}


def tim(m,kh,s,phai):
    x,y,w,h=kh
    cx=x+w-round(334*s) if phai else x+round(320*s)
    l=cx-round(112*s)
    px=m.chup(l,y,round(224*s),round(128*s),224,128)
    if not px:
        return
    mau,n=(TUI,62) if phai else (RUONG,36)
    mask=(1<<n)-1
    tot=0
    kq=None
    for dx in (0,1):
        dong=[]
        for j in range(128):
            g=px[1+3*(224*j+dx):3*224*(j+1):6]
            dong.append(sum(1<<i for i,v in enumerate(g) if v<144))
        for j in range(16,96):
            if (dong[j]>>42 & ((1<<28)-1)).bit_count()>12:
                continue
            for i in range(56-n//2-14,56-n//2+15):
                if (dong[j]>>i & mask).bit_count()>n//4:
                    continue
                a=b=0
                for k,t in enumerate(mau):
                    r=(dong[j+2*k]>>i)&mask
                    a+=(r&t).bit_count()
                    b+=r.bit_count()+t.bit_count()
                v=2*a/b
                if v>tot:
                    tot=v
                    kq=(l+round((2*i+n+dx)*s),y+round((j+8)*s))
    if tot>=.56:
        return kq


def tieu_de(m,p,s,phai):
    n,mau=(62,TUI) if phai else (36,RUONG)
    px=m.chup(p[0]-round(n*s),p[1]-round(8*s),round(2*n*s),round(16*s),n,8)
    if not px:
        return False
    a=b=0
    for j,t in enumerate(mau):
        r=sum(1<<i for i,v in enumerate(px[j*n*3+1:(j+1)*n*3:3]) if v<144)
        a+=(r&t).bit_count()
        b+=r.bit_count()+t.bit_count()
    return 2*a/b>=.49


def cac_tui(m,kh):
    """Từng chỗ trông đúng là túi đang mở: cỡ, tâm tiêu đề, khung lưới."""
    x,y,w,h=kh
    if w<h*1.4:
        return
    for s in dict.fromkeys([h/1080,w/1920,1,h/1042]):
        if not .55<=s<=h/860:
            continue
        t=tim(m,kh,s,True)
        if not t or not tieu_de(m,t,s,True):
            continue
        rect=t[0]-round(316*s),t[1]+round(519*s),round(633*s),round(263*s)
        if rect[0]+rect[2]>x+w or rect[1]+rect[3]>y+h:
            continue
        px=m.chup(*rect,12*O,5*O)
        if px and co_luoi(px)>=.72:
            yield s,t,rect


def co_ruong(m,kh,s,t):
    """Tâm tiêu đề Stash nếu nó đang mở ngang hàng với túi."""
    r=tim(m,kh,s,False)
    if r and abs(r[1]-t[1])<=6*s and tieu_de(m,r,s,False):
        return r


def luoi(m,kh):
    for s,t,rect in cac_tui(m,kh):
        r=co_ruong(m,kh,s,t)
        if r:
            return s,r,t,rect


def toa_do(rect,giu):
    x,y,w,h=rect
    return [(x+round((i%12+.5)*w/12),y+round((i//12+.5)*h/5))
            for cot in range(12) for i in range(cot,60,12) if i not in giu]


def bat(may):
    return (may.dat.get("plugin") or {}).get("cat",False) and may.dat.get("hien",True)


def chay(may,ngung,chuot,day=False):
    """day: giữ thêm Shift để đồ vào đúng tab đang mở, không theo Affinity."""
    m=may.m
    for _ in range(15):                                       # vừa bấm nút thì đợi game nhận lại cửa sổ
        h=chuot.truoc()
        if h or ngung.wait(.02):
            break
    if not h or not bat(may):
        return
    kh=m.khung(h)
    if not kh:
        return
    cfg=cau_hinh(may.dat.get("cat_cfg"))
    shift=False                                               # tool đang tự giữ Shift
    def dung():
        return (ngung.is_set() or not bat(may) or chuot.truoc()!=h or m.khung(h)!=kh
                or any(chuot.giu(k) for k in ((27,1,2,18,91,92) if shift else (27,1,2,16,18,91,92))))
    for _ in range(100):
        if not any(chuot.giu(k) for k in (16,17,18)):
            break
        if ngung.wait(.02):
            return
    else:
        return
    if dung():
        return
    info=luoi(m,kh)
    if not info:
        return
    s,r,t,rect=info
    def mo():
        return not dung() and tieu_de(m,r,s,False) and tieu_de(m,t,s,True)
    def vi_tri():
        p=m.w.POINT()
        if m.u.GetCursorPos(ctypes.byref(p)):
            return p.x,p.y
    def lech():
        """Tay cầm chuột rung vài điểm ảnh thì bỏ qua, kéo chuột đi thì dừng."""
        p=vi_tri()
        return not p or max(abs(p[0]-cu[0]),abs(p[1]-cu[1]))>8*s
    goc=cu=vi_tri()
    if not goc or not mo() or chuot.giu(17):
        return
    u=m.u
    try:
        u.keybd_event(162,0,0,0)
        if day:
            shift=True
            u.keybd_event(160,0,0,0)
        for x,y in toa_do(rect,cfg["giu"]):
            if not mo() or lech() or not chuot.giu(17) or day and not chuot.giu(16):
                return
            if not u.SetCursorPos(x,y):
                return
            cu=(x,y)
            if ngung.wait(.018) or not mo() or lech() or day and not chuot.giu(16):
                return
            if chuot.bam(h,17):
                return
            if ngung.wait(cfg["ms"]/1000):
                return
    finally:
        if day:
            u.keybd_event(160,0,2,0)
        u.keybd_event(162,0,2,0)
        if not dung() and not lech():
            u.SetCursorPos(*goc)


def doi(may,day=False):
    if getattr(may,"cat_dang",None):
        may.cat_dang.set()
        return
    if not bat(may):
        return
    stop=may.cat_dang=threading.Event()
    def viec():
        try:
            from tui_nhat import Chuot
            chay(may,stop,Chuot(may.m),day)
        finally:
            may.cat_dang=None
    threading.Thread(target=viec,daemon=True).start()


KIEU=(("Tự chia tab","Đồ tự vào tab theo Affinity (Ctrl + click)"),
      ("Vào tab này","Tất cả vào tab đang mở (Ctrl + Shift + click)"))


def cai_dat(b,than,L,N,hang,px,d):
    if not b.chon:
        cfg=cau_hinh(d.get("cat_cfg"))
        def dat(**q):
            b.dat(cat_cfg={**cfg,**q})
        L(than,"Cất đồ vào Stash", "#82e0cb",15,True).pack(anchor="w")
        L(than,"Mở Stash và túi đồ, rồi bấm nút cạnh túi:", "#b4c5d3",12).pack(anchor="w",pady=(6,0))
        for ten,y in KIEU:
            h=hang()
            L(h,ten,"#82e0cb",13,True,width=11,anchor="w").pack(side="left")
            L(h,y,"#b4c5d3",12).pack(side="left")
        L(than,"Dừng: nhấn Esc hoặc kéo chuột.", "#b4c5d3",12).pack(anchor="w",pady=(0,4))
        h=hang()
        L(h,"Delay (ms)",width=11,anchor="w").pack(side="left")
        for v in (50,75,100,150,250,500):
            N(h,str(v),lambda v=v:dat(ms=v),v==cfg["ms"]).pack(side="left",padx=1)
        giu=set(cfg["giu"])
        h=hang()
        L(h,"Ô xanh: giữ lại. Ô tối: cất đi.", "#82e0cb").pack(side="left")
        N(h,"Bỏ hết ô giữ",lambda:dat(giu=[])).pack(side="right")
        luoi=b.tk.Frame(than,bg="#12161a")
        luoi.pack(anchor="w",pady=4)
        for i in range(60):
            o=L(luoi,"✓" if i in giu else "", "#101b21",13,True,
                "#82e0cb" if i in giu else "#2c3844",width=4,pady=px(4),cursor="hand2")
            o.grid(row=i//12,column=i%12,padx=1,pady=1)
            o.bind("<ButtonRelease-1>",lambda e,i=i:b.chay(lambda:dat(giu=sorted(giu^{i}))))
        L(than,"Món chiếm nhiều ô thì đánh dấu hết các ô đó. Game để tiếng Anh. Phím tắt dùng kiểu Tự chia tab.", "#e9c482",12,wraplength=px(400)).pack(anchor="w",pady=4)
    b.ve_phim(than,L,N,hang,px,d)



class NutCat:
    """Nút cạnh trái lưới túi, hiện khi túi mở. Luồng dò không điều khiển chuột."""
    def __init__(self,lop):
        self.lop,self.may=lop,lop.may
        self.cua=self.moc=self.cu=None                        # moc: khung game, cỡ, tâm tiêu đề túi, khung lưới, tâm tiêu đề Stash
        self.dang=False
        lop.r.after(250,self.nhip)

    def nhin(self,kh):
        m,c=self.may.m,self.moc
        if c and c[0]==kh and tieu_de(m,c[2],c[1],True):
            _,s,t,rect,r=c
            return kh,s,t,rect,r if r and tieu_de(m,r,s,False) else co_ruong(m,kh,s,t)
        dau=None
        for s,t,rect in cac_tui(m,kh):
            r=co_ruong(m,kh,s,t)
            if r:
                return kh,s,t,rect,r
            dau=dau or (kh,s,t,rect,None)
        return dau

    def do(self):
        m=self.may.m
        try:
            while bat(self.may):
                h=m.truoc()
                kh=m.khung(h) if h else None
                self.moc=self.nhin(kh) if kh else None
                time.sleep(.22 if self.moc else .55)
        except OSError:
            pass
        finally:
            self.moc=None
            self.dang=False

    def bam(self,day=False):
        if bat(self.may) and self.moc and self.moc[4] and not getattr(self.may,"cat_dang",None):
            self.may.m.ve_game()
            doi(self.may,day)

    def nhip(self):
        try:
            if bat(self.may) and not self.dang:
                self.dang=True
                threading.Thread(target=self.do,daemon=True).start()
            moc=self.moc
            if not bat(self.may) or not moc or not self.may.m.truoc() or getattr(self.may,"cat_dang",None):
                if self.cua and self.cua.state()!="withdrawn":
                    self.cua.withdraw()
                return
            kh,s,_,(x,y,w,h),r=moc
            if not self.cua:
                self.cua=self.lop.b.cua_so(.97)
                self.nut=[self.lop.tk.Button(self.cua,command=lambda day=day:self.bam(day),bd=0,padx=0,pady=0,takefocus=False) for day in (False,True)]
                self.nut[0].place(relx=0,rely=0,relwidth=1,relheight=1)
            if self.cu!=moc:
                self.cu=moc
                for o,(ten,_),mau in zip(self.nut,KIEU,("#7fd8c4","#e9c482")):
                    o.configure(text=ten if r else "Mở Stash",bg=mau if r else "#2c3844",fg="#112123" if r else "#b4c5d3",
                        activebackground=mau if r else "#2c3844",activeforeground="#112123" if r else "#b4c5d3",
                        cursor="hand2" if r else "arrow",font=("Segoe UI",-max(9,round(11*s)),"bold"))
                rong,cao=round(70*s),round(42*s)
                self.nut[0].place_configure(relheight=.48 if r else 1)
                if r:
                    self.nut[1].place(relx=0,rely=.52,relwidth=1,relheight=.48)
                else:
                    self.nut[1].place_forget()
                    cao=round(20*s)
                self.cua.geometry(f"{rong}x{cao}{max(kh[0],x-round(18*s)-rong):+d}{y:+d}")
            if self.cua.state()=="withdrawn":
                self.cua.deiconify()
                self.cua.attributes("-topmost",True)
        finally:
            self.lop.r.after(120 if self.dang else 400,self.nhip)
