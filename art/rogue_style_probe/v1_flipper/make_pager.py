# Rogue "DR-01" pager - Style Probe v1 (Flipper One silhouette, stealth black).
# Pure pixel placement on a 1x canvas; exported x4 nearest-neighbour.
# Run:  python make_pager.py   (writes PNGs next to this file)
import os, random
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 396, 180

def hx(s):
    s = s.lstrip('#'); return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)

C = {k: hx(v) for k, v in dict(
    OUT='#060709',
    W_BASE='#262A30', W_HI='#3B414A', W_HI2='#30353D', W_LO='#181A1F', W_SHEEN='#2B2F35',
    B_BASE='#15171B', B_DEEP='#0E1013', B_HI='#262A30', B_HI2='#1C1F24', B_LO='#0A0B0E',
    RUB='#1C1F24', RUB_HI='#30353D', RUB_LO='#0C0D10',
    WEAR1='#4A515B', WEAR2='#646C77',
    GLASS='#0A0C0F', GREF1='#101419', GREF2='#171C22',
    CRACK='#535C67', CRACK_HI='#8C95A0',
    SBG='#060908', SGRID='#020303',
    G1='#B4FF96', G2='#48E870', G3='#1F8A3E', G4='#0F3F1F', G5='#0A2614',
    R1='#FF4545', R2='#A81C26', R3='#4A0E14',
    LEDOFF='#14181C', TRIM_OFF='#1C4A2C', ICON='#4A515B',
).items()}

# ---------------------------------------------------------------- font 5x7
FONT_SRC = {
'А': ".###.|#...#|#...#|#####|#...#|#...#|#...#",
'Б': "#####|#....|#....|####.|#...#|#...#|####.",
'В': "####.|#...#|#...#|####.|#...#|#...#|####.",
'Г': "#####|#....|#....|#....|#....|#....|#....",
'Д': ".###.|.#.#.|.#.#.|.#.#.|.#.#.|#####|#...#",
'Е': "#####|#....|#....|####.|#....|#....|#####",
'Ж': "#.#.#|#.#.#|.###.|..#..|.###.|#.#.#|#.#.#",
'З': ".###.|#...#|....#|..##.|....#|#...#|.###.",
'И': "#...#|#...#|#..##|#.#.#|##..#|#...#|#...#",
'Й': ".#.#.|#...#|#..##|#.#.#|##..#|#...#|#...#",
'К': "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#",
'Л': "..###|.#..#|.#..#|.#..#|.#..#|.#..#|#...#",
'М': "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#",
'Н': "#...#|#...#|#...#|#####|#...#|#...#|#...#",
'О': ".###.|#...#|#...#|#...#|#...#|#...#|.###.",
'П': "#####|#...#|#...#|#...#|#...#|#...#|#...#",
'Р': "####.|#...#|#...#|####.|#....|#....|#....",
'С': ".###.|#...#|#....|#....|#....|#...#|.###.",
'Т': "#####|..#..|..#..|..#..|..#..|..#..|..#..",
'У': "#...#|#...#|#...#|.####|....#|#...#|.###.",
'Ф': "..#..|.###.|#.#.#|#.#.#|#.#.#|.###.|..#..",
'Х': "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
'Ц': "#..#.|#..#.|#..#.|#..#.|#..#.|#####|....#",
'Ч': "#...#|#...#|#...#|.####|....#|....#|....#",
'Ш': "#...#|#...#|#.#.#|#.#.#|#.#.#|#.#.#|#####",
'Ы': "#...#|#...#|#...#|###.#|#.#.#|#.#.#|###.#",
'Ь': "#....|#....|#....|####.|#...#|#...#|####.",
'Э': ".###.|#...#|....#|..###|....#|#...#|.###.",
'Ю': "#..#.|#.#.#|#.#.#|###.#|#.#.#|#.#.#|#..#.",
'Я': ".####|#...#|#...#|.####|..#.#|.#..#|#...#",
'D': "###..|#..#.|#...#|#...#|#...#|#..#.|###..",
'R': "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
'S': ".####|#....|#....|.###.|....#|....#|####.",
'F': "#####|#....|#....|####.|#....|#....|#....",
'0': ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.",
'1': "..#..|.##..|..#..|..#..|..#..|..#..|.###.",
'2': ".###.|#...#|....#|...#.|..#..|.#...|#####",
'3': "####.|....#|....#|.###.|....#|....#|####.",
'4': "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.",
'5': "#####|#....|####.|....#|....#|#...#|.###.",
'6': ".###.|#....|#....|####.|#...#|#...#|.###.",
'7': "#####|....#|...#.|..#..|.#...|.#...|.#...",
'8': ".###.|#...#|#...#|.###.|#...#|#...#|.###.",
'9': ".###.|#...#|#...#|.####|....#|....#|.###.",
'[': ".###.|.#...|.#...|.#...|.#...|.#...|.###.",
']': ".###.|...#.|...#.|...#.|...#.|...#.|.###.",
'>': ".#...|..#..|...#.|....#|...#.|..#..|.#...",
'-': ".....|.....|.....|.###.|.....|.....|.....",
':': ".....|..#..|.....|.....|.....|..#..|.....",
'/': "....#|....#|...#.|..#..|.#...|#....|#....",
'%': "##..#|##..#|...#.|..#..|.#...|#..##|#..##",
'#': ".#.#.|#####|.#.#.|.#.#.|.#.#.|#####|.#.#.",
'!': "..#..|..#..|..#..|..#..|..#..|.....|..#..",
' ': ".....|.....|.....|.....|.....|.....|.....",
}
FONT_SRC['A'] = FONT_SRC['А']; FONT_SRC['B'] = FONT_SRC['В']; FONT_SRC['C'] = FONT_SRC['С']
FONT_SRC['E'] = FONT_SRC['Е']; FONT_SRC['O'] = FONT_SRC['О']
FONT = {k: [r for r in v.split('|')] for k, v in FONT_SRC.items()}

def text(img, x, y, s, col):
    for ch in s:
        g = FONT[ch]
        for gy, row in enumerate(g):
            for gx, c in enumerate(row):
                if c == '#':
                    px(img, x + gx, y + gy, col)
        x += 6

def text_w(s): return len(s) * 6 - 1

# ---------------------------------------------------------------- primitives
def px(img, x, y, col):
    if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]:
        img[y, x] = col

def mask_poly(pts):
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon(pts, fill=1); return np.array(m, bool)

def mask_rrect(x0, y0, x1, y1, r):
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle((x0, y0, x1, y1), r, fill=1)
    return np.array(m, bool)

def mask_circle(cx, cy, r):
    yy, xx = np.mgrid[0:H, 0:W]
    return (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r + r * 0.8

def sh(m, dx, dy):
    """value of m at (x-dx, y-dy) -> shifted mask, outside = False"""
    o = np.zeros_like(m)
    ys = slice(max(dy, 0), H + min(dy, 0)); yd = slice(max(-dy, 0), H + min(-dy, 0))
    xs = slice(max(dx, 0), W + min(dx, 0)); xd = slice(max(-dx, 0), W + min(-dx, 0))
    o[ys, xs] = m[yd, xd]
    return o

def edges(m, d=1):
    """top/left/bottom/right edge rings at depth d"""
    top = m & ~sh(m, 0, d); bot = m & ~sh(m, 0, -d)
    lef = m & ~sh(m, d, 0); rig = m & ~sh(m, -d, 0)
    return top, lef, bot, rig

def bevel(img, m, base, hi, lo, hi2=None, lo2=None, raised=True):
    img[m] = base
    if hi2 is not None or lo2 is not None:
        t, l, b, r = edges(m, 2)
        a, z = (hi2, lo2) if raised else (lo2, hi2)
        if z is not None: img[(b | r)] = z
        if a is not None: img[(t | l)] = a
    t, l, b, r = edges(m, 1)
    a, z = (hi, lo) if raised else (lo, hi)
    img[(b | r)] = z
    img[(t | l) & ~b] = a

def line(img, x0, y0, x1, y1, col, mask=None):
    pts = []
    dx, dy = abs(x1 - x0), -abs(y1 - y0); sx = 1 if x0 < x1 else -1; sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        if mask is None or (0 <= y0 < H and 0 <= x0 < W and mask[y0, x0]):
            px(img, x0, y0, col)
        pts.append((x0, y0))
        if x0 == x1 and y0 == y1: break
        e2 = 2 * err
        if e2 >= dy: err += dy; x0 += sx
        if e2 <= dx: err += dx; y0 += sy
    return pts

def rect(img, x0, y0, x1, y1, col):
    img[y0:y1 + 1, x0:x1 + 1] = col

# ---------------------------------------------------------------- geometry
BX0, BX1, BY0, BY1 = 86, 309, 0, 179          # central bridge
LW = mask_poly([(90, 10), (58, 10), (12, 52), (12, 130), (46, 170), (90, 170)])
RW = mask_poly([(305, 10), (372, 10), (391, 34), (393, 132), (378, 170), (305, 170)])
BRIDGE = mask_rrect(BX0, BY0, BX1, BY1, 9)
LBUMP = mask_rrect(2, 54, 27, 128, 9)
RBUMP = mask_poly([(338, 122), (393, 122), (393, 132), (378, 170), (330, 170), (330, 130)])
BRACKET = mask_rrect(364, 0, 395, 46, 7) & ~mask_rrect(371, 8, 387, 37, 3)
RECESS = mask_rrect(98, 15, 297, 140, 5)
GLASS = (101, 18, 294, 137)
AX, AY, AW, AH = 106, 23, 184, 110          # active display area
DPAD = (349, 88, 29)
BTNS = [(107 + i * 38, 144, 107 + i * 38 + 29, 156) for i in range(5)]
CRACK_O = (282, 27)

def draw_device(on):
    rnd = random.Random(7)
    img = np.zeros((H, W, 4), np.uint8)

    # ---- wings (graphite)
    for m in (LW, RW):
        bevel(img, m, C['W_BASE'], C['W_HI'], C['W_LO'], C['W_HI2'], None)
        inner = m & sh(m, 0, 2) & sh(m, 0, -2) & sh(m, 2, 0) & sh(m, -2, 0)
        img[inner & ~sh(m, 0, -9)] = hx('#212429')      # underside turning away from light
        img[inner & ~sh(m, 0, -4)] = hx('#1D2025')
    # broad moulded sheen clusters (big shapes, not noise)
    img[mask_poly([(58, 14), (66, 14), (26, 52), (18, 52)]) & LW] = C['W_SHEEN']
    img[mask_poly([(316, 14), (362, 14), (356, 20), (316, 20)]) & RW] = C['W_SHEEN']
    img[mask_poly([(312, 150), (326, 150), (318, 166), (312, 166)]) & RW] = C['W_SHEEN']
    # panel seam on the left wing (moulded split line)
    seam = mask_poly([(84, 15), (60, 15), (17, 54), (17, 128), (49, 165), (84, 165)])
    t, l, b, r = edges(seam, 1)
    img[(t | l) & LW & ~LBUMP] = C['W_LO']
    img[sh((t | l), 1, 1) & seam & LW] = C['W_HI2']
    # scratches on the matte plastic
    for (a, b2, c, d) in [(22, 142, 36, 133), (74, 150, 84, 146), (318, 58, 329, 51), (384, 104, 388, 96)]:
        line(img, a, b2, c, d, C['W_LO'])
        line(img, a + 1, b2 + 1, c + 1, d + 1, C['W_HI2'])

    # ---- bridge drop shadow onto the wings (raised step)
    for x in range(BX0 - 3, BX0):
        img[(LW[:, x]), x] = C['W_LO'] if x < BX0 - 1 else C['B_LO']
    for x in range(BX1 + 1, BX1 + 5):
        img[(RW[:, x]), x] = C['B_LO'] if x <= BX1 + 2 else C['W_LO']

    # ---- obsidian bumpers
    bevel(img, LBUMP, C['B_BASE'], C['B_HI'], C['B_LO'], C['B_HI2'], None)
    for y in range(66, 118, 5):                       # grip ribs
        line(img, 7, y, 21, y, C['B_LO']); line(img, 7, y + 1, 21, y + 1, C['B_HI2'])
    img[mask_rrect(5, 58, 9, 63, 2) & LBUMP] = C['B_HI2']
    bevel(img, RBUMP & RW, C['B_BASE'], C['B_HI'], C['B_LO'], C['B_HI2'], None)
    for x in range(342, 386, 6):                      # ribs on the lower right bumper
        rb = RBUMP & RW & sh(RW, -2, 0) & sh(RW, 0, -2)
        line(img, x, 160, x + 4, 152, C['B_LO'], rb); line(img, x + 1, 160, x + 5, 152, C['B_HI2'], rb)

    # shoulder button on top of the left wing
    sb = mask_rrect(62, 5, 80, 12, 3)
    bevel(img, sb, C['RUB'], C['RUB_HI'], C['RUB_LO'])
    line(img, 65, 6, 70, 6, C['WEAR1'])
    img[10, 60:83][LW[10, 60:83]] = C['W_LO']

    # ---- LEDs along the upper slant (4 horizontal pills)
    led_cols_on = [C['G2'], C['G2'], C['G3'], C['R1']]
    for i in range(4):
        x, y = 57 - 6 * i, 20 + 6 * i
        bevel(img, mask_rrect(x - 1, y - 1, x + 7, y + 3, 1), C['B_DEEP'], C['B_LO'], C['W_HI'], raised=False)
        col = led_cols_on[i] if on else C['LEDOFF']
        rect(img, x + 1, y + 1, x + 5, y + 1, col)
        if on and i != 2:
            px(img, x + 1, y + 1, C['G1'] if i < 2 else hx('#FF9A8A'))

    # ---- touchpad (squircle in a recessed well, thin green trim, faint cross)
    well = mask_rrect(29, 63, 85, 113, 15)
    bevel(img, well, C['B_DEEP'], C['B_LO'], C['W_HI'], raised=False)
    pad = mask_rrect(31, 65, 83, 111, 13)
    trim = pad & ~mask_rrect(32, 66, 82, 110, 12)
    img[trim] = C['G2'] if on else C['TRIM_OFF']
    surf = mask_rrect(32, 66, 82, 110, 12)
    bevel(img, surf, C['RUB'], C['RUB_HI'], C['RUB_LO'])
    img[mask_rrect(36, 69, 60, 76, 4) & surf] = hx('#21252A')           # soft sheen
    cx, cy = 57, 88
    line(img, cx - 7, cy, cx - 2, cy, hx('#2A2E35')); line(img, cx + 2, cy, cx + 7, cy, hx('#2A2E35'))
    line(img, cx, cy - 7, cx, cy - 2, hx('#2A2E35')); line(img, cx, cy + 2, cx, cy + 7, hx('#2A2E35'))
    if on:
        for (tx, ty) in [(36, 66), (37, 66), (38, 66), (31, 74), (31, 75)]:
            px(img, tx, ty, C['G1'])

    # ---- speaker slots (3 diagonal cuts)
    for i in range(3):
        x = 52 + i * 7
        sl = mask_poly([(x, 158), (x + 3, 148), (x + 5, 148), (x + 2, 158)])
        bevel(img, sl, C['OUT'], C['B_LO'], C['W_HI'], raised=False)

    # ---- right wing: carabiner bracket
    bevel(img, BRACKET, C['B_BASE'], C['B_HI'], C['B_LO'], C['B_HI2'], None)
    hole = mask_rrect(371, 8, 387, 37, 3)
    t, l, b, r = edges(sh(hole, 0, 0) == False, 1)
    ring = sh(hole, 0, 1) & ~hole & BRACKET   # bottom lip of the hole catches light
    img[ring] = C['B_HI']
    img[sh(hole, 0, -1) & ~hole & BRACKET] = C['B_LO']
    img[sh(hole, 1, 0) & ~hole & BRACKET] = C['B_HI2']
    # rivets
    for (rx, ry) in [(367, 40), (390, 40)]:
        rect(img, rx, ry, rx + 1, ry + 1, C['B_HI']); px(img, rx + 1, ry + 1, C['B_LO'])
    # chip on the bracket's outer corner
    for (cx_, cy_) in [(393, 3), (394, 3), (394, 4), (393, 2), (394, 2), (392, 2), (394, 5)]:
        img[cy_, cx_] = 0
    for (cx_, cy_) in [(391, 2), (392, 3), (393, 4), (393, 5), (394, 6)]:
        img[cy_, cx_] = C['WEAR2']

    # battery gauge (slanted chevrons along the upper-right slope)
    gauge = mask_poly([(334, 14), (342, 14), (360, 52), (352, 52)])
    bevel(img, gauge, C['B_DEEP'], C['B_LO'], C['W_HI'], raised=False)
    for i in range(5):
        y = 17 + i * 7; x = 337 + int(i * 3.4)
        lit = on and i >= 2
        col = (C['G2'] if i > 2 else C['G1']) if lit else C['LEDOFF']
        line(img, x, y, x + 4, y + 2, col)
        line(img, x, y + 1, x + 3, y + 3, col if lit else C['B_DEEP'])

    # D-pad
    cx, cy, R = DPAD
    bevel(img, mask_circle(cx, cy, R + 2), C['B_DEEP'], C['B_LO'], C['W_HI'], raised=False)
    disk = mask_circle(cx, cy, R)
    bevel(img, disk, C['RUB'], C['RUB_HI'], C['RUB_LO'], hx('#262A30'), hx('#15171B'))
    # rubbed shine arc, upper left
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    ang = np.arctan2(yy - cy, xx - cx)
    arc = (d > R - 6) & (d < R - 3) & (ang > -2.6) & (ang < -1.7) & disk
    img[arc] = hx('#3A3F47')
    img[(d > R - 5.5) & (d < R - 4) & (ang > -2.35) & (ang < -2.0) & disk] = C['WEAR1']
    # cross grooves between the directions
    for k in range(4):
        a = np.pi / 4 + k * np.pi / 2
        for rr in range(14, R - 2):
            gx, gy = int(round(cx + np.cos(a) * rr)), int(round(cy + np.sin(a) * rr))
            px(img, gx, gy, C['RUB_LO'])
            px(img, gx + 1, gy, hx('#24282E'))
    # direction arrows
    arrows = {(0, -1): [(0, 0), (-1, 1), (0, 1), (1, 1), (-2, 2), (-1, 2), (0, 2), (1, 2), (2, 2)]}
    for (ux, uy) in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
        for (ax, ay) in arrows[(0, -1)]:
            # rotate the up-arrow into direction (ux, uy)
            if (ux, uy) == (0, -1): qx, qy = ax, ay
            elif (ux, uy) == (0, 1): qx, qy = ax, -ay
            elif (ux, uy) == (-1, 0): qx, qy = ay, ax
            else: qx, qy = -ay, ax
            px(img, cx + ux * 21 + qx, cy + uy * 21 + qy, C['ICON'])
            px(img, cx + ux * 21 + qx, cy + uy * 21 + qy + 1, C['RUB_LO']) if (ux, uy) != (0, 1) else None
    # centre button (recessed ring + cap)
    bevel(img, mask_circle(cx, cy, 11), C['RUB_LO'], C['OUT'], C['RUB_HI'], raised=False)
    bevel(img, mask_circle(cx, cy, 9), hx('#202329'), C['RUB_HI'], C['RUB_LO'])
    img[mask_circle(cx - 3, cy - 4, 2) & mask_circle(cx, cy, 8)] = hx('#2C3037')

    # small square button + round back button
    sq = mask_rrect(317, 127, 331, 140, 3)
    bevel(img, mask_rrect(315, 125, 333, 142, 4), C['B_DEEP'], C['B_LO'], C['W_HI'], raised=False)
    bevel(img, sq, C['RUB'], C['RUB_HI'], C['RUB_LO'])
    rect(img, 321, 131, 326, 131, C['ICON']); rect(img, 321, 136, 326, 136, C['ICON'])
    rect(img, 321, 131, 321, 136, C['ICON']); rect(img, 326, 131, 326, 136, C['ICON'])
    rect(img, 319, 128, 322, 128, hx('#3A3F47'))
    bx, by = 366, 146
    bevel(img, mask_circle(bx, by, 11), C['OUT'], C['B_LO'], C['B_HI'], raised=False)
    bevel(img, mask_circle(bx, by, 9), C['RUB'], C['RUB_HI'], C['RUB_LO'])
    ring = mask_circle(bx, by, 9) & ~mask_circle(bx, by, 8)
    img[ring & (yy > by - 3)] = C['R2']                     # painted red lip
    arrow_col = C['R1'] if on else C['R2']
    for (ax, ay) in [(2, -3), (1, -3), (0, -3), (-1, -3), (-2, -2), (-3, -1), (-3, 0), (-3, 1), (-2, 2),
                     (-1, 3), (0, 3), (1, 3), (3, -3), (2, -4), (2, -2)]:
        px(img, bx + ax, by + ay, arrow_col)

    # ---- the bridge (raised obsidian frame)
    bevel(img, BRIDGE, C['B_BASE'], C['B_HI'], C['B_LO'], C['B_HI2'], None)
    # rubber frame inner step lines (top and bottom pads)
    line(img, BX0 + 6, 12, BX1 - 6, 12, C['B_LO']); line(img, BX0 + 6, 13, BX1 - 6, 13, C['B_HI2'])
    line(img, BX0 + 6, 172, BX1 - 6, 172, C['B_LO']); line(img, BX0 + 6, 173, BX1 - 6, 173, C['B_HI2'])
    # screws
    for sx in (BX0 + 7, BX1 - 9):
        rect(img, sx, 4, sx + 2, 6, C['B_HI']); px(img, sx + 1, 5, C['B_LO']); px(img, sx + 2, 6, C['B_LO'])
        rect(img, sx, 175, sx + 2, 177, C['B_HI']); px(img, sx + 1, 176, C['B_LO'])
    # sensor window on the top pad
    bevel(img, mask_rrect(184, 4, 211, 9, 2), C['OUT'], C['B_LO'], C['B_HI'], raised=False)
    rect(img, 187, 6, 189, 6, hx('#2B3038')); px(img, 186, 7, hx('#3A1418'))
    # screen recess
    bevel(img, RECESS, C['B_DEEP'], C['OUT'], C['B_HI'], C['B_LO'], C['B_HI2'], raised=False)
    gx0, gy0, gx1, gy1 = GLASS
    rect(img, gx0, gy0, gx1, gy1, C['GLASS'])
    if on:
        draw_screen(img)
    else:
        # dark glass reflections: two big diagonal bands
        rr = mask_poly([(gx0 + 18, gy0), (gx0 + 52, gy0), (gx0 + 8, gy1), (gx0, gy1), (gx0, gy0 + 60)])
        rr &= mask_rrect(gx0, gy0, gx1, gy1, 0)
        img[rr] = C['GREF1']
        r2 = mask_poly([(gx0 + 58, gy0), (gx0 + 64, gy0), (gx0 + 18, gy1), (gx0 + 12, gy1)]) & mask_rrect(gx0, gy0, gx1, gy1, 0)
        img[r2] = C['GREF2']
        r3 = mask_poly([(gx1 - 40, gy1 - 1), (gx1 - 22, gy1 - 30), (gx1 - 18, gy1 - 30), (gx1 - 36, gy1 - 1)])
        img[r3 & mask_rrect(gx0, gy0, gx1, gy1, 0)] = C['GREF1']
    # glass top edge glint
    line(img, gx0 + 1, gy0, gx0 + 30, gy0, hx('#1E232A'))
    line(img, gx0, gy0 + 1, gx0, gy0 + 12, hx('#1E232A'))
    draw_crack(img, on)

    # light pipes + 5 hard buttons
    for i, (x0, y0, x1, y1) in enumerate(BTNS):
        lit = on and i == 2
        rect(img, x0 + 4, 141, x1 - 4, 141, C['G2'] if lit else hx('#1E2227'))
        bevel(img, mask_rrect(x0 - 1, y0 - 1, x1 + 1, y1 + 1, 3), C['OUT'], C['OUT'], C['B_HI'], raised=False)
        bevel(img, mask_rrect(x0, y0, x1, y1, 2), C['RUB'], C['RUB_HI'], C['RUB_LO'], None, hx('#14161A'))
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        ic = C['ICON']
        if i == 0:
            for k in range(-2, 3): px(img, cx + k, cy + k, ic); px(img, cx + k, cy - k, ic)
        elif i == 1:
            for k in (-2, 0, 2): rect(img, cx - 3, cy + k, cx + 3, cy + k, ic)
        elif i == 2:
            pc = C['G2'] if on else ic
            pw = ["...#...", ".#.#.#.", "#..#..#", "#.....#", "#.....#", ".#...#.", "..###.."]
            for ry, row in enumerate(pw):
                for rx_, ch_ in enumerate(row):
                    if ch_ == '#': px(img, cx - 3 + rx_, cy - 3 + ry, pc)
        elif i == 3:
            for (ax, ay) in [(-3, -2), (-2, -2), (-3, -1), (2, -2), (3, -2), (3, -1), (-3, 1), (-3, 2), (-2, 2), (3, 1), (3, 2), (2, 2)]:
                px(img, cx + ax, cy + ay, ic)
        else:
            for (ax, ay) in [(-3, 0), (-2, 1), (-1, 2), (0, 1), (1, 0), (2, -1), (3, -2)]:
                px(img, cx + ax, cy + ay, ic)
        if i in (0, 4, 2):   # thumb-polished patches
            rect(img, x0 + 2, y0 + 1, x0 + 5, y0 + 1, hx('#3A3F47'))

    # DR-01 deboss
    s = 'DR-01'; tx = (BX0 + BX1) // 2 - text_w(s) // 2; ty = 161
    tmp = np.zeros_like(img); text(tmp, tx, ty, s, C['B_HI'])
    m = tmp[..., 3] > 0
    img[sh(m, 0, 1) & ~m] = C['B_HI2']
    img[m] = C['B_LO']

    # ---- edge wear (light scuffs) on sharp edges of bridge, left wing, bracket
    for mm, n in ((BRIDGE, 8), (LW & ~LBUMP, 7), (RW & ~RBUMP, 5), (LBUMP, 4)):
        t, l, b, r = edges(mm, 1)
        ys, xs = np.nonzero(t | l | b | r)
        for _ in range(n):
            k = rnd.randrange(len(xs)); x, y = xs[k], ys[k]
            L = rnd.randint(2, 5)
            for j in range(L):
                for (ddx, ddy) in [(j, 0), (0, j), (-j, 0), (0, -j)]:
                    xx_, yy_ = x + ddx, y + ddy
                    if 0 <= xx_ < W and 0 <= yy_ < H and (t | l | b | r)[yy_, xx_]:
                        img[yy_, xx_] = C['WEAR2'] if j == 0 else C['WEAR1']
    # scuff on the bridge bottom pad and a chip on the left wing corner
    line(img, 236, 176, 250, 174, C['WEAR1']); px(img, 243, 175, C['WEAR2'])
    for (x, y) in [(46, 170), (45, 169), (47, 170)]:
        img[y, x] = 0
    for (x, y) in [(44, 168), (45, 168), (46, 169)]:
        img[y, x] = C['WEAR1']

    # ---- global outline
    a = img[..., 3] > 0
    grow = sh(a, 1, 0) | sh(a, -1, 0) | sh(a, 0, 1) | sh(a, 0, -1)
    img[grow & ~a] = C['OUT']
    return img

def draw_crack(img, on):
    ox, oy = CRACK_O
    gx0, gy0, gx1, gy1 = GLASS
    gm = mask_rrect(gx0, gy0, gx1, gy1, 0)
    paths = [[(ox, oy), (ox + 4, oy - 4), (ox + 7, oy - 9)],
             [(ox, oy), (ox + 5, oy + 1), (gx1, oy + 3)],
             [(ox, oy), (ox - 6, oy + 5), (ox - 9, oy + 13), (ox - 17, oy + 19), (ox - 21, oy + 28)],
             [(ox - 6, oy + 5), (ox - 13, oy + 4), (ox - 19, oy + 6)],
             [(ox, oy), (ox - 5, oy - 3), (ox - 9, oy - 9)],
             [(ox - 9, oy + 13), (ox - 6, oy + 19)]]
    for p in paths:
        for i in range(len(p) - 1):
            pts = line(img, *p[i], *p[i + 1], C['CRACK'], gm)
            for (x, y) in pts[::3]:
                if gm[y, x]: px(img, x, y, C['CRACK_HI'])
    # impact star
    for (dx, dy) in [(0, 0), (1, 0), (0, 1), (-1, 0), (0, -1)]:
        px(img, ox + dx, oy + dy, C['CRACK_HI'])
    px(img, ox + 1, oy + 1, hx('#C4CBD2'))
    if on:
        # dead / stuck pixels around the impact
        for (x, y, c) in [(ox - 3, oy + 2, 'G1'), (ox + 3, oy + 3, 'R1'), (ox - 8, oy + 8, 'G2'),
                          (ox + 2, oy - 3, 'R1'), (ox - 12, oy + 10, 'G1')]:
            px(img, x, y, C[c])
        # a dead dark blot right at the impact
        for (x, y) in [(ox - 2, oy - 1), (ox - 1, oy + 1), (ox + 2, oy + 1)]:
            px(img, x, y, C['OUT'])

def draw_screen(img):
    gx0, gy0, gx1, gy1 = GLASS
    rect(img, gx0, gy0, gx1, gy1, C['SBG'])
    # faint pixel lattice
    for y in range(gy0, gy1 + 1):
        for x in range(gx0, gx1 + 1):
            if (x - AX) % 3 == 2 or (y - AY) % 3 == 2:
                img[y, x] = C['SGRID']
    X, Y = AX, AY
    def T(x, y, s, c): text(img, X + x, Y + y, s, C[c])
    def R(x0, y0, x1, y1, c): rect(img, X + x0, Y + y0, X + x1, Y + y1, C[c])
    def P(x, y, c): px(img, X + x, Y + y, C[c])

    # status bar
    for i, h in enumerate((2, 3, 4, 6)):
        R(2 + i * 2, 8 - h, 2 + i * 2, 7, 'G2')
    T(14, 1, '[DR-OS]', 'G1')
    # eye + stealth bar
    for (x, y) in [(1, 0), (2, 0), (3, 0), (0, 1), (4, 1), (0, 3), (4, 3), (1, 4), (2, 4), (3, 4), (-1, 2), (5, 2), (2, 2)]:
        P(118 + x, 2 + y, 'G2')
    P(119, 2 + 2, 'G3'); P(121, 4, 'G3')
    for i in range(5):
        R(128 + i * 5, 2, 131 + i * 5, 6, 'G2' if i < 3 else 'G4')
    # battery
    R(156, 1, 168, 7, 'G3'); R(157, 2, 167, 6, 'SBG'); R(169, 3, 169, 5, 'G3')
    R(158, 3, 164, 5, 'G2')
    R(0, 10, AW - 1, 10, 'G3')

    # left column: protocol icon
    R(1, 13, 61, 95, 'G4'); R(2, 14, 60, 94, 'SBG')
    for y in range(15, 94):
        for x in range(3, 60):
            if (x % 3 == 2 or y % 3 == 2): P(x, y, 'SGRID')
    cx, cy = 31, 33
    # traces to nodes
    for (x0, y0, x1, y1) in [(cx - 12, cy - 4, 8, cy - 4), (8, cy - 4, 8, 18), (cx + 12, cy + 4, 54, cy + 4),
                             (54, cy + 4, 54, 50), (cx, cy + 12, cx, 52), (cx - 4, cy - 12, cx - 4, 18)]:
        line(img, X + x0, Y + y0, X + x1, Y + y1, C['G3'])
    for (nx, ny) in [(8, 18), (54, 50), (cx - 4, 18)]:
        R(nx - 1, ny - 1, nx + 1, ny + 1, 'G2')
    R(cx - 2, 51, cx + 2, 55, 'R1'); P(cx, 53, 'SBG')
    # chip body with pins
    R(cx - 10, cy - 10, cx + 10, cy + 10, 'G2'); R(cx - 9, cy - 9, cx + 9, cy + 9, 'G5')
    for k in (-6, -2, 2, 6):
        R(cx + k, cy - 13, cx + k, cy - 11, 'G2'); R(cx + k, cy + 11, cx + k, cy + 13, 'G2')
        R(cx - 13, cy + k, cx - 11, cy + k, 'G2'); R(cx + 11, cy + k, cx + 13, cy + k, 'G2')
    P(cx - 8, cy - 8, 'G1')
    # open padlock inside the chip
    R(cx - 5, cy - 1, cx + 3, cy + 6, 'G1'); P(cx - 1, cy + 2, 'G5'); R(cx - 1, cy + 3, cx - 1, cy + 4, 'G5')
    for (x, y) in [(-4, -2), (-4, -3), (-4, -4), (-3, -5), (-2, -6), (-1, -6), (0, -6), (1, -5), (2, -4), (2, -3)]:
        P(cx + x + 4, cy + y - 2, 'G2')
    T(31 - text_w('ВЗЛОМАН') // 2 - 6, 62, '[ВЗЛОМАН]', 'R1')
    # progress bar (full)
    R(4, 76, 58, 81, 'R3'); R(5, 77, 57, 80, 'R1')
    for x in range(8, 58, 6): R(x, 77, x, 80, 'R2')
    T(31 - text_w('100%') // 2, 85, '100%', 'G3')

    # vertical divider
    for y in range(13, 96, 2): P(64, y, 'G3')

    # right column: console list
    items = ['СКРЫТНОСТЬ', 'ПАКЕТЫ', 'ВЗЛОМ', 'АРХИВ']
    for i, it in enumerate(items):
        y = 17 + i * 17
        if i == 0:
            R(68, y - 3, 175, y + 9, 'G2')
            R(68, y - 3, 68, y - 3, 'SBG'); R(175, y - 3, 175, y - 3, 'SBG')
            R(68, y + 9, 68, y + 9, 'SBG'); R(175, y + 9, 175, y + 9, 'SBG')
            T(71, y, '>', 'SBG'); T(80, y, it, 'SBG')
        else:
            T(80, y, it, 'G2' if i != 2 else 'G2')
            if i == 2: T(160, y, '!', 'R1')
            if i == 1: T(152, y, '128', 'G3')
    # scrollbar
    for y in range(14, 95, 2): P(180, y, 'G4')
    R(179, 14, 181, 34, 'G2')
    T(158 - 12, 86, '1/4', 'G3')

    # hint bar over the 5 hard buttons
    R(0, 97, AW - 1, 97, 'G3')
    def tab(x, s, w=None):
        w = w or text_w(s) + 6
        R(x, 100, x + w - 1, 109, 'G4'); R(x, 100, x + w - 1, 100, 'G3')
        T(x + 3, 102, s, 'G2')
    tab(0, 'ВЫХОД'); tab(38, 'МЕНЮ'); tab(AW - 20, 'ОК', 20)

def save(img, name, scale):
    im = Image.fromarray(img, 'RGBA')
    if scale != 1: im = im.resize((W * scale, H * scale), Image.NEAREST)
    im.save(os.path.join(HERE, name))

def palette_sheet(imgs):
    cols = {}
    for im in imgs:
        flat = im.reshape(-1, 4)
        for c in flat[flat[:, 3] > 0]:
            t = tuple(int(v) for v in c[:3]); cols[t] = cols.get(t, 0) + 1
    cols = sorted(cols, key=lambda c: (sum(c), c))
    per_row = 6; cw, ch = 64, 22
    rows = (len(cols) + per_row - 1) // per_row
    sheet = np.zeros((rows * ch + 4, per_row * cw + 4, 4), np.uint8); sheet[...] = hx('#101215')
    for i, c in enumerate(cols):
        x, y = 4 + (i % per_row) * cw, 4 + (i // per_row) * ch
        sheet[y:y + 14, x:x + 14] = (*c, 255)
        sheet[y - 1, x - 1:x + 15] = hx('#3B414A'); sheet[y + 14, x - 1:x + 15] = hx('#3B414A')
        sheet[y - 1:y + 15, x - 1] = hx('#3B414A'); sheet[y - 1:y + 15, x + 14] = hx('#3B414A')
        hs = '#%02X%02X%02X' % c
        text(sheet, x + 18, y + 4, hs, hx('#C8CDD3'))
    im = Image.fromarray(sheet, 'RGBA')
    im = im.resize((im.width * 3, im.height * 3), Image.NEAREST)
    im.save(os.path.join(HERE, 'palette_sheet.png'))
    return len(cols)

if __name__ == '__main__':
    on = draw_device(True); off = draw_device(False)
    save(on, 'pager_on_1x.png', 1); save(on, 'pager_on.png', 4); save(off, 'pager_off.png', 4)
    n = palette_sheet([on, off])
    print('ok, colours:', n)
