"""Map the game's 640px PSMT4 font to its first 576x64 PSMCT32 upload."""
from functools import cache


def nibble(x, y):
    """Nibble offset within the GIF image payload, low nibble first."""
    page = (y // 128) * 5 + x // 128
    # 32x16 PSMT4 blocks. Alternate columns swap their word halves.
    block = ((y >> 4 & 1) | (x >> 4 & 2) | (y >> 3 & 4)
             | (x >> 3 & 8) | (y >> 2 & 16))
    col = y >> 2 & 3
    word = (x & 1) | ((y & 1) << 1) | ((x & 6) << 1)
    word ^= ((y >> 1 ^ col) & 1) << 3
    part = ((x >> 2) & 6) | ((y >> 1) & 1)

    # Same GS address, as 8x8 PSMCT32 blocks in a nine-page-wide transfer.
    u = ((page % 9) * 64 + (block & 1) * 8 + (block & 4) * 4
         + (block & 16) * 2 + (word & 1) + ((word & 12) >> 1))
    v = ((page // 9) * 32 + (block & 2) * 4 + (block & 8) * 2
         + col * 2 + ((word >> 1) & 1))
    return (v * 576 + u) * 8 + part


@cache
def cell(code):
    width = 20 if code & 0x8000 else 10
    y, x = divmod((code & 0x3fff) * width, 640)
    return tuple(divmod(nibble(x + i, y * 18 + j), 2)
                 for j in range(18) for i in range(width))


def glyph(image, code):
    return bytes((image[off] >> (hi * 4)) & 15 for off, hi in cell(code))
