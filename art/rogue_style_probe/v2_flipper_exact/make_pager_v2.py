# Rogue "DR-01" pager - Style Probe v2: Flipper One silhouette traced 1:1 from the reference photo.
# Body polygons were traced from the photo (reference 754x334, device bbox x0..714, y23..316) via P(),
# then fixed in canvas coords with clean diagonal step ratios. Exports x4 nearest-neighbour.
# Run:  python make_pager_v2.py [path_to_reference_photo]   (the photo is only used for silhouette_check.png)
import os, sys, random
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 420, 174
S = 418 / 714.0
def P(x, y): return (int(round(x * S)) + 1, int(round((y - 23) * S)) + 1)

def hx(s):
    s = s.lstrip('#'); return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)

C = {k: hx(v) for k, v in dict(
    OUT='#060709',
    # graphite body (wings)
    W_BASE='#353940', W_HI='#4E545E', W_HI2='#434851', W_LO='#23262B', W_UP='#3D424A', W_DN='#2C2F35',
    # bridge plastic (top bar + chin)
    BR='#2A2D33', BR_HI='#40454E', BR_LO='#1A1C20', BR_MID='#25282D',
    # rubber armour
    RB='#17191D', RB_DEEP='#0E1013', RB_HI='#2D3138', RB_HI2='#22252A', RB_LO='#08090B',
    # crimson controls
    CR='#6A1A22', CR_HI='#94303A', CR_HI2='#7E242D', CR_LO='#43111A', CR_DEEP='#2C0A10', CR_GLINT='#C25560',
    WEAR1='#565D68', WEAR2='#737B87',
    # field wear: rubbed crimson paint (thumb wear) and old matte tape
    CRW_LO='#5A2228', CRW='#843840', CRW_HI='#A0545B',
    TAPE='#33312A', TAPE_HI='#48453A', TAPE_LO='#161512', TAPE_FOLD='#25231E',
    ICON='#6C727C', ICON_DIM='#3A3F47',
    GLASS='#0A0C0F', GREF1='#101419', GREF2='#171C22',
    CRACK='#535C67', CRACK_HI='#8C95A0',
    SBG='#060908', SGRID='#020303',
    G1='#B4FF96', G2='#48E870', G3='#1F8A3E', G4='#0F3F1F', G5='#0A2614',
    R1='#FF4545', R2='#A81C26', R3='#4A0E14',
    LEDOFF='#14181C',
).items()}

# ---------------------------------------------------------------- font 5x7
FONT_SRC = {
'А': ".###.|#...#|#...#|#####|#...#|#...#|#...#",
'В': "####.|#...#|#...#|####.|#...#|#...#|####.",
'Д': ".###.|.#.#.|.#.#.|.#.#.|.#.#.|#####|#...#",
'Е': "#####|#....|#....|####.|#....|#....|#####",
'З': ".###.|#...#|....#|..##.|....#|#...#|.###.",
'И': "#...#|#...#|#..##|#.#.#|##..#|#...#|#...#",
'К': "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#",
'Л': "..###|.#..#|.#..#|.#..#|.#..#|.#..#|#...#",
'М': "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#",
'Н': "#...#|#...#|#...#|#####|#...#|#...#|#...#",
'О': ".###.|#...#|#...#|#...#|#...#|#...#|.###.",
'П': "#####|#...#|#...#|#...#|#...#|#...#|#...#",
'Р': "####.|#...#|#...#|####.|#....|#....|#....",
'С': ".###.|#...#|#....|#....|#....|#...#|.###.",
'Т': "#####|..#..|..#..|..#..|..#..|..#..|..#..",
'Х': "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
'Ы': "#...#|#...#|#...#|###.#|#.#.#|#.#.#|###.#",
'Ь': "#....|#....|#....|####.|#...#|#...#|####.",
'Ю': "#..#.|#.#.#|#.#.#|###.#|#.#.#|#.#.#|#..#.",
'D': "###..|#..#.|#...#|#...#|#...#|#..#.|###..",
'R': "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
'S': ".####|#....|#....|.###.|....#|....#|####.",
'0': ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.",
'1': "..#..|.##..|..#..|..#..|..#..|..#..|.###.",
'2': ".###.|#...#|....#|...#.|..#..|.#...|#####",
'4': "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.",
'8': ".###.|#...#|#...#|.###.|#...#|#...#|.###.",
'[': ".###.|.#...|.#...|.#...|.#...|.#...|.###.",
']': ".###.|...#.|...#.|...#.|...#.|...#.|.###.",
'>': ".#...|..#..|...#.|....#|...#.|..#..|.#...",
'-': ".....|.....|.....|.###.|.....|.....|.....",
'/': "....#|....#|...#.|..#..|.#...|#....|#....",
'%': "##..#|##..#|...#.|..#..|.#...|#..##|#..##",
'!': "..#..|..#..|..#..|..#..|..#..|.....|..#..",
' ': ".....|.....|.....|.....|.....|.....|.....",
}
FONT_SRC['O'] = FONT_SRC['О']
FONT = {k: v.split('|') for k, v in FONT_SRC.items()}

def text(img, x, y, s, col):
    for ch in s:
        for gy, row in enumerate(FONT[ch]):
            for gx, c in enumerate(row):
                if c == '#': px(img, x + gx, y + gy, col)
        x += 6
def text_w(s): return len(s) * 6 - 1

# ---------------------------------------------------------------- primitives
def px(img, x, y, col):
    if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]: img[y, x] = col

def mask_poly(pts, photo=False):
    pts = [P(*p) for p in pts] if photo else pts
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon(pts, fill=1); return np.array(m, bool)

def mask_rrect(x0, y0, x1, y1, r, photo=False):
    if photo:
        (x0, y0), (x1, y1) = P(x0, y0), P(x1, y1); r = max(0, int(round(r * S)))
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle((x0, y0, x1, y1), r, fill=1)
    return np.array(m, bool)

YY, XX = np.mgrid[0:H, 0:W]
def mask_circle(cx, cy, r): return (XX - cx) ** 2 + (YY - cy) ** 2 <= r * r + r * 0.8

def sh(m, dx, dy):
    o = np.zeros_like(m)
    ys = slice(max(dy, 0), H + min(dy, 0)); yd = slice(max(-dy, 0), H + min(-dy, 0))
    xs = slice(max(dx, 0), W + min(dx, 0)); xd = slice(max(-dx, 0), W + min(-dx, 0))
    o[ys, xs] = m[yd, xd]; return o

def edges(m, d=1):
    return m & ~sh(m, 0, d), m & ~sh(m, d, 0), m & ~sh(m, 0, -d), m & ~sh(m, -d, 0)

def inner(m, d=2):
    o = m.copy()
    for k in range(1, d + 1): o &= sh(m, 0, k) & sh(m, 0, -k) & sh(m, k, 0) & sh(m, -k, 0)
    return o

def bevel(img, m, base, hi, lo, hi2=None, lo2=None, raised=True):
    img[m] = base
    if hi2 is not None or lo2 is not None:
        t, l, b, r = edges(m, 2)
        a, z = (hi2, lo2) if raised else (lo2, hi2)
        if z is not None: img[b | r] = z
        if a is not None: img[t | l] = a
    t, l, b, r = edges(m, 1)
    a, z = (hi, lo) if raised else (lo, hi)
    img[b | r] = z
    img[(t | l) & ~b] = a

def line(img, x0, y0, x1, y1, col, mask=None):
    pts = []
    dx, dy = abs(x1 - x0), -abs(y1 - y0); sx = 1 if x0 < x1 else -1; sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        if mask is None or (0 <= y0 < H and 0 <= x0 < W and mask[y0, x0]): px(img, x0, y0, col)
        pts.append((x0, y0))
        if x0 == x1 and y0 == y1: break
        e2 = 2 * err
        if e2 >= dy: err += dy; x0 += sx
        if e2 <= dx: err += dx; y0 += sy
    return pts

def rect(img, x0, y0, x1, y1, col): img[y0:y1 + 1, x0:x1 + 1] = col

def stamp(img, x, y, rows, col):
    for ry, row in enumerate(rows):
        for rx, c in enumerate(row):
            if c == '#': px(img, x + rx, y + ry, col)

# ---------------------------------------------------------------- geometry (CANVAS coords, 420x174)
# Traced from the photo, then every diagonal snapped to a clean pixel-art step ratio
# (1:1, 2:1, 3:2, 2:3, 1:2, 1:3) so the stair pattern repeats evenly.
NOSE = [(32, 51), (66, 68), (66, 126), (33, 148), (1, 100), (1, 82)]            # 2:1, 3:2, 2:3, 1:1
LEFT_BODY = [(63, 5), (122, 5), (122, 167), (52, 167), (33, 148), (1, 100), (1, 82), (32, 51), (62, 6)]
LEFT_UP = [(62, 6), (63, 5), (99, 5), (99, 18), (69, 63), (66, 68), (32, 51)]   # 2:3 slope
LEFT_DN = [(33, 148), (66, 126), (75, 132), (75, 167), (52, 167)]
LED_WELL = [(99, 18), (119, 18), (122, 21), (122, 63), (69, 63)]
NOSE_UPF = [(1, 82), (32, 51), (66, 68), (66, 73), (62, 71), (33, 57), (6, 84), (1, 86)]
NOSE_DNF = [(1, 96), (6, 98), (34, 140), (58, 124), (66, 124), (66, 126), (33, 148), (1, 100)]
SHOULDER = (82, 0, 117, 7)
SPEAKER = [(79, 152), (113, 152), (110, 161), (76, 161)]                        # 1:3
TOUCH_SURR = (58, 65, 122, 127)
TOUCH_RING = (51, 73, 115, 120)

BRIDGE = (118, 1, 307, 173)
MID = (121, 11, 304, 148)
BEZEL = (123, 14, 302, 127)          # 180 x 114: the screen now fills the bridge edge to edge

def L1(y): return 364 + (y - 2)      # armour upper-right edge, 1:1
def L2(y): return 339 + (y - 8)      # armour lower-left edge, 1:1
ARMOUR_BAND = [(343, 2), (364, 2), (412, 50), (412, 86), (404, 86), (404, 73), (339, 8), (339, 6)]
BRACKET_OUT = (356, 1, 417, 65)
HOLE = [(374, 8), (411, 8), (411, 45)]                                          # 1:1, parallel to L1
ARMOUR_SIDE = (404, 81, 417, 127)
SIDE_PORT = (407, 91, 414, 120)
ARMOUR_BOTTOM = (335, 123, 418, 173)
MIC = (311, 21, 341, 35)
DPAD_C = (344, 77); DPAD_R = 33
SQUARE = (311, 113, 328, 130)
BACK_C = (375, 123); BACK_R = 11

def raised(img, m, base, hi, lo, hi2=None, lo2=None, gap=True, shadow=C['RB_LO']):
    """A part that sits ON the surface: 1px dark parting gap, cast shadow down-right, lit top-left."""
    if gap:
        ring = (sh(m, 1, 0) | sh(m, -1, 0) | sh(m, 0, 1) | sh(m, 0, -1)) & ~m
        sd = (sh(m, 1, 1) | sh(m, 1, 2) | sh(m, 0, 2)) & ~m & ~ring
        img[sd & (img[..., 3] > 0)] = shadow
        img[ring & (img[..., 3] > 0)] = C['OUT']
    bevel(img, m, base, hi, lo, hi2, lo2)

def dome(img, m, cx, cy, R, base, hi, hi2, lo, deep, glint):
    """Convex cap: big lit crescent upper-left, shaded crescent lower-right, rim bevel."""
    bevel(img, m, base, hi, deep, hi2, lo)
    core = inner(m, 2)
    img[core & (np.hypot(XX - (cx - R * 0.18), YY - (cy - R * 0.18)) > R * 0.88)] = hi2
    img[core & (np.hypot(XX - (cx + R * 0.2), YY - (cy + R * 0.2)) > R * 0.9)] = lo
    gx, gy = int(round(cx - R * 0.45)), int(round(cy - R * 0.5))
    px(img, gx, gy, glint); px(img, gx + 1, gy, hi); px(img, gx, gy + 1, hi)

# ---------------------------------------------------------------- field wear (2026-12-06, v2 of the wear pass)
# A used device, built in layers of clean clusters (never single stray pixels):
#   A. edge wear along every exposed edge of the silhouette and along the raised ridges (lens-shaped runs)
#   B. grime packed into seams and the lower-right corners under every raised part
#   C. scratch fields: groups of parallel gouges (dark groove + lit lip) on the big plastic surfaces
#   D. polish where the hands hold it, rubbed paint on every crimson part, worn legends on the keys
#   E. field fixes and history: tape wrapped round the nose, tape on the grip, a torn label, a stripped screw,
#      tally marks scratched into the chin, a chip out of the left wing, a chipped logo
# Wear colours on parts that have press sprites stay inside the press ramps (see make_kit_v3 RAMPS).
GRIME = hx('#0A0B0E')

def _mix(img, m, target, a):
    if not m.any(): return
    c = img[m, :3].astype(float)
    img[m, :3] = np.clip(np.round(c * (1 - a) + np.array(target[:3], float) * a), 0, 255).astype(np.uint8)

def _lum(img): return img[..., :3].astype(int).sum(2) // 3

def _disk_level(shape_pts, r_of):
    """Max-level map from a list of (x, y, r): 1 inside r, 2 inside 0.62 r, 3 inside 0.3 r."""
    L = np.zeros((H, W), np.uint8)
    for (x, y, r) in shape_pts:
        y0, y1, x0, x1 = max(0, y - r), min(H, y + r + 1), max(0, x - r), min(W, x + r + 1)
        dd = np.hypot(XX[y0:y1, x0:x1] - x, YY[y0:y1, x0:x1] - y)
        lv = np.where(dd <= r * 0.3, 3, np.where(dd <= r * 0.62, 2, np.where(dd <= r, 1, 0))).astype(np.uint8)
        L[y0:y1, x0:x1] = np.maximum(L[y0:y1, x0:x1], lv)
    return L

def _hits(rnd, m, every, rmin, rmax, avoid):
    ys, xs = np.nonzero(m & ~avoid)
    if len(xs) == 0: return []
    n = max(1, len(xs) // every)
    out = []
    for _ in range(n):
        k = rnd.randrange(len(xs)); out.append((int(xs[k]), int(ys[k]), rnd.randint(rmin, rmax)))
    return out

def _bres(x0, y0, x1, y1):
    pts = []
    dx, dy = abs(x1 - x0), -abs(y1 - y0); sx = 1 if x0 < x1 else -1; sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        pts.append((x0, y0))
        if x0 == x1 and y0 == y1: break
        e2 = 2 * err
        if e2 >= dy: err += dy; x0 += sx
        if e2 <= dx: err += dx; y0 += sy
    return pts

def gouge(img, x0, y0, x1, y1, allow, fresh=True):
    g = np.zeros((H, W), bool); lip = np.zeros((H, W), bool); fr = np.zeros((H, W), bool)
    pts = _bres(x0, y0, x1, y1)
    for i, (x, y) in enumerate(pts):
        if 0 <= x < W and 0 <= y + 1 < H:
            g[y, x] = True; lip[y + 1, x] = True
            if fresh and i < 2: fr[y + 1, x] = True
    g &= allow; lip &= allow & ~g; fr &= allow & ~g
    _mix(img, g, GRIME, 0.55)
    _mix(img, lip & ~fr, C['WEAR2'], 0.42)
    _mix(img, fr, C['WEAR2'], 0.75)

def scratch_field(img, rnd, x, y, d, n, lmin, lmax, allow, gap=3):
    """A scuff: one long gouge and a few shorter ones beside it, uneven lengths, gaps and starts
    (a drag across grit, not a printed hatch)."""
    dx, dy = d
    nx, ny = (0, 1) if abs(dx) >= abs(dy) else (1, 0)
    off = 0
    for i in range(n):
        L = lmax if i == 0 else rnd.randint(lmin, max(lmin, lmax * 2 // 3))
        s0 = rnd.randint(0, max(0, lmax - L)) if i else 0
        k0 = s0 // max(abs(dx), abs(dy))
        sx = x + nx * off + dx * k0; sy = y + ny * off + dy * k0
        k = max(1, L // max(abs(dx), abs(dy)))
        gouge(img, sx, sy, sx + dx * k, sy + dy * k, allow, fresh=(i == 0))
        off += rnd.choice((2, 3, 3, 4, 5))

def field_wear(img, M):
    rnd = random.Random(1906)
    A = img[..., 3] > 0
    bm, nose, br, bot, body, rbody = M['bm'], M['nose'], M['br'], M['bot'], M['body'], M['rbody']
    band, side, mic, collar, disk, sb = M['band'], M['side'], M['mic'], M['collar'], M['disk'], M['sb']
    gx0, gy0, gx1, gy1 = BEZEL[0] + 2, BEZEL[1] + 2, BEZEL[2] - 2, BEZEL[3] - 2
    glass = np.zeros((H, W), bool); glass[gy0 - 1:gy1 + 2, gx0 - 1:gx1 + 2] = True
    keys = np.zeros((H, W), bool)
    for i in range(5):
        x0 = 126 + i * 36; keys |= mask_rrect(x0 - 1, 131, x0 + 31, 144, 2)
    sq = mask_rrect(SQUARE[0] - 1, SQUARE[1] - 1, SQUARE[2] + 1, SQUARE[3] + 1, 3)
    back = mask_circle(BACK_C[0], BACK_C[1], BACK_R + 1)
    dpad = mask_circle(DPAD_C[0], DPAD_C[1], DPAD_R + 4)
    leds = np.zeros((H, W), bool)
    for (x, y) in [(98, 31), (94, 38), (89, 45), (85, 52)]: leds[y - 2:y + 4, x - 2:x + 19] = True
    strip = mask_poly([(352, 11), (363, 11), (406, 56), (395, 56)])
    touch = mask_rrect(TOUCH_RING[0] - 1, TOUCH_RING[1] - 1, TOUCH_RING[2] + 1, TOUCH_RING[3] + 1, 23)
    hard = glass | keys | sq | back | dpad | leds | strip | touch | mask_rrect(MIC[0] - 1, MIC[1] - 1, MIC[2] + 1, MIC[3] + 1, 3)
    plastic = A & ~hard
    # ------------------------------------------------ E1. tape wrapped round the nose (two turns + a loose tail)
    u = XX - (YY - 90) // 4
    wrap = nose & (u >= 11) & (u <= 24) & ~touch
    tail = mask_poly([(13, 120), (19, 120), (21, 128), (16, 131)]) & ~A          # torn end lifting off
    tape_all = wrap | tail
    img[tape_all] = C['TAPE']
    seam = wrap & (u == 17)
    img[seam] = C['TAPE_LO']; img[wrap & (u == 18)] = C['TAPE_HI']
    img[tape_all & ~sh(tape_all, 1, 0)] = C['TAPE_HI']             # left edge of the wrap catches light
    img[tape_all & ~sh(tape_all, -1, 0)] = C['TAPE_LO']
    for (x, y) in [(13, 80), (16, 106), (22, 70), (20, 120)]:     # creases across the turns
        for k in range(4):
            if wrap[y + k, x + k // 2]: img[y + k, x + k // 2] = C['TAPE_FOLD']
    img[tail & ~sh(tail, 0, 1)] = C['TAPE_HI']
    img[tail & ~sh(tail, 0, -1)] = C['TAPE_LO']
    # ------------------------------------------------ A. edge wear: silhouette edge everywhere, raised ridges sparser
    sil1 = A & ~inner(A, 1); sil3 = A & ~inner(A, 3)
    hits = _hits(rnd, sil1, 15, 4, 9, hard | tape_all)
    ridge = np.zeros((H, W), bool)
    for m in (bm, band, side, bot, body, rbody, M['mid'], M['plate'], sb):
        ridge |= m & ~inner(m, 1)
    hits_r = _hits(rnd, ridge & ~sil1, 24, 3, 6, hard | tape_all)
    hits += [(3, 84, 7), (1, 96, 5), (18, 64, 8), (30, 52, 6), (14, 120, 7), (36, 148, 6), (62, 6, 6), (84, 1, 5),
             (118, 3, 7), (306, 4, 7), (120, 172, 8), (305, 171, 7), (200, 173, 9), (240, 1, 8), (417, 20, 8),
             (416, 120, 7), (417, 160, 8), (390, 173, 9), (345, 173, 6), (356, 3, 6), (302, 60, 6), (52, 167, 7)]
    L = _disk_level(hits, None)
    Lr = _disk_level(hits_r, None)
    r1 = A & ~inner(A, 1); r2 = inner(A, 1) & ~inner(A, 2); r3 = inner(A, 2) & ~inner(A, 3)
    ok = ~hard & ~tape_all
    _mix(img, ok & r1 & (L >= 1), C['WEAR1'], 0.55)
    _mix(img, ok & r1 & (L >= 2), C['WEAR2'], 0.55)
    _mix(img, ok & r2 & (L >= 2), C['WEAR1'], 0.45)
    _mix(img, ok & r3 & (L >= 3), C['WEAR1'], 0.30)
    rr1 = ridge & ~sil1
    rr2 = sh(rr1, 1, 1) & ~rr1 & A
    _mix(img, ok & rr1 & (Lr >= 1), C['WEAR1'], 0.45)
    _mix(img, ok & rr1 & (Lr >= 2), C['WEAR2'], 0.45)
    _mix(img, ok & rr2 & (Lr >= 3), C['WEAR1'], 0.30)
    # ------------------------------------------------ B. grime in seams and under the lower-right of raised parts
    lum = _lum(img)
    seamm = A & (lum < 17) & ~glass & ~sil3
    near = (sh(seamm, 1, 0) | sh(seamm, -1, 0) | sh(seamm, 0, 1) | sh(seamm, 0, -1) |
            sh(seamm, 2, 0) | sh(seamm, 0, 2)) & ~seamm & A & (lum >= 17) & ~glass & ~keys & ~tape_all
    near &= ~mask_circle(DPAD_C[0], DPAD_C[1], DPAD_R) & ~mask_circle(BACK_C[0], BACK_C[1], BACK_R)
    gh = _hits(rnd, near, 28, 3, 7, np.zeros((H, W), bool))
    for (x, y, r) in [(152, 145, 6), (188, 146, 5), (296, 146, 6), (330, 132, 6), (382, 113, 5), (387, 134, 6),
                      (334, 40, 5), (120, 64, 6), (114, 128, 7), (74, 167, 6), (118, 150, 6), (305, 128, 6)]:
        gh.append((x, y, r))
    G = _disk_level(gh, None)
    _mix(img, near & (G >= 1), GRIME, 0.32)
    _mix(img, near & (G >= 2) & (sh(near, 1, 1) | sh(near, 0, 1)), GRIME, 0.30)
    # ------------------------------------------------ C. scratch fields on the big surfaces
    allow = plastic & ~tape_all & ~sil1
    for (x, y, d, n, lo, hi) in [
            (50, 42, (2, -1), 3, 6, 20), (64, 26, (3, -1), 2, 5, 16), (88, 140, (2, 1), 1, 4, 9), (74, 14, (3, -1), 2, 5, 14), (40, 100, (2, -1), 2, 4, 10),
            (56, 142, (3, -1), 2, 4, 14), (60, 160, (2, -1), 1, 5, 8), (108, 148, (1, -1), 2, 3, 7),
            (132, 154, (3, 1), 2, 5, 16), (278, 148, (3, -1), 2, 4, 12), (150, 4, (3, -1), 1, 8, 15),
            (276, 4, (3, 1), 2, 4, 10), (309, 50, (2, -1), 2, 4, 9), (380, 112, (2, -1), 3, 6, 20),
            (312, 164, (1, -1), 2, 5, 12), (402, 98, (1, -2), 1, 4, 8), (346, 49, (3, -1), 1, 4, 7),
            (358, 28, (2, 1), 2, 5, 12), (412, 40, (1, 2), 1, 4, 6)]:
        scratch_field(img, rnd, x, y, d, n, lo, hi, allow)
    # deep gouges in the rubber grip block
    ib = inner(bot, 2) & (YY > 137) & ~back
    for (x0, y0, x1, y1) in [(366, 152, 392, 139), (372, 156, 386, 149), (340, 160, 348, 156)]:
        gouge(img, x0, y0, x1, y1, ib)
    # ------------------------------------------------ D. polish where the hands hold it
    polish = np.zeros((H, W), bool)
    for (y, xa, xb) in [(141, 350, 362), (142, 346, 366), (143, 344, 368), (144, 342, 370), (145, 342, 370),
                        (146, 340, 368), (147, 340, 366), (148, 342, 362), (149, 344, 358)]:
        polish[y, xa:xb + 1] = True
    for (y, xa, xb) in [(128, 34, 44), (129, 31, 46), (130, 30, 46), (131, 31, 44), (132, 34, 40)]:
        polish[y, xa:xb + 1] = True                                # lower nose, where the left thumb rests
    polish &= A & ~hard & ~tape_all
    _mix(img, polish, C['WEAR1'], 0.18)
    _mix(img, polish & ~sh(polish, 0, 1), C['WEAR1'], 0.18)
    # tape on the grip block corner
    tape = bot & (XX + YY >= 558) & (XX + YY <= 569)
    img[tape] = C['TAPE']
    img[tape & ~sh(tape, 1, 1)] = C['TAPE_HI']
    img[tape & ~sh(tape, -1, -1)] = C['TAPE_LO']
    for k in (237, 251):
        img[tape & (XX - YY == k)] = C['TAPE_FOLD']; img[tape & (XX - YY == k + 1)] = C['TAPE_HI']
    # torn label on the lower left wing: faded, one corner peeled, the right end ripped off (glue left behind)
    lab = mask_rrect(80, 130, 104, 141, 1) & body
    rip = (XX >= 99) & (((YY - 130) % 5) < 3) | (XX >= 102)
    glue = lab & rip
    lab &= ~rip
    img[glue] = hx('#36352F')
    img[lab] = hx('#59564C')
    img[lab & ~sh(lab, 0, 1)] = hx('#6A665A')
    img[lab & ~sh(lab, 0, -1)] = hx('#4C493F')
    for (y, x0, x1) in [(133, 83, 92), (136, 83, 89), (138, 83, 95)]:
        img[y, x0:x1 + 1][lab[y, x0:x1 + 1]] = hx('#3A372F')
    peel = mask_poly([(80, 130), (85, 130), (80, 135)])
    img[peel & lab] = hx('#77725F'); img[sh(peel, 1, 1) & ~peel & lab] = hx('#3F3E39')
    # ------------------------------------------------ D2. crimson parts: rubbed paint, chips to the graphite under it
    cx, cy = DPAD_C
    d = np.hypot(XX - cx, YY - cy); ang = np.degrees(np.arctan2(YY - cy, XX - cx))
    for a0, span in [(-90, 22), (0, 16)]:
        da = np.abs((ang - a0 + 540) % 360 - 180)
        off = np.abs(XX - cx) if a0 in (-90, 90) else np.abs(YY - cy)
        arc = (d >= 20) & (d < 25) & (da <= span) & (off >= 2)
        img[arc] = C['CRW']
        img[arc & (d >= 21.5) & (d < 23.5) & (da <= span - 8) & (a0 == -90)] = C['CRW_HI']
    for a0, w in [(205, 8), (62, 6), (325, 7), (128, 5), (250, 4), (20, 5), (160, 6)]:
        da = np.abs((ang - a0 + 540) % 360 - 180)
        chip = (d > DPAD_R - 3.2) & (d <= DPAD_R) & (da <= w)
        img[chip] = C['W_LO']
        img[chip & (d > DPAD_R - 2.2) & (da <= w - 2)] = C['W_HI2']
    img[mask_circle(cx + 3, cy + 3, 3) & mask_circle(cx, cy, 8)] = C['CRW']
    px(img, cx + 2, cy + 2, C['CRW_HI'])
    bx, by = BACK_C
    db = np.hypot(XX - bx, YY - by); ab = np.degrees(np.arctan2(YY - by, XX - bx))
    for a0, w in [(140, 30), (20, 18)]:
        da = np.abs((ab - a0 + 540) % 360 - 180)
        img[(db > BACK_R - 2.6) & (db <= BACK_R - 0.5) & (da <= w)] = C['CRW']
    for (x, y) in [(bx - 7, by + 3), (bx - 6, by + 3), (bx - 7, by + 4), (bx - 6, by + 4), (bx - 5, by + 5), (bx - 4, by + 5)]:
        px(img, x, y, C['CRW'])
    # touchpad trim: rubbed through at the top-left and bottom, two chips
    tr = mask_rrect(*TOUCH_RING, 22) & ~mask_rrect(TOUCH_RING[0] + 2, TOUCH_RING[1] + 2, TOUCH_RING[2] - 2, TOUCH_RING[3] - 2, 20)
    for (x0, x1, y0, y1) in [(58, 76, 70, 82), (78, 96, 116, 121), (104, 112, 74, 80)]:
        seg = tr & (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)
        img[seg] = C['CRW']; img[seg & (XX >= x0 + 3) & (XX <= x1 - 3)] = C['CRW_HI']
    for (x0, x1, y0, y1) in [(51, 53, 92, 96), (99, 102, 118, 121)]:
        img[tr & (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)] = C['W_LO']
    # shoulder key: paint rubbed off its top edge
    img[sb & (YY <= 2) & (XX >= 98) & (XX <= 110)] = C['CRW_HI']
    img[sb & (YY == 3) & (XX >= 100) & (XX <= 107)] = C['CRW']
    # ------------------------------------------------ D3. hard keys: shiny thumb spot, rubbed legends (in the rubber ramp)
    for i, wear in enumerate([2, 0, 3, 1, 3]):
        x0 = 126 + i * 36
        face = mask_rrect(x0 + 2, 133, x0 + 28, 142, 2)
        if wear >= 1:
            spot = mask_rrect(x0 + 8, 139, x0 + 22, 141, 1) & face
            img[spot & np.all(img[..., :3] == np.array(C['RB'][:3]), 2)] = C['RB_HI2']
        if wear >= 2:                                               # legend rubbed half away
            icon = face & np.all(img[..., :3] == np.array(C['ICON'][:3]), 2) & (YY >= 138)
            img[icon] = C['RB_HI']
        if wear >= 3:
            img[mask_rrect(x0, 132, x0 + 30, 143, 2) & (YY == 132) & (XX >= x0 + 3) & (XX <= x0 + 12)] = hx('#3A3F47')
    # dents: a pushed-in dimple, dark on its lit (upper-left) wall, light on the lower-right wall
    for (x, y, r) in [(80, 24, 4), (330, 62, 3), (60, 152, 3)]:
        dm = mask_circle(x, y, r) & plastic & ~tape_all
        ring_ = dm & ~inner(dm, 1)
        _mix(img, ring_ & (XX + YY < x + y), GRIME, 0.45)
        _mix(img, ring_ & (XX + YY > x + y + 1), C['WEAR2'], 0.45)
        _mix(img, inner(dm, 1) & (XX + YY < x + y), GRIME, 0.18)
    # ------------------------------------------------ E2. stripped screw, chip out of the wing, tally marks, chipped logo
    rect(img, 410, 163, 411, 164, C['OUT']); px(img, 412, 163, C['WEAR1']); px(img, 409, 165, C['WEAR1'])
    gouge(img, 407, 166, 413, 162, A & ~tape_all)
    notch = (YY >= 163 + np.abs(XX - 94)) & (YY <= 167) & body
    img[notch] = 0
    img[(sh(notch, 0, -1) | sh(notch, -1, 0)) & ~notch & body & (XX >= 94)] = C['WEAR2']
    img[(sh(notch, 0, -1) | sh(notch, 1, 0)) & ~notch & body & (XX < 94)] = C['W_LO']
    for k in range(4):                                             # tally: four strokes and a strike
        gouge(img, 258 + k * 5, 165, 260 + k * 5, 158, A, fresh=False)
    gouge(img, 255, 164, 277, 157, A)
    for (x0, y0, x1, y1) in [(199, 160, 202, 163), (232, 155, 235, 157), (183, 156, 185, 157)]:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if tuple(img[y, x, :3]) in (tuple(hx('#121418')[:3]), tuple(hx('#3B4048')[:3])):
                    img[y, x] = C['BR']


def draw_device(on):
    rnd = random.Random(11)
    img = np.zeros((H, W, 4), np.uint8)

    # ================= LEFT WING
    sb = mask_rrect(*SHOULDER, 2)
    bevel(img, sb, C['CR'], C['CR_HI'], C['CR_LO'], C['CR_HI2'], None)
    rect(img, 86, 1, 95, 1, C['CR_GLINT'])

    body = mask_poly(LEFT_BODY)
    bevel(img, body, C['W_BASE'], C['W_HI'], C['W_LO'], C['W_HI2'], None)
    up = mask_poly(LEFT_UP) & inner(body, 1)
    img[up] = C['W_UP']
    img[edges(mask_poly(LEFT_UP), 1)[2] & inner(body, 1)] = C['W_LO']           # crease at the foot of the slope
    img[mask_poly([(66, 8), (86, 8), (80, 11), (63, 11)]) & inner(up, 1)] = C['W_HI2']
    dn = mask_poly(LEFT_DN) & inner(body, 1)
    img[dn] = C['W_DN']
    img[edges(mask_poly(LEFT_DN), 1)[0] & inner(body, 1)] = C['W_HI2']

    well = mask_poly(LED_WELL)
    bevel(img, well, C['RB_DEEP'], C['RB_LO'], C['W_HI'], raised=False)
    leds_on = [C['G2'], C['G2'], C['G3'], C['R1']]
    for i, (x, y) in enumerate([(98, 31), (94, 38), (89, 45), (85, 52)]):
        rect(img, x - 1, y - 1, x + 8, y + 2, C['RB_LO'])
        rect(img, x, y, x + 7, y + 1, C['LEDOFF'])
        if on:
            rect(img, x, y, x + 7, y, leds_on[i]); rect(img, x, y + 1, x + 7, y + 1, leds_on[i] if i != 3 else C['R2'])
            px(img, x, y, C['G1'] if i < 3 else hx('#FF9A8A'))
        rect(img, x + 11, y, x + 11 + [6, 4, 5, 4][i], y + 1, C['RB_HI2'])
    line(img, 72, 60, 119, 60, C['RB_HI2'])

    nose = mask_poly(NOSE) | mask_rrect(*TOUCH_SURR, 7)
    bevel(img, nose, C['RB'], C['RB_HI'], C['RB_LO'], C['RB_HI2'], None)
    img[mask_poly(NOSE_UPF) & inner(nose, 1)] = C['RB_HI2']
    img[mask_poly(NOSE_DNF) & inner(nose, 1)] = C['RB_DEEP']
    line(img, 6, 84, 33, 57, C['RB_HI']); line(img, 33, 57, 57, 69, C['RB_HI'])
    line(img, 6, 98, 34, 140, C['RB_LO']); line(img, 34, 140, 58, 124, C['RB_LO'])

    # touchpad: crimson stadium trim, dark pad, faint cross
    ring = mask_rrect(*TOUCH_RING, 22)
    inside = mask_rrect(TOUCH_RING[0] + 2, TOUCH_RING[1] + 2, TOUCH_RING[2] - 2, TOUCH_RING[3] - 2, 20)
    img[ring] = C['CR']
    t, l, b, r = edges(ring, 1)
    img[t | l] = C['CR_HI']; img[b | r] = C['CR_LO']
    bevel(img, inside, C['RB_HI2'], C['RB_LO'], C['RB_HI'], raised=False)
    img[mask_rrect(60, 79, 83, 84, 3) & inner(inside, 2)] = C['RB_HI']
    cx, cy = 84, 96
    for (a0, a1) in [((cx - 13, cy), (cx - 5, cy)), ((cx + 5, cy), (cx + 13, cy)), ((cx, cy - 9), (cx, cy - 4)), ((cx, cy + 4), (cx, cy + 9))]:
        line(img, *a0, *a1, C['RB_LO'])
        if a0[1] == a1[1]: line(img, a0[0], a0[1] + 1, a1[0], a1[1] + 1, C['RB_HI'])
        else: line(img, a0[0] + 1, a0[1], a1[0] + 1, a1[1], C['RB_HI'])

    sp = mask_poly(SPEAKER)
    bevel(img, sp, C['RB_DEEP'], C['RB_LO'], C['W_HI'], raised=False)
    stamp(img, 83, 154, ["..#", ".##", "###", ".##", "..#"], C['ICON_DIM'])
    for x0 in (96, 101, 106):                                                   # 1:2 slashes
        line(img, x0 + 3, 153, x0, 159, C['ICON']); line(img, x0 + 4, 153, x0 + 1, 159, C['ICON_DIM'])

    # ================= RIGHT WING
    rbody = mask_rrect(302, 3, 417, 171, 6)
    for y in range(0, 86):
        rbody[y, L2(y) + 2:] = False
    rbody |= mask_rrect(404, 60, 417, 90, 0)
    bevel(img, rbody, C['W_BASE'], C['W_HI'], C['W_LO'], C['W_HI2'], None)
    img[mask_poly([(311, 5), (338, 5), (341, 8), (314, 8)]) & inner(rbody, 1)] = C['W_UP']
    plate = mask_rrect(309, 136, 334, 170, 2)
    img[plate & inner(rbody, 1)] = C['W_DN']
    img[edges(plate, 1)[0] & inner(rbody, 1)] = C['W_HI2']
    rect(img, 308, 133, 334, 134, C['RB_DEEP']); rect(img, 308, 135, 334, 135, C['W_HI'])

    # carabiner bracket: graphite loop, rim parallel to the armour
    br = mask_rrect(*BRACKET_OUT, 6)
    for y in range(H):
        br[y, :max(0, min(L1(y), 412))] = False
    hole = mask_poly(HOLE)
    br &= ~hole
    bevel(img, br, hx('#2E3238'), C['W_HI'], C['RB_LO'], hx('#3A3F47'), None)
    img[sh(hole, 0, 1) & br] = hx('#454B54')          # lower lip of the hole catches light
    img[sh(hole, -1, 0) & br] = C['RB_LO']
    # chip: a clean 45-degree bite out of the bracket's top-right corner, bright fresh edge
    chip = mask_poly([(406, 0), (417, 0), (417, 11)])
    img[chip & br] = 0
    br &= ~chip
    for k in range(9):
        px(img, 407 + k, 1 + k, C['WEAR2']); px(img, 406 + k, 1 + k, C['WEAR1'])

    band = mask_poly(ARMOUR_BAND)
    bevel(img, band, C['RB'], C['RB_HI'], C['RB_LO'], C['RB_HI2'], None)
    strip = mask_poly([(354, 13), (361, 13), (404, 56), (397, 56)])          # 1:1 charge slot
    bevel(img, strip, C['RB_DEEP'], C['RB_LO'], C['RB_HI'], C['OUT'], None, raised=False)
    def along(t): return (int(round(357 + 43 * t)), int(round(15 + 43 * t)))
    for i, t in enumerate((0.04, 0.16)):
        x, y = along(t)
        col = (C['G1'] if i == 0 else C['G2']) if on else C['LEDOFF']
        stamp(img, x, y, ["##", "##"], col)
    x, y = along(0.3)
    stamp(img, x - 1, y - 1, ["####.", "#..#.", "#..##", "#..#.", "####."], C['G2'] if on else C['ICON_DIM'])
    if on: stamp(img, x - 1, y - 1, [".....", ".##..", ".##..", ".##..", "....."], C['G1'])
    for t in (0.5, 0.64, 0.78):
        x, y = along(t); stamp(img, x, y, ["#.", ".#", "#."], hx('#4A515B'))
    x, y = along(0.92); stamp(img, x, y, ["##", "##"], C['RB_HI'])

    side = mask_rrect(*ARMOUR_SIDE, 1)
    bevel(img, side, C['RB'], C['RB_HI'], C['RB_LO'], C['RB_HI2'], None)
    bevel(img, mask_rrect(*SIDE_PORT, 2), C['OUT'], C['RB_LO'], C['RB_HI'], raised=False)

    bot = mask_rrect(*ARMOUR_BOTTOM, 8)
    bevel(img, bot, C['RB'], C['RB_HI'], C['RB_LO'], C['RB_HI2'], None)
    ib = inner(bot, 2)
    img[ib & (YY <= 132)] = C['RB_HI2']
    line(img, 337, 135, 415, 135, C['RB_LO'], ib); line(img, 337, 136, 415, 136, C['RB_HI'], ib)
    for x0 in (351, 363, 375, 387, 399):                                         # 1:2 grip ribs
        line(img, x0, 166, x0 + 4, 158, C['RB_LO'], ib); line(img, x0 + 1, 166, x0 + 5, 158, C['RB_HI'], ib)
    for (rx, ry) in [(342, 163), (410, 163)]:
        rect(img, rx, ry, rx + 1, ry + 1, C['RB_HI']); px(img, rx + 1, ry + 1, C['OUT'])

    mic = mask_rrect(*MIC, 3)
    raised(img, mic, C['RB'], C['RB_HI'], C['RB_LO'], shadow=C['W_LO'])
    for k in (0, 4):
        rect(img, 315, 25 + k, 321, 25 + k, C['OUT']); rect(img, 315, 26 + k, 321, 26 + k, C['RB_HI2'])
    stamp(img, 326, 24, [".#.", "###", "###", ".#.", "#.#", ".#."], C['ICON_DIM'])

    # small square button - raised, not sunk
    raised(img, mask_rrect(*SQUARE, 3), C['RB'], C['RB_HI'], C['RB_LO'], C['RB_HI2'], None, shadow=C['W_LO'])
    stamp(img, 316, 118, ["#####..", "#...#..", "#.#####", "###...#", "..#...#", "..#####"], C['ICON'])

    # D-pad: raised rubber collar, big convex crimson disc, 4 radial slots, raised centre cap
    cx, cy = DPAD_C; R = DPAD_R
    collar = mask_circle(cx, cy, R + 3)
    raised(img, collar, C['RB'], C['RB_HI'], C['RB_LO'], C['RB_HI2'], None, shadow=C['W_LO'])
    img[mask_circle(cx, cy, R + 1) & ~mask_circle(cx, cy, R)] = C['OUT']        # parting line
    disk = mask_circle(cx, cy, R)
    dome(img, disk, cx, cy, R, C['CR'], C['CR_HI'], C['CR_HI2'], C['CR_LO'], C['CR_DEEP'], C['CR_GLINT'])
    d = np.hypot(XX - cx, YY - cy); ang = np.arctan2(YY - cy, XX - cx)
    img[inner(disk, 2) & (d > R - 7) & (d < R - 5) & (ang > -2.4) & (ang < -2.0)] = C['CR_GLINT']   # rubbed shine
    for k, (ux, uy) in enumerate([(0, -1), (1, 0), (0, 1), (-1, 0)]):
        for rr in range(16, R - 4):
            x, y = cx + ux * rr, cy + uy * rr
            px(img, x, y, C['CR_DEEP'])
            px(img, x + (1 if uy else 0), y + (1 if ux else 0), C['CR_HI2'] if k in (0, 3) else C['CR_LO'])
    img[mask_circle(cx, cy, 12) & ~mask_circle(cx, cy, 11)] = C['CR_DEEP']      # groove around the cap
    cap = mask_circle(cx, cy, 10)
    sdw = sh(cap, 1, 1) & ~cap & mask_circle(cx, cy, 11)
    img[sdw] = C['OUT']
    bevel(img, cap, hx('#7A222B'), C['CR_HI'], C['CR_DEEP'], C['CR_HI2'], C['CR_LO'])
    img[mask_circle(cx - 3, cy - 3, 3) & inner(cap, 2)] = hx('#8A2A33')
    px(img, cx - 5, cy - 4, C['CR_GLINT']); px(img, cx - 4, cy - 5, C['CR_GLINT'])

    # back button: raised crimson cap sitting proud of the armour
    bx, by = BACK_C
    bm_ = mask_circle(bx, by, BACK_R)
    raised(img, bm_, C['CR'], C['CR_HI'], C['CR_LO'], shadow=C['RB_LO'])
    dome(img, bm_, bx, by, BACK_R, C['CR'], C['CR_HI'], C['CR_HI2'], C['CR_LO'], C['CR_DEEP'], C['CR_GLINT'])
    stamp(img, bx - 3, by - 3, [".#....", "####..", ".#..#.", ".....#", ".....#", "....#.", ".###.."],
          C['R1'] if on else C['CR_DEEP'])

    # ================= CENTRAL BRIDGE (no side rail: the screen takes its place)
    bm = mask_rrect(*BRIDGE, 7)
    for k, col in ((1, C['OUT']), (2, C['RB_LO']), (3, C['W_LO'])):
        smk = (sh(bm, k, 0) | sh(bm, -k, 0)) & ~bm & (img[..., 3] > 0)
        img[smk & (np.abs(img[..., :3].astype(int).sum(2) - sum(C['W_BASE'][:3])) < 60)] = col
    bevel(img, bm, C['BR'], C['BR_HI'], C['BR_LO'], hx('#33373E'), None)
    mid = mask_rrect(*MID, 5)
    bevel(img, mid, hx('#1D1F24'), C['RB_LO'], C['BR_HI'], C['RB_DEEP'], None, raised=False)
    rect(img, 194, 4, 231, 7, C['RB_DEEP']); rect(img, 194, 8, 231, 8, C['BR_HI'])   # sensor slit
    rect(img, 196, 5, 203, 5, hx('#2A3038'))
    bz = mask_rrect(*BEZEL, 4)
    bevel(img, bz, C['RB_DEEP'], C['OUT'], C['RB_HI'], C['RB_LO'], None, raised=False)
    gx0, gy0, gx1, gy1 = BEZEL[0] + 2, BEZEL[1] + 2, BEZEL[2] - 2, BEZEL[3] - 2
    rect(img, gx0, gy0, gx1, gy1, C['GLASS'])
    glass = np.zeros((H, W), bool); glass[gy0:gy1 + 1, gx0:gx1 + 1] = True
    if on:
        draw_screen(img, gx0, gy0, gx1, gy1)
    else:
        hgt = gy1 - gy0
        img[mask_poly([(gx0 + 12, gy0), (gx0 + 48, gy0), (gx0 + 12, gy0 + 108), (gx0 - 24, gy0 + 108)]) & glass] = C['GREF1']
        img[mask_poly([(gx0 + 54, gy0), (gx0 + 59, gy0), (gx0 + 23, gy0 + 108), (gx0 + 18, gy0 + 108)]) & glass] = C['GREF2']
        img[mask_poly([(gx1 - 36, gy1), (gx1 - 28, gy1 - 24), (gx1 - 24, gy1 - 24), (gx1 - 32, gy1)]) & glass] = C['GREF1']
    line(img, gx0, gy0, gx0 + 24, gy0, hx('#1E232A')); line(img, gx0, gy0, gx0, gy0 + 10, hx('#1E232A'))
    draw_crack(img, on, (gx1 - 9, gy0 + 7), glass, gx1, gy0)

    # light pipes + 5 hard buttons spread under the wider screen - raised keys
    for i in range(5):
        x0 = 126 + i * 36; x1 = x0 + 30; y0, y1 = 132, 143
        lit = on and i == 2
        rect(img, x0 + 4, 129, x1 - 4, 129, C['G2'] if lit else hx('#2A2E35'))
        raised(img, mask_rrect(x0, y0, x1, y1, 2), C['RB'], C['RB_HI'], C['RB_LO'], C['RB_HI2'], None, shadow=C['RB_DEEP'])
        cx_, cy_ = (x0 + x1) // 2, (y0 + y1) // 2
        icon = [
            ["#...#", ".#.#.", "..#..", ".#.#.", "#...#"],
            ["#####", ".....", "#####", ".....", "#####"],
            ["...#...", ".#.#.#.", "#..#..#", "#.....#", "#.....#", ".#...#.", "..###.."],
            ["##.##", "#...#", ".....", "#...#", "##.##"],
            [".....#", "....#.", "#..#..", ".##...", "..#..."],
        ][i]
        stamp(img, cx_ - len(icon[0]) // 2, cy_ - len(icon) // 2, icon, C['G2'] if lit else C['ICON'])
        if i in (0, 2, 4): rect(img, x0 + 2, y0 + 1, x0 + 5, y0 + 1, hx('#3A3F47'))

    draw_logo(img, 'DR-O1', 212, 156)

    # ================= field wear (2026-12-06): designed clusters only, no 1px noise over the plastic
    field_wear(img, locals())

    a = img[..., 3] > 0
    grow = sh(a, 1, 0) | sh(a, -1, 0) | sh(a, 0, 1) | sh(a, 0, -1)
    img[grow & ~a] = C['OUT']
    return img

def draw_logo(img, s, cxm, y):
    sx = 2; gap = 3; cw = 5 * sx + gap
    x = cxm - (len(s) * cw - gap) // 2 - 2
    tmp = np.zeros_like(img)
    for ch in s:
        for gy, row in enumerate(FONT[ch]):
            shear = (6 - gy) // 2
            for gx, c in enumerate(row):
                if c == '#':
                    for k in range(sx): px(tmp, x + gx * sx + k + shear, y + gy, C['RB'])
        x += cw
    m = tmp[..., 3] > 0
    img[sh(m, 0, 1) & ~m] = hx('#3B4048')
    img[m] = hx('#121418')

def draw_crack(img, on, o, glass, gx1, gy0):
    ox, oy = o
    paths = [[(ox, oy), (ox + 3, oy - 3), (ox + 5, oy - 7)],
             [(ox, oy), (ox + 4, oy + 1), (gx1, oy + 3)],
             [(ox, oy), (ox - 5, oy + 4), (ox - 7, oy + 10), (ox - 13, oy + 15), (ox - 16, oy + 22)],
             [(ox - 5, oy + 4), (ox - 11, oy + 3), (ox - 15, oy + 5)],
             [(ox, oy), (ox - 4, oy - 3), (ox - 7, oy - 7)],
             [(ox - 7, oy + 10), (ox - 4, oy + 15)]]
    for p in paths:
        for i in range(len(p) - 1):
            pts = line(img, *p[i], *p[i + 1], C['CRACK'], glass)
            for (x, y) in pts[::3]:
                if glass[y, x]: px(img, x, y, C['CRACK_HI'])
    for (dx, dy) in [(0, 0), (1, 0), (0, 1), (-1, 0), (0, -1)]: px(img, ox + dx, oy + dy, C['CRACK_HI'])
    px(img, ox + 1, oy + 1, hx('#C4CBD2'))
    if on:
        for (x, y, c) in [(ox - 3, oy + 2, 'G1'), (ox + 3, oy + 3, 'R1'), (ox - 7, oy + 7, 'G2'),
                          (ox + 2, oy - 3, 'R1'), (ox - 10, oy + 9, 'G1')]:
            px(img, x, y, C[c])

def draw_screen(img, gx0, gy0, gx1, gy1):
    rect(img, gx0, gy0, gx1, gy1, C['SBG'])
    AW, AH = 170, 104
    X = (gx0 + gx1 + 1) // 2 - AW // 2; Y = (gy0 + gy1 + 1) // 2 - AH // 2
    for y in range(gy0, gy1 + 1):
        for x in range(gx0, gx1 + 1):
            if (x - X) % 3 == 2 or (y - Y) % 3 == 2: img[y, x] = C['SGRID']
    def T(x, y, s, c): text(img, X + x, Y + y, s, C[c])
    def R(x0, y0, x1, y1, c): rect(img, X + x0, Y + y0, X + x1, Y + y1, C[c])
    def Pp(x, y, c): px(img, X + x, Y + y, C[c])

    # status bar
    for i, h in enumerate((2, 3, 4, 6)): R(1 + i * 2, 7 - h, 1 + i * 2, 6, 'G2')
    T(11, 0, '[', 'R1'); T(17, 0, 'DR-OS', 'G1'); T(47, 0, ']', 'R1')
    for (x, y) in [(1, 0), (2, 0), (3, 0), (0, 1), (4, 1), (-1, 2), (2, 2), (5, 2), (0, 3), (4, 3), (1, 4), (2, 4), (3, 4)]:
        Pp(104 + x, 1 + y, 'G2')
    for i in range(4): R(113 + i * 5, 1, 116 + i * 5, 5, 'G2' if i < 3 else 'G4')
    R(138, 0, 150, 6, 'G3'); R(139, 1, 149, 5, 'SBG'); R(151, 2, 151, 4, 'G3'); R(140, 2, 146, 4, 'G2')
    R(0, 9, AW - 1, 9, 'G3')

    # left column: protocol chip + status
    R(0, 12, 52, 89, 'G4'); R(1, 13, 51, 88, 'SBG')
    cx, cy = 26, 31
    for (x0, y0, x1, y1) in [(cx - 10, cy - 3, 6, cy - 3), (6, cy - 3, 6, 17), (cx + 10, cy + 3, 46, cy + 3), (46, cy + 3, 46, 44)]:
        line(img, X + x0, Y + y0, X + x1, Y + y1, C['G3'])
    R(5, 16, 7, 18, 'G2'); R(45, 44, 47, 46, 'G2')
    line(img, X + cx, Y + cy + 10, X + cx, Y + cy + 14, C['G3']); R(cx - 2, cy + 14, cx + 2, cy + 18, 'R1'); Pp(cx, cy + 16, 'SBG')
    R(cx - 8, cy - 8, cx + 8, cy + 8, 'G2'); R(cx - 7, cy - 7, cx + 7, cy + 7, 'G5')
    for k in (-5, -1, 3):
        R(cx + k, cy - 10, cx + k + 1, cy - 9, 'G2'); R(cx + k, cy + 9, cx + k + 1, cy + 10, 'G2')
        R(cx - 10, cy + k, cx - 9, cy + k + 1, 'G2'); R(cx + 9, cy + k, cx + 10, cy + k + 1, 'G2')
    Pp(cx - 6, cy - 6, 'G1')
    R(cx - 4, cy - 1, cx + 3, cy + 5, 'G1'); R(cx - 1, cy + 1, cx, cy + 3, 'G5')
    stamp(img, X + cx - 3, Y + cy - 6, [".###.", "#...#", "#....", "#...."], C['G2'])
    T(26 - text_w('[ВЗЛОМ]') // 2, 55, '[ВЗЛОМ]', 'R1')
    R(4, 66, 48, 70, 'R3'); R(5, 67, 47, 69, 'R1')
    for x in range(10, 47, 6): R(x, 67, x, 69, 'R2')
    T(26 - text_w('100%') // 2, 76, '100%', 'G3')

    for y in range(12, 90, 2): Pp(55, y, 'G3')

    items = ['СКРЫТНОСТЬ', 'ПАКЕТЫ', 'ВЗЛОМ', 'АРХИВ']
    for i, it in enumerate(items):
        y = 16 + i * 17
        if i == 0:
            R(58, y - 4, 162, y + 9, 'G2')
            for (x_, y_) in [(58, y - 4), (162, y - 4), (58, y + 9), (162, y + 9)]: Pp(x_, y_, 'SBG')
            T(62, y, '>', 'SBG'); T(71, y, it, 'SBG')
        else:
            T(71, y, it, 'G2')
            if i == 1: T(139, y, '128', 'G3')
            if i == 2: T(151, y, '!', 'R1')
    for y in range(12, 90, 2): Pp(167, y, 'G4')
    R(166, 12, 168, 32, 'G2')
    T(139, 82, '1/4', 'G3')

    R(0, 92, AW - 1, 92, 'G3')
    def tab(x, s, w=None):
        w = w or text_w(s) + 6
        R(x, 94, x + w - 1, 103, 'G4'); R(x, 94, x + w - 1, 94, 'G3')
        T(x + 3, 96, s, 'G2')
    tab(0, 'ВЫХОД'); tab(38, 'МЕНЮ'); tab(AW - 20, 'ОК', 20)

def save(img, name, scale):
    im = Image.fromarray(img, 'RGBA')
    if scale != 1: im = im.resize((W * scale, H * scale), Image.NEAREST)
    im.save(os.path.join(HERE, name))

def silhouette_check(ref_path, on):
    k = 3
    ref = Image.open(ref_path).convert('RGB').crop((0, 23 - 2, 715, 318))
    ref = ref.resize((W * k, int(round(ref.height * W * k / ref.width))), Image.LANCZOS)
    ours = Image.fromarray(on, 'RGBA').resize((W * k, H * k), Image.NEAREST)
    bgc = (40, 42, 48)
    ours_bg = Image.new('RGB', ours.size, bgc); ours_bg.paste(ours, (0, 0), ours)
    # overlay: our outline (red) drawn over the photo
    a = on[..., 3] > 0
    edge = a & ~(sh(a, 1, 0) & sh(a, -1, 0) & sh(a, 0, 1) & sh(a, 0, -1))
    ov = ref.copy().resize((W * k, H * k), Image.LANCZOS)
    ovp = np.array(ov)
    big = np.kron(edge, np.ones((k, k), bool))
    ovp[big] = (255, 40, 60)
    ov = Image.fromarray(ovp)
    gap = 12
    sheet = Image.new('RGB', (W * k, ref.height + H * k * 2 + gap * 2), (24, 25, 29))
    sheet.paste(ref, (0, 0)); sheet.paste(ours_bg, (0, ref.height + gap)); sheet.paste(ov, (0, ref.height + gap * 2 + H * k))
    sheet.save(os.path.join(HERE, 'silhouette_check.png'))

if __name__ == '__main__':
    on = draw_device(True); off = draw_device(False)
    save(on, 'pager_on_1x.png', 1); save(on, 'pager_on.png', 4); save(off, 'pager_off.png', 4)
    if len(sys.argv) > 1: silhouette_check(sys.argv[1], on)
    print('ok')
