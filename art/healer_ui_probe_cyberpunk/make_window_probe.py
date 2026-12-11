"""Healer UI probe: one empty window in three wall materials, lit by three lights.

Materials:  A matte tile, B painted stamped steel, C composite clinic panels.
Layout:     metro-brick header, steel bumper rail, square-tile body, metro footer.
Lights:     fluorescent tube on top, magenta neon under the bottom edge, caged red alarm lamp.
Lighting is per tile (one light value per tile), like Terraria's own lighting.

Usage: python make_window_probe.py <out_dir>
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw


def hx(h):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(round(v))


STEEL = dict(o=hx('1c2024'), d=hx('48505a'), m=hx('76808a'), l=hx('a3adb6'), h=hx('d3dae0'))
RED = dict(o=hx('3a0d0b'), d=hx('7a1f1a'), m=hx('a8302a'), l=hx('cc4a3c'), h=hx('ec7a64'))

W, H = 176, 128          # window, art pixels
OX, OY = 24, 16          # window origin inside the canvas
CW, CH = W + 48, OY + H + 30

MATERIALS = {
    'A': dict(  # matte hospital tile, yellowed metro bricks
        name='matte tile', seed=11, sqP=9, round=1,
        sq=[hx('c3d3c2'), hx('bccdbb'), hx('c8d6c6')], hi=hx('eef5ea'), hit=.35, sh=hx('6e7f6c'), sht=.38,
        me=[hx('d3cdb8'), hx('cdc7b1'), hx('d8d2be')], mesh=hx('857e66'),
        grout=hx('76705c'), grout_low=hx('4f4a3b'),
        sub=hx('8b8a83'), sub_d=hx('5f5e58'), stain=hx('9d9572'), stain2=hx('857c5c'),
        chip=.13, crack=.05, kind='ceramic', outline=hx('2a2f2a')),
    'B': dict(  # painted stamped steel, enamel chips show bare steel and rust
        name='painted steel', seed=23, sqP=9, round=1,
        sq=[hx('8fae9f'), hx('89a899'), hx('94b3a4')], hi=hx('d8eee2'), hit=.45, sh=hx('3d5249'), sht=.42,
        me=[hx('c4bc9c'), hx('bfb796'), hx('c9c1a2')], mesh=hx('6b6448'),
        grout=hx('3e4f47'), grout_low=hx('2a3029'),
        sub=hx('aeb4b8'), sub_d=hx('7d8488'), rust=hx('8c5530'), rust2=hx('6c4024'),
        stain=hx('7f8c6c'), stain2=hx('6a6f52'),
        chip=.16, crack=0, kind='steel', outline=hx('1f2924')),
    'C': dict(  # composite clinic panels, cracks show wiring
        name='composite panels', seed=37, sqP=17, round=2,
        sq=[hx('cfd4d8'), hx('c9ced3'), hx('d4d9dd')], hi=hx('ffffff'), hit=.40, sh=hx('6c747c'), sht=.40,
        me=[hx('bcc3c9'), hx('b6bdc4'), hx('c1c8ce')], mesh=hx('5c646c'),
        grout=hx('3e444b'), grout_low=hx('2a2e33'),
        sub=hx('15181c'), sub_d=hx('0c0e10'), stain=hx('a9a99a'), stain2=hx('8f8e7f'),
        chip=.06, crack=.07, kind='panel', outline=hx('1d2126')),
}

# emissive palettes: group -> list of "on" colours by shade index
EMIT = {
    'tube': [hx('f4fff8'), hx('bfeed6')],
    'neon': [hx('ffd6f5'), hx('ff4fd0'), hx('b02c8c')],
    'alarm': [hx('ffe0d0'), hx('ff8a6a'), hx('ff4a32'), hx('c8281c')],
    'led_g': [hx('d8ffe0'), hx('6dff8a')],
    'led_a': [hx('fff0c8'), hx('ffb13b')],
    'led_c': [hx('d0ffff'), hx('4ff2ff'), hx('2a9aa8')],
}


class Canvas:
    def __init__(self):
        self.alb = [[(0, 0, 0)] * CH for _ in range(CW)]
        self.smp = [[None] * CH for _ in range(CW)]
        self.em = [[None] * CH for _ in range(CW)]
        self.halo = []      # (x, y, group, alpha)

    # window-relative helpers -------------------------------------------------
    def put(self, x, y, c, smp='auto', em=None):
        X, Y = OX + x, OY + y
        if not (0 <= X < CW and 0 <= Y < CH):
            return
        self.alb[X][Y] = c
        if smp == 'auto':
            self.smp[X][Y] = (X // 4 * 4 + 2, Y // 4 * 4 + 2)
        else:
            self.smp[X][Y] = None if smp is None else (OX + smp[0], OY + smp[1])
        self.em[X][Y] = em

    def get(self, x, y):
        X, Y = OX + x, OY + y
        if 0 <= X < CW and 0 <= Y < CH:
            return self.alb[X][Y]
        return None

    def blend(self, x, y, c, a):
        old = self.get(x, y)
        if old is not None:
            X, Y = OX + x, OY + y
            self.alb[X][Y] = mix(old, c, a)

    def add_halo(self, x, y, group, a, src=None):
        self.halo.append((OX + x, OY + y, group, a, None if src is None else (OX + src[0], OY + src[1])))


# ---------------------------------------------------------------------------- lighting
def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / float(dx * dx + dy * dy or 1)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def light(X, Y, st):
    x, y = X - OX, Y - OY
    r, g, b = .30 * .82, .30 * .88, .30 * 1.0
    d = seg_dist(x, y, 50, -1, 126, -1)
    k = st['fl'] * 1.0 * max(0, 1 - d / 160.0) ** 1.5
    if y < -3:
        k *= .3
    r += k * .93; g += k * 1.0; b += k * .95
    d = seg_dist(x, y, 10, 130, 166, 130)
    k = st['neon'] * .50 * max(0, 1 - d / 42.0) ** 1.6
    r += k * 1.0; g += k * .30; b += k * .82
    d = math.hypot(x - 10, y + 2)
    k = st['alarm'] * .85 * max(0, 1 - d / 58.0) ** 1.6
    r += k; g += k * .20; b += k * .14

    def q(v):
        return min(1.3, round(v * 20) / 20.0)
    return q(r), q(g), q(b)


# ---------------------------------------------------------------------------- background
def background(cv, rnd):
    tones = [hx('34332f'), hx('302f2b'), hx('37362f'), hx('2d2c29')]
    mortar = hx('1d1c19')
    PW, PH = 17, 9
    for row in range(-1, CH // PH + 2):
        off = (row % 2) * 8
        for col in range(-1, CW // PW + 2):
            bx, by = col * PW - off - OX, row * PH - OY
            t = rnd.choice(tones)
            cx, cy = bx + 8, by + 4
            for ly in range(PH):
                for lx in range(PW):
                    x, y = bx + lx, by + ly
                    if lx == PW - 1 or ly == PH - 1:
                        c = mortar
                    elif ly == 0 or lx == 0:
                        c = mix(t, hx('ffffff'), .05)
                    elif ly == PH - 2 or lx == PW - 2:
                        c = mix(t, hx('000000'), .22)
                    else:
                        c = t
                    cv.put(x, y, c, smp=(cx, cy))
            # a couple of pits per block, hand-placed look (not noise)
            for _ in range(rnd.randint(0, 2)):
                cv.put(bx + rnd.randint(2, PW - 4), by + rnd.randint(2, PH - 4), mix(t, hx('000000'), .3), smp=(cx, cy))
    # drop shadow of the window
    for x in range(4, W + 5):
        for y in range(4, H + 4):
            c = cv.get(x, y)
            if c is not None:
                X, Y = OX + x, OY + y
                cv.alb[X][Y] = mix(c, hx('000000'), .55)


# ---------------------------------------------------------------------------- tiles
CHIPS = [
    [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (0, 2)],
    [(0, 0), (1, 0), (2, 0), (3, 0), (0, 1), (1, 1), (2, 1), (0, 2)],
    [(0, 0), (1, 0), (0, 1)],
    [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (1, 1), (2, 1), (3, 1)],
]


def draw_tile(cv, m, tx, ty, w, h, clip, rnd, tones, shade_to, streaks, wall_h):
    x0, y0, x1, y1 = clip
    t = rnd.choice(tones)
    cx, cy = tx + w // 2, ty + h // 2
    smp = (cx, cy)
    yrel = (ty - y0) / float(max(1, wall_h))
    hi = mix(t, m['hi'], m['hit'])
    sh = mix(t, shade_to, m['sht'])
    rr = m['round']

    px = {}
    for ly in range(h):
        for lx in range(w):
            c = t
            if ly == 0 or lx == 0:
                c = hi
            if ly == h - 1 or lx == w - 1:
                c = sh
            if lx == 0 and ly == h - 1 or lx == w - 1 and ly == 0:
                c = mix(hi, sh, .5)
            # rounded corners
            cdx = min(lx, w - 1 - lx)
            cdy = min(ly, h - 1 - ly)
            if cdx + cdy < rr:
                c = None
            px[(lx, ly)] = c

    # enamel sheen dot on steel / panels
    if m['kind'] in ('steel', 'panel') and w > 4:
        px[(1, 1)] = mix(hi, hx('ffffff'), .3)

    # grime along the lower edge, more of it lower on the wall
    if rnd.random() < .15 + .45 * yrel:
        n = rnd.randint(1, max(1, w // 3))
        sx = rnd.randint(0, w - n)
        for i in range(n):
            px[(sx + i, h - 1)] = m['stain2'] if px.get((sx + i, h - 1)) is not None else None
            if rnd.random() < .4 and h > 3:
                px[(sx + i, h - 2)] = mix(t, m['stain'], .7)

    # chips
    if rnd.random() < m['chip']:
        shape = rnd.choice(CHIPS)
        fx, fy = rnd.random() < .5, rnd.random() < .5
        cells = set()
        for (a, b) in shape:
            a2 = (w - 1 - a) if fx else a
            b2 = (h - 1 - b) if fy else b
            if 0 <= a2 < w and 0 <= b2 < h:
                cells.add((a2, b2))
        for (a, b) in cells:
            inner = any((a + da, b + db) not in cells and 0 <= a + da < w and 0 <= b + db < h
                        for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            px[(a, b)] = m['sub_d'] if inner else m['sub']
        for (a, b) in cells:
            for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                k = (a + da, b + db)
                if k in px and k not in cells and px[k] is not None:
                    px[k] = m['rust'] if m['kind'] == 'steel' else mix(px[k], sh, .6)
        if m['kind'] == 'steel' and rnd.random() < .7:
            low = max(cells, key=lambda p: p[1])
            streaks.append((tx + low[0], ty + low[1] + 1, rnd.randint(4, 10)))

    # hairline crack (ceramic)
    if m['kind'] == 'ceramic' and rnd.random() < m['crack']:
        sx, sy = rnd.randint(1, w - 2), 0
        for i in range(rnd.randint(3, 6)):
            if 0 <= sx < w and 0 <= sy < h:
                px[(sx, sy)] = mix(t, sh, .8)
            sy += 1
            sx += rnd.choice((-1, 0, 1))

    # broken panel showing wiring (composite)
    if m['kind'] == 'panel' and rnd.random() < m['crack'] and w >= 10 and h >= 8:
        hw, hh = rnd.randint(4, 6), rnd.randint(3, 4)
        hx0 = rnd.randint(2, w - hw - 2)
        hy0 = rnd.randint(2, h - hh - 2)
        hole = set()
        for b in range(hh):
            for a in range(hw):
                if (a in (0, hw - 1)) and (b in (0, hh - 1)):
                    continue
                hole.add((hx0 + a, hy0 + b))
        for (a, b) in list(hole):
            if rnd.random() < .3:
                for da, db in ((1, 0), (0, -1), (-1, 0), (0, 1)):
                    k = (a + da, b + db)
                    if 1 <= k[0] < w - 1 and 1 <= k[1] < h - 1:
                        hole.add(k)
                        break
        for (a, b) in hole:
            px[(a, b)] = m['sub']
        # top inner edge in shadow, a lit lip on the bottom
        for (a, b) in hole:
            if (a, b - 1) not in hole:
                px[(a, b)] = m['sub_d']
            if (a, b + 1) not in hole and (a, b + 1) in px and px[(a, b + 1)] is not None:
                px[(a, b + 1)] = mix(t, hx('ffffff'), .25)
            for da, db in ((1, 0), (-1, 0), (0, -1)):
                k = (a + da, b + db)
                if k not in hole and k in px and px[k] is not None:
                    px[k] = mix(t, sh, .75)
        wy = hy0 + hh // 2
        wire_cols = [hx('b83a3a'), hx('3a6cb8'), hx('c8a83a')]
        rnd.shuffle(wire_cols)
        for a in range(hx0, hx0 + hw):
            if (a, wy) in hole:
                px[(a, wy)] = wire_cols[0]
            if (a, wy - 1) in hole and a % 2 == 0:
                px[(a, wy - 1)] = wire_cols[1]
        led = sorted(hole)[len(hole) // 2]
        px[led] = ('em', 'led_c', 1)
        # crack lines out of the hole
        for _ in range(rnd.randint(1, 2)):
            a, b = rnd.choice(sorted(hole))
            for i in range(rnd.randint(2, 4)):
                a += rnd.choice((-1, 1)); b += rnd.choice((-1, 0, 1))
                if (a, b) in px and (a, b) not in hole and px[(a, b)] is not None:
                    px[(a, b)] = mix(t, sh, .85)

    gcol = mix(m['grout'], m['grout_low'], min(1, int(yrel * 3) / 2.0))
    for (lx, ly), c in px.items():
        x, y = tx + lx, ty + ly
        if not (x0 <= x <= x1 and y0 <= y <= y1):
            continue
        if c is None:
            cv.put(x, y, gcol, smp=smp)
        elif isinstance(c[0], str):
            cv.put(x, y, EMIT[c[1]][c[2]], smp=None, em=(c[1], c[2]))
            for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                cv.add_halo(x + da, y + db, c[1], .35, src=(x, y))
        else:
            cv.put(x, y, c, smp=smp)
    # grout to the right and below the tile
    for ly in range(h + 1):
        x, y = tx + w, ty + ly
        if x0 <= x <= x1 and y0 <= y <= y1:
            cv.put(x, y, gcol, smp=smp)
    for lx in range(w + 1):
        x, y = tx + lx, ty + h
        if x0 <= x <= x1 and y0 <= y <= y1:
            cv.put(x, y, gcol, smp=smp)


def region_square(cv, m, clip, rnd, streaks, wall_h):
    x0, y0, x1, y1 = clip
    P = m['sqP']
    n = (x1 - x0 + 1 + P - 1) // P + 1
    start = x0 - (n * P - (x1 - x0 + 1)) // 2
    for ty in range(y0, y1 + 1, P):
        for tx in range(start, x1 + 1, P):
            draw_tile(cv, m, tx, ty, P - 1, P - 1, clip, rnd, m['sq'], m['sh'], streaks, wall_h)


def region_metro(cv, m, clip, rnd, streaks, wall_h):
    x0, y0, x1, y1 = clip
    PW, PH = (17, 9) if m['kind'] == 'panel' else (15, 7)
    row = 0
    for ty in range(y0, y1 + 1, PH):
        off = (row % 2) * (PW // 2)
        for tx in range(x0 - PW + off, x1 + 1, PW):
            draw_tile(cv, m, tx, ty, PW - 1, PH - 1, clip, rnd, m['me'], m['mesh'], streaks, wall_h)
        row += 1


def apply_streaks(cv, m, streaks):
    for (x, y, n) in streaks:
        for i in range(n):
            a = .75 if i < 2 else .5 if i < n * .6 else .28
            col = m.get('rust', m['stain2']) if i < 2 else m.get('rust2', m['stain'])
            cv.blend(x, y + i, col, a)
            if i == 1 and n > 6:
                cv.blend(x + 1, y + i, col, .3)


# ---------------------------------------------------------------------------- hardware
def steel_box(cv, x0, y0, x1, y1, pal=STEEL, raised=True, smp='auto'):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if x in (x0, x1) or y in (y0, y1):
                c = pal['o']
            elif x == x0 + 1 or y == y0 + 1:
                c = pal['l'] if raised else pal['d']
            elif x == x1 - 1 or y == y1 - 1:
                c = pal['d'] if raised else pal['l']
            else:
                c = pal['m']
            cv.put(x, y, c, smp=smp)
    if raised and x1 - x0 > 3 and y1 - y0 > 3:
        cv.put(x0 + 1, y0 + 1, pal['h'], smp=smp)


def bumper_rail(cv, y0, rnd, streaks):
    rows = [STEEL['o'], STEEL['h'], STEEL['l'], STEEL['m'], STEEL['d'], STEEL['o']]
    for i, c in enumerate(rows):
        for x in range(-1, W + 1):
            cc = c
            if i == 1 and x % 23 in (5, 6, 7, 8, 9, 10):   # long soft specular runs
                cc = mix(c, hx('ffffff'), .35)
            cv.put(x, y0 + i, cc)
    for bx in (14, 86, 158):
        steel_box(cv, bx, y0 - 1, bx + 4, y0 + 6, raised=True)
        cv.put(bx + 2, y0 + 2, STEEL['o'])
        cv.put(bx + 2, y0 + 3, STEEL['h'])
    streaks.append((16, y0 + 7, 7))
    streaks.append((160, y0 + 7, 9))


def slot(cv, x, y, s, state='idle'):
    for yy in range(y, y + s):
        for xx in range(x, x + s):
            e = min(xx - x, yy - y, x + s - 1 - xx, y + s - 1 - yy)
            top_left = (xx - x) <= (yy - y) if False else None
            if e == 0:
                c = STEEL['o']
            elif e == 1:
                c = STEEL['l'] if (yy - y == 1 or xx - x == 1) else STEEL['d']
            elif e == 2:
                c = STEEL['m'] if (yy - y == 2 or xx - x == 2) else STEEL['o']
            else:
                ix, iy = xx - x - 3, yy - y - 3
                n = s - 6
                if iy < 2 or ix < 2:
                    c = hx('16191c')
                elif iy == n - 1 or ix == n - 1:
                    c = hx('30353a')
                else:
                    c = hx('22262a')
            cv.put(xx, yy, c)
    cv.put(x + 1, y + 1, STEEL['h'])
    if state == 'sel':
        for xx in range(x + 4, x + s - 4):
            cv.put(xx, y + s - 4, EMIT['led_c'][2], smp=None, em=('led_c', 2))
            cv.add_halo(xx, y + s - 5, 'led_c', .35)
            cv.add_halo(xx, y + s - 6, 'led_c', .15)
        cv.put(x + s - 5, y + 4, EMIT['led_c'][1], smp=None, em=('led_c', 1))


def switch_plate(cv, x, y, state):
    w, h = 32, 15
    steel_box(cv, x, y, x + w - 1, y + h - 1)
    for sx, sy in ((x + 3, y + 3), (x + w - 4, y + 3), (x + 3, y + h - 4), (x + w - 4, y + h - 4)):
        cv.put(sx, sy, STEEL['o'])
        cv.put(sx - 1, sy - 1, STEEL['l'])
    rx0, ry0, rw, rh = x + 9, y + 3, 13, 9
    P = [hx('5e594e'), hx('8f897a'), hx('bdb7a6'), hx('e6e0cf')]
    for yy in range(ry0, ry0 + rh):
        for xx in range(rx0, rx0 + rw):
            if xx in (rx0, rx0 + rw - 1) or yy in (ry0, ry0 + rh - 1):
                c = STEEL['o']
            else:
                upper = yy < ry0 + rh // 2
                lit = upper if state != 'pressed' else not upper
                if lit:
                    c = P[3] if (yy == ry0 + 1 or (not upper and yy == ry0 + rh // 2)) else P[2]
                else:
                    c = P[0] if (yy == ry0 + rh - 2 or (upper and yy == ry0 + rh // 2 - 1)) else P[1]
                if xx == rx0 + rw - 2:
                    c = mix(c, P[0], .5)
            cv.put(xx, yy, c)
    lx, ly = x + 25, y + 6
    for yy in range(ly - 1, ly + 3):
        for xx in range(lx - 1, lx + 3):
            cv.put(xx, yy, STEEL['o'])
    grp = {'idle': None, 'hover': 'led_g', 'pressed': 'led_a'}[state]
    for i, (xx, yy) in enumerate(((lx, ly), (lx + 1, ly), (lx, ly + 1), (lx + 1, ly + 1))):
        if grp:
            idx = 0 if i == 0 else 1
            cv.put(xx, yy, EMIT[grp][idx], smp=None, em=(grp, idx))
        else:
            cv.put(xx, yy, hx('4a3434') if i == 0 else hx('2e2222'))
    if grp:
        for xx, yy in ((lx - 2, ly), (lx + 3, ly + 1), (lx, ly - 2), (lx + 1, ly + 3)):
            cv.add_halo(xx, yy, grp, .3)


def glass_inset(cv, x0, y0, x1, y1):
    steel_box(cv, x0, y0, x1, y1, raised=False)
    steel_box(cv, x0 + 1, y0 + 1, x1 - 1, y1 - 1, raised=False)
    for y in range(y0 + 2, y1 - 1):
        for x in range(x0 + 2, x1 - 1):
            ix, iy = x - x0, y - y0
            c = hx('11161a')
            if iy <= 3:
                c = hx('0a0d10')
            d = (ix + iy) % 41
            if d in (0, 1, 2):
                c = hx('1c2529')
            if d == 6:
                c = hx('182024')
            if (ix + iy) % 41 == 1 and ix < 40:
                c = hx('27333a')
            cv.put(x, y, c)


def pipe(cv, x, y0, y1, slider_y):
    cols = [STEEL['o'], STEEL['d'], STEEL['l'], STEEL['h'], STEEL['m'], STEEL['d'], STEEL['o']]
    for y in range(y0, y1 + 1):
        for i, c in enumerate(cols):
            cv.put(x + i, y, c)
    for jy in (y0 + 28, y0 + 58):
        for yy in (jy, jy + 1, jy + 2):
            for xx in range(x - 1, x + 8):
                c = STEEL['o'] if xx in (x - 1, x + 7) or yy in (jy, jy + 2) else STEEL['l']
                cv.put(xx, yy, c)
    for cy in (y0, y1 - 3):
        steel_box(cv, x - 2, cy, x + 8, cy + 3)
        cv.put(x + 3, cy + 1, STEEL['h'])
    # slider: red valve clamp
    sx0, sx1, sy0, sy1 = x - 3, x + 9, slider_y, slider_y + 11
    steel_box(cv, sx0, sy0, sx1, sy1, pal=RED)
    for yy in range(sy0 + 2, sy1 - 1, 3):
        for xx in range(sx0 + 3, sx1 - 2):
            cv.put(xx, yy, RED['d'])
    cv.put(x + 3, sy0 + 5, STEEL['o']); cv.put(x + 3, sy0 + 6, STEEL['h'])
    for (xx, yy) in ((sx0 + 1, sy0 + 2), (sx0 + 1, sy0 + 3), (sx1 - 1, sy1 - 2), (sx0 + 4, sy1 - 1)):
        cv.put(xx, yy, STEEL['m'])     # worn paint
    for xx in range(sx0 - 3, sx0):
        cv.put(xx, sy0 + 5, STEEL['o']); cv.put(xx, sy0 + 6, STEEL['l'])
    cv.put(sx0 - 4, sy0 + 5, STEEL['o']); cv.put(sx0 - 4, sy0 + 6, STEEL['o'])


def estop(cv, cx, cy):
    ring_l, ring_d = hx('d9a62c'), hx('8f6616')
    for y in range(cy - 7, cy + 8):
        for x in range(cx - 7, cx + 8):
            d = math.hypot(x - cx, y - cy)
            if d <= 4.4:
                s = (x - cx) + (y - cy)
                if d > 3.6:
                    c = RED['o']
                elif s <= -3:
                    c = RED['h']
                elif s <= -1:
                    c = RED['l']
                elif s <= 2:
                    c = RED['m']
                else:
                    c = RED['d']
                cv.put(x, y, c)
            elif d <= 6.2:
                cv.put(x, y, ring_l if (x - cx) + (y - cy) < 1 else ring_d)
            elif d <= 6.9:
                cv.put(x, y, hx('2a1e08'))


def alarm_lamp(cv, cx):
    steel_box(cv, cx - 6, 0, cx + 6, 3)
    base = -1
    for y in range(-6, 0):
        for x in range(cx - 5, cx + 6):
            d = math.hypot((x - cx) * 1.0, (y - base) * 1.15)
            if d <= 5.4:
                if d > 4.5:
                    idx = 3
                elif (x - cx) < -1 and y < -3:
                    idx = 0
                elif (x - cx) < 1:
                    idx = 1
                else:
                    idx = 2
                off = [hx('b05a48'), hx('8a2c22'), hx('6e211b'), hx('4a1410')][idx]
                cv.put(x, y, off, em=('alarm', idx))
    for x in (cx - 3, cx, cx + 3):
        for y in range(-6, 0):
            if math.hypot(x - cx, (y - base) * 1.15) <= 6.0:
                cv.put(x, y, STEEL['d'])
    for x in range(cx - 5, cx + 6):
        cv.put(x, -3, STEEL['d'])
    cv.put(cx, -7, STEEL['o'])
    for x in range(cx - 8, cx + 9):
        for y in range(-9, 4):
            if 5.5 < math.hypot(x - cx, (y - base) * 1.15) < 8.5:
                cv.add_halo(x, y, 'alarm', .22)


def fixture(cv):
    x0, x1 = 46, 130
    for x in range(x0, x1 + 1):
        for y, c in zip(range(-7, -2), (STEEL['o'], STEEL['l'], STEEL['m'], STEEL['d'], STEEL['o'])):
            cv.put(x, y, c)
    for x in range(x0 + 8, x1 - 6, 19):
        cv.put(x, -5, STEEL['h']); cv.put(x, -4, STEEL['o'])
    for ex in (x0, x1 - 3):
        steel_box(cv, ex, -7, ex + 3, 1)
    for x in range(x0 + 4, x1 - 3):
        cv.put(x, -2, hx('5e6e66'), em=('tube', 0))
        cv.put(x, -1, hx('4a5852'), em=('tube', 1))
        cv.add_halo(x, 0, 'tube', .30)
    for x in range(x0 + 4, x1 - 3, 11):     # grime spots on the tube
        cv.put(x + 3, -1, hx('3a3f3a'))


def neon(cv):
    x0, x1 = 10, 166
    for cx in (22, 88, 154):
        steel_box(cv, cx - 1, H - 2, cx + 1, H + 2)
    for x in range(x0, x1 + 1):
        end = x in (x0, x1)
        cv.put(x, H + 1, hx('6a2058'), em=('neon', 2 if end else 1))
        cv.put(x, H + 2, hx('8a3a78'), em=('neon', 2 if end else 0))
        cv.put(x, H + 3, hx('6a2058'), em=('neon', 2 if end else 1))
        for y, a in ((H, .45), (H + 4, .45), (H + 5, .2), (H - 1, .2)):
            cv.add_halo(x, y, 'neon', a)
    for ex in (x0 - 2, x1 + 1):
        for y in (H + 1, H + 2, H + 3):
            cv.put(ex, y, STEEL['l'] if y == H + 1 else STEEL['d'])
            cv.put(ex + 1, y, STEEL['m'])


def corner_trims(cv, m):
    for (cx, cy, sx, sy) in ((0, 0, 1, 1), (W - 1, 0, -1, 1), (0, H - 1, 1, -1), (W - 1, H - 1, -1, -1)):
        for i in range(6):
            for j in range(2):
                for (x, y) in ((cx + sx * i, cy + sy * j), (cx + sx * j, cy + sy * i)):
                    c = STEEL['l'] if (j == 0) else STEEL['d']
                    if i == 0 and j == 0:
                        c = STEEL['h']
                    cv.put(x, y, c)
        cv.put(cx + sx * 6, cy, STEEL['o'])
        cv.put(cx, cy + sy * 6, STEEL['o'])


# ---------------------------------------------------------------------------- build
def build(key):
    m = MATERIALS[key]
    rnd = random.Random(m['seed'])
    cv = Canvas()
    background(cv, random.Random(5))
    streaks = []
    wall_h = H
    region_metro(cv, m, (1, 1, W - 2, 14), rnd, streaks, wall_h)
    region_square(cv, m, (1, 21, W - 2, 110), rnd, streaks, wall_h)
    region_metro(cv, m, (1, 113, W - 2, H - 2), rnd, streaks, wall_h)
    # trim between body and footer
    for x in range(1, W - 1):
        cv.put(x, 111, STEEL['l'])
        cv.put(x, 112, STEEL['d'])
    bumper_rail(cv, 15, rnd, streaks)
    apply_streaks(cv, m, streaks)
    # outline
    for x in range(W):
        cv.put(x, 0, m['outline']); cv.put(x, H - 1, m['outline'])
    for y in range(H):
        cv.put(0, y, m['outline']); cv.put(W - 1, y, m['outline'])
    corner_trims(cv, m)
    # content kit
    slot(cv, 12, 26, 20)
    slot(cv, 36, 26, 20)
    slot(cv, 60, 26, 20, 'sel')
    switch_plate(cv, 12, 52, 'idle')
    switch_plate(cv, 50, 52, 'hover')
    switch_plate(cv, 88, 52, 'pressed')
    glass_inset(cv, 12, 74, 147, 106)
    pipe(cv, 157, 23, 108, 44)
    estop(cv, W - 11, 8)
    alarm_lamp(cv, 11)
    fixture(cv)
    neon(cv)
    return cv


def render(cv, st):
    img = Image.new('RGB', (CW, CH))
    pix = img.load()
    intensity = {'tube': st['fl'], 'neon': st['neon'], 'alarm': st['alarm'],
                 'led_g': 1, 'led_a': 1, 'led_c': 1}
    cache = {}
    for X in range(CW):
        for Y in range(CH):
            c = cv.alb[X][Y]
            s = cv.smp[X][Y]
            if s is not None:
                if s not in cache:
                    cache[s] = light(s[0], s[1], st)
                lr, lg, lb = cache[s]
                c = (c[0] * lr, c[1] * lg, c[2] * lb)
            e = cv.em[X][Y]
            if e is not None:
                k = intensity[e[0]]
                c = mix(c, EMIT[e[0]][e[1]], k)
            pix[X, Y] = tuple(clamp(v) for v in c)
    for (X, Y, grp, a, src) in cv.halo:
        if src is not None and (cv.em[src[0]][src[1]] is None or cv.em[src[0]][src[1]][0] != grp):
            continue
        if 0 <= X < CW and 0 <= Y < CH and cv.em[X][Y] is None:
            k = a * intensity[grp]
            if k > 0:
                col = EMIT[grp][1] if len(EMIT[grp]) > 1 else EMIT[grp][0]
                old = pix[X, Y]
                pix[X, Y] = tuple(clamp(old[i] + (col[i] - old[i]) * k) for i in range(3))
    return img


def label(img, text, scale):
    big = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    d = ImageDraw.Draw(big)
    d.rectangle((8, 8, 8 + 12 * len(text) + 14, 34), fill=(12, 12, 12))
    d.text((15, 14), text, fill=(220, 220, 210))
    return big


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    os.makedirs(out, exist_ok=True)
    builds = {k: build(k) for k in 'ABC'}
    full = dict(fl=1.0, neon=1.0, alarm=1.0)
    S = 4
    tiles = [label(render(builds[k], full), k + '  ' + MATERIALS[k]['name'], S) for k in 'ABC']
    gap = 16
    sheet = Image.new('RGB', (sum(t.width for t in tiles) + gap * 2, tiles[0].height), (8, 8, 8))
    x = 0
    for t in tiles:
        sheet.paste(t, (x, 0)); x += t.width + gap
    sheet.save(os.path.join(out, 'window_probe_ABC.png'))
    for k in 'ABC':
        render(builds[k], full).resize((CW * 2, CH * 2), Image.NEAREST).save(os.path.join(out, 'window_%s_ingame2x.png' % k))

    # flicker animation: tube stutters, alarm pulses, neon hums
    fl_seq = [1, 1, 1, 1, 1, .5, 1, 1, .1, 1, 1, 1, .7, 1, 1, 1, 1, 1, 0, .1, 1, 1, 1, 1]
    frames = []
    for i, fl in enumerate(fl_seq):
        st = dict(fl=fl, neon=.92 + .08 * math.sin(i * 1.3), alarm=.5 + .5 * math.sin(i * 2 * math.pi / 8))
        row = [render(builds[k], st).resize((CW * 3, CH * 3), Image.NEAREST) for k in 'ABC']
        f = Image.new('RGB', (sum(r.width for r in row) + 24, row[0].height), (8, 8, 8))
        xx = 0
        for r in row:
            f.paste(r, (xx, 0)); xx += r.width + 12
        frames.append(f)
    frames[0].save(os.path.join(out, 'window_probe_flicker.gif'), save_all=True, append_images=frames[1:],
                   duration=90, loop=0, optimize=False)
    print('ok', out)


if __name__ == '__main__':
    main()
