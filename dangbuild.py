"""Đăng build: đọc mã Path of Building PoE2, giữ bài viết build trong thư mục dang_build, mỗi bài một file.
Mã và bài có thể do người khác gửi, nên mọi thứ đều lọc lại ở đây trước khi lưu hoặc hiện.
Chỉ gửi lên mạng khi người dùng bấm đăng cho mọi người, và chỉ gửi đúng bài đó."""
import base64, json, os, re, secrets, threading, time, urllib.error, urllib.parse, urllib.request, zlib
import xml.etree.ElementTree as ET

import bantin

MAY_CHU = os.environ.get("FLIP_MAY_CHU", "")      # địa chỉ máy chủ bài cộng đồng, mã ở may_chu_build.js. Trống thì trang chỉ hiện bài trên máy
KHOA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dang_khoa.json")      # khóa riêng của máy này, để sửa và gỡ bài của mình
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dang_build")
TRAN_XML = 12_000_000            # mã nén nhỏ có thể bung ra rất lớn
TRAN_GUI = 2_500_000             # một lần gửi lên: bài nhiều bản, kèm mã
_khoa = threading.Lock()
SO = ("FullDPS", "CombinedDPS", "TotalDPS", "TotalDotDPS", "Life", "EnergyShield", "Mana", "Spirit", "Ward", "TotalEHP", "Armour", "Evasion", "EffectiveBlockChance",
      "FireResist", "ColdResist", "LightningResist", "ChaosResist", "EffectiveMovementSpeedMod", "CritChance")
MAU = re.compile(r"\^x[0-9A-Fa-f]{6}|\^\d")
Loi = bantin.NewsError


def chu(x, n):
    """Chữ một dòng, bỏ mã màu của Path of Building."""
    return " ".join(MAU.sub("", x if isinstance(x, str) else "").split())[:n]


def doan(x, n):
    """Chữ nhiều dòng."""
    x = MAU.sub("", x if isinstance(x, str) else "").replace("\r\n", "\n").replace("\r", "\n")
    return re.sub(r"[\x00-\x08\x0b-\x1f]", "", x).strip()[:n]


def so(x, mac=0, toi=10 ** 9):
    try:
        v = int(float(x))
    except (TypeError, ValueError, OverflowError):
        return mac
    return v if -toi <= v <= toi else mac


def giai(ma):
    """Mã Path of Building thành XML, có chặn mã bom."""
    ma = "".join(str(ma or "").split())
    if not re.fullmatch(r"[\w+/=-]{60,400000}", ma):
        raise Loi("Mã này không phải của Path of Building. Hãy chép lại cả mã, không thiếu chữ nào.")
    try:
        d = zlib.decompressobj()
        b = ma.rstrip("=").replace("+", "-").replace("/", "_")
        x = d.decompress(base64.urlsafe_b64decode(b + "=" * (-len(b) % 4)), TRAN_XML)
    except (ValueError, zlib.error):
        raise Loi("Mã bị thiếu hoặc sai chữ. Hãy chép lại từ Path of Building hoặc poe.ninja.")
    if not d.eof:
        raise Loi("Mã bị cắt ngang hoặc quá lớn. Hãy chép lại cả mã.")
    x = x.decode("utf-8", "replace")
    if "<!DOCTYPE" in x or "<!ENTITY" in x:
        raise Loi("Mã này không phải của Path of Building.")
    try:
        g = ET.fromstring(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", x).encode("utf-8"))
    except (ET.ParseError, ValueError):
        raise Loi("Không đọc được nội dung trong mã này.")
    if g.tag == "PathOfBuilding":
        raise Loi("Đây là build PoE 1. Mục này chỉ nhận build PoE 2.")
    if g.tag != "PathOfBuilding2" or g.find("Build") is None:
        raise Loi("Mã này không có build nào bên trong.")
    return ma, g


def khoang(s, r):
    """(10-20)% với vị trí r trong khoảng thành 15%."""
    def doi(m):
        a, b = float(m.group(1)), float(m.group(2))
        v, le = a + (b - a) * r, max(len(x.partition(".")[2]) for x in m.groups())
        return "%.*f" % (le, v) if le else "%d" % int(v + (.5 if v >= 0 else -.5))
    return re.sub(r"\((-?\d+(?:\.\d+)?)-(-?\d+(?:\.\d+)?)\)", doi, s)


def mon(e):
    """Một món: tên, base, độ hiếm, các dòng [loại, chữ]. Loại: e enchant, r rune, i có sẵn theo base, x dòng thường."""
    L = [x.strip() for x in (e.text or "").split("\n") if x.strip()][:200]
    i = next((k for k, x in enumerate(L) if x.lower().startswith("rarity:")), -1)
    if i < 0 or len(L) < i + 2:
        return None
    hg = L[i].split(":", 1)[1].strip().upper()[:12]
    ten, L = chu(L[i + 1], 120), L[i + 2:]
    base = ""
    if hg in ("RARE", "UNIQUE", "RELIC") and L and not re.match(r"[\w ]+: ", L[0]):
        base, L = chu(L[0], 80), L[1:]
    bt = {str(e.get(k)) for k in ("variant", "variantAlt", "variantAlt2", "variantAlt3", "variantAlt4", "variantAlt5") if e.get(k)}
    for x in L:
        m = re.match(r"Selected (?:Alt )?Variant[\w ]*: (\d+)", x)
        if m:
            bt.add(m.group(1))
    k = next((n for n, x in enumerate(L) if x.startswith("Implicits:")), None)
    ngam = so(L[k].split(":", 1)[1]) if k is not None else 0
    d = []
    for x in (L[k + 1:] if k is not None else [y for y in L if not re.match(r"[A-Z][\w ]{1,40}: ?", y) and not re.match(r"-{3,}", y)]):
        the, x = re.match(r"((?:\{[^}]*\})*)(.*)", x).groups()
        m, con = re.search(r"\{variant:([\d,]+)\}", the), ngam > 0
        ngam -= 1
        if m and bt and not bt & set(m.group(1).split(",")) or "{disabled}" in the:
            continue
        r = re.search(r"\{range:([\d.]+)", the)
        try:
            x = khoang(x, min(1, max(0, float(r.group(1)))) if r else .5)
        except ValueError:
            pass
        x = chu(x, 260)
        if x and len(d) < 40:
            d.append(["e" if "{enchant}" in the else "r" if "{rune}" in the else "i" if con else "x", x])
    return {"ten": ten, "base": base, "hg": hg if hg in ("NORMAL", "MAGIC", "RARE", "UNIQUE", "RELIC") else "NORMAL", "d": d}


def nut(s):
    return [int(x) for x in re.findall(r"\d{1,7}", str(s or "")[:20000])][:600]


def dang_dung(cha, con, chon, theo_id=True):
    """Các bộ cùng loại trong một mã (nhiều bộ đồ, nhiều cây), bộ đang dùng đứng đầu."""
    ds = (cha.findall(con) if cha is not None else [])[:30]
    c = cha.get(chon) if cha is not None else None
    dau = next((x for n, x in enumerate(ds, 1) if (x.get("id") if theo_id else str(n)) == c), None)
    return ([dau] if dau is not None else []) + [x for x in ds if x is not dau]


def doc(ma):
    """Mã thành bản tóm tắt để hiện lên trang: class, chỉ số, đồ, gem, cây."""
    ma, g = giai(ma)
    b = g.find("Build")
    s = {}
    for x in b.findall("PlayerStat")[:600]:
        if x.get("stat") in SO:
            try:
                v = float(x.get("value"))
            except (TypeError, ValueError):
                continue
            if abs(v) < 1e300:       # bỏ cả nan và inf
                s[x.get("stat")] = round(v, 4)
    it = g.find("Items")
    M = {x.get("id"): mon(x) for x in (it.findall("Item") if it is not None else [])[:400]}
    do = []
    for n, x in enumerate(dang_dung(it, "ItemSet", "activeItemSet")):
        o = [[chu(y.get("name"), 40), M[y.get("itemId")]] for y in x.findall("Slot")[:80] if M.get(y.get("itemId"))]
        if o:
            do.append({"t": chu(x.get("title"), 60) or "Bộ đồ %d" % (n + 1), "o": o})
    tr = g.find("Tree")
    cay = []
    for n, x in enumerate(dang_dung(tr, "Spec", "activeSpec", False)):
        sk = x.find("Sockets")
        at = x.find("Overrides/AttributeOverride")
        cay.append({"t": chu(x.get("title"), 60) or "Cây %d" % (n + 1), "ban": chu(x.get("treeVersion"), 12), "n": nut(x.get("nodes")),
                    "b": [nut(y.get("nodes")) if y is not None else [] for y in (x.find("WeaponSet1"), x.find("WeaponSet2"))],
                    "at": [nut(at.get(k)) if at is not None else [] for k in ("strNodes", "dexNodes", "intNodes")],
                    "j": [[so(y.get("nodeId")), M[y.get("itemId")]] for y in (sk.findall("Socket") if sk is not None else [])[:40] if M.get(y.get("itemId"))]})
    cay = [x for x in cay if x["n"]]
    sk, gem = g.find("Skills"), []
    bo = dang_dung(sk, "SkillSet", "activeSkillSet") or ([sk] if sk is not None else [])
    chinh = so(b.get("mainSocketGroup"), 1)
    for n, x in enumerate(bo):
        N = []
        for k, y in enumerate(x.findall("Skill")[:60], 1):
            G = [[chu(z.get("nameSpec"), 80), so(z.get("level"), 1, 99), so(z.get("quality"), 0, 99)] for z in y.findall("Gem")[:14] if z.get("nameSpec") and z.get("enabled") != "false"]
            if G and y.get("enabled") != "false" and y.get("removed") != "true" and not y.get("source"):
                N.append({"g": G, "ch": n == 0 and k == chinh})
        if N:
            gem.append({"t": chu(x.get("title"), 60) or "Bộ gem %d" % (n + 1), "n": N})
    a = chu(b.get("ascendClassName"), 40)
    return {"ma": ma, "lop": chu(b.get("className"), 40), "asc": "" if a == "None" else a, "lv": so(b.get("level"), 1, 100), "so": s, "do": do, "cay": cay, "gem": gem, "ghi": doan(g.findtext("Notes"), 20000)}


# ---------------------------------------------------------------- bài viết
def https(x, n=500):
    x = x.strip() if isinstance(x, str) else ""
    return x if len(x) <= n and re.fullmatch(r"https://[^\s\"'<>\\]+", x) else ""


def sach(q):
    """Bài từ trình duyệt hoặc từ file của người khác: chỉ giữ đúng những phần biết tên, mã thì tự đọc lại."""
    ten = chu(q.get("ten"), 100)
    if not ten:
        raise Loi("Bài chưa có tên build.")
    ds = lambda k: q.get(k) if isinstance(q.get(k), list) else []
    ban = []
    for x in ds("ban")[:12]:
        if isinstance(x, dict) and x.get("ma"):
            t = doc(x["ma"])
            ban.append({"t": chu(x.get("t"), 50) or "Bản %d" % (len(ban) + 1), "link": https(x.get("link")), "ma": t.pop("ma"), "tt": t})
    bai = [{"t": chu(x.get("t"), 100), "nd": doan(x.get("nd"), 40000)} for x in ds("bai")[:40] if isinstance(x, dict)]
    return {"ten": ten, "tac": chu(q.get("tac"), 60), "tom": doan(q.get("tom"), 600), "the": [y for y in (chu(x, 30) for x in ds("the")[:12]) if y], "vid": https(q.get("vid")),
            "manh": [y for y in (chu(x, 200) for x in ds("manh")[:20]) if y], "yeu": [y for y in (chu(x, 200) for x in ds("yeu")[:20]) if y],
            "ban": ban, "bai": [x for x in bai if x["t"] or x["nd"]]}


def tep(i, duoi=".json"):
    if not re.fullmatch(r"d\d{10,16}", str(i or "")):
        raise Loi("Không thấy bài này.")
    return os.path.join(O, i + duoi)


def mo(i):
    b = bantin.read_json(tep(i), None)
    if not b:
        raise Loi("Không thấy bài này.")
    return b


def danh_sach():
    r = []
    try:
        ten = os.listdir(O)
    except OSError:
        ten = []
    for n in ten:
        if re.fullmatch(r"d\d{10,16}\.json", n):
            b = bantin.read_json(os.path.join(O, n), None)
            if not b or not b.get("ten"):
                continue
            t = (b.get("ban") or [{}])[0].get("tt") or {}
            r.append({**{k: b.get(k) for k in ("id", "ten", "tac", "tom", "the", "luc", "nhap", "mang")}, "lop": t.get("lop") or "", "asc": t.get("asc") or "", "lv": t.get("lv") or 0,
                      "so": t.get("so") or {}, "nb": len(b.get("ban") or []), "nv": len(b.get("bai") or [])})
    return sorted(r, key=lambda x: -(x["luc"] or 0))


# ---------------------------------------------------------------- bài cộng đồng
def khoa():
    with _khoa:
        d = bantin.read_json(KHOA, {})
        if not isinstance(d.get("tac"), str) or len(d["tac"]) < 32:
            if os.path.exists(KHOA) and not d:
                raise Loi("File dang_khoa.json bị hỏng nên chưa dùng được phần cộng đồng.")      # đừng ghi đè: mất khóa là hết sửa được bài cũ
            d["tac"] = secrets.token_urlsafe(32)
            bantin.write_json(KHOA, d)
        return d


def hoi(duong, than=None, duyet=False, kd=None):
    if not MAY_CHU:
        raise Loi("Phần cộng đồng chưa mở.")
    k = khoa()
    h = {"User-Agent": "FlipPoE (personal desktop tool)", "X-Khoa": k["tac"], "Content-Type": "application/json"}
    if duyet:
        h["X-Duyet"] = kd or k.get("duyet") or "-"
    try:
        with urllib.request.urlopen(urllib.request.Request(MAY_CHU.rstrip("/") + duong, headers=h, data=None if than is None else json.dumps(than, ensure_ascii=False).encode("utf-8")), timeout=25) as r:
            d = json.loads(r.read(4_000_000))
    except urllib.error.HTTPError as e:
        try:
            m = json.loads(e.read(20000)).get("error")
        except (ValueError, AttributeError, OSError):
            m = ""
        raise Loi(chu(m, 300) or "Máy chủ bài cộng đồng báo lỗi %d." % e.code)
    except (OSError, ValueError):
        raise Loi("Không nối được tới máy chủ bài cộng đồng. Kiểm tra mạng rồi thử lại.")
    if not isinstance(d, dict):
        raise Loi("Máy chủ bài cộng đồng trả về dữ liệu lạ.")
    return d


def ma_mang(i):
    if not re.fullmatch(r"[0-9a-f-]{36}", str(i or "")):
        raise Loi("Không thấy bài này.")
    return i


def so_thuc(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) and abs(x) < 1e300 else 0


def ds_mang(d):
    r = []
    for x in (d.get("ds") if isinstance(d.get("ds"), list) else [])[:500]:
        t = x.get("tt") if isinstance(x, dict) else None
        if isinstance(t, dict) and re.fullmatch(r"[0-9a-f-]{36}", str(x.get("id") or "")):
            r.append({"id": x["id"], "luc": so(x.get("luc"), 0, 10 ** 11), **{k: chu(t.get(k), n) for k, n in (("ten", 100), ("tac", 60), ("tom", 600), ("lop", 40), ("asc", 40))}, "the": [chu(y, 30) for y in (t.get("the") if isinstance(t.get("the"), list) else [])[:12]],
                      "lv": so(t.get("lv"), 0, 100), "nv": so(t.get("nv")), "so": {"CombinedDPS": so_thuc(t.get("dps")), "TotalEHP": so_thuc(t.get("ehp"))}})
    return r


def gui_di(b):
    """Bài trên máy thành thứ gửi lên: chỉ nội dung bài, không kèm gì khác của máy này."""
    t = (b["ban"] or [{}])[0].get("tt") or {}
    s = t.get("so") or {}
    nd = {**{k: b[k] for k in ("ten", "tac", "tom", "the", "vid", "manh", "yeu", "bai")}, "ban": [{k: x[k] for k in ("t", "link", "ma")} for x in b["ban"]]}
    return {"id": b.get("mang") or "", "nd": json.dumps(nd, ensure_ascii=False), "tt": {**{k: b[k] for k in ("ten", "tac", "tom", "the")}, "lop": t.get("lop") or "", "asc": t.get("asc") or "", "lv": t.get("lv") or 0,
            "dps": s.get("FullDPS") or s.get("CombinedDPS") or s.get("TotalDPS") or 0, "ehp": s.get("TotalEHP") or 0, "nv": len(b["bai"])}}


def dat_mang(i, m):
    with _khoa:
        bantin.write_json(tep(i), {**mo(i), "mang": m})


def post_mang(q):
    lam = q["lam"]
    if lam == "m_dang":
        b = mo(q.get("id"))
        if b.get("nhap"):
            raise Loi("Bài này do người khác viết nên bạn không đăng thay được.")
        dat_mang(b["id"], ma_mang(hoi("/gui", gui_di(b)).get("id")))
        return mo(b["id"])
    if lam == "m_go":                # gỡ bài của mình khỏi mạng, bài trên máy còn nguyên
        b = mo(q.get("id"))
        hoi("/go", {"id": ma_mang(b.get("mang"))})
        dat_mang(b["id"], "")
        return mo(b["id"])
    if lam == "m_khoa":
        k = str(q.get("khoa") or "").strip()[:200]
        if k:
            if not re.fullmatch(r"[!-~]{24,200}", k):
                raise Loi("Khóa duyệt không đúng.")
            hoi("/cho", duyet=True, kd=k)
        d = khoa()
        with _khoa:
            bantin.write_json(KHOA, {**d, "duyet": k})
        return {"duyet": bool(k)}
    if lam == "m_duyet":
        return hoi("/duyet", {"id": ma_mang(q.get("id")), "ok": q.get("ok") is True, "gui": so(q.get("gui"), 0, 10 ** 11), "ly_do": chu(q.get("ly_do"), 300)}, True)
    if lam == "m_xoa":
        return hoi("/go", {"id": ma_mang(q.get("id"))}, True)
    raise Loi("Không rõ việc cần làm.")


def api(q):
    if q.get("mang") == "ds":
        return {"ds": ds_mang(hoi("/ds"))}
    if q.get("mang") == "cho":
        return {"ds": ds_mang(hoi("/cho", duyet=True))}
    if q.get("mang") == "toi":
        return {"ds": [{"id": str(x.get("id")), "co": bool(x.get("co")), "cho": bool(x.get("cho")), "ly_do": chu(x.get("ly_do"), 300)} for x in hoi("/cua_toi").get("ds") or [] if isinstance(x, dict)]}
    if q.get("mang"):
        moi = q["mang"] == "moi"
        d = hoi("/bai?" + urllib.parse.urlencode({"id": ma_mang(q.get("id")), **({"moi": 1} if moi else {})}), duyet=moi)
        try:
            b = json.loads(d.get("nd") or "")
        except (TypeError, ValueError):
            b = None
        if not isinstance(b, dict):
            raise Loi("Bài này bị hỏng nên không mở được.")
        return {**sach(b), "id": q["id"], "luc": so(d.get("luc"), 0, 10 ** 11), "gui": so(d.get("gui"), 0, 10 ** 11)}
    return mo(q["id"]) if q.get("id") else {"ds": danh_sach(), "mang": bool(MAY_CHU), "duyet": bool(MAY_CHU and bantin.read_json(KHOA, {}).get("duyet"))}


def post(q, lay_ma):
    """lay_ma: đổi link web build thành mã, do flip_poe2 đưa vào."""
    lam = q.get("lam")
    if str(lam).startswith("m_"):
        return post_mang(q)
    if lam == "doc":
        u = str(q.get("u") or "").strip()
        t = doc(lay_ma(u))
        return {"link": https(u), "ma": t.pop("ma"), "tt": t}
    with _khoa:
        if lam in ("luu", "nhap"):
            b = sach(q.get("b") if isinstance(q.get("b"), dict) else {})
            if lam == "nhap" and not b["ban"] and not b["bai"]:
                raise Loi("File này không có build nào.")
            i = str(q.get("id") or "") if lam == "luu" else ""
            cu = mo(i) if i else {}
            if not i:
                if len(danh_sach()) >= 500:
                    raise Loi("Đã có 500 bài. Xóa bớt rồi đăng tiếp.")
                i = "d%d" % (time.time() * 1000)
                while os.path.exists(tep(i)):
                    i = "d%d" % (int(i[1:]) + 1)
            bantin.write_json(tep(i), {**b, "id": i, "luc": int(time.time()), "tao": cu.get("tao") or int(time.time()), "mang": cu.get("mang") or "", "nhap": bool(cu.get("nhap") or lam == "nhap")})
            return {"id": i, "ds": danh_sach()}
        if lam == "xoa":             # đổi tên chứ chưa xóa hẳn, để còn lấy lại được
            mo(q.get("id"))
            os.replace(tep(q["id"]), tep(q["id"], ".xoa"))
            return {"ds": danh_sach()}
        if lam == "lay_lai":
            if os.path.isfile(tep(q.get("id"), ".xoa")) and not os.path.exists(tep(q["id"])):
                os.replace(tep(q["id"], ".xoa"), tep(q["id"]))
            return {"ds": danh_sach()}
    raise Loi("Không rõ việc cần làm.")
