"""Luật của Atlas: cài đặt, đường đi, mục tiêu, vùng, Ritual. Không đụng game hay giao diện."""
import re
from collections import deque

VANG,XANH,CAM,LAM,TRANG,DO = "#fff164","#058e3b","#ff9933","#3357e6","#fcfcfc","#fd0000"
NHOM_GOC = (
    ("expeditionmods","Expedition mods",[("stat:"+s,m,b) for s,m,b in (
        ("map_expedition_explosives_+%",LAM,False),("map_expedition_explosion_radius_+%",LAM,False),
        ("map_expedition_maximum_placement_distance_+%",LAM,False),("map_expedition_twinned_elites",TRANG,False),
        ("map_expedition_saga_contains_boss","#fdd400",False),("map_logbook_expedition_remnants_+","#fdd400",True),
        ("map_expedition2_remnants_have_at_least_x_slots",DO,True),
        ("map_logbook_has_at_least_1_expedition2_remnant_with_at_least_x_slots",DO,True),
        ("map_logbook_has_at_least_1_expedition2_remnant_with_a_power_rune","#fd7300",True),
        ("map_expedition2_remnant_generation_has_x_lucky_rolls","#fdd400",True))]),
    ("expeditionmaps","Expedition maps",[("id:ExpeditionSubArea_"+s,"#fff8d9",False) for s in ("MedvedBoss","VoranaBoss","OlrothBoss","UhtredBoss")]
        +[("id:ExpeditionLogBook_Heath","#ff0000",False)]),
    ("citadels","Citadels & Halls",[("id:"+s,VANG,True) for s in ("MapUberBoss_StoneCitadel","MapUberBoss_IronCitadel","MapUberBoss_CopperCitadel","MapMothersoul_Male","MapMothersoul_Female")]),
    ("uniquemaps","Unique maps",[(s if ":" in s else "id:MapUnique"+s,CAM,False) for s in ("UntaintedParadise","Castaway","Vault","Wildwood","Selenite","Megalith","Lake",
        "Reactor_01","Reactor_02","Reactor_03","Reactor_04","name:Merchant's Campsite","Merchant01_Oasis","name:Moment of Zen","Merchant05","Merchant06")]),
    ("lineage","Lineage gems",[("id:"+s,XANH,True) for s in ("MapDerelictMansion","MapCavernCity","MapVaalVault","MapUberBoss_JadeCitadel")]),
    ("ritualmaps","Ritual maps",[("id:RitualLeagueBoss",CAM,True),("id:MapUberBoss_Ritual",CAM,False)]),
)
# Tên nhóm, nền, chữ, các map.
MAP_GOC = (
    ("Expedition unique","#ffffff","#0008ff",("Moor of Fallen Skies",)),
    ("Expedition bosses","#ffffff","#1000ff",("Sprawling Jungle","Secluded Temple","Obscure Island","Mournful Cliffside")),
    ("Unique maps low tier","#101010","#f97405",("The Fractured Lake","The Ezomyte Megaliths","Merchant's Campsite","Jado's Campsite","Moment of Zen","The Voyage","The Silent Cave","Vaults of Kamasa","The Viridian Wildwood")),
    ("Unique maps top tier","#ce5900","#eaeaea",("Castaway","Untainted Paradise")),
    ("Citadels","#626265","#fff400",("The Copper Citadel","The Iron Citadel","The Stone Citadel")),
    ("Halls","#626265","#fff400",("The Matriarch Halls","The Patriarch Halls")),
    ("Anomaly maps","#0e3614","#ffffff",("The Jade Isles","Sealed Vault","Sacred Reservoir","Derelict Mansion")),
)
TRONG_SO = {"+25% Tribute":10,"+Favours":25,"+Free Reroll":20,"+Monster Packs":25,"-Reroll Cost":15,"Chaos Orbs x2":50,"Chaos Orbs x4":100,"Chaos Orbs x8":200,
    "Greater Chaos Orbs":50,"Greater Exalted Orbs":5,"Divine Orb x1":200,"Divine Orbs x2":400,"Divine Orbs x5":1000,"Orbs of Annulment":300,"Perfect Orbs of Transmutation":20,
    "Perfect Orbs of Augmentation":20,"Perfect Regal Orbs":200,"Perfect Exalted Orbs":1000,"Perfect Chaos Orbs":3000,"Alpha's Howl":100,"Astramentis":100,"Defiance of Destiny":50,
    "Dream Fragments":100,"Headhunter":25000,"Kalandra's Touch":1500,"Mageblood":10000,"Original Sin":50,"Queen of the Forest":500,"Yoke of Suffering":200,"Very Rare Unique":200,
    **{"Omen: "+t:500 for t in ("Whittling","the Blessed","Sanctification","Sinistral Annulment","Sinistral Crystallisation","Sinistral Erasure","Dextral Annulment","Dextral Erasure")}}

# Năm khóa đầu giữ như bản cũ. "xong", "khoa", "mo" là ẩn.
MAC = {"xong":True,"khoa":False,"mo":False,"canh":False,"diem":False,"nd":True,"debug":False,
    "bien":True,"the":True,"duong":True,"muiten":True,"tim_duong":True,"tim_gan":False,"unique":False,"lineage":False,"arbiter":False,
    "vung":True,"tau":True,"bien_trong":True,"ritual":True,"ritual_bang":True,"ho_duong":True,"ho_xa":True,"ho_ds":True,"hideout":True,"hideout_bug":True,
    "tran":True,"tran_bang":False,"doi":True,"tuyen":True,"tuyen_mo":False,"so_node":False,
    "thanh":True,"icon":True,"phe":False,"ho_bao":True,"nang_cao":False,"phe_gon":True,"nhat_ky":False,"thang":False}
BUOC = 2000
SO = {"tam_map":(0,0,BUOC),"ho_div":(10,1,5000),"vung_nac":(0,0,8),"vung_it":(3,2,50),"muiten_xa":(0,0,50),"tim_xa":(0,0,50),"co":(100,60,200),"dam":(100,20,100),"thua":(8,2,30),
    "lech_x":(0,-60,60),"lech_y":(0,-60,60),"phe_phut":(30,5,60),
    "thanh_x":(500,0,1000),"thanh_y":(70,0,980),"phe_x":(995,100,1000),"phe_y":(900,100,1000)}
BAN = 12
# Kiểu hiện của từng thứ: khóa, tên, khóa bật tắt có sẵn trong MAC (rỗng thì bật tắt ở đây), các cột chỉnh được.
# Cột: c cỡ %, n độ dày nét %, m đậm nhạt %, s màu (rỗng là màu gốc), d chữ đậm.
KIEU = (
    ("Chữ và nhãn",(("ten","Tên map","","cmsd"),("phu","Dòng nhỏ: trạng thái, biome","","cmsd"),("icon","Icon nội dung","icon","c"),("nen","Nền tối sau chữ","","s"),("vien","Viền quanh nhãn","","nms"),
        ("ho","Thưởng Hideout","hideout","cmsd"),("ritual","Thưởng Ritual","ritual","cnmsd"),("vung","Tên vùng khi thu nhỏ","vung","cmsd"),("diem","Điểm trên nhãn","diem","cmd"))),
    ("Đường của từng phần",(("dg_tim","Đường tới map đang tìm","","nms"),("dg_muc","Đường tới các mục tiêu","","nms"),("dg_ho","Đường tới Hideout","","nms"),("dg_quan","Đường tới trạm tuyển quân","","nms"))),
    ("Đường kẻ và mũi tên",(("day","Sợi nối nhãn với map","","nms"),("duong","Mọi đường chỉ","","nms"),("mtd","Mũi tên nhỏ trên đường","","cms"),("vong","Vòng tròn quanh đích","","cnms"),("canh","Đường nối giữa các map","canh","nms"),
        ("mui","Mũi tên chỉ ra ngoài màn hình","muiten","cmsd"),("tia","Sợi kẻ tới mũi tên đó","","nms"),("buoc","Số bước trên sợi kẻ","","cmsd"))),
    ("Bảng",(("thanh","Thanh tìm map và danh sách","thanh","cm"),("the","Thẻ khi rê chuột","the","cmd"),("phe","Bảng faction","phe","cm"),("tran","Gợi ý xếp trận","tran","cnm"))),
)
# Kiểu hiện được chỉnh ngay trong trang của từng phần.
KIEU_PHAN = {"Tìm map":("dg_tim","thanh"),"Chỉ đường":("duong","dg_muc","mtd","vong","mui","tia","buoc"),"Hideout":("dg_ho","ho"),"Ritual":("ritual",),"Mục tiêu":("dg_muc",),"Tuyển quân":("dg_quan",),
    "Trận":("tran",),"Điểm":("diem",),"Faction":("phe",),"Hiển thị":("ten","phu","icon","nen","vien","day","canh","vung","the")}
KIEU_COT = {"c":("co",50,300),"n":("net",25,600),"m":("nhat",10,100)}


def kieu_goc(k):
    return {"hien":True,"co":100,"net":100,"nhat":100,"mau":"","dam":k in ("ten","diem")}


def doc_kieu(q):
    """Kiểu hiện đã lưu. Bản cũ chưa có thì lấy lại cỡ icon và các độ dày người chơi từng đặt."""
    x=q.get("kieu")
    if not isinstance(x,dict):
        cu=lambda k,mac:q[k]*100//mac if type(q.get(k)) is int else 100
        x={"icon":{"co":cu("icon_co",20)},"vien":{"net":cu("vien",1)},"canh":{"net":cu("canh_day",1)},"duong":{"net":cu("net",100)}}
    ra={}
    for _,ds in KIEU:
        for k,*_ in ds:
            y=x.get(k) if isinstance(x.get(k),dict) else {}
            g=ra[k]=kieu_goc(k)
            g.update({n:y[n] for n in ("hien","dam") if type(y.get(n)) is bool})
            g.update({n:nguyen(y.get(n),100,a,b) for n,a,b in KIEU_COT.values()})
            g["mau"]=mau(y.get("mau"),"")
    return ra


# Công tắc của từng phần: tên trang, tắt thì mất gì.
PHAN = {"Tìm map":"ô tìm, kết quả và đường tới map đang tìm","Chỉ đường":"mọi đường kẻ và mũi tên chỉ đích","Hideout":"nhãn thưởng, báo giá, danh sách và đường tới Hideout","Ritual":"đoán thưởng và liệt kê đường Ritual",
    "Hiển thị":"nhãn của map, vùng gộp, thẻ khi rê chuột","Mục tiêu":"các loại map chọn ở Chỉ đường và Mục tiêu","Tuyển quân":"tên quân trên trạm tuyển và trạm đang tìm","Trận":"gợi ý xếp trận và đội hình",
    "Nhóm màu":"nền và chữ riêng của các nhóm map","Điểm":"điểm map trên nhãn và trong thẻ","Faction":"bảng faction, không gọi mạng nữa","Chi tiết":"các chỉnh riêng ở trang này (ngôn ngữ, màu biome, dời nhãn...), dùng lại giá trị gốc"}
# Khóa của từng phần và giá trị khi phần đó tắt.
PHAN_TAT = {"Tìm map":dict(thanh=False,tim_duong=False,tim_nd=[],tim_biome=[]),"Chỉ đường":dict(duong=False,muiten=False,tam_map=0),"Hideout":dict(hideout=False,hideout_bug=False,ho_bao=False,ho_duong=False,ho_ds=False),
    "Ritual":dict(ritual=False,ritual_bang=False,nhat_ky=False),"Hiển thị":dict(icon=False,vung=False,canh=False,the=False,tau=False,so_node=False),"Mục tiêu":dict(unique=False,lineage=False,arbiter=False),
    "Tuyển quân":dict(tuyen=False,muon=[]),"Trận":dict(tran=False,doi=False),"Nhóm màu":dict(nhom_map=[]),"Điểm":dict(diem=False),"Faction":{},"Chi tiết":{}}
PHAN_KIEU = {"Chỉ đường":("duong","mtd"),"Hiển thị":("ten","phu","vien","day")}
CHI_TIET = ("ngon","mau_biome","an_biome","lech_x","lech_y","thua","vung_nac","vung_it","muiten_xa","tim_xa","bien_trong","debug")
PHAN_CHON = {"tim":"Tìm map","hide":"Hideout","quan":"Tuyển quân"}


def phan_bat(cfg,t):
    return cfg["phe"] if t=="Faction" else cfg["phan"].get(t,True)


def doi_phan(cfg,t,bat):
    """Thứ cần lưu để bật hoặc tắt một phần."""
    return {"phe":bat} if t=="Faction" else {"phan":{**cfg["phan"],t:bat}}


def hieu_luc(cfg):
    """Cấu hình thật sự chạy: phần nào tắt thì che các khóa của nó, cài đặt gốc không đổi."""
    tat=[t for t in PHAN if not phan_bat(cfg,t)]
    if not tat: return cfg
    r={**cfg,"kieu":dict(cfg["kieu"])}
    for t in tat:
        r.update(PHAN_TAT[t])
        for k in PHAN_KIEU.get(t,()): r["kieu"][k]={**r["kieu"][k],"hien":False}
    if "Mục tiêu" in tat: r["nhom"]=[{**g,"bat":False} for g in cfg["nhom"]]
    if "Chi tiết" in tat:
        goc=cau_hinh(None)
        r.update({k:goc[k] for k in CHI_TIET})
    chu_tim="Mục tiêu" if chi_tim(cfg,FALLEN) else "Hideout" if chi_tim(cfg,HO_THUONG) else "Tìm map"
    if chu_tim in tat: r["tim"]=""
    return r


def doi_khoa(cfg,k,kieu=False):
    """Đổi một công tắc nhỏ. Bật nó lúc cả phần đang tắt thì bật luôn phần đó."""
    hl=hieu_luc(cfg)
    bat=not (hl["kieu"][k]["hien"] if kieu else hl[k])
    r={"kieu":{**cfg["kieu"],k:{**cfg["kieu"][k],"hien":bat}}} if kieu else {k:bat}
    phan=next((t for t in PHAN if k in (PHAN_KIEU.get(t,()) if kieu else PHAN_TAT[t])),"")
    if bat and phan and not phan_bat(cfg,phan): r.update(doi_phan(cfg,phan,True))
    return r


def nhat(m,p):
    """Màu nhạt đi: trộn về màu tối của nền Atlas."""
    if p>=100 or not m: return m
    return "#"+"".join("%02x"%round(int(m[i:i+2],16)*p/100+18*(1-p/100)) for i in (1,3,5))


def sang(m):
    return (int(m[1:3],16)*3+int(m[3:5],16)*6+int(m[5:7],16))/10


# Ba mức hiện trên Atlas: tên, lời giải thích, các khóa được đặt.
MUC_HIEN = (
    ("Gọn","Chỉ hiện map đang tìm, map muốn tới và hideout có đồ giá trị.",{"xong":True,"khoa":True,"mo":True,"diem":False,"nd":True,"icon":True,"bien":True,"vung":False}),
    ("Vừa","Thêm tên và icon nội dung của mọi map chưa xong.",{"xong":True,"khoa":False,"mo":False,"diem":False,"nd":True,"icon":True,"bien":True,"vung":True}),
    ("Đầy đủ","Hiện cả map đã xong và điểm đánh giá từng map.",{"xong":False,"khoa":False,"mo":False,"diem":True,"nd":True,"icon":True,"bien":True,"vung":True}),
)
CHINH = (("thanh","Thanh tìm map khi mở Atlas"),("ho_bao","Báo hideout có đồ giá trị"),("ritual","Đoán thưởng Ritual"),("tran","Gợi ý xếp trận Conquerors"),("phe","Bảng faction"))


def muc_hien(cfg):
    """Đang ở mức nào, hoặc rỗng khi người chơi tự chỉnh khác đi."""
    return next((t for t,_,q in MUC_HIEN if all(cfg[k]==v for k,v in q.items())),"")


def mau(v,mac):
    return v.lower() if isinstance(v,str) and re.fullmatch("#[0-9a-fA-F]{6}",v) else mac


def chu(v,n=80):
    return " ".join(v.split())[:n] if isinstance(v,str) else ""


def ds_chu(v,n=200):
    return list(dict.fromkeys(t for t in map(chu,v[:n]) if t)) if isinstance(v,list) else []


def nguyen(v,mac,a,b):
    return max(a,min(b,int(v))) if type(v) in (int,float) and abs(v)<1e9 else mac


def doc_muc(x,m="",c=CAM,b=True):
    x=x if isinstance(x,dict) else {}
    return {"m":m or chu(x.get("m"),120),"mau":mau(x.get("mau"),c),"bat":x["bat"] if type(x.get("bat")) is bool else b,"buoc":nguyen(x.get("buoc"),BUOC,0,BUOC)}


def cau_hinh(q):
    """Nhận cả cấu hình bản cũ. Thứ thiếu hoặc sai trở về mặc định."""
    q=q if isinstance(q,dict) else {}
    if "ban" not in q and "phe_gon" in q:                 # cài đặt của bản 18.11: chuyển sang cách hiện gọn hơn, giữ mục tiêu và các phần tự nhập
        q={**q,**MUC_HIEN[1][2],"phe":False,"canh":False,"so_node":False}
    r={k:q[k] if type(q.get(k)) is bool else v for k,v in MAC.items()}
    r.update({k:nguyen(q.get(k),*v) for k,v in SO.items()})
    r["kieu"]=doc_kieu(q)
    x=q.get("phan") if isinstance(q.get("phan"),dict) else {}
    r["phan"]={t:x.get(t) is not False for t in PHAN if t!="Faction"}
    r["tim"]=chu(q.get("tim"),600)
    r["tim_nd"],r["muon"],r["an_biome"]=(ds_chu(q.get(k)) for k in ("tim_nd","muon","an_biome"))
    r["ho_mon"]=ds_chu(q["ho_mon"],60) if isinstance(q.get("ho_mon"),list) else list(QUY)
    r["tim_biome"]=sorted({v for v in q.get("tim_biome") or [] if type(v) is int and 0<=v<256}) if isinstance(q.get("tim_biome"),list) else []
    cu=[x for x in q["nhom"] if isinstance(x,dict)] if isinstance(q.get("nhom"),list) else []
    r["nhom"]=[]
    for khoa,ten,muc in NHOM_GOC:
        x=next((x for x in cu if x.get("khoa")==khoa),{})
        co={y.get("m"):y for y in x.get("muc") or [] if isinstance(y,dict)} if isinstance(x.get("muc"),list) else {}
        r["nhom"].append({"khoa":khoa,"ten":ten,"bat":x["bat"] if type(x.get("bat")) is bool else khoa=="citadels","muc":[doc_muc(co.get(m),m,c,b) for m,c,b in muc]})
    for x in cu[:60]:
        if not x.get("khoa") and chu(x.get("ten"),40):
            muc=[doc_muc(y) for y in (x["muc"] if isinstance(x.get("muc"),list) else [])[:80]]
            r["nhom"].append({"khoa":"","ten":chu(x["ten"],40),"bat":x.get("bat") is not False,"muc":[y for y in muc if y["m"]]})
    nm=q.get("nhom_map")
    r["nhom_map"]=[{"ten":chu(x.get("ten"),40) or "Nhóm","nen":mau(x.get("nen"),"#10181e"),"chu":mau(x.get("chu"),"#ffffff"),"map":ds_chu(x.get("map"))}
        for x in nm[:40] if isinstance(x,dict)] if isinstance(nm,list) else [{"ten":t,"nen":n,"chu":c,"map":list(m)} for t,n,c,m in MAP_GOC]
    d=q.get("diem_rieng")
    r["diem_rieng"]={chu(k):nguyen(v,0,0,10) for k,v in list(d.items())[:300] if chu(k) and type(v) is int} if isinstance(d,dict) else {}
    t=q.get("trong_so")
    r["trong_so"]={chu(k):nguyen(v,0,-10**6,10**6) for k,v in list(t.items())[:200] if chu(k) and type(v) in (int,float)} if isinstance(t,dict) else dict(TRONG_SO)
    r["loc_ritual"]=chu(q.get("loc_ritual"),80)
    r["ban"]=BAN
    r["ngon"]=chu(q.get("ngon"),30)
    r["mau_canh"]=mau(q.get("mau_canh"),"#bda673")
    r["mau_chon"]=mau(q.get("mau_chon"),"#39ff14")          # đường tới map đã bấm trong kết quả tìm
    b=q.get("mau_biome")
    r["mau_biome"]={chu(k):mau(v,"") for k,v in list(b.items())[:60] if chu(k) and mau(v,"")} if isinstance(b,dict) else {}
    return r


# ---- đường đi
def do_thi(canh):
    g={}
    for c in canh:
        a,b=tuple(c[-4:-2]),tuple(c[-2:])
        if a!=b:
            for u,v in ((a,b),(b,a)):
                x=g.setdefault(u,[])
                if v not in x:
                    x.append(v)
    return g


def lan(g,nguon,chan=(),cut=()):
    """BFS từ mọi map chạy được. Nút trong `cut` tới được nhưng không đi xuyên qua."""
    truoc,thay={},set()
    q=deque()
    for s in nguon:
        if s in g and s not in chan and s not in thay:
            thay.add(s)
            if s not in cut:
                q.append(s)
    while q:
        a=q.popleft()
        for b in g[a]:
            if b not in chan and b not in thay:
                thay.add(b)
                truoc[b]=a
                if b not in cut:
                    q.append(b)
    return truoc


def duong(dich,truoc,nguon):
    """Các ô từ map chạy được tới đích, hoặc None. Số bước là độ dài trừ 1."""
    if dich in nguon:
        return [dich]
    if dich not in truoc:
        return None
    r=[dich]
    while r[-1] in truoc:
        r.append(truoc[r[-1]])
    return r[::-1]


def mang(a):
    """Đồ thị và BFS của một lần đọc, tính một lần."""
    if "mang" not in a:
        g=do_thi(a["canh"])
        nguon={tuple(t["xy"]) for t in a["nodes"] if t["tt"]=="Mở"}
        cut={tuple(t["xy"]) for t in a["nodes"] if t["tt"]=="Khóa cổng" or t["ma"].lower()=="ritualleagueboss" and t["tt"]!="Xong"}
        a["mang"]=g,lan(g,nguon,(),cut),nguon
    return a["mang"]


# ---- tìm và mục tiêu
def tu_khoa(s):
    return [t for t in (" ".join(x.split()).casefold() for x in s.split(",")) if t]


FALLEN="Moor of Fallen Skies"
HEATH="ExpeditionLogBook_Heath"
HO_THUONG="Hideout có thưởng"


def tach_tim(s):
    """Ô tìm "A, B, cd" thành ([các tên đã thêm], chữ đang gõ). Tên đã thêm có dấu phẩy theo sau."""
    *da,go=s.split(",")
    ra=[]
    for x in (" ".join(x.split()) for x in da):
        if x and x.casefold() not in [k.casefold() for k in ra]: ra.append(x)
    return ra,go.strip()


def ghep_tim(da,go=""):
    return ", ".join([*da,go]).strip()


def chi_tim(cfg,ma):
    """Ô tìm chỉ có đúng một mục tiêu này."""
    return tu_khoa(cfg["tim"])==[ma.casefold()]


def co_thuong(t):
    return t.get("ma")=="PlayerAtlasHideout" and t["tt"]!="Xong" and (t.get("thuong") or "").strip() not in ("","?")


def khop_tu(k,t,ten=None):
    """Map có khớp một chữ trong ô tìm không."""
    if k==HO_THUONG.casefold(): return co_thuong(t)
    if k==FALLEN.casefold(): return t.get("ma")==HEATH or t["ten"]==FALLEN
    return any(k in s.casefold() for s in [ten or t["ten"],t["ten"],*t["nd"],*t.get("dich",())])


def khop_tim(t,cfg,ten=None):
    """None khi không tìm gì; không thì True/False."""
    tu=tu_khoa(cfg["tim"])
    if not (tu or cfg["tim_nd"] or cfg["tim_biome"]):
        return None
    if cfg["tim_biome"] and t.get("bi") not in cfg["tim_biome"] or any(n not in t["nd"] for n in cfg["tim_nd"]):
        return False
    return not tu or any(khop_tu(k,t,ten) for k in tu)


def ket_qua(a,cfg):
    """Map chưa xong khớp ô tìm, gần nhất trước: [(số bước hoặc -1, map)]."""
    _,truoc,nguon=mang(a)
    ra=[]
    for t in a["nodes"]:
        if t["tt"]!="Xong" and khop_tim(t,cfg) and not an_ho_xa(a,t,cfg):
            p=duong(tuple(t["xy"]),truoc,nguon)
            if not cfg["tam_map"] or p and len(p)-1<=cfg["tam_map"]:
                ra.append((len(p)-1 if p else -1,t))
    ra+=[(t.get("buoc",-1),t) for t in nho_khop(a,cfg)]
    u,v=a.get("nguoi") or (a["wh"][0]/2,a["wh"][1]/2)
    gan=(lambda t:(t["x"]-u)**2+(t["y"]-v)**2 if t.get("huong",True) else 1e18) if cfg["tim_gan"] else lambda t:0
    return sorted(ra,key=lambda x:(gan(x[1]),x[0]<0,x[0],x[1]["ten"],x[1]["xy"]))


def dem_tim(kq,ds):
    """Mỗi tên trong ô tìm khớp bao nhiêu map."""
    return [sum(khop_tu(k.casefold(),t) for _,t in kq) for k in ds]


def chon_dong(kq,cfg):
    """Các dòng hiện trên thanh tìm. Tìm nhiều tên thì tên nào cũng có ít nhất một map, gần nhất của nó."""
    tu=tu_khoa(cfg["tim"])
    if len(tu)<2: return kq[:6]
    n,lay=max(8,len(tu)),set()
    hang=[[i for i,(_,t) in enumerate(kq) if khop_tu(k,t)] for k in tu]
    for luot in range(max(map(len,hang))):                # mỗi lượt mỗi tên góp một map, để map có nhiều không chiếm hết chỗ
        for h in hang:
            if luot<len(h) and len(lay)<n: lay.add(h[luot])
    return [kq[i] for i in sorted(lay)]


MAU_TEN = ("#ffce59","#4dc3ff","#ff8f6b","#c79bff","#f78fb3","#5eead4","#e8edf1","#d9a066")


def mau_ten(t,tu,goc):
    """Tìm nhiều tên thì đường tới mỗi tên một màu, trùng màu thẻ của nó trên thanh tìm."""
    return goc if len(tu)<2 else next((MAU_TEN[i%len(MAU_TEN)] for i,k in enumerate(tu) if khop_tu(k,t)),goc)


def nho_khop(a,cfg):
    """Map khớp ô tìm đã thấy trước đây mà game chưa nạp lại, theo đúng giới hạn số bước."""
    return [t for t in a.get("nho",()) if khop_tim(t,cfg) and (not cfg["tam_map"] or 0<=t.get("buoc",-1)<=cfg["tam_map"])]


def tinh_buoc_nho(nho,ds):
    """Ghi số bước cho các map đã thấy trước đây, đi theo các map và đường nối đã nhớ."""
    if not ds or not nho.nay: return
    if getattr(nho,"mang",(None,))[0]!=nho.lan:
        o=nho.nay[1]
        nguon={k for k,v in list(o.items()) if v[2]=="Mở"}
        cut={k for k,v in list(o.items()) if v[2]=="Khóa cổng" or v[0].lower()=="ritualleagueboss" and v[2]!="Xong"}
        nho.mang=nho.lan,lan(do_thi(nho.nay[2]),nguon,(),cut),nguon
    for t in ds:
        p=duong(tuple(t["xy"]),*nho.mang[1:])
        t["buoc"]=len(p)-1 if p else -1


def chu_buoc(b,t):
    return "%d bước"%b if b>=0 else "chưa rõ số bước" if t.get("nho") else "chưa có đường"


def loi_tim(a,cfg,kq):
    """Câu tóm tắt dưới ô tìm."""
    xa=sum(bool(t.get("nho")) for _,t in kq)
    if kq:
        da,go=tach_tim(cfg["tim"])
        ds=[*da,*([go] if go else [])]
        thieu=[k for k,n in zip(ds,dem_tim(kq,ds)) if not n] if len(ds)>1 else []
        s="%d map khớp. Số bước tính từ map mở được gần nhất."%len(kq)+(" Chưa thấy: %s."%", ".join(thieu) if thieu else "")
        return s+(" %d map ở xa game chưa nạp lại, kéo Atlas theo mũi tên để tới."%xa if xa else " Bấm để vẽ đường tới đó.")
    an=cfg["tam_map"] and sum(t["tt"]!="Xong" and bool(khop_tim(t,cfg)) and not an_ho_xa(a,t,cfg) for t in a["nodes"])
    if an: return "%d map khớp nhưng chưa có đường hoặc xa hơn %d bước. Bấm Mở rộng → Chỉ đường → Hiện tất cả."%(an,cfg["tam_map"])
    return "Chưa thấy map nào khớp. Game chỉ nạp vùng đã kéo tới, hãy kéo Atlas ra xung quanh."


def goi_y(s,d,dich,n=8):
    """Tên map và nội dung trong dữ liệu có chứa chữ đang gõ, kể cả khi chưa mở Atlas."""
    tu=tu_khoa(s.rpartition(",")[2])
    if not tu or len(tu[-1])<2:
        return []
    ten=sorted({m["name"] for m in d["maps"].values()}|{x["name"] for x in d["mapcontent"].values() if x["name"][:1] not in "[(#"})
    co=[t for t in ten if tu[-1] in t.casefold() or tu[-1] in dich.get(t,"").casefold()]
    return sorted(co,key=lambda t:(not t.casefold().startswith(tu[-1]),t))[:n]


def khop_muc(m,t,stat_ma):
    loai,_,v=m.partition(":")
    v=v.casefold()
    if loai=="stat":
        return any(stat_ma.get(str(k),"").casefold()==v for k,_ in t.get("stat",()))
    if loai=="id":
        return t["ma"].casefold()==v
    if loai=="name":
        return t["ten"].casefold()==v
    if loai=="tag":
        return v in (x.casefold() for x in t.get("tags",()))
    if loai=="type":
        return t.get("loai","").casefold()==v
    return any(n.casefold()==m.casefold() for n in t["nd"])


def muc_tieu(t,cfg,stat_ma):
    if t["tt"]=="Xong":
        return
    for g in cfg["nhom"]:
        if g["bat"]:
            for m in g["muc"]:
                if m["bat"] and khop_muc(m["m"],t,stat_ma):
                    return m,g


def ten_muc(m,d):
    loai,_,v=m.partition(":")
    if loai=="stat":
        return next((x["name"] for x in d["expeditionmods"].values() if x["stat"]==v),v)
    if loai=="id":
        return d["maps"].get(v,{}).get("name") or v
    return v or m


def thay_x(s,v):
    """Chữ X đứng riêng là số của mod."""
    r,n=re.subn(r"(?<![A-Za-z])X(?![A-Za-z])",str(v),s,count=1)
    return r if n else "%s (%s)"%(s,v)


def mod_exp(t,d):
    return [(x["stat"],thay_x(x["name"],v)) for k,v in t.get("stat",()) if (x:=d["expeditionmods"].get(str(k)))]


def mau_diem(v):
    a,b,c=(26,184,38),(242,204,13),(217,20,20)
    n=max(0,min(1,v/10))*2
    p,q,n=(a,b,n) if n<1 else (b,c,n-1)
    r=[round(i+(j-i)*n) for i,j in zip(p,q)]
    return "#%02x%02x%02x"%tuple(r),"#000000" if (.299*r[0]+.587*r[1]+.114*r[2])/255>.55 else "#ffffff"


def xet(a,cfg,d,nhan={},muon=(),bi_an=None):
    """Quyết định hiện gì cho từng map: lý do nổi bật, đường đi, số bước. Mục tiêu không bao giờ bị các nút ẩn che mất."""
    g,truoc,nguon=mang(a)
    stat_ma={k:x["stat"] for k,x in d["expeditionmods"].items()}
    co_mod=any(n["khoa"]=="expeditionmods" and n["bat"] and any(m["bat"] for m in n["muc"]) for n in cfg["nhom"])
    du=a.get("du_doan") or {}
    w,h=a["wh"]
    ra=[]
    for t in a["nodes"]:
        if an_ho_xa(a,t,cfg): continue
        ten=nhan.get(tuple(t["xy"]),t["ten"])
        tim=khop_tim(t,cfg,ten)
        ho=cfg["ho_duong"] and co_thuong(t)
        if (tim is False and not ho) or (tim and t["tt"]=="Xong"):
            continue
        o=tuple(t["xy"])
        muc=muc_tieu(t,cfg,stat_ma)
        chua=t["tt"]!="Xong"
        ly=None                                          # (màu, nhãn, giới hạn bước)
        xa=((t["x"]/w-.5)**2+(t["y"]/h-.5)**2)**.5
        if tim and chua and chi_tim(cfg,FALLEN):
            ly=("#ffce59","Fallen Skies",0,"muc")
        elif ho or tim and chua and co_thuong(t) and HO_THUONG.casefold() in tu_khoa(cfg["tim"]):
            ly=("#ffce59","Hideout · "+t["thuong"],0,"ho")
        elif tim and chua and cfg["tim_duong"] and (cfg["tam_map"] or not cfg["tim_xa"] or xa<=cfg["tim_xa"]):
            ly=(mau_ten(t,tu_khoa(cfg["tim"]),muc[0]["mau"] if muc else "#ffffff"),"Tìm map",0,"tim")
        elif muc:
            ly=(muc[0]["mau"],ten_muc(muc[0]["m"],d)+"  ·  "+muc[1]["ten"],muc[0]["buoc"],"muc")
        elif o in muon and chua:
            ly=("#ffd126",ten,0,"quan")
        elif ho_quy(t,cfg):
            ly=("#ffcc33","Hideout: "+t["thuong"],0,"ho")
        elif chua and cfg["unique"] and t.get("loai")=="unique":
            ly=("#ff00ff","Unique map",0,"muc")
        elif chua and cfg["lineage"] and "lineage" in t.get("tags",()):
            ly=("#00ff00","Lineage gem map",0,"muc")
        elif chua and cfg["arbiter"] and "arbiter" in t.get("tags",()):
            ly=("#ff4040","Arbiter map",0,"muc")
        if ly: ly=(cfg["kieu"]["dg_"+ly[3]]["mau"] or ly[0],*ly[1:])
        noi=bool(ly or tim or o in du)
        an=cfg[{"Mở":"mo","Xong":"xong"}.get(t["tt"],"khoa")] or cfg["bien_trong"] and co_mod and t["biome"]=="Ocean"
        if an and not noi and not t.get("bug"):
            continue
        p=duong(o,truoc,nguon)
        buoc=len(p)-1 if p else -1
        if cfg["tam_map"] and not 0<=buoc<=cfg["tam_map"] and (ly or tim) and o not in du:
            if bi_an is not None and ly and buoc>=0: bi_an.append(buoc)
            continue
        di=p if ly and cfg["duong"] and p and not (ly[2] and buoc>ly[2]) else None
        ra.append({"t":t,"ten":ten,"ly":ly,"noi":noi,"buoc":buoc,"di":di})
    return ra


def qua_day(o,ds):
    """Các đích có đường đi ngang map này."""
    return list(dict.fromkeys((x["ten"],x["ly"][0]) for x in ds if x["di"] and o in x["di"][:-1]))


# ---- vùng
def vung(a,it):
    g=mang(a)[0]
    ds=a["nodes"]
    vi={tuple(t["xy"]):i for i,t in enumerate(ds)}
    thay,ra=set(),[]
    for i,t in enumerate(ds):
        if i in thay:
            continue
        thay.add(i)
        cho,co=[i],[]
        while cho:
            j=cho.pop()
            x=ds[j]
            if x.get("loai")=="normal" and all(k=="1.0c_ho_bug" for k in x.get("tags",())):
                co.append(j)
            for b in g.get(tuple(x["xy"]),()):
                k=vi.get(b)
                if k is not None and k not in thay and ds[k].get("bi")==t.get("bi"):
                    thay.add(k)
                    cho.append(k)
        if len(co)<max(2,it):
            continue
        dem={}
        for j in co:
            if ds[j]["tt"]!="Xong":
                for n in ds[j]["nd"]:
                    dem[n]=dem.get(n,0)+1
        x,y=(sum(ds[j]["xy"][k] for j in co)/len(co) for k in (0,1))
        giua=min(co,key=lambda j:(ds[j]["xy"][0]-x)**2+(ds[j]["xy"][1]-y)**2)
        ra.append(dict(biome=t["biome"],mau=t["mau"],map=co,giua=giua,tong=len(co),xong=sum(ds[j]["tt"]=="Xong" for j in co),
            mo=sum(ds[j]["tt"]=="Mở" for j in co),nd=sorted(dem.items(),key=lambda v:(-v[1],v[0].casefold()))))
    return ra


def nac_phong(z):
    return round((z-.85)/.05) if .84<=z<=1.26 else -1


# ---- mũi tên ra ngoài màn hình
def mui_ten(ds,w,h,xa,le=22,lech=(0,0)):
    """Mỗi map chưa đi ngoài màn hình có một mũi tên riêng."""
    ra=[]
    for x in ds:
        t=x["t"]
        if not x["ly"] or t["tt"]=="Xong" or x["buoc"]<0 or x["ly"][2] and x["buoc"]>x["ly"][2]:
            continue
        px,py=t["x"]+lech[0],t["y"]+lech[1]
        if 0<=px<=w and 0<=py<=h:
            continue
        dx,dy=px-w/2,py-h/2
        k=((dx*2/w)**2+(dy*2/h)**2)**.5
        if xa and k>xa and not co_thuong(t) and not t.get("nho"):
            continue
        ten=x["ten"] if x["ly"][1]=="Tìm map" else x["ly"][1]
        k=min((w/2-le)/abs(dx) if dx else 1e9,(h/2-le)/abs(dy) if dy else 1e9)
        d=(dx*dx+dy*dy)**.5
        ra.append(dict(o=tuple(t["xy"]),ten=ten,mau=x["ly"][0],bam=bool(x.get("bam")),buoc=x["buoc"],nho=bool(t.get("nho")) and t.get("buoc",-1)<0,x=w/2+dx*k,y=h/2+dy*k,u=dx/d,v=dy/d))
    return ra


# ---- hideout
QUY = ("Mirror of Kalandra","Mageblood","Headhunter")      # danh sách "luôn báo" lúc đầu, người chơi thêm bớt được


def ma_mon(s):
    """Tên để so: bỏ số lượng, số nhiều và dấu câu."""
    s=re.sub(r"\borbs\b","orb",s.casefold().replace("’","'"))
    return " ".join(re.findall(r"[a-z]+",s.replace("'","")))


def bang_gia(ds):
    """{tên: div} của server thành {mã: div}. Divine Orb luôn là 1."""
    r={ma_mon(k):v for k,v in (ds or {}).items() if type(v) in (int,float) and v>0}
    r["divine orb"]=1
    return r


def tach_so(s):
    """"10x Divine Orb" thành (10, "divine orb")."""
    n=re.search(r"(?<![\w.])x?\s?(\d{1,4})(?:\s?x)?(?![\w.])",s,re.I)
    return int(n[1]) if n else 1,ma_mon(s[:n.start()]+" "+s[n.end():] if n else s)


def khop_mon(s,ds):
    """Thưởng có trong danh sách luôn báo không. Món ghi kèm số lượng thì thưởng phải có từ ngần ấy trở lên."""
    so,m=tach_so(s)
    for k in ds:
        n,x=tach_so(k)
        if so>=n and x in m if x else k.casefold() in s.casefold(): return True      # tên không phải chữ Latin thì so nguyên văn
    return False


def goi_mon(s,ten,n=8):
    """Tên món có chứa chữ đang gõ, món đắt trước. `ten` là {tên: giá}."""
    m=tach_so(s)[1]
    if len(m)<2: return []
    co=[t for t in ten if m in ma_mon(t)]
    return sorted(co,key=lambda t:(not ma_mon(t).startswith(m),-(ten[t] or 0),t))[:n]


def gia_thuong(s,gia):
    """Thưởng hideout đáng bao nhiêu div. None khi không biết."""
    so,m=tach_so(s)
    for x in (m,re.sub(r"s$","",m)):
        if x in gia: return so*gia[x]
    ten=[k for k in gia if len(k)>6 and re.search(r"^%s\b|\b%s$"%(k,k),m)]      # game có thể kèm tên base trước hoặc sau tên unique
    return so*gia[max(ten,key=len)] if ten else None


def chu_div(v):
    return "" if v is None else ("≈%s div"%f"{v:,.0f}".replace(",",".") if v>=10 else "≈%s div"%("%.1f"%v).replace(".",","))


def ho_quy(t,cfg):
    """Hideout chưa xong có món trong danh sách luôn báo, hoặc thưởng từ ngưỡng trở lên."""
    return bool(cfg["ho_bao"] and t.get("thuong") and t["tt"]!="Xong" and ((t.get("gia_ho") or 0)>=cfg["ho_div"] or khop_mon(t["thuong"],cfg["ho_mon"])))


def an_ho_xa(a,t,cfg):
    if not cfg or cfg["ho_xa"] or t.get("ma")!="PlayerAtlasHideout":
        return False
    w,h=a["wh"]
    return not (0<=t["x"]<w and 0<=t["y"]<h)


def ds_hideout(a,loc="",cfg=None):
    _,truoc,nguon=mang(a)
    ds=[]
    for t in a["nodes"]:
        if t["ma"]!="PlayerAtlasHideout" or t["tt"]=="Xong" or an_ho_xa(a,t,cfg):
            continue
        if loc.strip().casefold() not in ((t.get("thuong") or "")+" "+(t.get("chu") or "")).casefold():
            continue
        p=duong(tuple(t["xy"]),truoc,nguon)
        ds.append((len(p)-1 if p else -1,t))
    return sorted(ds,key=lambda x:(x[1].get("gia_ho") is None,-(x[1].get("gia_ho") or 0),x[0]<0,x[0],x[1]["xy"]))


def dong_hideout(b,t):
    mon=t.get("thuong")
    gia=t.get("gia_ho")
    so="Chưa có giá" if gia is None else ("≈%.3g div"%gia).replace(".",",")
    return "   ·   ".join((mon if mon and mon!="?" else "Chưa rõ thưởng",so,"%d bước"%b if b>=0 else "Chưa có đường"))


def ds_ho(a,cfg):
    """Các hideout đáng giá, đắt nhất trước rồi gần nhất: [(số map hoặc -1, map)]."""
    _,truoc,nguon=mang(a)
    ra=[]
    for t in a["nodes"]:
        if ho_quy(t,cfg) and not an_ho_xa(a,t,cfg):
            p=duong(tuple(t["xy"]),truoc,nguon)
            ra.append((len(p)-1 if p else -1,t))
    return sorted(ra,key=lambda x:(-(x[1]["gia_ho"] or float("inf")),      # món tự chọn mà không có giá thì xếp đầu
        x[0]<0,x[0],x[1]["xy"]))


def hideout_bug(a):
    """Map thêm ở 1.0.3c nằm cạnh hideout: có tin thưởng đặt lên đó không được trả."""
    g=mang(a)[0]
    vi={tuple(t["xy"]):t for t in a["nodes"]}
    dem={}
    for o,t in vi.items():
        if t["ma"]=="PlayerAtlasHideout" and t["tt"]!="Xong":
            for b in g.get(o,()):
                x=vi.get(b)
                if x and x["tt"]!="Xong" and "1.0c_ho_bug" in x.get("tags",()):
                    x["bug"]=True
                    dem[o]=dem.get(o,0)+1
    return dem


# ---- Ritual
M32 = 0xFFFFFFFF
MAT1,MAT2,TMAT = 0x8F7011EE,0xFC78FF1F,0x3793FDFF


class TinyMT32:
    """Biến thể game dùng: hai phép dịch bit ngược với bản chuẩn, không thay bằng thư viện."""
    def __init__(self,*key):
        s=[0,MAT1,MAT2,TMAT]
        n=len(key)
        mix1=lambda x:((x^(x>>27))*1664525)&M32
        mix2=lambda x:((x^(x>>27))*1566083941)&M32
        r=mix1(s[0]^s[1]^s[3])
        s[1]=(s[1]+r)&M32
        r=(r+n)&M32
        s[2]=(s[2]+r)&M32
        s[0]=r
        i=1
        for j in range(max(n+1,8)-1):
            r=mix1(s[i]^s[(i+1)%4]^s[(i+3)%4])
            s[(i+1)%4]=(s[(i+1)%4]+r)&M32
            r=(r+(key[j] if j<n else 0)+i)&M32
            s[(i+2)%4]=(s[(i+2)%4]+r)&M32
            s[i]=r
            i=(i+1)%4
        for _ in range(4):
            r=mix2((s[i]+s[(i+1)%4]+s[(i+3)%4])&M32)
            s[(i+1)%4]^=r
            r=(r-i)&M32
            s[(i+2)%4]^=r
            s[i]=r
            i=(i+1)%4
        self.s=s
        for _ in range(8):
            self.buoc()

    def buoc(self):
        a,b,c,y=self.s
        x=(a&0x7FFFFFFF)^b^c
        y^=(y<<1)&M32
        m=x^(x>>1)^y
        le=m&1
        self.s=[b,c^(MAT1 if le else 0),y^((m<<10)&M32)^(MAT2 if le else 0),m]

    def rut(self):
        self.buoc()
        t=(self.s[0]+(self.s[2]>>8))&M32
        return self.s[3]^t^(TMAT if t&1 else 0)

    def duoi(self,n):
        if n<=1:
            return 0
        while True:
            r=self.rut()
            if not (M32//n<=r//n and M32%n!=n-1):
                return r%n


def rut_mod(line,da,i,luot,be,bo=0):
    r,tong,chon=TinyMT32(line,da,i,luot),0,None
    for x in be:
        if bo and x["stat"]==bo:
            continue
        tong+=x["w"]
        if r.duoi(tong)<x["w"]:
            chon=x
    return chon


def be_ritual(rows,stat):
    return [x for x in rows if x["w"]>0 and (x["cond"]==0 or stat.get(x["cond"]+1))]


def hai_mod(line,da,i,be,ti):
    a=rut_mod(line,da,i,0,be)
    if not a:
        return None,None
    if ti<=0 or ti<100 and TinyMT32(line,da,i,2446998233).duoi(100)>=ti:
        return a["text"],None
    b=rut_mod(line,da,i,1,be,a["stat"])
    return a["text"],b and b["text"]


def so_ritual(stat):
    """Số map thêm và tỉ lệ thưởng thứ hai. Mã stat có bản lệch đi 1."""
    u=26245 if 26245 in stat or 26247 not in stat else 26246
    return max(0,min(25,stat.get(u,0))),stat.get(u+1,0)


def nhan_ngan(s):
    m=re.match(r"(\d+) (.+?Orbs?.*)$",s)
    if m:
        return "%s x%s"%(m[2],m[1])
    if s.startswith("Omen of "):
        return "Omen: "+s[8:]
    if s.startswith("Contains a very rare Unique"):
        return "Very Rare Unique"
    if s.startswith("Contains "):
        return s[9:]
    for k,v in (("additional pack","+Monster Packs"),("no Cost the first time","+Free Reroll"),("additional Favour reroll","+1 Reroll"),
                ("reduced Tribute","-Reroll Cost"),("increased Tribute","+25% Tribute"),("increased number of Favours","+Favours")):
        if k.lower() in s.lower():
            return v
    return s


def chan_ritual(nodes):
    return {tuple(t["xy"]) for t in nodes if t["tt"]=="Xong" or t.get("rieng") or t.get("loai")=="unique" or {"tower","hideout"}&set(t.get("tags",()))}


def du_kien(rt):
    """Số map của cả đường Ritual."""
    return len(rt["da"])+rt["con"] if rt.get("con") else 5+so_ritual(rt["stat"])[0]


def du_doan(rt,nodes,rows,dau):
    """Thưởng ở các map tiếp theo nếu bắt đầu từ `dau` (map đang rê chuột). Chỉ khi chưa chọn map nào."""
    if not rt or not rt["che"] or rt["da"] or not dau or rt["cho"] and dau not in rt["cho"]:
        return {}
    be,bang,chan=be_ritual(rows,rt["stat"]),rt["bang"],chan_ritual(nodes)
    ti=so_ritual(rt["stat"])[1]
    sau=min(16,max(0,du_kien(rt)-1))
    dem=[20000]

    def toi(o,qua,can):
        if can<=0:
            return True
        dem[0]-=1
        if dem[0]<0:
            return False
        return any(b not in chan and b not in qua and toi(b,qua|{b},can-1) for b in bang.get(o,()))
    ra,thay,q,con={},{dau},deque([(dau,frozenset([dau]),0)]),4000
    while be and q and con>0:
        o,qua,n=q.popleft()
        if n>=sau:
            continue
        for i,b in enumerate(sorted(c for c in bang.get(o,()) if c not in qua)):
            if b in thay:
                continue
            if b in chan:
                thay.add(b)
                continue
            if toi(b,qua|{b},sau-n-1):
                thay.add(b)
                x,y=hai_mod(rt["line"],len(qua),i,be,ti)
                if x:
                    ra[b]=x+("\n"+y if y else "")
                    con-=1
                q.append((b,qua|{b},n+1))
    return ra


def doan_da(rt,rows):
    """Thưởng tính được cho các map đã chọn, để đối chiếu với chữ game ghi. None ở chỗ không tính được."""
    be,ti=be_ritual(rows,rt["stat"]),so_ritual(rt["stat"])[1]
    da=[tuple(o) for o in rt["da"]]
    ra=[None]*min(1,len(da))
    for n in range(1,len(da)):
        ke=sorted(c for c in rt["bang"].get(da[n-1],()) if c not in da[:n])
        x=hai_mod(rt["line"],n,ke.index(da[n]),be,ti) if da[n] in ke and be else (None,None)
        ra.append(x if x[0] else None)
    return ra


def ghi_ritual(rt,rows):
    """Một dòng nhật ký cho trạng thái đường Ritual hiện tại, hoặc None khi game chưa ghi thưởng nào."""
    chu_=rt.get("chu") or {}
    ds=[dict(loai="da" if i<len(rt["da"]) else "cho",xy=list(o),chu=chu_.get(tuple(o),"")) for i,o in enumerate([*rt["da"],*rt["cho"]])]
    if not any(x["chu"] for x in ds):
        return
    for x,y in zip(ds,doan_da(rt,rows)):
        x["doan"]=[z for z in y if z] if y else []
        x["dung"]=all(z.casefold() in x["chu"].casefold() for z in x["doan"]) if x["doan"] and x["chu"] else None
    return dict(line=rt["line"],con=rt["con"],map=ds)


TRAN = 8192


def tuyen_ritual(rt,nodes,rows,trong,loc="",dung=lambda:False):
    """Liệt kê mọi đường Ritual, cộng trọng số rồi xếp giảm dần. Trả (các đường, có bị cắt không)."""
    if not rt or not rt["che"]:
        return [],False
    chan=chan_ritual(nodes)
    da=rt["da"]
    if da:
        dau=[da[-1]]
    else:
        dau=sorted(tuple(t["xy"]) for t in nodes if t["tt"]=="Mở" and tuple(t["xy"]) not in chan)
        if rt["cho"]:
            dau=[o for o in dau if o in rt["cho"]]
    be,bang=be_ritual(rows,rt["stat"]),rt["bang"]
    goc=len(da) or 1
    sau=max(0,du_kien(rt)-goc)
    if not dau or not be or not sau:
        return [],False
    ti=so_ritual(rt["stat"])[1]
    nho,ra,moi=({},[],max(32,TRAN//len(dau)))
    cat=[False]

    def mod(n,i):
        if (n,i) not in nho:
            nho[n,i]=tuple(x and nhan_ngan(x) for x in hai_mod(rt["line"],n,i,be,ti))
        return nho[n,i]

    def di(o,path,mods,qua,den):
        if dung():
            return
        if len(mods)>=sau:
            if len(ra)>=min(TRAN,den):
                cat[0]=True
            else:
                ra.append((list(path),list(mods)))
            return
        for i,b in enumerate(sorted(c for c in bang.get(o,()) if c not in qua)):
            if len(ra)>=min(TRAN,den):
                cat[0]=True
                return
            m=b not in chan and mod(goc+len(mods),i)
            if m and m[0]:
                di(b,path+[b],mods+[m],qua|{b},den)
    for o in dau:
        di(o,[o],[],frozenset(da or [o]),len(ra)+moi)
        if len(ra)>=TRAN:
            break
    return xep_tuyen(ra,trong,loc),cat[0]


def xep_tuyen(ds,trong,loc=""):
    tu=tu_khoa(loc)
    ra=[]
    for path,mods in ds:
        ten=[x for m in mods for x in m if x]+(["[2 mods]"] if any(m[1] for m in mods) else [])
        if all(any(k in t.casefold() for t in ten) for k in tu):
            ra.append((sum(trong.get(t,0) for m in mods for t in m if t),path,mods))
    return sorted(ra,key=lambda x:(-x[0],x[1]))


# ---- trạm tuyển quân
def tuyen_quan(nodes,d,cfg):
    """Nhãn theo ô, các ô mong muốn, và bảng gộp theo tên quân."""
    linh={x["row"]:x for x in d["conquerors"]["troops"]}
    dong={x["row"]:x for x in d["conquerors"]["recruits"]}
    nhan,muon,nhom={},set(),{}
    for t in nodes:
        if not (t["ma"].startswith("Conquerors") and "Recruit" in t["ma"]):
            continue
        r=dong.get(t.get("quan"))
        q=r and linh.get(r["troop"])
        so=next((v for k,v in t.get("stat",()) if k==29036),0)
        o=tuple(t["xy"])
        if q:
            nhan[o]=q["name"]+(" ×"+f"{so:,}".replace(",",".") if so>0 else "")
            if q["id"] in cfg["muon"] and t["tt"]!="Xong":
                muon.add(o)
        if cfg["tuyen_mo"] and t["tt"]!="Mở":
            continue
        nhom.setdefault(q["name"] if q else "?",[]).append(dict(xy=o,tt=t["tt"],quan=q,so=so,gia=r["cost"] if r else 0))
    return nhan,muon,nhom


# ---- gộp mọi thứ cần vẽ
def chuan_bi(a,cfg,d,chuot=None,chon=()):
    """Tính nền cho một lần đọc. Giữ riêng trong a["ve"], không lẫn vào dữ liệu xuất ra."""
    ds={tuple(t["xy"]):t for t in a["nodes"]}
    g,truoc,nguon=mang(a)
    rt=a.get("ritual")
    nhan,muon,nhom=tuyen_quan(a["nodes"],d,cfg)
    dich=d.get("dich",{}).get(cfg["ngon"],{})
    for t in a["nodes"]:
        if t.get("thuong"): t["gia_ho"]=gia_thuong(t["thuong"],d.get("gia") or {"divine orb":1})
        t["diem"]=cfg["diem_rieng"].get(t["ten"],d["mapratings"].get(t["ten"]))
        t["dich"]=[dich[x] for x in (t["ten"],*t["nd"]) if x in dich]
    du={}
    if cfg["ritual"] and rt and rt["che"]:
        dau=next((o for o,t in ds.items() if chuot and t["tt"]=="Mở" and abs(t["x"]-chuot[0])*2<t["w"] and abs(t["y"]-chuot[1])*2<t["h"]),None)
        du=du_doan(rt,a["nodes"],d["ritualmods"]["rows"],dau)
    a["du_doan"]=du
    if {FALLEN.casefold(),HO_THUONG.casefold()}&set(tu_khoa(cfg["tim"])) and phan_bat(cfg,"Chỉ đường"):
        cfg=dict(cfg,duong=True,muiten=True,muiten_xa=0)
    buoc=[]
    xem=xet(a,cfg,d,nhan if cfg["tuyen"] else {},muon,buoc)
    a["bao_loc"]=""
    if buoc and not any(x["ly"] for x in xem):
        a["bao_loc"]="Đã ẩn %d đích xa hơn %d bước · Chỉ đường → Hiện tất cả"%(len(buoc),cfg["tam_map"])
    rieng=bool(rt and rt["che"] and (cfg["ritual"] or cfg["ritual_bang"]))
    if rieng:                                             # đang chọn đường Ritual thì nhường chỗ cho thưởng
        xem=[x for x in xem if tuple(x["t"]["xy"]) in du]
    vu=vung(a,cfg["vung_it"]) if cfg["vung"] and not rieng and 0<=nac_phong(a.get("zoom") or 0)<=cfg["vung_nac"] else []
    map_nhom={m.casefold():n for n in cfg["nhom_map"][::-1] for m in n["map"]}
    if vu:
        an={i for v in vu for i in v["map"]}
        an={tuple(a["nodes"][i]["xy"]) for i in an}
        xem=[x for x in xem if x["noi"] or x["t"].get("bug") and cfg["hideout_bug"] or tuple(x["t"]["xy"]) not in an or x["ten"].casefold() in map_nhom]
    w,h=a["wh"]
    them=[]
    for o,m,*ng in chon:                                      # đích bấm chọn trong bảng Hideout, Tuyển quân
        p=duong(tuple(o),truoc,nguon)
        if tuple(o) in ds and not an_ho_xa(a,ds[tuple(o)],cfg) and ds[tuple(o)]["tt"]!="Xong" and (not cfg["tam_map"] or p and len(p)-1<=cfg["tam_map"]):
            ng=(ng or ["muc"])[0]
            them.append((tuple(o),cfg["mau_chon"] if ng=="tim" else cfg["kieu"]["dg_"+ng]["mau"] or m,p,ng))
    hien={(x[0]>>4,x[1]>>4) for x in a.get("tau",()) if x[2]}
    suong={}
    for x in a.get("tau",()):
        k=x[0]>>4,x[1]>>4
        if k not in hien and tuple(x[:2]) in ds:
            suong.setdefault(k,tuple(x[:2]))
    dich_mui=[x for x in xem if x["ly"]] if cfg["muiten"] and not rieng else []
    bam={tuple(o) for o,_,*ng in chon if (ng or ["muc"])[0]=="tim"}
    dich_mui=[dict(x,bam=True,ly=(cfg["mau_chon"],*x["ly"][1:])) if tuple(x["t"]["xy"]) in bam else x for x in dich_mui]
    if phan_bat(cfg,"Chỉ đường") and not rieng:               # map đã thấy mà game chưa nạp: chỉ có mũi tên, chưa biết số bước
        for t in sorted(nho_khop(a,cfg),key=lambda t:(t.get("buoc",-1)<0,t.get("buoc",-1)))[:40]:
            o,fa=tuple(t["xy"]),chi_tim(cfg,FALLEN)
            if t["huong"] and (o in bam or cfg["muiten"] and (fa or cfg["tim_duong"])):
                ng="muc" if fa else "tim"
                dich_mui.append(dict(t=t,ten=t["ten"],bam=o in bam,ly=(cfg["mau_chon"] if o in bam else cfg["kieu"]["dg_"+ng]["mau"] or ("#ffce59" if fa else mau_ten(t,tu_khoa(cfg["tim"]),"#ffffff")),"Fallen Skies" if fa else "Tìm map",0,ng),noi=True,buoc=max(0,t.get("buoc",-1)),di=None))
    xa_mui=0 if cfg["tam_map"] else cfg["muiten_xa"]
    a["ve"]=dict(ds=ds,xem=xem,du=du,rieng=rieng,vung=vu,map_nhom=map_nhom,dich_mui=dich_mui,xa_mui=xa_mui,mui=mui_ten(dich_mui,w,h,xa_mui),
        them=them,bam=bam,suong=suong,dich=dich,nhom_quan=nhom,muon=muon)
    return a["ve"]


# ---- thế trận ba phe
PHE = (("Ezomyte","#4fa3d9","River Keep"),("Maraketh","#e39e3d","Desert Rampart"),("Karui","#db4545","Island Stronghold"))


def tom_phe(j):
    """Gộp danh sách lâu đài của GGG thành số theo phe. Bỏ tên tài khoản."""
    phe,trang,cong={},0,0
    for x in j["data"]:
        k=x.get("faction")
        if not k: continue
        p=phe.setdefault(str(k)[:30],[0,0,0.0])
        p[0]+=1
        p[1]+=int(x.get("commanders") or 0)
        p[2]+=float(x.get("relative_strength") or 0)
        co=x.get("flags")
        for f in [f for f,v in co.items() if v not in (None,False)] if isinstance(co,dict) else ():
            f=str(f).lower()
            if "blood" in f or "moon" in f: trang+=1
            elif "attack" in f or "siege" in f: cong+=1
    return dict(phe=phe,trang=trang,cong=cong,luc=str((j.get("meta") or {}).get("last_update") or "")[:30])


def dong_phe(p):
    """[(phe, màu, lâu đài, số, phần trăm)] và các số chung."""
    tong=sum(v[0] for v in p["phe"].values())
    ra=[(t,m,l,p["phe"].get(t,[0])[0],100*p["phe"].get(t,[0])[0]/tong if tong else 0) for t,m,l in PHE]
    return ra,dict(tong=tong,tuong=sum(v[1] for v in p["phe"].values()),suc=100*sum(v[2] for v in p["phe"].values())/tong if tong else 0)


def xuat_duoc(a):
    """Bản ghi để gửi đi: bỏ phần tính thêm và tên chủ hideout."""
    r={k:v for k,v in a.items() if k not in ("ve","mang","du_doan","bug_ho","nho")}
    r["nodes"]=[{k:v for k,v in t.items() if k not in ("chu","dich","gia_ho")} for t in a["nodes"]]
    if r.get("ritual"):
        r["ritual"]=dict({k:v for k,v in r["ritual"].items() if k!="chu"},bang=[[*k,v] for k,v in r["ritual"]["bang"].items()])
    return r


def nhap(a):
    """Đọc lại bản ghi."""
    rt=a.get("ritual")
    if rt:
        o=lambda ds:[tuple(x) for x in ds]
        a["ritual"]=dict(rt,bang={(x,y):o(v) for x,y,v in rt["bang"]},da=o(rt["da"]),cho=o(rt["cho"]),stat={int(k):v for k,v in rt["stat"].items()})
    for t in a["nodes"]:
        t["xy"]=tuple(t["xy"])
    a["bug_ho"]=hideout_bug(a)
    return a
