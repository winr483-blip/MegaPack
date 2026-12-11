"""Healer UI probe v4: the window is a side view of the basement implant room (Katana Zero / Terraria camera).

Cut-away room: concrete slab above and below, dull riveted sheets on the back wall, one surgical lamp
over an empty cot, IV stand, a machine with a small screen, cables on the floor, a door.
General composition only. Static, 1 art pixel = 1 screen pixel.
Two moods: A purple dusk (Katana-like), B cold grey-green.
Usage: python make_room_probe.py <out_dir>
"""
import math
import os
import random
import sys

from PIL import Image

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
W, H = 320, 180


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def band(x, y, v, n):
    v = max(0.0, min(1.0, v)) * (n - 1)
    lo = int(v)
    f = v - lo
    if f < .25:
        return lo
    if f > .75:
        return min(n - 1, lo + 1)
    return min(n - 1, lo + (1 if (f - .25) / .5 > (BAYER[y % 4][x % 4] + .5) / 16 else 0))


def h2(a, b, s=0):
    return ((a * 73856093) ^ (b * 19349663) ^ (s * 83492791)) % 1000 / 1000.0


class Room:
    def __init__(self):
        self.alb = {}
        self.em = {}        # emissive colour (ignores lighting)
        self.solid = set()  # pixels of the cot that cast the lamp shadow

    def p(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            self.alb[(x, y)] = c
            self.em.pop((x, y), None)

    def e(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            self.em[(x, y)] = c

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.p(x, y, c)


ROOM_X0, ROOM_X1, ROOM_Y0, ROOM_Y1 = 16, 303, 16, 147   # interior
LAMP = (160, 50)


def concrete(r, x0, y0, x1, y1, top_edge=False, bottom_edge=False, seed=1):
    tones = [(58, 55, 62), (66, 62, 70), (74, 70, 78)]
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c = tones[band(x, y, .3 + .5 * h2(x // 9, y // 5, seed), 3)]
            if top_edge and y == y0:
                c = (104, 98, 108)
            elif top_edge and y == y0 + 1:
                c = (86, 81, 90)
            if bottom_edge and y == y1:
                c = (30, 28, 34)
            r.p(x, y, c)
    rnd = random.Random(seed)
    # cracks: wandering dark lines with a light lip
    for _ in range((x1 - x0) // 40 + 1):
        x, y = rnd.randint(x0 + 4, x1 - 4), rnd.choice((y0 + 2, y1 - 1))
        d = 1 if y < (y0 + y1) / 2 else -1
        for i in range(rnd.randint(5, 14)):
            if x0 <= x <= x1 and y0 <= y <= y1:
                r.p(x, y, (26, 24, 30))
                if x + 1 <= x1:
                    r.p(x + 1, y, (92, 87, 96))
            y += d if rnd.random() < .6 else 0
            x += rnd.choice((-1, 0, 1, 1))


def back_wall(r):
    # dull, dirty riveted sheets; grime rises from the floor
    PW, PH = 48, 66
    for y in range(ROOM_Y0, ROOM_Y1 + 1):
        for x in range(ROOM_X0, ROOM_X1 + 1):
            col, row = (x - ROOM_X0 + 20) // PW, (y - ROOM_Y0) // PH
            lx, ly = (x - ROOM_X0 + 20) % PW, (y - ROOM_Y0) % PH
            tint = h2(col, row, 3)
            base = mix((128, 130, 122), (138, 136, 126), tint)
            grime = max(0, (y - 100) / 47.0)
            v = .55 + .2 * h2(col * 7 + lx // 12, row * 5 + ly // 10, 4) - .45 * grime
            c = mix(base, (70, 72, 66), 1 - [0.0, .33, .66, 1.0][band(x, y, v, 4)])
            if lx == PW - 1 or ly == PH - 1:
                c = (52, 54, 52)
            elif lx == 0 or ly == 0:
                c = mix(c, (190, 190, 182), .35)
            elif lx == PW - 2 or ly == PH - 2:
                c = mix(c, (40, 40, 40), .35)
            r.p(x, y, c)
    # rivets along each sheet edge
    for row in range(3):
        for col in range(8):
            x0, y0 = ROOM_X0 - 20 + col * PW, ROOM_Y0 + row * PH
            for k in range(4, PW - 2, 8):
                for yy in (y0 + 3, y0 + PH - 4):
                    if ROOM_Y0 <= yy <= ROOM_Y1 - 2 and ROOM_X0 <= x0 + k <= ROOM_X1:
                        r.p(x0 + k, yy, (176, 176, 168)); r.p(x0 + k + 1, yy, (92, 94, 90))
                        r.p(x0 + k, yy + 1, (84, 86, 82))
    # old blood washes and rust runs, kept faint: they belong to the room, not the focus
    rnd = random.Random(9)
    for (cx, cy, w) in ((118, 92, 30), (196, 70, 22), (60, 118, 26)):
        for y in range(cy - 6, cy + 7):
            for x in range(cx - w, cx + w):
                if ((x - cx) / float(w)) ** 2 + ((y - cy) / 6.0) ** 2 <= 1 and h2(x // 2, y, 5) < .7:
                    if (x, y) in r.alb:
                        r.alb[(x, y)] = mix(r.alb[(x, y)], (96, 52, 50), .35)
    for _ in range(18):
        x, y = rnd.randint(ROOM_X0 + 4, ROOM_X1 - 4), rnd.choice((ROOM_Y0 + 4, ROOM_Y0 + 70))
        for i in range(rnd.randint(4, 14)):
            if (x, y + i) in r.alb:
                r.alb[(x, y + i)] = mix(r.alb[(x, y + i)], (110, 74, 48), .35 if i < 4 else .2)
    # baseboard
    for y in range(ROOM_Y1 - 4, ROOM_Y1 + 1):
        for x in range(ROOM_X0, ROOM_X1 + 1):
            r.p(x, y, (44, 44, 48) if y != ROOM_Y1 - 4 else (84, 84, 90))
    # a pipe running under the ceiling
    for x in range(ROOM_X0, ROOM_X1 + 1):
        for k, c in enumerate(((36, 36, 40), (96, 92, 88), (120, 116, 110), (74, 70, 68), (36, 36, 40))):
            r.p(x, ROOM_Y0 + 2 + k, c)
        if x % 37 == 0:
            for k in range(7):
                r.p(x, ROOM_Y0 + 1 + k, (30, 30, 34)); r.p(x + 1, ROOM_Y0 + 1 + k, (110, 106, 100))


def door(r):
    x0, y0, x1, y1 = 272, 80, 296, ROOM_Y1 - 1
    r.rect(x0 - 2, y0 - 2, x1 + 2, y1, (38, 36, 40))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c = (62, 64, 66) if (x - x0) % 12 else (48, 50, 52)
            if x == x0 or y == y0:
                c = (86, 88, 90)
            r.p(x, y, c)
    for y in range(y0 + 8, y0 + 18):           # wired-glass window, dark beyond
        for x in range(x0 + 7, x1 - 6):
            r.p(x, y, (22, 24, 30) if (x + y) % 4 else (34, 36, 44))
    r.p(x0 + 4, y0 + 36, (150, 146, 136)); r.p(x0 + 5, y0 + 36, (150, 146, 136)); r.p(x0 + 4, y0 + 37, (60, 58, 56))


def shelf(r):
    x0, y0, x1, y1 = 24, 74, 62, ROOM_Y1 - 1
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c = (46, 46, 52)
            if x in (x0, x1) or (y - y0) % 18 == 0:
                c = (82, 82, 90) if (y - y0) % 18 == 0 else (60, 60, 68)
            r.p(x, y, c)
    rnd = random.Random(4)
    for sh in range(3):                         # vague boxes and jars, no specific items
        x = x0 + 3
        base = y0 + 18 * (sh + 1) - 1
        while x < x1 - 4:
            w, h = rnd.randint(3, 7), rnd.randint(4, 11)
            col = rnd.choice(((96, 92, 84), (70, 84, 86), (110, 104, 92), (84, 70, 76)))
            for yy in range(base - h, base):
                for xx in range(x, min(x1 - 1, x + w)):
                    r.p(xx, yy, col if xx != x else mix(col, (255, 255, 255), .2))
            x += w + rnd.randint(1, 3)


def iv_stand(r):
    x = 98
    for y in range(52, ROOM_Y1 - 3):
        r.p(x, y, (120, 124, 128)); r.p(x + 1, y, (64, 66, 70))
    for dx in range(-7, 9):
        r.p(x + dx, ROOM_Y1 - 4, (70, 72, 76))
    for wx in (x - 7, x + 8):
        r.p(wx, ROOM_Y1 - 3, (28, 28, 30)); r.p(wx, ROOM_Y1 - 2, (28, 28, 30))
    for dx in range(-5, 7):
        r.p(x + dx, 52, (120, 124, 128))
    for (bx, sgn) in ((x - 5, -1), (x + 6, 1)):     # two hanging bags
        for y in range(54, 68):
            for dx in range(-2, 3):
                c = (150, 170, 168) if dx > -2 else (196, 214, 210)
                if y > 59:
                    c = mix(c, (150, 44, 52) if sgn < 0 else (120, 170, 130), .7)
                r.p(bx + dx, y, c)
        for y in range(68, 92):
            r.p(bx + (1 if y > 80 else 0), y, (170, 176, 176))


def cot(r):
    # frame
    x0, x1 = 112, 214
    top = 113
    for x in range(x0, x1 + 1):
        for k, c in enumerate(((150, 154, 158), (104, 108, 114), (66, 68, 74))):
            r.p(x, top + 7 + k, c); r.solid.add((x, top + 7 + k))
    for lx in (x0 + 4, x1 - 5):
        for y in range(top + 10, ROOM_Y1 - 3):
            r.p(lx, y, (126, 130, 136)); r.p(lx + 1, y, (70, 72, 78))
        for dy in range(-2, 3):                          # wheel
            for dx in range(-2, 3):
                if dx * dx + dy * dy <= 5:
                    r.p(lx + dx, ROOM_Y1 - 2 + dy, (26, 26, 30) if dx * dx + dy * dy > 1 else (96, 96, 100))
    for x in range(x0 + 6, x1 - 6):                      # lower shelf of the cot
        r.p(x, ROOM_Y1 - 14, (96, 100, 106)); r.p(x, ROOM_Y1 - 13, (54, 56, 62))
    # mattress, head end raised on the left
    for x in range(x0, x1 + 1):
        lift = max(0, (x0 + 26 - x)) * .45
        ytop = int(round(top - lift))
        for y in range(ytop, top + 7):
            if x in (x0, x1) or y == top + 6:
                c = (70, 78, 80)
            elif y == ytop:
                c = (196, 204, 198)
            elif y == ytop + 1:
                c = (168, 178, 172)
            else:
                c = (140, 150, 146) if (x // 9) % 2 else (134, 144, 140)
            r.p(x, y, c); r.solid.add((x, y))
    # restraint straps hanging off the side
    for sx in (146, 182):
        for y in range(top + 1, top + 11):
            r.p(sx, y, (70, 56, 44)); r.p(sx + 1, y, (52, 40, 32))
        r.p(sx, top + 11, (150, 146, 130)); r.p(sx + 1, top + 11, (96, 92, 80))
    # old stain on the mattress edge
    for x in range(160, 176):
        if h2(x, 1, 3) < .7:
            r.p(x, top + 5, (110, 42, 44))
            if h2(x, 2, 3) < .4:
                r.p(x, top + 4, (128, 60, 60))


def machine(r):
    x0, y0, x1, y1 = 230, 94, 260, ROOM_Y1 - 1
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c = (52, 54, 60)
            if x == x0 or y == y0:
                c = (92, 94, 102)
            elif x == x1:
                c = (30, 30, 34)
            elif (y - y0) % 14 == 0:
                c = (36, 36, 42)
            r.p(x, y, c)
    for y in range(y0 + 4, y0 + 13):                      # small screen: the only coloured light
        for x in range(x0 + 5, x1 - 5):
            c = (70, 230, 230) if (y - y0 - 4) % 2 == 0 else (40, 160, 170)
            if y == y0 + 8 and (x - x0) % 6 in (2, 3):
                c = (255, 90, 200)
            r.e(x, y, c)
    for i, c in enumerate(((255, 90, 200), (90, 255, 140), (255, 180, 60))):
        r.e(x0 + 6 + i * 4, y0 + 18, c)
    for y in range(y0 + 26, y1 - 2, 3):                   # vent slots
        for x in range(x0 + 6, x1 - 6):
            r.p(x, y, (28, 28, 32))


def cables(r):
    # from the machine across the floor and up to the cot
    for k, (col, dy) in enumerate((((30, 30, 36), 0), ((90, 30, 40), 2), ((34, 40, 52), 4))):
        pts = [(232, 128 + dy), (220, ROOM_Y1 - 2 - k), (190, ROOM_Y1 - 1 - k), (170, ROOM_Y1 - 2), (150, 126 + dy)]
        for i in range(len(pts) - 1):
            (ax, ay), (bx, by) = pts[i], pts[i + 1]
            n = int(max(abs(bx - ax), abs(by - ay)))
            for j in range(n + 1):
                t = j / float(max(1, n))
                x, y = int(round(ax + (bx - ax) * t)), int(round(ay + (by - ay) * t + math.sin(t * 3.14) * 3))
                r.p(x, y, col); r.p(x, y - 1, mix(col, (255, 255, 255), .2))


def lamp(r):
    lx, ly = LAMP
    for y in range(ROOM_Y0 + 6, ly - 6):
        r.p(lx, y, (40, 40, 44)); r.p(lx + 1, y, (80, 80, 86))
    for y in range(ly - 6, ly + 1):                          # wide dish, side view
        hw = 4 + (y - (ly - 6)) * 2
        for x in range(lx - hw, lx + hw + 2):
            c = (96, 98, 104) if y < ly - 2 else (70, 72, 78)
            if x == lx - hw:
                c = (130, 132, 138)
            r.p(x, y, c)
    for x in range(lx - 13, lx + 15):
        r.e(x, ly + 1, (255, 252, 236))
        r.e(x, ly + 2, (236, 240, 228) if (x % 5) else (210, 214, 204))


# ---------------------------------------------------------------- lighting
MOODS = {
    'A': dict(amb=(.40, .30, .56), lamp=(1.05, 1.0, .95), glow=(.9, .35, .85), name='purple dusk'),
    'B': dict(amb=(.34, .42, .44), lamp=(.98, 1.03, 1.0), glow=(.35, .95, .95), name='cold grey-green'),
}


def shadowed(x, y, solid):
    lx, ly = LAMP[0], LAMP[1] + 2
    if y <= 121:
        return False
    # does the ray from the lamp pass through the cot?
    for yy in (114, 118, 121):
        if (yy - ly) <= 0:
            continue
        t = (yy - ly) / float(y - ly)
        if 0 < t < 1:
            xx = int(round(lx + (x - lx) * t))
            if (xx, yy) in solid:
                return True
    return False


def lighting(x, y, mood, solid):
    r_, g_, b_ = mood['amb']
    lx, ly = LAMP[0], LAMP[1] + 2
    if y > ly - 1:
        dx, dy = x - lx, y - ly
        ang = abs(math.atan2(dx, dy))
        half = .62
        if ang < half:
            dist = math.hypot(dx, dy)
            k = (1 - ang / half) ** .55 * max(0, 1 - dist / 150.0) ** .9 * 1.05
            if shadowed(x, y, solid):
                k *= .18
            r_ += k * mood['lamp'][0]; g_ += k * mood['lamp'][1]; b_ += k * mood['lamp'][2]
    else:
        # the dish lights the ceiling a little around it
        d = math.hypot(x - lx, y - ly)
        k = max(0, 1 - d / 40.0) ** 2 * .3
        r_ += k; g_ += k; b_ += k
    d = math.hypot(x - 245, y - 102)
    k = max(0, 1 - d / 46.0) ** 2 * .55
    r_ += k * mood['glow'][0]; g_ += k * mood['glow'][1]; b_ += k * mood['glow'][2]
    lv = band(x, y, min(1.0, (r_ + g_ + b_) / 3.0 / 1.25), 7) / 6.0 * 1.25
    avg = (r_ + g_ + b_) / 3.0 or 1
    return (lv * r_ / avg, lv * g_ / avg, lv * b_ / avg)


def build():
    r = Room()
    back_wall(r)
    shelf(r)
    door(r)
    machine(r)
    iv_stand(r)
    cables(r)
    cot(r)
    lamp(r)
    concrete(r, 0, 0, W - 1, ROOM_Y0 - 1, bottom_edge=True, seed=2)
    concrete(r, 0, ROOM_Y1 + 1, W - 1, H - 1, top_edge=True, seed=3)
    concrete(r, 0, ROOM_Y0, ROOM_X0 - 1, ROOM_Y1, seed=4)
    concrete(r, ROOM_X1 + 1, ROOM_Y0, W - 1, ROOM_Y1, seed=5)
    return r


def render(r, key):
    mood = MOODS[key]
    img = Image.new('RGB', (W, H))
    pix = img.load()
    for y in range(H):
        for x in range(W):
            c = r.alb.get((x, y), (0, 0, 0))
            if (x, y) in r.em:
                c = r.em[(x, y)]
            else:
                interior = ROOM_X0 <= x <= ROOM_X1 and ROOM_Y0 <= y <= ROOM_Y1 + 2
                if interior or y == ROOM_Y1 + 1 or y == ROOM_Y1 + 2:
                    L = lighting(x, y, mood, r.solid)
                else:
                    # the cut-away slab stays in shadow, tinted by the mood
                    L = tuple(a * 1.15 for a in mood['amb'])
                c = (c[0] * L[0], c[1] * L[1], c[2] * L[2])
            pix[x, y] = tuple(max(0, min(255, int(v))) for v in c)
    # dust in the lamp cone
    rnd = random.Random(7)
    for _ in range(26):
        x = rnd.randint(LAMP[0] - 34, LAMP[0] + 34)
        y = rnd.randint(LAMP[1] + 8, 108)
        if abs(math.atan2(x - LAMP[0], y - LAMP[1])) < .5:
            old = pix[x, y]
            pix[x, y] = tuple(min(255, int(v * 1.25 + 12)) for v in old)
    return img


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    r = build()
    S, gap = 4, 16
    imgs = [render(r, k) for k in 'AB']
    sheet = Image.new('RGB', (W * S * 2 + gap, H * S), (6, 6, 8))
    for i, (k, im) in enumerate(zip('AB', imgs)):
        im.save(os.path.join(out, 'room_%s_1x.png' % k))
        big = im.resize((W * S, H * S), Image.NEAREST)
        big.save(os.path.join(out, 'room_%s_4x.png' % k))
        sheet.paste(big, (i * (W * S + gap), 0))
    sheet.save(os.path.join(out, 'room_probe_AB.png'))
    print('ok')


if __name__ == '__main__':
    main()
