# Tổng hợp PoE — Copyright (c) 2026-2027 Onehandbadluck. Bản quyền thuộc tác giả.
# Chỉ dùng và tự cập nhật qua kênh chính thức. Không sao chép, sửa rồi phát hành lại,
# hay bán lại khi chưa có sự đồng ý của tác giả. Xem mục GIẤY PHÉP trong DOC TRUOC.txt.
"""Tự cập nhật cho Tổng hợp PoE.

Hai đường: (1) file trong thư mục tool bị thay, ví dụ Claude ghi bản mới vào; (2) bản mới trên GitHub, địa chỉ ghi trong cap_nhat.json.
Cả hai đều kiểm trước khi dùng, và bản mới chết ngay lúc mở thì tự quay về bản chạy tốt gần nhất.
"""
import hashlib, json, os, re, shutil, subprocess, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
GOOD = os.path.join(HERE, "cache", "ban_tot")
CONF = os.path.join(HERE, "cap_nhat.json")
RAW = os.environ.get("FLIP_RAW", "https://raw.githubusercontent.com/")
CODE = ["flip_poe2.py", "bantin.py", "capnhat.py", "tui_doc.py"]
FILES = CODE + ["dangbuild.py", "dangbuild.js", "tu_flip.py", "tui_guong.py", "tui_atlas.py", "tui_atlas_doc.py", "tui_atlas_tinh.py", "tui_atlas_luat.py", "tui_atlas_bang.py", "tui_atlas_tran.py", "tui_atlas_hinh.json", "tui_atlas_ten.json", "tui_cat.py", "tui_chup.py", "tui_huong.py", "tui_macro.py", "tui_nhat.py", "tui_phim.py", "tui_so.py", "tui_wisp.py", "tui_atlas.json", "overlay.py", "overlay.ico", "giaodien.html", "maycraft.js", "bancraft.js", "craft.json", "ten_mon.json", "anh_mon.json", "farm.js", "atlas.json", "bangia.js", "sofarm.js", "taisan.js", "theomap.js", "tui_may.py", "tui_mau.bin", "tui_ruong.json", "tui_act.json", "tui_rune.json", "tui_flask.py", "tui_gia.py", "tui_link.py", "tui_link_tu.py", "tui_rune.py", "expedition.js", "theoact.js", "caidatlop.js", "tracuu.js", "tracuu.json", "timnhanh.js", "kehoach.js", "soflip.js", "dinhgia.js", "locdo.js", "meta.js", "muctieu.js", "soatdo.js", "xuong.js", "nho.js", "wiki.js", "pob.js", "pob_may.py", "pob_may.lua", "pob_cay.json", "wiki.json", "wiki_gem.json", "wiki_vi.json", "gem.json", "twink.json", "truyen.json", "kenh.json", "nhu_cau.json", "phi_vang.json", "DOC TRUOC.txt"]
PIC = re.compile(r"hinh/[\w-]+\.(webp|woff2|svg|txt)")
LON = {"pob.zip": 20_000_000}      # file được phép nặng hơn mức thường; không nằm trong FILES để khỏi chép vào bản lùi mỗi lần mở
AGAIN = 77                  # mã thoát: mở lại bằng code mới
TRUYEN = re.compile(r"truyen/(moc\.json|(tt|gg)-[a-z0-9]{2,8}\.mp3)")
TEP_MOI = re.compile(r"[a-z][a-z0-9_]{0,40}\.(js|json|py|lua|bin)")      # bản sau có thể thêm file mà bản đang chạy chưa biết tên
RIENG = {"khoa.txt", "khoa.bin", "cap_nhat.json", "cai_dat.json", "so_farm.json", "so_flip.json", "tai_san.json", "theo_map.json", "sao_luu.json", "pob_build.json", "dang_khoa.json", "ban.json"}      # của người dùng máy này: cập nhật không bao giờ đụng tới
KHO = "songokuss1969-netizen/TongHopPoE"          # kho công khai mà bản khách tự lấy bản mới. Trống: chỉ gửi bằng file, bản khách không tự cập nhật
CONF_KHACH = {"repo": KHO, "tu_dong": True, "khach": True}
HONG = os.path.join(HERE, "cache", "ban_hong.txt")


def path(name):
    return os.path.join(HERE, *name.split("/"))


def pics():
    try:
        return sorted("hinh/" + f for f in os.listdir(path("hinh")) if PIC.fullmatch("hinh/" + f))
    except OSError:
        return []


def nhan(n):
    """File này có được phép đến từ GitHub không."""
    return n not in RIENG and bool(n in FILES or n in LON or PIC.fullmatch(n) or TRUYEN.fullmatch(n) or TEP_MOI.fullmatch(n))


def so_ban(folder):
    try:
        with open(os.path.join(folder, "flip_poe2.py"), encoding="utf-8") as f:
            return re.search(r'^VERSION = "([\d.]+)"', f.read(), re.M).group(1)
    except (OSError, ValueError, AttributeError):
        return ""


def nhat_ky(folder=HERE, n=20):
    """Patch notes đọc từ DOC TRUOC.txt, bản mới đứng trước: [[số bản, [dòng, ...]], ...]"""
    try:
        with open(os.path.join(folder, "DOC TRUOC.txt"), encoding="utf-8") as f:
            s = f.read()
    except (OSError, ValueError):
        return []
    ds = []
    for v, than in re.findall(r"^BẢN ([\d.]+)[^\n]*\n(.*?)(?=^BẢN |^GIẤY PHÉP|\Z)", s, re.M | re.S):
        dong = []
        for x in than.split("\n"):
            if x.startswith("- "):
                dong.append(x[2:].strip())
            elif x.strip() and dong:
                dong[-1] += " " + x.strip()
        if dong:
            ds.append([v, [x[:400] for x in dong[:12]]])
    return sorted(ds, key=lambda x: number(x[0]), reverse=True)[:n]


def stamp(names):
    out = []
    for n in names:
        try:
            s = os.stat(path(n))
            out.append((n, s.st_mtime_ns, s.st_size))
        except OSError:
            out.append((n, 0, 0))
    return out


def build_id():
    return hashlib.sha256(repr(stamp(FILES)).encode()).hexdigest()[:12]


def compiles(folder=HERE):
    """Code mới có đọc được không. File chép dở dang sẽ hỏng ở đây."""
    try:
        for n in CODE:
            with open(os.path.join(folder, n), encoding="utf-8") as f:
                compile(f.read(), n, "exec")
        return True
    except (OSError, SyntaxError, ValueError):
        return False


def keep_good():
    """Cất bản đang chạy tốt để lỡ bản sau hỏng thì có đường lùi."""
    tmp = GOOD + "_moi"
    shutil.rmtree(tmp, ignore_errors=True)
    try:
        for n in FILES + pics():
            if os.path.exists(path(n)):
                dst = os.path.join(tmp, *n.split("/"))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(path(n), dst)
        shutil.rmtree(GOOD, ignore_errors=True)
        os.replace(tmp, GOOD)
    except OSError:
        pass


def roll_back():
    if not compiles(GOOD):
        return False
    try:                                    # nhớ bản hỏng để không tự tải lại đúng bản đó
        if so_ban(HERE) != so_ban(GOOD):
            with open(HONG, "w", encoding="utf-8") as f:
                f.write(so_ban(HERE))
    except OSError:
        pass
    for root, _, names in os.walk(GOOD):
        for f in names:
            src = os.path.join(root, f)
            shutil.copyfile(src, os.path.join(HERE, os.path.relpath(src, GOOD)))
    return True


# ---------------------------------------------------------------- GitHub
def conf_tho():
    try:
        with open(CONF, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    return d if isinstance(d, dict) else {}


def config():
    d = conf_tho()
    repo = str(d.get("repo") or "")
    return {"repo": repo if re.fullmatch(r"[\w-]{1,39}/[\w.-]{1,100}", repo) else "", "tu_dong": d.get("tu_dong") is not False, "khach": d.get("khach") is True}


def set_auto(on):
    d = {**conf_tho(), "tu_dong": bool(on)}         # giữ nguyên repo và cờ khách
    with open(CONF + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f)
    os.replace(CONF + ".tmp", CONF)


def number(v):
    return tuple(int(x) for x in re.findall(r"\d+", str(v))[:4])


def grab(url, limit=3_000_000):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "FlipPoE", "Cache-Control": "no-cache"}), timeout=20) as r:
        body = r.read(limit + 1)
    if len(body) > limit:
        raise ValueError("file quá lớn")
    return body


def look(now):
    """Có bản mới hơn trên GitHub không. Trả về danh sách file hoặc None."""
    c = config()
    if not c["repo"]:
        return None
    d = json.loads(grab(RAW + c["repo"] + "/main/ban.json", 200_000))
    if number(d.get("ban")) <= number(now):
        return None
    try:
        with open(HONG, encoding="utf-8") as f:
            if f.read().strip() == str(d["ban"]):
                return None
    except OSError:
        pass
    files = {n: str(h) for n, h in d["tep"].items() if nhan(n) and re.fullmatch(r"[0-9a-f]{64}", str(h))}
    if not all(n in files for n in CODE + ["giaodien.html"]):
        raise ValueError("danh sách file không đủ")
    ky = [[str(v)[:20], [str(x)[:400] for x in ds[:12]]] for v, ds in (d.get("nhat_ky") or [])[:20] if number(v) > number(now)]
    return {"nhat_ky": ky, "ban": str(d["ban"])[:20], "moi": [str(x)[:200] for x in (d.get("moi") or [])[:8]], "tep": files, "repo": c["repo"]}


def toan_ven(now):
    """Bản khách: so mã trên máy với bản chính thức cùng số hiệu trên GitHub.
    Trả về danh sách file code bị sửa khác (để cảnh báo bản bị chỉnh/chèn thêm). Chủ tool (repo trống) không chạy."""
    c = config()
    if not c["repo"]:
        return []
    try:
        d = json.loads(grab(RAW + c["repo"] + "/main/ban.json", 200_000))
    except (OSError, ValueError):
        return []
    if number(d.get("ban")) != number(now):     # khác số bản (đang có bản mới hoặc máy còn bản cũ): không so
        return []
    tep = d.get("tep") or {}
    bad = []
    for n in CODE:
        want = tep.get(n)
        if not (isinstance(want, str) and re.fullmatch(r"[0-9a-f]{64}", want)):
            continue
        try:
            with open(path(n), "rb") as f:
                if hashlib.sha256(f.read()).hexdigest() != want:
                    bad.append(n)
        except OSError:
            pass
    return bad


def install(new):
    """Tải hết về chỗ tạm, đúng dấu vân tay từng file rồi mới thay. Sai một file là bỏ cả lượt."""
    tmp = os.path.join(HERE, "cache", "ban_tai")
    shutil.rmtree(tmp, ignore_errors=True)
    try:
        for n, want in new["tep"].items():
            try:
                with open(path(n), "rb") as f:
                    if hashlib.sha256(f.read()).hexdigest() == want:
                        continue
            except OSError:
                pass
            body = grab(RAW + new["repo"] + "/main/" + urllib.parse.quote(n), LON.get(n, 3_000_000))
            if hashlib.sha256(body).hexdigest() != want:
                raise ValueError("file %s tải về không khớp" % n)
            dst = os.path.join(tmp, *n.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "wb") as f:
                f.write(body)
        got = [n for n in new["tep"] if os.path.exists(os.path.join(tmp, *n.split("/")))]
        for n in got:
            if n.endswith(".py"):
                with open(os.path.join(tmp, n), encoding="utf-8") as f:
                    compile(f.read(), n, "exec")
        got.sort(key=lambda n: n in CODE)               # file code thay sau cùng: tool chỉ mở lại khi mọi thứ khác đã xong
        cu, xong = os.path.join(tmp, "_cu"), []
        try:
            for n in got:
                os.makedirs(os.path.dirname(path(n)), exist_ok=True)
                giu = os.path.join(cu, *n.split("/"))
                co = os.path.exists(path(n))
                if co:
                    os.makedirs(os.path.dirname(giu), exist_ok=True)
                    shutil.copy2(path(n), giu)
                xong.append((n, giu if co else None))
                os.replace(os.path.join(tmp, *n.split("/")), path(n))
        except OSError:                                 # một file đang bị khóa: trả lại hết, không để lẫn hai bản
            for n, giu in xong:
                try:
                    if giu:
                        shutil.copy2(giu, path(n))
                    elif os.path.exists(path(n)):
                        os.remove(path(n))
                except OSError:
                    pass
            raise
        if "pob.zip" in got:                            # để bộ tính giải nén lại gói mới
            try:
                os.remove(os.path.join(HERE, "pob", "moc.txt"))
            except OSError:
                pass
        return got
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- tiến trình canh: mở tool, mở lại khi có bản mới
def supervise(script, args):
    first, updated = True, False
    while True:
        t = time.time()
        extra = [] if first else ["--mo-lai"]
        try:
            code = subprocess.call([sys.executable, script, "--con"] + args + extra)
        except KeyboardInterrupt:
            return 0
        if code == AGAIN:
            first, updated = False, True
            print("Có bản mới, đang mở lại...")
            continue
        if updated and code and time.time() - t < 20 and roll_back():
            print("Bản mới bị lỗi, đã quay về bản trước.")
            updated = False
            continue
        return code
