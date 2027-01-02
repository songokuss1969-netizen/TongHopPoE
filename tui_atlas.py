"""Atlas của Flip. Tk chỉ nhận kết quả đã đọc, không chạm vào tiến trình game."""
import ctypes,json,threading,time,tempfile
from pathlib import Path
from tui_atlas_luat import khop_tim,chi_tim,tinh_buoc_nho,mui_ten,nhat,sang,hieu_luc,doi_khoa,phan_bat,PHAN_CHON,HO_THUONG,CHINH,MUC_HIEN,SO,bang_gia,cau_hinh,chu_div,chuan_bi,ho_quy,muc_hien,dong_phe,ghi_ritual,mau_diem,mod_exp,nhan_ngan,qua_day,xuat_duoc

NEN="#010203"
LOP=("canh","duong","cham","nhan","chu","noi","noi_chu")


def cai_dat(b,than,L,N,hang,px,d):
    cfg=hieu_luc(cau_hinh(d.get("atlas_cfg")))
    if not b.chon:
        dat=lambda **k:b.dat(atlas_cfg={**cau_hinh(b.d.get("atlas_cfg")),**k})
        h=hang()
        N(h,"Bật Atlas và mở Tìm map" if tat_atlas(d) else "Mở Tìm map & chỉ đường",lambda:mo_ngoai(b),True).pack(side="left",padx=(0,8))
        L(h,"Trong game thì cứ mở Atlas, thanh tìm tự hiện").pack(side="left")
        L(than,"Hiện trên Atlas","#7fd8c4",14,True).pack(anchor="w")
        h,dang=hang(),muc_hien(cfg)
        for ten,_,q in MUC_HIEN:
            N(h,ten,lambda q=q:dat(**q),ten==dang,width=9).pack(side="left",padx=(0,6))
        L(than,next((s for ten,s,_ in MUC_HIEN if ten==dang),"Bạn đang tự chỉnh. Bấm một mức để dùng lại bộ có sẵn."),"#adbac4",12,wraplength=px(390)).pack(anchor="w")
        for k,ten in CHINH:
            h=hang()
            N(h,"Bật" if cfg[k] else "Tắt",lambda k=k:dat(**doi_khoa(cau_hinh(b.d.get("atlas_cfg")),k)),cfg[k],width=4).pack(side="left",padx=(0,8))
            L(h,ten).pack(side="left")
        if cfg["ho_bao"]:
            h=hang()
            L(h,"Báo hideout từ").pack(side="left",padx=(0,8))
            b.o_so(h,"ho_div",cfg["ho_div"],lambda v:dat(ho_div=v),*SO["ho_div"][1:],"div trở lên")
            L(than,"Muốn báo thêm món khác: bấm nút Mở ở trên, vào trang Hideout.","#adbac4",12,wraplength=px(390)).pack(anchor="w")
        L(than,"Bật tắt từng phần, đổi màu, cỡ chữ, đường kẻ: bấm nút Mở ở trên, chỉnh ở đầu mỗi trang.","#adbac4",12,wraplength=px(390)).pack(anchor="w")
    b.ve_phim(than,L,N,hang,px,d)


def tat_atlas(d):
    return not (d.get("hien",True) and (d.get("plugin") or {}).get("atlas",False))


def mo_ngoai(b):
    """Mở Tìm map từ trang cài đặt. Cửa sổ do overlay trong game mở, vì chỉ nơi đó đọc được Atlas."""
    if tat_atlas(b.d): b.dat(hien=True,plugin={"atlas":True})
    b.gui("atlas_mo")


def doc_du_lieu():
    """Dữ liệu Atlas, tên map các ngôn ngữ và icon."""
    o=Path(__file__)
    doc=lambda n:json.loads(o.with_name(n).read_text(encoding="utf8"))
    d=doc("tui_atlas.json")
    for k,n in (("dich","tui_atlas_ten.json"),("icon","tui_atlas_hinh.json")):
        try: d[k]=doc(n)
        except (OSError,ValueError): d[k]={}
    return d


class Icon:
    """Icon theo tên nội dung. Lấy cỡ có sẵn gần nhất."""
    def __init__(self,tk,goc,d):
        self.tk,self.goc,self.d,self.nho=tk,goc,d.get("icon") or {},{}

    def lay(self,nd,co,ten=None):
        ten=ten or (self.d.get("nd") or {}).get(nd)
        b=(self.d.get("hinh") or {}).get(ten)
        if not b: return None
        k=min(b,key=lambda s:abs(int(s)-co))
        if (ten,k) not in self.nho:
            try: self.nho[ten,k]=self.tk.PhotoImage(master=self.goc,data=b[k])
            except self.tk.TclError: self.nho[ten,k]=None
        return self.nho[ten,k]


class Ve:
    icon=None
    phe=None

    def __init__(self,cv):
        from tkinter import font
        self.cv,self.font=cv,font
        self.hinh={}
        self.cu={}
        self.goc=(0,0)
        self.phong={}
        self.nhan=[]                                      # (trái, trên, phải, dưới, mục) để rê chuột

    def co_chu(self,co,dam=False):
        co=max(7,round(co*self.ti))
        if (co,dam) not in self.phong:
            f=self.font.Font(root=self.cv,family="Segoe UI",size=-co,weight="bold" if dam else "normal")
            self.phong[co,dam]=f,{}
        return self.phong[co,dam][0]

    def rong(self,s,co,dam=False):
        f=self.co_chu(co,dam)
        nho=self.phong[max(7,round(co*self.ti)),dam][1]
        if s not in nho:
            if len(nho)>4000: nho.clear()
            nho[s]=f.measure(s)
        return nho[s]

    def net(self,k,loai,xy,lop="nhan",yen=False,**o):
        """Tạo hoặc sửa lại đúng hình cũ. `yen` là hình đứng yên khi kéo bản đồ."""
        self.dung.add(k)
        if k not in self.hinh:
            self.hinh[k]=getattr(self.cv,"create_"+loai)(*xy,tags=("yen" if yen else "atlas",lop),**o)
        elif self.cu[k]!=(xy,o):
            self.cv.coords(self.hinh[k],*xy)
            if o!=self.cu[k][1]:
                self.cv.itemconfigure(self.hinh[k],**o)
        self.cu[k]=(xy,o)

    def xong(self,dau=None):
        """Bỏ hình thừa. `dau` là nhóm khóa được vẽ lượt này."""
        for k in [k for k in self.hinh if k not in self.dung and (dau is None or k[0]==dau)]:
            self.cv.delete(self.hinh.pop(k))
            self.cu.pop(k)
        for t in LOP:
            self.cv.tag_raise(t)

    def hop(self,k,x,y,dong,vien,lop=("noi","noi_chu"),yen=True,nen="#10181e",co=12,giua=False,muc=None):
        """Khung nhiều dòng chữ [(chữ, màu)]. muc: lấy kiểu của mục đó. Trả (trái, trên, phải, dưới)."""
        dam=False
        if muc:
            q=self.kieu[muc]
            dam,co,p=q["dam"],co*q["co"]/100,q["nhat"]
            if muc!="the" and not self.kieu["nen"]["hien"]:
                dong,nen,vien=[(s,q["mau"] or self.chu_noi(m,nen)) for s,m in dong],"",""
            elif q["mau"]:                                # nền sáng thì đổi màu nền, không thì đổi màu chữ
                if sang(nen)>=90: nen=q["mau"]; dong=[(s,"#1a1405" if sang(nen)>=90 else "#ffffff") for s,_ in dong]
                else: dong=[(s,q["mau"]) for s,_ in dong]
            if nen=="#10181e": nen=self.kieu["nen"]["mau"] or nen
            dong,nen,vien=[(s,nhat(m,p)) for s,m in dong],nhat(nen,p),nhat(vien,p)
        f=self.co_chu(co,dam)
        cao=f.metrics("linespace")
        r=max((self.rong(s,co,dam) for s,_ in dong),default=0)
        if giua: x-=r/2+6
        self.net((k,"nen"),"rectangle",(x,y,x+r+12,y+cao*len(dong)+8),lop[0],yen,fill=nen,outline=vien)
        for i,(s,m) in enumerate(dong):
            if not nen: self.net((k,"b",i),"text",(x+7,y+5+cao*i),lop[0],yen,text=s,fill="#000000",font=f,anchor="nw")
            self.net((k,"d",i),"text",(x+6,y+4+cao*i),lop[1],yen,text=s,fill=m,font=f,anchor="nw")
        return x,y,x+r+12,y+cao*len(dong)+8

    @staticmethod
    def chu_noi(m,nen):
        """Bỏ nền thì chữ tối đổi sang màu của nền, nền cũng tối thì dùng màu trắng."""
        return m if sang(m)>=90 else nen if nen and sang(nen)>=90 else "#ffffff"

    def to(self,k,m):
        """Màu của một mục: màu người chơi chọn hoặc màu gốc, rồi làm nhạt."""
        q=self.kieu[k]
        return nhat(q["mau"] or m,q["nhat"])

    def tuyen(self,o,m,day,f,buoc,tam,chung):
        """f: đậm nhạt riêng của phần có đường này. Một đường: các đoạn thẳng và mũi tên nhỏ. Cạnh chung nhiều màu thì mũi tên so le, cùng màu thì vẽ một lần."""
        duong,mtd=self.kieu["duong"],self.kieu["mtd"]
        c=max(7*self.ti,day*2.2)*mtd["co"]/100
        nhip=c*buoc
        for a,b in zip(o,o[1:]):
            p,q=tam.get(a),tam.get(b)
            if not p or not q or ("p",m,a,b) in self.dung: continue
            ds=list(chung[min(a,b),max(a,b)])
            if duong["hien"]: self.net(("p",m,a,b),"line",(*p,*q),"duong",fill=nhat(m,duong["nhat"]*f/100),width=day)
            if not mtd["hien"]: continue
            dx,dy=q[0]-p[0],q[1]-p[1]
            dai=(dx*dx+dy*dy)**.5
            if dai<1: continue
            u,v=dx/dai,dy/dai
            s,j=nhip*(ds.index(m)+.5)/len(ds),0
            while s<dai and j<60:
                x,y=p[0]+u*s,p[1]+v*s
                if -20<x<self.w+20 and -20<y<self.h+20:
                    e=c/2
                    self.net(("m",m,a,b,j),"polygon",(x+u*e,y+v*e,x-u*e-v*e,y-v*e+u*e,x-u*e+v*e,y-v*e-u*e),"duong",fill=nhat(mtd["mau"] or m,mtd["nhat"]*f/100),outline="")
                s,j=s+nhip,j+1

    def ve_mui(self,mui,thang):
        w,h,ti=self.w,self.h,self.ti
        tia,km,kb=(self.kieu[k] for k in ("tia","mui","buoc"))
        co=ti*km["co"]/100                                # cỡ mũi tên và tên đích
        cu=self.dung
        self.dung=set()
        if mui and tia["hien"]:
            x,y=w/2,h/2
            self.net(("giua",),"oval",(x-4*ti,y-4*ti,x+4*ti,y+4*ti),"noi",True,fill="#f1f1ed",outline="#101214")
        nhan_mui=[]
        nhan_buoc=[]
        for m in sorted(mui,key=lambda m:bool(m.get("bam"))):     # map đang bấm chọn vẽ sau cùng, nằm trên các đường khác
            bam=m.get("bam")
            i=m["o"]
            x,y,p,q=m["x"],m["y"],m["u"],m["v"]
            e,k=x-p*14*co,y-q*14*co
            if not thang and tia["hien"]:
                self.net(("t",i),"line",(w/2+p*9*ti,h/2+q*9*ti,e,k),"noi",True,fill=m["mau"] if bam else self.to("tia","#a9aaa6"),width=max(1,round((1.5 if not bam else 4)*ti*tia["net"]/100)))

            self.net(("n",i),"polygon",(x,y,e-q*7*co,k+p*7*co,e+q*7*co,k-p*7*co),"noi",True,fill=m["mau"] if bam else self.to("mui",m["mau"]),outline="#101214")
            so="đã thấy" if m.get("nho") else "%d bước"%m["buoc"]
            rong=self.rong(so,11*kb["co"]/100,kb["dam"])+16
            cao=26*ti*kb["co"]/100
            for f in (.56,.40,.71,.28,.82,.18):
                bx=w/2+(e-w/2)*f
                by=h/2+(k-h/2)*f
                if not any(abs(bx-a)<(rong+b)/2 and abs(by-c)<max(24,cao) for a,b,c in nhan_buoc):
                    break
            nhan_buoc.append((bx,rong,by))
            if kb["hien"]: self.hop(("buoc_tia",i),bx,by-12*ti*kb["co"]/100,[(so,m["mau"])],"#647181",co=11,giua=True,muc="buoc")
            s=m["ten"]
            r=self.rong(s,11*km["co"]/100,km["dam"])/2+8
            tx,ty=max(r,min(w-r,e-p*(16*co+abs(p)*r))),max(4,min(h-24*co,k-q*20*co-10*co))
            # Tách nhãn khi các đích cùng hướng, giữ đúng hướng mũi tên.
            for j in range(1,25):
                if not any(abs(tx-a)<r+b and abs(ty-c)<max(26,28*co) for a,b,c in nhan_mui):
                    break
                delta=((j+1)//2)*(1 if j%2 else -1)
                if abs(p)>abs(q):
                    ty=max(4,min(h-24*co,k-q*20*co-10*co+delta*max(28,30*co)))
                else:
                    tx=max(r,min(w-r,e-p*(16*co+abs(p)*r)+delta*(2*r+4)))
            nhan_mui.append((tx,r,ty))
            self.hop(("nt",i),tx,ty,[(s,m["mau"])],"#39434b",co=11,giua=True,muc="mui")
        for k in getattr(self,"net_mui",set())-self.dung:
            if k in self.hinh:
                self.cv.delete(self.hinh.pop(k))
                self.cu.pop(k)
        self.net_mui=self.dung
        cu.update(self.dung)
        self.dung=cu
        self.cv.tag_raise("noi_chu")

    def doi_tia(self,u,v,cap_nhat=True):
        if cap_nhat:
            ds,xa,thang=self.dich_mui
            self.ve_mui(mui_ten(ds,self.w,self.h,xa,lech=(u,v)),thang)
        for k in self.tia:
            x,y,i,j=self.cu[k][0]
            self.cv.coords(self.hinh[k],x,y,i+u,j+v)

    def ve(self,a,cfg,d=None,tuyen_rt=(),tran=()):
        """tuyen_rt: các đường Ritual đang chọn [(ô, thưởng, màu)]."""
        w,h=self.w,self.h=a["wh"]
        self.ti=max(.7,min(2.5,a.get("cao",h)/1080))*cfg["co"]/100
        K=self.kieu=cfg["kieu"]
        ti=self.ti
        if "ve" not in a:
            chuan_bi(a,cfg,d)
        v,ds=a["ve"],a["ve"]["ds"]
        self.dung=set()
        self.nhan=[]
        self.co_tuyen=bool(tuyen_rt)
        tam={o:(t["x"],t["y"]) for o,t in ds.items() if -w<t["x"]<2*w and -h<t["y"]<2*h}
        trong=lambda x,y,le=0:-le<x<w+le and -le<y<h+le
        che=lambda x,y:any(l<=x<=l+u and m<=y<=m+n for l,m,u,n in a["che"])
        day=max(1,max(1,ti)*K["duong"]["net"]/50)
        if cfg["canh"] and not v["rieng"]:
            for c in a["canh"]:
                p,q=tam.get(tuple(c[-4:-2])),tam.get(tuple(c[-2:]))
                if p and q and (trong(*p,300) or trong(*q,300)):
                    self.net(("c",*c[-4:]),"line",(*p,*q),"canh",fill=nhat(cfg["mau_canh"],K["canh"]["nhat"]),width=K["canh"]["net"]/100,dash=(3,4))
        self.tia=[]
        def kd(ng,m,n):
            """Màu, độ dày, đậm nhạt của đường thuộc một phần. Màu riêng của phần thắng màu chung."""
            q=K["dg_"+ng]
            if ng=="tim" and m==cfg["mau_chon"]: return m,n*q["net"]/100,100      # map đang bấm chọn luôn giữ màu riêng
            return q["mau"] or K["duong"]["mau"] or m,n*q["net"]/100,q["nhat"]
        xem=[x for x in v["xem"] if x["di"] and K["dg_"+x["ly"][3]]["hien"]]
        them=[x for x in v["them"] if K["dg_"+x[3]]["hien"]]
        da_bam={x[0] for x in them if x[3]=="tim"}        # đường của nó vẽ bằng màu chọn, khỏi vẽ thêm màu thường
        di=[(x["di"],*kd(x["ly"][3],x["ly"][0],day)) for x in xem if len(x["di"])>1 and tuple(x["t"]["xy"]) not in da_bam]+[(p,*kd(ng,m,day*1.6)) for _,m,p,ng in them if p and len(p)>1]
        if cfg["thang"]:
            dich={tuple(x["t"]["xy"]):kd(x["ly"][3],x["ly"][0],day) for x in xem}
            dich.update({o:kd(ng,m,day*1.6) for o,m,p,ng in them})
            if not K["duong"]["hien"]: dich={}
            for o,(m,n,f) in dich.items():
                k=("tam_map",o)
                self.net(k,"line",(w/2,h/2,ds[o]["x"],ds[o]["y"]),"duong",yen=True,fill=nhat(m,K["duong"]["nhat"]*f/100),width=n)
                self.tia.append(k)
            di=[]
        chung={}
        for o,m,n,f in di:
            for x,y in zip(o,o[1:]):
                c=chung.setdefault((min(x,y),max(x,y)),{})
                c[m]=max(n,c.get(m,0))
        for o,m,n,f in di:
            self.tuyen(o,m,n,f,cfg["thua"],tam,chung)
            if o[0] in tam and (K["duong"]["hien"] or K["mtd"]["hien"]):
                x,y=tam[o[0]]
                self.net(("dau",o[0]),"oval",(x-5*ti,y-5*ti,x+5*ti,y+5*ti),"cham",fill="#33ff33",outline="#000000")
        nguoi=a.get("nguoi") or (w/2,h/2)
        vg=K["vong"]
        def vong(k,o,r,m):
            x,y,r=ds[o]["x"],ds[o]["y"],r*ti*vg["co"]/100
            if vg["hien"]: self.net(k,"oval",(x-r,y-r,x+r,y+r),"cham",outline=self.to("vong",m),width=2*vg["net"]/100)
        for o,m,p,ng in v["them"]:
            for j,r in enumerate((16,21)): vong(("v",o,j),o,r,m)
            x,y=ds[o]["x"],ds[o]["y"]
            if not trong(x,y) and not cfg["thang"] and K["duong"]["hien"] and K["dg_"+ng]["hien"]:
                m,n,f=kd(ng,m,2)
                self.net(("tia",o),"line",(*nguoi,x,y),"duong",fill=nhat(m,K["duong"]["nhat"]*f/100),width=n*K["duong"]["net"]/100)
        for o in v["muon"]: vong(("mu",o),o,16,"#ffd126")
        if a.get("nguoi") and di and (K["duong"]["hien"] or K["mtd"]["hien"]):
            x,y=nguoi
            self.net(("toi",),"oval",(x-4*ti,y-4*ti,x+4*ti,y+4*ti),"cham",fill="#ff4d4d",outline="#000000")
        cho=[]
        def dat(x,y,r,cao,ep):
            """Tìm chỗ không đè nhãn khác."""
            x,y=x+cfg["lech_x"]*ti,y+cfg["lech_y"]*ti
            xx=max(r,min(w-r,x))
            for i in (36,-54,74,-92):
                yy=y+i*ti
                if 20<yy<h-20 and all(abs(yy-q)>cao+u or abs(xx-p)>r+s for p,q,s,u in cho):
                    break
            else:
                if not ep: return
                yy=y+36*ti
            cho.append((xx,yy,r,cao))
            return xx,yy
        for x in sorted(v["xem"],key=lambda x:(not x["noi"],not x["t"].get("bug"),x["t"]["tt"]!="Mở")):
            t=x["t"]
            if trong(t["x"],t["y"]) and not che(t["x"],t["y"]):
                self.mot(x,cfg,v,dat)
        for i,u in enumerate(v["vung"]):
            ds_v=[a["nodes"][j] for j in u["map"]]
            ds_v=[t for t in ds_v if trong(t["x"],t["y"])]
            if not ds_v: continue
            t=a["nodes"][u["giua"]]
            x=max(min(k["x"] for k in ds_v),min(max(k["x"] for k in ds_v),t["x"]))
            y=max(min(k["y"] for k in ds_v),min(max(k["y"] for k in ds_v),t["y"]))
            if che(x,y): continue
            con=u["tong"]-u["xong"]
            s="%s   %s"%(con if not u["xong"] else "%d/%d"%(con,u["tong"]),u["biome"] or "?")
            if cfg["nd"] and u["nd"]:
                s+="   "+"  ".join("%s %d"%n if n[1]>1 else n[0] for n in u["nd"][:3])
            b=self.hop(("vung",i),x,y,[(s,"#59ff59" if u["mo"] else "#ffe533")],cfg["mau_biome"].get(u["biome"]) or self.mau(u["mau"]),("nhan","chu"),False,giua=True,muc="vung")
            self.nhan.append((*b,{"vung":u}))
        if cfg["tau"]:
            for k,o in v["suong"].items():
                if o in tam and trong(*tam[o]):
                    x,y=tam[o]
                    r=14*ti
                    thuyen=self.icon and self.icon.lay("",34*ti,"UnchartedShip")
                    if thuyen:
                        self.net(("tau",o),"image",(x,y),"nhan",image=thuyen)
                        self.nhan.append((x-r,y-r,x+r,y+r,{"khoi":k}))
                        continue
                    self.net(("tau",o),"polygon",(x-r,y,x+r,y,x+r*.6,y+r*.6,x-r*.6,y+r*.6),"nhan",fill="#0a141f",outline="#59d9ff",width=2)
                    self.net(("buom",o),"polygon",(x,y-r,x+r*.7,y-2,x,y-2),"nhan",fill="#59d9ff",outline="")
                    self.nhan.append((x-r,y-r,x+r,y+r,{"khoi":k}))
            for x in a.get("tau",()):
                if x[2]:
                    self.nhan.append((x[3],x[4],x[3]+x[5],x[4]+x[6],{"khoi":(x[0]>>4,x[1]>>4)}))
        for i,(o,mods,m) in enumerate(tuyen_rt):
            for j,(p,q) in enumerate(zip(o,o[1:])):
                if p in tam and q in tam:
                    self.net(("rt",i,j),"line",(*tam[p],*tam[q]),"duong",fill=self.to("ritual",m),width=3*K["ritual"]["net"]/100)
                if q in tam and trong(*tam[q]):
                    self.hop(("rn",i,j),tam[q][0],tam[q][1]-(34+i*22)*ti*K["ritual"]["co"]/100,[(" + ".join(filter(None,mods[j])),m)],m,yen=False,giua=True,muc="ritual")
            if o[0] in tam:
                x,y=tam[o[0]]
                self.net(("rd",i),"oval",(x-16*ti,y-16*ti,x+16*ti,y+16*ti),"cham",outline=self.to("ritual",m),width=3*K["ritual"]["net"]/100)
        if a.get("bao_loc") and not v["rieng"]:
            self.hop(("bao_loc",),w/2,90*ti,[(a["bao_loc"],"#ffda77")],"#876934",giua=True)
        self.dich_mui=v["dich_mui"],v["xa_mui"],cfg["thang"]
        self.ve_mui(v["mui"],cfg["thang"])
        self.ve_phe(cfg)
        ve_tran(self,tran)
        self.xong()

    def ve_phe(self,cfg):
        """Bảng lâu đài của ba phe ở góc phải dưới."""
        p=self.phe if cfg["phe"] else None
        if not p: return
        goc,self.ti=self.ti,self.ti*self.kieu["phe"]["co"]/100
        try: self.bang_phe(p,cfg,self.kieu["phe"]["nhat"])
        finally: self.ti=goc

    def bang_phe(self,p,cfg,nh):
        ti,w=self.ti,(210 if cfg["phe_gon"] else 270)*self.ti
        if not p.get("phe"):
            s=p.get("loi") or "Đang tải bảng faction…"
            return self.hop(("phe",0),self.w*cfg["phe_x"]/1000-self.rong(s,11)-12,self.h*cfg["phe_y"]/1000-26*ti,[(s,nhat("#99999e",nh))],nhat("#3d382b",nh),co=11)
        ds,c=dong_phe(p)
        cao=(30 if cfg["phe_gon"] else 44)*ti
        so=f'{c["tuong"]:,}'.replace(",",".")
        cuoi=(("Lâu đài %d   Tướng %s   Sức %.0f%%"%(c["tong"],so,c["suc"]),"#cfd6dc"),("Blood Moon %d   Đang bị đánh %d"%(p["trang"],p["cong"]),"#f2a633"))
        w=max([w]+[self.rong(s,11)+16*ti for s,_ in cuoi])
        tong=len(ds)*(cao+4*ti)+44*ti
        x,y=max(0,self.w*cfg["phe_x"]/1000-w),max(0,self.h*cfg["phe_y"]/1000-tong)
        N=lambda k,loai,xy,lop="noi",**o:self.net(("phe",*k),loai,xy,lop,True,**{n:nhat(v,nh) if n in ("fill","outline") else v for n,v in o.items()})
        N(("n",),"rectangle",(x-6*ti,y-6*ti,x+w+6*ti,y+tong),fill="#121316",outline="#3d382b")
        for i,(t,m,l,n,pt) in enumerate(ds):
            g=y+cao/2-1
            N((i,0),"rectangle",(x,y,x+w,y+cao),fill="#1a1b1f",outline="")
            N((i,1),"rectangle",(x+2,y+cao-4*ti,x+2+(w-4)*pt/100,y+cao-1),fill=m,outline="")
            h=self.icon and self.icon.lay("",24*ti,"KnightBanner"+t)
            if h: N((i,2),"image",(x+18*ti,g),"noi_chu",image=h)
            k=0 if cfg["phe_gon"] else 9*ti
            N((i,3),"text",(x+36*ti,g-k),"noi_chu",text=t.upper(),fill="#ffffff",font=self.co_chu(12,True),anchor="w")
            if k: N((i,4),"text",(x+36*ti,g+k),"noi_chu",text=l,fill="#99999e",font=self.co_chu(11),anchor="w")
            N((i,5),"text",(x+w-6*ti,g+k),"noi_chu",text="%.1f%%"%pt,fill="#99999e",font=self.co_chu(11),anchor="e")
            N((i,6),"text",(x+w-(6 if k else 56)*ti,g-k),"noi_chu",text=str(n),fill=m,font=self.co_chu(15,True),anchor="e")
            y+=cao+4*ti
        for i,(s,m) in enumerate(cuoi):
            N(("c",i),"text",(x+2*ti,y+(10+17*i)*ti),"noi_chu",text=s,fill=m,font=self.co_chu(11),anchor="w")

    @staticmethod
    def mau(c,he=255):
        return "#"+"".join("%02x"%int(v*he) for v in c[:3])

    def mot(self,x,cfg,v,dat):
        """Mọi thứ của một map: nhãn, thưởng Ritual, thưởng hideout."""
        t,ti=x["t"],self.ti
        o=tuple(t["xy"])
        cho=self.nhan_map(x,cfg,v,dat)
        if not cho: return
        xx,duoi=cho
        if o in v["du"] and not self.co_tuyen:
            self.hop((("l",o),"du"),xx,duoi+3,[(nhan_ngan(s),"#73ff8c") for s in v["du"][o].split("\n")],"#1d5a2a",("nhan","chu"),False,"#061a08",giua=True,muc="ritual")
        if (cfg["hideout"] or chi_tim(cfg,HO_THUONG)) and t.get("thuong"):
            quy=ho_quy(t,cfg)                             # đáng giá thì nền vàng kèm giá, còn lại chỉ ghi tên
            self.hop((("l",o),"ho"),t["x"],t["y"]-t["h"]/2-(30 if quy else 26)*ti*self.kieu["ho"]["co"]/100,[("★ "+"   ".join(filter(None,(t["thuong"],quy and chu_div(t["gia_ho"])))),"#1a1405" if quy else "#ffe699")],
                "#ffffff" if quy else "#8a7434",("nhan","chu"),False,"#ffcc33" if quy else "#1a1405",giua=True,co=15 if quy else 12,muc="ho")

    def nhan_map(self,x,cfg,v,dat):
        """Nhãn của một map. Trả (giữa, mép dưới), hoặc None khi không có chỗ."""
        t,ti=x["t"],self.ti
        o=tuple(t["xy"])
        k,da=("l",o),t["tt"]=="Xong"
        kt,kp,kv,kd,ks=(self.kieu[n] for n in ("ten","phu","vien","day","diem"))
        ct,cp,cs=(n*q["co"]/100 for n,q in ((12,kt),(10,kp),(12,ks)))
        ten=x["ten"]
        dich=v["dich"]
        hien=dich.get(ten,ten) if kt["hien"] else ""
        phu=t["tt"]+("  "+t["biome"] if t["biome"] else "")
        hinh=[]
        if cfg["nd"] and t["nd"]:
            co=20*self.kieu["icon"]["co"]/100*ti
            if cfg["icon"] and self.icon and not da and not v["rieng"]:
                hinh=[i for i in (self.icon.lay(n,co) for n in t["nd"]) if i][:8]
            chu=[dich.get(n,n) for n in t["nd"] if not hinh or not self.icon.lay(n,co)]
            if chu: phu+="  ·  "+", ".join(chu)
        phu=phu if len(phu)<=40 else phu[:38]+"…"
        if v["rieng"] or not kp["hien"]: phu=""
        trai="%d›"%x["buoc"] if x["ly"] and x["buoc"]>0 and kt["hien"] else ""
        phai=str(t["diem"]) if cfg["diem"] and t["diem"] is not None else ""
        if cfg["so_node"]: trai="#%d "%t.get("i",0)+trai
        a,b=(self.rong(s,c,q["dam"])+10*ti if s else 0 for s,c,q in ((trai,ct,kt),(phai,cs,ks)))
        ri=sum(i.width()+2 for i in hinh)+4*ti if hinh else 0
        tren=18*ti*max(kt["co"] if hien or trai else 0,ks["co"] if phai else 0)/100
        duoi=max(16*ti*kp["co"]/100 if phu else 0,max(i.height() for i in hinh)+2 if hinh else 0)
        if not tren and not duoi:                         # đã tắt cả hai dòng: rê chuột vào map vẫn có thẻ
            r=18*ti
            self.nhan.append((t["x"]-r,t["y"]-r,t["x"]+r,t["y"]+r,x))
            return t["x"],t["y"]+r
        r=max(a+b+(self.rong(hien,ct,kt["dam"])+12*ti if tren else 0),self.rong(phu,cp,kp["dam"])+ri+12*ti if duoi else 0)/2
        cao=(tren+duoi)/2 if duoi else tren*10/18
        cho=dat(t["x"],t["y"],r,cao,x["noi"] or t.get("bug"))
        if not cho: return
        xx,yy=cho
        nhom=v["map_nhom"].get(ten.casefold())
        vien=(cfg["mau_biome"].get(t["biome"]) if not da else None) or self.mau(t["mau"],110 if da else 255) if cfg["bien"] and t["biome"] not in cfg["an_biome"] else "#46535f"
        if kv["mau"] and not da: vien=kv["mau"]
        if x["ly"]: vien=x["ly"][0]
        if kd["hien"]: self.net((k,0),"line",(t["x"],t["y"],xx,yy),"cham",fill=self.to("day",vien),width=kd["net"]/100)
        y0=yy-cao+tren if duoi else yy+cao
        giua=(yy-cao+y0)/2
        if t.get("bug") and cfg["hideout_bug"]:
            self.net((k,"bug"),"rectangle",(xx-r-4,yy-cao-4,xx+r+4,yy+cao+4),"nhan",outline="#ff3326",width=3)
        nen=(nhom["nen"] if nhom and not da else self.kieu["nen"]["mau"] or "#10181e") if self.kieu["nen"]["hien"] else ""
        day=kv["net"]/100
        if nen or kv["hien"]:
            self.net((k,1),"rectangle",(xx-r,yy-cao,xx+r,yy+cao),"nhan",fill=nen,outline=nhat(vien,kv["nhat"]) if kv["hien"] else "",width=max(day,2*min(1,day)) if x["ly"] else day)
        def viet(n,x,y,s,m,co,q,neo="center"):
            """Một dòng chữ. Không có nền thì thêm bóng đen cho dễ đọc."""
            if not nen:
                m=self.chu_noi(m,nhom and nhom["nen"])
            if q["mau"] and not da: m=q["mau"]
            if not nen:
                self.net((k,"b",n),"text",(x+1,y+1),"nhan",text=s,fill="#000000",font=self.co_chu(co,q["dam"]),anchor=neo)
            self.net((k,n),"text",(x,y),"chu",text=s,fill=nhat(m,q["nhat"]),font=self.co_chu(co,q["dam"]),anchor=neo)
        if trai: viet("t",xx-r+5*ti,giua,trai,"#ffe533",ct,kt,"w")
        if phai:
            m,c=mau_diem(t["diem"])
            self.net((k,"pn"),"rectangle",(xx+r-b,yy-cao+1,xx+r-1,y0),"nhan",fill="#3a444c" if da else nhat(m,ks["nhat"]),outline="")
            self.net((k,"p"),"text",(xx+r-b/2,giua),"chu",text=phai,fill="#869196" if da else c,font=self.co_chu(cs,ks["dam"]))
        if hien: viet(2,xx+(a-b)/2,giua,hien,"#869196" if da else nhom["chu"] if nhom else "#fff1cc",ct,kt)
        if duoi:
            g,tu=(y0+yy+cao)/2,xx+(self.rong(phu,cp,kp["dam"])-ri)/2+4*ti
            for i,h in enumerate(hinh):
                self.net((k,"i",i),"image",(tu,g),"chu",image=h,anchor="w")
                tu+=h.width()+2
            if phu: viet(3,xx-ri/2,g,phu,nhom["chu"] if nhom and not da else "#70dabe" if t["tt"]=="Mở" else "#99a9b7",cp,kp)
        self.nhan.append((xx-r,yy-cao,xx+r,yy+cao,x))
        return xx,yy+cao

    def duoi(self,x,y):
        """Nhãn đang nằm dưới chuột."""
        x,y=x-self.goc[0],y-self.goc[1]
        return next((n[4] for n in reversed(self.nhan) if n[0]<=x<=n[2] and n[1]<=y<=n[3]),None)

    def the(self,a,cfg,d,x,y):
        """Thẻ chi tiết cạnh chuột, hoặc các cạnh của khối biển dưới con tàu."""
        m=self.duoi(x,y)
        ky=id(a),id(m),x//6,y//6
        if ky==getattr(self,"ky_the",None): return
        self.ky_the=ky
        self.dung=set()
        if m and "khoi" in m:
            o=[k for k in a["ve"]["ds"] if (k[0]>>4,k[1]>>4)==m["khoi"]]
            p={k:(a["ve"]["ds"][k]["x"]+self.goc[0],a["ve"]["ds"][k]["y"]+self.goc[1]) for k in o}
            for c in a["canh"]:
                u,v=tuple(c[-4:-2]),tuple(c[-2:])
                if u in p and v in p:
                    self.net(("the",u,v),"line",(*p[u],*p[v]),"noi",True,fill="#59d9ff",width=4)
        elif m and cfg["the"]:
            dong=the_vung(m["vung"]) if "vung" in m else the_map(m,a,cfg,d)
            q=self.kieu["the"]
            co=self.co_chu(12*q["co"]/100,q["dam"])
            r=max(self.rong(s,12*q["co"]/100,q["dam"]) for s,_ in dong)+12
            cao=co.metrics("linespace")*len(dong)+8
            self.hop("the",min(x+18,self.w-r-4),max(4,min(y+14,self.h-cao-4)),dong,"#8f9aa3",nen="#121417",muc="the")
        for k in [k for k in self.hinh if (k[0]=="the") and k not in self.dung]:
            self.cv.delete(self.hinh.pop(k))
            self.cu.pop(k)
        self.cv.tag_raise("noi")
        self.cv.tag_raise("noi_chu")


def the_map(x,a,cfg,d):
    t=x["t"]
    mo="Chạy được ngay" if t["tt"]=="Mở" else "Đã xong" if t["tt"]=="Xong" else "Cách %d map"%x["buoc"] if x["buoc"]>0 else "Khóa cổng" if t["tt"]=="Khóa cổng" else "Chưa có đường tới"
    ten=lambda s:a["ve"]["dich"].get(s,s)
    ra=[(ten(x["ten"]),"#fff1cc"),(mo+("  ·  "+t["biome"] if t["biome"] else ""),"#73ff80" if t["tt"]=="Mở" else "#b8b8b8")]
    if t["diem"] is not None and phan_bat(cfg,"Điểm"):
        m=mau_diem(t["diem"])[0]
        ra.append(("Điểm: %d"%t["diem"],m))
    if t.get("bug") and cfg["hideout_bug"]:
        ra+=[("Đừng đặt thưởng hideout vào đây: map thêm ở 1.0.3c","#ff6155"),("có tin là không trả thưởng.","#ff6155")]
    if x["ly"]:
        ra.append(("Đường tới: "+x["ly"][1],x["ly"][0]))
    ra+=[("Nằm trên đường tới: "+n,m) for n,m in qua_day(tuple(t["xy"]),a["ve"]["xem"])[:6]]
    if t.get("thuong"):
        ra.append(("Thưởng hideout: "+"   ".join(filter(None,(t["thuong"],chu_div(t.get("gia_ho"))))),"#ffe699"))
    mau={m["m"]:m["mau"] for n in cfg["nhom"] if n["bat"] for m in n["muc"] if m["bat"]}
    if t["nd"]:
        ra+=[("Trong map này","#8c8c8c")]+[("   "+ten(n),mau.get(n,"#ffffff")) for n in t["nd"]]
    mod=mod_exp(t,d)
    if mod:
        ra+=[("Mod của map","#8c8c8c")]+[("   "+n,mau.get("stat:"+s,"#b8b8b8")) for s,n in mod]
    return ra


def the_vung(u):
    ra=[(u["biome"] or "?","#fff1cc"),("Map: %d"%u["tong"],"#ffffff")]
    if u["xong"]: ra.append(("Đã xong: %d"%u["xong"],"#b8b8b8"))
    if u["mo"]: ra.append(("Chạy được: %d"%u["mo"],"#59ff59"))
    return ra+[("%s  x%d"%n,"#ffffff") for n in u["nd"][:18]]+[("Phóng to để xem từng map.","#8c8c8c")]


def ve_tran(but,hinh):
    """Dấu xếp trận và quân Conquerors, vẽ trên cùng một nền trong suốt."""
    q=but.kieu["tran"]
    goc,but.ti=but.ti,but.ti*q["co"]/100
    try: hinh_tran(but,hinh,q["net"]/100,lambda m:nhat(m,q["nhat"]))
    finally: but.ti=goc


def hinh_tran(but,hinh,n,M):
    for i,x in enumerate(hinh):
        loai,k=x[0],("tran",i,x[0])
        if loai=="rect":
            but.net(k,"rectangle",(x[1],x[2],x[1]+x[3],x[2]+x[4]),"noi",True,outline=M(x[5]),width=x[6]*n)
        elif loai=="poly":
            but.net(k,"polygon",tuple(x[1]),"noi",True,outline=M(x[2]),width=x[3]*n,fill="")
        elif loai=="so":
            r=12*but.ti
            but.net(k,"oval",(x[1]-r,x[2]-r,x[1]+r,x[2]+r),"noi",True,fill="#101418",outline=M(x[4]),width=2*n)
            but.net((*k,1),"text",(x[1],x[2]),"noi_chu",True,text=x[3]+("✓" if x[5] else ""),fill=M(x[4]),font=but.co_chu(12,True))
        elif loai=="xoa":
            but.net(k,"text",(x[1],x[2]),"noi_chu",True,text="✕",fill=M(x[3]),font=but.co_chu(16,True))
        elif loai=="hop" and x[3]:
            but.hop(k,x[1],x[2],[(s,M(m)) for s,m in x[3]],M(x[4]))


class Atlas:
    def __init__(self,lop,gui):
        self.lop,self.gui,self.m=lop,gui,lop.may
        self.cua=self.panel=self.thanh=self.anh=self.cu=None
        self.icon=Icon(lop.tk,lop.r,{})
        self.xin_phe=self.xin_gia=0
        self.gia_cu=None
        self.ngoai=False                                  # cửa sổ Tìm map mở từ trang cài đặt, game đang ở nền
        self.xin_mo=self.m.dat.get("atlas_mo")
        self.nk=[]                                        # nhật ký Ritual của lần chạy này
        self.lydo="Đang chờ"
        self.lai=False
        self.log=set()
        self.ve_ms=0
        self.chay=False
        self.debug=False
        self.doi=None
        self.chon={}                                      # đích bấm trong bảng: tên mục thành (ô, màu)
        self.tuyen_rt=[]
        from tui_atlas_tinh import NhoMap
        self.nho=NhoMap(Path(__file__).parent/"cache"/"atlas_nho.json")      # map đã thấy, còn nhớ sau khi mở lại game
        self.tran=None
        self.hinh_tran=[]
        self.cfg_raw,self.cfg_cu=0,cau_hinh(None)
        self.hl_cu=None,None
        self.cfg_moi=None                                 # vừa đổi trong bảng, đang chờ server nhận
        self.data=doc_du_lieu()
        self.icon=Icon(lop.tk,lop.r,self.data)
        from tui_may import CO_GUONG
        self.guong=None
        if CO_GUONG:
            from tui_guong import GrandMirror
            self.guong=GrandMirror(self)
        lop.r.after(200,self.nhip)

    @property
    def cfg(self):
        if self.cfg_moi:
            c,luc=self.cfg_moi
            if time.time()-luc<2: return c
            self.cfg_moi=None
        raw=self.m.dat.get("atlas_cfg")
        if raw is not self.cfg_raw:
            self.cfg_raw,self.cfg_cu=raw,cau_hinh(raw)
        return self.cfg_cu

    @property
    def hl(self):
        """Cấu hình đang chạy thật, đã bỏ các phần bị tắt. cfg là cài đặt gốc để chỉnh và lưu."""
        c=self.cfg
        if c is not self.hl_cu[0]: self.hl_cu=c,hieu_luc(c)
        return self.hl_cu[1]

    def dich_chon(self):
        """Các đích bấm chọn của những phần đang bật: [(ô, màu, phần)]."""
        return [(*v,k if k!="hide" else "ho") for k,v in list(self.chon.items()) if phan_bat(self.cfg,PHAN_CHON[k])]

    def luu(self,**k):
        """Đổi cài đặt từ bảng trong game. Bấm liên tiếp thì chỉ gửi lần cuối."""
        self.cfg_moi=cau_hinh({**self.cfg,**k}),time.time()
        self.lop.r.after(350,self.gui_cfg,self.cfg_moi)

    def gui_cfg(self,c):
        if c is self.cfg_moi:
            self.m.dat["atlas_cfg"]=c[0]
            self.cfg_moi=c[0],time.time()
            self.gui(su="atlas_cfg",atlas_cfg=c[0])

    def ghi_guong(self):
        d=self.m.dat
        return bool(self.guong) and d.get("hien",True) and (d.get("plugin") or {}).get("nk_at",False)

    def guong_bat(self):
        d=self.m.dat
        return bool(self.guong) and d.get("hien",True) and (d.get("plugin") or {}).get("guong",False)

    def bat(self):
        d=self.m.dat
        return d.get("hien",True) and (d.get("plugin") or {}).get("atlas",False)

    def loi(self,e):
        self.lydo=str(e)[:160]
        if self.lydo not in self.log:
            self.log.add(self.lydo)
            try:
                with (Path(tempfile.gettempdir())/"flip_atlas.log").open("a",encoding="utf8") as f:
                    f.write(self.lydo+"\n")
            except OSError:
                pass

    def dich(self,s):
        return self.data["dich"].get(self.hl["ngon"],{}).get(s,s)

    def ghi_nk(self,a):
        """Nhật ký roll Ritual: mỗi trạng thái đường ghi một dòng."""
        rt=a.get("ritual")
        x=ghi_ritual(rt,self.data["ritualmods"]["rows"]) if rt and rt["che"] and self.hl["nhat_ky"] else None
        if not x or any({k:v for k,v in y.items() if k!="luc"}==x for y in self.nk[-50:]): return
        x["luc"]=time.strftime("%Y-%m-%d %H:%M:%S")
        self.nk=self.nk[-199:]+[x]
        try:
            p=self.tep_nk()
            p.parent.mkdir(exist_ok=True)
            with p.open("a",encoding="utf8") as f:
                f.write(json.dumps(x,ensure_ascii=False)+"\n")
        except OSError as e:
            self.loi(e)

    def tep_nk(self):
        return Path(__file__).parent/"cache"/"atlas_ritual.jsonl"

    def hoi_phe(self):
        """Nhờ server lấy bảng faction. Chỉ hỏi khi đang mở Atlas và bảng đang bật."""
        p=self.m.dat.get("atlas_phe") or {}
        cho=60 if p.get("loi") or not p else self.cfg["phe_phut"]*60
        if time.time()-self.xin_phe>cho:
            self.xin_phe=time.time()
            self.gui(su="atlas_phe")

    def hoi_gia(self):
        """Nhờ server lấy giá để định giá thưởng hideout."""
        p=self.m.dat.get("atlas_gia") or {}
        if p is not self.gia_cu:
            self.gia_cu=p
            self.data["gia"]=bang_gia(p.get("gia"))
        if time.time()-self.xin_gia>(1200 if p.get("gia") and not p.get("loi") else 90):
            self.xin_gia=time.time()
            self.gui(su="atlas_gia")

    def chuot(self,kh):
        p=self.m.m.w.POINT()
        self.m.m.u.GetCursorPos(ctypes.byref(p))
        return p.x-kh[0],p.y-kh[1]

    def game(self):
        """Cửa sổ game để đọc. Mở từ trang cài đặt thì đọc cả khi game ở nền."""
        return self.m.m.game() if self.ngoai else self.m.m.truoc()

    def nho_map(self,a):
        """Nhớ map đang thấy và thêm vào a["nho"] các map khớp ô tìm mà game chưa nạp lại."""
        cfg=self.hl
        try:
            self.nho.cap(a["nodes"],a["canh"])
        except OSError as e:
            self.loi(e)
        if cfg["tim"] or cfg["tim_nd"] or cfg["tim_biome"]:
            dich=self.data["dich"].get(cfg["ngon"],{})
            def hop(t):
                t["dich"]=[dich[x] for x in (t["ten"],*t["nd"]) if x in dich]
                return bool(khop_tim(t,cfg))
            a["nho"]=self.nho.tim(a,self.data,(cfg["tim"],tuple(cfg["tim_nd"]),tuple(cfg["tim_biome"]),cfg["ngon"]),hop)
            tinh_buoc_nho(self.nho,a["nho"])

    def doc_tran(self,bo,dt,kh,a):
        """Conquerors nằm ngoài bảng Atlas nên đọc riêng, mỗi nửa giây."""
        cfg=self.hl
        if not (cfg["tran"] or cfg["doi"]):
            self.hinh_tran=[]
            return
        co=bo.goc_ui()
        bo.wh,bo.nho=kh[2:],{}
        x=dt.doc(*co) if co else {}
        x={"tran":x.get("tran") if cfg["tran"] else None,"doi":x.get("doi") if cfg["doi"] else None,"loi":x.get("loi","")}
        if a:
            q={r["row"]:r["troop"] for r in self.data["conquerors"]["recruits"]}
            self.moi=sorted({(q[t["quan"]],v) for t in a["nodes"] if t.get("quan") in q for k,v in t.get("stat",()) if k==29036 and v>0})
        self.tran.cap(x,getattr(self,"moi",()))
        h=self.tran.hinh(cfg["tran_bang"])
        if h!=self.hinh_tran: self.hinh_tran=h

    def doc(self):
        from overlay import ChiSo
        from tui_atlas_doc import Doc
        from tui_atlas_tran import DocTran,Tran
        c=None
        m=self.m.m
        luc=0
        try:
            self.tran=Tran(self.loi,self.data)
            while self.bat() or self.guong_bat() or self.ghi_guong():
                try:
                    h=self.game()
                    kh=m.khung(h) if h else None
                    if not kh:
                        self.anh=None
                        self.hinh_tran=[]
                        if self.guong: self.guong.nk.xoa()
                        self.lydo="Game đang thu nhỏ" if h else "Chưa thấy game đang chạy" if self.ngoai else "Game ở nền"
                        time.sleep(.2)
                        continue
                    pid=m.w.DWORD()
                    m.u.GetWindowThreadProcessId(h,ctypes.byref(pid))
                    if not c or c.pid!=pid.value:
                        if c: c.dong()
                        c=None
                        c=ChiSo(pid.value)
                        bo=Doc(c)
                        dt=DocTran(bo)
                    if self.lai:
                        bo.giu.clear()
                        bo.rieng.clear()
                        bo.lech=None
                        self.lai=False
                    t=time.perf_counter()
                    a=bo.doc_bang(kh[2:])
                    loi=bo.loi
                    if a and self.bat():
                        self.nho_map(a)
                        chuan_bi(a,self.hl,self.data,self.chuot(kh),self.dich_chon())
                        self.ghi_nk(a)
                    if self.guong:
                        nk=self.guong.nk
                        if a and self.ghi_guong():
                            try:
                                nk.doc(a)
                            except OSError as e:
                                nk.bao="Lỗi ghi nhật ký: "+str(e)
                        else:
                            nk.xoa()
                    self.anh=(kh,a) if a else None
                    self.lydo=("Game UI → Atlas   %d map • %d cạnh\nĐọc lại %d • %.1f ms   Vẽ %.1f ms"%
                        (len(a["nodes"]),len(a["canh"]),a["doc_lai"],1000*(time.perf_counter()-t),self.ve_ms)) if a else loi
                    if self.bat() and time.time()-luc>.5:
                        luc=time.time()
                        self.doc_tran(bo,dt,kh,a)
                        bo.wh=kh[2:]
                    if not a:
                        time.sleep(.2)
                        continue
                    while (self.bat() or self.guong_bat() or self.ghi_guong()) and not self.lai and time.perf_counter()-t<.33:
                        time.sleep(.025)
                        if not self.game():
                            break
                        le=bo.dich()
                        if le is None:
                            break
                        self.doi=(a,le)
                        if self.ghi_guong() and m.u.GetForegroundWindow()==h:
                            try:
                                nk.danh(self,a,kh,le)
                            except OSError as e:
                                nk.bao="Lỗi ghi nhật ký: "+str(e)
                except Exception as e:
                    self.anh=None
                    self.hinh_tran=[]
                    self.loi(e)
                    time.sleep(1 if c else 4)
        finally:
            if c: c.dong()
            if self.tran: self.tran.dung()
            self.anh=None
            self.hinh_tran=[]
            if self.guong: self.guong.nk.xoa()
            try: self.nho.luu()
            except OSError as e: self.loi(e)
            self.chay=False

    def xuat(self):
        anh=self.anh
        if not anh:
            self.panel.bao("Hãy mở Atlas trong game.")
            return
        p=Path(tempfile.gettempdir())/("flip_atlas_%d.json"%time.time_ns())
        try:
            p.write_text(json.dumps(xuat_duoc(anh[1]),ensure_ascii=False),encoding="utf8")
            self.panel.bao(str(p))
        except OSError as e:
            self.panel.bao(str(e))

    def bang(self):
        self.ngoai=False
        if self.panel:
            self.panel.dong()
            self.panel=None
            self.m.m.ve_game()
            return
        from tui_atlas_bang import Bang
        self.panel=Bang(self)

    def lop_ve(self):
        tk=self.lop.tk
        c=self.cua=tk.Toplevel(self.lop.r,bg=NEN)
        c.withdraw()
        c.overrideredirect(True)
        c.attributes("-topmost",True,"-transparentcolor",NEN,"-alpha",.99)     # alpha đặt trước kieu_cua và không bằng đúng 1, để Tk khỏi tạo lại cửa sổ
        cv=tk.Canvas(c,bg=NEN,bd=0,highlightthickness=0)
        cv.pack(fill="both",expand=True)
        self.but=Ve(cv)
        self.but.icon=self.icon
        self.mo=99
        c.update_idletasks()
        u=self.m.m.u
        h=self.lop.chinh.kieu_cua(c)
        u.SetWindowLongW(h,-20,u.GetWindowLongW(h,-20)|32)

    def nhip(self):
        try:
            bat=self.bat()
            cfg=self.hl
            rt=self.tuyen_rt if phan_bat(cfg,"Ritual") else []
            if (bat or self.guong_bat() or self.ghi_guong()) and not self.chay:
                self.chay=True
                threading.Thread(target=self.doc,daemon=True).start()
            g=self.m.m.truoc() if bat else None
            anh=self.anh if g else None
            tran=self.hinh_tran if g else []
            if bat and (getattr(self.m,"mo_atlas",False) or (cfg["debug"] and not self.debug and not self.panel)):
                self.m.mo_atlas=False
                self.bang()
            xin=self.m.dat.get("atlas_mo")
            if bat and xin!=self.xin_mo:
                self.xin_mo=xin
                if not self.panel: self.bang()
                self.ngoai=True
                self.panel.r.lift()
            elif self.ngoai and g and self.m.m.u.GetForegroundWindow()==g: self.ngoai=False      # đã vào game: lại ẩn hiện theo game
            self.debug=bat and cfg["debug"]
            if self.panel:
                if not bat:
                    self.panel.dong()
                    self.panel=None
                else:
                    self.panel.nhip(bool(g) or self.ngoai)
            if self.thanh and self.thanh.co!=cfg["kieu"]["thanh"]["co"]:
                self.thanh.bo()
                self.thanh=None
            if anh and (cfg["thanh"] or cfg["ho_ds"] and cfg["ho_bao"] and any(ho_quy(x,cfg) for x in anh[1]["nodes"])):
                if not self.thanh:
                    from tui_atlas_bang import Thanh
                    self.thanh=Thanh(self)
                self.thanh.nhip(anh[0])
            elif self.thanh:
                self.thanh.an()
            if anh and cfg["phe"]: self.hoi_phe()
            if (anh or self.panel) and (cfg["ho_bao"] or cfg["ho_duong"] or self.panel and self.panel.trang=="Hideout"): self.hoi_gia()
            if not anh and not tran:
                if self.cua and self.cu:
                    self.cua.withdraw()
                    self.cu=None
                return
            a=anh and anh[1]
            if not self.cua: self.lop_ve()
            but=self.but
            ky=(a,tuple(x[0] for x in rt) if a else (),tran)
            if not self.cu or a is not self.cu[0] or ky[1:]!=self.cu[1:]:
                kh=anh[0] if anh else self.m.m.khung(g)
                x,y,w,h=kh
                self.cua.geometry(f"{w}x{h}{x:+d}{y:+d}")
                t=time.perf_counter()
                if but.goc!=(0,0):
                    u,v=but.goc
                    but.cv.move("atlas",-u,-v)
                    but.doi_tia(0,0,False)
                    but.goc=0,0
                but.ky_the=None
                but.kieu=cfg["kieu"]
                if min(99,cfg["dam"])!=self.mo:
                    self.mo=min(99,cfg["dam"])
                    self.cua.attributes("-alpha",self.mo/100)
                but.phe=self.m.dat.get("atlas_phe") or {}
                if a:
                    but.ve(a,cfg,self.data,[x[1:] for x in rt],tran)
                else:
                    but.w,but.h,but.ti,but.nhan,but.dung=w,h,max(.7,h/1080),[],set()
                    ve_tran(but,tran)
                    but.xong()
                self.ve_ms=(time.perf_counter()-t)*1000
                if not self.cu: self.cua.deiconify()
                self.cu=ky
            if a:
                if self.doi and self.doi[0] is a and self.doi[1]!=but.goc:
                    u,v=self.doi[1]
                    x,y=but.goc
                    but.cv.move("atlas",u-x,v-y)
                    but.doi_tia(u,v)
                    but.goc=u,v
                but.the(a,cfg,self.data,*self.chuot(anh[0]))
        except Exception as e:
            self.loi(e)
        finally:
            self.lop.r.after(40 if self.chay else 200,self.nhip)
