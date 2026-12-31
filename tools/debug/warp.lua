-- Debug warp & string viewer for Twinkle Star Sprites: La Petite Princesse (PS2, SLPS-25534).
-- Usage:
--   python -X utf8 "$SKILL/scripts/emu.py" ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='story_ch01'" --frames 900 --sheet
-- Options (--var NAME=VAL):
--   SCENE='name'      Warp from cold boot to named scene (nil/empty: monitor SCENE_FLAG only, e.g. --sav-cases).
--   GAME='8C=03'      Extra bytes at 0x0029F000 for the warp (hex offset=hex value, space separated): 8C/8D P1/P2 character.
--   SCENE_FLAG=addr  RAM byte address checked for SCENE_OK / SCENE_FAIL (passed by scene_states.py).
--   SCENE_VAL=val     Expected byte at SCENE_FLAG once scene is reached.
--   GOD=1             Pin P1 battle life >= 4 and prevent P1 KO in ovl_3.
--   FAST=1            Unlock all characters/gallery/modes in RAM (0x0029F000).
--   TEXTCOV=1         Log every type_26 string lookup at 0x001054D0 as "TEXT <n1>_<n2>:<id>".
--   VIEW_STR=N        Override type_26 string id (>= 4) at 0x001054D0 to display string N in the game's own box.
--   VIEW_LIST='4,5,6' Cycle through comma-separated string ids (or VIEW_START/VIEW_END), advancing every VIEW_STEP frames
--                     and taking a shot per string (for bulk string-viewer runs).
--   VIEW_START=A, VIEW_END=B, VIEW_STEP=60, VIEW_SHOTS=1

local function peek(a) return pcsx2.read8(a) end
local function peek16(a) return pcsx2.read16(a) end
local function peek32(a) return pcsx2.read32(a) end
local function poke(a, v) pcsx2.write8(a, v) end
local function poke16(a, v) pcsx2.write16(a, v) end
local function poke32(a, v) pcsx2.write32(a, v) end

-- Key SLPS_255.34 RAM addresses (verified against SLPS_255.34 & ovl_0..4)
local ADDR_CUR_TASK = 0x0032D290  -- pointer to currently executing task struct
local ADDR_DIRECTOR = 0x00100640  -- main overlay director function
local ADDR_GAME     = 0x0029F000  -- global game parameters & unlock flags
local ADDR_MC_UI    = 0x0032B285  -- MC dialog state (0x0032A860 + 0xA25): non-zero while MC prompt active
local ADDR_FONT_CTX = 0x002EC150  -- type_26 font slot 0 (+0x0C = TextTable ptr)
local ADDR_GET_STR  = 0x001054D0  -- type_26 get_string_ptr($a0 = id, $a1 = slot)

-- Overlay signatures at 0x003E1E80..0x003E1EA4 (for overlay identification)
-- ovl_0: 0x003E1E80=27BDFFF0, 0x003E1E94=24050001? Let's detect by 0x003E1EA0 or tracking loaded ovl_id.
local loaded_ovl = -1

-- Unlock all characters, Gallery art, and NEOGEO mode in RAM
local function unlock_all()
  poke(ADDR_GAME + 0x97, 1)  -- Story cleared
  poke(ADDR_GAME + 0xB4, 1)
  poke(ADDR_GAME + 0xB5, 1)
  poke(ADDR_GAME + 0xB6, 1)
  poke(ADDR_GAME + 0xB7, 1)
  poke(ADDR_GAME + 0xB8, 1)  -- Full unlock (Gallery / NEOGEO)
  poke(ADDR_GAME + 0xB9, 1)
  poke(ADDR_GAME + 0xBA, 1)
  poke(ADDR_GAME + 0xBB, 1)
end

-- Story chapter opponent IDs (index 0..11 via ovl_3 lookup table @ 0x004438F0)
local STORY_OPPS = {
  [1] = 9, [2] = 6, [3] = 12, [4] = 4, [5] = 10, [6] = 11,
  [7] = 8, [8] = 7, [9] = 13, [10] = 1, [11] = 5, [12] = 3,
}

-- Scene definitions:
--   kind: 'mc' (no warp, stop at boot MC dialog), 'dir' (warp at director 0x00100640)
--   state: top-level director state (0=ovl_0, 3=ovl_1, 6=ovl_2, 0x0D=ovl_3, 0x10=ovl_4)
--   p18 / p19: director+0x18 (ovl_1 param: 0=OP, 1=Title) / director+0x19 (ovl_2 menu_id)
--   game: table of offsets relative to ADDR_GAME (0x0029F000)
--   unlock: set all unlock flags before entering
--   post: optional post-load action ('credits', 'win_quote', 'battle_pause', 'battle_abort', 'key_assign', 'gallery_art', 'option_reset')
local SCENES = {
  mc_dialog      = { kind = "dir", state = 0 },
  boot_logos     = { kind = "dir", state = 0, post = "dismiss_mc" },
  title          = { kind = "dir", state = 3, p18 = 1, unlock = true },
  title_menu     = { kind = "dir", state = 3, p18 = 1, unlock = true, post = "title_menu" },
  mode_select    = { kind = "dir", state = 6, p19 = 3, unlock = true },
  char_select    = { kind = "dir", state = 6, p19 = 4, unlock = true, game = { [0x82] = 0, [0x92] = 0, [0x93] = 0xFF } },
  vs_char_select = { kind = "dir", state = 6, p19 = 5, unlock = true, game = { [0x82] = 2, [0x8C] = 0, [0x8D] = 1, [0x92] = 0, [0x93] = 1 } },
  stage_select   = { kind = "dir", state = 6, p19 = 5, unlock = true, game = { [0x82] = 2, [0x8C] = 0, [0x8D] = 1, [0x92] = 0, [0x93] = 1 }, post = "stage_select" },
  continue_screen= { kind = "dir", state = 6, p19 = 6, unlock = true, game = { [0x82] = 0, [0x8B] = 1, [0x8C] = 0, [0x8D] = 9, [0x92] = 0, [0x93] = 0xFF } },
  option         = { kind = "dir", state = 6, p19 = 7, unlock = true },
  key_assign     = { kind = "dir", state = 6, p19 = 7, unlock = true, post = "key_assign" },
  option_reset   = { kind = "dir", state = 6, p19 = 7, unlock = true, post = "option_reset" },
  option_rank_clear = { kind = "dir", state = 6, p19 = 7, unlock = true, post = "option_rank_clear" },
  ranking        = { kind = "dir", state = 6, p19 = 8, unlock = true },
  challenger     = { kind = "dir", state = 6, p19 = 9, unlock = true, game = { [0x82] = 0, [0x8B] = 1, [0x8C] = 0, [0x8D] = 9, [0x92] = 0, [0x93] = 0xFF } },
  gallery        = { kind = "dir", state = 6, p19 = 16, unlock = true },
  gallery_art    = { kind = "dir", state = 6, p19 = 16, unlock = true, post = "gallery_art" },
  network        = { kind = "dir", state = 6, p19 = 10, unlock = true },
  how_to_play    = { kind = "dir", state = 0x0D, unlock = true, game = { [0x82] = 5, [0x8B] = 0, [0x8C] = 0, [0x8D] = 9, [0x92] = 0, [0x93] = 0xFF, [0x98] = 0 } },
  story_prologue = { kind = "dir", state = 0x0D, unlock = true, game = { [0x82] = 1, [0x8B] = 0, [0x8C] = 0, [0x8D] = 9, [0x92] = 0, [0x93] = 0xFF, [0x98] = 0 } },
  battle         = { kind = "dir", state = 0x0D, unlock = true, game = { [0x82] = 0, [0x8B] = 0, [0x8C] = 0, [0x8D] = 9, [0x92] = 0, [0x93] = 0xFF, [0x98] = 1 } },
  battle_pause   = { kind = "dir", state = 0x0D, unlock = true, game = { [0x82] = 0, [0x8B] = 0, [0x8C] = 0, [0x8D] = 9, [0x92] = 0, [0x93] = 0xFF, [0x98] = 1 }, post = "battle_pause" },
  battle_abort   = { kind = "dir", state = 0x0D, unlock = true, game = { [0x82] = 0, [0x8B] = 0, [0x8C] = 0, [0x8D] = 9, [0x92] = 0, [0x93] = 0xFF, [0x98] = 1 }, post = "battle_abort" },
  win_quote      = { kind = "dir", state = 0x0D, unlock = true, game = { [0x82] = 0, [0x8B] = 0, [0x8C] = 0, [0x8D] = 9, [0x92] = 0, [0x93] = 0xFF, [0x96] = 0, [0x98] = 1 }, post = "win_quote" },
  true_ending    = { kind = "dir", state = 0x10, unlock = true, game = { [0x82] = 1, [0x8C] = 0, [0x92] = 0, [0x93] = 0xFF } },
  credits        = { kind = "dir", state = 0x10, unlock = true, game = { [0x82] = 1, [0x8C] = 0, [0x92] = 0, [0x93] = 0xFF }, post = "credits" },
}

for ch = 1, 12 do
  SCENES[string.format("story_ch%02d", ch)] = {
    kind = "dir", state = 0x0D, unlock = true,
    game = { [0x82] = 1, [0x8B] = 1, [0x8C] = 0, [0x8D] = STORY_OPPS[ch], [0x92] = 0, [0x93] = 0xFF, [0x98] = 0 },
  }
end

for c = 1, 15 do
  SCENES[string.format("char_end_%02d", c)] = {
    kind = "dir", state = 0x10, unlock = true,
    game = { [0x82] = 0, [0x8C] = c - 1, [0x92] = 0, [0x93] = 0xFF },
  }
end

local no_scene = SCENE == nil or SCENE == ""
local cfg = not no_scene and SCENES[SCENE] or nil
if not no_scene and not cfg then error("warp.lua: no scene " .. tostring(SCENE)) end
-- GAME='8C=03 8D=09': extra bytes for the scene's `game` table (hex offset=hex value), e.g. another character
if cfg and GAME then
  cfg.game = cfg.game or {}
  for off, val in GAME:gmatch("(%x+)=(%x+)") do cfg.game[tonumber(off, 16)] = tonumber(val, 16) end
end
if cfg and MENU then cfg.p19 = MENU end -- MENU=11: another ovl_2 menu id

local warped = no_scene
local director_ptr = 0
local mc_dismiss_step = 0
local mc_dismiss_frame = 0
local post_done = false
local post_step = 0
local post_wait = 0

-- Track overlay loads cleanly at 0x00100598 ($a0 = overlay index 0..4)
L.on_exec(0x00100598, function()
  loaded_ovl = pcsx2.get_reg("a0")
  if DIAG then L.log(string.format("OVL_LOAD %d frame %d", loaded_ovl, L.frame)) end
end)

-- Hook master director 0x00100640 to apply warp on its first tick (state 0, clean heap)
L.on_exec(ADDR_DIRECTOR, function()
  local s0 = peek32(ADDR_CUR_TASK)
  if s0 ~= 0 then director_ptr = s0 end
  if not warped and cfg and cfg.kind == "dir" and s0 ~= 0 then
    local st = peek16(s0 + 0x14)
    if st == 0 then
      if cfg.unlock then unlock_all() end
      if cfg.game then
        for off, val in pairs(cfg.game) do
          if off == 0xA8 or off == 0xAC then
            poke32(ADDR_GAME + off, val)
          else
            poke(ADDR_GAME + off, val)
          end
        end
      end
      if cfg.p18 ~= nil then poke(s0 + 0x18, cfg.p18) end
      if cfg.p19 ~= nil then poke(s0 + 0x19, cfg.p19) end
      poke16(s0 + 0x14, cfg.state)
      warped = true
      L.log(string.format("WARP %s frame %d dir=0x%08X state=0x%X", SCENE, L.frame, s0, cfg.state))
    end
  end
end)

-- Post-warp overlay hooks:
-- 1) ovl_4 credits skip: hook 0x003E1E94 (before jr $a0 in ovl_4's dispatcher 0x003E1E80) so state 3 jumps straight to state 4 (Credits 0x003E5760)
L.on_exec(0x003E1E94, function()
  if loaded_ovl == 4 and cfg and cfg.post == "credits" and not post_done then
    local s0 = peek32(ADDR_CUR_TASK)
    if s0 ~= 0 and peek(s0 + 0x14) == 3 then
      poke16(s0 + 0x12, 1)
      poke(s0 + 0x14, 4)
      post_done = true
      L.log("POST credits skip -> state 4 frame " .. L.frame)
    end
  end
end)

-- 2) ovl_3 battle hooks: win_quote / battle_pause / battle_abort
L.on_exec(0x003E28C0, function()
  if loaded_ovl ~= 3 or not cfg or not cfg.post then return end
  local s3 = peek32(ADDR_CUR_TASK)
  if s3 == 0 then return end
  local st = peek(s3 + 0x1A)
  if cfg.post == "win_quote" and not post_done and st == 3 then
    -- Battle active: jump cleanly to state 0x14 (launch Win Quote!) with P1 winner
    poke(ADDR_GAME + 0x96, 0)
    poke(s3 + 0x1A, 0x14)
    post_done = true
    L.log("POST win_quote -> state 0x14 frame " .. L.frame)
  elseif (cfg.post == "battle_pause" or cfg.post == "battle_abort") and not post_done and st == 3 then
    post_done = true
    L.press("-", 10)
    L.press("start", 6)
    if cfg.post == "battle_abort" then
      L.press("-", 45)
      L.press("up", 6)
      L.press("-", 25)
      L.press("circle", 6)
    end
    L.log("POST " .. cfg.post .. " queued frame " .. L.frame)
  end
end)

-- 3) ovl_2 stage_select helper: mirror P1's confirmed state into P2's slot at 0x003E8608 so 2P VS Char Select advances to Stage Select
L.on_exec(0x003E8608, function()
  if loaded_ovl == 2 and cfg and cfg.post == "stage_select" then
    local s1 = pcsx2.get_reg("a0")
    local s4 = peek32(s1 + 0xF8)
    if s4 ~= 0 then
      local p1st = peek(s4 + 8)
      if p1st >= 4 and peek(s4 + 0x10) < p1st then
        poke(s4 + 0x10, p1st)
      end
    end
  end
end)

-- Text coverage & string viewer hook at 0x001054D0 (get_string_ptr($a0 = id, $a1 = slot))
local seen_text = {}
local view_ids = nil
local view_idx = 1
local view_last_step = -99999
if VIEW_LIST and VIEW_LIST ~= "" then
  view_ids = {}
  for s in tostring(VIEW_LIST):gmatch("[^,]+") do
    view_ids[#view_ids + 1] = tonumber(s)
  end
elseif VIEW_START and VIEW_END then
  view_ids = {}
  for id = VIEW_START, VIEW_END do
    view_ids[#view_ids + 1] = id
  end
end

if TEXTCOV or VIEW_STR or view_ids then
  L.on_exec(ADDR_GET_STR, function()
    local id = pcsx2.get_reg("a0")
    local slot = pcsx2.get_reg("a1")
    local tbl = peek32(ADDR_FONT_CTX + slot * 0x24 + 0x0C)
    if tbl == 0 then return end
    local n1 = peek16(tbl)
    local n2 = peek16(tbl + 2)
    if id >= 4 then
      local override = VIEW_STR
      if view_ids and #view_ids > 0 then
        override = view_ids[view_idx]
      end
      if override and override >= 4 and override < n1 then
        pcsx2.set_reg("a0", override)
        id = override
      end
    end
    if TEXTCOV or VIEW_STR or view_ids then
      local key = string.format("%d_%d:%d", n1, n2, id)
      if not seen_text[key] then
        seen_text[key] = true
        L.log("TEXT " .. key)
      end
    end
  end)
end

-- Opt-in cheats
local function cheats()
  if FAST then unlock_all() end
  if GOD and loaded_ovl == 3 then
    -- Keep P1 hearts >= 4 and prevent P1 KO during battle
    if peek(0x00446FAE) > 0 and peek(0x00446FAE) < 4 then
      poke(0x00446FAE, 4)
    end
    poke(0x00446FB5, 0)
  end
end

local last_ok = nil
L.on_frame(function(n)
  cheats()

  -- For mc_dialog scene: mark warped once MC dialog is actually visible
  if not warped and cfg and cfg.kind == "mc" then
    if peek(ADDR_MC_UI) ~= 0 then
      warped = true
      L.log("WARP mc_dialog frame " .. n)
    end
  end

  -- Auto-dismiss boot MC prompt for all non-mc scenes
  if not warped and cfg and cfg.kind == "dir" then
    local mc_st = peek(ADDR_MC_UI)
    if mc_st ~= 0 and mc_dismiss_step == 0 and L.route_done() then
      -- First prompt: "Create save data? Yes / No" -> move right to No and press Circle, then Circle on notice
      L.press("-", 20)
      L.press("right", 6)
      L.press("-", 25)
      L.press("circle", 6)
      L.press("-", 55)
      L.press("circle", 6)
      mc_dismiss_step = 1
      mc_dismiss_frame = n
    elseif mc_st ~= 0 and mc_dismiss_step == 1 and n - mc_dismiss_frame > 130 and L.route_done() then
      -- Safety tap if an extra prompt appeared
      L.press("circle", 6)
      L.press("-", 30)
      mc_dismiss_frame = n
    end
  end

  -- Post-load menu navigation / MC dismiss
  if warped and cfg and cfg.post and not post_done then
    if cfg.post == "dismiss_mc" and loaded_ovl == 0 then
      local mc_st = peek(ADDR_MC_UI)
      if mc_st ~= 0 and mc_dismiss_step == 0 and L.route_done() then
        L.press("-", 20); L.press("right", 6); L.press("-", 25); L.press("circle", 6); L.press("-", 55); L.press("circle", 6)
        mc_dismiss_step = 1
        post_done = true
      end
    elseif cfg.post == "title_menu" and loaded_ovl == 1 and n > 320 and L.route_done() then
      L.press("start", 6)
      post_done = true
    elseif cfg.post == "key_assign" and loaded_ovl == 2 and n > 320 and L.route_done() then
      for _ = 1, 5 do L.press("up", 6); L.press("-", 18) end
      L.press("circle", 6)
      post_done = true
    elseif cfg.post == "option_reset" and loaded_ovl == 2 and n > 320 and L.route_done() then
      L.press("up", 6); L.press("-", 18)
      L.press("up", 6); L.press("-", 18)
      L.press("circle", 6)
      post_done = true
    elseif cfg.post == "option_rank_clear" and loaded_ovl == 2 and n > 320 and L.route_done() then
      L.press("up", 6); L.press("-", 18)
      L.press("circle", 6)
      post_done = true
    elseif cfg.post == "stage_select" and loaded_ovl == 2 and n > 380 and L.route_done() then
      -- Confirm P1 char + difficulty; the 0x003E8608 hook mirrors P1's confirm into P2 -> Stage Select cards,
      -- then press down to highlight a stage card (shows stage name banner).
      L.press("circle", 6); L.press("-", 44)
      L.press("circle", 6); L.press("-", 80)
      L.press("down", 6)
      post_done = true
    elseif cfg.post == "gallery_art" and loaded_ovl == 2 and n > 350 and L.route_done() then
      L.press("circle", 6); L.press("-", 25)
      L.press("circle", 6)
      post_done = true
    end
  end

  -- Diagnostic logging when DIAG=1
  if DIAG and n % 120 == 0 then
    local tbl = peek32(ADDR_FONT_CTX + 0x0C)
    local n1 = tbl ~= 0 and peek16(tbl) or 0
    local n2 = tbl ~= 0 and peek16(tbl + 2) or 0
    local dst = director_ptr ~= 0 and peek16(director_ptr + 0x14) or -1
    L.log(string.format("DIAG f=%d ovl=%d dir_st=0x%X mc=%d mode=%d opp=%d tbl=0x%08X(%d,%d)",
      n, loaded_ovl, dst, peek(ADDR_MC_UI), peek(ADDR_GAME + 0x82), peek(ADDR_GAME + 0x95), tbl, n1, n2))
  end

  -- Bulk string viewer cycling
  if view_ids and warped and L.frame >= (VIEW_DELAY or 750) then
    local step = VIEW_STEP or 45
    if n - view_last_step >= step then
      if view_last_step > 0 and VIEW_SHOTS then
        L.shot(string.format("str_%03d.png", view_ids[view_idx]))
      end
      if view_last_step > 0 then
        view_idx = view_idx + 1
        if view_idx > #view_ids then
          L.stop()
          return
        end
        if VIEW_ADVANCE then
          L.press("circle", 6)
        end
      end
      view_last_step = n
    end
  end

  -- Proof flag check (scene_states.py)
  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last_ok then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last_ok = ok
    end
  end
end)
