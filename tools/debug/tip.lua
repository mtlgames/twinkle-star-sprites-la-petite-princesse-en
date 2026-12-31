-- TIP=0..4: which tip the continue screen shows (tools/tour.py, cases continue_*).
-- ovl_2 holds a 16-byte record for each at 0x003FEF10: layout (set at run time), texture slot, animation and slot. The
-- scene of the debug tool always takes the third, so the wanted one is copied over it as soon as the overlay is loaded.
L.on_frame(function()
  if pcsx2.read32(0x003FEF34) ~= 7 or pcsx2.read32(0x003FEF38) ~= 0x00070004 then return end
  local from = 0x003FEF10 + 16 * TIP
  pcsx2.write32(0x003FEF34, pcsx2.read32(from + 4))
  pcsx2.write32(0x003FEF38, pcsx2.read32(from + 8))
end)
