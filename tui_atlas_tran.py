"""Conquerors: mô phỏng trận, xếp trận, chọn đội và phần đọc hai cửa sổ trong game.
Phần tính không chạm vào game. Mọi mốc bộ nhớ lấy từ GameHelper, CHƯA thử với game."""
import math,struct,threading,time

TAG=("Ranged","Melee","Beast","Undead","Human","Lightweight","Gargantuan")
HE=("Fire","Cold","Lightning")
MAU=("#e69f00","#56b4e9","#009e73","#f0e442","#0072b2","#d55e00","#cc79a7","#ffffff")
LAY,BO="#4dd959","#e64d4d"
CHU,MO,VANG="#e8eef2","#8c9aa5","#d9b859"
CO_DOI=8

KHU,THE_GIOI,MAY_CHU,DIA_HINH=656,808,1480,2368       # InGameState +656, +808; AreaInstance +1480, +2368
KHU_CT,KHU_DONG,MAY_ANH=152,168,1120                  # WorldData
TRAN=10432                                            # ServerData
THE,THE_SO=728,744                                    # con [0] của thẻ quân
HIEN=2048


class Linh:
    def __init__(self,d):
        self.row,self.id,self.ten,self.cap=d["row"],d["id"],d["name"],d.get("veterancy",0)
        self.power,self.life,self.damage,self.cho=d["power"],d["life"],d["damage"],d["location"]
        self.tag=set(d["tags"])&set(TAG)
        self.manh=set(d["effectiveVs"])&set(TAG)
        self.khang,self.p=set(d["resists"]),frozenset(d["props"])
        self.he=frozenset(e for e in HE if "Damage"+e in self.p)
        self.xa="Ranged" in self.tag and "ThrownWeapon" not in self.p
        self.nhip=d["attackMs"]/1000 if d["attackMs"]>0 else 1.5

    def goi(self):
        return (self.ten or self.id)+{1:" [V]",2:" [E]"}.get(self.cap,"")


def tai_linh(d):
    ds=[Linh(x) for x in d["conquerors"]["troops"]]
    return {t.row:t for t in ds},{t.id:t for t in ds}


# ---- Trận. Một đội là (Linh, số quân, hàng, cột); hàng 0 ở sau, hàng 1 ở trước.
class Doi:
    def __init__(self,t,n,r,c):
        self.t,self.n,self.r,self.c=t,n,r,c
        self.ham=self.pha=self.hut=self.da_song=False


def dung_doi(ds,cot):
    ra={}
    for t,n,r,c in ds:
        if n>0 and r in (0,1) and 0<=c<cot and (r,c) not in ra:
            ra[r,c]=Doi(t,n,r,c)
    return ra


def dong_minh(ban):
    vp=sum("Vampiric" in u.t.p for u in ban.values())
    for (r,c),u in ban.items():
        t,p=u.t,u.t.p
        doc=ban.get((1-r,c))
        doc=doc and doc.t
        ke=[x for x in (doc,*(ban[r,i].t for i in (c-1,c+1) if (r,i) in ban)) if x]
        sau=doc if r==1 else None
        co=lambda k:any(k in x.p for x in ke)
        m=1.0
        if "Vampiric" in p: m*=1+.2*(vp-1)
        if "Unleashed" in p and not ke: m*=2
        u.he=set(t.he)
        if not t.xa:
            if co("EmpowersMeleeWithFire"): u.he.add("Fire")
            if co("EmpowersWithLightning"): u.he.add("Lightning")
        u.ao="Intangible" in p or bool(sau and "AlliesIntangible" in sau.p)
        u.hoi,u.song_lai=co("Healing"),co("Rebirth")
        u.D=(t.damage*m+(doc.damage if doc and "Motivating" in doc.p else 0))*(2 if sau and "BuffsAllies" in sau.p else 1)*(1.5 if doc and "MotivatingPercent" in doc.p else 1)
        u.L=t.life*m*(1.5 if co("BuffAlliedLife") else 1)


def khang(t,e):
    return 2.0 if e+"Vulnerable" in t.khang else .5 if e+"Resistant" in t.khang else 1.0


def he_so(a,d):
    m,p,dp=2.0**len(a.t.manh&d.t.tag),a.t.p,d.t.p
    if "UnholyMagic" in p:
        if "ImmunityUndeadMagic" in dp: return 0.0
    elif a.he:
        m*=sum(khang(d.t,e) for e in a.he)/len(a.he)
    else:
        m*=khang(d.t,"Physical")
        if "Sturdy" in dp: m*=.5
        if d.ao: m*=.1
    if a.t.xa and "BlocksRanged" in dp and not d.pha: m*=.25
    return m*2 if "HitsTwice" in p else m


def muc_tieu(a,dich,cot):
    dau=0 if a.t.xa and "TargetsBackLine" in a.t.p else 1
    for i in range(cot):
        for c in ((a.c,) if i==0 else (a.c-i,a.c+i)):
            for r in (dau,1-dau):
                u=dich.get((r,c))
                if u and u.hp>0: return u


def mo_phong(ta,dich,cot):
    A,B=dung_doi(ta,cot),dung_doi(dich,cot)
    dong_minh(A)
    dong_minh(B)
    for x,y in ((A,B),(B,A)):
        for a in x.values():
            p=a.t.p
            for d in y.values():
                cung=a.c==d.c
                if cung and "SiphoningShot" in p: d.hut=True
                if cung and "PreventsHealing" in p: d.ham=True
                if "ArmourBreaking" in p and (cung or d.r==1 and abs(a.c-d.c)==1): d.pha=True
    la,lb=list(A.values()),list(B.values())
    tat=la+lb
    for u in tat:
        u.L=max(u.L*(.5 if u.hut else 1),1e-6)
        u.hp=u.day=u.n*u.L
    so=lambda u:math.ceil(u.hp/u.L-1e-9) if u.hp>0 else 0
    song=lambda ds:any(u.hp>0 for u in ds)
    pa,pb=(sum(u.n*u.t.power for u in ds) for ds in (la,lb))
    danh=None
    for _ in range(360):
        if danh is None:                                # chỉ khi có đội vừa gục mới phải chọn lại mục tiêu
            if not song(la) or not song(lb): break
            for u in tat: u.cham=1.0
            for ds,kia in ((la,B),(lb,A)):
                for u in ds:
                    if u.hp<=0: continue
                    for k,r in (("DazesFrontline",1),("DazeRanged",0)):
                        v=kia.get((r,u.c))
                        if k in u.t.p and v and "Unstoppable" not in v.t.p: v.cham=.5
            danh=[]
            for ds,nha,kia in ((la,A,B),(lb,B,A)):
                for u in ds:
                    truoc=nha.get((1,u.c))
                    if u.hp<=0 or not (u.t.xa or u.r==1 or not truoc or truoc.hp<=0): continue
                    v=muc_tieu(u,kia,cot)
                    if v: danh.append((u,v,he_so(u,v)))
        for u in tat: u.chiu=u.gay=0.0
        for u,v,m in danh:
            x=so(u)*u.D*m*.25/u.t.nhip*u.cham
            v.chiu+=x
            u.gay+=x
        for u in tat:
            if u.hp<=0: continue
            u.hp-=u.chiu
            if u.hp<=0:
                if not u.song_lai or u.da_song:
                    u.hp,danh=0.0,None
                    continue
                u.da_song,u.hp=True,.5*u.day
            if not u.ham:
                u.hp=min(u.day,u.hp+((.15*u.gay if "Lifesteal" in u.t.p else 0)+(.02*u.day*.25 if u.hoi else 0)))
    ca,cb=(sum(so(u)*u.t.power for u in ds) for ds in (la,lb))
    thang=song(la) and not song(lb)
    con=cb/pb if pb else 0.0
    return dict(diem=thang+(1-con)-.5*((pa-ca)/pb if pb else 0.0),con=ca/pa if pa else 0.0,dich=con,thang=thang)


def thu_tu(ds):
    return sorted(range(len(ds)),key=lambda i:-ds[i][1]*ds[i][0].power)


def ra_doi(ds,o,cot):
    return [(ds[k][0],ds[k][1],i//cot,i%cot) for i,k in enumerate(o) if k>=0]


def het(han,huy):
    return han and time.perf_counter()>=han or huy and huy()


def xep_tran(ds,dich,cot,chan=-1,han=0,huy=None):
    """ds: [(Linh, số quân)]. Trả (kết quả, các đội đã đặt, đã tính hết chưa)."""
    n=2*cot
    o=[-1]*n
    if 0<=chan<n: o[chan]=-2
    for k in thu_tu(ds):
        cho=ds[k][0].cho
        r,ria=int(cho in (0,2)),cho in (0,1)
        for v in range(3):
            f=next((i for i in range(n) if o[i]==-1 and (v>=2 or i//cot==r) and (v>=1 or (i%cot in (0,cot-1))==ria)),None)
            if f is not None:
                o[f]=k
                break
    nho={}
    def cham(c):
        c=tuple(c)
        if c not in nho: nho[c]=mo_phong(ra_doi(ds,c,cot),dich,cot)["diem"]
        return nho[c]
    def doi():
        ngoai=[k for k in range(len(ds)) if k not in o]
        for i in range(n):
            if o[i]==-2: continue
            for j in range(i+1,n):
                if o[j]!=-2 and o[i]!=o[j]:
                    c=o[:]
                    c[i],c[j]=c[j],c[i]
                    yield c
            for k in ngoai+([-1] if o[i]>=0 else []):
                c=o[:]
                c[i]=k
                yield c
    tot,xong=cham(o),True
    tiep=True
    while tiep and xong:
        tiep=False
        for c in doi():
            if het(han,huy):
                xong=False
                break
            v=cham(c)
            if v>tot+1e-9:
                tot,o,tiep=v,c,True
                break
    ra=ra_doi(ds,o,cot)
    return mo_phong(ra,dich,cot),ra,xong


# ---- Chọn đội. Giá trị một đội chỉ phụ thuộc các ô sát nó nên nhớ lại được.
def hop_cho(t,r,c,cot):
    f=1.0
    if r!=int(t.cho in (0,2)): f*=(.7 if t.xa else 1.0) if r==1 else (1.0 if t.xa else .5)
    return f*.95 if (c in (0,cot-1))!=(t.cho in (0,1)) else f


class GiaTri:
    def __init__(self,cot=4):
        self.cot,self.nho=cot,{}

    def mot(self,t,i,doc,trai,phai,vp):
        r,c=divmod(i,self.cot)
        ban={(r,c):Doi(t,1,r,c)}
        for x,o in ((doc,(1-r,c)),(trai,(r,c-1)),(phai,(r,c+1))):
            if x: ban[o]=Doi(x,1,*o)
        dong_minh(ban)
        u=ban[r,c]
        D,L=u.D,u.L
        if "Vampiric" in t.p:                           # số Vampiric tính cả đội, không chỉ các ô sát
            gan=sum("Vampiric" in x.t.p for x in ban.values())-1
            m,M=1+.2*gan,1+.2*(vp-1)
            them=doc.damage if doc and "Motivating" in doc.p else 0
            nhan=u.D/(t.damage*m*(2 if "Unleashed" in t.p and len(ban)==1 else 1)+them) if t.damage else 0
            un=2 if "Unleashed" in t.p and len(ban)==1 else 1
            D,L=(t.damage*M*un+them)*nhan,u.L/m*M
        q=math.sqrt(max(D/t.damage if t.damage>0 else 1,1e-6)*max(L/t.life if t.life>0 else 1,1e-6))
        if u.ao and "Intangible" not in t.p: q*=1.3
        if u.hoi: q*=1.1
        if u.song_lai and "Rebirth" not in t.p: q*=1.15
        if u.he!=t.he: q*=1.1
        return q,hop_cho(t,r,c,self.cot)

    def ca(self,ds,o):
        cot,nho,tong=self.cot,self.nho,0.0
        t=[ds[k][0] if k>=0 else None for k in o]
        vp=sum(1 for x in t if x and "Vampiric" in x.p)
        for i,x in enumerate(t):
            if not x: continue
            c=i%cot
            a,b,d=t[i+cot if i<cot else i-cot],t[i-1] if c else None,t[i+1] if c<cot-1 else None
            k=(x.row,i,a.row if a else -1,b.row if b else -1,d.row if d else -1,vp)
            v=nho.get(k)
            if v is None: v=nho[k]=self.mot(x,i,a,b,d,vp)
            tong+=ds[o[i]][1]*x.power*v[0]*v[1]
        return tong

    def xep(self,ds):
        """Chỗ đứng tốt nhất của một đội quân: (giá trị, các đội đã đặt)."""
        n=2*self.cot
        o,ds=[-1]*n,ds[:n]
        for k in thu_tu(ds):
            i=max((i for i in range(n) if o[i]==-1),key=lambda i:(hop_cho(ds[k][0],i//self.cot,i%self.cot,self.cot),-i))
            o[i]=k
        tot=self.ca(ds,o)
        for _ in range(6):
            doi=False
            for i in range(n):
                for j in range(i+1,n):
                    if o[i]==o[j]==-1: continue
                    o[i],o[j]=o[j],o[i]
                    v=self.ca(ds,o)
                    if v>tot+1e-9: tot,doi=v,True
                    else: o[i],o[j]=o[j],o[i]
            if not doi: break
        return tot,ra_doi(ds,o,self.cot)


def chon_doi(kho,quan,tuyen=(),co=CO_DOI,han=0,huy=None,bao=None):
    """kho: [(Linh, số quân)], `quan` đội đầu là đang dùng. bao(kq) nhận kết quả sớm, trước khi tính các trạm tuyển."""
    g=GiaTri()
    cua=lambda m,p:g.xep([p[i] for i in m])
    nay=list(range(min(quan,len(kho))))
    suc=lambda m:sum(kho[i][1]*kho[i][0].power for i in m)
    kq=dict(nay=cua(nay,kho)[0] if nay else 0.0,suc_nay=suc(nay),xong=True,tuyen={})
    doi=thu_tu(kho)[:co]
    tot,bo_tri=cua(doi,kho)
    for _ in range(8):
        hay=(tot,)
        for s in range(len(doi)):
            for k in range(len(kho)):
                if k in doi: continue
                if het(han,huy):
                    kq["xong"]=False
                    break
                m=doi[:]
                m[s]=k
                v,l=cua(m,kho)
                if v>hay[0]+1e-9: hay=v,m,l
            if not kq["xong"]: break
        if len(hay)>1: tot,doi,bo_tri=hay
        if len(hay)==1 or not kq["xong"]: break
    kq.update(gia=tot,doi=doi,bo_tri=bo_tri,suc=suc(doi))
    if bao: bao(kq)
    ra={}
    for t,n in tuyen:
        if not t or n<=0 or (t.row,n) in ra: continue
        if het(han,huy):
            kq["xong"]=False
            break
        p,x=kho+[(t,n)],len(kho)
        hay,bo=-math.inf,-1
        if len(doi)<co: hay=cua(doi+[x],p)[0]
        for s in range(len(doi)):
            m=doi[:]
            m[s]=x
            v=cua(m,p)[0]
            if v>hay: hay,bo=v,doi[s]
        ra[t.row,n]=hay-tot,bo
    return {**kq,"tuyen":ra}


# ---- Đọc game
class DocTran:
    def __init__(self,bo):
        self.bo=bo
        self.row,self.ma=tai_linh(bo.d)
        self.khung,self.quan,self.tim=-1,-1,0
        self.cao={}
        self.la=set()
        self.loi=""

    def con(self,p):
        """Danh sách con giữ nguyên thứ tự, kể cả con trỏ rỗng."""
        b=self.bo.vec(self.bo.doc(p+16,24),0,8,2048) if p else b""
        return [x for x, in struct.iter_unpack("<Q",b)]

    def di(self,p,*duong):
        for i in duong:
            ds=self.con(p) if p else []
            p=ds[i] if i<len(ds) else 0
        return p

    def hien(self,p):
        return bool(p and self.bo.co(p)&HIEN)

    def chu(self,p,n=128):
        for k in (n*2,64,16):                           # chuỗi có thể nằm sát cuối vùng nhớ
            b=self.bo.doc(p,k) if p else b""
            if b:
                s=b.decode("utf-16le","ignore").split(chr(0))[0]
                return s if s.isprintable() else ""
        return ""

    def o(self,p):
        try:
            x,y,w,h=self.bo.vt(p) if p else (0,)*4
        except (ValueError,struct.error):
            return None
        return [x,y,w,h] if w>4 and h>4 else None

    def la_ma(self,ma):
        """Tên quân lạ: dữ liệu quân đã cũ so với game."""
        if ma and len(self.la)<20: self.la.add(ma)

    def the(self,p,toi_da=100000):
        """Thẻ quân: None là ô trống, chuỗi là lỗi, không thì (Linh, số quân)."""
        q=self.di(p,0)
        b=self.bo.doc(q+THE,20) if q else b""
        if not b: return
        d,n=struct.unpack_from("<Q8xi",b)
        if not d: return
        if not 1<=n<=toi_da: return "số quân lạ"
        ma=self.chu(self.bo.so(d))
        if ma not in self.ma:
            self.la_ma(ma)
            return "chưa biết quân "+(ma or "?")
        return self.ma[ma],n

    def dang_khung(self,p):
        """Cửa sổ xếp trận: 9 con, thẻ quân ở 5, 0, 1."""
        if not p or len(ds:=self.con(p))!=9: return False
        the=self.con(self.di(ds[5],0,1))
        if 1<=len(the)<=8:
            for q in the:
                t=self.the(q)
                if t: return not isinstance(t,str)
        return False

    def tim_khung(self,ds):
        if 0<=self.khung<len(ds) and self.dang_khung(ds[self.khung]): return ds[self.khung]
        self.khung=next((i for i,p in enumerate(ds) if self.dang_khung(p)),-1)
        return ds[self.khung] if self.khung>=0 else 0

    def quan_tran(self,b,moc,cot):
        ra=[]
        if b[moc:moc+16]==bytes(16): return ra
        v=self.bo.vec(b,moc,40,8)
        if not v and b[moc:moc+8]!=b[moc+8:moc+16]: return
        for r,c,p,n in struct.iter_unpack("<BB6xQi20x",v):
            if r>1 or c>=cot or not 1<=n<=100000 or not p: return
            d=self.bo.doc(p,96)
            if not d: return
            so,=struct.unpack_from("<H",d)
            ma=self.chu(struct.unpack_from("<Q",d,88)[0])
            t=self.row.get(so)
            if not t or t.id!=ma: t=self.ma.get(ma)
            if t: ra.append([t.row,n,r,c])
            else: self.la_ma(ma)
        return ra

    def do_cao(self,khu,x,y):
        """Độ cao mặt đất. Ô không phẳng thì lấy trung bình của ô vì Flip không đọc bảng xoay ô."""
        b=self.bo.doc(khu+DIA_HINH,310)
        if not b: return 0.0
        w,h=struct.unpack_from("<qq",b,24)
        dau,cuoi=struct.unpack_from("<QQ",b,40)
        cx,cy=int(x)//23,int(y)//23
        if not (0<w<=4096 and 0<h<=4096 and cuoi-dau==w*h*56 and 0<=cx<w and 0<=cy<h): return 0.0
        k=dau,cx,cy
        if k not in self.cao:
            if len(self.cao)>500: self.cao.clear()
            o=self.bo.doc(dau+(cy*w+cx)*56,56)
            if not o: return 0.0
            s=self.bo.vec(self.bo.doc(struct.unpack_from("<Q",o)[0],24),0,1,4096)
            v=struct.unpack("<%db"%len(s),s)
            n={69:1,137:2,281:4}.get(len(s))
            if n:                                       # bảng giá trị rồi tới chỉ số nén n bit
                m=1<<n
                v=[v[q>>i&m-1] for q in s[m:m+529*n//8] for i in range(0,8,n)]
            self.cao[k]=-7.8125*(struct.unpack_from("<h",o,48)[0]*struct.unpack_from("<h",b,308)[0]+(sum(v)/len(v) if v else 0))
        return self.cao[k]

    def chieu(self,game,khu):
        p=self.bo.so(self.bo.so(game+THE_GIOI)+MAY_ANH)
        b=self.bo.doc(p+240,384) if p else b""
        if not b: return
        m=struct.unpack_from("<16f",b)
        w,h,x0,y0=struct.unpack_from("<4i",b,368)
        if not all(map(math.isfinite,m)) or not any(m) or not (16<=w<=16384 and 16<=h<=16384 and 0<=x0<=16384 and 0<=y0<=16384): return
        def ra(x,y):
            v=x*250/23,y*250/23,self.do_cao(khu,x,y),1
            a,b,_,d=(sum(v[i]*m[i*4+j] for i in range(4)) for j in range(4))
            if abs(d)<1e-6: raise ValueError
            return x0+(a/d+1)*.5*w,y0+(1-b/d)*.5*h
        return ra

    def o_dat(self,game,khu,b,hang,cot):
        """Khung bốn góc và tâm của từng ô bên ta trên màn hình."""
        cl,cw,gr,gc=struct.unpack_from("<4i",b,496)
        ox,oy,ex,ey=struct.unpack_from("<4i",b,536)
        dx,dy=ex-ox,ey-oy
        d=math.hypot(dx,dy)
        if d<=1 or not (0<cl<2000 and 0<cw<2000 and 0<=gr<2000 and 0<=gc<2000): return []
        c=self.chieu(game,khu)
        if not c: return []
        ux,uy=dx/d*cl*.3,dy/d*cl*.3
        vx,vy=-dy/d*cw*.4,dx/d*cw*.4
        ra=[]
        try:
            for r in range(hang):
                for k in range(cot):
                    x=ox+(r-(hang-1))*(gr+cl)-(cl>>1)+.5
                    y=oy+k*(gc+cw)-((cot-1)*(gc+cw)>>1)+.5
                    goc=[i for a,e in ((-1,-1),(1,-1),(1,1),(-1,1)) for i in c(x+a*vx+e*ux,y+a*vy+e*uy)]
                    ra.append(dict(o=[r,k],goc=goc,tam=list(c(x,y))))
        except (ValueError,OverflowError):
            return []
        return ra

    def doc_tran(self,game,ds):
        ct=self.bo.so(self.bo.so(game+THE_GIOI)+KHU_CT)
        ma=self.chu(self.bo.so(self.bo.so(ct+KHU_DONG))) if ct else ""
        if not ma.startswith("Conquerors_"): return
        khu=self.bo.so(game+KHU)
        p=self.bo.so(self.bo.so(khu+MAY_CHU)+TRAN)
        w=self.tim_khung(ds)
        if not p or not self.hien(w):
            self.loi="Cửa sổ xếp trận chưa mở"
            return
        b=self.bo.doc(p,664)
        if not b:
            self.loi="Không đọc được trận"
            return
        hang,cot=struct.unpack_from("<ii",b,488)
        if hang!=2 or not 2<=cot<=4:
            self.loi="Lưới trận lạ"
            return
        dich,ta=self.quan_tran(b,576,cot),self.quan_tran(b,552,cot)
        if dich is None or ta is None:
            self.loi="Danh sách quân trong trận không hợp lệ"
            return
        sr,sc,co=b[656:659]
        d=dict(hang=hang,cot=cot,ta=ta,dich=dich,chan=sr*cot+sc if co and sr<hang and sc<cot else -1,
               the=None,cong=False,o=self.o_dat(game,khu,b,hang,cot),bang=self.o(self.di(w,5)))
        goc=self.di(w,5,0)
        d["cong"]=self.hien(self.di(goc,0))
        q=self.di(goc,1)
        the=self.con(q)
        if not self.hien(q) or not 1<=len(the)<=8:
            self.loi="Chưa thấy bảng quân"
            return d
        ra=[]
        for p in the:
            t=self.the(p)
            if isinstance(t,str):
                self.loi="Bảng quân: "+t
                return d
            if t: ra.append(dict(r=t[0].row,n=t[1],o=self.o(p),dat=self.hien(self.di(p,1))))
        if ra: d["the"]=ra
        else: self.loi="Bảng quân đang trống"
        return d

    def dang_quan(self,w):
        g=self.di(w,0,0,1,0)
        if not g or len(self.con(g))!=2: return
        quan,xem=self.di(g,0,0,1,1,1),self.di(g,1,1)
        du=self.di(xem,1)
        ds=self.con(quan)
        if not du or not 1<=len(ds)<=8: return
        if any(t and not isinstance(t,str) for t in map(self.the_kho,ds)): return ds,self.con(du),xem

    def the_kho(self,p):
        return self.the(p,1000000)

    def doc_doi(self,ds):
        k=None
        if 0<=self.quan<len(ds) and self.hien(ds[self.quan]): k=self.dang_quan(ds[self.quan])
        if not k:
            if time.perf_counter()<self.tim: return
            self.tim=time.perf_counter()+1
            for i,p in enumerate(ds):
                if self.hien(p) and (k:=self.dang_quan(p)):
                    self.quan=i
                    break
            else:
                return
        quan,du,xem=k
        ra,so=[],0
        for trong,lo in ((True,quan[:8]),(False,du[:200])):
            for p in lo:
                t=self.the_kho(p)
                if t and not isinstance(t,str):
                    ra.append(dict(r=t[0].row,n=t[1],o=self.o(p),quan=trong))
                    so+=trong
        return dict(the=ra,quan=so,kho=self.o(xem),bang=self.o(self.di(ds[self.quan],0,0,1,0,0)))

    def doc(self,game,ui):
        self.loi=""
        tran=doi=None
        try:
            ds=self.con(ui) if ui else []
            if not 1<=len(ds)<=1000: return dict(tran=None,doi=None,loi="Chưa có Game UI")
            tran=self.doc_tran(game,ds)
            doi=self.doc_doi(ds)
        except (OSError,ValueError,struct.error,OverflowError) as e:
            self.loi=str(e)[:120] or "Không đọc được Conquerors"
        if self.la: self.loi=(self.loi+" • " if self.loi else "")+"Quân chưa có trong dữ liệu: "+", ".join(sorted(self.la)[:3])
        return dict(tran=tran,doi=doi,loi=self.loi)


# ---- Tính nền và hình vẽ
def phan(n):
    return format(n,",").replace(","," ")


class Tran:
    HAN_TRAN,HAN_DOI=4,25
    def __init__(self,bao_loi,d=None):
        self.bao=bao_loi
        if d is None:
            import json
            from pathlib import Path
            d=json.loads(Path(__file__).with_name("tui_atlas.json").read_text(encoding="utf8"))
        self.row,_=tai_linh(d)
        self.dl={}
        self.ky={}
        self.kq={}
        self.viec={}
        self.nay=None

    def chay(self,ten,ky,f):
        """Việc nền theo chữ ký: đổi dữ liệu thì bỏ việc cũ. Kết quả cũ không bao giờ hiện cho dữ liệu mới."""
        if self.ky.get(ten)==ky: return
        if ten in self.viec: self.viec.pop(ten).set()
        self.ky[ten]=ky
        self.kq.pop(ten,None)
        if ky is None: return
        thoi=self.viec[ten]=threading.Event()
        def huy():
            time.sleep(0)                               # nhường lượt cho luồng vẽ
            return thoi.is_set()
        def nhan(kq):
            if not thoi.is_set(): self.kq[ten]=ky,kq
        def lam():
            try:
                nhan(f(huy,nhan))
            except Exception as e:
                self.bao("Conquerors %s: %s: %s"%(ten,type(e).__name__,e))
        threading.Thread(target=lam,daemon=True).start()

    def lay(self,ten):
        ky,kq=self.kq.get(ten,(None,None))
        return kq if ky is not None and ky==self.ky.get(ten) else None

    def dung(self):
        for v in self.viec.values(): v.set()
        self.viec,self.ky,self.kq,self.dl,self.nay={},{},{},{},None

    def doi_tran(self,ds):
        return [(self.row[r],n,h,c) for r,n,h,c in ds]

    def cap(self,dl,tuyen=()):
        self.dl=dl=dl or {}
        t=dl.get("tran")
        if t and t["the"] and t["dich"]:
            the,dich=[(self.row[x["r"]],x["n"]) for x in t["the"]],self.doi_tran(t["dich"])
            cot,chan=t["cot"],t["chan"]
            self.chay("tran",(cot,chan,tuple(sorted(map(tuple,t["dich"]))),tuple((x["r"],x["n"]) for x in t["the"])),
                lambda huy,_:xep_tran(the,dich,cot,chan,time.perf_counter()+self.HAN_TRAN,huy))
        else:
            self.chay("tran",None,None)
        if t and t["ta"] and t["dich"]:
            ky=t["cot"],tuple(map(tuple,t["ta"])),tuple(map(tuple,t["dich"]))
            if not self.nay or self.nay[0]!=ky:
                self.nay=ky,mo_phong(self.doi_tran(t["ta"]),self.doi_tran(t["dich"]),t["cot"])
        else:
            self.nay=None
        d=dl.get("doi")
        if d and d["the"]:                              # đóng cửa sổ quân thì giữ kết quả cũ để còn chấm trạm tuyển
            self.kho=d
            self.ky_kho=tuple((x["quan"],x["r"],x["n"]) for x in d["the"])
        d=getattr(self,"kho",None)
        if d:
            kho=[(self.row[x["r"]],x["n"]) for x in d["the"]]
            moi=sorted({(r,n) for r,n in tuyen or () if r in self.row and n>0})
            self.chay("doi",(self.ky_kho,tuple(moi)),
                lambda huy,nhan:chon_doi(kho,d["quan"],[(self.row[r],n) for r,n in moi],han=time.perf_counter()+self.HAN_DOI,huy=huy,bao=nhan))

    def loi_ich(self,r,n):
        kq=self.lay("doi")
        v=kq and kq["tuyen"].get((r,n))
        if not v or kq["gia"]<=0 or v[0]<=1e-6: return
        the=self.kho["the"]
        x=the[v[1]] if 0<=v[1]<len(the) else None
        return v[0]/kq["gia"]*100,"%s ×%s"%(self.row[x["r"]].goi(),phan(x["n"])) if x else None

    @staticmethod
    def phan_xu(k):
        return "%s, điểm %+.2f"%("thắng" if k["thang"] else "thua",k["diem"])

    def luoi(self,ds,cot,mau=CHU):
        """Hàng sau trước, cột ngược, giống bảng của bản gốc."""
        o={(r,c):"%s ×%s"%(t.goi(),phan(n)) for t,n,r,c in ds}
        return [(("Sau:    " if r==0 else "Trước: ")+"  |  ".join(o.get((r,c),"—") for c in range(cot-1,-1,-1)),mau) for r in (0,1)]

    def chu_tran(self):
        t=self.dl.get("tran")
        if not t: return []
        ra=[("Xếp trận",VANG),("Quân địch",MO)]+self.luoi(self.doi_tran(t["dich"]),t["cot"])+[("Cách đặt gợi ý",MO)]
        kq=self.lay("tran")
        if kq:
            ra+=self.luoi(kq[1],t["cot"],LAY)
            ra.append(("Gợi ý: "+self.phan_xu(kq[0])+("" if kq[2] else " (dừng sớm vì hết giờ tính)"),CHU))
        else:
            ra.append(("Chưa thấy bảng quân" if not t["the"] else "Địch chưa bày quân" if not t["dich"] else "Đang tính…",MO))
        if self.nay: ra.append(("Đang đặt: "+self.phan_xu(self.nay[1]),CHU))
        if t["cong"]: ra.append(("Ô vũ khí công thành không được tính, hãy để trống ô đó.",MO))
        return ra

    def chu(self):
        ra=self.chu_tran()
        kq=self.lay("doi")
        if getattr(self,"kho",None):
            ra.append(("Đội hình đề xuất",VANG))
            if kq:
                ra+=self.luoi(kq["bo_tri"],4,LAY)+[x for x in self.loi_doi(kq)]
                if not kq["xong"]: ra.append(("Dừng sớm vì hết giờ tính, kết quả có thể chưa tốt nhất.",MO))
            else:
                ra.append(("Đang tính…",MO))
        if self.dl.get("loi"): ra.append((self.dl["loi"],MO))
        return ra or [("Mở cửa sổ quân hoặc vào trận Conquerors để xem gợi ý.",MO)]

    def khac(self,kq):
        """Các thẻ cần đổi: (thẻ, số thứ tự hoặc 0 nếu bỏ ra, lời nhắc cuộn)."""
        ra,so,d=[],0,self.kho
        for i,x in enumerate(d["the"]):
            lay=i in kq["doi"]
            if x["quan"]==lay: continue
            so+=lay
            nhac,o,kho="",x["o"],d["kho"]
            if o and kho and not x["quan"]:
                y=o[1]+o[3]/2
                nhac=" (cuộn lên)" if y<kho[1] else " (cuộn xuống)" if y>kho[1]+kho[3] else ""
            ra.append((x,so if lay else 0,nhac))
        return ra

    def loi_doi(self,kq):
        k=self.khac(kq)
        if not k: return [("Đội đang dùng đã là tốt nhất",LAY)]
        tang=(kq["gia"]/kq["nay"]-1)*100 if kq["nay"]>0 else 0
        ra=[("Sức mạnh: %s > %s   Giá trị đội: +%.0f%%"%(phan(kq["suc_nay"]),phan(kq["suc"]),tang),CHU)]
        lay=["%d. %s ×%s%s"%(so,self.row[x["r"]].goi(),phan(x["n"]),n) for x,so,n in k if so]
        bo=["%s ×%s"%(self.row[x["r"]].goi(),phan(x["n"])) for x,so,_ in k if not so]
        for dau,ds,m in (("Lấy từ kho: ",lay,LAY),("Bỏ ra: ",bo,BO)):
            for i in range(0,len(ds),3): ra.append(((dau if not i else "    ")+", ".join(ds[i:i+3]),m))
        return ra

    def hinh(self,cua_so=False):
        ra=[]
        t,kq=self.dl.get("tran"),self.lay("tran")
        if t and kq and t["the"]:
            con=list(kq[1])
            o={tuple(x["o"]):x for x in t["o"]}
            for i,x in enumerate(t["the"][:len(MAU)]):
                s=next((s for s in con if s[0].row==x["r"] and s[1]==x["n"]),None)
                if not s: continue
                con.remove(s)
                xong=[x["r"],x["n"],s[2],s[3]] in t["ta"]
                if x["o"]:
                    a,b,w,h=x["o"]
                    ra+=[("rect",a,b,w,h,"#000000",5),("rect",a,b,w,h,MAU[i],3),("so",a+w/2,b+h/2,str(i+1),MAU[i],xong)]
                q=o.get(s[2:])
                if q: ra+=[("poly",q["goc"],MAU[i],3),("so",*q["tam"],str(i+1),MAU[i],xong)]
        if t and cua_so:
            b=t["bang"]
            ra.append(("hop",b[0]+b[2]+12 if b else 40,b[1] if b else 120,self.chu_tran(),"#3d382b"))
        d,kq=self.dl.get("doi"),self.lay("doi")
        if d and kq:
            k=self.khac(kq)
            for x,so,nhac in k:
                if not x["o"] or nhac: continue
                a,b,w,h=x["o"]
                m=LAY if so else BO
                ra+=[("rect",a,b,w,h,"#000000",5),("rect",a,b,w,h,m,3),
                     ("so",a+w-12,b+12,str(so),m,False) if so else ("xoa",a+w-12,b+12,m)]
            if d["bang"]:
                a,b,_,h=d["bang"]
                ra.append(("hop",a+6,b+h+6,self.loi_doi(kq),"#ffcc4d" if k else LAY))
        return ra
