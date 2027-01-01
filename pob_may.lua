-- Cầu nối giữa tool Flip và bộ tính Path of Building PoE2 (MIT). Mọi hàm nhận và trả bảng Lua, phần Python đổi sang JSON.
FLIP = {}
local function sach(s) return (tostring(s or ""):gsub("%^x%x%x%x%x%x%x", ""):gsub("%^%d", "")) end
local function mau(s) s = tostring(s or "") return s:match("%^x(%x%x%x%x%x%x)") end
local function khung()          -- bộ tính gặp lỗi thì nó chỉ ghi vào promptMsg rồi đứng yên, nên phải tự đọc và dọn
	runCallback("OnFrame") local m = __mainObject__.promptMsg
	if m then __mainObject__.promptMsg = nil local d = {} for x in sach(m):gmatch("[^\r\n]+") do if x:find("%w") and not x:find("^Error:?%s*$") then d[#d + 1] = x end end error("Bộ tính báo lỗi " .. (d[1] or "không rõ"):gsub("^In '[%w ]+': ", ""):gsub(": ", " "):sub(1, 160), 0) end
end
local KHOA = { "FullDPS", "CombinedDPS", "TotalDPS", "TotalDot", "AverageDamage", "Speed", "CritChance", "CritMultiplier", "HitChance", "Life", "EnergyShield", "Mana", "Spirit", "SpiritUnreserved", "LifeUnreserved", "ManaUnreserved", "Ward", "Armour", "Evasion", "TotalEHP", "PhysicalMaximumHitTaken", "FireMaximumHitTaken", "ColdMaximumHitTaken", "LightningMaximumHitTaken", "ChaosMaximumHitTaken", "FireResist", "ColdResist", "LightningResist", "ChaosResist", "EffectiveBlockChance", "EffectiveMovementSpeedMod", "LifeRegenRecovery", "LifeLeechGainRate", "Str", "Dex", "Int" }
local function lay(o) local r = {} for _, k in ipairs(KHOA) do local v = o and o[k] if type(v) == "number" and v == v and v < 1e300 and v > -1e300 then r[k] = v end end return r end
local function dps(r) return (r.FullDPS or 0) > 0 and r.FullDPS or (r.CombinedDPS or 0) end
local function ds(t) return #t > 0 and t or setmetatable({}, { __jsontype = "array" }) end

function FLIP.moi() __mainObject__.promptMsg = nil newBuild() khung() return FLIP.xem() end
local function cayCu(xml)        -- build của mùa trước dùng cây không còn trong gói: chuyển sang cây hiện tại
	local cu xml = xml:gsub('treeVersion="([%w_]+)"', function(v) if v ~= latestTreeVersion then cu = v return 'treeVersion="' .. latestTreeVersion .. '"' end end) return xml, cu
end
function FLIP.mo(xml, ten)
	if xml:find("<PathOfBuilding[%s>]") then error("Đây là build PoE 1. Mục này chỉ tính được build PoE 2.", 0) end
	local cu xml, cu = cayCu(xml) __mainObject__.promptMsg = nil
	local ok, r = pcall(function() loadBuildFromXML(xml, ten or "Build") khung() if not build.spec then error("Không đọc được build này", 0) end local lv = tonumber(xml:match('<Build[^>]-%slevel="(%d+)"')) if lv and lv ~= build.characterLevel then return FLIP.level(lv) end return FLIP.xem() end)
	if not ok then error("Không mở được build này. " .. tostring(r), 0) end
	r.cu = cu return r
end
function FLIP.xml() return build:SaveDB("code") end

function FLIP.gems()
	local r = {}
	for i, g in ipairs(build.skillsTab.socketGroupList) do
		local gm = {}
		for j, x in ipairs(g.gemList) do gm[#gm + 1] = { ten = sach(x.nameSpec), lv = x.level, q = x.quality or 0, bat = x.enabled ~= false, loi = x.errMsg and sach(x.errMsg) or nil, ho = x.gemData and x.gemData.grantedEffect and x.gemData.grantedEffect.support or false, mau = x.color and mau(x.color) } end
		local sk = {}
		for j, a in ipairs(g.displaySkillList or {}) do sk[#sk + 1] = a.activeEffect.grantedEffect.name end
		r[#r + 1] = { i = i, nhan = sach(g.displayLabel or g.label or ""), bat = g.enabled ~= false, nguon = g.source and sach(g.source) or nil, full = g.includeInFullDPS and true or false, chon = g.mainActiveSkill or 1, sk = ds(sk), gem = ds(gm) }
	end
	return ds(r)
end
function FLIP.do_()
	local r = {}
	for _, s in ipairs(build.itemsTab.orderedSlots) do
		if not s.nodeId and (s:IsShown() or s.selItemId ~= 0) and not s.slotName:find("Rune #") and not (s.selItemId == 0 and (s.slotName:find("^Arm ") or s.slotName:find("^Leg ") or s.slotName:find("Coin"))) then
			local it = build.itemsTab.items[s.selItemId]
			r[#r + 1] = { o = s.slotName, bat = s.active and true or nil, m = it and FLIP.mon(it) or nil }
		end
	end
	for id, s in pairs(build.itemsTab.sockets) do
		if build.spec.allocNodes[id] then local it = build.itemsTab.items[s.selItemId] r[#r + 1] = { o = s.slotName, ngoc = id, m = it and FLIP.mon(it) or nil } end
	end
	return ds(r)
end
function FLIP.mon(it)
	local d = {}
	for _, l in ipairs({ { it.enchantModLines, "e" }, { it.runeModLines, "r" }, { it.implicitModLines, "i" }, { it.explicitModLines, "x" } }) do for _, m in ipairs(l[1] or {}) do if not m.variantList or it:CheckModLineVariant(m) then d[#d + 1] = { l[2], sach(itemLib.formatModLine(m) or m.line), m.extra and 1 or nil } end end end
	return { id = it.id, ten = it.title or it.name, base = it.baseName, hg = it.rarity, d = ds(d), chu = it.raw }
end
function FLIP.xem()
	khung()
	local o, sp, st = build.calcsTab.mainOutput or {}, build.spec, {}
	for _, x in ipairs(build.controls.statBox.list) do if x[1] and x[1] ~= "" then st[#st + 1] = { sach(x[1]):gsub(":%s*$", ""), sach(x[2] or ""), mau(x[1]) } st[#st][1] = (st[#st][1]) end end
	local dem, asc, _, _, bo1, bo2 = sp:CountAllocNodes() local chung = math.min(bo1 or 0, bo2 or 0) dem = dem - chung    -- hai bộ vũ khí dùng chung điểm
	local n, tt = {}, {}
	for id, node in pairs(sp.allocNodes) do n[#n + 1] = id if node.isAttribute and sp.hashOverrides and sp.hashOverrides[id] then tt[tostring(id)] = sp.hashOverrides[id].dn end end
	local cb = {}
	for _, w in ipairs((build.controls.warnings or {}).lines or {}) do cb[#cb + 1] = sach(w) end
	return { lop = sp.curClassName, asc = sp.curAscendClassName, idl = sp.curClassId, ida = sp.curAscendClassId, lv = build.characterLevel, diem = dem, diemA = asc, toi = (build.characterLevel or 1) - 1 + 24 + (o.ExtraPoints or 0), o = lay(o), bang = ds(st), nut = ds(n), tt = tt, gem = FLIP.gems(), nhom = build.mainSocketGroup or 1, ["do"] = FLIP.do_(), canh = ds(cb) }
end
function FLIP.lops()
	local r = {}
	for id, c in pairs(build.spec.tree.classes) do local a = {} for i = 1, #c.classes do a[i] = c.classes[i].name end r[#r + 1] = { id = id, ten = c.name, asc = ds(a) } end
	table.sort(r, function(a, b) return a.ten < b.ten end) return r
end
function FLIP.lop(id, asc) if id ~= build.spec.curClassId then build.spec:SelectClass(id) end build.spec:SelectAscendClass(asc or 0) build.spec:AddUndoState() build.buildFlag = true return FLIP.xem() end
function FLIP.level(l) build.characterLevel = math.max(1, math.min(100, l)) build.characterLevelAutoMode = false build.configTab:BuildModList() build.buildFlag = true return FLIP.xem() end
function FLIP.nut(id, tt)
	local sp, node = build.spec, build.spec.nodes[id]
	if not node then error("Không có nút này trên cây") end
	if node.alloc and tt and node.isAttribute then sp:SwitchAttributeNode(id, tt) sp:BuildAllDependsAndPaths()
	elseif node.alloc then sp:DeallocNode(node)
	else sp.attributeIndex = tt or sp.attributeIndex or 1 if not node.path then error("Nút này chưa có đường nối tới") end sp:AllocNode(node) end
	sp:AddUndoState() build.buildFlag = true return FLIP.xem()
end
function FLIP.xoaCay() build.spec:ResetNodes() build.spec:AddUndoState() build.buildFlag = true return FLIP.xem() end
function FLIP.lui() build.spec:Undo() build.buildFlag = true return FLIP.xem() end
function FLIP.tien() build.spec:Redo() build.buildFlag = true return FLIP.xem() end
local function so(goc, moi) local r = {} for _, k in ipairs(KHOA) do local a, b = goc[k] or 0, moi[k] or 0 if type(a) == "number" and type(b) == "number" and math.abs(a - b) > 1e-6 * math.max(1, math.abs(a)) and b == b then r[k] = { a, b } end end return r end
function FLIP.thu(id)            -- rê chuột vào một nút: thêm hoặc bỏ thì đổi gì
	local node = build.spec.nodes[id] if not node then error("Không có nút này") end
	local f, goc = build.calcsTab:GetMiscCalculator() local mot, ca, n = {}, nil, 0
	if node.alloc then
		mot = so(goc, f({ removeNodes = { [node] = true } }, true)) local t = {} for _, x in ipairs(node.depends or {}) do t[x] = true n = n + 1 end if n > 1 then ca = so(goc, f({ removeNodes = t }, true)) end
	else
		mot = so(goc, f({ addNodes = { [node] = true } }, true)) local p = node.path and build.spec:GetEffectiveAllocationPath(node) if p then local t = {} for _, x in ipairs(p) do t[x] = true n = n + 1 end if n > 1 then ca = so(goc, f({ addNodes = t }, true)) end end
	end
	local duong = {} if not node.alloc and node.path then for _, x in ipairs(build.spec:GetEffectiveAllocationPath(node) or {}) do duong[#duong + 1] = x.id end end
	return { co = node.alloc and true or false, mot = mot, ca = ca, n = n, duong = ds(duong) }
end
function FLIP.goiy(kieu, xa)     -- nút nào đáng lấy nhất: tính thử từng notable trong tầm
	local f, goc = build.calcsTab:GetMiscCalculator() local r, dem, g0 = {}, 0, lay(goc)
	for id, node in pairs(build.spec.nodes) do
		if not node.alloc and node.path and (node.type == "Notable" or node.type == "Keystone") and node.modKey ~= "" and not node.ascendancyName and #node.path <= xa and dem < 260 then
			dem = dem + 1 local t = {} for _, x in ipairs(node.path) do t[x] = true end
			local o = lay(f({ addNodes = t }, true)) local a, b = 0, 0
			if kieu == "def" then a, b = g0.TotalEHP or 0, o.TotalEHP or 0 else a, b = dps(g0), dps(o) end
			if b > a * 1.0005 then r[#r + 1] = { id = id, ten = node.dn, n = #node.path, tang = a > 0 and b / a - 1 or 0, moi = b - a } end
		end
	end
	table.sort(r, function(x, y) return x.moi / x.n > y.moi / y.n end) while #r > 30 do r[#r] = nil end return ds(r)
end
local function taoMon(chu) build.itemsTab:CreateDisplayItemFromRaw(chu, true) local it = build.itemsTab.displayItem if not it or not it.base then error("Không nhận ra món này. Chép nguyên chữ của món trong game, để tiếng Anh.") end return it end
function FLIP.soMon(chu)         -- thử món vào từng ô hợp, chưa mặc
	local it, r = taoMon(chu), {} local f, goc = build.calcsTab:GetMiscCalculator()
	for _, s in ipairs(build.itemsTab.orderedSlots) do
		if (not s.nodeId or build.spec.allocNodes[s.nodeId]) and s:IsShown() and not s.slotName:find("Rune #") and build.itemsTab:IsItemValidForSlot(it, s.slotName) then local cu = build.itemsTab.items[s.selItemId] r[#r + 1] = { o = s.slotName, cu = cu and (cu.title or cu.name) or nil, khac = so(goc, f({ repSlotName = s.slotName, repItem = it }, true)) } end
	end
	local m = FLIP.mon(it) build.itemsTab:SetDisplayItem() return { m = m, o = ds(r) }
end
function FLIP.mac(chu, o)
	local it = taoMon(chu) local slot = build.itemsTab.slots[o] build.itemsTab:AddItem(it, true) build.itemsTab:SetDisplayItem()
	if slot then slot:SetSelItemId(it.id) end build.itemsTab:PopulateSlots() build.itemsTab:AddUndoState() build.buildFlag = true return FLIP.xem()
end
function FLIP.coi(o) local s = build.itemsTab.slots[o] if s and s.selItemId ~= 0 then local it = build.itemsTab.items[s.selItemId] s:SetSelItemId(0) if it then build.itemsTab:DeleteItem(it) end end build.itemsTab:PopulateSlots() build.buildFlag = true return FLIP.xem() end
function FLIP.batO(o, b) local s = build.itemsTab.slots[o] if s and s.controls and s.controls.activate then s.active = b s.controls.activate.state = b build.itemsTab.activeItemSet[o].active = b end build.buildFlag = true return FLIP.xem() end
function FLIP.nhomGem(i, chu)    -- chu: mỗi dòng "Tên 20/0 1"; i = 0 là thêm nhóm mới
	local tab = build.skillsTab local truoc = #tab.socketGroupList tab:PasteSocketGroup(chu)
	if #tab.socketGroupList == truoc then error("Không nhận ra gem nào") end
	local moi = table.remove(tab.socketGroupList)
	if i > 0 and tab.socketGroupList[i] then moi.includeInFullDPS = tab.socketGroupList[i].includeInFullDPS moi.enabled = tab.socketGroupList[i].enabled tab.socketGroupList[i] = moi else table.insert(tab.socketGroupList, moi) i = #tab.socketGroupList local ch = tab.socketGroupList[build.mainSocketGroup or 1] if truoc == 0 or not ch or ch.source or ch == moi then build.mainSocketGroup = i end end
	tab:ProcessSocketGroup(moi) tab:AddUndoState() build.buildFlag = true return FLIP.xem()
end
function FLIP.gem(i, viec, v)
	local g = build.skillsTab.socketGroupList[i] if not g then error("Không có nhóm này") end
	if viec == "xoa" then table.remove(build.skillsTab.socketGroupList, i) if build.mainSocketGroup >= i then build.mainSocketGroup = math.max(1, build.mainSocketGroup - 1) end
	elseif viec == "chinh" then build.mainSocketGroup = i elseif viec == "bat" then g.enabled = v elseif viec == "full" then g.includeInFullDPS = v elseif viec == "chon" then g.mainActiveSkill = v g.mainActiveSkillCalcs = v end
	build.skillsTab:AddUndoState() build.buildFlag = true return FLIP.xem()
end
function FLIP.tenGem() local r = {} for id, g in pairs(build.data.gems) do if g.name and g.grantedEffect and not g.grantedEffect.hidden then r[#r + 1] = { g.name, g.grantedEffect.support and 1 or 0, g.naturalMaxLevel or 20 } end end table.sort(r, function(a, b) return a[1] < b[1] end) return r end
local CFG
function FLIP.cauhinh()
	CFG = CFG or LoadModule("Modules/ConfigOptions") local r, muc = {}, ""
	for _, v in ipairs(CFG) do
		if v.section then muc = v.section elseif v.var and v.label then
			local c = build.configTab.varControls[v.var] local hien = c and c:IsShown()
			if hien or build.configTab.input[v.var] ~= nil then
				local x = { m = muc, v = v.var, t = v.type, n = sach(v.label), g = build.configTab.input[v.var], p = build.configTab.placeholder[v.var] }
				if v.type == "list" then x.l = {} for i, z in ipairs(v.list) do x.l[i] = { z.val == nil and "" or z.val, sach(z.label) } end if v.defaultIndex and x.g == nil then x.g = v.list[v.defaultIndex].val end end
				if type(v.tooltip) == "string" then x.h = sach(v.tooltip) end if type(x.p) == "table" then x.p = nil end r[#r + 1] = x
			end
		end
	end
	return ds(r)
end
function FLIP.dat(v, g) build.configTab.input[v] = g build.configTab:BuildModList() build.configTab:AddUndoState() build.buildFlag = true return FLIP.xem() end
function FLIP.cay()              -- dữ liệu vẽ cây, chỉ xuất một lần lúc đóng gói
	local t, N, L = build.spec.tree, {}, {}
	for id, n in pairs(build.spec.nodes) do if n.x and n.y and n.type ~= "OnlyImage" then N[#N + 1] = { id, math.floor(n.x + .5), math.floor(n.y + .5), n.type, sach(n.dn or ""), n.sd or {}, n.ascendancyName or "", n.isAttribute and 1 or 0, n.icon or "", n.isMultipleChoiceOption and 1 or 0 } end end
	local thay = {}
	for id, a in pairs(t.nodes) do for _, c in ipairs(a.connections or {}) do local b = t.nodes[c.id]
		if b and a.x and b.x and not thay[b.id .. "-" .. a.id] and a.ascendancyName == b.ascendancyName and a.type ~= "ClassStart" and b.type ~= "ClassStart" and a.type ~= "OnlyImage" and b.type ~= "OnlyImage" then
			thay[a.id .. "-" .. b.id] = true local x, orb = { a.id, b.id }, c.orbit or 0
			if orb ~= 0 and t.orbitRadii[math.abs(orb) + 1] then
				local r = t.orbitRadii[math.abs(orb) + 1] * t.scaleImage local dx, dy = b.x - a.x, b.y - a.y local d = math.sqrt(dx * dx + dy * dy)
				if d < r * 2 then local p = math.sqrt(r * r - d * d / 4) * (orb > 0 and 1 or -1) x[3], x[4], x[5] = math.floor(a.x + dx / 2 + p * dy / d + .5), math.floor(a.y + dy / 2 - p * dx / d + .5), math.floor(r + .5) end
			elseif a.g == b.g and a.o == b.o and a.o and a.o > 0 then x[3], x[4], x[5] = math.floor(a.group.x * t.scaleImage + .5), math.floor(a.group.y * t.scaleImage + .5), math.floor(t.orbitRadii[a.o + 1] * t.scaleImage + .5) end
			L[#L + 1] = x
		end
	end end
	return { N = N, L = L }
end

function FLIP.unique(q)          -- tìm unique trong kho của PoB, trả nguyên chữ để thử hoặc mặc
	local r, k = {}, q:lower()
	for loai, l in pairs(data.uniques) do if type(l) == "table" then for _, raw in pairs(l) do if type(raw) == "string" then local n, b = raw:match("^%s*([^\r\n]+)[\r\n]+([^\r\n]+)") if n and (n:lower():find(k, 1, true) or b:lower():find(k, 1, true)) then r[#r + 1] = { ten = n, base = b, loai = loai, chu = "Rarity: UNIQUE\n" .. raw:gsub("^%s+", "") } end end end end end
	table.sort(r, function(a, b) return a.ten < b.ten end) while #r > 40 do r[#r] = nil end return ds(r)
end
function FLIP.suaMon(o) local s = build.itemsTab.slots[o] local it = s and build.itemsTab.items[s.selItemId] return it and it:BuildRaw() or "" end

-- Đánh thử: đặt mục tiêu tạm, đọc số của từng cú đánh, rồi trả cấu hình về như cũ
local LOAI5 = { "Physical", "Fire", "Cold", "Lightning", "Chaos" }
function FLIP.danh(t)
	local inp, cu = build.configTab.input, {}
	local dat = { enemyIsBoss = t.boss, enemyLevel = t.lv, enemyFireResist = t.f, enemyColdResist = t.c, enemyLightningResist = t.l, enemyChaosResist = t.x }
	for k, v in pairs(t.dk or {}) do if type(k) == "string" and k:match("^conditionEnemy%a+$") then dat[k] = v and true or nil end end
	local KH = { "enemyIsBoss", "enemyLevel", "enemyFireResist", "enemyColdResist", "enemyLightningResist", "enemyChaosResist" }
	for k in pairs(t.dk or {}) do if type(k) == "string" and k:match("^conditionEnemy%a+$") then KH[#KH + 1] = k end end
	for _, k in ipairs(KH) do cu[k] = inp[k] end
	for _, k in ipairs(KH) do inp[k] = dat[k] end
	local function tinh() build.configTab:BuildModList() build.buildFlag = true khung() end
	local ok, r = pcall(function()
		tinh()
		local p = build.calcsTab.mainOutput or {} local o, linh = p, nil
		if type(p.Minion) == "table" and (p.Minion.CombinedDPS or 0) > 0 and (p.CombinedDPS or 0) <= 0 then o = p.Minion linh = math.max(1, math.floor(p.ActiveMinionLimit or 1)) end
		local function n(v) return type(v) == "number" and v == v and v < 1e300 and v > -1e300 and v or 0 end
		local tay = {}
		for _, h in ipairs({ o.MainHand or false, o.OffHand or false, (not o.MainHand and not o.OffHand) and o or false }) do if h then
			local m = {} for _, k in ipairs(LOAI5) do if n(h[k .. "CritMax"]) > 0 or n(h[k .. "Max"]) > 0 then m[#m + 1] = { k, n(h[k .. "Min"]), n(h[k .. "Max"]), n(h[k .. "CritMin"]), n(h[k .. "CritMax"]), n(h[k .. "HitAverage"]), n(h[k .. "CritAverage"]) } end end
			if #m > 0 then tay[#tay + 1] = { m = ds(m), cc = n(h.CritChance), hc = n(h.HitChance or o.HitChance or 100), bl = n(h.BleedChanceOnHit), blc = n(h.BleedChanceOnCrit), po = n(h.PoisonChanceOnHit), poc = n(h.PoisonChanceOnCrit), ig = n(h.IgniteChanceOnHit), igc = n(h.IgniteChanceOnCrit) } end
		end end
		local dot = {}
		for _, k in ipairs({ "Bleed", "Poison", "Ignite" }) do local d, g = n(o[k .. "Damage"]), n(o[k .. "Duration"]) if n(o[k .. "DPS"]) > 0 then dot[#dot + 1] = { k, n(o[k .. "DPS"]), g, d, math.max(1, n(o[k .. "StacksMax"])) } end end
		local g = build.skillsTab.socketGroupList[build.mainSocketGroup]
		return { ten = g and sach(g.displayLabel or g.label or "") or "", tay = ds(tay), sp = n(o.HitSpeed) > 0 and n(o.HitSpeed) or n(o.Speed), hit = n(o.TotalDPS), tong = n(o.CombinedDPS), full = n(p.FullDPS), dot = ds(dot), cull = n(o.CullPercent), cm = math.max(1, n(o.CullMultiplier)), linh = linh,
			mau = data.monsterLifeTable[math.max(1, math.min(100, t.lv or 82))], ho = n(p.Life) + n(p.EnergyShield), con = n(p.NumberOfMitigatedDamagingHits), van = n(p.TotalNumberOfHits), nhip = n(p.enemySkillTime), hoi = n(p.LifeRegenRecovery) + n(p.LifeLeechGainRate) }
	end)
	for _, k in ipairs(KH) do inp[k] = cu[k] end tinh()
	if not ok then error(r) end
	return r
end
