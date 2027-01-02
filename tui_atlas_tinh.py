"""Biến dữ liệu thô thành nhãn, không phụ thuộc game hoặc giao diện."""
import json,time
from pathlib import Path


def ti_le(w,h,k,s):
    x,y = w/2560,h/1600
    a,b = ((x,x),(y,y),(min(x,y),)*2)[k] if k in (0,1,2) else (x,y)
    return a*s,b*s


def thong_tin(d,ma,biome,co,mo,stat,nd):
    m = d["maps"].get(ma,{})
    ten = m.get("name") or ("Recruitment" if ma=="Conquerors_Endgame_Recruit" else "Player Hideout" if ma=="PlayerAtlasHideout" else ma.removeprefix("Map") or ma)
    tags = m.get("tags",[])
    b = d["biome"].get(str(biome),{})
    ds = [d["stat"].get(str(v)) for v in stat]
    ds.extend("Grand Mirror" if i in (24713,24714) else d["mapcontent"].get(str(i),{}).get("name") for i in nd)
    if ma.startswith("ExpeditionSubArea"):
        ds.append("Powerful Map Boss")
    if ma.startswith("ExpeditionLogBook"):
        ds.append("Grand Expedition")
    boss = "Pinnacle Map Boss" if "pinnacle" in tags else "Deadly Map Boss" if "deadlyboss" in tags else "Powerful Map Boss"
    ds = [] if "hideout" in tags else list(dict.fromkeys(boss if t=="Powerful Map Boss" else t for t in ds if t))
    tt = "Xong" if co&2 else ("Mở" if mo else "Khóa cổng") if co&1 else "Chưa mở"
    return dict(ma=ma,ten=ten,biome=b.get("Label",""),mau=b.get("BorderColor",[.5,.5,.5]),
                tt=tt,nd=ds,loai=m.get("type") or "",tags=tags,bi=biome,diem=d["mapratings"].get(ten))


def khop_toa_do(nodes):
    """Từ ô Atlas ra chỗ trên màn hình: (a,b,c, d,e,f) với x=a*u+b*v+c, y=d*u+e*v+f. None khi các map không nằm đều."""
    ds=[(*t["xy"],t["x"],t["y"]) for t in nodes]
    n=len(ds)
    if n<20: return
    u0,v0,x0,y0=(sum(t[i] for t in ds)/n for i in range(4))
    uu=uv=vv=ux=vx=uy=vy=0
    for u,v,x,y in ds:
        u,v,x,y=u-u0,v-v0,x-x0,y-y0
        uu+=u*u; uv+=u*v; vv+=v*v; ux+=u*x; vx+=v*x; uy+=u*y; vy+=v*y
    det=uu*vv-uv*uv
    if det<1e-6*max(1,uu*vv): return
    a,b,d,e=(ux*vv-vx*uv)/det,(vx*uu-ux*uv)/det,(uy*vv-vy*uv)/det,(vy*uu-uy*uv)/det
    c,f=x0-a*u0-b*v0,y0-d*u0-e*v0
    o=max((a*a+d*d)**.5,(b*b+e*e)**.5)
    lech=sorted(abs(a*u+b*v+c-x)+abs(d*u+e*v+f-y) for u,v,x,y in ds)[n//2]
    return (a,b,c,d,e,f) if o>0 and lech<=3*o else None


class NhoMap:
    """Nhớ các map đã thấy trên Atlas. Game chỉ nạp vùng đã kéo tới và quên hết khi mở lại, nên map ở xa sẽ mất khỏi ô tìm.
    Mỗi Atlas một hồ sơ. Đổi nhân vật hay mùa thì các ô trùng nhau khác tên map, nhờ vậy biết để sang hồ sơ khác."""
    HS=8                                                     # số hồ sơ giữ lại
    IT,GIONG=50,.8                                           # cần ngần này ô trùng và tỉ lệ giống để coi là cùng Atlas

    def __init__(self,tep):
        self.tep=Path(tep)
        self.ds=[]                                           # [[lúc dùng, {ô: (mã, biome, trạng thái, nội dung)}, {cạnh}]], mới dùng đứng đầu
        self.nay=None
        self.luc=self.luu_luc=0
        self.doi=False
        self.lan=0                                           # tăng mỗi khi có gì mới, để biết lúc nào phải tính lại đường
        self.nho_khop=None,{}
        try:
            j=json.loads(self.tep.read_text(encoding="utf8"))
            for luc,loai,o,*canh in j["hs"][:self.HS]:
                loai=[(str(m),int(b),str(t),tuple(map(str,nd))) for m,b,t,nd in loai]
                self.ds.append([float(luc),{(int(x),int(y)):loai[i] for x,y,i in o},{(int(x),int(y),int(u),int(v)) for x,y,u,v in (canh[0] if canh else ())}])
        except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError):
            self.ds=[]

    def giong(self,o,nodes):
        """(số ô trùng, tỉ lệ cùng mã map)."""
        co=[o[k][0]==t["ma"] for t in nodes if (k:=tuple(t["xy"])) in o]
        return len(co),sum(co)/len(co) if co else 0

    def hop(self,hs,nodes):
        n,p=self.giong(hs[1],nodes)
        return n>=self.IT and p>=self.GIONG

    def cap(self,nodes,canh=()):
        """Ghi nhớ các map và đường nối đang thấy, mỗi hai giây một lần."""
        gio=time.monotonic()
        if gio<self.luc or len(nodes)<self.IT: return
        self.luc=gio+2
        if not (self.nay and (not self.nay[1] or self.hop(self.nay,nodes))):
            self.nay=next((h for h in self.ds if self.hop(h,nodes)),None)
            if not self.nay:
                self.nay=[time.time(),{},set()]
                self.ds.append(self.nay)
            self.nho_khop=None,{}
            self.lan+=1
        o,cu=self.nay[1],self.doi
        self.doi=False
        for t in nodes:
            k,v=tuple(t["xy"]),(t["ma"],t["bi"],t["tt"],tuple(t["nd"]))
            if o.get(k)!=v:
                o[k]=v
                self.doi=True
        moi={(*min(p,q),*max(p,q)) for p,q in ((tuple(c[-4:-2]),tuple(c[-2:])) for c in canh) if p!=q}-self.nay[2]
        if moi:
            self.nay[2].update(moi)
            self.doi=True
        self.lan+=self.doi
        self.doi=self.doi or cu
        if self.doi and gio>=self.luu_luc: self.luu()

    def luu(self):
        if not self.doi: return
        self.luu_luc=time.monotonic()+60
        self.nay[0]=time.time()
        self.ds=sorted(self.ds,key=lambda h:-h[0])[:self.HS]
        hs=[]
        for luc,o,canh in self.ds:
            loai={}
            ds=[[*k,loai.setdefault(v,len(loai))] for k,v in list(o.items())]
            hs.append([round(luc),list(loai),ds,sorted(canh)])
        tam=self.tep.with_suffix(".tam")
        self.tep.parent.mkdir(exist_ok=True)
        tam.write_text(json.dumps({"hs":hs},ensure_ascii=False,separators=(",",":")),encoding="utf8")
        tam.replace(self.tep)
        self.doi=False

    def tim(self,a,d,ky,hop,n=200):
        """Map chưa xong đã thấy trước đây mà lúc này game chưa nạp, gần giữa màn hình nhất trước. `hop` cho biết map có khớp ô tìm không."""
        if not self.nay or not a["nodes"]: return []
        if self.nho_khop[0]!=ky: self.nho_khop=ky,{}
        nho=self.nho_khop[1]
        ra=[]
        khoi=None
        for k,v in self.nay[1].items():
            if v[2]=="Xong": continue
            t=nho.get(v)
            if t is None:
                t=thong_tin(d,v[0],v[1],0,True,[],[])
                t.update(nd=list(v[3]),tt=v[2],stat=[],rieng=False)
                if not hop(t): t=False
                nho[v]=t
            if not t: continue
            if khoi is None: khoi={(t["xy"][0]>>4,t["xy"][1]>>4) for t in a["nodes"]}      # khối game đã nạp thì tin game
            if (k[0]>>4,k[1]>>4) not in khoi: ra.append((k,t))
        if not ra: return []
        q=khop_toa_do(a["nodes"])
        w,h=a["wh"]
        if q:
            a1,b1,c1,d1,e1,f1=q
            ra=[dict(t,xy=k,x=a1*k[0]+b1*k[1]+c1,y=d1*k[0]+e1*k[1]+f1,w=0,h=0,nho=True,huong=True) for k,t in ra]
            ra.sort(key=lambda t:((t["x"]-w/2)**2+(t["y"]-h/2)**2,t["xy"]))
        else:
            ra=[dict(t,xy=k,x=-1,y=-1,w=0,h=0,nho=True,huong=False) for k,t in sorted(ra,key=lambda x:x[0])]
        return ra[:n]
