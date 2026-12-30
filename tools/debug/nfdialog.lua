-- NetFront dialog viewer: shows any title and text in the browser utility's own dialog. The first dialog the utility opens
-- (the MMBB question) calls 001374B0(title, text, buttons, 1) with no title; here it gets the title, text and button
-- set (0: one OK button) that the error dialogs pass to the same function. Emulator memory only.
--   --var "NF_TITLE='Connection Error'" --var "NF_TEXT='The connection was canceled.'"  after warp.lua and measure.lua
local ROOM = 0x01e80000

local function put(at, text)
  for i = 1, #text do pcsx2.write8(at + i - 1, text:byte(i)) end
  pcsx2.write8(at + #text, 0)
end

L.on_exec(0x12c9e4, function()
  if pcsx2.read32(0x12c9e8) ~= 0x0c04dd2c then return end -- jal 001374B0: the utility's code is loaded
  for i = 0, 0x3ff, 4 do
    if pcsx2.read32(ROOM + i) ~= 0 then L.log("NF dialog: memory in use at " .. string.format("%x", ROOM + i)) return end
  end
  put(ROOM, NF_TITLE)
  put(ROOM + 0x100, NF_TEXT)
  pcsx2.set_reg("a0", ROOM)
  pcsx2.set_reg("a1", ROOM + 0x100)
  pcsx2.write32(0x12c9e4, 0x24060000 + (NF_BUTTONS or 0)) -- addiu a2, zero, buttons
  L.log("NF dialog: " .. NF_TITLE)
end)
