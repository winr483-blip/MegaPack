"""Healer UI probe v3: background of an underground implant clinic.

Big white enamel sheets on rivets, smeared with blood. No frame, no header, no close cross:
the window's outline is the sheets' own staggered edges. Three layouts:
  1 wall     - three tall sheets side by side, a bloody handprint dragged down
  2 patched  - overlapping sheets plus a repair plate, an arterial spray across the seams
  3 pried    - one sheet's corner is pried open and folded back; cables and chrome behind
Static, 1 art pixel = 1 screen pixel. Usage: python make_sheets_probe.py <out_dir>
"""
import math
import os
import random
import sys

from PIL import Image

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def cl(c):
    return tuple(max(0, min(255, int(round(v)))) for v in c)


def band(x, y, v, n):
    """quantise v in [0,1] to n levels; dither only near the middle of each step"""
    v = max(0.0, min(1.0, v)) * (n - 1)
    lo = int(v)
    f = v - lo
    if f < .3:
        return lo
    if f > .7:
        return min(n - 1, lo + 1)
    return min(n - 1, lo + (1 if (f - .3) / .4 > (BAYER[y % 4][x % 4] + .5) / 16 else 0))


def h2(a, b, s=0):
    return ((a * 73856093) ^ (b * 19349663) ^ (s * 83492791)) % 1000 / 1000.0


WW, WH = 300, 200
M = 18
CW, CH = WW + 2 * M, WH + 2 * M

SHEET = [(240, 241, 237), (226, 228, 224), (210, 213, 210), (190, 194, 192), (166, 171, 170), (140, 145, 145), (112, 117, 118)]
EDGE_O = (46, 50, 54)


class Scene:
    def __init__(self, seed):
        self.c = {}          # (x, y) -> colour
        self.owner = {}      # (x, y) -> sheet index
        self.blood = {}      # (x, y) -> alpha 0..1
        self.rnd = random.Random(seed)
        self.sheets = []

    def bg(self):
        for y in range(CH):
            for x in range(CW):
                v = .5 + .5 * (1 - y / float(CH))
                self.c[(x, y)] = [(12, 13, 16), (16, 17, 21), (20, 21, 26)][band(x, y, v * .9, 3)]

    # ------------------------------------------------------------------ sheets
    def sheet(self, x0, y0, x1, y1, tint=(0, 0, 0), cut=None, rivet_step=9, dents=3, grime=.5, mid_row=True):
        """cut: function (x, y) -> True when the pixel is removed from this sheet"""
        idx = len(self.sheets)
        self.sheets.append((x0, y0, x1, y1))
        X0, Y0, X1, Y1 = x0 + M, y0 + M, x1 + M, y1 + M
        mine = set()
        for y in range(Y0, Y1 + 1):
            for x in range(X0, X1 + 1):
                if cut and cut(x - M, y - M):
                    continue
                mine.add((x, y))
        # cast shadow on what is below (right and down)
        for (x, y) in mine:
            for k, a in ((1, .45), (2, .3), (3, .15)):
                p = (x + k, y + k)
                if p not in mine and p in self.c:
                    self.c[p] = mix(self.c[p], (0, 0, 0), a)
        h = float(Y1 - Y0)
        for (x, y) in mine:
            ld = math.hypot((x - M - WW * .5) / (WW * .75), (y - M + 30) / (WH * 1.1))
            v = 1.05 - .55 * ld - .12 * (y - Y0) / h
            # grime collects at the bottom
            if (Y1 - y) < 14 * grime + 4 and h2(x, y // 2, idx) < .55:
                v -= .18 * grime
            c = SHEET[6 - band(x, y, v, 7)] if v > 0 else SHEET[6]
            c = tuple(c[i] + tint[i] for i in range(3))
            self.c[(x, y)] = c
            self.owner[(x, y)] = idx
        # edges: outline, bevel, thickness on the bottom
        for (x, y) in mine:
            nb = [(x + dx, y + dy) in mine for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))]
            if not all(nb):
                self.c[(x, y)] = EDGE_O
                continue
            if (x - 1, y - 1) not in mine or (x, y - 2) not in mine or (x - 2, y) not in mine:
                self.c[(x, y)] = mix(SHEET[0], (255, 255, 255), .5)
            elif (x + 2, y) not in mine or (x, y + 2) not in mine:
                self.c[(x, y)] = SHEET[5]
        for (x, y) in mine:
            if (x, y + 1) not in mine and (x, y + 1) in self.c and self.owner.get((x, y + 1)) != idx:
                self.c[(x, y + 1)] = (84, 88, 90)
        # dents: concave, dark on top-left, light on bottom-right
        for _ in range(dents):
            cx = self.rnd.randint(X0 + 10, X1 - 10)
            cy = self.rnd.randint(Y0 + 12, Y1 - 12)
            rx, ry = self.rnd.randint(3, 6), self.rnd.randint(2, 3)
            for y in range(cy - ry, cy + ry + 1):
                for x in range(cx - rx, cx + rx + 1):
                    e = ((x - cx) / float(rx)) ** 2 + ((y - cy) / float(ry)) ** 2
                    if e <= 1 and (x, y) in mine:
                        if e > .45 and (y < cy or x < cx - rx // 2):
                            self.c[(x, y)] = mix(self.c[(x, y)], SHEET[4], .55)
                        elif e > .45:
                            self.c[(x, y)] = mix(self.c[(x, y)], (255, 255, 255), .5)
        # scratches
        for _ in range(self.rnd.randint(3, 6)):
            x, y = self.rnd.randint(X0 + 6, X1 - 12), self.rnd.randint(Y0 + 6, Y1 - 8)
            dx = self.rnd.choice((-1, 1))
            for i in range(self.rnd.randint(4, 10)):
                p = (x + i * dx, y + i // 3)
                if p in mine:
                    self.c[p] = mix(self.c[p], (110, 114, 114), .55)
                    q = (p[0], p[1] + 1)
                    if q in mine:
                        self.c[q] = mix(self.c[q], (255, 255, 255), .5)
        # rivets on the frame lines
        pts = []
        for x in range(X0 + 4, X1 - 2, rivet_step):
            pts += [(x, Y0 + 4), (x, Y1 - 4)]
            if mid_row and Y1 - Y0 > 120:
                pts.append((x, (Y0 + Y1) // 2))
        for y in range(Y0 + 4 + rivet_step, Y1 - 4, rivet_step):
            pts += [(X0 + 4, y), (X1 - 4, y)]
        for (x, y) in pts:
            if all((x + dx, y + dy) in mine for dx in (-2, 2) for dy in (-2, 2)):
                rust = h2(x, y, 7) < .22
                self.rivet(x, y, rust=rust)
                if rust and h2(x, y, 9) < .7:
                    n = 4 + int(h2(x, y, 5) * 12)
                    for i in range(n):
                        p = (x, y + 3 + i)
                        if p in mine:
                            a = .4 if i < 3 else .25 if i < n * .7 else .12
                            self.c[p] = mix(self.c[p], (126, 82, 50), a)
        # water marks: faint rings
        for _ in range(2):
            cx = self.rnd.randint(X0 + 14, X1 - 14); cy = self.rnd.randint(Y0 + 20, Y1 - 14)
            rx, ry = self.rnd.randint(6, 12), self.rnd.randint(4, 7)
            for y in range(cy - ry - 1, cy + ry + 2):
                for x in range(cx - rx - 1, cx + rx + 2):
                    e = ((x - cx) / float(rx)) ** 2 + ((y - cy) / float(ry)) ** 2
                    if .78 < e <= 1 and (x, y) in mine and h2(x, y, 2) < .8:
                        self.c[(x, y)] = mix(self.c[(x, y)], (150, 140, 112), .35)
        return mine

    def rivet(self, x, y, rust=False):
        if rust:
            for dx in range(-2, 3):
                for dy in range(-1, 4):
                    p = (x + dx, y + dy)
                    if p in self.c and abs(dx) + abs(dy) >= 2:
                        self.c[p] = mix(self.c[p], (150, 104, 70), .35 if dy < 2 else .25)
        dome = {(-1, -1): None, (0, -1): (255, 255, 255), (1, -1): None,
                (-1, 0): (236, 238, 236), (0, 0): (196, 200, 200), (1, 0): (132, 136, 138),
                (-1, 1): (150, 154, 156), (0, 1): (110, 114, 116), (1, 1): (70, 74, 78)}
        for (dx, dy), col in dome.items():
            if col:
                self.c[(x + dx, y + dy)] = col
        for p in ((x - 1, y - 1), (x + 1, y - 1)):
            self.c[p] = mix(self.c[p], (150, 154, 156), .5)
        for p in ((x + 2, y + 1), (x + 1, y + 2), (x + 2, y + 2)):
            if p in self.c:
                self.c[p] = mix(self.c[p], (90, 94, 96), .4)

    # ------------------------------------------------------------------ blood
    def b(self, x, y, a):
        p = (x + M, y + M)
        if p in self.owner or p in self.c:
            self.blood[p] = max(self.blood.get(p, 0), a)

    def smear(self, pts, w, a0=.9, fade=.85, seed=1):
        """dragged smear along a polyline; bristle streaks run along the drag"""
        segs = list(zip(pts[:-1], pts[1:]))
        total = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs)
        walked = 0.0
        for (ax, ay), (bx, by) in segs:
            L = math.hypot(bx - ax, by - ay)
            nx, ny = -(by - ay) / L, (bx - ax) / L
            for i in range(int(L * 2) + 1):
                t = i / 2.0
                p = (walked + t) / total
                cx, cy = ax + (bx - ax) * t / L, ay + (by - ay) * t / L
                hw = w / 2.0 * (1 - .35 * p) * (.85 + .3 * h2(int(walked + t), 3, seed))
                o = -hw
                while o <= hw:
                    streak = .35 + .65 * h2(int((o + w) * 1.5), seed, 11)
                    a = a0 * (1 - fade * p) * streak
                    if abs(o) > hw - 1:
                        a *= .7
                    self.b(int(round(cx + nx * o)), int(round(cy + ny * o)), a)
                    o += .5
            walked += L

    def drip(self, x, y, n, a=.95):
        for i in range(n):
            self.b(x, y + i, a)
            if i < 2:
                self.b(x + 1, y + i, a * .9)
        self.b(x, y + n, 1.0); self.b(x + 1, y + n, .95)
        self.b(x, y + n + 1, 1.0); self.b(x + 1, y + n + 1, .8)
        self.b(x - 1, y + n, .6)

    def wash(self, pts, w, a=.2, seed=1):
        """old blood wiped with a rag: soft ragged edges, fades in and out, streaks along the wipe"""
        # Catmull-Rom through the points so the wipe bends smoothly
        P = [pts[0]] + list(pts) + [pts[-1]]
        path = []
        for i in range(1, len(P) - 2):
            p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
            n = int(math.hypot(p2[0] - p1[0], p2[1] - p1[1]))
            for k in range(n):
                t = k / float(n)
                path.append(tuple(.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                        + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in range(2)))
        N = len(path)
        for i, (cx, cy) in enumerate(path):
            pr = i / float(max(1, N - 1))
            env = math.sin(math.pi * min(1, pr * 1.15)) ** .6
            rr = w / 2.0 * (.75 + .35 * h2(i // 6, 1, seed))
            if i + 1 < N:
                dx, dy = path[i + 1][0] - cx, path[i + 1][1] - cy
            L = math.hypot(dx, dy) or 1
            nx, ny = -dy / L, dx / L
            for yy in range(int(cy - rr) - 1, int(cy + rr) + 2):
                for xx in range(int(cx - rr) - 1, int(cx + rr) + 2):
                    d = math.hypot(xx - cx, yy - cy)
                    if d > rr:
                        continue
                    o = (xx - cx) * nx + (yy - cy) * ny
                    streak = .55 + .45 * h2(int((o + w) * 1.2), seed, 11)
                    al = a * env * streak * (1 - .55 * (d / rr) ** 2)
                    self.b(xx, yy, al)

    def drop(self, x, y, r, ang, seed=3):
        """one flying drop: an ellipse stretched along its flight, a thin tail behind, a few specks ahead"""
        rnd = random.Random(seed)
        ca, sa = math.cos(ang), math.sin(ang)
        ln, wd = r + 1.5, max(.8, r * .6)
        for yy in range(int(y - ln - 2), int(y + ln + 3)):
            for xx in range(int(x - ln - 2), int(x + ln + 3)):
                u = (xx - x) * ca + (yy - y) * sa
                v = -(xx - x) * sa + (yy - y) * ca
                if (u / ln) ** 2 + (v / wd) ** 2 <= 1:
                    self.b(xx, yy, 1.0)
        for j in range(1, int(r * 2) + 3):
            self.b(int(round(x - ca * (ln + j))), int(round(y - sa * (ln + j))), .55 if j < 3 else .3)
        for _ in range(rnd.randint(1, 3)):
            d = ln + rnd.randint(2, 6)
            a2 = ang + (rnd.random() - .5) * .5
            self.b(int(round(x + math.cos(a2) * d)), int(round(y + math.sin(a2) * d)), .95)

    def splat(self, x, y, r, sats=8, seed=3, spray=None):
        rnd = random.Random(seed)
        k = rnd.randint(4, 7)
        ph = rnd.random() * 6
        for yy in range(y - r - 2, y + r + 3):
            for xx in range(x - r - 2, x + r + 3):
                ang = math.atan2(yy - y, xx - x)
                rr = r * (.8 + .3 * math.sin(ang * k + ph))
                if math.hypot(xx - x, yy - y) <= rr:
                    self.b(xx, yy, 1.0)
        for _ in range(sats):
            ang = (rnd.random() * 6.283) if spray is None else spray + (rnd.random() - .5) * .7
            d = r + rnd.randint(3, 12)
            sx, sy = x + math.cos(ang) * d, y + math.sin(ang) * d
            # drop with a thin tail pointing back to the source
            self.b(int(round(sx)), int(round(sy)), 1.0)
            if rnd.random() < .5:
                self.b(int(round(sx)) + 1, int(round(sy)), .95)
            for j in range(1, rnd.randint(2, 4)):
                self.b(int(round(sx - math.cos(ang) * j)), int(round(sy - math.sin(ang) * j)), .5)

    def hand(self, x, y, flip=False, coverage=.75):
        s = -1 if flip else 1
        parts = []
        for yy in range(y - 9, y + 10):
            for xx in range(x - 8, x + 9):
                if ((xx - x) / 6.8) ** 2 + ((yy - y) / 8.0) ** 2 <= 1:
                    parts.append((xx, yy))
        # finger: base (u, v), tip (u, v), half width
        fingers = [(-5.0, -6, -6.8, -17, 1.3), (-1.8, -7.5, -2.2, -20, 1.4), (1.6, -7.5, 1.8, -19.5, 1.4), (4.8, -6, 6.2, -15.5, 1.2)]
        thumb = (-6.5, 1, -13.5, -6, 1.5)
        for fx0, fy0, fx1, fy1, hw in fingers + [thumb]:
            for yy in range(int(y + min(fy0, fy1)) - 2, int(y + max(fy0, fy1)) + 3):
                for xx in range(x - 16, x + 17):
                    u, v = (xx - x) * s, yy - y
                    dx, dy = fx1 - fx0, fy1 - fy0
                    t = max(0, min(1, ((u - fx0) * dx + (v - fy0) * dy) / (dx * dx + dy * dy)))
                    if math.hypot(u - (fx0 + t * dx), v - (fy0 + t * dy)) <= hw:
                        parts.append((xx, yy))
        for (xx, yy) in parts:
            if BAYER[yy % 4][xx % 4] / 16.0 < coverage:
                self.b(xx, yy, .92)
            else:
                self.b(xx, yy, .45)

    def finish_blood(self):
        B = self.blood
        for p, a in B.items():
            if p not in self.c or a < .08:
                continue
            x, y = p
            base = self.c[p]
            if a < .22:
                lvl = -1
                c = mix(base, (128, 92, 84), .3 if BAYER[y % 4][x % 4] < 10 else .2)
            else:
                lvl = 0 if a < .38 else 1 if a < .6 else 2 if a < .85 else 3
            if lvl == 0:
                c = mix(base, (146, 78, 74), .55)
            elif lvl == 1:
                c = mix(base, (138, 38, 42), .78)
            elif lvl == 2:
                c = (124, 20, 26)
            elif lvl == 3:
                c = (98, 10, 16)
            # dried rim where thick blood meets clean metal
            if lvl >= 2 and any(B.get((x + dx, y + dy), 0) < .3 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                c = (70, 8, 12)
            # wet shine on the upper-left of thick blobs
            if lvl == 3 and B.get((x - 1, y - 1), 0) >= .8 and B.get((x - 2, y - 2), 0) < .3:
                c = (190, 70, 70)
            self.c[p] = c

    def render(self):
        img = Image.new('RGB', (CW, CH))
        pix = img.load()
        for (x, y), c in self.c.items():
            if 0 <= x < CW and 0 <= y < CH:
                pix[x, y] = cl(c)
        return img


WARM, COOL = (4, 1, -6), (-4, 0, 4)


def layout_wall():
    s = Scene(101)
    s.bg()
    s.sheet(0, 4, 103, 198, WARM, grime=.6)
    s.sheet(196, 6, 299, 200, COOL, grime=.4)
    s.sheet(98, 0, 201, 193, (0, 0, 0), grime=.5)
    s.wash([(20, 60), (60, 40), (110, 52), (150, 40)], 26, a=.24, seed=41)
    s.wash([(10, 140), (70, 128), (120, 150), (180, 136), (280, 150)], 22, a=.2, seed=42)
    s.wash([(220, 60), (260, 80), (290, 70)], 18, a=.18, seed=43)
    # handprint slapped on the middle sheet and dragged down
    s.hand(146, 64)
    s.smear([(146, 66), (148, 90), (151, 118), (152, 140)], 10, a0=.85, fade=.9, seed=4)
    s.drip(141, 70, 16); s.drip(150, 72, 24); s.drip(148, 118, 11)
    # wiped across the seam to the right sheet
    s.smear([(176, 128), (205, 124), (240, 127)], 7, a0=.75, fade=.95, seed=9)
    # ran down from above on the right sheet
    s.drip(236, 7, 30); s.drip(241, 7, 14); s.drip(258, 7, 9)
    s.splat(34, 150, 4, sats=7, seed=5)
    s.drip(33, 153, 18)
    s.splat(60, 170, 2, sats=3, seed=6)
    s.finish_blood()
    return s.render()


def layout_patched():
    s = Scene(202)
    s.bg()
    s.sheet(0, 8, 178, 199, WARM, grime=.6)
    s.sheet(170, 0, 299, 118, COOL, grime=.2, dents=2)
    s.sheet(174, 112, 297, 197, (0, 0, 0), grime=.6, dents=2)
    s.sheet(118, 56, 204, 128, (8, 5, -8), rivet_step=6, dents=1, grime=0, mid_row=False)   # repair plate
    s.wash([(10, 70), (80, 60), (150, 80)], 30, a=.22, seed=51)
    s.wash([(190, 150), (240, 140), (290, 160)], 24, a=.2, seed=52)
    # arterial spray: elongated drops along an arc, heavy at the source, thinning out
    for i in range(15):
        t = i / 14.0
        x = int(30 + t * 240)
        y = int(130 - math.sin(t * 2.6) * 72)
        ang = math.atan2(-math.cos(t * 2.6) * 72 * 2.6, 240) if i else -1.0
        s.drop(x, y, max(1, int(4.5 - t * 3.5)), ang, seed=20 + i)
        if i % 3 == 0 and y < 160:
            s.drip(x, y + 3, 10 + (i * 7) % 18)
    # pooled smear at the bottom where something was dragged out
    s.smear([(20, 186), (70, 182), (120, 186)], 9, a0=.9, fade=.7, seed=8)
    s.finish_blood()
    return s.render()


def layout_pried():
    s = Scene(303)
    s.bg()
    s.sheet(0, 3, 150, 199, WARM, grime=.6)
    A = 48            # corner of the right sheet folded back (isosceles, legs A)
    cx0, cy0 = 146, 0

    def cut(x, y):
        u, v = x - cx0, y - cy0
        return u >= 0 and v >= 0 and u + v < A

    # cavity behind the opened corner: cables and a chrome conduit
    cav = {}
    for v in range(0, A):
        for u in range(0, A - v):
            x, y = cx0 + u + M, cy0 + v + M
            cav[(x, y)] = (14, 14, 18) if (u + v) % 7 else (18, 18, 23)
    s.c.update(cav)
    cables = [((0, 34), (34, 0), 3, (34, 34, 40)), ((0, 22), (22, 0), 2, (120, 30, 34)), ((6, 40), (40, 6), 2, (30, 30, 36))]
    for (u0, v0), (u1, v1), w, col in cables:
        for i in range(60):
            t = i / 59.0
            u = u0 + (u1 - u0) * t + math.sin(t * 6) * 1.5
            v = v0 + (v1 - v0) * t + math.sin(t * 6) * 1.5
            for k in range(w):
                p = (int(cx0 + u + M + k * .7), int(cy0 + v + M + k * .7))
                if p in cav:
                    s.c[p] = mix(col, (255, 255, 255), .25) if k == 0 else col
    for u in range(2, 30):        # chrome conduit
        for k, c in enumerate(((60, 64, 72), (170, 176, 188), (220, 224, 232), (110, 114, 124))):
            p = (cx0 + u + M, cy0 + 8 + k + M)
            if p in cav and u + 8 + k < A:
                s.c[p] = c
    for (u, v) in ((15, 18), (16, 18), (15, 19), (16, 19)):   # live connector, the only glow on the wall
        s.c[(cx0 + u + M, cy0 + v + M)] = (255, 90, 200)
    for (u, v) in ((14, 18), (17, 19), (15, 17), (16, 20)):
        s.c[(cx0 + u + M, cy0 + v + M)] = (140, 40, 110)
    s.sheet(cx0, 0, 299, 195, COOL, cut=cut, grime=.4)
    # folded flap: the back side of the sheet, unpainted
    for v in range(0, A):
        for u in range(0, A):
            if u + v >= A and u < A and v < A:
                x, y = cx0 + u + M, cy0 + v + M
                d = u + v - A
                if d == 0:
                    c = (230, 232, 228)
                elif u == A - 1 or v == A - 1:
                    c = (52, 54, 56)
                else:
                    c = [(146, 148, 144), (128, 130, 127), (112, 114, 112)][band(x, y, min(1, d / 40.0), 3)]
                s.c[(x, y)] = c
        # shadow of the flap on the sheet
    for k in range(1, 4):
        for v in range(0, A):
            for (x, y) in ((cx0 + A - 1 + k + M, cy0 + v + k + M), (cx0 + v + k + M, cy0 + A - 1 + k + M)):
                if (x, y) in s.owner:
                    s.c[(x, y)] = mix(s.c[(x, y)], (0, 0, 0), .4 - k * .1)
    # popped rivet holes along the fold
    for i in range(8, A - 4, 9):
        for (x, y) in ((cx0 + i + M, cy0 + A - i + M + 3),):
            if (x, y) in s.c:
                s.c[(x, y)] = (40, 40, 44); s.c[(x + 1, y)] = (90, 92, 94)
    # bloody fingers that pried it, drips from the torn edge
    for i, (x, y) in enumerate(((176, 30), (180, 34), (184, 37), (188, 41))):
        s.smear([(x, y), (x + 4, y + 3)], 3, a0=.95, fade=.2, seed=30 + i)
    s.drip(178, 36, 22); s.drip(186, 42, 34); s.drip(190, 46, 12)
    s.wash([(10, 40), (70, 30), (140, 48)], 24, a=.22, seed=61)
    s.wash([(20, 170), (110, 160), (200, 175), (290, 165)], 26, a=.2, seed=62)
    s.hand(64, 96, flip=True, coverage=.6)
    s.smear([(66, 99), (90, 104), (128, 102), (160, 98)], 9, a0=.8, fade=.92, seed=12)
    s.splat(230, 160, 2, sats=7, seed=14)
    s.finish_blood()
    return s.render()


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    imgs = [layout_wall(), layout_patched(), layout_pried()]
    S, gap = 3, 12
    sheet = Image.new('RGB', (CW * S * 3 + gap * 2, CH * S), (8, 8, 10))
    for i, im in enumerate(imgs):
        im.save(os.path.join(out, 'sheets_%d_1x.png' % (i + 1)))
        im.resize((CW * S, CH * S), Image.NEAREST).save(os.path.join(out, 'sheets_%d_3x.png' % (i + 1)))
        sheet.paste(im.resize((CW * S, CH * S), Image.NEAREST), (i * (CW * S + gap), 0))
    sheet.save(os.path.join(out, 'sheets_probe_123.png'))
    print('ok')


if __name__ == '__main__':
    main()
