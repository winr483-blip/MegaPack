"""Healer UI v6: pixel replica of the user's reference sheet ("КАРТА ТРАВМ"), animated.

Art is drawn at 1x (500x280 art pixels), glow is a blurred emissive layer, the picture is
scaled up with nearest neighbour, and text is drawn on top at screen scale (like the game font).
Outputs: trauma_map.png (still, 4x) and trauma_map.gif (24 frames, 3x).
Usage: python make_trauma_map.py <out_dir>
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 500, 280
N = 24
YY, XX = np.mgrid[0:H, 0:W].astype(float)
BAY = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], float)
BT = np.tile(BAY, (H // 4 + 1, W // 4 + 1))[:H, :W] / 16.0
FONT = 'C:/Windows/Fonts/bahnschrift.ttf'


# ----------------------------------------------------------------------------- mask helpers
def sh(m, dx, dy):
    r = np.zeros_like(m)
    r[max(dy, 0):H + min(dy, 0), max(dx, 0):W + min(dx, 0)] = m[max(-dy, 0):H + min(-dy, 0), max(-dx, 0):W + min(-dx, 0)]
    return r


def dil(m):
    return m | sh(m, 1, 0) | sh(m, -1, 0) | sh(m, 0, 1) | sh(m, 0, -1)


def ero(m):
    return m & sh(m, 1, 0) & sh(m, -1, 0) & sh(m, 0, 1) & sh(m, 0, -1)


def edge(m):
    return m & ~ero(m)


def _im():
    return Image.new('L', (W, H), 0)


def polyM(pts):
    im = _im(); ImageDraw.Draw(im).polygon([tuple(map(float, p)) for p in pts], fill=255)
    return np.array(im) > 0


def rectM(x0, y0, x1, y1):
    m = np.zeros((H, W), bool)
    m[max(0, int(y0)):int(y1) + 1, max(0, int(x0)):int(x1) + 1] = True
    return m


def ellM(cx, cy, rx, ry):
    return ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 <= 1.0


def lineM(pts, w=1):
    im = _im(); ImageDraw.Draw(im).line([tuple(map(float, p)) for p in pts], fill=255, width=w)
    return np.array(im) > 0


def capM(a, b, r0, r1):
    ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay
    t = np.clip(((XX - ax) * dx + (YY - ay) * dy) / float(dx * dx + dy * dy), 0, 1)
    d = np.hypot(XX - (ax + t * dx), YY - (ay + t * dy))
    return d <= r0 + (r1 - r0) * t


def chamf(x0, y0, x1, y1, c, cb=None):
    cb = c if cb is None else cb
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - cb), (x1 - cb, y1), (x0 + cb, y1), (x0, y1 - cb), (x0, y0 + c)]


def qband(v, n):
    v = np.clip(v, 0, 1) * (n - 1)
    lo = np.floor(v)
    f = v - lo
    up = (f > .7) | ((f >= .3) & ((f - .3) / .4 > BT + 1 / 32.0))
    return np.clip(lo + up, 0, n - 1).astype(int)


def catmull(pts, step=.5):
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = map(np.array, (P[i - 1], P[i], P[i + 1], P[i + 2]))
        n = max(2, int(np.hypot(*(p2 - p1)) / step))
        for k in range(n):
            t = k / float(n)
            out.append(tuple(.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)))
    out.append(tuple(map(float, pts[-1])))
    return out


def point_at(pts, frac):
    seg = [np.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    total = sum(seg)
    d = (frac % 1.0) * total
    for i, L in enumerate(seg):
        if d <= L or i == len(seg) - 1:
            t = d / L if L else 0
            return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t)
        d -= L


# ----------------------------------------------------------------------------- canvas
class C:
    def __init__(self):
        self.B = np.zeros((H, W, 3))
        self.E = np.zeros((H, W, 3))
        self.T = []

    def put(self, m, col, glow=0.0):
        self.B[m] = col
        if glow:
            self.E[m] = np.array(col, float) * glow

    def add(self, m, col, a):
        self.B[m] = self.B[m] * (1 - a) + np.array(col, float) * a

    def shade(self, m, tones, hi=None, lo=None, out=None, axis='v', glow=0.0):
        if not m.any():
            return
        ys, xs = np.nonzero(m)
        if axis == 'v':
            v = 1 - (YY - ys.min()) / max(1.0, ys.max() - ys.min())
        elif axis == 'h':
            v = 1 - (XX - xs.min()) / max(1.0, xs.max() - xs.min())
        else:   # diagonal, lit from the top-left
            s = (XX - xs.min()) + (YY - ys.min())
            v = 1 - s / max(1.0, s[m].max())
        T = np.array(tones, float)
        self.B[m] = T[qband(v, len(tones))[m]]
        if hi is not None:
            self.B[m & ~sh(m, 0, 1)] = hi
            self.B[m & ~sh(m, 1, 0)] = hi
        if lo is not None:
            self.B[m & ~sh(m, 0, -1)] = lo
            self.B[m & ~sh(m, -1, 0)] = lo
        if glow:
            self.E[m] = self.B[m] * glow
        if out is not None:
            self.B[dil(m) & ~m] = out

    def recess(self, m, tones, hi, lo, out=None):
        """sunk area: shadow on top-left, lit lip bottom-right"""
        self.shade(m, tones, hi=lo, lo=hi, out=out)

    def text(self, x, y, s, size, col, anchor='la', glow=.8, weight='Bold'):
        self.T.append((x, y, s, size, col, anchor, glow, weight))


# palettes
STEEL = dict(t=[(30, 37, 54), (38, 47, 68), (46, 57, 82), (56, 69, 98)], hi=(96, 114, 150), lo=(18, 22, 33), out=(9, 11, 17))
RIM = dict(t=[(36, 45, 66), (44, 55, 80), (52, 64, 92), (62, 76, 108)], hi=(110, 128, 166), lo=(22, 27, 40))
DEEP = dict(t=[(20, 24, 36), (24, 29, 43), (28, 34, 50)], hi=(64, 78, 108), lo=(10, 12, 18))
GREY = dict(t=[(34, 37, 44), (42, 46, 54), (50, 55, 64), (60, 66, 76)], hi=(98, 106, 120), lo=(20, 22, 26), out=(9, 9, 12))
CHROME = [(70, 80, 100), (110, 124, 148), (160, 174, 196), (214, 222, 234)]
CY = (120, 238, 255); CY_M = (46, 186, 226); CY_D = (26, 104, 140); CY_DD = (16, 62, 88)
OR = (255, 146, 44); OR_D = (176, 82, 22)
RED = (255, 64, 54); RED_D = (160, 26, 30)
PUR = (180, 100, 255); MAG = (230, 90, 220)
SCR = (9, 30, 50)


def chrome_bands(c, x0, y0, x1, y1, axis='h'):
    m = rectM(x0, y0, x1, y1)
    c.shade(m, CHROME, axis=axis, out=(14, 16, 22))


def cable(c, pts, col, f, phase=0.0, glow=.35):
    path = catmull(pts)
    o = lineM(path, 4)
    c.put(o, (10, 12, 16))
    core = lineM(path, 2)
    c.put(core, col, glow)
    hi = lineM([(x - .5, y - .7) for x, y in path], 1) & core
    c.put(hi, tuple(min(255, v + 70) for v in col), glow)
    # a signal pulse running along the cable
    px, py = point_at(path, f / float(N) + phase)
    m = ellM(px, py, 1.6, 1.6) & core
    c.put(m, (255, 255, 240), 1.2)


# ----------------------------------------------------------------------------- pieces
def background(c):
    v = 1 - np.hypot((XX - 250) / 330.0, (YY - 140) / 210.0)
    tones = np.array([(16, 18, 26), (19, 22, 31), (22, 26, 36), (25, 29, 40)], float)
    c.B[:] = tones[qband(v, 4)]


def main_tablet(c, f):
    t = f / float(N)
    shell = polyM([(18, 34), (42, 11), (98, 11), (104, 17), (208, 17), (214, 11), (272, 11), (296, 34), (296, 190), (276, 212), (40, 212), (18, 190)])
    c.shade(shell, STEEL['t'], STEEL['hi'], STEEL['lo'], STEEL['out'])
    rim = polyM(chamf(25, 21, 289, 205, 16))
    c.shade(rim, RIM['t'], RIM['hi'], RIM['lo'], (14, 17, 26))
    bez = polyM(chamf(37, 31, 277, 199, 10))
    c.recess(bez, DEEP['t'], DEEP['hi'], DEEP['lo'], (12, 14, 20))
    # title notch
    notch = polyM([(100, 17), (212, 17), (204, 31), (108, 31)])
    c.recess(notch, [(16, 20, 30), (20, 25, 37)], (70, 86, 118), (8, 10, 15))
    c.text(156, 24.5, '«КАРТА ТРАВМ»', 9.5, (190, 245, 255), 'mm', .9)
    # LED cluster
    plate = rectM(51, 25, 81, 33)
    c.recess(plate, [(12, 15, 22), (15, 19, 28)], (60, 72, 98), (6, 7, 10))
    ph = int(t * 8) % 4
    c.put(polyM([(54, 31), (56, 27), (58, 31)]), RED if ph != 3 else RED_D, 1.0)
    for i, x in enumerate((61, 66, 71)):
        on = (i != 1) if ph % 2 == 0 else (i == 1 or i == 2)
        c.put(rectM(x, 28, x + 2, 30), CY if on else CY_D, 1.0 if on else .3)
    ring = ellM(77, 29, 2.2, 2.2) & ~ellM(77, 29, 1.0, 1.0)
    c.put(ring, RED, .9)
    # corner slots
    for (ax, ay, bx, by) in ((40, 39, 44, 35), (270, 35, 274, 39), (40, 191, 44, 195), (270, 195, 274, 191)):
        c.put(lineM([(ax, ay), (bx, by)], 3), (8, 10, 14))
        c.put(lineM([(ax + .5, ay + .8), (bx + .5, by + .8)], 1) & lineM([(ax, ay), (bx, by)], 3), (70, 84, 112))
    # glossy diagonal streaks bottom-left of the shell
    for (x, w, a) in ((58, 2, .25), (63, 5, .3), (71, 2, .2)):
        m = polyM([(x, 210), (x + 6, 200), (x + 6 + w, 200), (x + w, 210)]) & (shell | rim) & ~bez
        c.add(m, (170, 190, 225), a)
    # bottom label channel
    ch = polyM([(108, 199), (210, 199), (204, 210), (114, 210)])
    c.recess(ch, [(14, 17, 26), (18, 22, 33)], (70, 86, 118), (7, 8, 12))
    c.put(rectM(119, 204, 130, 204), OR, .9)
    c.put(rectM(188, 204, 199, 204), OR, .9)
    c.text(159, 204.5, 'АВТОИНЪЕКТОР', 5.2, (150, 225, 245), 'mm', .7)
    # side ports and LEDs
    for (x0, y0, x1, y1, leds) in ((19, 50, 27, 64, [(23, 53, (90, 230, 120)), (23, 58, (220, 200, 60)), (23, 61, (90, 230, 120))]),
                                   (20, 100, 27, 114, []), (21, 140, 27, 151, []),
                                   (19, 164, 27, 182, [(23, 167, (90, 230, 120)), (23, 172, (90, 230, 160)), (23, 177, OR)]),
                                   (288, 50, 295, 66, [(291, 53, OR), (291, 58, OR_D)]),
                                   (289, 80, 295, 88, []), (289, 128, 295, 136, []), (289, 140, 295, 148, []),
                                   (288, 166, 295, 182, [(291, 169, OR), (291, 174, OR_D), (291, 178, OR)])):
        c.shade(rectM(x0, y0, x1, y1), [(22, 27, 40), (30, 37, 54)], (80, 96, 126), (10, 12, 18))
        for (lx, ly, col) in leds:
            blink = (f // 4 + lx + ly) % 5 != 0
            c.put(rectM(lx, ly, lx + 1, ly + 2), col if blink else tuple(v * .4 for v in col), 1.0 if blink else .2)
    c.put(rectM(284, 92, 285, 122), CY_M, .9)
    k = 92 + int(t * 30) % 30
    c.put(rectM(284, k, 285, k + 3), CY, 1.2)
    # top stubs
    for (x0, x1, col) in ((49, 50, CY_M), (53, 54, CY_M), (262, 263, OR), (266, 267, CY_M)):
        c.shade(rectM(x0, 9, x1, 17), [tuple(v * .6 for v in col), col], out=(9, 11, 17), glow=.4)
    screen(c, f)


def screen(c, f):
    t = f / float(N)
    scr = polyM(chamf(45, 38, 268, 193, 4))
    v = 1 - np.hypot((XX - 156) / 140.0, (YY - 115) / 100.0)
    tones = np.array([(8, 26, 44), (10, 31, 52), (12, 36, 60), (14, 41, 68)], float)
    c.B[scr] = tones[qband(v, 4)][scr]
    grid = scr & ((((XX - 45) % 10) == 0) | (((YY - 38) % 10) == 0))
    c.add(grid, (30, 80, 110), .35)
    c.put(edge(scr), (40, 120, 160), .3)
    # ruler and status bars
    c.put(rectM(53, 50, 53, 186) & scr, CY_D, .4)
    for y in range(50, 187, 4):
        c.put(rectM(51 if (y - 50) % 16 else 49, y, 53, y), CY_D, .4)
    for (x0, x1, col) in ((54, 64, CY), (66, 72, CY_D), (74, 79, CY_D), (54, 70, CY_D), (72, 84, CY_D)):
        pass
    c.put(rectM(55, 44, 64, 45), CY, .8); c.put(rectM(66, 44, 72, 45), CY_D, .4); c.put(rectM(74, 44, 78, 45), CY_D, .4)
    c.put(rectM(55, 188, 70, 188), CY_D, .4); c.put(rectM(103, 188, 109, 188), CY_D, .4)
    c.put(rectM(236, 188, 246, 188), CY_D, .4); c.put(rectM(250, 188, 256, 188), CY_D, .4); c.put(rectM(259, 188, 260, 188), CY, .8)
    # panels
    for (x0, y0, x1, y1) in ((64, 51, 123, 102), (129, 77, 200, 153), (212, 90, 251, 166)):
        c.put(edge(rectM(x0, y0, x1, y1)), CY_D, .5)
    arms = polyM([(64, 119), (123, 119), (123, 126), (135, 126), (135, 181), (64, 181)])
    c.put(edge(arms), CY_D, .5)
    # text blocks
    rnd = np.random.RandomState(4)
    for (x0, y0, x1, y1) in ((127, 51, 147, 61), (142, 169, 162, 181), (99, 128, 119, 135)):
        for y in range(y0, y1 + 1, 2):
            x = x0
            while x < x1:
                w = rnd.randint(2, 7)
                c.put(rectM(x, y, min(x1, x + w - 1), y), (150, 200, 220) if rnd.rand() < .8 else CY, .35)
                x += w + 1
    # calibration graph
    c.text(206, 46.5, 'КАЛИБРОВКА CRT/LED', 3.6, (110, 200, 230), 'lm', .5, 'SemiBold')
    gb = rectM(205, 51, 258, 75)
    dots = edge(gb) & (((XX + YY) % 2) == 0)
    c.put(dots, CY_D, .4)
    c.add(gb & ~edge(gb) & ((((XX - 205) % 6) == 0) | (((YY - 51) % 6) == 0)), (30, 90, 120), .35)
    pts = []
    for x in range(207, 257):
        rise = 15 * (1 - math.exp(-(x - 207) / 5.0))
        nz = 1.6 * math.sin(x * .9 + f * .8) + 1.2 * math.sin(x * 2.3 - f * 1.3)
        pts.append((x, 72 - rise + nz * (x > 212)))
    c.put(lineM(pts, 1), CY_M, .8)
    # organs
    brain(c, f)
    torso(c, f)
    spine(c, f)
    arm(c, f)
    # labels
    c.text(66, 95.5, 'CORE', 7, CY, 'lm', .7)
    c.text(130, 71.5, 'TORSO', 7, CY, 'lm', .7)
    c.text(213, 171, 'SPINE', 7, CY, 'lm', .7)
    c.text(213, 177.5, 'СЕГМЕНТИРОВАННЫЙ', 3.4, (150, 220, 240), 'lm', .4, 'SemiBold')
    c.text(213, 181.5, 'ИМПЛАНТ', 3.4, (150, 220, 240), 'lm', .4, 'SemiBold')
    c.text(66, 162, 'ARMS', 7, CY, 'lm', .7)
    c.text(66, 168, 'СИНТЕТИЧЕСКИЕ', 3.4, (150, 220, 240), 'lm', .4, 'SemiBold')
    c.text(66, 172, 'ВОЛОКНА', 3.4, (150, 220, 240), 'lm', .4, 'SemiBold')
    # orange leader lines with travelling pulses
    leaders = [[(103, 66), (108, 59), (120, 59), (126, 55)],
               [(97, 101), (97, 110), (150, 110)],
               [(104, 101), (104, 106), (146, 106)],
               [(193, 93), (206, 93), (206, 136), (212, 136)],
               [(124, 160), (185, 160), (193, 152)],
               [(136, 166), (141, 170)]]
    for i, L in enumerate(leaders):
        c.put(lineM(L, 1), OR, .9)
        px, py = point_at(L, t * 1.5 + i * .37)
        c.put(rectM(px - .5, py - .5, px + .5, py + .5), (255, 240, 170), 1.6)
    # scanline sweep
    ys = 38 + int(t * 156)
    band = scr & (YY >= ys) & (YY <= ys + 1)
    c.B[band] = np.minimum(255, c.B[band] * 1.25 + 8)


def brain(c, f):
    m = ellM(88, 70, 22, 14) | ellM(85, 79, 13, 7.5)
    cb = ellM(104, 84, 8, 5.5)
    c.put(m | cb, (12, 44, 66))
    rnd = np.random.RandomState(7)
    im = _im(); d = ImageDraw.Draw(im)
    for _ in range(30):
        x, y = rnd.uniform(68, 108), rnd.uniform(58, 84)
        a = rnd.uniform(0, 6.28)
        pts = [(x, y)]
        for k in range(rnd.randint(5, 10)):
            a += rnd.uniform(-1.1, 1.1)
            x += math.cos(a) * 2.2; y += math.sin(a) * 2.2
            pts.append((x, y))
        d.line(pts, fill=255, width=1)
    gy = (np.array(im) > 0) & ero(m)
    c.put(gy, (40, 168, 216), .45)
    fol = ero(cb) & ((YY.astype(int) % 2) == 0)
    c.put(fol, (40, 168, 216), .45)
    c.put(edge(m | cb), CY, .9)
    stem = lineM([(99, 87), (100, 94), (99, 101)], 3)
    c.put(stem & ~(m | cb), (30, 130, 180), .4)
    c.put(edge(stem) & ~(m | cb), CY_M, .6)
    # neural chip
    chip = rectM(92, 65, 100, 73)
    c.shade(chip, [(60, 40, 120), (80, 56, 150)], (170, 130, 255), (30, 20, 70))
    blink = (f // 3) % 2
    c.put(rectM(95, 68, 97, 70), (230, 180, 255) if blink else (120, 80, 200), 1.2 if blink else .6)
    for k in range(66, 73, 2):
        c.put(rectM(90, k, 91, k), MAG, .8); c.put(rectM(101, k, 102, k), MAG, .8)
    for k in range(93, 100, 2):
        c.put(rectM(k, 63, k, 64), MAG, .8); c.put(rectM(k, 74, k, 75), MAG, .8)
    c.put(lineM([(102, 69), (106, 64), (110, 64)], 1), MAG, .8)
    c.put(lineM([(102, 72), (107, 72), (109, 76), (109, 80)], 1), MAG, .8)
    c.put(lineM([(90, 70), (84, 74), (80, 74)], 1), MAG, .6)


def torso(c, f):
    t = f / float(N)
    beat = max(0.0, 1 - ((t * 4) % 1.0) * 5)
    cx = 164
    c.add(ellM(cx, 112, 31, 30) & rectM(129, 78, 200, 152), (14, 46, 68), .6)
    # spine column
    for y in np.arange(82, 152, 4.5):
        v = rectM(cx - 2, y, cx + 2, y + 2.5)
        c.put(v, (40, 150, 200), .4)
        c.put(v & ~sh(v, 0, 1), CY_M, .5)
    # clavicles and scapula edges
    for s in (-1, 1):
        c.put(lineM([(cx, 84), (cx + s * 10, 83), (cx + s * 20, 81), (cx + s * 28, 83)], 2), CY, .7)
        c.put(lineM([(cx + s * 27, 86), (cx + s * 30, 95), (cx + s * 28, 104)], 1), CY_D, .4)
    # ribs
    W_ = [17, 23, 27, 29, 30, 30, 29, 27, 24, 20]
    ends = {}
    for i in range(10):
        y0 = 87 + i * 5.5
        w = W_[i]
        drop = 6 + i * .7
        for s in (-1, 1):
            pts = []
            for k in range(13):
                tt = k / 12.0
                x = cx + s * (3 + w * math.sin(tt * math.pi / 2))
                y = y0 - 2.5 * math.sin(tt * math.pi) + drop * tt ** 1.8
                pts.append((x, y))
            c.put(lineM(pts, 2), CY_M, .45)
            c.put(lineM([(x, y - .6) for x, y in pts], 1), CY, .8)
            ends[(i, s)] = pts[-1]
    # sternum and costal arch
    c.put(rectM(cx - 1, 86, cx + 1, 112), CY_M, .5)
    for s in (-1, 1):
        arch = [(cx, 114)] + [ends[(i, s)] for i in (6, 7, 8, 9)]
        arch = [(cx, 114), (cx + s * 8, 118), (cx + s * 16, 124), ends[(8, s)], ends[(9, s)]]
        c.put(lineM(arch, 1), CY_M, .5)
    # heart: lopsided ventricles, apex to the lower right, great vessels on top
    hm = ellM(158, 111, 7.5, 7) | ellM(165.5, 113, 6.5, 7.5) | polyM([(151, 113), (171, 112), (168, 122), (164, 126)]) | ellM(153, 106, 3.5, 3)
    c.shade(hm, [(104, 16, 26), (168, 30, 34), (218, 60, 40), (255, 120, 56)], axis='d', glow=.85 + .9 * beat)
    c.put(hm & ~sh(hm, 0, 1) | hm & ~sh(hm, 1, 0), (255, 168, 88), .9 + beat)
    c.put(hm & ~sh(hm, 0, -1) | hm & ~sh(hm, -1, 0), (80, 10, 18), .3)
    # coronary vessels and the interventricular groove
    for pts in ([(160, 104), (162, 111), (164, 118), (165, 124)], [(155, 109), (153, 114), (155, 119)],
                [(162, 111), (168, 109), (171, 112)], [(156, 106), (152, 104)]):
        c.put(lineM(pts, 1) & hm, (110, 14, 24))
    c.put(lineM([(159, 107), (157, 113)], 1) & hm, (255, 190, 120), 1.2)
    vessels = [([(161, 105), (160, 99), (163, 94), (169, 93), (172, 97), (172, 103)], 3, RED),
               ([(157, 105), (154, 99), (150, 96)], 3, OR),
               ([(153, 104), (153, 96), (153, 90)], 2, (200, 60, 120)),
               ([(172, 103), (171, 114), (169, 132), (168, 152)], 2, RED),
               ([(160, 124), (161, 137), (162, 152)], 1, OR_D),
               ([(170, 117), (179, 116), (188, 120)], 1, RED),
               ([(156, 119), (148, 121), (141, 126)], 1, RED),
               ([(169, 130), (180, 132), (188, 138)], 1, RED_D),
               ([(165, 94), (165, 88), (169, 84)], 1, RED),
               ([(163, 94), (158, 88), (154, 85)], 1, RED)]
    for pts, w, col in vessels:
        c.put(lineM(pts, w) & ~hm, col, .9 + .5 * beat)


def spine(c, f):
    t = f / float(N)

    def px(y):
        return 228 + 7.5 * math.sin((y - 92) / 74.0 * 1.6 * math.pi - .4)
    ys = list(np.arange(95, 156, 4.3))
    hot = int(t * 8) % 4
    for i, y in enumerate(ys):
        x = px(y)
        body = rectM(x - 4.5, y - 1, x + 4.5, y + 1.6)
        c.shade(body, [(40, 150, 200), (70, 200, 240)], hi=CY, glow=.5)
        c.put(lineM([(x + 4, y), (x + 10, y + 2.5)], 2), CY_D, .4)
        c.put(lineM([(x + 4, y - .5), (x + 10, y + 2)], 1), CY_M, .5)
        disc = rectM(x - 4, y + 2, x + 4, y + 2)
        implant = 7 <= i <= 11
        if implant:
            col = OR if (i - 7) % 4 == hot else RED
            c.put(disc, col, 1.2 if (i - 7) % 4 == hot else .8)
            c.put(rectM(x - 5, y - 1, x - 4, y + 2), RED_D, .5)
        else:
            c.put(disc, CY_DD, .2)
    y = 157
    x = px(y)
    sac = polyM([(x - 4, y), (x + 5, y), (x + 7, y + 4), (x + 4, y + 8), (x, y + 7), (x - 3, y + 3)])
    c.put(sac, (20, 90, 130), .3)
    c.put(edge(sac), CY, .7)


def arm(c, f):
    up = capM((71, 123), (84, 148), 8.0, 6.0)
    fo = capM((84, 148), (110, 161), 6.0, 4.0)
    m = up | fo | ellM(117, 164, 5.6, 4.6)
    fingers = [((120, 161), (131, 156), 1.5, 1.0), ((122, 163), (134, 161), 1.5, 1.0), ((122, 166), (133, 168), 1.4, 1.0),
               ((120, 168), (128, 174), 1.3, .9), ((114, 160), (117, 152), 1.6, 1.1)]
    for a_, b_, r0, r1 in fingers:
        m |= capM(a_, b_, r0, r1)
    m &= rectM(65, 120, 140, 185)
    c.put(m, (14, 50, 76))
    inner = ero(m)
    # muscle bellies: biceps / forearm flexors as curved contours
    for pts in ([(73, 121), (79, 128), (82, 137), (81, 145)], [(67, 126), (72, 136), (78, 146)],
                [(88, 146), (96, 152), (104, 156)], [(86, 152), (95, 158), (106, 162)]):
        c.put(lineM(pts, 1) & inner, (44, 140, 200), .45)
    # synthetic fibres
    for k, col in zip((-4, -2, 0, 2, 4), ((90, 80, 220), (120, 100, 240), (70, 120, 230), (120, 100, 240), (90, 80, 220))):
        pts = [(71 + k * .8, 123 - k * .4), (84 + k * .7, 148 - k * .9), (110 + k * .2, 161 - k * .8)]
        c.put(lineM(pts, 1) & inner, col, .5)
    red = [(73, 124), (77, 131), (80, 138), (84, 146), (90, 151), (97, 155), (104, 158), (111, 161), (117, 163)]
    red = [(x + math.sin(i * 1.7) * 1.3, y + math.cos(i * 1.3) * 1.0) for i, (x, y) in enumerate(red)]
    c.put(lineM(red, 1) & inner, RED, 1.0)
    pur = [(x + 3, y - 2 + math.sin(i) * .8) for i, (x, y) in enumerate(red)]
    c.put(lineM(pur, 1) & inner, PUR, .8)
    for a_, b_, r0, r1 in fingers:
        c.put(lineM([a_, b_], 1) & m, (60, 150, 210), .4)
    c.put(edge(m), CY, .9)
    px, py = point_at(red, f / float(N) * 2)
    c.put(rectM(px - .5, py - .5, px + .5, py + .5), (255, 180, 150), 1.5)


def autoinjector(c, f):
    t = f / float(N)
    # PSYCH monitor
    box = polyM(chamf(46, 216, 128, 268, 5))
    c.shade(box, STEEL['t'], STEEL['hi'], STEEL['lo'], STEEL['out'])
    scr = polyM(chamf(53, 222, 121, 262, 2))
    c.put(scr, (8, 22, 36))
    c.put(edge(scr), (34, 100, 130), .3)
    c.text(57, 226.5, 'PSYCH', 6.5, CY, 'lm', .7)
    for x in (104, 111):
        tri = polyM([(x, 230), (x + 3, 224), (x + 6, 230)])
        c.put(edge(tri), RED, 1.0)
        c.put(rectM(x + 3, 226, x + 3, 228), RED, 1.0)
    for (ax, ay, sx, sy) in ((60, 232, 1, 1), (116, 232, -1, 1), (60, 251, 1, -1), (116, 251, -1, -1)):
        c.put(rectM(min(ax, ax + sx * 3), ay, max(ax, ax + sx * 3), ay), OR, .8)
        c.put(rectM(ax, min(ay, ay + sy * 3), ax, max(ay, ay + sy * 3)), OR, .8)
    rnd = np.random.RandomState(100 + f)
    for x in range(64, 113):
        env = math.exp(-((x - 88) / 14.0) ** 2)
        a = int(1 + env * 8 * rnd.uniform(.3, 1.0))
        c.put(rectM(x, 241 - a, x, 241 + a // 2 + 1), CY if a > 4 else CY_M, .9)
    c.put(rectM(64, 241, 112, 241), CY_D, .4)
    bat = rectM(58, 254, 66, 257)
    c.put(edge(bat), CY, .8); c.put(rectM(60, 255, 62 + (f // 6) % 4, 256), CY, .8); c.put(rectM(67, 255, 67, 256), CY, .8)
    for x in range(70, 112, 10):
        c.put(rectM(x, 256, x + 7, 256), RED, .9)
    tri = polyM([(113, 258), (116, 252), (119, 258)])
    c.put(edge(tri), RED, 1.0)
    for y in (234, 248):
        c.shade(rectM(41, y, 46, y + 5), CHROME, axis='v', out=(10, 12, 16))
    # H block
    oct_ = polyM(chamf(134, 213, 191, 270, 9))
    c.shade(oct_, [(44, 54, 76), (56, 68, 94), (70, 84, 114), (86, 102, 136)], (160, 176, 206), (22, 26, 38), (9, 11, 17))
    inner = polyM(chamf(140, 219, 185, 264, 7))
    c.recess(inner, [(26, 31, 46), (32, 39, 56)], (110, 126, 160), (12, 14, 20))
    ring = polyM(chamf(143, 222, 182, 261, 5))
    c.shade(ring, CHROME, axis='d', out=(20, 8, 8))
    pulse = .5 + .5 * math.sin(t * 2 * math.pi * 2)
    btn = polyM(chamf(146, 225, 179, 258, 4))
    c.shade(btn, [(140, 26, 22), (182, 40, 28), (220, 64, 36)], hi=(255, 140, 70), lo=(96, 16, 14), axis='d', glow=.7 + .5 * pulse)
    Hm = rectM(153, 231, 157, 252) | rectM(168, 231, 172, 252) | rectM(153, 239, 172, 243)
    c.put(Hm, (255, 208, 120), 1.0 + .6 * pulse)
    c.put(edge(Hm), (255, 150, 60), 1.0 + .6 * pulse)
    c.put(dil(Hm) & ~Hm & btn, (120, 20, 14))
    # injector body
    body = polyM([(190, 226), (250, 226), (256, 222), (268, 222), (277, 231), (278, 257), (270, 266), (190, 266)])
    c.shade(body, [(20, 26, 40), (28, 36, 54), (38, 48, 70), (50, 62, 88)], (92, 110, 142), (12, 14, 20), (8, 10, 14))
    top = polyM([(200, 226), (205, 215), (247, 215), (252, 226)])
    c.shade(top, [(24, 30, 44), (34, 42, 60)], (90, 106, 138), (10, 12, 18), (8, 10, 14))
    c.recess(rectM(214, 218, 236, 223), [(10, 12, 18), (14, 17, 25)], (70, 84, 112), (6, 7, 10))
    on = (f // 4) % 2 == 0
    c.put(ellM(243, 220, 1.8, 1.8), CY if on else CY_D, 1.3 if on else .3)
    c.add(rectM(193, 231, 262, 232) & body, (150, 170, 210), .35)
    chrome_bands(c, 259, 224, 276, 262, axis='h')
    for x in range(196, 252, 4):
        c.put(rectM(x, 257, x, 264) & body, (10, 12, 18))
    lev = int(pulse * 4)
    c.put(rectM(253, 236, 255, 250), OR_D, .5)
    c.put(rectM(253, 250 - 3 - lev * 3, 255, 250), OR, 1.1)


def triage(c, f):
    t = f / float(N)
    shell = polyM([(320, 27), (333, 14), (461, 14), (474, 27), (474, 122), (461, 133), (432, 133), (427, 139), (377, 139), (372, 133), (333, 133), (320, 122)])
    c.shade(shell, GREY['t'], GREY['hi'], GREY['lo'], GREY['out'])
    c.shade(rectM(357, 15, 461, 18), [(54, 60, 70), (70, 76, 88)], (110, 118, 132), (24, 26, 30))
    rim = polyM(chamf(329, 23, 465, 126, 9))
    c.recess(rim, [(24, 26, 32), (28, 31, 38)], (80, 88, 100), (12, 13, 16))
    for (x, y) in ((326, 21), (468, 21), (326, 128), (468, 128)):
        c.shade(ellM(x, y, 2.3, 2.3), [(60, 64, 74), (100, 106, 118)], out=(10, 10, 13))
        c.put(rectM(x - 1, y, x + 1, y), (20, 22, 26))
    for i, (x, col) in enumerate(((337, RED), (340, RED), (343, (90, 230, 110)))):
        on = (f // 3 + i) % 3 != 0
        c.put(lineM([(x, 22), (x + 1, 20)], 1), col if on else tuple(v * .35 for v in col), 1.0 if on else .2)
    c.put(rectM(384, 134, 420, 134), RED if (f // 6) % 2 else RED_D, .8)
    scr = polyM(chamf(336, 27, 458, 119, 2))
    c.put(scr, (10, 24, 40))
    c.put(edge(scr), (30, 96, 126), .35)
    # header tab
    c.put(polyM([(338, 28), (370, 28), (374, 34), (338, 34)]), (16, 44, 66))
    c.put(edge(polyM([(338, 28), (370, 28), (374, 34), (338, 34)])), CY_D, .5)
    c.text(340, 31.2, 'ТРИАЖ', 5.4, CY, 'lm', .7)
    c.put(rectM(375, 30, 446, 31), (24, 62, 86), .2)
    c.put(polyM([(448, 29), (452, 29), (450, 32)]), CY_D, .4)
    c.put(edge(rectM(453, 29, 456, 32)), CY_D, .4)
    # ECG panel
    ep = rectM(339, 36, 429, 68)
    c.put(ep, (8, 30, 46))
    c.add(ep & ((((XX - 339) % 6) == 0) | (((YY - 36) % 6) == 0)), (20, 70, 96), .5)
    c.put(edge(ep), (30, 100, 130), .4)

    def ecg(i):
        i %= 30
        return {12: 2, 13: -15, 14: 6, 15: 1, 4: -1, 5: -2, 6: -1, 21: -2, 22: -3, 23: -3, 24: -2}.get(i, 0)
    shift = f * 5
    pts = [(x, 56 + ecg(x - 339 + shift)) for x in range(340, 429)]
    c.put(lineM(pts, 1), CY, 1.1)
    head = 340 + 80
    c.put(lineM(pts[78:89], 1), (220, 255, 255), 1.4)
    rnd = np.random.RandomState(9)
    cols = [(170, 176, 190), (255, 84, 84), (255, 150, 50), (180, 100, 255), (170, 176, 190)]
    for k, y in enumerate(range(37, 70, 3)):
        w = rnd.randint(8, 22)
        c.put(rectM(433, y, 433 + w, y), cols[k % 5], .4)
    for y in range(72, 105, 4):
        x = 341
        while x < 382:
            w = rnd.randint(3, 10)
            col = (255, 80, 80) if rnd.rand() < .15 else (120, 140, 160)
            c.put(rectM(x, y, min(382, x + w), y), col, .3)
            x += w + 2
    # STATUS: CRITICAL
    sb = rectM(386, 75, 428, 104)
    c.put(sb, (36, 10, 16))
    for y0 in (75, 101):
        st = rectM(386, y0, 428, y0 + 3)
        stripes = st & ((((XX + YY + f) // 2) % 2) == 0)
        c.put(st, (60, 10, 14)); c.put(stripes, RED, .9)
    blink = (f // 3) % 4 != 3
    c.text(407, 84.5, 'STATUS:', 7.2, (255, 74, 64) if blink else (150, 30, 30), 'mm', 1.0 if blink else .2)
    c.text(407, 93.5, 'CRITICAL', 7.2, (255, 74, 64) if blink else (150, 30, 30), 'mm', 1.0 if blink else .2)
    # icon grid
    icons = {
        'plus': ["..###..", "..###..", "#######", "#######", "#######", "..###..", "..###.."],
        'bottle': [".#####.", ".#...#.", "#######", "#.###.#", "#.#.#.#", "#.###.#", "#######"],
        'wave': [".......", "...#...", "..#.#..", "##...#.", ".....##", ".......", "......."],
        'flask': ["..###..", "...#...", "...#...", "..#.#..", ".#...#.", "#.###.#", "#######"],
        'syringe': ["......#", ".....#.", "..###..", ".###...", "###....", "##.....", "#......"],
        'micro': ["..##...", "..##...", "...##..", "..#.##.", ".#...#.", ".#..##.", "#######"],
    }
    order = ['plus', 'bottle', 'wave', 'flask', 'syringe', 'micro']
    for i, name in enumerate(order):
        cx0, cy0 = 432 + (i % 2) * 12, 74 + (i // 2) * 10
        cell = rectM(cx0, cy0, cx0 + 10, cy0 + 8)
        c.put(cell, (12, 34, 52))
        c.put(edge(cell), CY_D, .5)
        for j, row in enumerate(icons[name]):
            for k, ch in enumerate(row):
                if ch == '#':
                    c.put(rectM(cx0 + 2 + k, cy0 + 1 + j, cx0 + 2 + k, cy0 + 1 + j), CY if name != 'plus' else (150, 250, 255), .8)
    # medical hazard bar
    bar = rectM(337, 107, 457, 117)
    c.put(bar, (14, 16, 20))
    for (x0, x1) in ((337, 367), (427, 457)):
        st = rectM(x0, 108, x1, 116)
        c.put(st, (20, 14, 8))
        c.put(st & ((((XX - YY - f) // 3) % 2) == 0), OR, .7)
    for x in (371, 420):
        tri = polyM([(x, 115), (x + 3, 109), (x + 6, 115)])
        c.put(edge(tri), OR, .9)
    c.text(397, 112.2, 'МЕДИЦИНСКИЙ', 4.6, OR, 'mm', .7)
    # stylus with a coiled cord
    path = [(486, 110), (487, 122), (480, 132), (465, 140), (448, 140)]
    pp = catmull(path, .4)
    coil = []
    s = 0.0
    for i in range(1, len(pp)):
        dx, dy = pp[i][0] - pp[i - 1][0], pp[i][1] - pp[i - 1][1]
        L = math.hypot(dx, dy) or 1
        s += L
        o = math.sin(s * 1.5) * 2.2
        coil.append((pp[i][0] - dy / L * o, pp[i][1] + dx / L * o))
    c.put(lineM(coil, 2), (34, 38, 48))
    c.put(lineM([(x - .4, y - .4) for x, y in coil], 1) & lineM(coil, 2), (84, 92, 110))
    pen = polyM([(484, 34), (486, 26), (488, 34), (490, 36), (490, 104), (482, 104), (482, 36)])
    c.shade(pen, [(26, 32, 48), (40, 50, 72), (60, 74, 104)], (110, 128, 166), (14, 16, 24), (8, 9, 13), axis='h')
    c.put(polyM([(485, 30), (486, 25), (487, 30)]), CY, 1.2)
    for y in (38, 98):
        chrome_bands(c, 482, y, 490, y + 2, axis='h')
    chrome_bands(c, 490, 44, 492, 66, axis='h')
    c.put(rectM(484, 70, 485, 74), CY_M, .7)
    c.shade(rectM(483, 104, 489, 110), [(20, 24, 34), (34, 40, 54)], out=(8, 9, 13))


def syringe(c, cx, liq, hub, f, phase):
    t = f / float(N)
    c.put(lineM([(cx, 161), (cx, 179)], 1), (190, 198, 210))
    c.put(lineM([(cx + 1, 165), (cx + 1, 179)], 1), (90, 96, 108))
    c.shade(rectM(cx - 2, 179, cx + 2, 183), [tuple(v * .5 for v in hub), hub], out=(10, 12, 16), glow=.4)
    chrome_bands(c, cx - 5, 183, cx + 5, 186)
    glass = rectM(cx - 6, 186, cx + 6, 226)
    c.put(glass, (40, 56, 72))
    c.put(edge(glass), (12, 14, 20))
    liqm = rectM(cx - 5, 189, cx + 5, 224)
    c.shade(liqm, [liq[0], liq[1], liq[2]], axis='h', glow=.55)
    c.put(rectM(cx - 3, 189, cx - 3, 224), tuple(min(255, v + 60) for v in liq[2]), .7)
    for y in range(192, 224, 4):
        c.put(rectM(cx + 3, y, cx + 5, y), tuple(v * .5 for v in liq[0]))
    for k in range(4):
        by = 222 - ((t * (1.0 + k * .3) + phase + k * .27) % 1.0) * 32
        bx = cx - 2 + (k * 3) % 6
        c.put(rectM(bx, by, bx + (k % 2), by + (k % 2)), tuple(min(255, v + 80) for v in liq[2]), 1.0)
    c.shade(rectM(cx - 9, 226, cx + 9, 230), [(40, 50, 72), (60, 74, 104)], (110, 128, 166), (14, 16, 24), (8, 9, 13))
    c.shade(rectM(cx - 6, 230, cx + 6, 247), [(26, 32, 48), (38, 48, 70)], (90, 106, 138), (12, 14, 20), (8, 9, 13))
    disp = rectM(cx - 3, 232, cx + 3, 244)
    c.put(disp, (8, 20, 30))
    for k, y in enumerate((233, 237, 241)):
        c.put(edge(rectM(cx - 2, y, cx + 2, y + 2)), CY_M if (f // 3 + k) % 3 else CY, .8)
    c.put(rectM(cx - 2, 245, cx - 2, 245), (90, 230, 110), 1.0)
    c.put(rectM(cx + 1, 245, cx + 1, 245), hub, 1.0)
    chrome_bands(c, cx - 2, 247, cx + 2, 263, axis='h')
    chrome_bands(c, cx - 7, 263, cx + 7, 267)


def canister(c, f):
    t = f / float(N)
    cx = 390
    chrome_bands(c, 386, 160, 394, 164)
    chrome_bands(c, 394, 161, 398, 163)
    chrome_bands(c, 388, 164, 392, 170, axis='h')
    chrome_bands(c, 383, 168, 397, 172)
    dome = ellM(cx, 182, 11, 10) & rectM(379, 171, 401, 182)
    c.shade(dome, CHROME, axis='h', out=(14, 16, 22))
    glass = rectM(378, 182, 402, 238)
    c.put(glass, (30, 10, 14))
    c.put(edge(glass), (12, 10, 14))
    liq = rectM(379, 185, 401, 236)
    c.shade(liq, [(100, 8, 16), (170, 20, 28), (226, 52, 52)], axis='h', glow=.55)
    c.put(rectM(382, 185, 382, 236), (255, 120, 120), .6)
    c.put(rectM(398, 185, 398, 236), (90, 6, 12))
    for k in range(7):
        by = 234 - ((t * (.8 + (k % 3) * .35) + k * .17) % 1.0) * 48
        bx = 381 + (k * 5) % 19
        c.put(rectM(bx, by, bx, by), (255, 150, 150), .9)
    for y in (183, 237):
        chrome_bands(c, 378, y, 402, y + 1)
    bot = ellM(cx, 238, 11, 10) & rectM(379, 239, 401, 250)
    c.shade(bot, CHROME, axis='h', out=(14, 16, 22))
    chrome_bands(c, 384, 250, 396, 256)


def gun(c, f):
    t = f / float(N)
    front = polyM([(412, 170), (431, 170), (431, 201), (414, 201), (412, 197)])
    c.shade(front, [(48, 52, 60), (62, 66, 76), (78, 84, 96)], (120, 126, 140), (24, 26, 30), (8, 9, 12))
    for y in range(174, 198, 4):
        c.put(rectM(414, y, 429, y), (30, 32, 38))
    chrome_bands(c, 409, 172, 413, 178)
    guard = (ellM(424, 206, 7, 6) & ~ellM(424, 206, 5, 4)) & rectM(416, 201, 432, 214)
    c.put(guard, (120, 128, 140))
    grip = polyM([(418, 201), (433, 201), (434, 208), (428, 242), (417, 246), (410, 242), (415, 212)])
    c.shade(grip, [(96, 102, 114), (126, 132, 146), (160, 166, 180)], (200, 206, 216), (50, 54, 62), (10, 10, 13), axis='h')
    inset = polyM([(419, 212), (428, 212), (424, 238), (416, 240), (414, 236)])
    c.shade(inset, [(30, 32, 38), (42, 46, 54)], out=None)
    for y in range(216, 238, 3):
        c.put(rectM(416, y, 425, y) & inset, (22, 24, 28))
    housing = rectM(430, 166, 446, 212)
    c.shade(housing, CHROME, axis='h', out=(12, 14, 18))
    chrome_bands(c, 432, 160, 444, 166)
    c.put(rectM(437, 157, 439, 160), (190, 198, 210))
    vial = rectM(433, 169, 443, 209)
    c.put(vial, (24, 10, 34))
    vl = rectM(434, 172, 442, 208)
    c.shade(vl, [(80, 20, 130), (150, 56, 226), (214, 130, 255)], axis='h', glow=.6)
    c.put(rectM(435, 172, 435, 208), (240, 190, 255), .7)
    for k in range(5):
        by = 206 - ((t * (1 + k * .25) + k * .21) % 1.0) * 34
        c.put(rectM(436 + (k * 2) % 6, by, 436 + (k * 2) % 6, by), (255, 220, 255), 1.0)
    body = rectM(430, 212, 446, 240)
    c.shade(body, CHROME, axis='h', out=(12, 14, 18))
    disp = rectM(443, 213, 451, 237)
    c.shade(disp, [(20, 26, 40), (30, 38, 56)], out=(8, 9, 13))
    for k, y in enumerate((216, 221, 226)):
        c.put(edge(rectM(445, y, 449, y + 3)), CY if (f // 4 + k) % 3 else CY_D, .9)
    c.put(rectM(445, 232, 446, 233), CY_M, .9); c.put(rectM(448, 232, 449, 233), PUR, .9)


def hud(c, f):
    t = f / float(N)
    # widget 1
    box = rectM(455, 160, 495, 197)
    c.add(box, (6, 20, 32), .85)
    for (ax, ay, sx, sy) in ((455, 160, 1, 1), (495, 160, -1, 1), (455, 197, 1, -1), (495, 197, -1, -1)):
        c.put(rectM(min(ax, ax + sx * 4), ay, max(ax, ax + sx * 4), ay), CY_M, .8)
        c.put(rectM(ax, min(ay, ay + sy * 4), ax, max(ay, ay + sy * 4)), CY_M, .8)
    shield = polyM([(458, 163), (464, 163), (464, 167), (461, 170), (458, 167)])
    c.put(shield, CY, .9); c.put(rectM(460, 164, 461, 166), (20, 60, 80))
    c.text(467, 164.5, 'БИОЩИТ', 3.8, (190, 240, 250), 'lm', .5)
    c.put(rectM(467, 169, 492, 170), CY_D, .3)
    c.put(rectM(467, 169, 467 + int(22 + 3 * math.sin(t * 6.28)), 170), CY, .9)
    plus = rectM(459, 172, 461, 179) | rectM(457, 174, 463, 177)
    c.put(plus, OR, 1.0)
    c.text(467, 174.5, 'БУФЕР ШОКА', 3.8, (255, 200, 150), 'lm', .5)
    c.put(rectM(467, 179, 492, 180), OR_D, .3)
    c.put(rectM(467, 179, 467 + 12 + (f // 4) % 3, 180), OR, .9)
    c.text(467, 184, 'ЭКГ', 3.8, (255, 150, 150), 'lm', .5)

    def ecg(i):
        i %= 18
        return {6: 1, 7: -6, 8: 3, 12: -1, 13: -1}.get(i, 0)
    pts = [(x, 191 + ecg(x + f * 3)) for x in range(457, 494)]
    c.put(lineM(pts, 1), RED, 1.0)
    # widget 2
    box2 = rectM(445, 246, 496, 277)
    c.add(box2, (6, 20, 32), .85)
    for (ax, ay, sx, sy) in ((445, 246, 1, 1), (496, 246, -1, 1), (445, 277, 1, -1), (496, 277, -1, -1)):
        c.put(rectM(min(ax, ax + sx * 5), ay, max(ax, ax + sx * 5), ay), CY_M, .8)
        c.put(rectM(ax, min(ay, ay + sy * 5), ax, max(ay, ay + sy * 5)), CY_M, .8)
    c.text(449, 251, 'Биощит', 5.2, (200, 240, 250), 'lm', .5, 'SemiBold')
    c.text(449, 259, 'Буфер Шока', 5.2, (200, 240, 250), 'lm', .5, 'SemiBold')
    c.text(449, 267, 'ЭКГ', 5.2, (200, 240, 250), 'lm', .5, 'SemiBold')
    sh2 = polyM([(488, 248), (493, 248), (493, 251), (490.5, 254), (488, 251)])
    c.put(sh2, CY, .9)
    c.put(rectM(489, 256, 491, 262) | rectM(487, 258, 493, 260), OR, 1.0)
    c.put(lineM([(485, 267), (488, 267), (489, 264), (490, 270), (491, 267), (494, 267)], 1), RED, 1.0)


def cables(c, f):
    left = [([(19, 48), (10, 55), (7, 80), (11, 99), (19, 105)], CY_M, 0.0),
            ([(19, 62), (13, 70), (12, 88), (15, 100), (20, 112)], OR, .3),
            ([(20, 146), (10, 156), (7, 190), (8, 226), (18, 247), (41, 251)], OR, .55),
            ([(20, 172), (13, 179), (11, 202), (14, 226), (26, 235), (41, 237)], CY_M, .15)]
    right = [([(303, 0), (303, 30), (302, 48), (296, 57)], OR, .4),
             ([(295, 84), (305, 92), (308, 110), (304, 126), (295, 132)], CY_M, .7),
             ([(295, 144), (305, 150), (306, 160), (296, 166)], OR, .2),
             ([(295, 176), (306, 186), (308, 215), (300, 230), (278, 238)], CY_M, .85),
             ([(295, 182), (302, 196), (302, 224), (290, 242), (278, 250)], (40, 46, 58), .0)]
    top = [([(184, 0), (184, 11)], (40, 46, 58), .0), ([(197, 0), (197, 11)], CY_M, .5), ([(203, 0), (203, 11)], OR, .1)]
    for pts, col, ph in left + right + top:
        cable(c, pts, col, f, ph, glow=.3 if col != (40, 46, 58) else 0)


# ----------------------------------------------------------------------------- render
def scene(f):
    c = C()
    background(c)
    cables(c, f)
    main_tablet(c, f)
    autoinjector(c, f)
    triage(c, f)
    syringe(c, 331, [(30, 120, 34), (66, 200, 56), (150, 255, 120)], (70, 210, 160), f, 0.0)
    syringe(c, 360, [(160, 64, 10), (236, 126, 30), (255, 204, 96)], (255, 124, 40), f, .5)
    c.put(rectM(356, 183, 364, 185), OR, .6)
    canister(c, f)
    gun(c, f)
    hud(c, f)
    return c


_fonts = {}


def font(px, weight):
    key = (px, weight)
    if key not in _fonts:
        fn = ImageFont.truetype(FONT, max(6, int(round(px))))
        try:
            names = [n.decode() if isinstance(n, bytes) else n for n in fn.get_variation_names()]
            pick = weight if weight in names else ('Bold' if 'Bold' in names else names[0])
            fn.set_variation_by_name(pick)
        except Exception:
            pass
        _fonts[key] = fn
    return _fonts[key]


def compose(c, S):
    E = Image.fromarray(np.clip(c.E, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2))
    E2 = Image.fromarray(np.clip(c.E, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.9))
    img = np.clip(c.B + np.array(E, float) * .85 + np.array(E2, float) * .45, 0, 255).astype(np.uint8)
    big = Image.fromarray(img).resize((W * S, H * S), Image.NEAREST).convert('RGBA')
    tl = Image.new('RGBA', big.size, (0, 0, 0, 0))
    gl = Image.new('RGBA', big.size, (0, 0, 0, 0))
    dt, dg = ImageDraw.Draw(tl), ImageDraw.Draw(gl)
    for (x, y, s, size, col, anchor, glow, weight) in c.T:
        fn = font(size * S, weight)
        dt.text((x * S, y * S), s, font=fn, fill=col + (255,), anchor=anchor)
        if glow > 0:
            dg.text((x * S, y * S), s, font=fn, fill=col + (int(255 * min(1, glow)),), anchor=anchor)
    gl = gl.filter(ImageFilter.GaussianBlur(S * 1.3))
    big = Image.alpha_composite(big, gl)
    big = Image.alpha_composite(big, gl)
    big = Image.alpha_composite(big, tl)
    return big.convert('RGB')


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    still = compose(scene(0), 4)
    still.save(os.path.join(out, 'trauma_map.png'))
    frames = []
    for f in range(N):
        im = compose(scene(f), 3)
        frames.append(im.quantize(colors=255, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE))
    frames[0].save(os.path.join(out, 'trauma_map.gif'), save_all=True, append_images=frames[1:], duration=90, loop=0, disposal=1)
    print('ok')


if __name__ == '__main__':
    main()
