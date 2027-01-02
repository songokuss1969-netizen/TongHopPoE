"""Bảng Atlas mở trong game: tìm map, mục tiêu, Ritual, hideout, tuyển quân và các nút chỉnh."""
import threading,time
import tkinter as tk
from tkinter import colorchooser
from tui_atlas_luat import tach_tim,ghep_tim,chi_tim,dem_tim,chon_dong,MAU_TEN,chu_buoc,loi_tim,chuan_bi,hieu_luc,phan_bat,doi_phan,doi_khoa,PHAN,KIEU_PHAN,ds_hideout,dong_hideout,FALLEN,HO_THUONG,BUOC,CHINH,KIEU,KIEU_COT,kieu_goc,MAP_GOC,MUC_HIEN,SO,TRONG_SO,cau_hinh,chu_div,dong_phe,ds_ho,duong,goi_mon,khop_mon,ho_quy,muc_hien,goi_y,ket_qua,mang,nhan_ngan,ten_muc,tuyen_ritual,xep_tuyen
from tui_so import GoSo

NEN,NEN2,NUT,CHU,MO,VANG,XANH="#131c23","#1b262f","#273541","#e8edf1","#93a3b0","#ffe5ac","#7fd8c4"
MAU_TUYEN=("#4dc3ff","#ff9f43","#7bed9f","#ff6b81","#c79bff","#ffe066","#5eead4","#f78fb3")
CONG_TAC=(("Nhãn",(("xong","Ẩn map đã xong"),("khoa","Ẩn map chưa mở / khóa cổng"),("mo","Ẩn map chạy được"),("bien_trong","Ẩn map Ocean không có mod đang tìm"),("diem","Điểm đánh giá"),
        ("nd","Nội dung map"),("bien","Viền theo biome"),("the","Thẻ chi tiết khi rê chuột"),("icon","Icon nội dung trên nhãn"),("thanh","Thanh tìm map khi mở Atlas"),("so_node","Số thứ tự node"))),
    ("Đường đi",(("canh","Mọi cạnh của Atlas"),("duong","Đường tới mục tiêu"),("thang","Kẻ từ tâm màn hình"),("tim_duong","Đường tới map đang tìm"),("unique","Đường tới mọi Unique map"),("lineage","Đường tới map Lineage gem"),
        ("arbiter","Đường tới map Arbiter"),("muiten","Mũi tên chỉ đích ngoài màn hình"),("tau","Tàu trong sương và cạnh của khối biển"))),
    ("Khác",(("vung","Gộp vùng khi thu nhỏ"),("ritual","Đoán thưởng Ritual trên map"),("ritual_bang","Liệt kê đường Ritual"),("hideout","Nhãn thưởng hideout"),("hideout_bug","Cảnh báo map lỗi thưởng hideout"),
        ("ho_bao","Báo hideout có đồ giá trị"),("tuyen","Tên quân trên trạm tuyển"),("tran","Gợi ý xếp trận"),("tran_bang","Khung chữ cạnh bảng trận"),("doi","Gợi ý đội hình"),("debug","Tự mở bảng này"))))
SO_TEN=(("co","Cỡ chữ %"),("lech_x","Dời nhãn sang phải"),("lech_y","Dời nhãn xuống dưới"),("thua","Khoảng cách mũi tên trên đường"),("vung_nac","Gộp vùng từ nấc thu nhỏ"),("vung_it","Vùng có ít nhất (map)"),
    ("muiten_xa","Mũi tên chỉ xa tới (0 là hết)"),("tim_xa","Chỉ vẽ đường tìm trong tầm (0 là hết)"))
TRANG=("Tìm map","Chỉ đường","Hideout","Ritual","Hiển thị")
NANG=("Mục tiêu","Tuyển quân","Trận","Nhóm màu","Điểm","Faction","Chi tiết","Trạng thái")      # chỉ hiện khi bật cài đặt nâng cao
CUA_TOI="Map của tôi"
MAU_CANH=cau_hinh(None)["mau_canh"]
NHOM_TEN={"expeditionmods":"Map có mod Expedition tốt","expeditionmaps":"Map boss Expedition","citadels":"Citadels & Halls","uniquemaps":"Unique maps","lineage":"Map rơi Lineage gem","ritualmaps":"Map boss Ritual"}


class Bang:
    def __init__(self,at):
        self.at=at
        self.trang=getattr(at,"trang","Tìm map")
        p=self.r=tk.Toplevel(at.lop.r,bg=NEN)
        p.title("Flip • Tìm map & chỉ đường")
        p.attributes("-topmost",True,"-toolwindow",True)      # không chiếm chỗ dưới taskbar
        p.geometry(getattr(at,"cho_bang","")or "700x600")
        p.minsize(460,320)
        p.protocol("WM_DELETE_WINDOW",at.bang)
        self.hang_tab=tk.Frame(p,bg=NEN2)
        self.hang_tab.pack(fill="x")
        self.ve_tab()
        self.msg=tk.Label(p,bg=NEN,fg=VANG,anchor="w",wraplength=560,justify="left")
        self.msg.pack(side="bottom",fill="x",padx=10)
        than=tk.Frame(p,bg=NEN)
        than.pack(fill="both",expand=True)
        self.cv=tk.Canvas(than,bg=NEN,bd=0,highlightthickness=0)
        cuon=tk.Scrollbar(than,command=self.cv.yview)
        self.cv.configure(yscrollcommand=cuon.set)
        cuon.pack(side="right",fill="y")
        self.cv.pack(fill="both",expand=True)
        self.f=None
        self.so=GoSo(p)
        p.bind("<MouseWheel>",lambda e:self.cv.yview_scroll(-1 if e.delta>0 else 1,"units"))
        self.ky=self.viec=None
        self.ds,self.cat,self.tho=[],False,[]
        self.mo_ra=set()
        self.loc_hide=""
        self.luc=0
        self.mo(self.trang)

    def ve_tab(self):
        """Năm trang chính. Trang nâng cao nằm ở các hàng dưới, chỉ khi người chơi bật."""
        h=self.hang_tab
        for w in h.winfo_children(): w.destroy()
        self.tab,self.nang={},self.cfg["nang_cao"]
        for ds,cot,co in ((TRANG,5,11),(NANG if self.nang else (),4,9)):
            f=tk.Frame(h,bg=NEN2)
            f.pack(fill="x")
            for i,t in enumerate(ds):
                self.tab[t]=b=tk.Button(f,text=t,bd=0,padx=8,pady=7 if cot==5 else 4,command=lambda t=t:self.mo(t),font=("Segoe UI",co,"bold"),cursor="hand2")
                b.grid(row=i//cot,column=i%cot,sticky="ew")
                f.columnconfigure(i%cot,weight=1,uniform="t")

    def dong(self):
        self.so.chot_het()
        if self.viec: self.viec.set()
        self.at.tuyen_rt=[]
        self.at.cho_bang=self.r.winfo_geometry()
        self.r.destroy()

    def bao(self,s):
        self.msg.config(text=s)

    # ---- mảnh ghép
    def mo(self,t,giu=False):
        if not giu: self.so.chot_het()
        self.so.nho()
        if self.nang!=self.cfg["nang_cao"]: self.ve_tab()
        if t not in TRANG+NANG: t="Tìm map"
        self.trang=self.at.trang=t
        for k,b in self.tab.items():
            bat=phan_bat(self.cfg,k)
            b.config(text=("● " if bat else "○ ")+k if k in PHAN else k,bg=XANH if k==t else NEN2,fg=NEN if k==t else CHU if bat else MO)
        y=self.cv.yview()[0] if giu else 0
        if self.f: self.f.destroy()
        self.cv.delete("all")
        f=self.f=tk.Frame(self.cv,bg=NEN,padx=12,pady=8)
        w=self.cv.create_window(0,0,window=f,anchor="nw")
        f.bind("<Configure>",lambda e:self.cv.configure(scrollregion=(0,0,1,f.winfo_reqheight())))
        self.cv.bind("<Configure>",lambda e:self.cv.itemconfigure(w,width=e.width))
        self.cv.itemconfigure(w,width=max(1,self.cv.winfo_width()))
        self.song=None                                    # hàm cập nhật phần đổi theo game
        self.dau=None
        if t in PHAN: self.dau_phan(t)
        {"Tìm map":self.t_tim,"Chỉ đường":self.t_duong,"Chi tiết":self.t_chi_tiet,"Mục tiêu":self.t_muc,"Ritual":self.t_ritual,"Hideout":self.t_hide,"Tuyển quân":self.t_tuyen,"Trận":self.t_tran,
            "Faction":self.t_phe,"Nhóm màu":self.t_nhom,"Điểm":self.t_diem,"Hiển thị":self.t_hien,"Trạng thái":self.t_tt}[t]()
        if self.song: self.song()
        self.so.tra()
        f.update_idletasks()
        self.cv.configure(scrollregion=(0,0,1,f.winfo_reqheight()))
        self.cv.yview_moveto(y)

    def dau_phan(self,t):
        """Đầu mỗi trang: công tắc của phần, rồi màu, cỡ, đường kẻ của đúng những thứ phần đó vẽ."""
        bat=phan_bat(self.cfg,t)
        h=self.H()
        self.N(h,"Đang bật" if bat else "Đang tắt",lambda:self.luu(**doi_phan(self.cfg,t,not bat)),bat,width=9).pack(side="left",padx=(0,8))
        self.L(h,("Tắt là bỏ " if bat else "Đang không có ")+PHAN[t]+".",MO if bat else "#ffb35c",wraplength=540).pack(side="left")
        ds=KIEU_PHAN.get(t)
        if ds:
            mo=getattr(self.at,"mo_kieu",True)
            self.N(self.H(),("▾ " if mo else "▸ ")+"Màu, cỡ chữ, đường kẻ của phần này",lambda:(setattr(self.at,"mo_kieu",not mo),self.lai())).pack(side="left")
            if mo:
                self.L(self.f,"100 là như ban đầu. Cỡ 50 tới 300, nét 25 tới 600, đậm nhạt 10 tới 100. ↺ đưa mục đó về ban đầu.",MO,wraplength=640).pack(anchor="w")
                if t=="Hiển thị": self.xem_thu()
                self.bang_kieu([("",sorted((x for _,d in KIEU for x in d if x[0] in ds),key=lambda x:ds.index(x[0])))],t=="Faction")
        tk.Frame(self.f,bg=NUT,height=1).pack(fill="x",pady=8)

    def nhac(self,t,s):
        """Trang này cần một phần khác đang tắt: nói ra và cho bật luôn."""
        if phan_bat(self.cfg,t): return
        h=self.H()
        self.N(h,"Bật "+t,lambda:self.luu(**doi_phan(self.cfg,t,True)),True).pack(side="left",padx=(0,8))
        self.L(h,s,"#ffb35c",wraplength=540).pack(side="left")

    def lai(self):
        self.mo(self.trang,True)

    def L(self,cha,s,m=CHU,dam=False,**o):
        return tk.Label(cha,text=s,fg=m,bg=cha["bg"],font=("Segoe UI",10,"bold" if dam else "normal"),justify="left",anchor="w",**o)

    def N(self,cha,s,f,bat=False,**o):
        return tk.Button(cha,text=s,command=lambda:(self.so.chot_het(),f()),bg=XANH if bat else NUT,fg=NEN if bat else CHU,bd=0,padx=8,pady=3,font=("Segoe UI",9),cursor="hand2",**o)

    def H(self,cha=None,**o):
        h=tk.Frame(cha or self.f,bg=NEN)
        h.pack(**{"fill":"x","pady":2,**o})
        return h

    def E(self,cha,v,f,rong=30):
        """Ô gõ chữ, gọi f sau khi ngừng gõ nửa giây hoặc nhấn Enter."""
        s=tk.StringVar(self.r,v)
        e=tk.Entry(cha,textvariable=s,width=rong,bg=NUT,fg=CHU,insertbackground=CHU,bd=0,font=("Segoe UI",10))
        e.bien,e.hen=s,None
        def goi():
            e.hen=None
            f(s.get())
        def doi(*_):
            if e.hen: self.r.after_cancel(e.hen)
            e.hen=self.r.after(500,goi)
        s.trace_add("write",doi)
        e.bind("<Return>",lambda _:f(s.get()))
        e.bind("<Destroy>",lambda _:e.hen and self.r.after_cancel(e.hen))
        return e

    def chon_mau(self,m,f):
        c=colorchooser.askcolor(m,parent=self.r)[1]
        if c: f(c)

    def mau(self,cha,m,f):
        return tk.Button(cha,bg=m,activebackground=m,width=2,bd=1,command=lambda:self.chon_mau(m,f),cursor="hand2")

    def luoi(self,cha,ds,cot=3):
        h=self.H(cha)
        for i in range(cot): h.columnconfigure(i,weight=1,uniform="c")
        for i,(s,f,b,*nd) in enumerate(ds):
            i_=self.at.icon.lay(nd[0],20) if nd else None
            self.N(h,s,f,b,anchor="w",**({"image":i_,"compound":"left"} if i_ else {})).grid(row=i//cot,column=i%cot,sticky="ew",padx=2,pady=2)

    @property
    def cfg(self):
        return self.at.cfg

    @property
    def hl(self):
        return self.at.hl

    def luu(self,**k):
        self.at.luu(**k)
        self.lai()

    @property
    def a(self):
        return self.at.anh[1] if self.at.anh else None

    def nhip(self,hien):
        if not hien:
            if self.r.state()!="withdrawn": self.r.withdraw()
            return
        if self.r.state()=="withdrawn": self.r.deiconify()
        if time.time()-self.luc<.5: return
        self.luc=time.time()
        self.tinh_ritual()
        if self.song: self.song()

    def cho(self,o,s):
        """Chưa có dữ liệu Atlas: nói luôn tool đang vướng ở đâu."""
        self.L(o,"Mở Atlas trong game để thấy %s."%s,MO).pack(anchor="w")
        self.L(o,"Hiện tại: "+self.at.lydo,"#ffb35c",wraplength=600).pack(anchor="w")

    def khoi(self,lam):
        """Phần thân đổi theo game: chỉ dựng lại khi dữ liệu khác."""
        o=tk.Frame(self.f,bg=NEN)
        o.pack(fill="x")
        cu=[None]
        def song():
            ky,ve=lam()
            if ky!=cu[0]:
                cu[0]=ky
                for w in o.winfo_children(): w.destroy()
                ve(o)
        self.song=song

    # ---- tìm map
    def t_tim(self):
        c=self.cfg
        self.nhac("Chỉ đường","Phần Chỉ đường đang tắt nên không vẽ đường tới map tìm được.")
        d=self.at.data
        self.L(self.f,"Tên map hoặc nội dung",VANG,True).pack(anchor="w")
        h=self.H()
        gy=tk.Frame(self.f,bg=NEN)
        def chon(t):
            s=e.bien.get()
            e.bien.set((s.rpartition(",")[0]+", " if "," in s else "")+t)
            e.icursor("end")
        def goi(*_):
            for w in gy.winfo_children(): w.destroy()
            ds=goi_y(e.bien.get(),d,d["dich"].get(self.hl["ngon"],{}))
            if ds and ds!=[e.bien.get().rpartition(",")[2].strip()]:
                self.luoi(gy,[(self.at.dich(t),lambda t=t:chon(t),False,t) for t in ds],4)
            else: tk.Frame(gy,bg=NEN,height=1).pack()
        e=self.E(h,c["tim"],lambda s:(self.at.luu(tim=s),self.song and self.song()),34)
        e.bien.trace_add("write",goi)
        e.pack(side="left",ipady=4)
        self.N(h,"Xóa hết",lambda:self.luu(tim="",tim_nd=[],tim_biome=[])).pack(side="left",padx=6)
        loc="loc" in self.mo_ra
        self.N(h,("▾ " if loc else "▸ ")+"Lọc theo biome, nội dung"+("  (%d)"%n if (n:=len(c["tim_nd"])+len(c["tim_biome"])) else ""),lambda:(self.mo_ra.symmetric_difference_update({"loc"}),self.lai())).pack(side="left")
        gy.pack(fill="x")
        self.L(self.f,"Gõ tên map hoặc nội dung rồi bấm một kết quả để vẽ đường tới đó. Muốn tìm nhiều map cùng lúc thì gõ dấu phẩy rồi gõ tên tiếp theo.",MO,wraplength=600).pack(anchor="w")
        h=self.H()
        self.mau(h,c["mau_chon"],lambda m:self.luu(mau_chon=m)).pack(side="left",padx=(0,6))
        self.L(h,"Màu đường tới map bạn bấm chọn").pack(side="left")
        e.focus_set()
        def lam():
            a=self.a
            dem,bi={},{}
            for t in a["nodes"] if a else ():
                if t["tt"]!="Xong":
                    bi[t["bi"]]=bi.get(t["bi"],0)+1
                    for n in t["nd"]: dem[n]=dem.get(n,0)+1
            d=self.at.data
            c=self.cfg
            def ve(o):
                if loc: self.L(o,"Biome",VANG,True).pack(anchor="w",pady=(6,0))
                if loc: self.luoi(o,[("%s  %d"%(x["Label"],bi.get(int(k),0)),lambda k=int(k):self.doi_ds("tim_biome",k),int(k) in c["tim_biome"]) for k,x in d["biome"].items() if bi.get(int(k)) or int(k) in c["tim_biome"] or not a],4)
                if loc: self.L(o,"Nội dung, map phải có đủ các mục đã chọn",VANG,True).pack(anchor="w",pady=(6,0))
                ten=sorted(set(dem)|set(c["tim_nd"]),key=lambda n:(-dem.get(n,0),n))
                if loc: self.luoi(o,[(" %s  %d"%(self.at.dich(n),dem.get(n,0)),lambda n=n:self.doi_ds("tim_nd",n),n in c["tim_nd"],n) for n in ten])
                if not a: self.cho(o,"kết quả")
                if a and (c["tim"] or c["tim_nd"] or c["tim_biome"]):
                    self.L(o,loi_tim(a,c,kq),VANG,True,wraplength=640).pack(anchor="w",pady=(6,0))
                if kq: self.luoi(o,[(("✓  " if c["tim_gan"]==v else "     ")+"Xếp theo: "+s,lambda v=v:self.luu(tim_gan=v),c["tim_gan"]==v) for v,s in XEP_TIM],2)
                for b,t in kq[:40]:
                    self.dong_map(o,b,t)
            kq=ket_qua(a,c) if a and phan_bat(c,"Tìm map") else []
            gan=tuple((b,t["xy"],t["ten"],tuple(t["nd"])) for b,t in kq)
            return (tuple(sorted(dem.items())),tuple(sorted(bi.items())),tuple(c["tim_nd"]),tuple(c["tim_biome"]),c["tim"],c["tim_gan"],gan,bool(a) or self.at.lydo,self.at.chon.get("tim")),ve
        self.khoi(lam)

    def dong_map(self,o,b,t):
        """Một kết quả tìm: bấm để vẽ đường tới map đó, bấm lại để bỏ."""
        xy=tuple(t["xy"])
        self.N(o,"%s   %s   %s"%(chu_buoc(b,t),self.at.dich(t["ten"]),", ".join(map(self.at.dich,t["nd"]))),
            lambda:self.chon_dich("tim",xy,self.cfg["mau_chon"]),self.at.chon.get("tim",(None,))[0]==xy,anchor="w").pack(fill="x",pady=1)

    def doi_ds(self,k,v):
        ds=self.cfg[k]
        self.at.luu(**{k:[x for x in ds if x!=v] if v in ds else ds+[v]})
        if self.song: self.song()

    # ---- chỉ đường: bản gọn của trang Mục tiêu
    def nut_dich(self,ma,ten):
        bat=chi_tim(self.cfg,ma)
        def doi():
            self.at.chon.pop("tim",None)
            self.luu(tim="" if bat else ma,tim_nd=[],tim_biome=[])
        return (("✓  " if bat else "     ")+ten,doi,bat)

    def kieu_duong(self):
        c=self.cfg
        h=self.H()
        for ten,v in (("Theo đường nối",False),("Từ giữa màn hình",True)):
            self.N(h,ten,lambda v=v:self.luu(thang=v,duong=True,tim_duong=True,muiten=True,tim_xa=0,muiten_xa=0),c["duong"] and c["thang"]==v).pack(side="left",padx=(0,5))
        self.L(h,"Tối đa").pack(side="left",padx=(6,0))
        self.dem(h,"tam_map",c["tam_map"],0,BUOC,lambda v:self.luu(tam_map=v),"bước","left")
        self.N(h,"Hiện tất cả",lambda:self.luu(tam_map=0,tim_xa=0,muiten_xa=0,duong=True,tim_duong=True,muiten=True),not c["tam_map"]).pack(side="left",padx=4)
        if c["tam_map"]:
            self.L(self.f,"Hiện mục tiêu cách map đã mở tối đa %d bước."%c["tam_map"],VANG).pack(anchor="w")

    def t_duong(self):
        self.kieu_duong()
        self.nhac("Mục tiêu","Phần Mục tiêu đang tắt nên các loại map dưới đây không hiện.")
        d,ds=self.at.data,self.cfg["nhom"]
        self.L(self.f,"Bạn muốn tới đâu? Bật loại nào thì tool vẽ đường tới mọi map loại đó.",VANG,True).pack(anchor="w")
        self.luoi(None,[(("✓  " if g["bat"] else "     ")+NHOM_TEN.get(g["khoa"],g["ten"]),lambda i=i,g=g:self.sua_nhom(i,bat=not g["bat"]),g["bat"]) for i,g in enumerate(ds) if g["khoa"] or g["ten"]!=CUA_TOI]+[self.nut_dich(FALLEN,"Fallen Skies")],2)
        self.L(self.f,"Thêm map hoặc nội dung khác",VANG,True).pack(anchor="w",pady=(10,0))
        h=self.H()
        gy=tk.Frame(self.f,bg=NEN)
        vt=next((i for i,g in enumerate(ds) if not g["khoa"] and g["ten"]==CUA_TOI),None)
        co=ds[vt]["muc"] if vt is not None else []
        map_={m["name"] for m in d["maps"].values()}
        def them(t):
            m=("name:" if t in map_ else "")+t
            if any(x["m"]==m for x in co): return
            muc=co+[{"m":m,"mau":MAU_TUYEN[len(co)%8],"bat":True,"buoc":0}]
            g={"khoa":"","ten":CUA_TOI,"bat":True,"muc":muc}
            self.luu(nhom=[g if i==vt else x for i,x in enumerate(ds)]+([g] if vt is None else []))
        def goi(*_):
            for w in gy.winfo_children(): w.destroy()
            self.luoi(gy,[("+  "+self.at.dich(t),lambda t=t:them(t),False,t) for t in goi_y(e.bien.get().replace(",",""),d,d["dich"].get(self.cfg["ngon"],{}))],3)
        e=self.E(h,"",lambda s:None,34)
        e.bien.trace_add("write",goi)
        e.pack(side="left",ipady=4)
        gy.pack(fill="x")
        for j,m in enumerate(co):
            h=self.H()
            self.mau(h,m["mau"],lambda c,j=j:self.sua_muc(vt,j,mau=c)).pack(side="left",padx=(0,6))
            self.L(h,self.at.dich(ten_muc(m["m"],d))).pack(side="left")
            self.N(h,"✕",lambda j=j:self.sua_nhom(vt,muc=[x for n,x in enumerate(co) if n!=j])).pack(side="left",padx=8)
        if not co: self.L(self.f,"Ví dụ gõ Breach rồi bấm vào gợi ý.",MO).pack(anchor="w")

    # ---- mục tiêu
    def sua_nhom(self,i,**k):
        ds=[dict(g,**k) if j==i else g for j,g in enumerate(self.cfg["nhom"])]
        self.luu(nhom=ds)

    def sua_muc(self,i,j,**k):
        g=self.cfg["nhom"][i]
        self.sua_nhom(i,muc=[dict(m,**k) if n==j else m for n,m in enumerate(g["muc"])])

    def t_muc(self):
        d=self.at.data
        self.nhac("Chỉ đường","Phần Chỉ đường đang tắt nên chỉ tô nhãn, không vẽ đường.")
        self.L(self.f,"Bật một nhóm để vẽ đường tới các map hợp lệ. Mục tiêu luôn hiện, kể cả khi đang ẩn loại map đó.",MO,wraplength=600).pack(anchor="w")
        for i,g in enumerate(self.cfg["nhom"]):
            h=self.H()
            self.N(h,"Bật" if g["bat"] else "Tắt",lambda i=i,g=g:self.sua_nhom(i,bat=not g["bat"]),g["bat"],width=4).pack(side="left")
            k=g["khoa"] or "*"+str(i)
            self.N(h,("▾ " if k in self.mo_ra else "▸ ")+g["ten"]+"  (%d/%d)"%(sum(m["bat"] for m in g["muc"]),len(g["muc"])),lambda k=k:(self.mo_ra.symmetric_difference_update({k}),self.lai())).pack(side="left",padx=6)
            if not g["khoa"]:
                self.N(h,"Xóa nhóm",lambda i=i:self.luu(nhom=[x for j,x in enumerate(self.cfg["nhom"]) if j!=i])).pack(side="right")
            if k not in self.mo_ra: continue
            for j,m in enumerate(g["muc"]):
                h=self.H(padx=(18,0))
                self.N(h,"Bật" if m["bat"] else "Tắt",lambda i=i,j=j,m=m:self.sua_muc(i,j,bat=not m["bat"]),m["bat"],width=4).pack(side="left")
                self.mau(h,m["mau"],lambda c,i=i,j=j:self.sua_muc(i,j,mau=c)).pack(side="left",padx=5)
                self.L(h,ten_muc(m["m"],d)).pack(side="left")
                if not g["khoa"]:
                    self.N(h,"✕",lambda i=i,j=j:self.sua_nhom(i,muc=[x for n,x in enumerate(self.cfg["nhom"][i]["muc"]) if n!=j])).pack(side="right")
                self.dem(h,("buoc",i,j),m["buoc"],0,BUOC,lambda v,i=i,j=j:self.sua_muc(i,j,buoc=v),"bước")
            if not g["khoa"]:
                self.them_muc(i,d)
        h=self.H(pady=(12,0))
        e=self.E(h,"",lambda s:None,24)
        e.pack(side="left",ipady=3)
        self.N(h,"Thêm nhóm của bạn",lambda:e.get().strip() and self.luu(nhom=self.cfg["nhom"]+[{"khoa":"","ten":e.get(),"bat":True,"muc":[]}])).pack(side="left",padx=6)
        self.L(self.f,"Số bước 0 là không giới hạn.",MO).pack(anchor="w")

    def them_muc(self,i,d):
        """Gợi ý theo chữ đang gõ: map, nội dung, mod Expedition."""
        h=self.H(padx=(18,0))
        kq=tk.Frame(self.f,bg=NEN)
        kq.pack(fill="x",padx=(18,0))
        nguon=[(m["name"],"name:"+m["name"]) for m in d["maps"].values()]+[(x["name"],x["name"]) for x in d["mapcontent"].values() if x["name"][:1]!="["]
        nguon+=[(x["name"],"stat:"+x["stat"]) for x in d["expeditionmods"].values()]+[("Loại: mọi Unique map","type:unique"),("Loại: tower","tag:tower"),("Loại: deadlyboss","tag:deadlyboss"),("Loại: arbiter","tag:arbiter"),("Loại: pinnacle","tag:pinnacle")]
        nguon=sorted(dict.fromkeys(nguon))
        def them(m):
            g=self.cfg["nhom"][i]
            if all(x["m"]!=m for x in g["muc"]):
                self.sua_nhom(i,muc=g["muc"]+[{"m":m,"mau":MAU_TUYEN[len(g["muc"])%8],"bat":True,"buoc":BUOC}])
        def tim(s):
            for w in kq.winfo_children(): w.destroy()
            tu=s.strip().casefold()
            if len(tu)>1:
                self.luoi(kq,[(t,lambda m=m:them(m),False) for t,m in nguon if tu in t.casefold()][:12],2)
        self.L(h,"Thêm map, nội dung, mod:",MO).pack(side="left")
        self.E(h,"",tim,24).pack(side="left",padx=6,ipady=3)

    def dem(self,h,ma,v,a,b,f,don="",ben="right"):
        """Ô gõ số kèm đơn vị."""
        e=tk.Entry(h,width=7,bg=NUT,fg=VANG,insertbackground=CHU,bd=0,justify="center",font=("Segoe UI",10,"bold"),highlightthickness=1,highlightbackground=MO,highlightcolor=XANH)
        self.so.gan(e,ma,v,f,a,b)
        l=self.L(h,don or "%d tới %d"%(a,b),MO)
        if ben=="right": l.config(width=12)
        for w in ((l,e) if ben=="right" else (e,l)): w.pack(side=ben,padx=4,ipady=3 if w is e else 0)

    # ---- Ritual
    def tinh_ritual(self):
        """Liệt kê tuyến ở luồng riêng, chỉ khi trạng thái Ritual đổi."""
        a=self.a
        rt=a and a.get("ritual")
        if not rt or not rt["che"] or not self.hl["ritual_bang"]:
            if self.ky is not None:
                if self.viec: self.viec.set()
                self.ky,self.ds,self.cat,self.tho=None,[],False,[]
                self.at.tuyen_rt=[]
            return
        mo=tuple(sorted(tuple(t["xy"]) for t in a["nodes"] if t["tt"]=="Mở")) if not rt["da"] else ()
        ky=rt["line"],tuple(rt["da"]),tuple(rt["cho"]),rt["con"],mo,tuple(sorted(rt["stat"].items()))
        if ky==self.ky: return
        if self.viec: self.viec.set()
        self.ky=ky
        viec=self.viec=threading.Event()
        nodes,rows=a["nodes"],self.at.data["ritualmods"]["rows"]
        def lam():
            try:
                ds,cat=tuyen_ritual(rt,nodes,rows,{},"",viec.is_set)
            except Exception as e:
                return self.at.loi(e)
            if not viec.is_set():
                self.tho,self.cat=[x[1:] for x in ds],cat
        self.tho=[]
        threading.Thread(target=lam,daemon=True).start()

    def chon_tuyen(self,path,mods):
        k=tuple(path)
        cu=self.at.tuyen_rt
        if any(x[0]==k for x in cu):
            self.at.tuyen_rt=[x for x in cu if x[0]!=k]
        else:
            m=next((m for m in MAU_TUYEN if all(x[3]!=m for x in cu)),MAU_TUYEN[0])
            self.at.tuyen_rt=cu[-7:]+[(k,path,mods,m)]
        self.song()

    def t_ritual(self):
        c=self.cfg
        h=self.H()
        for k,t in (("ritual","Đoán trên map"),("ritual_bang","Liệt kê đường")):
            self.N(h,t,lambda k=k:self.luu(**{k:not c[k]}),c[k]).pack(side="left",padx=(0,6))
        self.N(h,"Bỏ chọn",lambda:(setattr(self.at,"tuyen_rt",[]),self.song())).pack(side="left")
        if not c["nang_cao"]: self.mo_ra-={"nhat_ky","trong_so"}
        if c["nang_cao"]: self.N(h,"Nhật ký",lambda:(self.mo_ra.symmetric_difference_update({"nhat_ky"}),self.mo_ra.discard("trong_so"),self.lai()),"nhat_ky" in self.mo_ra).pack(side="left",padx=(6,0))
        if c["nang_cao"]: self.N(h,"Trọng số",lambda:(self.mo_ra.discard("nhat_ky"),self.mo_ra.symmetric_difference_update({"trong_so"}),self.lai()),"trong_so" in self.mo_ra).pack(side="left",padx=6)
        if "nhat_ky" in self.mo_ra: return self.nhat_ky()
        if "trong_so" in self.mo_ra:
            ten=sorted({nhan_ngan(x["text"]) for x in self.at.data["ritualmods"]["rows"] if x["w"]>0}|set(c["trong_so"]))
            self.N(self.H(),"Về trọng số gốc",lambda:self.luu(trong_so=dict(TRONG_SO))).pack(side="left")
            for i,t in enumerate(ten):
                if not i%2: h=self.H()
                def ghi(s,t=t):
                    try: v=int(s or 0)
                    except ValueError: return self.bao("Trọng số phải là số nguyên.")
                    self.at.luu(trong_so={**self.cfg["trong_so"],t:v})
                o=tk.Frame(h,bg=NEN,width=295,height=26)
                o.pack_propagate(False)
                o.pack(side="left")
                self.E(o,str(c["trong_so"].get(t,0)),ghi,6).pack(side="left",padx=(0,6))
                self.L(o,t).pack(side="left")
            return
        h=self.H()
        self.L(h,"Lọc thưởng:",MO).pack(side="left")
        self.E(h,c["loc_ritual"],lambda s:self.at.luu(loc_ritual=s),26).pack(side="left",padx=6,ipady=3)
        def lam():
            a,c=self.a,self.cfg
            rt=a and a.get("ritual")
            # Chọn tiếp một map thì tuyến đã chọn ngắn lại theo.
            cu={tuple(p) for p,_ in self.tho}
            if self.tho and self.at.tuyen_rt:
                moi=[]
                for k,_,_,m in self.at.tuyen_rt:
                    k=next((k[i:] for i in range(len(k)) if k[i:] in cu),None)
                    if k: moi.append((k,list(k),next(q for p,q in self.tho if tuple(p)==k),m))
                if [x[0] for x in moi]!=[x[0] for x in self.at.tuyen_rt]: self.at.tuyen_rt=moi
            chon={x[0]:x[3] for x in self.at.tuyen_rt}
            def ve(o):
                if not rt or not rt["che"]:
                    return self.L(o,"Chưa thấy trạng thái chọn đường Ritual. Vào Ritual trên Atlas, bảng sẽ tự đọc.",MO,wraplength=600).pack(anchor="w",pady=8)
                if not rt["stat"]:
                    self.L(o,"Chưa đọc được chỉ số Atlas của nhân vật: thưởng thứ hai và số map thêm có thể thiếu.","#ffb35c",wraplength=600).pack(anchor="w")
                ds=xep_tuyen(self.tho,c["trong_so"],c["loc_ritual"])
                self.L(o,"%d đường%s%s. Bấm để vẽ lên Atlas."%(len(ds),", đã chạm trần nên còn thiếu" if self.cat else "",", hiện 120 đường đầu" if len(ds)>120 else ""),MO).pack(anchor="w",pady=4)
                ten={tuple(t["xy"]):t["ten"] for t in a["nodes"]}
                for diem,p,mods in ds[:120]:
                    m=chon.get(tuple(p))
                    f=tk.Frame(o,bg=NEN2,highlightthickness=1,highlightbackground=m or NEN2,padx=6,pady=3,cursor="hand2")
                    f.pack(fill="x",pady=2)
                    w=[f,self.L(f,"%s   %s"%(format(diem,",").replace(",","."),"  -  ".join(" + ".join(filter(None,x)) for x in mods)),m or VANG,wraplength=520),
                       self.L(f,"  >  ".join(ten.get(tuple(q),"?") for q in p),MO,wraplength=520)]
                    for x in w:
                        x.bind("<Button-1>",lambda e,p=p,q=mods:self.chon_tuyen(p,q))
                        if x is not f: x.pack(anchor="w")
            return (self.ky,id(self.tho),len(self.tho),tuple(chon.items()),c["loc_ritual"],tuple(c["trong_so"].items()),bool(rt and rt["che"])),ve
        self.khoi(lam)

    def nhat_ky(self):
        """Thưởng game đã ghi trên đường Ritual, đặt cạnh thưởng tool đoán."""
        c=self.cfg
        h=self.H()
        self.N(h,"Đang ghi" if c["nhat_ky"] else "Bật ghi nhật ký",lambda:self.luu(nhat_ky=not c["nhat_ky"]),c["nhat_ky"]).pack(side="left")
        self.L(h,"  Lưu ở "+str(self.at.tep_nk()),MO).pack(side="left")
        def lam():
            ds=self.at.nk
            x=[m for d in {y["line"]:y for y in ds}.values() for m in d["map"] if m.get("dung") is not None]
            def ve(o):
                if x: self.L(o,"Đoán đúng %d trên %d map đã đối chiếu."%(sum(m["dung"] for m in x),len(x)),XANH,True).pack(anchor="w",pady=4)
                if not ds: self.L(o,"Chưa có dòng nào. Bật ghi rồi chọn đường Ritual trên Atlas, mỗi lần đường đổi sẽ thêm một dòng.",MO,wraplength=600).pack(anchor="w",pady=6)
                for y in ds[:-31:-1]:
                    self.L(o,y["luc"]+"   đường %d"%y["line"],VANG).pack(anchor="w",pady=(6,0))
                    for m in y["map"]:
                        s={True:"✓",False:"✕",None:"•"}[m.get("dung")]
                        self.L(o,"  %s  %s%s"%(s,m["chu"] or "(chưa có chữ)","   tool đoán: "+" + ".join(m["doan"]) if m.get("dung") is False else ""),"#ff8f70" if m.get("dung") is False else CHU,wraplength=600).pack(anchor="w")
            return (len(ds),ds[-1]["luc"] if ds else ""),ve
        self.khoi(lam)

    # ---- faction
    def t_phe(self):
        c=self.cfg
        h=self.H()
        for k,t in (("phe_gon","Bảng gọn"),):
            self.N(h,t,lambda k=k:self.luu(**{k:not c[k]}),c[k]).pack(side="left",padx=(0,6))
        for k,t,don in (("phe_phut","Cập nhật mỗi","phút"),("phe_x","Mép phải của bảng (phần nghìn màn hình)",""),("phe_y","Mép dưới của bảng (phần nghìn màn hình)","")):
            h=self.H()
            self.L(h,t).pack(side="left")
            self.dem(h,k,c[k],*SO[k][1:],lambda v,k=k:self.luu(**{k:v}),don)
        self.L(self.f,"Số lâu đài từng phe lấy từ web của GGG, theo league đang chọn trong Flip. Tắt thì tool không gọi mạng cho mục này. Chỉ tải khi đang mở Atlas.",MO,wraplength=600).pack(anchor="w",pady=4)
        def lam():
            m=getattr(self.at,"m",None)
            p=(m and m.dat.get("atlas_phe")) or {}
            def ve(o):
                if not p.get("phe"):
                    return self.L(o,p.get("loi") or "Chưa có số liệu. Mở Atlas trong game để tải.",MO,wraplength=600).pack(anchor="w")
                ds,t=dong_phe(p)
                self.L(o,"League "+p.get("league","?"),VANG,True).pack(anchor="w")
                for ten,mau,l,n,pt in ds:
                    h=self.H(o)
                    i=self.at.icon.lay("",26,"KnightBanner"+ten)
                    if i: tk.Label(h,image=i,bg=NEN).pack(side="left",padx=(0,6))
                    self.L(h,"%s   %s   %d lâu đài   %.1f%%"%(ten,l,n,pt),mau,True).pack(side="left")
                self.L(o,"Tổng %d lâu đài, %s tướng, sức trung bình %.0f%%. Blood Moon %d, đang bị đánh %d."%(t["tong"],f'{t["tuong"]:,}'.replace(",","."),t["suc"],p["trang"],p["cong"]),wraplength=600).pack(anchor="w",pady=4)
            return str(p),ve
        self.khoi(lam)

    # ---- hideout
    def buoc(self,o):
        _,truoc,nguon=mang(self.a)
        p=duong(tuple(o),truoc,nguon)
        return len(p)-1 if p else -1

    def chon_dich(self,muc,o,m):
        if self.at.chon.get(muc,(None,))[0]==o: self.at.chon.pop(muc)
        else: self.at.chon[muc]=o,m
        self.song()

    def t_hide(self):
        c=self.cfg
        tat_ca=c["ho_duong"] or chi_tim(c,HO_THUONG)
        def doi():
            self.at.chon.pop("hide",None)
            q={"ho_duong":not tat_ca}
            if chi_tim(c,HO_THUONG): q.update(tim="",tim_nd=[],tim_biome=[])
            if not tat_ca: q.update(duong=True,muiten=True)
            self.luu(**q)
        h=self.H()
        self.N(h,"✓  Chỉ tất cả Hideout · Tắt" if tat_ca else "Chỉ tất cả Hideout có thưởng",doi,tat_ca).pack(side="left",padx=(0,8))
        self.L(h,"Gồm cả thưởng dưới ngưỡng báo giá.",MO).pack(side="left")
        h=self.H()
        for k,ten in (("ho_xa","Hideout ngoài màn hình"),("ho_ds","Danh sách dưới thanh tìm map")):
            self.N(h,ten+(" · Bật" if c[k] else " · Tắt"),lambda k=k:self.luu(**{k:not c[k]}),c[k]).pack(side="left",padx=(0,8))
        self.nhac("Chỉ đường","Phần Chỉ đường đang tắt nên không vẽ đường tới Hideout.")
        self.kieu_duong()
        self.L(self.f,"Thông báo thưởng đáng giá",VANG,True).pack(anchor="w",pady=(8,0))
        h=self.H()
        self.N(h,"Đang báo" if c["ho_bao"] else "Không báo",lambda:self.luu(ho_bao=not c["ho_bao"]),c["ho_bao"]).pack(side="left",padx=(0,8))
        self.L(h,"Báo khi thưởng đáng giá từ").pack(side="left",padx=(0,6))
        self.dem(h,"ho_div",c["ho_div"],*SO["ho_div"][1:],lambda v:self.luu(ho_div=v),"div","left")
        self.L(self.f,"Hideout đáng giá có nhãn vàng lớn, có đường tới đó và được nhắc trên thanh tìm map. Giá lấy từ poe.ninja theo league đang chọn trong Flip.",MO,wraplength=640).pack(anchor="w")
        self.L(self.f,"Luôn báo các món này, giá bao nhiêu cũng báo",VANG,True).pack(anchor="w",pady=(8,0))
        if c["ho_mon"]: self.luoi(None,[(x+"   ✕",lambda x=x:self.luu(ho_mon=[y for y in c["ho_mon"] if y!=x]),False) for x in c["ho_mon"]],3)
        h=self.H()
        gy=tk.Frame(self.f,bg=NEN)
        def them(s):
            s=" ".join(s.split())
            if len(s)<3: return self.bao("Gõ tên món từ 3 chữ trở lên.")
            self.bao("")
            if s.casefold() not in [x.casefold() for x in c["ho_mon"]]: self.luu(ho_mon=c["ho_mon"]+[s])
            else: self.bao(s+" đã có trong danh sách.")
        def goi(*_):
            for w in gy.winfo_children(): w.destroy()
            ten=dict((self.at.m.dat.get("atlas_gia") or {}).get("gia") or {})
            for t in self.a["nodes"] if self.a else ():
                if t.get("thuong"): ten.setdefault(t["thuong"],t.get("gia_ho"))
            ds=goi_mon(e.bien.get(),ten)
            if ds: self.luoi(gy,[("+  "+"   ".join(filter(None,(t,chu_div(ten[t])))),lambda t=t:them(t),False) for t in ds],2)
            else: tk.Frame(gy,bg=NEN,height=1).pack()
        self.L(h,"Thêm món:",MO).pack(side="left")
        e=self.E(h,"",lambda s:None,30)
        e.bien.trace_add("write",goi)
        e.bind("<Return>",lambda _:them(e.bien.get()))
        e.pack(side="left",padx=6,ipady=4)
        self.N(h,"Thêm",lambda:them(e.bien.get()),True).pack(side="left")
        gy.pack(fill="x")
        self.L(self.f,"Gõ tên tiếng Anh như trong game rồi bấm gợi ý, hoặc gõ xong nhấn Enter. Ghi kèm số, ví dụ 5x Divine Orb, thì chỉ báo từ 5 trở lên.",MO,wraplength=640).pack(anchor="w")
        h=self.H(pady=(10,2))
        self.L(h,"Lọc thưởng hoặc chủ:",MO).pack(side="left")
        def loc(s):
            self.loc_hide=s
            self.song()
        self.E(h,self.loc_hide,loc,24).pack(side="left",padx=6,ipady=3)
        self.N(h,"Bỏ điểm đã chọn",lambda:(self.at.chon.pop("hide",None),self.song())).pack(side="left")
        def lam():
            a=self.a
            c=self.cfg
            bg=self.at.m.dat.get("atlas_gia") or {}
            ds=ds_hideout(a,self.loc_hide,c) if a else []
            chon=self.at.chon.get("hide",(None,))[0]
            bug=a["bug_ho"] if a else {}
            def ve(o):
                if not a:
                    self.cho(o,"danh sách")
                    return
                self.L(o,"%d Hideout chưa xong · Giá trị giảm dần"%len(ds),VANG,True).pack(anchor="w")
                if bg.get("loi"): self.L(o,bg["loi"],MO,wraplength=620).pack(anchor="w")
                for i,(b,t) in enumerate(ds,1):
                    xy=tuple(t["xy"])
                    k=t.get("thuong")
                    h=self.H(o,pady=(5,0))
                    ten=("★ " if ho_quy(t,c) else "")+str(i)+". "+dong_hideout(b,t)
                    self.N(h,ten,lambda xy=xy:self.chon_dich("hide",xy,"#ffcc33"),xy==chon,anchor="w").pack(side="left",fill="x",expand=True)
                    if k and k!="?" and not khop_mon(k,c["ho_mon"]):
                        self.N(h,"+ Luôn báo",lambda k=k:them(k)).pack(side="left",padx=4)
                    phu="%s   %s"%(xy,t.get("chu") or "")
                    if c["tam_map"] and not 0<=b<=c["tam_map"]: phu+="   ·   Ngoài phạm vi chỉ đường"
                    if bug.get(xy): phu+="   ·   %d map cạnh bên có thể không trả thưởng"%bug[xy]
                    self.L(o,phu,"#ff6155" if bug.get(xy) else MO).pack(anchor="w")
            ky=tuple((b,t["xy"],t.get("thuong"),t.get("gia_ho"),t.get("chu"),bug.get(tuple(t["xy"]))) for b,t in ds)
            return (ky,bool(a) or self.at.lydo,str(bg.get("loi")),chon,self.loc_hide),ve
        self.khoi(lam)

    # ---- tuyển quân
    def t_tuyen(self):
        c=self.cfg
        h=self.H()
        self.N(h,"Chỉ trạm chạy được",lambda:self.luu(tuyen_mo=not c["tuyen_mo"]),c["tuyen_mo"]).pack(side="left")
        self.L(h,"  Đánh dấu ☆ để luôn thấy loại quân đó trên Atlas.",MO).pack(side="left")
        def lam():
            a,c=self.a,self.cfg
            nhom=a["ve"]["nhom_quan"] if a else {}
            chon=self.at.chon.get("quan",(None,))[0]
            tran=self.at.tran
            ra=[]
            for ten,v in sorted(nhom.items()):
                v=[(x["quan"]["veterancy"] if x["quan"] else 9,(b if (b:=self.buoc(x["xy"]))>=0 else 9999),x,tran.loi_ich(x["quan"]["row"],x["so"]) if tran and x["quan"] and x["so"]>0 else None) for x in v]
                ra.append((ten,sorted(v,key=lambda y:(y[0],y[1],y[2]["xy"]))))
            ra.sort(key=lambda x:(min(y[1] for y in x[1]),x[0]))
            linh={x["id"]:x for x in self.at.data["conquerors"]["troops"]}
            def sao(h,q):
                b=q["id"] in c["muon"]
                self.N(h,"★" if b else "☆",lambda:self.doi_ds("muon",q["id"]),b,width=2).pack(side="left")
            def ve(o):
                if not ra: self.L(o,"Chưa thấy trạm tuyển quân nào trong vùng Atlas đã tải.",MO).pack(anchor="w",pady=6)
                for ten,v in ra:
                    so=sum(y[2]["so"] for y in v)
                    self.L(o,"%s   %d trạm%s"%(ten,len(v),"   %d quân"%so if so else ""),VANG,True).pack(anchor="w",pady=(6,0))
                    for bac,b,x,lo in v:
                        h=self.H(o)
                        if x["quan"]: sao(h,x["quan"])
                        s="%s   %s"%("%d map"%b if b<9999 else "chưa có đường",x["tt"])
                        if x["quan"]: s+="   "+("Thường","Veteran","Elite")[min(2,bac)]
                        if x["so"]: s+="   ×%d"%x["so"]
                        if x["gia"]: s+="   giá %d"%x["gia"]
                        if x["quan"]: s+="   sức %d"%x["quan"]["power"]
                        self.N(h,s,lambda xy=x["xy"]:self.chon_dich("quan",xy,"#ff8c1a"),x["xy"]==chon).pack(side="left",padx=4)
                        if lo: self.L(h,"+%.1f%% đội%s"%(lo[0],", thay "+lo[1] if lo[1] else ""),"#73ff80").pack(side="left")
                self.L(o,"Quân muốn tìm",VANG,True).pack(anchor="w",pady=(10,0))
                for i in c["muon"]:
                    if i in linh:
                        h=self.H(o)
                        sao(h,linh[i])
                        self.L(h,linh[i]["name"]+"  "+("Thường","Veteran","Elite")[min(2,linh[i]["veterancy"])]).pack(side="left",padx=4)
                h=self.H(o)
                self.L(h,"Thêm:",MO).pack(side="left")
                kq=tk.Frame(o,bg=NEN)
                def tim(s):
                    for w in kq.winfo_children(): w.destroy()
                    s=s.strip().casefold()
                    co={r["troop"] for r in self.at.data["conquerors"]["recruits"]}
                    ds=[q for q in linh.values() if len(s)>1 and s in q["name"].casefold() and q["row"] in co][:12]
                    self.luoi(kq,[(q["name"]+"  "+("Thường","Veteran","Elite")[min(2,q["veterancy"])],lambda i=q["id"]:self.doi_ds("muon",i),q["id"] in c["muon"]) for q in ds],2)
                self.E(h,"",tim,24).pack(side="left",padx=6,ipady=3)
                kq.pack(fill="x")
            return (str([(t,[(y[1],y[2]["xy"],y[2]["tt"],y[2]["so"],y[3]) for y in v]) for t,v in ra]),chon,tuple(c["muon"])),ve
        self.khoi(lam)

    def t_tran(self):
        c=self.cfg
        h=self.H()
        for k,t in (("tran","Gợi ý xếp trận"),("tran_bang","Khung chữ cạnh trận"),("doi","Gợi ý đội hình")):
            self.N(h,t,lambda k=k:self.luu(**{k:not c[k]}),c[k]).pack(side="left",padx=(0,6))
        def lam():
            ds=self.at.tran.chu() if self.at.tran else []
            def ve(o):
                for s,m in ds: self.L(o,s,m,wraplength=600).pack(anchor="w")
            return tuple(ds),ve
        self.khoi(lam)
        self.L(self.f,"Chỉ vẽ gợi ý. Bạn tự đặt quân trong game.",MO).pack(anchor="w",pady=8)

    # ---- nhóm màu, điểm
    def t_nhom(self):
        ds=self.cfg["nhom_map"]
        sua=lambda i,**k:self.luu(nhom_map=[dict(g,**k) if j==i else g for j,g in enumerate(ds)])
        def doi(i,j):
            if 0<=j<len(ds):
                m=list(ds)
                m[i],m[j]=m[j],m[i]
                self.luu(nhom_map=m)
        self.L(self.f,"Map trong nhóm có nền và chữ riêng. Một map nằm ở nhiều nhóm thì nhóm trên được dùng.",MO,wraplength=600).pack(anchor="w")
        ten=sorted({m["name"] for m in self.at.data["maps"].values()})
        for i,g in enumerate(ds):
            h=self.H(pady=(8,0))
            for c in ("nen","chu"): self.mau(h,g[c],lambda v,i=i,c=c:sua(i,**{c:v})).pack(side="left",padx=(0,4))
            tk.Label(h,text=g["ten"],bg=g["nen"],fg=g["chu"],padx=8,font=("Segoe UI",10,"bold")).pack(side="left")
            if ("ten",i) in self.mo_ra:
                self.E(h,g["ten"],lambda s,i=i:s.strip() and (self.mo_ra.discard(("ten",i)),sua(i,ten=s)),18).pack(side="left",padx=6)
            else: self.N(h,"Đổi tên",lambda i=i:(self.mo_ra.add(("ten",i)),self.lai())).pack(side="left",padx=6)
            self.N(h,"Xóa",lambda i=i:self.luu(nhom_map=[x for j,x in enumerate(ds) if j!=i])).pack(side="right",padx=2)
            self.N(h,"▼",lambda i=i:doi(i,i+1)).pack(side="right",padx=2)
            self.N(h,"▲",lambda i=i:doi(i,i-1)).pack(side="right",padx=2)
            self.luoi(None,[(m+"  ✕",lambda i=i,m=m:sua(i,map=[x for x in ds[i]["map"] if x!=m]),False) for m in g["map"]])
            h=self.H()
            kq=tk.Frame(self.f,bg=NEN)
            kq.pack(fill="x")
            def tim(s,i=i,kq=kq):
                for w in kq.winfo_children(): w.destroy()
                s=s.strip().casefold()
                if len(s)>1: self.luoi(kq,[(t,lambda t=t:sua(i,map=ds[i]["map"]+[t]),False) for t in ten if s in t.casefold() and t not in ds[i]["map"]][:9])
            self.L(h,"Thêm map:",MO).pack(side="left")
            self.E(h,"",tim,24).pack(side="left",padx=6,ipady=2)
        h=self.H(pady=(12,0))
        e=self.E(h,"",lambda s:None,24)
        e.pack(side="left",ipady=3)
        self.N(h,"Thêm nhóm",lambda:e.get().strip() and self.luu(nhom_map=ds+[{"ten":e.get(),"nen":"#10181e","chu":"#ffffff","map":[]}])).pack(side="left",padx=6)
        self.N(h,"Về mặc định",lambda:self.luu(nhom_map=[{"ten":t,"nen":n,"chu":c,"map":list(m)} for t,n,c,m in MAP_GOC])).pack(side="left")

    def t_diem(self):
        d,c=self.at.data,self.cfg
        h=self.H()
        self.L(h,"Điểm 0 tới 10.  Lọc:",MO).pack(side="left")
        o=tk.Frame(self.f,bg=NEN)
        ten=sorted({m["name"] for m in d["maps"].values()}|set(d["mapratings"]))
        def ghi(t,s):
            r=dict(self.cfg["diem_rieng"])
            s=s.strip()
            if not s: r.pop(t,None)
            elif s.isdigit() and int(s)<=10: r[t]=int(s)
            else: return self.bao("Điểm phải từ 0 tới 10. Để trống là về điểm gốc.")
            self.at.luu(diem_rieng=r)
        def ve(s=""):
            for w in o.winfo_children(): w.destroy()
            ds=[t for t in ten if s.strip().casefold() in t.casefold()][:80]
            for i,t in enumerate(ds):
                f=tk.Frame(o,bg=NEN)
                f.grid(row=i//2,column=i%2,sticky="w",padx=(0,16),pady=1)
                v=c["diem_rieng"].get(t,d["mapratings"].get(t,""))
                self.E(f,str(v),lambda s,t=t:ghi(t,s),3).pack(side="left",padx=(0,6))
                self.L(f,t,VANG if t in c["diem_rieng"] else CHU).pack(side="left")
        self.E(h,"",ve,24).pack(side="left",padx=6,ipady=3)
        self.N(h,"Về điểm gốc",lambda:self.luu(diem_rieng={})).pack(side="left")
        o.pack(fill="x")
        ve()

    # ---- hiển thị, trạng thái
    def t_hien(self):
        c=self.cfg
        dang=muc_hien(c)
        self.L(self.f,"Hiện bao nhiêu thứ trên Atlas?",VANG,True).pack(anchor="w")
        for t,s,q in MUC_HIEN:
            h=self.H()
            self.N(h,t,lambda q=q:self.luu(**q),t==dang,width=10).pack(side="left",padx=(0,8))
            self.L(h,s,CHU if t==dang else MO).pack(side="left")
        if not dang: self.L(self.f,"Bạn đang tự chỉnh. Bấm một mức để dùng lại bộ có sẵn.",MO).pack(anchor="w")
        self.L(self.f,"Bật, tắt",VANG,True).pack(anchor="w",pady=(10,0))
        self.luoi(None,[(("✓  " if self.hl[k] else "     ")+t,lambda k=k:self.luu(**doi_khoa(self.cfg,k)),self.hl[k]) for k,t in CHINH],2)
        h=self.H(pady=(10,2))
        for k,ten in (("co","Cỡ chung"),("dam","Độ đậm chung")):
            self.L(h,ten,VANG,True).pack(side="left",padx=(0,4))
            self.dem(h,k,c[k],*SO[k][1:],lambda v,k=k:self.luu(**{k:v}),"%%, từ %d tới %d    "%SO[k][1:],"left")
        self.N(self.H(),"Đưa cỡ, màu, độ đậm và nét của mọi phần về ban đầu",lambda:self.luu(co=SO["co"][0],dam=SO["dam"][0],mau_canh=MAU_CANH,mau_chon=cau_hinh(None)["mau_chon"],kieu=cau_hinh(None)["kieu"])).pack(side="left")
        h=self.H(pady=(14,2))
        self.N(h,"Tắt cài đặt nâng cao" if c["nang_cao"] else "Cài đặt nâng cao",lambda:self.luu(nang_cao=not c["nang_cao"]),c["nang_cao"]).pack(side="left",padx=(0,6))
        self.N(h,"Báo lỗi",lambda:self.mo("Trạng thái")).pack(side="left",padx=(0,6))
        self.N(h,"Về mặc định",lambda:self.luu(**{k:v for k,v in cau_hinh(None).items() if k not in ("nhom","nhom_map","diem_rieng","muon")})).pack(side="left")
        self.L(self.f,"Nâng cao có thêm màu, từng loại nhãn, số bước, điểm map, trọng số Ritual, tuyển quân và xếp trận. Không cần mở vẫn dùng được hết phần trên.",MO,wraplength=640).pack(anchor="w")

    def xem_thu(self):
        """Hình mẫu vẽ bằng đúng kiểu đang chọn, không cần mở game."""
        from tui_atlas import Ve
        cv=tk.Canvas(self.f,height=250,bg="#2a2620",bd=0,highlightthickness=0)
        cv.pack(fill="x",pady=(4,2))
        but=Ve(cv)
        but.icon=self.at.icon
        def ve(w):
            a=atlas_mau(self.at.data,w,250,self.a["wh"][1] if self.a else 1080)
            c=hieu_luc(cau_hinh({**self.cfg,"phan":{**self.cfg["phan"],"Mục tiêu":True,"Hideout":True},"tim":"","tim_nd":[],"tim_biome":[],"tam_map":0,"nhom":[{"khoa":"citadels","bat":True}],"ho_duong":False,"khoa":False,"mo":False,"duong":True,"tim_duong":True,
                "unique":False,"lineage":False,"arbiter":False,"bien_trong":False,"vung":False,"ritual":False,"ritual_bang":False,"phe":False,"tuyen":False,"muiten_xa":0,"lech_x":0,"lech_y":0}))
            chuan_bi(a,c,self.at.data,chon=[((3,0),"#ffcc33","ho")])
            but.ve(a,c,self.at.data)
        cv.bind("<Configure>",lambda e:ve(e.width))

    def bang_kieu(self,cac,mot=False):
        """Lưới chỉnh kiểu. cac: [(tên nhóm, các mục của KIEU)]. mot: công tắc của mục trùng công tắc đầu trang nên không hiện lại."""
        kieu=self.cfg["kieu"]
        doi=lambda k,**q:self.luu(kieu={**self.cfg["kieu"],k:{**self.cfg["kieu"][k],**q}})
        o=tk.Frame(self.f,bg=NEN)
        o.pack(fill="x")
        o.columnconfigure(1,weight=1)
        o.columnconfigure(7,minsize=30)
        d=0
        for nhom,ds in cac:
            self.L(o,nhom,VANG,True).grid(row=d,column=0,columnspan=2,sticky="w",pady=(8,2))
            for j,s in enumerate(("Cỡ %","Nét %","Đậm nhạt %","Màu","Chữ đậm")):
                if any("cnmsd"[j] in x[3] for x in ds): self.L(o,s,MO).grid(row=d,column=2+j,padx=4,pady=(8,2))
            d+=1
            for k,ten,khoa,cot in ds:
                q=kieu[k]
                bat=self.hl[khoa] if khoa else self.hl["kieu"][k]["hien"]
                if not mot: self.N(o,"Bật" if bat else "Tắt",lambda k=k,khoa=khoa:self.luu(**doi_khoa(self.cfg,khoa or k,not khoa)),bat,width=4).grid(row=d,column=0,pady=1)
                self.L(o,ten,CHU if bat else MO).grid(row=d,column=1,sticky="w",padx=8)
                for j,c in enumerate("cnm"):
                    if c not in cot: continue
                    n,a,b=KIEU_COT[c]
                    e=tk.Entry(o,width=6,bg=NUT,fg=VANG,insertbackground=CHU,bd=0,justify="center",font=("Segoe UI",10,"bold"),highlightthickness=1,highlightbackground=MO,highlightcolor=XANH)
                    self.so.gan(e,("kieu",k,n),q[n],lambda v,k=k,n=n:doi(k,**{n:v}),a,b)
                    e.grid(row=d,column=2+j,padx=4,ipady=2)
                if "d" in cot: self.N(o,"Đậm" if q["dam"] else "Thường",lambda k=k,q=q:doi(k,dam=not q["dam"]),q["dam"],width=7).grid(row=d,column=6,padx=4)
                m=(self.cfg["mau_canh"] if self.cfg["mau_canh"]!=MAU_CANH else "") if k=="canh" else q["mau"]      # màu đường nối giữa các map đã có chỗ lưu riêng
                if "s" in cot:
                    dm=lambda v,k=k:self.luu(mau_canh=v) if k=="canh" else doi(k,mau=v)
                    (self.mau(o,m,dm) if m else self.N(o,"Gốc",lambda dm=dm:self.chon_mau(None,dm))).grid(row=d,column=5,padx=4)
                if q!=kieu_goc(k) or m: self.N(o,"↺",lambda k=k:self.luu(kieu={**self.cfg["kieu"],k:kieu_goc(k)},**({"mau_canh":MAU_CANH} if k=="canh" else {}))).grid(row=d,column=7)
                d+=1

    def t_chi_tiet(self):
        c=self.cfg
        for ten,ds in CONG_TAC:
            self.L(self.f,ten,VANG,True).pack(anchor="w",pady=(8,0))
            self.luoi(None,[(("✓  " if self.hl[k] else "     ")+t,lambda k=k:self.luu(**doi_khoa(self.cfg,k)),self.hl[k]) for k,t in ds],2)
        self.L(self.f,"Ngôn ngữ tên map và nội dung",VANG,True).pack(anchor="w",pady=(8,0))
        self.luoi(None,[(t.capitalize() or "English",lambda t=t:self.luu(ngon=t),c["ngon"]==t) for t in ["",*self.at.data["dich"]]],5)
        self.L(self.f,"Ô tìm nhận cả tên tiếng Anh lẫn tên theo ngôn ngữ đã chọn. Dữ liệu gốc không có tiếng Việt.",MO).pack(anchor="w")
        self.L(self.f,"Màu",VANG,True).pack(anchor="w",pady=(8,0))
        h=self.H()
        for i,(t,m,f) in enumerate([("Cạnh Atlas",c["mau_canh"],lambda v:self.luu(mau_canh=v))]+[(x["Label"],c["mau_biome"].get(x["Label"]) or "#"+"".join("%02x"%int(q*255) for q in x["BorderColor"][:3]),
                lambda v,t=x["Label"]:self.luu(mau_biome={**self.cfg["mau_biome"],t:v})) for x in self.at.data["biome"].values()]):
            if i and not i%5: h=self.H()
            o=tk.Frame(h,bg=NEN,width=122,height=26)
            o.pack_propagate(False)
            o.pack(side="left")
            self.mau(o,m,f).pack(side="left",padx=(0,5))
            self.L(o,t).pack(side="left")
        self.L(self.f,"Viền biome",VANG,True).pack(anchor="w",pady=(8,0))
        self.luoi(None,[(x["Label"],lambda t=x["Label"]:self.luu(an_biome=[y for y in c["an_biome"] if y!=t] if t in c["an_biome"] else c["an_biome"]+[t]),x["Label"] not in c["an_biome"]) for x in self.at.data["biome"].values()],4)
        self.L(self.f,"Số",VANG,True).pack(anchor="w",pady=(8,0))
        for k,t in SO_TEN:
            h=self.H()
            self.L(h,t).pack(side="left")
            self.dem(h,k,c[k],*SO[k][1:],lambda v,k=k:self.luu(**{k:v}))
        self.N(self.H(),"Đưa mọi thứ về mặc định",lambda:self.luu(**cau_hinh(None))).pack(side="left",pady=8)

    def t_tt(self):
        h=self.H()
        for s,f in (("Đọc lại",lambda:setattr(self.at,"lai",True)),("Xuất JSON",self.at.xuat),("Đóng",self.at.bang)):
            self.N(h,s,f).pack(side="left",padx=(0,6))
        tt=self.L(self.f,"",XANH,wraplength=600)
        tt.pack(anchor="w",pady=8)
        def song():
            a=self.a
            s=self.at.lydo
            if a:
                rt=a.get("ritual")
                s+="\nPhóng %.2f, nấc %s. Tàu %d. Dấu nhân vật: %s."%(a["zoom"],round((a["zoom"]-.85)/.05),len(a["tau"]),"thấy" if a["nguoi"] else "chưa thấy")
                s+="\nBảng Ritual: %s."%("lệch %d, %d ô, %d chỉ số, còn chọn %s"%(rt["lech"],len(rt["bang"]),len(rt["stat"]),rt["con"] or "?") if rt else "chưa thấy")
                s+="\nHideout có thưởng: %d. Trạm tuyển quân: %d."%(sum("thuong" in t for t in a["nodes"]),sum("quan" in t for t in a["nodes"]))
            tt.config(text=s)
        self.song=song


def atlas_mau(d,w,h,cao):
    """Năm map mẫu cho hình xem thử. cao: chiều cao màn hình game, để cỡ chữ giống trong game."""
    from tui_atlas_tinh import thong_tin
    ra=[]
    for i,(ma,x,y,xong,nd) in enumerate((("MapPort",.12,.2,1,[]),("MapAlpineRidge",.37,.55,0,["Breach","Ritual"]),("MapUberBoss_IronCitadel",.6,.12,0,[]),("PlayerAtlasHideout",.82,.52,0,[]),("MapUberBoss_StoneCitadel",.4,1.9,0,[]))):
        ra.append({**thong_tin(d,ma,2,xong,True,[],[]),"nd":nd,"stat":[],"rieng":False,"xy":(i,0),"x":x*w,"y":y*h,"w":60,"h":30})
    ra[3].update(thuong="15x Divine Orb",chu="")
    return {"nodes":ra,"canh":[(0,i,0,i+1,0) for i in range(4)],"wh":(w,h),"cao":cao,"che":[],"zoom":1.5,"tau":[],"nguoi":None,"ritual":None,"bug_ho":{}}


XEP_TIM=(False,"Ít bước nhất"),(True,"Gần chỗ đang đứng")


class Thanh:
    """Thanh tìm map tự hiện trên đầu màn hình khi mở Atlas. Kéo chữ "Tìm map" để dời."""
    def __init__(self,at):
        self.at=at
        u=at.m.m.u
        q=at.cfg["kieu"]["thanh"]
        self.co,self.mo=q["co"],min(99,q["nhat"])
        c=self.c=tk.Toplevel(at.lop.r,bg=XANH)
        c.withdraw()
        c.overrideredirect(True)
        c.attributes("-topmost",True,"-alpha",self.mo/100)     # đặt trước kieu_cua và không bằng đúng 1
        o=tk.Frame(c,bg=NEN2)
        o.pack(fill="both",expand=True,padx=1,pady=1)
        h=tk.Frame(o,bg=NEN2)
        h.pack(fill="x",padx=6,pady=5)
        N=lambda s,f:tk.Button(h,text=s,command=f,bg=NUT,fg=CHU,bd=0,padx=8,pady=2,font=self.F(10),cursor="hand2",takefocus=0)
        keo=tk.Label(h,text="⠿ Tìm map",bg=NEN2,fg=VANG,font=self.F(11,"bold"),cursor="fleur")
        keo.pack(side="left",padx=(0,6))
        self.ghim,go=tach_tim(at.cfg["tim"])                # các tên đã thêm, và chữ đang gõ dở
        self.bien=tk.StringVar(c,go)
        e=self.e=tk.Entry(h,textvariable=self.bien,width=28,bg=NUT,fg=CHU,insertbackground=CHU,bd=0,font=self.F(12))
        e.pack(side="left",ipady=3)
        cong=N("+ Thêm",self.them)
        cong.pack(side="left",padx=(4,0))
        x=N("✕",self.xoa)
        x.pack(side="left",padx=(4,0))
        mr=N("Mở rộng",at.bang)
        mr.pack(side="left",padx=(4,0))
        self.o_tim,self.nut_mr,self.co_tim,self.hang=(e,cong,x),mr,True,h
        self.o=tk.Frame(o,bg=NEN2)
        self.o.pack(fill="x",padx=6)
        self.hien,self.ky,self.hen,self.keo,self.cho=False,None,None,None,None
        c.update_idletasks()
        self.h=at.lop.chinh.kieu_cua(c)                    # bấm nút không giành cửa sổ với game; riêng ô gõ thì cần
        e.bind("<Button-1>",lambda _:(u.SetForegroundWindow(self.h),e.focus_force()))
        e.bind("<Return>",lambda _:self.them() if self.bien.get().strip() else at.m.m.ve_game())      # Enter là thêm, ô trống thì về game
        e.bind("<Escape>",lambda _:at.m.m.ve_game())
        self.bien.trace_add("write",self.doi)
        keo.bind("<Button-1>",lambda v:setattr(self,"keo",(v.x_root-c.winfo_x(),v.y_root-c.winfo_y())))
        keo.bind("<B1-Motion>",lambda v:c.geometry("+%d+%d"%(v.x_root-self.keo[0],v.y_root-self.keo[1])))
        keo.bind("<ButtonRelease-1>",self.tha)

    def F(self,n,*k):
        return ("Segoe UI",max(6,round(n*self.co/100)),*k)

    def bo(self):
        """Đóng hẳn để dựng lại theo cỡ mới."""
        if self.hen: self.luu()
        self.c.destroy()

    def tha(self,_):
        x,y,w,h=self.kh
        self.keo=None
        self.at.luu(thanh_x=round(1000*(self.c.winfo_x()+self.c.winfo_width()/2-x)/w),thanh_y=round(1000*(self.c.winfo_y()-y)/h))

    def them(self,ten=None):
        """Đưa chữ đang gõ, hoặc tên gợi ý vừa bấm, thành một map trong danh sách tìm."""
        self.ghim,_=tach_tim(ghep_tim(self.ghim+[ten or self.bien.get()]))
        self.bien.set("")
        self.luu()

    def bot(self,ten):
        """Bỏ một map khỏi danh sách tìm. Đường đang chọn tới map đó cũng bỏ theo."""
        self.ghim=[k for k in self.ghim if k!=ten]
        self.ky=None
        self.luu()
        a,o=self.at.anh and self.at.anh[1],self.at.chon.get("tim",(None,))[0]
        if a and o and o not in [tuple(t["xy"]) for _,t in ket_qua(a,self.at.hl)]: self.at.chon.pop("tim",None)

    def doi(self,*_):
        if "," in self.bien.get():                        # gõ dấu phẩy cũng là thêm
            self.ghim,go=tach_tim(ghep_tim(self.ghim+[self.bien.get()]))
            self.bien.set(go)
            self.e.icursor("end")
        if self.hen: self.c.after_cancel(self.hen)
        self.hen=self.c.after(300,self.luu)
        self.ky=None

    def luu(self):
        if self.hen: self.c.after_cancel(self.hen)
        self.hen=None
        if (self.ghim,self.bien.get().strip())!=tach_tim(self.at.cfg["tim"]): self.at.luu(tim=ghep_tim(self.ghim,self.bien.get()))

    def xoa(self):
        self.ghim=[]
        self.bien.set("")
        self.at.chon.pop("tim",None)
        self.at.luu(tim="",tim_nd=[],tim_biome=[])

    def an(self):
        if self.hien:
            self.c.withdraw()
            self.hien=False

    def nhip(self,kh):
        self.kh,cfg=kh,self.at.hl
        bat=phan_bat(cfg,"Tìm map")
        if bat!=self.co_tim:                              # phần Tìm map tắt thì chỉ còn danh sách Hideout
            self.co_tim=bat
            for w in self.o_tim: w.pack(side="left",padx=(4,0),before=self.nut_mr) if bat else w.pack_forget()
        m=min(99,cfg["kieu"]["thanh"]["nhat"])
        if m!=self.mo:
            self.mo=m
            self.c.attributes("-alpha",m/100)
        x,y,w,h=kh
        if not self.hen and self.c.focus_get() is not self.e and (self.ghim,self.bien.get().strip())!=(moi:=tach_tim(self.at.cfg["tim"])):     # đổi từ Bảng Atlas
            self.ghim=moi[0]
            self.bien.set(moi[1])
        a=self.at.anh and self.at.anh[1]
        chon=self.at.chon.get("tim",(None,))[0]
        ky=id(a),chon,cfg["tim"],cfg["tim_gan"],cfg["mau_chon"],cfg["ngon"],self.at.chon.get("hide"),cfg["ho_bao"],cfg["ho_div"],cfg["ho_ds"],cfg["ho_xa"],cfg["ho_duong"],cfg["tam_map"],tuple(cfg["phan"].values())
        if a and ky!=self.ky:
            self.ky=ky
            self.ve(a,cfg,chon)
        if not self.keo:
            r=self.c.winfo_reqwidth()
            cho=max(x,min(x+w-r,x+round(w*cfg["thanh_x"]/1000-r/2))),y+round(h*cfg["thanh_y"]/1000)
            if cho!=self.cho:
                self.cho=cho
                self.c.geometry("+%d+%d"%cho)
        if not self.hien:
            self.hien=True
            self.c.deiconify()

    def xep(self,ds,dau=""):
        """Xếp các nút ngắn thành hàng, hết chỗ thì xuống hàng."""
        rong=max(round(440*self.co/100),self.hang.winfo_reqwidth()-12)
        hang=None
        if dau: ds=[(dau,None,None,None),*ds]
        for s,f,nen,mau in ds:
            n=tk.Button(self.o,text=s,command=f,bg=nen,fg=mau,bd=0,padx=8,font=self.F(10),cursor="hand2",takefocus=0) if f else tk.Label(self.o,text=s,bg=NEN2,fg=MO,font=self.F(9))
            r=n.winfo_reqwidth()+5
            if hang is None or con<r:
                hang=tk.Frame(self.o,bg=NEN2)
                hang.pack(fill="x",pady=(0,4))
                con=rong
            n.pack(in_=hang,side="left",padx=(0,5))
            n.lift()
            con-=r

    def ve(self,a,cfg,chon):
        """Các map khớp gần nhất, bấm để vẽ đường."""
        tim=cfg["tim"] or cfg["tim_nd"] or cfg["tim_biome"]
        kq=ket_qua(a,cfg) if tim and cfg["thanh"] else []
        dich=self.at.dich
        ho=[] if not cfg["ho_ds"] else ds_hideout(a,cfg=cfg) if cfg["ho_duong"] else ds_ho(a,cfg)
        ho_chon=self.at.chon.get("hide",(None,))[0]
        co_o=phan_bat(cfg,"Tìm map")
        go=self.bien.get().strip()
        the=list(zip(self.ghim,dem_tim(kq,self.ghim))) if co_o else []
        goi=[t for t in goi_y(go,self.at.data,self.at.data["dich"].get(cfg["ngon"],{}),8) if t.casefold() not in [k.casefold() for k in self.ghim]][:4] if co_o and go else []
        noi=(loi_tim(a,cfg,kq) if tim else "",
            [(chu_buoc(b,t)+"   "+dich(t["ten"])+("   "+", ".join(map(dich,t["nd"])) if t["nd"] else "")+("   · ở xa" if t.get("nho") else ""),tuple(t["xy"]),tuple(t["xy"])==chon) for b,t in chon_dong(kq,cfg)],
            [(("★ " if ho_quy(t,cfg) else "")+dong_hideout(b,t),tuple(t["xy"]),tuple(t["xy"])==ho_chon) for b,t in ho],len(ho),cfg["tim_gan"],cfg["mau_chon"],the,goi,bool(go),cfg["kieu"]["dg_tim"]["mau"])
        if noi==getattr(self,"noi",None): return
        self.noi=noi
        for v in self.o.winfo_children(): v.destroy()
        self.xep([("%s  %d  ✕"%(dich(k),n),lambda k=k:self.bot(k),(XANH if cfg["kieu"]["dg_tim"]["mau"] or len(the)+bool(go)<2 else MAU_TEN[i%len(MAU_TEN)]) if n else NUT,NEN if n else MO) for i,(k,n) in enumerate(the)])
        if goi: self.xep([("+ "+dich(t),lambda t=t:self.them(t),NUT,VANG) for t in goi],"Bấm để thêm")
        if noi[2]:
            tk.Label(self.o,text="%d Hideout · Giá trị giảm dần"%noi[3],bg=NEN2,fg="#ffcc33",font=self.F(10,"bold"),anchor="w").pack(fill="x")
        khung=self.o
        if len(noi[2])>5:
            khung=tk.Text(self.o,height=10,width=42,bg=NEN2,bd=0,highlightthickness=0,takefocus=0)
            khung.pack(fill="x")
        for s,xy,b in noi[2]:
            nut=tk.Button(khung,text=s,command=lambda xy=xy,b=b:self.at.chon.pop("hide",None) if b else self.at.chon.update(hide=(xy,"#ffcc33")),bg="#ffcc33" if not b else XANH,fg="#1a1405",bd=0,
                anchor="w",padx=8,font=self.F(10,"bold"),cursor="hand2",takefocus=0)
            if khung is self.o:
                nut.pack(fill="x",pady=(0,3))
            else:
                khung.window_create("end",window=nut)
                khung.insert("end","\n")
                nut.bind("<MouseWheel>",lambda e:khung.yview_scroll(-1 if e.delta>0 else 1,"units"))
        if khung is not self.o: khung.configure(state="disabled")
        if noi[0]: tk.Label(self.o,text=noi[0],bg=NEN2,fg=MO,font=self.F(9),anchor="w",justify="left",wraplength=round(440*self.co/100)).pack(fill="x")
        else: tk.Frame(self.o,bg=NEN2,height=1).pack()
        if noi[1]:
            g=tk.Frame(self.o,bg=NEN2)
            g.pack(fill="x",pady=(2,4))
            tk.Label(g,text="Xếp theo",bg=NEN2,fg=MO,font=self.F(9)).pack(side="left",padx=(0,6))
            for v,s in XEP_TIM:
                b=cfg["tim_gan"]==v
                tk.Button(g,text=("✓ " if b else "")+s,command=lambda v=v:self.at.luu(tim_gan=v),bg=XANH if b else NUT,fg=NEN if b else CHU,bd=0,padx=8,font=self.F(9),cursor="hand2",takefocus=0).pack(side="left",padx=(0,5))
        for s,xy,b in noi[1]:
            tk.Button(self.o,text=s,command=lambda xy=xy,b=b:self.at.chon.pop("tim",None) if b else self.at.chon.update(tim=(xy,cfg["mau_chon"])),bg=cfg["mau_chon"] if b else NUT,fg=NEN if b else CHU,bd=0,
                anchor="w",padx=8,font=self.F(10),cursor="hand2",takefocus=0).pack(fill="x",pady=(0,3))
