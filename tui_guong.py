"""Grand Mirror đang phát triển: đếm lân cận trên đồ thị, không khẳng định kết quả server."""
from collections import defaultdict


def cau_hinh(q):
    q=q if isinstance(q,dict) else {}
    bo={"city":True,"buoc":2,"top":3,"guong":False,"an_del":True,"xem":True}
    for k,v in bo.items():
        if type(q.get(k)) is type(v):
            bo[k]=q[k]
    bo["buoc"]=min(4,max(1,bo["buoc"]))
    bo["top"]=min(5,max(1,bo["top"]))
    return bo


def cai_dat(b,than,L,N,hang,px,d):
    c=cau_hinh(d.get("guong_cfg"))
    def dat(k,v):
        b.dat(guong_cfg={**cau_hinh(b.d.get("guong_cfg")),k:v})
    L(than,"Tính năng đang phát triển – Đừng dùng", "#ffb779",14,True).pack(anchor="w")
    L(than,"City chỉ đếm map chưa xong trong cùng thành phố. Số hiển thị là ước tính vùng phủ.", "#bbc8d1",12,wraplength=px(400)).pack(anchor="w",pady=6)
    for k,t,n in (("buoc","Số bước nối",4),("top","Số vị trí tốt nhất",5)):
        h=hang()
        L(h,t,width=16,anchor="w").pack(side="left")
        b.o_so(h,"guong_"+k,c[k],lambda v,k=k:dat(k,v),1,n,"từ 1 tới %d"%n)
    for k,t in (("city","Chỉ tính trong cùng City"),("guong","Chỉ xét map đã có Grand Mirror"),("an_del","Bỏ qua đích có Delirium"),("xem","Rê chuột để xem vùng dự kiến")):
        h=hang()
        N(h,"Bật" if c[k] else "Tắt",lambda k=k:dat(k,not c[k]),c[k],width=4).pack(side="left",padx=(0,8))
        L(h,t).pack(side="left")
    L(than,"Chỉ xếp hạng điểm bạn xác nhận qua Nhật ký Atlas. Rê chuột xem ước tính, không đảm bảo Fogbank.", "#99acbf",12,wraplength=px(405)).pack(anchor="w",pady=6)


def xep(a,c):
    ds={tuple(t["xy"]):t for t in a["nodes"]}
    # Dùng biome của node, không dựa vào tên tiếng Anh của map.
    city={p:t.get("biome","") for p,t in ds.items() if t.get("biome","").endswith(" City")}
    ke=defaultdict(set)
    for _,x,y,u,v in a["canh"]:
        p,q=(x,y),(u,v)
        if c["city"] and (p not in city or city[p]!=city.get(q)):
            continue
        if p in ds and q in ds and p!=q:
            ke[p].add(q)
            ke[q].add(p)
    def map_thuong(t):
        return (t["ma"].startswith("Map") and t.get("loai")!="unique"
                and not {"hideout","tower","pinnacle"}.intersection(t.get("tags",[])))
    dich={k for k,t in ds.items() if map_thuong(t) and t["tt"] in ("Mở","Chưa mở")
          and not (c["an_del"] and "Delirium" in t["nd"])}
    kq={}
    for p,t in ds.items():
        if c["city"] and p not in city:
            continue
        if t["tt"]!="Mở" or not map_thuong(t) or (c["guong"] and "Grand Mirror" not in t["nd"]):
            continue
        da={p}
        lop={p}
        for _ in range(c["buoc"]):
            lop={v for u in lop for v in ke[u]}-da
            da.update(lop)
        kq[p]=(da-{p})&dich
    return ds,kq



import json
import time
from pathlib import Path

TEP=Path(__file__).with_name("nhat_ky_atlas.jsonl")


def cai_nhat(b,than,L,N,hang,px,d):
    for s in ("Chỉ lưu trên máy khi mở Atlas. Không ghi ảnh, tên tài khoản hay chat.",
              "Tự ghi thay đổi của map, biểu tượng, trạng thái và đường nối. Giữ tối đa hai tệp, mỗi tệp 4 MiB.",
              "Rê đúng tâm map, giữ Ctrl + Shift + F7 nếu game từ chối, F8 nếu cho đặt (cũng giữ Ctrl + Shift). Không bấm thay bạn.",
              "Bật Grand Mirror để xem kết quả. Xác nhận chỉ áp dụng tới khi đóng Atlas hoặc map thay đổi.",
              "Tệp: "+str(TEP)):
        L(than,s,"#bbc8d1",12,wraplength=px(400)).pack(anchor="w",pady=5)


def dau(t):
    return (t["ma"],t["biome"],t["tt"],tuple(t["nd"]),tuple(t.get("co_gm",())))


class NhatAtlas:
    def __init__(self,tep=TEP):
        self.tep=tep
        self.xoa()

    def xoa(self):
        self.cu={}
        self.luc=0
        self.nhan={}
        self.phim=False
        self.bao=""

    def ghi(self,loai,ds):
        b=(json.dumps([int(time.time()),loai,ds],ensure_ascii=False,separators=(",",":"))+"\n").encode()
        if self.tep.exists() and self.tep.stat().st_size+len(b)>4194304:
            self.tep.replace(self.tep.with_suffix(".cu.jsonl"))
        with self.tep.open("ab") as f:
            f.write(b)

    def doc(self,a):
        if time.monotonic()<self.luc:
            return
        self.luc=time.monotonic()+1
        ke=defaultdict(set)
        for _,x,y,u,v in a["canh"]:
            ke[x,y].add((u,v))
            ke[u,v].add((x,y))
        moi={}
        doi=[]
        for t in a["nodes"]:
            p=tuple(t["xy"])
            v=(dau(t),tuple(sorted(ke[p])),tuple(t.get("stat",())))
            moi[p]=v
            if self.cu.get(p)!=v:
                doi.append((p,v))
        doi.extend((p,None) for p in self.cu.keys()-moi.keys())
        for i in range(0,len(doi),100):
            self.ghi("map",doi[i:i+100])
        self.cu=moi
        con={p:v for p,v in self.nhan.items() if p in moi and moi[p][0]==v[0]}
        if len(con)!=len(self.nhan):
            self.bao=""
        self.nhan=con

    def danh(self,at,a,kh,le):
        giu=lambda k:bool(at.m.m.u.GetAsyncKeyState(k)&0x8000)
        bam=giu(17) and giu(16) and (giu(118) or giu(119))
        moi=bam and not self.phim
        self.phim=bam
        if not moi:
            return
        x,y=at.chuot(kh)
        if any(l<=x<=l+w and b<=y<=b+h for l,b,w,h in a.get("che",())):
            return
        ds=[t for t in a["nodes"] if (t["x"]+le[0]-x)**2+(t["y"]+le[1]-y)**2<=24**2]
        if len(ds)!=1:
            return
        t=ds[0]
        p=tuple(t["xy"])
        ok=not giu(118)
        self.ghi("cho_dat" if ok else "tu_choi",[p,dau(t)])
        self.nhan={**self.nhan,p:(dau(t),ok)}
        self.bao=t["ten"]+(" · Cho đặt" if ok else " · Bị chặn")


def da_xac_nhan(ds,kq,nhan):
    return {p:v for p in nhan if (v:=kq.get(p)) and nhan[p]==(dau(ds[p]),True)}


class GrandMirror:
    def __init__(self,atlas):
        self.nk=NhatAtlas()
        self.at=atlas
        self.cua=self.cu=self.ky=None
        self.goc=(0,0)
        atlas.lop.r.after(150,self.nhip)

    def tao(self):
        lop=self.at.lop
        tk=lop.tk
        nen="#010203"
        c=self.cua=tk.Toplevel(lop.r,bg=nen)
        c.withdraw()
        c.overrideredirect(True)
        c.attributes("-topmost",True,"-transparentcolor",nen)
        self.cv=tk.Canvas(c,bg=nen,bd=0,highlightthickness=0)
        self.cv.pack(fill="both",expand=True)
        c.update_idletasks()
        u=self.at.m.m.u
        h=lop.chinh.kieu_cua(c)
        u.SetWindowLongW(h,-20,u.GetWindowLongW(h,-20)|32)

    def an(self):
        if self.cua and self.cu:
            self.cua.withdraw()
        self.cu=self.ky=None

    def nhip(self):
        at=self.at
        try:
            anh=at.anh
            if not at.guong_bat() or not anh or not at.m.m.truoc():
                self.an()
                return
            kh,a=anh
            x,y,w,h=kh
            c=cau_hinh(at.m.dat.get("guong_cfg"))
            if self.cu is not a or self.cfg!=c:
                self.ds,self.uoc=xep(a,c)
                self.cfg=c
                self.o=defaultdict(list)
                for p,t in self.ds.items():
                    self.o[int(t["x"]//64),int(t["y"]//64)].append(p)
            le=at.doi[1] if at.doi and at.doi[0] is a else (0,0)
            u,v=at.chuot(kh)
            def xy(p):
                t=self.ds[p]
                return round(t["x"]+le[0]),round(t["y"]+le[1])
            def thay(p):
                i,j=xy(p)
                return 25<i<w-25 and 86<j<h-55 and not any(l<=i<=l+r and b<=j<=b+s for l,b,r,s in a.get("che",()))
            def xa(p):
                i,j=xy(p)
                return (i-u)**2+(j-v)**2
            nhan_map=self.nk.nhan if at.ghi_guong() else {}
            self.kq=da_xac_nhan(self.ds,self.uoc,nhan_map)

            ds=[p for p in self.kq if thay(p)]
            top=sorted(ds,key=lambda p:(-len(self.kq[p]),p))[:c["top"]]
            gx,gy=int((u-le[0])//64),int((v-le[1])//64)
            quanh=(p for i in range(gx-1,gx+2) for j in range(gy-1,gy+2) for p in self.o.get((i,j),()) if thay(p))
            gan=min(quanh,key=xa,default=None) if c["xem"] else None
            if gan is not None and xa(gan)>26**2:
                gan=None
            trang=""
            if gan is not None and gan not in self.kq:
                t=self.ds[gan]
                if nhan_map.get(gan)==(dau(t),False):
                    trang="Game từ chối"
                elif c["city"] and not t["biome"].endswith(" City"):
                    trang="Ngoài City"
                elif t["tt"]!="Mở":
                    trang=t["tt"]
                elif gan not in self.uoc:
                    trang="Không phù hợp bộ lọc"
                else:
                    trang=str(len(self.uoc[gan]))+" map lân cận · Chưa xác nhận đặt được"
                trang=t["ten"]+" · "+trang
            chon=gan if gan in self.kq else None if gan is not None else top[0] if top else None
            if not self.cua:
                self.tao()
            cv=self.cv
            ky=(kh,c,trang,self.nk.bao,at.ghi_guong(),bool(self.uoc),tuple((p,xy(p),len(self.kq[p])) for p in top),chon,
                tuple(sorted(xy(p) for p in self.kq[chon] if thay(p))) if chon else ())
            if ky==self.ky:
                self.cu=a
                return
            self.cua.geometry(f"{w}x{h}{x:+d}{y:+d}")
            cv.delete("all")
            def nhan(i,j,t,mau):
                o=cv.create_text(i,j,text=t,font=("Segoe UI",-13,"bold"),fill=mau)
                l,b,r,s=cv.bbox(o)
                z=cv.create_rectangle(l-6,b-3,r+6,s+3,fill="#10212b",outline=mau)
                cv.tag_lower(z,o)
            if chon:
                for i,j in ky[-1]:
                    cv.create_oval(i-15,j-15,i+15,j+15,outline="#63ecd1",width=2)
                for p in set(top+[chon]):
                    i,j=xy(p)
                    mau="#ffda77" if p==chon else "#bacfff"
                    cv.create_oval(i-20,j-20,i+20,j+20,outline=mau,width=3)
                    so=("#%d  "%(top.index(p)+1)) if p in top else ""
                    nhan(i,j-34,so+str(len(self.kq[p])),mau)
                txt=f"{self.ds[chon]['ten']}   •   {len(self.kq[chon])} map lân cận   /   {c['buoc']} bước"
            else:
                txt=trang or ("Không có map phù hợp bộ lọc" if not self.uoc else "Chưa có điểm xác nhận trong khung" if at.ghi_guong() else "Bật Nhật ký Atlas để xác nhận điểm đặt")
            if c["city"]:
                txt=(self.ds[chon]["biome"] if chon else "City")+"   ·   "+txt
            nhan(w//2,80,"GRAND MIRROR   ·   Đang phát triển – Đừng dùng     |     "+txt,"#ffda77")
            if at.ghi_guong() and self.nk.bao: nhan(w//2,110,self.nk.bao,"#aacbda")
            if not self.cu: self.cua.deiconify()
            self.ky,self.cu=ky,a
        except Exception as e:
            self.an()
            at.loi(e)
        finally:
            at.lop.r.after(60 if at.guong_bat() else 300,self.nhip)

