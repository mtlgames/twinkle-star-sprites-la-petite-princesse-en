-- Shows any text in a type_26 box of the game: the words go over string VIEW_STR of the loaded pack, in emulator memory
-- only. Later strings of the pack are overwritten when the text is longer. For a disc with the half-width font
-- (build.py --marker). tools/debug/viewtext.py encodes the text and runs it after warp.lua and measure.lua.
--   --var "VIEW_STR=4" --var "VIEW_WORDS='401b,0026,4001,4000'"  (hex words, 4000 ends the string)
local done = false

L.on_exec(0x1054d0, function()
  if done or pcsx2.get_reg("a0") ~= VIEW_STR then return end -- warp.lua has put VIEW_STR into a0
  local tbl = pcsx2.read32(0x2ec150 + pcsx2.get_reg("a1") * 0x24 + 0x0c)
  if tbl == 0 then return end
  local at = tbl + pcsx2.read32(tbl + 4 + VIEW_STR * 4)
  for word in VIEW_WORDS:gmatch("%x+") do
    pcsx2.write16(at, tonumber(word, 16))
    at = at + 2
  end
  done = true
  L.log("VIEW_WORDS written")
end)
