-- QA tour player for the type_26 text (tools/tour.py runs it after warp.lua and measure.lua, on either ROM).
-- 0x00106390 draws one string: a0 = its first code, a1 = letters shown so far (-1: all). So a string counts as shown
-- when the game draws it, and is logged once as "TEXT <n1>_<n2>_<last offset>:<id>", the pack's fingerprint and row.
--   AUTO=1            play: every line is drawn whole, shot as <n1>_<id>.png once its bubble has opened, then Circle.
--                     MASH_GAP=60 also presses Circle in the pauses between lines (nothing drawn).
--   PLAIN=20          strings drawn without a typewriter: shoot each one that many frames after it first shows
--   VIEW='4,5,6'      string viewer: VIEW_WAIT (20) frames after the first text (or from frame VIEW_FROM on) the first
--                     string of each frame is replaced by these rows of its pack in turn, VIEW_STEP (12) frames each,
--                     one shot per row (view_004.png), then stop
--   BUBBLE=0          tutorial viewer (scene how_to_play): bubbles BUBBLE..BUBBLE_END (47), one shot each (bubble_00.png)
--   DONE='4,5,6'      stop DONE_WAIT (30) frames after all these rows of the pack with DONE_N1 rows were shot
local CTX = 0x002EC150 -- font slots of 0x24 bytes, text table pointer at +0x0C
local function peek16(a) return pcsx2.read16(a) end
local function peek32(a) return pcsx2.read32(a) end
local function text_at(at)
  local out = {}
  for i = 0, 1023 do
    local c = pcsx2.read8(at + i)
    if c == 0 then break end
    out[#out + 1] = string.char(c)
  end
  return table.concat(out)
end

local tables = {}
-- fingerprint, row and row count of the string at ptr; nil when it is in no loaded pack
local function locate(ptr)
  for slot = 0, 3 do
    local tbl = peek32(CTX + slot * 0x24 + 0x0C)
    if tbl > 0x100000 and tbl < 0x2000000 and ptr > tbl then
      local n1 = peek16(tbl)
      if n1 > 4 and n1 < 200 then
        local fp = string.format("%d_%d_%d", n1, peek16(tbl + 2), peek32(tbl + n1 * 4))
        local t = tables[tbl]
        if not t or t.fp ~= fp then
          t = { fp = fp, n1 = n1, row = {} }
          for i = 0, n1 - 1 do t.row[peek32(tbl + 4 + i * 4)] = i end
          tables[tbl] = t
        end
        local row = t.row[ptr - tbl]
        if row then return t, row, tbl end
      end
    end
  end
end

local view, view_at, view_from = nil, 1, VIEW_FROM
if VIEW then
  view = {}
  for s in tostring(VIEW):gmatch("%d+") do view[#view + 1] = tonumber(s) end
end

local seen, shot, left, open = {}, {}, {}, 0
for s in tostring(DONE or ""):gmatch("%d+") do left[tonumber(s)] = true open = open + 1 end
local current, since = nil, 0 -- the typed line on screen
local drawn, first = nil, true
local waiting = {} -- plain strings: name -> frame of the shot
local frame = 0

local function take(t, row)
  local name = string.format("%d_%03d", t.n1, row)
  if shot[name] then return end
  shot[name] = true
  L.shot(name)
  if t.n1 == DONE_N1 and left[row] then left[row] = nil open = open - 1 end
end

L.on_exec(0x00106390, function()
  local ptr = pcsx2.get_reg("a0")
  local t, row, tbl = locate(ptr)
  if not t then return end
  if view and not view_from and row >= 4 then view_from = frame + (VIEW_WAIT or 20) end
  if view and first and row >= 4 and view[view_at] and frame >= view_from then
    row = view[view_at]
    pcsx2.set_reg("a0", tbl + peek32(tbl + 4 + row * 4))
  end
  first = false
  local key = t.fp .. ":" .. row
  if not seen[key] then
    seen[key] = true
    L.log("TEXT " .. key)
    if PLAIN and row >= 4 then waiting[key] = { t = t, row = row, at = frame + PLAIN } end
  end
  if pcsx2.get_reg("a1") & 0xffffffff ~= 0xffffffff then drawn = { key = key, t = t, row = row } end
  if AUTO or view then pcsx2.set_reg("a1", 0xffffffff) end
end)

-- Tutorial bubbles are sprites: 0x0043AFC8 (ovl_3) draws line [0x008CD708] of the 48 in its table at 0x004447E0.
local bubble, bubble_from = BUBBLE, nil
if BUBBLE then
  L.on_exec(0x0043B050, function()
    bubble_from = bubble_from or frame + 40
    if frame >= bubble_from then pcsx2.write8(0x008CD708, bubble) end
  end)
end

-- Network screens a server would open: 0x003EDA60 (ovl_2) runs the state in task+0x30, step in task+0x31.
if NETSTATE then
  local done = false
  L.on_exec(0x003EDAFC, function()
    local task = pcsx2.get_reg("s1")
    pcsx2.write8(0x0029F0C0, 0) -- no connection error, or every screen turns into its error dialog
    if done or pcsx2.read8(task + 0x30) ~= 2 then return end -- 2: about to open the main menu
    done = true
    L.log("NETSTATE " .. NETSTATE .. " frame " .. frame)
    pcsx2.write8(task + 0x30, NETSTATE)
  end)
  -- The player data menu (state 8) waits for the server in its steps 2 and 14: go on to 3, the menu itself.
  L.on_exec(0x003F0484, function()
    local at = pcsx2.get_reg("s2") + 4
    local step = pcsx2.read8(at)
    if step == 2 or step == 13 or step == 14 then pcsx2.write8(at, 3) end
  end)
end

-- Lobby text (C strings of ovl_2) is drawn a line at a time by 0x003F6630(color, text): "TEXT lobby:<offset in ovl_2>".
-- The line with the server's error code is formatted first (0x003EE668), so its own address never shows.
-- The help strip of the network menus gets its text from the table at 0x003FF2B0: 0x003F8710(.., a2 = text) makes the
-- text object, 0x003EEF88 (network menu) and 0x003F1168 (player menu) give it another line (v0).
local function lobby(register)
  return function()
    if peek32(0x003F5FF8) ~= 0x0C0FD98C then return end -- another overlay
    local at = pcsx2.get_reg(register) & 0xffffffff
    if at < 0x003E1E80 or at > 0x00413000 then
      if text_at(at):sub(1, 4) ~= "MMBB" then return end
      at = 0x00410E18
    end
    if not seen[at] then
      seen[at] = true
      L.log(string.format("TEXT lobby:%06x", at - 0x003E1E80))
    end
  end
end
L.on_exec(0x003F6630, lobby("a1"))
L.on_exec(0x003F8710, lobby("a2"))
L.on_exec(0x003EEF88, lobby("v0"))
L.on_exec(0x003F1168, lobby("v0"))

-- DNAS=12, DNAS_END=46: the messages of the DNAS error screen (scene network, STATUS_VIEW=2), a shot each (dnas_12.png).
-- 0x003F8C70 draws it: a0 = row of the label, a1 = error number, a2 = row of the message.
if DNAS then
  local from
  L.on_exec(0x003F8C70, function()
    from = from or frame + 20
    pcsx2.set_reg("a0", DNAS % 2 == 0 and 10 or 11)
    pcsx2.set_reg("a2", DNAS)
  end)
  L.on_frame(function(n)
    if from and n > from and (n - from) % 10 == 0 then
      L.shot("dnas_" .. DNAS)
      DNAS = DNAS + 1
      if DNAS > DNAS_END then L.stop() end
    end
  end)
end

-- RANK=0..24: network rank on every screen. 0x00106BD8 turns a player's points into a rank by the table at 0x002415B8.
if RANK then
  L.on_exec(0x00106BD8, function()
    pcsx2.set_reg("a0", peek16(0x002415B8 + RANK * 4))
  end)
end

-- DIALOG=1: lobby dialogs from the first to the 42nd or DIALOG_END (scene network, MENU=15), one shot each
-- (dialog_3ff04c.png). At most 10 a boot: closed boxes are never freed, and the sprites run out. 0x003F57F0 draws one:
-- a1 = its lines (0 ends the list), a2 = buttons (0 none, 1 OK, else the byte that holds Yes/No), a3 = kind (0x80: not
-- centred). The kinds are those of the game's own calls; the server errors at the front are Yes/No dialogs of kind 2.
local DIALOGS = {
  "3ff04c p 2", "3ff074 p 2", "3ff09c p 2", "3ff0c4 p 2", "3ff0ec p 2", "3ff114 p 2", "3ff13c p 2", "3ff164 p 2",
  "3ff18c p 2", "3ff1b4 p 2", "3ff1dc p 2", "3ff204 p 2", "3ff22c p 2", "3ff254 p 2", "3ff27c p 2", "3ff2a0 1 2",
  "3ff2c0 p 0", "3ff2e8 1 2", "3ff300 p 0", "3ff330 0 1", "3ff350 p 2", "3ff370 p 2", "3ff390 p 2", "3ff3b0 0 1",
  "3ff3d0 1 2", "3ff3e0 1 2", "3ff400 1 2", "3ff408 1 2", "3ff630 1 1", "3ff638 p 1", "3ff650 p 1", "3ff658 p 2",
  "3ff670 1 2", "3ff680 p 1", "3ff688 p 2", "3ff6a0 p 2", "3ff6b8 0 128", "3ff6c8 1 2", "3ff6d0 1 2", "3ff6d8 p 128",
  "3ff6e8 1 2", "3ff6f0 1 2",
}
local dialog, dialog_from, dialog_open = DIALOG, nil, nil
if DIALOG then
  L.on_exec(0x003F57F0, function()
    dialog_from = dialog_from or frame + 40
    if frame < dialog_from or not DIALOGS[dialog] then return end
    if dialog_open ~= dialog then -- open it anew: its box and buttons are set up at step 0
      dialog_open = dialog
      pcsx2.write8(0x00412F70 + 0x1E, 0)
      pcsx2.write8(0x01E80000, 0) -- 0: No, 1: Yes
    end
    local lines, buttons, kind = DIALOGS[dialog]:match("(%x+) (%w) (%d+)")
    pcsx2.set_reg("a1", tonumber(lines, 16))
    pcsx2.set_reg("a2", buttons == "p" and 0x01E80000 or tonumber(buttons))
    pcsx2.set_reg("a3", tonumber(kind))
  end)
  L.on_frame(function(n)
    if dialog_from and n > dialog_from and (n - dialog_from) % 40 == 0 and DIALOGS[dialog] then
      L.shot("dialog_" .. DIALOGS[dialog]:sub(1, 6))
      dialog = dialog + 1
      if not DIALOGS[dialog] or dialog > (DIALOG_END or 99) then L.stop() end
    end
  end)
end

-- UTIL='15y;52o;36c;11,12': texts of Sony's setup utility (NTGUI2.ELF) in its own dialog, a shot per group (util_15y.png).
-- A number is an index of its string table, as get_string(0x00132DD8) takes it. y: a text that brings a caption, Yes and
-- No; o: a caption and one button; c: a caption alone (progress windows; an OK button is added). No letter: lines of
-- its pages and of the scrolling text, put under a caption and broken at 32 columns. Scene network, INPUTS='560:down 670:circle'. 0x0012BA88 opens a dialog: a0 = kind
-- (1 Yes/No, 2 OK, 5 Cancel), a3 = text, t0 = what to do with the answer. Cross on the first menu page opens one.
local ROOM = 0x01E80000
local function put(at, text)
  for i = 1, #text do pcsx2.write8(at + i - 1, text:byte(i)) end
  pcsx2.write8(at + #text, 0)
end
-- breaks at spaces, or between Japanese letters (3 bytes of UTF-8, two columns)
local function fold(text, columns)
  local lines, line, wide = {}, "", 0
  for word in text:gsub("([\224-\239][\128-\191][\128-\191])", "%1\1"):gmatch("[^ \1\n]+[ \1\n]?") do
    local last = word:sub(-1)
    local body = word:gsub("[\1\n]", "")
    local w = 0
    for c in body:gmatch("[%z\1-\127\194-\244][\128-\191]*") do w = w + (#c > 1 and 2 or 1) end
    if wide + w > columns + 1 and wide > 0 then lines[#lines + 1], line, wide = line, "", 0 end
    line, wide = line .. body, wide + w
    if last == "\n" then lines[#lines + 1], line, wide = line, "", 0 end
  end
  if line ~= "" then lines[#lines + 1] = line end
  return table.concat(lines, "\n")
end
if UTIL then
  local groups, at = {}, 1
  for g in tostring(UTIL):gmatch("[^;]+") do groups[#groups + 1] = g end
  local opened, pressed = nil, 0
  L.on_exec(0x0012BA88, function()
    if peek32(0x00132DEC) ~= 0x8C820000 or not groups[at] then return end
    local ids, lines = {}, {}
    for s in groups[at]:gmatch("%d+") do
      ids[#ids + 1] = tonumber(s)
      lines[#lines + 1] = text_at(peek32(0x01030BE8 + s * 4))
    end
    local mark, kind = groups[at]:match("%a"), 2
    if mark == "y" then
      kind = 1
    elseif mark == "c" then
      lines[1] = lines[1]:gsub("\n", "\nOK\n", 1)
    elseif not mark then
      for i, line in ipairs(lines) do lines[i] = fold(line, 32) end
      table.insert(lines, 1, "Text " .. groups[at] .. "\nOK")
    end
    put(ROOM, table.concat(lines, "\n"))
    for _, id in ipairs(ids) do L.log("TEXT setup:" .. id) end
    pcsx2.set_reg("a0", kind)
    pcsx2.set_reg("a3", ROOM)
    pcsx2.set_reg("t0", 0x0012BA40) -- jr ra: whatever is answered, stay on the menu
    opened = frame
  end)
  L.on_frame(function(n)
    if n < (UTIL_FROM or 1450) then return end
    if not opened then
      if n - pressed >= 60 then L.press("cross", 4) pressed = n end
    elseif n - opened == 50 then
      L.shot("util_" .. groups[at]:gsub(",", "_"))
      at = at + 1
      if not groups[at] then L.stop() end
    elseif n - opened == 54 then
      L.press("circle", 4)
    elseif n - opened > 54 and n - opened >= 100 then
      opened, pressed = nil, 0
    end
  end)
end

-- NFTEXT='5600;301,302': messages of the browser utility (NF25_CD.ELF, numbers of NF/MESSAGE.INI) in its own dialog,
-- one shot per group (nf_5600.png), each message on lines of its own. Scene network,
-- INPUTS='560:down 610:down 670:circle'. The first dialog the utility opens is called at 0x0012C9E8; a branch written
-- behind the call opens it again and again. Its message loop (0x0019F650) ends on event 7 for its own window.
if NFTEXT then
  local groups, at, opened, close = {}, 1, nil, false
  for g in tostring(NFTEXT):gmatch("[^;]+") do groups[#groups + 1] = g end
  local function message(id)
    local gp = pcsx2.get_reg("gp") & 0xffffffff
    for _, t in ipairs({ { 0x37BC, 0x37B8 }, { 0x37C4, 0x37C0 } }) do
      local entry = peek32(gp - t[1])
      for i = 0, peek32(gp - t[2]) - 1 do
        if peek32(entry + i * 8) == id then return text_at(peek32(entry + i * 8 + 4)) end
      end
    end
    return "?"
  end
  L.on_exec(0x0012C9E4, function()
    if peek32(0x0012C9E8) ~= 0x0C04DD2C or not groups[at] then return end -- jal 001374B0: the utility is loaded
    local lines = {}
    for s in groups[at]:gmatch("%d+") do
      lines[#lines + 1] = message(tonumber(s))
      L.log("TEXT browser:" .. s)
    end
    local text = table.concat(lines, "\n") -- the utility turned <BR> into line breaks when it loaded the file
    local _, breaks = text:gsub("\n", "\n")
    -- Closed windows are not wiped, so make each as large as the last: 9 lines, 38 columns or more.
    text = text .. ("\n"):rep(8 - breaks)
    put(ROOM, text .. (" "):rep(38 - #text:match("[^\n]*$")))
    pcsx2.set_reg("a0", 0)
    pcsx2.set_reg("a1", ROOM)
    pcsx2.write32(0x0012C9E4, 0x24060000) -- addiu a2, zero, 0: one OK button
    pcsx2.write32(0x0012C9F0, 0x1000FFFC) -- b 0012C9E4
    pcsx2.write32(0x0012C9F4, 0)
    opened = frame
  end)
  L.on_exec(0x0019F6A4, function()
    if not close then return end
    close = false
    local event = pcsx2.get_reg("sp")
    pcsx2.write32(event, 7)
    pcsx2.write32(event + 4, pcsx2.get_reg("s0"))
    pcsx2.write32(event + 0x1C, 4)
    pcsx2.set_reg("v0", 1)
  end)
  L.on_frame(function(n)
    if opened and n - opened == 40 then
      L.shot("nf_" .. groups[at]:gsub(",", "_"))
      at = at + 1
      if not groups[at] then L.stop() end
      opened, close = nil, true
    end
  end)
end

-- SIGN=196: battle scene, instead of READY the match shows this entry of the table at 0x00440DD0 (12 bytes: layout,
-- texture, animation). 196 is the sign for a lost connection, which only an online match shows. 0x003F5868 puts up sign
-- a1 on side a0, called from 0x003E4DE8 with a0 = 2 (both sides) for 196.
if SIGN then
  L.on_exec(0x003F5868, function()
    if peek32(0x003E4DE8) ~= 0x0C0FD61A or pcsx2.get_reg("a1") & 0xffff ~= 138 then return end -- READY of ovl_3 only
    pcsx2.set_reg("a0", 2)
    pcsx2.set_reg("a1", SIGN)
    pcsx2.set_reg("a2", 0)
  end)
end

-- SPRITES='209:<32 hex digits> ..': the texture lettering, as the number of sprites of its layout and its 16-byte record
-- (four words). 0x0011D430 plays animation a2 of the 2D layout at a1 and calls 0x0011E738 for each part: a1 = part
-- (byte 4: its type, half 6: its number), t1 = layout, t2 = its sprite list after the count. The game often copies the
-- record of one sprite over another before it draws that one, so the record says what is shown, not the number.
-- 0x001155A0 uploads the texture at a0. The first time a listed record is drawn with a texture it is logged as
-- "SPR <count> <record> <layout> <texture> <shot>" and shot as g<frame>.png 12 to 24 frames later.
if SPRITES then
  local want, drawn_at, tex, shots = {}, {}, 0, {}
  for s in SPRITES:gmatch("%d+:%x+") do want[s] = true end
  L.on_exec(0x001155A0, function() tex = pcsx2.get_reg("a0") & 0xffffffff end)
  L.on_exec(0x0011E738, function()
    local layout = pcsx2.get_reg("t1") & 0xffffffff
    local list = (pcsx2.get_reg("t2") & 0xffffffff) - 8
    local item = pcsx2.get_reg("a1") & 0xffffffff
    if pcsx2.read8(item + 4) ~= 4 or list < 0x100000 or list > 0x1FFFF00 then return end
    local at = list + 8 + 16 * pcsx2.read16(item + 6)
    local name = string.format("%d:%08x%08x%08x%08x", peek32(list), peek32(at), peek32(at + 4), peek32(at + 8), peek32(at + 12))
    if not want[name] then return end
    local key = string.format("%s %x %x", name, layout, tex)
    if drawn_at[key] then return end
    drawn_at[key] = true
    local at = frame + 24
    for f = frame + 12, frame + 24 do if shots[f] then at = f break end end
    shots[at] = true
    L.log(string.format("SPR %s %x %x %d", name:gsub(":", " "), layout, tex, at))
  end)
  L.on_frame(function(n)
    if shots[n] then L.shot(string.format("g%06d", n)) end
  end)
end

-- POKE='30a628=05 ..': bytes written every frame (hex address=hex value)
local pokes = {}
for at, val in (POKE or ""):gmatch("(%x+)=(%x+)") do pokes[tonumber(at, 16)] = tonumber(val, 16) end
L.on_frame(function()
  for at, val in pairs(pokes) do pcsx2.write8(at, val) end
end)

local quiet = 0
L.on_frame(function(n)
  frame = n
  if bubble_from and n > bubble_from and (n - bubble_from) % 12 == 0 then
    L.shot(string.format("bubble_%02d", bubble))
    bubble = bubble + 1
    if bubble > (BUBBLE_END or 47) then L.stop() end
  end
  if view_from and n >= view_from then
    local step = VIEW_STEP or 12
    local k = n - view_from
    if k % step == step - 1 and view[view_at] then
      L.shot(string.format("view_%03d", view[view_at]))
      view_at = view_at + 1
      if not view[view_at] then L.stop() end
    end
  end
  for key, w in pairs(waiting) do
    if n >= w.at then
      take(w.t, w.row)
      waiting[key] = nil
    end
  end
  if AUTO then
    if drawn then
      quiet = 0
      if not current or current.key ~= drawn.key then current, since = drawn, n end
      local age = n - since
      if age == 26 then take(drawn.t, drawn.row) end
      if age >= 28 and (age - 28) % 24 == 0 and L.route_done() then L.press("circle", 6) end
    else
      current = nil
      quiet = quiet + 1
      if MASH_GAP and quiet % MASH_GAP == 0 and L.route_done() then L.press("circle", 6) end
    end
  end
  if DONE and open == 0 then
    DONE_WAIT = (DONE_WAIT or 30) - 1
    if DONE_WAIT == 0 then L.stop() end
  end
  drawn, first = nil, true
end)
