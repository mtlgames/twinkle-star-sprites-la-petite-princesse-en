-- Extra input after warp.lua has handled the boot prompt. Each timed
-- press lasts six frames, e.g. --var "INPUTS='560:down 600:circle'".
local buttons = {}
for f, key in (INPUTS or ""):gmatch("(%d+):(%w+)") do
  buttons[tonumber(f)] = key
end
L.on_frame(function(n)
  if buttons[n] then L.press(buttons[n], 6) end
end)

-- Offline viewer for the network status labels. Run just the pack
-- loader and draw calls in place of the menu task. No network I/O.
if STATUS_VIEW then
  L.on_exec(0x3e1e80, function()
    if pcsx2.read32(0x3e1e9c) ~= 0x0c0446c6 then return end
    -- Once ovl_2 has allocated its draw buffer, spawn the viewer
    -- instead of the normal menu child (tail call to task allocator).
    pcsx2.write32(0x3e20d0, 0x3c040040)
    pcsx2.write32(0x3e20d4, 0x24849150)
    pcsx2.write32(0x3e20d8, 0x08000000 | (0x111b18 >> 2))
    pcsx2.write32(0x3e20dc, 0x00002821)
    -- Advance from the second texture upload to the drawing state.
    pcsx2.write32(0x3f9280, 0x10000000 | ((0x3f92f0-0x3f9284) >> 2))
    pcsx2.write32(0x3f9284, 0x92220014)
    pcsx2.write32(0x3f932c, 0x10000000 | ((0x3f97d4-0x3f9330) >> 2))
    pcsx2.write32(0x3f9330, 0)
    if STATUS_VIEW == 2 then
      -- Call the error dialog with sample number and two real labels.
      pcsx2.write32(0x3f9314, 0)
      pcsx2.write32(0x3f9318, 0x2404000a)
      pcsx2.write32(0x3f931c, 0x2405007b)
      pcsx2.write32(0x3f9320, 0x2406000c)
      pcsx2.write32(0x3f9324, 0x0c000000 | (0x3f8c70 >> 2))
    elseif STATUS_VIEW == 3 or STATUS_VIEW == 4 then
      local fn = STATUS_VIEW == 3 and 0x3f8de8 or 0x3f8ea8
      pcsx2.write32(0x3f9324, 0x0c000000 | (fn >> 2))
    end
    L.log("Offline status viewer")
  end)
end

-- Reveal a complete line at its original screen position, irrespective
-- of the current typewriter counter. Does not affect line advances.
if REVEAL then
  L.on_exec(0x106390, function() pcsx2.set_reg("a1", 0xffffffff) end)
end

if CARD_TALL then
  L.on_exec(0x10ec60, function() pcsx2.write8(0x32b28c, 1) end)
end

if FAST_END then
  L.on_exec(0x3e38fc, function()
    pcsx2.set_reg("v0", 0x20000)
  end)
end

-- Ask the firmware to open its browser instead of launching the external
-- setup utility. The card is a private copy in the emulator output folder.
if CARD_BROWSER then
  L.on_exec(0x1c14a0, function()
    L.log("LoadExecPS2 browser")
    local p = pcsx2.get_reg("a0")
    local a = pcsx2.get_reg("a2")
    local function put(addr, s)
      for i=1,#s do pcsx2.write8(addr+i-1,s:byte(i)) end
      pcsx2.write8(addr+#s,0)
    end
    put(p, "rom0:OSDSYS")
    put(p+32, "BootBrowser")
    pcsx2.set_reg("a1", 1)
    pcsx2.write32(a,p+32)
  end)
end
