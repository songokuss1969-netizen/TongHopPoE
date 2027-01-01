"""Chạy bộ tính của Path of Building PoE2 (MIT, PathOfBuildingCommunity) trong một tiến trình riêng.
Nói chuyện với tool qua stdin/stdout, mỗi dòng một JSON. Không mở mạng, không đọc file ngoài thư mục pob."""
import base64, json, os, sys, time, zlib

GOC = os.path.dirname(os.path.abspath(__file__))
O = os.path.join(GOC, "pob")
sys.path.insert(0, os.path.join(O, "lib"))
RA = sys.stdout
sys.stdout = sys.stderr


def ghi(x):
    RA.write(json.dumps(x, ensure_ascii=False) + "\n")
    RA.flush()


def nap():
    import lupa.luajit21 as L
    os.chdir(os.path.join(O, "src"))
    lua = L.LuaRuntime(unpack_returned_tuples=True, encoding="latin-1", register_eval=False, register_builtins=False, attribute_filter=lambda o, a, s: (_ for _ in ()).throw(AttributeError("khóa")))
    g = lua.globals()
    g.py_nen = lambda s: zlib.compress(s.encode("latin-1"), 9).decode("latin-1")
    g.py_giai = lambda s: zlib.decompress(s.encode("latin-1")).decode("latin-1")
    t0 = time.time()
    g.py_gio = lambda: int((time.time() - t0) * 1000)
    lua.execute('''
package.path = "./?.lua;../runtime/lua/?.lua;../runtime/lua/?/init.lua" arg = {}
package.preload["lua-utf8"] = function() local u = {} for k, v in pairs(string) do u[k] = v end u.next = function(s, i, n) return (i or 0) + (n or 1) end return u end
local function doc(p) local f, e = io.open(p, "rb") if not f then return nil, e end local s = f:read("*a") f:close() s = s:gsub("^\\239\\187\\191", "") if s:sub(1, 1) == "#" then s = "--" .. s end return s end
function loadfile(p) local s, e = doc(p) if not s then return nil, e end return loadstring(s, "@" .. p) end
function dofile(p) local f, e = loadfile(p) if not f then error(e, 0) end return f() end
print = function(...) end
local nen, giai, gio = py_nen, py_giai, py_gio
local df = dofile
function dofile(p) local r = df(p) if p == "_SimpleGraphic.def.lua" then Deflate = nen Inflate = function(s) local ok, x = pcall(giai, s) return ok and x or nil end GetTime = gio end return r end
os.execute = nil io.popen = nil io.read = function() return nil end
''')
    lua.execute('dofile("HeadlessWrapper.lua")')
    loi = lua.eval('__mainObject__ and __mainObject__.promptMsg')
    if loi:
        raise RuntimeError(str(loi)[:500])
    lua.execute('newBuild()')
    lua.execute(open(os.path.join(GOC, "pob_may.lua"), encoding="utf-8").read().encode("utf-8").decode("latin-1"))
    lua.execute('local J = require("dkjson") function FLIP_GOI(ten, a) local t = J.decode(a) local f = FLIP[ten] if not f then error("Khong co ham nay") end local ok, r = xpcall(function() return f(unpack(t.a or {}, 1, t.n)) end, function(e) return tostring(e) .. "\\n" .. debug.traceback("", 2) end) if ok then return true, J.encode(r) end return false, r end')
    return g.FLIP_GOI


def ma_ra(s):
    s = "".join(str(s).split())
    return zlib.decompress(base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))).decode("utf-8")


def main():
    try:
        goi = nap()
    except Exception as e:
        ghi({"san": False, "loi": "%s: %s" % (type(e).__name__, str(e)[:600])})
        return
    ghi({"san": True})
    for dong in sys.stdin:
        try:
            q = json.loads(dong)
            ten, a = q["ten"], list(q.get("a") or [])
            if ten == "ma":                       # mở từ mã PoB
                ten, a = "mo", [ma_ra(a[0]), "Build"]
            if ten == "xuat":
                ok, r = goi("xml", '{"n":0}')
                if ok:
                    xml = json.loads(r.encode("latin-1").decode("utf-8"))
                    ghi({"r": {"ma": base64.urlsafe_b64encode(zlib.compress(xml.encode("utf-8"), 9)).decode(), "xml": xml}})
                    continue
            else:
                ok, r = goi(ten, json.dumps({"a": a, "n": len(a)}, ensure_ascii=False).encode("utf-8").decode("latin-1"))
            r = r.encode("latin-1").decode("utf-8", "replace")
            if ok:
                RA.write('{"r":' + r + "}\n")
                RA.flush()
            else:
                ghi({"loi": r})
                if ten in ("mo", "moi"):          # nạp hỏng thì trạng thái bên trong không còn tin được: tắt để lần sau mở máy mới
                    return
        except Exception as e:
            ghi({"loi": "%s: %s" % (type(e).__name__, str(e)[:500])})


if __name__ == "__main__":
    main()
