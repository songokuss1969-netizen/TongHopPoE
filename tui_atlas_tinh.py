"""Biến dữ liệu thô thành nhãn, không phụ thuộc game hoặc giao diện."""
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

