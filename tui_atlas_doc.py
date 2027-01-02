"""Đọc Atlas. Khi đổi bản, đối chiếu chuỗi state với ChiSo.lay, kiểm tra
cờ con theo từng tầng và so tọa độ, tên, cạnh với bản xuất khi kéo map."""
import json, math, struct, time
from pathlib import Path
from tui_atlas_tinh import ti_le, thong_tin
from tui_atlas_luat import hideout_bug

# State: đối chiếu với ChiSo và Radar. Các trường UI kiểm bằng bảng đang mở.
STATE,GAME,UI = 16,144,776
SELF,CON,CHA,VT,LE,HS,CO,KIEU,KT = 8,16,184,256,264,280,360,370,624
HIEN,BU = 2048,1024
CHUOT = (5646069,5252849,5252851)
TAY = (5252849,5514995,5252849)+CHUOT
NODE,SUONG,CT,TUI = 5514995,4466419,5517042,33
# Đã kiểm tra trực tiếp: CANH 1608 (1249 cạnh), MOD 912, ND 936,
# XY, MAP, TT, BIOME và chuỗi CHUOT. TAY, CT, ICON và cổng đóng chưa xác minh.
# Sau cập nhật đối chiếu hai đầu cạnh với XY và kích thước vector 20/8/1 byte.
CANH,DATA,MAP,BIOME,TT,CONG,XY,MOD,ND,ICON = 1608,32,688,758,759,771,840,912,936,392
KHOI=1040
# Từ đây xuống chưa xác minh trong game. Bảng của GameHelper lệch 80 byte so với CANH, node lệch 8 byte so với MOD,
# nên thử từng độ lệch và chỉ nhận khi ô đọc được trùng với ô của các map đang có.
LECH_BANG,BANG_UV,CHE,LINE,CHO,DA = (80,0,8,16,24,32,40,48,56,64,72,88,96),1504,1671,1680,1688,1712
STAT_GOC,STAT = tuple(a+b for b in (80,0) for a in (784,776,800)),(432,15528,1048)
LECH_NODE,DAT,RIENG,QUAN,CHU_HO,THUONG = (8,0),784,124,871,984,1016
TAU,TAU_XY,CHON,CHON_CO,CHU = 776,800,(22,2,0),5252833,1168
NGUOI = 5252851
CHU_RT = 1056                                            # chữ thưởng Ritual trên node, chưa xác minh
MAX=0x7fffffffffff


def lay(b,i,fmt="Q"):
    return struct.unpack_from("<"+fmt,b,i)[0]


class Doc:
    def __init__(self,c):
        self.c=c
        self.d=json.loads(Path(__file__).with_name("tui_atlas.json").read_text(encoding="utf8"))
        self.loi=""
        self.giu={}
        self.duong=None
        self.moc=None
        self.lan=0
        self.bang_cu=None
        self.lech=None
        self.rieng={}
        self.o_node={}
        self.l_quan=0

    def doc(self,p,n):
        if 65536<=p<=MAX-n and 0<n<=4000000:
            try:
                return self.c.doc(p,n)
            except OSError:
                pass
        self.loi="Địa chỉ hoặc độ dài không hợp lệ"
        return b""

    def so(self,p):
        return int.from_bytes(self.doc(p,8),"little")

    def vec(self,b,i,k,gioi):
        if len(b)<i+24:
            return b""
        a,z,h=struct.unpack_from("<QQQ",b,i)
        if a==z:
            return b""
        if not 65536<=a<z<=h<=MAX or (z-a)%k or z-a>gioi*k:
            self.loi="Vector sai giới hạn"
            return b""
        return self.doc(a,z-a)

    def con(self,p,n=30000):
        return [x for x, in struct.iter_unpack("<Q",self.vec(self.doc(p+CON,24),0,8,n)) if 65536<=x<=MAX-KHOI]

    def co(self,p):
        return self.so(p+CO)&0xffffffff

    def tim(self,p,ds):
        if not ds:
            return p if any(self.co(q)&~HIEN in (NODE,SUONG) for q in self.con(p)) else 0
        ung=[]
        for q in self.con(p,2048):
            f=self.co(q)
            if f&~HIEN==ds[0] and (f&HIEN or len(ds)>2):
                ung.append((not bool(f&HIEN),q))
        for _,q in sorted(ung):
            a=self.tim(q,ds[1:])
            if a:
                return a
        return 0

    def goc_ui(self):
        """(InGameState, Game UI), hoặc None khi đang đổi khu."""
        g=self.so(self.c.goc)
        game=self.so(g+GAME)
        b=self.doc(g+STATE,16)
        if not b:
            return
        a,z=struct.unpack("<QQ",b)
        if not 65536<=a<z<=MAX or not 16<=z-a<=512 or not game or self.so(z-16)!=game:
            self.loi="Đang đổi khu"
            return
        ui=self.so(game+UI)
        if not ui or self.so(ui+SELF)!=ui:
            self.loi="Chưa có Game UI"
            return
        return game,ui

    def bang(self):
        co=self.goc_ui()
        if not co:
            return 0
        ui=co[1]
        for path in (CHUOT,TAY):
            p=0
            if self.duong and self.duong[:2]==(ui,path):
                q=self.duong[2]
                if self.co(q)==path[-1]|HIEN and self.co(self.so(q+CHA))==path[-2]|HIEN and self.so(q+SELF)==q:
                    p=q
            if not p:
                p=self.tim(ui,path)
                if p:
                    self.duong=(ui,path,p)
            if p:
                ds=self.con(ui)
                if path==CHUOT and len(ds)>TUI and self.co(ds[TUI])&HIEN:
                    self.loi="Đang mở túi"
                    return 0
                return p
        self.loi="Chưa thấy bảng Atlas"
        return 0

    def vt(self,p,b=None,cap=0):
        if not p:
            return 0,0,0,0
        if cap>=64:
            raise ValueError("Chuỗi cha quá dài")
        if p in self.nho:
            return self.nho[p]
        b=b or self.doc(p,KT+8)
        if len(b)<KT+8:
            raise ValueError("Thiếu tọa độ")
        x,y=struct.unpack_from("<ff",b,VT)
        if lay(b,CO,"I")&BU:
            u,v=struct.unpack_from("<ff",b,LE)
            x,y=x+u,y+v
        sx,sy=ti_le(*self.wh,b[KIEU],lay(b,HS,"f"))
        w,h=struct.unpack_from("<ff",b,KT)
        u,v,_,_=self.vt(lay(b,CHA),cap=cap+1)
        r=(x*sx+u,y*sy+v,w*sx,h*sy)
        if not all(abs(i)<1e7 for i in r):
            raise ValueError("Tọa độ lỗi")
        self.nho[p]=r
        return r

    def node(self,p,b):
        data=self.so(lay(b,CON)+DATA)
        raw=b if data==p+96 else self.doc(data,CONG+1)
        off=96 if data==p+96 else 0
        if not raw:
            return
        ptr=self.so(self.so(lay(raw,off+MAP)))
        s=self.doc(ptr,192)
        ma=s.decode("utf-16le","ignore").split(chr(0))[0]
        if not ma or not ma.isprintable():
            return
        stat=[(k&65535,v) for k,v in struct.iter_unpack("<Ii",self.vec(b,MOD,8,16))]
        nd=[v+100 for v in self.vec(b,ND,1,16)]
        ch=self.con(p,256)
        ch=self.con(ch[0],256) if ch else []
        if ch:
            nd.extend(self.so(i+ICON)&0xffffffff for i in self.con(ch[0],128))
        t=thong_tin(self.d,ma,raw[off+BIOME],raw[off+TT],raw[off+CONG],[k for k,_ in stat],nd)
        t["co_gm"]=(raw[off+TT],raw[off+CONG],*nd)
        t["stat"]=stat
        dat=lay(b,DAT)
        if dat not in self.rieng:
            r=self.doc(dat+RIENG,4) if dat else b""
            self.rieng[dat]=not r or r!=bytes(4)
        t["rieng"]=self.rieng[dat]
        if ma.startswith("Conquerors") and "Recruit" in ma:
            t["_quan"]=[b[QUAN+i] for i in LECH_NODE]
        if ma=="PlayerAtlasHideout" and t["tt"]!="Xong":
            t["thuong"]=next((s for i in LECH_NODE if (s:=self.thuong(lay(b,THUONG+i)))),"?")
            t["chu"]=next((s for i in LECH_NODE if (s:=self.chuoi(b[CHU_HO+i:CHU_HO+i+32]))),"")
        return t

    def rong(self,p,n):
        """Chữ UTF-16 tại p, chỉ nhận khi in ra được."""
        s=self.doc(p,n*2).decode("utf-16le","ignore").split(chr(0))[0] if p else ""
        return s if s.isprintable() else ""

    def chuoi(self,b):
        """std::wstring: ngắn thì nằm ngay trong 16 byte đầu."""
        if len(b)<32:
            return ""
        p,_,n,cho=struct.unpack("<4Q",b)
        if not 0<n<=2048 or cho<n or cho>1<<20:
            return ""
        if cho>=8:
            return self.rong(p,min(n,256))[:n]
        s=b[:n*2].decode("utf-16le","ignore")
        return s if s.isprintable() else ""

    def thuong(self,p):
        return self.rong(self.so(p+30),96) if 65536<=p<=MAX-64 else ""

    def o_vec(self,p,co,n=64):
        """Vector ô (x, y). None khi không phải ô của Atlas."""
        b=self.doc(p,24)
        if b==bytes(24):
            return []
        v=self.vec(b,0,8,n) if b else b""
        ds=list(struct.iter_unpack("<ii",v))
        return ds if all(o in co for o in ds) and (ds or b and b[:8]==b[8:16]) else None

    def bang_uv(self,p,co):
        """Bảng ứng viên: mỗi ô có tối đa 5 ô kế tiếp, mỗi dòng 68 byte."""
        b=self.vec(self.doc(p,24),0,68,65536)
        ra={}
        for i in range(0,len(b),68):
            x=struct.unpack_from("<17i",b,i)
            ra[x[:2]]=[x[j:j+2] for j in range(2,17,3) if x[j:j+2]!=(0,0)]
        return ra if ra and sum(o in co for o in ra)>=.8*len(ra) else {}

    def stat_rt(self,p):
        for g in STAT_GOC:
            q=self.so(p+g)
            for k in STAT[:2]:
                q=self.so(q+k) if q else 0
            b=self.vec(self.doc(q+STAT[2],24),0,40,8192) if q else b""
            ds=[struct.unpack_from("<i4xi",b,i) for i in range(0,len(b),40)]
            if ds and all(0<k<65536 for k,_ in ds):
                return {k:v for k,v in ds if v}
        return {}

    def con_chon(self,ui):
        """Số map còn phải chọn, đọc từ dòng chữ của game."""
        p=ui
        for i in CHON:
            ds=self.con(p,2048)
            if i>=len(ds):
                return 0
            p=ds[i]
        if self.co(p)!=CHON_CO|HIEN:
            return 0
        so="".join(c if c.isdigit() else " " for c in self.chuoi(self.doc(p+CHU,32))).split()
        return int(so[0]) if so and len(so[0])<3 and 0<int(so[0])<=30 else 0

    def ritual(self,p,ui,nodes):
        """Trạng thái đường Ritual. Không thấy bảng ứng viên hợp lệ thì coi như không có."""
        co={tuple(t["xy"]) for t in nodes}
        for g in ((self.lech,) if self.lech is not None else ())+LECH_BANG:
            uv=self.bang_uv(p+BANG_UV+g,co)
            if uv:
                break
        else:
            return
        self.lech=g
        che=self.doc(p+CHE+g,1)
        da,cho=self.o_vec(p+DA+g,co),self.o_vec(p+CHO+g,co)
        if che not in (b"\0",b"\1") or da is None or cho is None:
            return
        if che==b"\0" and not da:
            return dict(che=False,da=[],cho=[],line=0,bang={},stat={},con=0,lech=g)
        return dict(che=True,da=da,cho=cho,line=int.from_bytes(self.doc(p+LINE+g,4),"little"),bang=uv,stat=self.stat_rt(p),con=self.con_chon(ui),lech=g,chu=self.chu_rt(da+cho))

    def chu_rt(self,ds):
        """Chữ thưởng game ghi trên các map của đường Ritual."""
        ra={}
        for o in ds:
            for i in LECH_NODE:
                q=self.so(self.o_node[o]+CHU_RT+i) if o in self.o_node else 0
                s=" ".join(self.chuoi(self.doc(q+CHU,32)).split()) if q else ""
                if s:
                    ra[o]=s[:200]
                    break
        return ra

    def dich(self):
        if not self.moc or not self.bang_cu or not self.co(self.bang_cu)&HIEN:
            return
        p,x,y,w=self.moc
        self.nho={}
        u,v,z,_=self.vt(p)
        if abs(w-z)<.01:
            return round(u-x),round(v-y)

    def doc_bang(self,wh):
        self.loi=""
        self.wh,self.nho=wh,{}
        p=self.bang()
        if not p:
            return
        ds=self.con(p)
        ui=self.duong[0]
        che,tau,nguoi=[],[],[]
        ong=self.so(self.so(p+CHA)+CHA)
        for q in self.con(ong,256):
            f=self.co(q)
            if not f&HIEN: continue
            ch=self.con(q,256)
            if len(ch)==3 and f&~HIEN==CT:
                self.loi="Đang mở chi tiết map"
                return
            if len(ch) in (2,3) and len(self.con(ch[1],2048))>=16:
                try: che.append(self.vt(q))
                except ValueError: pass
        canh=list(struct.iter_unpack("<iiiii",self.vec(self.doc(p+CANH,24),0,20,150000)))
        ra=[]
        self.o_node={}
        moi={}
        dem=0
        buoc=max(32,len(ds)//64)
        if self.bang_cu!=p:
            self.giu={}
        self.bang_cu=p
        for i,q in enumerate(ds):
            b=self.doc(q,KHOI)
            if not b:
                continue
            f=lay(b,CO,"I")
            if f&~HIEN not in (NODE,SUONG):
                try:
                    if f==NGUOI|HIEN:
                        x,y,w,h=self.vt(q,b)
                        nguoi.append((x+w/2,y+h/2))
                    elif lay(b,TAU,"i")==2 and lay(b,DAT):
                        x,y=struct.unpack_from("<ii",b,TAU_XY)
                        if max(abs(x),abs(y))<=524288:
                            tau.append((x,y,bool(f&HIEN),*self.vt(q,b)))
                except ValueError:
                    pass
                continue
            try: x,y,w,h=self.vt(q,b)
            except ValueError: continue
            key=(q,b[XY:XY+8],b[CO:CO+4],b[784:792],b[854:856],b[867],b[MOD:ND+24],b[CHU_HO:KHOI])
            if not ra:
                self.moc=(q,x,y,w)
            t=self.giu.get(key)
            if not t or (0<x<wh[0] and 0<y<wh[1]) or (i-self.lan)%len(ds)<buoc:
                t=self.node(q,b)
                dem+=1
            moi[key]=t
            if t:
                self.o_node[struct.unpack_from("<ii",b,XY)]=q
                ra.append(dict(t,i=i,xy=struct.unpack_from("<ii",b,XY),x=x+w/2,y=y+h/2,w=w,h=h))
        self.lan=(self.lan+buoc)%max(1,len(ds))
        self.giu=moi
        if not ra: self.duong=None
        qs=[t for t in ra if "_quan" in t]
        if qs:                                           # byte sai thường toàn số 0, hoặc ngoài bảng tuyển quân
            dong={x["row"] for x in self.d["conquerors"]["recruits"]}
            self.l_quan=max(range(2),key=lambda i:(all(t["_quan"][i] in dong for t in qs),len({t["_quan"][i] for t in qs}),i==self.l_quan))
            for t in qs:
                t["quan"]=t.pop("_quan")[self.l_quan]
        t=min(((min((x-n["x"])**2+(y-n["y"])**2 for n in ra),x,y) for x,y in nguoi),default=None) if ra else None
        a=dict(che=che,doc_lai=dem,nodes=ra,canh=canh,wh=wh,khung=self.vt(p),tong=len(ds),tau=tau,nguoi=t and t[1:],zoom=lay(self.doc(p+HS,4).ljust(4,b"\0"),0,"f"))
        loi=self.loi
        a["ritual"]=self.ritual(p,ui,ra) if ra else None
        a["bug_ho"]=hideout_bug(a)
        self.loi=loi
        return a



