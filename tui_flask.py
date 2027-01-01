"""Auto Flask: đọc bình, hiệu ứng, quái ở gần và quyết định lúc nào nên bấm phím.

Chỉ đọc bộ nhớ, không gửi phím: phím do AutoFlask trong overlay.py gửi. File này không dùng tkinter.
Mốc lấy từ GameOffsets của bản GameHelper đi kèm trên máy, CHƯA xác minh với game đang chạy.
Game cập nhật làm lệch mốc thì sửa ở MOC. Cách tìm lại: so với GameOffsets của bản GameHelper mới.
"""
import math, struct, threading, time

MOC = {
    # từ InGameState
    "khu": 656, "the_gioi": 808, "khu_chi_tiet": 152, "khu_dong": 168, "khu_thi_tran": 20,
    # từ AreaInstance
    "nhan_vat": 1512, "may_chu": 1480, "doi_tuong": 1872,
    # bình: ServerData > dữ liệu nhân vật > túi 12 > ô > món
    "may_chu_nv": 72, "ds_tui": 800, "tui_binh": 12, "tui_co": 336, "tui_mon": 368,
    "charge": 24, "charge_goc": 16, "charge_goc_so": 24,
    "mod": 184, "mod_so": 24, "mod_dong": 40,
    # thành phần của đối tượng
    "id": 136, "es": 584, "hieu_ung": 352, "loai_hieu_ung": 103, "do_hiem": 324, "phe": 480, "mau": 480, "vi_tri": 312,
    "stat_mon": 352, "stat_hieu_ung": 456, "stat_ds": 248,
}
STAT_CHARGE = 765                 # flask_charges_used_positive_percentage
STAT_BAT_TU = (17884, 136)        # cannot_be_damaged, base_cannot_be_damaged
LOAI_BINH = 4                     # loại hiệu ứng do bình tạo ra
TY_LE_O = .092                    # khoảng cách thế giới ra ô

NHOM_XAU = {
    "Bleeding": ("bleeding", "puncture", "puncture_moving", "physical_damage_and_bleed"),
    "Corrupted Blood": ("corrupted_blood", "corrupted_blood_rain"),
    "Frozen": ("frozen", "cold_damage_and_freeze"),
    "Chilled": ("chilled", "ground_ice_chill", "chilling_bond_in_beam", "yugul_pool_chilled"),
    "Poisoned": ("poison", "viper_strike_orb", "ground_desecration", "caustic_cloud", "chaos_bond_in_beam"),
    "Burning": ("ground_fire_burn", "ignited", "searing_bond_in_beam", "fire_damage_and_ignite", "righteous_fire_aura", "demon_righteous_fire_aura"),
    "Shocked": ("shocked", "ground_lightning_shock", "seawitch_lightning_beam", "lightning_damage_and_shock"),
    "Cursed": ("curse_temporal_chains", "curse_elemental_weakness", "curse_cold_weakness", "curse_lightning_weakness", "curse_chaos_weakness", "curse_fire_weakness",
               "curse_newpunishment", "curse_enfeeble", "curse_vulnerability", "curse_warlords_mark", "curse_assassins_mark"),
    "Exposed": ("reduced_cold_resistance_from_skill", "reduced_fire_resistance_from_skill", "reduced_lightning_resistance_from_skill"),
}

# Các điều kiện của luật. Mỗi tham số: (khóa, kiểu, mặc định, giới hạn, chữ đi sau).
# Kiểu "chon" lưu số thứ tự trong danh sách; "so" là số nguyên, "thuc" là số lẻ, "chu" là tên hiệu ứng.
DIEU_KIEN = {
    "chi_so": ("Chỉ số", (("cs", "chon", 0, ("Life", "Mana", "Energy Shield"), ""), ("so", "chon", 0, ("≤", "≥"), ""), ("muc", "so", 50, (0, 100), "%"))),
    "charge": ("Bình đủ charge", (("o", "chon", 0, ("Life", "Mana"), ""),)),
    "tac_dung": ("Tác dụng bình", (("o", "chon", 0, ("Life", "Mana"), ""), ("co", "chon", 0, ("không có", "đang có"), ""))),
    "hieu_ung": ("Hiệu ứng", (("co", "chon", 1, ("không có", "có"), ""), ("ten", "chu", "", 80, ""), ("chong", "so", 1, (1, 999), "chồng"))),
    "sap_het": ("Hiệu ứng sắp hết", (("ten", "chu", "", 80, "còn"), ("giay", "thuc", 1.0, (.1, 60), "giây"))),
    "xau": ("Đang bị", (("nhom", "chon", 0, tuple(NHOM_XAU), ""),)),
    "quai": ("Quái ở gần", (("so", "so", 1, (1, 50), "con"), ("do", "chon", 0, ("mọi loại", "từ Magic", "từ Rare", "chỉ Boss"), ""), ("r", "so", 70, (10, 150), "ô"))),
}
SO_LUAT, SO_DK = 10, 6
BINH_GOC = {"life": (75, "1"), "mana": (30, "2")}


# ---------- cài đặt ----------

def so(v, goc, a, b, nguyen=True):
    """Số trong khoảng, sai thì trả về mặc định."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not a <= v <= b or nguyen and v != int(v):
        return goc
    return int(v) if nguyen else round(float(v), 2)


def phim_dung(v):
    return isinstance(v, str) and len(v) == 1 and v.isascii() and v.isalnum()


def doc_dk(q):
    """Một điều kiện hợp lệ, hoặc None."""
    if not isinstance(q, dict) or not isinstance(q.get("loai"), str) or q["loai"] not in DIEU_KIEN:
        return None
    r = {"loai": q["loai"], "giu": so(q.get("giu", 0), None, 0, 5, False)}
    for k, kieu, goc, han, _ in DIEU_KIEN[q["loai"]][1]:
        v = q.get(k, goc)
        if kieu == "chu":
            r[k] = v.strip().lower()[:han] if isinstance(v, str) else None
        elif kieu == "chon":
            r[k] = so(v, None, 0, len(han) - 1)
        else:
            r[k] = so(v, None, *han, kieu == "so")
    return None if None in r.values() else r


def cau_hinh(q=None):
    """Luôn trả đủ khóa với giá trị dùng được, dữ liệu vào là gì cũng được."""
    q = q if isinstance(q, dict) else {}
    co = lambda d, k, goc: d[k] if isinstance(d.get(k), bool) else goc
    r = {k: co(q, k, goc) for k, goc in (("chay", True), ("thu", False), ("hideout", False), ("tu_bat", False))}
    r["binh"] = {}
    ds = q.get("binh") if isinstance(q.get("binh"), dict) else {}
    for ma, (nguong, phim) in BINH_GOC.items():
        b = ds.get(ma) if isinstance(ds.get(ma), dict) else {}
        r["binh"][ma] = {"bat": co(b, "bat", False), "nguong": so(b.get("nguong"), nguong, 1, 99), "phim": b["phim"].upper() if phim_dung(b.get("phim")) else phim,
                         "cho": so(b.get("cho"), 500, 100, 60000), "xet_charge": co(b, "xet_charge", True), "xet_tac_dung": co(b, "xet_tac_dung", True),
                         "giu_lai": so(b.get("giu_lai"), 0, 0, 200)}
    r["luat"] = []
    for l in (q["luat"] if isinstance(q.get("luat"), list) else [])[:SO_LUAT]:
        if not isinstance(l, dict):
            continue
        vao = l["dk"] if isinstance(l.get("dk"), list) else []
        dk = [d for d in map(doc_dk, vao[:SO_DK]) if d]
        du = len(dk) == len(vao) and phim_dung(l.get("phim"))      # mất một điều kiện là luật dễ bấm hơn ý người dùng, nên tắt luật
        r["luat"].append({"ten": (l["ten"].strip()[:30] if isinstance(l.get("ten"), str) else "") or "Luật", "phim": l["phim"].upper() if phim_dung(l.get("phim")) else "",
                          "nghi": so(l.get("nghi"), 1.0, .1, 60, False), "bat": co(l, "bat", False) and du and bool(dk), "dk": dk})
    return r


def tat_het(cfg):
    """Cài đặt lúc mới mở overlay khi không chọn tự bật lại."""
    for b in list(cfg["binh"].values()) + cfg["luat"]:
        b["bat"] = False
    return cfg


def canh_bao(luat, cfg):
    """Điều nên sửa ở một luật, hoặc chuỗi rỗng."""
    if not luat["dk"]:
        return "Luật chưa có điều kiện nên sẽ không chạy."
    if any(d["loai"] in ("hieu_ung", "sap_het") and not d["ten"] for d in luat["dk"]):
        return "Có điều kiện chưa điền tên hiệu ứng nên luật sẽ không chạy."
    for o, (ma, b) in enumerate(cfg["binh"].items()):
        if luat["phim"] == b["phim"]:
            du = any(d["loai"] == "charge" and d["o"] == o for d in luat["dk"])
            het = any(d["loai"] == "tac_dung" and d["o"] == o and d["co"] == 0 for d in luat["dk"])
            if not (du and het):
                return "Phím %s là của bình %s: nên thêm \"Bình đủ charge\" và \"Tác dụng bình: không có\"." % (b["phim"], ma.capitalize())
    return ""


# ---------- quyết định ----------

def charge_moi_lan(goc, tang, mods):
    """goc: charge mỗi lần trên bình; tang: giá trị stat 765; mods: các phần trăm của mod flaskchargesused."""
    he_so = (100 + tang) / 100
    for v in mods:
        he_so *= (100 + v) / 100
    return int(goc * he_so + 1e-4)


def nen_uong(b, tt, gio):
    """b: cài đặt một bình. tt: trạng thái vừa đọc, None ở mục nào là không đọc được mục đó."""
    if not b["bat"]:
        return False, "Bình đang tắt"
    muc = tt["muc"]
    if muc is None or muc > b["nguong"]:
        return False, "Chưa tới ngưỡng"
    if gio < b["lan_bam"] + b["cho"] / 1000:
        return False, "Đang chờ delay"
    if b["xet_tac_dung"] and tt["dang_co"]:
        return False, "Bình đang có tác dụng"
    if b["xet_charge"] and tt["charge"] is not None and tt["moi_lan"]:
        if tt["charge"] - tt["moi_lan"] < b["giu_lai"]:
            return False, "Không đủ charge"
    return True, ""


class SoatPhim:
    """Bấm 3 lần mà bình không đổi gì thì chắc đặt sai phím: dừng bình đó."""
    def __init__(self):
        self.lan, self.luc, self.charge, self.hong = 0, 0, None, False

    def xem(self, charge, dang_co, gio):
        """Gọi mỗi vòng. Trả về lý do phải chờ, hoặc chuỗi rỗng."""
        if self.hong:
            return "Kiểm tra lại phím của bình"
        if charge is None or dang_co or self.charge is not None and charge < self.charge:
            self.lan = 0
        self.charge = charge
        if self.lan < 3:
            return ""
        if gio < self.luc + 1:
            return "Đang xem bình có nhận phím không"
        self.hong = True
        return "Kiểm tra lại phím của bình"

    def bam(self, gio):
        self.lan, self.luc = self.lan + 1, gio


def dung_dk(d, tt):
    """Một điều kiện có đúng lúc này không. Không đọc được dữ liệu thì coi là sai."""
    loai = d["loai"]
    if loai == "chi_so":
        v = tt[("hp", "mana", "es")[d["cs"]]]
        return v is not None and (v <= d["muc"] if d["so"] == 0 else v >= d["muc"])
    if loai in ("charge", "tac_dung"):
        b = tt["binh"][d["o"]]
        if b is None or b["trong"]:
            return False
        if loai == "charge":
            return b["charge"] is not None and bool(b["moi_lan"]) and b["charge"] >= b["moi_lan"]
        return b["dang_co"] is not None and b["dang_co"] == bool(d["co"])
    if loai == "quai":
        ds = tt.get("quai")
        return ds is not None and sum(r <= d["r"] and do >= d["do"] for r, do in ds) >= d["so"]
    hu = tt["hieu_ung"]
    if hu is None:
        return False
    if loai == "xau":
        return any(k in hu for k in NHOM_XAU[tuple(NHOM_XAU)[d["nhom"]]])
    if not d["ten"]:
        return False
    co = hu.get(d["ten"])
    if loai == "sap_het":
        return co is not None and co[0] <= d["giay"]
    return (co is not None and co[1] >= d["chong"]) == bool(d["co"])


class ChayLuat:
    """Nhớ mỗi điều kiện đã đúng từ lúc nào, để xét "đúng liên tục trong N giây"."""
    def __init__(self, n=0):
        self.tu = {}
        self.lan_bam = [-math.inf] * n

    def quen(self):
        self.tu.clear()

    def xet(self, i, luat, tt, gio):
        """Danh sách đúng/sai của từng điều kiện."""
        ra = []
        for j, d in enumerate(luat["dk"]):
            if not dung_dk(d, tt):
                self.tu.pop((i, j), None)
                ra.append(False)
            else:
                ra.append(gio - self.tu.setdefault((i, j), gio) >= d["giu"])
        return ra

    def nen_bam(self, i, luat, kq, gio):
        return luat["bat"] and bool(kq) and all(kq) and gio >= self.lan_bam[i] + luat["nghi"]


# ---------- đọc bộ nhớ ----------

def vec(c, dia_chi, co, toi_da):
    """Nội dung một vector: ba con trỏ đầu, cuối, hết chỗ."""
    dau, cuoi = struct.unpack("<QQ", c.doc(dia_chi, 16))
    dai = cuoi - dau
    if dai < 0 or dai % co or dai > co * toi_da or dai and not dau:
        raise OSError("Danh sách chưa hợp lệ")
    return c.doc(dau, dai) if dai else b""


def chu(c, dia_chi):
    """Chuỗi UTF-16 kết thúc bằng 0. Sát cuối vùng nhớ thì đọc ngắn lại."""
    for n in (160, 64, 24):
        try:
            t = c.doc(dia_chi, n).decode("utf-16le", "ignore")
        except OSError:
            continue
        t = t.split("\0")[0]
        if t and t.isprintable():
            return t
        break
    raise OSError("Tên chưa hợp lệ")


def thanh_phan(c, e):
    """Tên thành phần ra địa chỉ, cùng cách với QuetVung.thanh_phan trong tui_may.py."""
    bang = c.ptr(c.ptr(e + 8) + 40)
    ten, ds = vec(c, bang + 40, 16, 256), vec(c, e + 16, 8, 256)
    return {c.doc(t, 32).split(b"\0")[0]: struct.unpack_from("<Q", ds, i * 8)[0]
            for t, i in struct.iter_unpack("<Qi4x", ten) if 0 <= i < len(ds) // 8}


def doc_stat(c, stats, moc, can):
    """Giá trị của vài stat trong một danh sách của thành phần Stats."""
    p = c.ptr(stats + MOC[moc])
    if not p:
        return {}
    return {k: v for k, v in struct.iter_unpack("<ii", vec(c, p + MOC["stat_ds"], 8, 4096)) if k in can}


class DocFlask:
    """Đọc mọi thứ Auto Flask cần. c là ChiSo của overlay.py."""
    GIU = .5          # đọc hụt một nhịp thì dùng số vừa đọc trước đó, tối đa chừng này giây

    def __init__(self, c):
        self.c = c
        self.nv, self.tp = 0, {}
        self.ten_hu = {}
        self.gia = {}         # món > (lúc tính, charge mỗi lần)
        self.cu = {}
        self.ten_khu = {}

    def thu(self, muc, ham, gio, thieu):
        """Đọc một mục. Hỏng thì lấy số cũ còn mới, không thì None và ghi tên mục vào thieu."""
        try:
            v = ham()
        except (OSError, struct.error, KeyError):
            luc, v = self.cu.get(muc, (-math.inf, None))
            if gio - luc > self.GIU:
                thieu.append(muc)
                return None
            return v
        self.cu[muc] = gio, v
        return v

    def doc(self, gio):
        """Trạng thái lúc này, hoặc None khi chưa vào game, đang chat hoặc nhân vật đã chết."""
        c = self.c
        hp, mana = c.lay()
        if hp is None:
            self.cu.clear()
            return None
        game = c.ptr(c.ptr(c.goc) + 144)
        khu = c.ptr(game + MOC["khu"])
        nv = c.nhan_vat
        if c.ptr(khu + MOC["nhan_vat"]) != nv:
            return None
        thieu = []
        if nv != self.nv or not self.tp or c.ptr(self.tp[b"Life"] + 8) != nv:
            self.tp, self.nv = {}, nv
            self.cu.clear()
            self.gia.clear()
            tp = thanh_phan(c, nv)
            if not tp.get(b"Life"):
                raise OSError("Chưa thấy nhân vật")
            self.tp = tp
        r = {"hp": hp, "mana": mana, "thieu": thieu, "quai": None}
        r["es"] = self.thu("Energy Shield", lambda: c.ty_le(c.doc(c.life + MOC["es"], 52), 0), gio, thieu)
        hu = self.thu("hiệu ứng", lambda: self.hieu_ung(nv), gio, thieu)
        r["hieu_ung"], co = hu if hu else (None, None)
        binh = self.thu("bình", lambda: self.binh(khu, gio, thieu), gio, thieu) or [None, None]
        r["binh_co"] = co
        r["binh"] = [{**b, "dang_co": None if co is None else o in co} if b else None for o, b in enumerate(binh)]
        r["noi"] = self.thu("tên khu", lambda: self.noi(game), gio, thieu)
        return r

    def noi(self, game):
        """"tran" là thị trấn, "hideout", hoặc "" là chỗ đánh quái."""
        c = self.c
        dong = c.ptr(c.ptr(c.ptr(game + MOC["the_gioi"]) + MOC["khu_chi_tiet"]) + MOC["khu_dong"])
        if dong not in self.ten_khu:
            ma = chu(c, c.ptr(dong)).lower()
            tran = c.doc(dong + MOC["khu_thi_tran"], 1) != b"\0"
            self.ten_khu[dong] = "hideout" if "hideout" in ma and "map" not in ma else "tran" if tran else ""
        return self.ten_khu[dong]

    def hieu_ung(self, nv):
        """({tên: (giây còn lại, số chồng)}, {ô bình đang có tác dụng})."""
        c = self.c
        minh = struct.unpack("<I", c.doc(nv + MOC["id"], 4))[0]
        ra, binh = {}, set()
        for (p,) in struct.iter_unpack("<Q", vec(c, self.tp[b"Buffs"] + MOC["hieu_ung"], 8, 256)):
            if not p:
                continue
            dn, con, nguon, chong, o = struct.unpack("<8xQ12xf8xI20xhh", c.doc(p, 68))
            if not dn:
                continue
            if dn not in self.ten_hu:
                if len(self.ten_hu) > 3000:
                    self.ten_hu.clear()
                self.ten_hu[dn] = chu(c, c.ptr(dn)).lower(), c.doc(dn + MOC["loai_hieu_ung"], 1)[0]
            ten, loai = self.ten_hu[dn]
            con = math.inf if math.isnan(con) else con
            cu = ra.get(ten, (0, 0))
            ra[ten] = max(cu[0], con), max(cu[1], chong, 1)
            if loai == LOAI_BINH and nguon == minh and 0 <= o < 5:
                binh.add(o)
        return ra, binh

    def binh(self, khu, gio, thieu):
        """Hai ô bình đầu: Life rồi Mana."""
        c = self.c
        sd = struct.unpack_from("<Q", vec(c, c.ptr(khu + MOC["may_chu"]) + MOC["may_chu_nv"], 8, 64))[0]
        tui = next((p for ma, p in struct.iter_unpack("<i4xQ8x", vec(c, sd + MOC["ds_tui"], 24, 256)) if ma == MOC["tui_binh"]), 0)
        if not tui:
            raise OSError("Chưa thấy túi bình")
        rong, cao = struct.unpack("<ii", c.doc(tui + MOC["tui_co"], 8))
        o = vec(c, tui + MOC["tui_mon"], 8, 60)
        if not (2 <= rong <= 12 and 1 <= cao <= 5 and len(o) == rong * cao * 8):
            raise OSError("Túi bình chưa hợp lệ")
        return [self.thu("charge bình " + ten, lambda p=p: self.mot_binh(p, gio), gio, thieu) if p else {"trong": True, "charge": None, "moi_lan": None}
                for ten, p in zip(("Life", "Mana"), struct.unpack_from("<QQ", o))]

    def mot_binh(self, p, gio):
        c = self.c
        mon = c.ptr(p)
        tp = self.gia[mon][2] if mon in self.gia else thanh_phan(c, mon)
        ch = tp[b"Charges"]
        if c.ptr(ch + 8) != mon:
            self.gia.pop(mon, None)
            raise OSError("Bình vừa đổi")
        co = struct.unpack("<i", c.doc(ch + MOC["charge"], 4))[0]
        if mon not in self.gia or gio - self.gia[mon][0] >= 5:
            if len(self.gia) > 20:
                self.gia.clear()
            self.gia[mon] = gio, self.moi_lan(tp), tp
        moi = self.gia[mon][1]
        if not 0 <= co <= 10000 or not 0 < moi <= 10000:
            raise OSError("Charge chưa hợp lệ")
        return {"trong": False, "charge": co, "moi_lan": moi}

    def moi_lan(self, tp):
        c = self.c
        goc = struct.unpack("<i", c.doc(c.ptr(tp[b"Charges"] + MOC["charge_goc"]) + MOC["charge_goc_so"], 4))[0]
        mods = []
        if tp.get(b"Mods"):
            m = vec(c, tp[b"Mods"] + MOC["mod"], 64, 32)
            for i in range(0, len(m), 64):
                so_mod, dong = struct.unpack_from("<i", m, i + MOC["mod_so"])[0], struct.unpack_from("<Q", m, i + MOC["mod_dong"])[0]
                if dong and "flaskchargesused" in chu(c, c.ptr(dong)).lower():
                    mods.append(so_mod)
        tang = doc_stat(c, self.tp[b"Stats"], "stat_mon", (STAT_CHARGE,)).get(STAT_CHARGE, 0) if self.tp.get(b"Stats") else 0
        return charge_moi_lan(goc, tang, mods)


class QuetQuai:
    """Quái còn sống, không phải đồng minh, đánh được, trong 150 ô quanh nhân vật."""
    XA = 150

    def __init__(self, c):
        self.c, self.cache, self.khoa = c, {}, None

    def doi_tuong(self, e):
        c = self.c
        t = c.ptr(e + 8) + 8
        ten = c.doc(c.ptr(t), min(160, c.ptr(t + 16)) * 2).decode("utf-16le", "ignore")
        if not ten.startswith("Metadata/Monsters/"):
            return None
        tp = thanh_phan(c, e)
        if not tp.get(b"Render") or not tp.get(b"Life"):
            return None
        do = struct.unpack("<i", c.doc(tp[b"ObjectMagicProperties"] + MOC["do_hiem"], 4))[0] if tp.get(b"ObjectMagicProperties") else 0
        return tp, do if 0 <= do <= 3 else 0

    def cho(self, render):
        return struct.unpack("<ff", self.c.doc(render + MOC["vi_tri"], 8))

    def danh_duoc(self, tp):
        if not tp.get(b"Stats"):
            return True
        return not any(any(doc_stat(self.c, tp[b"Stats"], m, STAT_BAT_TU).values()) for m in ("stat_mon", "stat_hieu_ung"))

    def quet(self):
        """[(khoảng cách theo ô, độ hiếm 0 tới 3)]"""
        c = self.c
        g = c.ptr(c.goc)
        game = c.ptr(g + 144)
        cuoi = c.ptr(g + 24)
        if not game or c.ptr(cuoi - 16) != game:
            raise OSError("Đang chuyển khu")
        a = c.ptr(game + MOC["khu"])
        nv = c.ptr(a + MOC["nhan_vat"])
        if self.khoa != (a, nv):
            self.cache = {}
            self.render = thanh_phan(c, nv)[b"Render"]
            self.khoa = a, nv
        x, y = self.cho(self.render)
        h, n = struct.unpack("<QI", c.doc(a + MOC["doi_tuong"], 12))
        if not 0 < n <= 8192:
            raise OSError("Chưa có đối tượng")
        todo, seen, moi, ra = [c.ptr(h + 8)], {h}, {}, []
        while todo and len(seen) <= n + 8:
            p = todo.pop()
            if p in seen:
                continue
            seen.add(p)
            try:
                l, r, i, e = struct.unpack("<Q8xQ8xI4xQ", c.doc(p, 48))
                todo.extend((l, r))
                if not e or e == nv:
                    continue
                k = i, e
                obj = moi[k] = self.cache[k] if k in self.cache else self.doi_tuong(e)
                if not obj:
                    continue
                tp, do = obj
                u, v = self.cho(tp[b"Render"])
                xa = math.hypot(u - x, v - y) * TY_LE_O
                if not xa <= self.XA or struct.unpack("<i", c.doc(tp[b"Life"] + MOC["mau"], 4))[0] <= 0:
                    continue
                if tp.get(b"Positioned") and c.doc(tp[b"Positioned"] + MOC["phe"], 1) == b"\x01":
                    continue
                if self.danh_duoc(tp):
                    ra.append((xa, do))
            except (OSError, KeyError, struct.error):
                continue
        self.cache = moi
        return ra


class LuongQuai:
    """Quét quái ở luồng riêng, 5 lần mỗi giây. mo() tạo một ChiSo riêng cho luồng này."""
    def __init__(self, mo):
        self.mo, self.dung, self.ket = mo, threading.Event(), (-math.inf, None)
        threading.Thread(target=self.chay, daemon=True).start()

    def chay(self):
        c = None
        try:
            while not self.dung.is_set():
                try:
                    if c is None:
                        c = self.mo()
                        bo = QuetQuai(c)
                    ds = bo.quet()
                    self.ket = time.monotonic(), ds
                except (OSError, KeyError, struct.error):
                    if c is None:
                        self.dung.wait(2)
                self.dung.wait(.2)
        finally:
            if c:
                c.dong()

    def lay(self, gio):
        luc, ds = self.ket
        return ds if gio - luc <= .6 else None

    def tat(self):
        self.dung.set()
