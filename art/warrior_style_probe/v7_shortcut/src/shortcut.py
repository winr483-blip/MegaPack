"""Warrior scroll shortcut v2 (48x40, same layer contract as Assets/Warrior/Scroll/Shortcut):
roll_closed / roll_open / tail_0..2 / seal_0..3 / glint_0..1. Painted pixel by pixel at 1x."""
import os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, '..', 'v5_remaining_ui', 'src'))


def hx(s):
    s = s.lstrip('#')
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


INK = hx('080605'); HALO = (34, 24, 14)
BG = [hx(c) for c in ('1b120b', '24180e', '2e1f12', '3a2817', '47321d', '553d24')]
PAP = [hx(c) for c in ('3a2817', '553d24', '7d5d2b', 'a88a58', 'c9b07c', 'e9d4a0')]   # aged parchment verso, dark->light
PAP_HI = PAP[5]
GOLD_DK, GOLD_LO, GOLD, GOLD_HI = hx('3a2a14'), hx('6e5226'), hx('b48a44'), hx('e6c77e')
CIN_DK, CIN_LO, CIN, CIN_HI = hx('3d100a'), hx('7a1d10'), hx('c2341f'), hx('f0663f')
WOOD = [hx(c) for c in ('1f140b', '2e1d10', '432a17', '5a3a20', '74502d', '946a3c')]
WHITE = hx('fff4d6')
W, H = 48, 40
CY = 18          # roll axis
R = 6            # roll radius (rows CY-R .. CY+R)
X0, X1 = 10, 37  # paper body (left cap at X0)


class L:
    def __init__(self):
        self.c = np.zeros((H, W, 3), np.uint8)
        self.m = np.zeros((H, W), bool)

    def px(self, x, y, col):
        if 0 <= x < W and 0 <= y < H:
            self.c[y, x] = col
            self.m[y, x] = True

    def outline(self, col, exclude=None):
        m = self.m
        d = m.copy()
        d[1:] |= m[:-1]; d[:-1] |= m[1:]; d[:, 1:] |= m[:, :-1]; d[:, :-1] |= m[:, 1:]
        ring = d & ~m
        if exclude is not None:
            ring &= ~exclude
        self.c[ring] = col
        self.m |= ring

    def rgba(self):
        a = np.dstack([self.c, (self.m * 255).astype(np.uint8)])
        return Image.fromarray(a, 'RGBA')


def bayer(x, y):
    return [[0, 2], [3, 1]][y % 2][x % 2] / 4 + 0.125


def cyl(dy, x):
    """smoked paper on a cylinder, lit from above-left; dy = row offset from the axis"""
    t = (dy + R) / (2 * R)           # 0 top .. 1 bottom
    ramp = [(0.12, PAP[5]), (0.36, PAP[4]), (0.62, PAP[3]), (0.80, PAP[2]), (0.93, PAP[1]), (1.01, PAP[0])]
    # soft ordered dither between neighbours
    for i, (lim, col) in enumerate(ramp):
        if t < lim:
            lo = ramp[i - 1][0] if i else 0
            return col
    return PAP[0]


def smoke(x, dy):
    """smoke-darkened paper towards both ends of the roll"""
    e = min(x - X0, X1 - x)
    return e <= 1 or (e == 2 and (x + dy) % 2 == 0 and dy > -3)


def darker(col):
    if col in PAP:
        return PAP[max(0, PAP.index(col) - 2)]
    return col


def gold_shade(dy, r):
    t = (dy + r) / (2 * r)
    return GOLD_HI if t < 0.25 else GOLD if t < 0.55 else GOLD_LO if t < 0.85 else GOLD_DK


def knob(Ly, xs, outward):
    """turned gold finial lying on its side; xs = first column next to the rod, outward = -1 (left) / +1 (right)"""
    prof = [3, 2, 3, 4, 4, 3, 1]       # half heights from the rod outwards: collar, neck, bulb, tip
    for k, hh in enumerate(prof):
        x = xs + outward * k
        for dy in range(-hh, hh + 1):
            col = gold_shade(dy, hh)
            if k == 1:                # the forged neck reads darker
                col = GOLD_LO if dy < 1 else GOLD_DK
            Ly.px(x, CY + dy, col)


def roll(open_=False):
    Ly = L()
    # rods (dark wood) through the roll, a gold ferrule, forged finials
    for x in list(range(6, X0)) + list(range(X1 + 1, 42)):
        for dy in range(-2, 3):
            Ly.px(x, CY + dy, [WOOD[5], WOOD[4], WOOD[3], WOOD[2], WOOD[1]][dy + 2])
    for x in (7, 40):
        for dy in range(-3, 4):
            Ly.px(x, CY + dy, gold_shade(dy, 3))
    knob(Ly, 5, -1)
    knob(Ly, 42, +1)
    # the paper body: rounded ends (the roll's rim seen in slight perspective)
    for x in range(X0, X1 + 1):
        cut = 1 if x in (X0, X1) else 0
        for dy in range(-R + cut, R + 1 - cut):
            col = cyl(dy, x)
            if smoke(x, dy):
                col = darker(col)
            Ly.px(x, CY + dy, col)
    # left end: the coiled sheet, concentric half-ellipses (the roll seen a touch from the left)
    ccx = X0 + 2.6
    for dy in range(-R + 1, R):
        for x in range(X0, X0 + 3):
            Ly.px(x, CY + dy, PAP[3] if dy < 0 else PAP[2])
    for rr in (5.4, 3.4, 1.6):
        for dy in range(-int(rr), int(rr) + 1):
            x = int(round(ccx - 0.42 * rr * np.sqrt(max(0.0, 1 - (dy / (rr + 0.4)) ** 2)) - 0.4))
            Ly.px(x, CY + dy, PAP[0] if rr > 2 else WOOD[1])
    Ly.px(X0 + 2, CY, WOOD[2]); Ly.px(X0 + 2, CY - 1, WOOD[4])
    # right end: smoked, a touch of char on the rim
    for dy in range(-R + 1, R):
        Ly.px(X1, CY + dy, PAP[1] if dy > -3 else PAP[2])
    # the outer sheet's lip: its edge lies along the roll and casts a 1 px shadow
    seam = CY + 2
    for x in range(X0 + 3, X1):
        if open_:
            continue
        Ly.px(x, seam, PAP[1])
        Ly.px(x, seam - 1, PAP[5] if (x * 7) % 11 else PAP[4])
        if x in (X0 + 3, X1 - 1):
            Ly.px(x, seam + 1, PAP[1])
    # cinnabar cord: one turn either side of the seal, winding a touch diagonally
    for cx in (17, 30):
        for dy in range(-R, R + 1):
            x = cx + (1 if dy > 1 else 0) - (1 if dy < -2 else 0)
            col = CIN_HI if dy < -2 else CIN if dy < 2 else CIN_LO if dy < 5 else CIN_DK
            Ly.px(x, CY + dy, col)
            Ly.px(x + 1, CY + dy, CIN if dy < -2 else CIN_LO if dy < 3 else CIN_DK)
    if open_:
        # the free end of the sheet slides down: ink script on light parchment, gold rule, torn scorched edge
        rng = np.random.default_rng(4)
        bottom = [30 + int(rng.integers(0, 2)) for _ in range(W)]
        for x in range(X0 + 3, X1 - 1):
            for y in range(CY + 2, bottom[x] + 1):
                d = bottom[x] - y
                col = PAP[4] if y < CY + 5 else PAP[3]
                if y == CY + R + 1:
                    col = PAP[2]                      # shadow under the roll
                if d == 0:
                    col = PAP[0]                      # charred edge
                elif d == 1:
                    col = PAP[1] if bayer(x, y) > 0.5 else PAP[2]
                Ly.px(x, y, col)
            Ly.px(x, CY + 2, PAP[1])                  # where the sheet leaves the roll
            yb = CY + R + 2
            Ly.px(x, yb, GOLD if x % 4 else GOLD_LO)
            if 14 <= x <= 33 and (x * 5) % 7 > 1:    # a line of ink script under the rule
                Ly.px(x, yb + 2, PAP[0] if x % 6 else PAP[1])
    Ly.outline(INK)
    Ly.outline(HALO)
    return Ly


def seal(state):
    """flat wax seal over the cord: cinnabar disc with a squashed rim and the school's gold cut"""
    Ly = L()
    cx, cy = 24, 17
    rim = {(-4, -1), (-4, 0), (-4, 1), (4, -1), (4, 0), (4, 1), (-1, -4), (0, -4), (1, -4), (-1, 4), (0, 4), (1, 4),
           (-3, -3), (3, -3), (-3, 3), (3, 3), (-3, -2), (-2, -3), (3, -2), (2, -3), (-3, 2), (-2, 3), (3, 2), (2, 3)}
    drips = {(4, 2), (-2, 4), (5, 0)}
    if state >= 2:   # the pulse: a warm ring around the wax
        for y in range(H):
            for x in range(W):
                d = np.hypot(x - cx, y - cy)
                if 5.0 < d <= 6.0:
                    Ly.px(x, y, CIN_HI if state == 3 else CIN_LO)
    for dy in range(-4, 5):
        for dx in range(-4, 6):
            if (dx, dy) in rim or (dx, dy) in drips:
                lit = dx + dy < 0
                Ly.px(cx + dx, cy + dy, (CIN_HI if state >= 1 else CIN) if lit else CIN_LO if (dx, dy) not in drips else CIN_DK)
            elif dx * dx + dy * dy <= 10:
                Ly.px(cx + dx, cy + dy, CIN if state < 2 else CIN_HI if dx + dy < -2 else CIN)
    # inner pressed ring
    for dx, dy in ((-2, -1), (-1, -2), (2, 1), (1, 2)):
        Ly.px(cx + dx, cy + dy, CIN_LO)
    # the brand: a bold diagonal cut with a sharp head
    for x, y in ((22, 19), (23, 18), (24, 17), (25, 16)):
        Ly.px(x, y, GOLD_HI if state == 3 else GOLD)
        Ly.px(x, y - 1, CIN_HI if state else CIN)
    Ly.px(26, 15, GOLD_HI)
    if state == 3:   # the flash
        Ly.px(24, 17, WHITE); Ly.px(23, 18, GOLD_HI)
        for x, y in ((18, 11), (30, 12), (17, 22), (31, 21), (24, 9)):
            Ly.px(x, y, GOLD_HI)
    Ly.outline(INK)
    return Ly


def tail(k):
    """the cord's two ends hanging under the seal, each with a gold bead and a short tassel"""
    Ly = L()
    sway = [0, 1, 2][k]
    for strand, (x0, lean, n) in enumerate(((23, -0.25, 7), (26, 0.3, 5))):
        for i in range(n):
            y = 22 + i
            x = x0 + round(lean * i + sway * (i / n) ** 2 * (1.0 if strand == 0 else 0.6))
            Ly.px(x, y, CIN if i % 3 else CIN_HI)
        xe = x0 + round(lean * n + sway * (1.0 if strand == 0 else 0.6))
        ye = 22 + n
        Ly.px(xe, ye, GOLD_HI)
        for t, (dx, c) in enumerate(((-1, CIN), (0, CIN_LO), (1, CIN))):
            Ly.px(xe + dx, ye + 1, c)
        Ly.px(xe - 1 + (sway > 1), ye + 2, CIN_LO)
        Ly.px(xe + 1, ye + 2, CIN_DK)
    Ly.outline(INK, exclude=roll(False).m)
    return Ly


def glint(k):
    Ly = L()
    x = 2 if k == 0 else 45
    Ly.px(x, CY - 2, WHITE)
    Ly.px(x, CY - 3, GOLD_HI); Ly.px(x - 1, CY - 2, GOLD_HI); Ly.px(x + 1, CY - 2, GOLD_HI)
    return Ly


def layers():
    out = {'roll_closed': roll(False), 'roll_open': roll(True)}
    for k in range(3):
        out['tail_%d' % k] = tail(k)
    for k in range(4):
        out['seal_%d' % k] = seal(k)
    for k in range(2):
        out['glint_%d' % k] = glint(k)
    return {n: l.rgba() for n, l in out.items()}


def compose(LY, roll_name, tail_k, seal_k, glint_k=None):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for n in (roll_name, 'tail_%d' % tail_k, 'seal_%d' % seal_k) + (('glint_%d' % glint_k,) if glint_k is not None else ()):
        im.alpha_composite(LY[n])
    return im


if __name__ == '__main__':
    LY = layers()
    exp = os.path.join(ROOT, 'export_1x', 'Shortcut')
    os.makedirs(exp, exist_ok=True)
    for n, im in LY.items():
        im.save(os.path.join(exp, n + '.png'))
    print('ok', len(LY))
