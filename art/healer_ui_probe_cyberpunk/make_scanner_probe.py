"""Healer UI probe v2: the window is a ripperdoc's body scanner.

One black worn housing, three ways to draw the patient on its screen:
  X  - X-ray: implants are metal, so they burn white on the scan
  K  - painted anatomy in a Katana Zero-like muted purple palette, chrome implants
  P  - monochrome amber phosphor terminal with ordered dithering
Static, 1 art pixel = 1 screen pixel. Usage: python make_scanner_probe.py <out_dir>
"""
import math
import os
import sys
from collections import deque

from PIL import Image


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def cl(c):
    return tuple(max(0, min(255, int(round(v)))) for v in c)


BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def dith(x, y, v, n):
    """quantise v in [0,1] to n levels with a 4x4 ordered dither -> level index"""
    v = max(0.0, min(1.0, v)) * (n - 1)
    lo = int(v)
    return min(n - 1, lo + (1 if (v - lo) > (BAYER[y % 4][x % 4] + .5) / 16 else 0))


# ----------------------------------------------------------------------------- layout
HW, HH = 304, 232                 # housing
SX0, SY0, SX1, SY1 = 44, 16, 259, 203   # screen inner
EX0, EY0, EX1, EY1 = 44, 208, 259, 224  # ECG strip inner
BX, BY = 151, 24                  # body origin (top of head, centre line)
SLOT_X, SLOT_S = 268, 24
SLOT_Y = [18 + i * 31 for i in range(6)]


# ----------------------------------------------------------------------------- body geometry (u = x-BX, v = y-BY)
def capsule(u, v, a, b, r0, r1):
    ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((u - ax) * dx + (v - ay) * dy) / float(dx * dx + dy * dy)))
    d = math.hypot(u - (ax + t * dx), v - (ay + t * dy))
    return d <= r0 + (r1 - r0) * t, t


def ell(u, v, cx, cy, rx, ry):
    return ((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2


def torso_hw(v):
    if v < 27 or v > 95:
        return -1
    if v < 32:
        return 4.5 + (v - 27) / 5.0 * 13.5
    if v < 48:
        return 18.2
    if v < 72:
        return 18.2 - (v - 48) / 24.0 * 5.8
    if v < 86:
        return 12.4 + (v - 72) / 14.0 * 3.6
    return 16 - max(0, v - 91) * 2.5


ARM = {s: [((18 * s, 33), (25 * s, 66), 5.0, 4.0), ((25 * s, 66), (31 * s, 96), 4.0, 3.0)] for s in (-1, 1)}
LEG = {s: [((8.5 * s, 90), (7 * s, 131), 7.6, 4.6), ((7 * s, 131), (6.5 * s, 164), 4.6, 2.6)] for s in (-1, 1)}


def in_arm(u, v, s):
    for a, b, r0, r1 in ARM[s]:
        ok, _ = capsule(u, v, a, b, r0, r1)
        if ok:
            return True
    return ell(u, v, 32.5 * s, 102, 3.2, 5.2) <= 1


def in_leg(u, v, s):
    for a, b, r0, r1 in LEG[s]:
        ok, _ = capsule(u, v, a, b, r0, r1)
        if ok:
            return True
    # calf bulge
    if ell(u, v, 6.6 * s + .8 * s, 142, 4.9, 8) <= 1:
        return True
    return ell(u, v, 8.5 * s, 167, 4.6, 2.6) <= 1


def in_body(u, v):
    if ell(u, v, 0, 11, 8, 10.5) <= 1:
        return True
    if abs(u) <= 4.3 and 19 <= v <= 30:
        return True
    hw = torso_hw(v)
    if hw > 0 and abs(u) <= hw:
        return True
    return in_arm(u, v, -1) or in_arm(u, v, 1) or in_leg(u, v, -1) or in_leg(u, v, 1)


def bone_at(u, v):
    # skull ring, jaw, sockets
    e = ell(u, v, 0, 10.5, 7.4, 9.8)
    if e <= 1 and ell(u, v, 0, 10, 6.0, 8.3) > 1:
        return 1
    if e <= 1 and (ell(u, v, -3, 12, 2.0, 1.6) <= 1 or ell(u, v, 3, 12, 2.0, 1.6) <= 1):
        return -1          # eye socket (darker)
    if e <= 1 and abs(u) <= .6 and 14 <= v <= 16:
        return -1
    if 17 <= v <= 18 and abs(u) <= 3.5 and e <= 1:
        return 1 if int(u + 10) % 2 == 0 else 0
    # spine
    if abs(u) <= 1.6 and 21 <= v <= 92:
        return 0 if v % 3 == 0 else 1
    # clavicles
    for s in (-1, 1):
        if 2 <= u * s <= 16.5 and abs(v - (31 - (u * s - 2) * .08)) <= .55:
            return 1
    # sternum
    if abs(u) <= 1 and 33 <= v <= 55:
        return 1
    # ribs
    for k in range(8):
        v0 = 34 + k * 3.5
        w = torso_hw(v0) - 2.2
        if w <= 2:
            continue
        for s in (-1, 1):
            uu = u * s
            if 2 <= uu <= w:
                vv = v0 + ((uu - 2) / (w - 2)) ** 2 * 4.5
                if abs(v - vv) <= .55:
                    return 1
    # pelvis
    for s in (-1, 1):
        e1 = ell(u, v, 8 * s, 85, 7, 5.5)
        if .55 <= e1 <= 1:
            return 1
    if .45 <= ell(u, v, 0, 93, 4, 2.4) <= 1:
        return 1
    # limbs
    for s in (-1, 1):
        if capsule(u, v, (8 * s, 92), (7 * s, 129), 1.7, 1.4)[0]:
            return 1
        if ell(u, v, 7 * s, 131, 1.9, 1.7) <= 1:
            return 1
        if capsule(u, v, (7 * s, 133), (6.5 * s, 163), 1.3, 1.0)[0]:
            return 1
        if capsule(u, v, (19 * s, 34), (25 * s, 64), 1.6, 1.3)[0]:
            return 1
        if capsule(u, v, (25.5 * s, 68), (31.5 * s, 95), .9, .8)[0] or capsule(u, v, (24 * s, 68), (30 * s, 95), .8, .7)[0]:
            return 1
    return None


def organ_at(u, v):
    if ell(u, v, 0, 7.5, 5.8, 5.6) <= 1:
        return 'brain'
    if ell(u, v, 2.5, 53, 4.8, 5.2) <= 1:
        return 'heart'
    if abs(u) <= 1 and 27 <= v <= 37:
        return 'trachea'
    if ell(u, v, -8.2, 47, 7.4, 12.5) <= 1:
        return 'lung'
    if ell(u, v, 8.8, 46, 6.8, 11.5) <= 1 and ell(u, v, 2.5, 53, 6.2, 6.5) > 1:
        return 'lung'
    if ell(u, v, -5.5, 64.5, 9.2, 4.8) <= 1 and u < 5:
        return 'liver'
    if ell(u, v, 7, 65.5, 4.8, 3.8) <= 1:
        return 'stomach'
    if ell(u, v, 0, 79, 10.5, 8) <= 1:
        return 'gut'
    return None


def organ_detail(org, u, v):
    """1 = fold / coil line inside the organ"""
    if org == 'gut':
        return abs(math.sin(u * .95) + math.sin(v * 1.05)) < .45
    if org == 'brain':
        return abs(math.sin(u * 1.3 + v * .4) + math.sin(v * 1.2 - u * .5)) < .35
    if org == 'lung':
        # bronchial tree: a few branches from the hilum
        for s in (-1, 1):
            if u * s > 0:
                hx_, hy_ = 3 * s, 44
                for ang in (-.9, -.3, .35, .9):
                    dx, dy = math.sin(ang) * s, math.cos(ang)
                    t = (u - hx_) * dx + (v - hy_) * dy
                    if 0 < t < 9:
                        if abs((u - hx_) * dy - (v - hy_) * dx) < .5:
                            return True
    return False


# implants ---------------------------------------------------------------------
def implant_at(u, v):
    """returns (name, part) where part in body/joint/seam/light"""
    # cyber eye (viewer's left eye)
    d = math.hypot(u + 3, v - 12)
    if d <= 2.4:
        return ('eye', 'light' if d < .8 else 'body' if d > 1.6 else 'seam')
    if 12.3 <= v <= 12.8 and -7.5 <= u <= -5.2:
        return ('eye', 'body')
    # spinal port: plates on the cervical spine
    if 19 <= v <= 33 and abs(u) <= 2.6:
        if v % 3 == 0:
            return ('spine', 'seam')
        return ('spine', 'light' if abs(u) < .6 and v % 3 == 1 else 'body')
    # artificial heart chamber
    if 6 <= u <= 10 and 52 <= v <= 59:
        edge = u in (6, 10) or v in (52, 59)
        return ('heart', 'seam' if edge else ('light' if (u, v) == (8, 55) else 'body'))
    if 5 <= u <= 6 and 54 <= v <= 55:
        return ('heart', 'body')
    # cyber arm: viewer's right arm, whole
    if u > 13.5 and in_arm(u, v, 1):
        for jc, jr in (((18, 33), 4.6), ((25, 66), 3.8), ((31, 96), 2.6)):
            dj = math.hypot(u - jc[0], v - jc[1])
            if dj <= jr:
                return ('arm', 'light' if dj < 1 else 'joint')
        for a, b, r0, r1 in ARM[1]:
            ok, t = capsule(u, v, a, b, r0, r1)
            if ok:
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                if (t * L) % 6 < .9:
                    return ('arm', 'seam')
                # piston along the forearm
                if a == (25, 66):
                    dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
                    off = (u - a[0]) * dy - (v - a[1]) * dx
                    if abs(off + 1.2) < .5:
                        return ('arm', 'light')
                return ('arm', 'body')
        return ('arm', 'body')
    # knee brace: viewer's right leg
    if 124 <= v <= 139:
        d = math.hypot(u - 7, v - 131)
        if d <= 2.3:
            return ('knee', 'light' if d < .9 else 'joint')
        if abs(u - 12) < .8 or abs(u - 2.2) < .8:
            return ('knee', 'body')
        if v in (124, 125, 138, 139) and 2 <= u <= 12.5:
            return ('knee', 'seam')
    return None


IMPLANTS = [  # slot order: name, anchor (u, v), installed
    ('eye', (-5, 12), True),
    ('spine', (2, 26), True),
    ('arm', (22, 44), True),
    ('heart', (10, 56), True),
    ('liver', (-2, 64), False),
    ('knee', (12, 131), True),
]


# ----------------------------------------------------------------------------- precompute body field
def build_fields():
    W, H = SX1 - SX0 + 1, SY1 - SY0 + 1
    inside = {}
    for y in range(SY0, SY1 + 1):
        for x in range(SX0, SX1 + 1):
            if in_body(x - BX, y - BY):
                inside[(x, y)] = True
    # distance to the outside (4-connected BFS)
    dist = {}
    q = deque()
    for (x, y) in inside:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in inside:
                dist[(x, y)] = 1
                q.append((x, y))
                break
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p = (x + dx, y + dy)
            if p in inside and p not in dist:
                dist[p] = dist[(x, y)] + 1
                q.append(p)
    F = {}
    for (x, y) in inside:
        u, v = x - BX, y - BY
        F[(x, y)] = dict(d=dist[(x, y)], bone=bone_at(u, v), org=organ_at(u, v), imp=implant_at(u, v),
                         left_edge=(x - 1, y) not in inside, right_edge=(x + 1, y) not in inside,
                         top_edge=(x, y - 1) not in inside)
        o = F[(x, y)]['org']
        F[(x, y)]['detail'] = organ_detail(o, u, v) if o else False
    # organ edges
    for p, f in F.items():
        if f['org']:
            x, y = p
            f['org_edge'] = any(F.get((x + dx, y + dy), {}).get('org') != f['org']
                                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        else:
            f['org_edge'] = False
        f['bone_edge'] = bool(f['bone'] == 1 and any(
            F.get((p[0] + dx, p[1] + dy), {}).get('bone') != 1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))))
        f['imp_edge'] = bool(f['imp'] and any(
            not F.get((p[0] + dx, p[1] + dy), {}).get('imp') for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))))
    return F


def leader_paths():
    """polyline pixels from each implant anchor to the screen's right edge at its slot"""
    paths = []
    for i, (name, (au, av), on) in enumerate(IMPLANTS):
        ax, ay = BX + au, BY + av
        sy = SLOT_Y[i] + SLOT_S // 2
        xv = [200, 207, 214, 221, 228, 194][i]
        pts = []
        for x in range(ax, xv + 1):
            pts.append((x, ay))
        step = 1 if sy >= ay else -1
        for y in range(ay, sy + step, step):
            pts.append((xv, y))
        for x in range(xv, SX1 + 1):
            pts.append((x, sy))
        paths.append((name, (ax, ay), pts, on))
    return paths


# ----------------------------------------------------------------------------- styles
STYLES = {
    'X': dict(name='X-ray', acc=(120, 210, 240), acc_dim=(40, 90, 112), led_off=(18, 30, 36),
              rim=(60, 90, 110), liquid=(110, 220, 235)),
    'K': dict(name='painted (Katana mood)', acc=(255, 80, 170), acc_dim=(110, 40, 90), led_off=(40, 22, 40),
              rim=(110, 70, 140), liquid=(255, 90, 170)),
    'P': dict(name='amber phosphor', acc=(255, 190, 80), acc_dim=(120, 72, 16), led_off=(36, 22, 6),
              rim=(110, 74, 24), liquid=(255, 180, 60)),
}

AMBER = [(8, 5, 2), (34, 19, 4), (78, 46, 8), (150, 92, 18), (226, 160, 54), (255, 222, 150)]


def screen_pixel(key, x, y, f, on_line):
    if key == 'X':
        bg = mix((5, 9, 13), (9, 15, 20), dith(x, y, .3 + .4 * (1 - abs(x - 151) / 110.0), 2))
        if f is None:
            return (90, 170, 205) if on_line == 2 else (34, 78, 98) if on_line == 1 else bg
        if f['imp']:
            part = f['imp'][1]
            if f['imp_edge']:
                return (170, 228, 255)
            return {'light': (255, 255, 255), 'seam': (70, 120, 150), 'joint': (200, 232, 250)}.get(part, [(190, 225, 245), (240, 250, 255)][dith(x, y, min(1, f['d'] / 3.0), 2)])
        tone = [(22, 36, 46), (34, 52, 64), (48, 68, 82), (64, 88, 104)]
        v = min(1, f['d'] / 9.0) * .85 + .1
        org = f['org']
        if org == 'lung':
            v = .05 + (.25 if f['detail'] else 0)
        elif org in ('heart', 'liver'):
            v = .95
        elif org == 'brain':
            v = .75 if not f['detail'] else .45
        elif org in ('gut', 'stomach'):
            v = .55 if not f['detail'] else .85
        c = tone[dith(x, y, v, 4)]
        b = f['bone']
        if b == 1:
            c = (196, 214, 224) if f['bone_edge'] else (138, 162, 176)
        elif b == 0:
            c = mix(c, (138, 162, 176), .35)
        elif b == -1:
            c = (10, 16, 22)
        if on_line:
            c = mix(c, (90, 170, 205), .45)
        return c

    if key == 'K':
        g = (y - SY0) / float(SY1 - SY0)
        bg = [(22, 15, 38), (28, 20, 48), (34, 25, 58)][dith(x, y, .75 - g * .6, 3)]
        if f is None:
            return (230, 80, 160) if on_line == 2 else (120, 44, 98) if on_line == 1 else bg
        if f['imp']:
            part = f['imp'][1]
            if f['imp_edge']:
                return (255, 92, 178) if f['right_edge'] or part == 'joint' else (26, 22, 40)
            return {'light': (120, 245, 255), 'seam': (40, 36, 58), 'joint': (190, 190, 220)}.get(
                part, [(78, 76, 104), (130, 130, 165), (196, 196, 226)][dith(x, y, .3 + .5 * min(1, f['d'] / 4.0), 3)])
        skin = [(50, 38, 76), (64, 49, 96), (82, 64, 120)]
        c = skin[dith(x, y, min(1, f['d'] / 8.0) * .9, 3)]
        if f['left_edge'] or f['top_edge']:
            c = (128, 104, 170)
        elif f['right_edge']:
            c = (36, 26, 56)
        org = f['org']
        if org:
            base = {'lung': (132, 72, 118), 'heart': (200, 58, 104), 'liver': (116, 46, 74), 'stomach': (146, 88, 112),
                    'gut': (128, 74, 102), 'brain': (156, 112, 156), 'trachea': (150, 120, 160)}[org]
            if f['org_edge']:
                c = mix(base, (20, 10, 30), .45)
            elif f['detail']:
                c = mix(base, (20, 10, 30), .3) if org != 'lung' else mix(base, (240, 170, 210), .35)
            else:
                c = mix(base, (255, 220, 240), .12 * dith(x, y, .5, 2))
        b = f['bone']
        if b == 1 and org not in ('heart', 'liver'):
            c = mix(c, (196, 186, 220), .55 if f['bone_edge'] else .4)
        elif b == -1:
            c = (24, 16, 38)
        if on_line:
            c = mix(c, (230, 80, 160), .5)
        return c

    if key == 'P':
        scan = .78 if y % 2 else 1.0
        if f is None:
            v = .9 if on_line == 2 else .55 if on_line == 1 else .04
        elif f['imp']:
            v = {'seam': .4, 'joint': .85, 'light': 1.0}.get(f['imp'][1], .92)
        else:
            v = .2 + .15 * min(1, f['d'] / 8.0)
            org = f['org']
            if org == 'lung':
                v = .1 + (.18 if f['detail'] else 0)
            elif org in ('heart', 'liver'):
                v = .5
            elif org == 'brain':
                v = .42 if not f['detail'] else .25
            elif org in ('gut', 'stomach'):
                v = .32 if not f['detail'] else .48
            if f['left_edge'] or f['right_edge'] or f['top_edge']:
                v = .5
            if f['bone'] == 1:
                v = .75 if f['bone_edge'] else .62
            elif f['bone'] == -1:
                v = .05
            if on_line:
                v = max(v, .55)
        c = AMBER[dith(x, y, v, len(AMBER))]
        return tuple(ch * scan for ch in c)


# ----------------------------------------------------------------------------- housing & hardware
CASE = dict(o=(4, 4, 6), d=(11, 11, 15), m=(19, 19, 25), l=(28, 28, 36), h=(52, 52, 64))


def draw_housing(px, st):
    for y in range(HH):
        for x in range(HW):
            # rounded corners
            cx = min(x, HW - 1 - x); cy = min(y, HH - 1 - y)
            if cx + cy < 3:
                continue
            if cx == 0 or cy == 0 or cx + cy == 3:
                c = CASE['o']
            elif y == 1 or x == 1:
                c = mix(CASE['h'], st['rim'], .35)
            elif y == HH - 2 or x == HW - 2:
                c = CASE['d']
            else:
                # soft vertical falloff with ordered dither between two close tones (matte plastic)
                c = [CASE['l'], CASE['m'], CASE['d']][dith(x, y, (y / float(HH)) * .9 + .05, 3)]
            px[(x, y)] = c
    # parting line under the header
    for x in range(3, HW - 3):
        px[(x, 13)] = CASE['o']; px[(x, 14)] = CASE['l']
    # scratches (hand placed)
    for (x, y, n, dx) in ((60, 6, 7, 1), (230, 210, 9, -1), (12, 150, 6, 1), (290, 120, 5, 1), (140, 227, 8, 1), (20, 30, 4, 1)):
        for i in range(n):
            px[(x + i * dx, y + i // 3)] = CASE['h'] if i % 3 else CASE['l']
    # chipped corner (bottom-left) shows grey plastic under the paint
    for (x, y) in ((3, HH - 5), (4, HH - 5), (3, HH - 6), (5, HH - 4), (4, HH - 4), (6, HH - 3)):
        px[(x, y)] = (62, 62, 70)
    px[(3, HH - 7)] = (40, 40, 48)
    # tape on the top-left corner
    for i in range(16):
        for j in range(6):
            x, y = 2 + i - j // 2, 18 - i + j
            if 1 <= x and 1 <= y:
                c = (96, 92, 74) if 0 < j < 5 else (66, 63, 50)
                if (i + j) % 7 == 0:
                    c = (110, 106, 86)
                px[(x, y)] = c
    # screws
    for (x, y) in ((6, 6), (HW - 7, 6), (6, HH - 7), (HW - 7, HH - 7)):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                px[(x + dx, y + dy)] = (58, 58, 70) if (dx, dy) != (1, 1) else CASE['o']
        px[(x - 1, y)] = px[(x, y)] = px[(x + 1, y)] = CASE['o']
        px[(x - 1, y - 1)] = (90, 90, 104)
    # status LEDs (patient summary): ok, warning, alarm
    for i, (col, on) in enumerate(((st['acc'], True), ((255, 176, 50), False), ((255, 60, 50), False))):
        x, y = 14 + i * 7, 5
        for dx in range(-1, 3):
            for dy in range(-1, 3):
                px[(x + dx, y + dy)] = CASE['o']
        for dx in range(2):
            for dy in range(2):
                px[(x + dx, y + dy)] = (mix(col, (255, 255, 255), .45) if (dx, dy) == (0, 0) else col) if on else mix(col, (0, 0, 0), .78)
        if on:
            for (hx_, hy_) in ((x - 2, y), (x + 3, y + 1), (x, y - 2), (x + 1, y + 3)):
                if (hx_, hy_) in px:
                    px[(hx_, hy_)] = mix(px[(hx_, hy_)], col, .3)
    # speaker grille
    for x in range(232, 270, 3):
        for y in range(4, 10):
            px[(x, y)] = CASE['o']
            px[(x + 1, y)] = CASE['d'] if y < 9 else CASE['l']
    # close button: recessed key with a cross
    x0, y0 = HW - 16, 2
    for y in range(y0, y0 + 10):
        for x in range(x0, x0 + 10):
            e = min(x - x0, y - y0, x0 + 9 - x, y0 + 9 - y)
            c = CASE['o'] if e == 0 else (CASE['d'] if (x == x0 + 1 or y == y0 + 1) else CASE['l']) if e == 1 else CASE['m']
            px[(x, y)] = c
    for i in range(4):
        for (x, y) in ((x0 + 3 + i, y0 + 3 + i), (x0 + 6 - i, y0 + 3 + i)):
            px[(x, y)] = (150, 150, 165)
            px[(x, y + 1)] = CASE['o'] if (x, y + 1) not in [(x0 + 3 + k, y0 + 3 + k) for k in range(4)] + [(x0 + 6 - k, y0 + 3 + k) for k in range(4)] else px[(x, y + 1)]


def bezel(px, x0, y0, x1, y1):
    for x in range(x0 - 3, x1 + 4):
        for y in range(y0 - 3, y1 + 4):
            if x0 <= x <= x1 and y0 <= y <= y1:
                continue
            e = min(x - (x0 - 3), y - (y0 - 3), (x1 + 3) - x, (y1 + 3) - y)
            if e == 0:
                c = CASE['l']
            elif e == 1:
                c = CASE['o']
            else:
                c = (2, 2, 3) if (y < y0 or x < x0) else CASE['d']
            px[(x, y)] = c


def glass_glare(px, x0, y0):
    for i in range(34):
        for off, a in ((0, .08), (1, .08), (6, .05)):
            xx, yy = x0 + 2 + off + i, y0 + 36 - i
            if yy >= y0 and (xx, yy) in px:
                px[(xx, yy)] = mix(px[(xx, yy)], (255, 255, 255), a)
    return
    for i in range(46):
        for k in (0, 1, 5):
            x, y = x0 + 2 + i + k, y0 + 2
            yy = y0 + 2 + (i // 2)
            xx = x0 + 2 + i - (i // 2) * 2 + k
            if (xx, yy) in px:
                px[(xx, yy)] = mix(px[(xx, yy)], (255, 255, 255), .07 if k != 5 else .04)


def slot_icon(name, i, j):
    """8x8 glyph masks for the implant bay"""
    g = {
        'eye': ["..####..", ".#....#.", "#..##..#", "#.####.#", "#.####.#", "#..##..#", ".#....#.", "..####.."],
        'spine': ["..####..", "...##...", "..####..", "...##...", "..####..", "...##...", "..####..", "...##..."],
        'arm': ["##......", "###.....", ".###....", "..##....", "..####..", "...#####", "....####", ".....##."],
        'heart': [".##..##.", "########", "########", "###..###", ".##..##.", "..####..", "...##...", "........"],
        'liver': ["........", ".######.", "########", "#######.", ".#####..", "..##....", "........", "........"],
        'knee': ["..##....", "..##....", "..##....", ".####...", ".#..#...", ".####...", "..##....", "..##...."],
    }[name]
    return g[j][i] == '#'


def implant_bay(px, st):
    for i, (name, _, on) in enumerate(IMPLANTS):
        x0, y0 = SLOT_X, SLOT_Y[i]
        s = SLOT_S
        for y in range(y0, y0 + s):
            for x in range(x0, x0 + s):
                e = min(x - x0, y - y0, x0 + s - 1 - x, y0 + s - 1 - y)
                if e == 0:
                    c = CASE['l'] if (y == y0 + s - 1 or x == x0 + s - 1) else CASE['o']
                elif e == 1:
                    c = (2, 2, 3) if (y == y0 + 1 or x == x0 + 1) else CASE['d']
                else:
                    c = (7, 7, 10) if (y - y0 < 4) else (10, 10, 14)
                px[(x, y)] = c
        # glyph at 2x inside the socket, lit when installed, ghost when empty
        for j in range(8):
            for k in range(8):
                if slot_icon(name, k, j):
                    col = st['acc'] if on else (34, 34, 42)
                    if on and (j + k) % 5 == 0:
                        col = mix(col, (255, 255, 255), .35)
                    for dx in range(2):
                        for dy in range(2):
                            x, y = x0 + 4 + k * 2 + dx, y0 + 4 + j * 2 + dy
                            px[(x, y)] = col if (dx, dy) != (1, 1) or not on else mix(col, (0, 0, 0), .25)
        # state LED next to the socket
        lx, ly = x0 + s + 3, y0 + s // 2 - 1
        for dx in range(-1, 3):
            for dy in range(-1, 3):
                px[(lx + dx, ly + dy)] = CASE['o']
        for dx in range(2):
            for dy in range(2):
                px[(lx + dx, ly + dy)] = st['acc'] if on else st['led_off']


def ampoule_rack(px, st):
    """four stabilizer ampoules (the H key); construction grows with tier"""
    for i in range(4):
        x0, y0 = 13, 22 + i * 46
        # clamp socket
        for y in range(y0 - 2, y0 + 40):
            for x in range(x0 - 4, x0 + 15):
                e = min(x - (x0 - 4), y - (y0 - 2), (x0 + 14) - x, (y0 + 39) - y)
                if e == 0:
                    c = CASE['o']
                elif e == 1:
                    c = (2, 2, 3) if (x == x0 - 3 or y == y0 - 1) else CASE['l']
                else:
                    c = (8, 8, 11)
                px[(x, y)] = c
        cx = x0 + 5
        # cap: tier 1 plain, 2 ring, 3 two rings + LED, 4 chrome with a coil
        capc = [(58, 58, 70), (70, 70, 84), (92, 92, 108), (150, 150, 172)][i]
        for y in range(y0, y0 + 8):
            for x in range(cx - 4, cx + 5):
                c = capc
                if x == cx - 4 or y == y0:
                    c = mix(capc, (255, 255, 255), .25)
                if x == cx + 4 or y == y0 + 7:
                    c = mix(capc, (0, 0, 0), .45)
                if i >= 1 and y == y0 + 3:
                    c = mix(capc, (0, 0, 0), .55)
                if i >= 2 and y == y0 + 5:
                    c = mix(capc, (0, 0, 0), .55)
                if i == 3 and (x + y) % 2 == 0 and y0 + 1 <= y <= y0 + 6 and x in (cx - 2, cx + 2):
                    c = (200, 200, 220)
                px[(x, y)] = c
        if i >= 2:
            px[(cx + 2, y0 + 1)] = st['acc']
        # glass vial with liquid, level = dose
        level = [.45, .6, .75, .9][i]
        for y in range(y0 + 8, y0 + 32):
            for x in range(cx - 3, cx + 4):
                edge = x in (cx - 3, cx + 3)
                fill_top = y0 + 8 + int((1 - level) * 22)
                if edge:
                    c = (60, 66, 78)
                elif y >= fill_top:
                    c = mix(st['liquid'], (0, 0, 0), .25 + .25 * ((x - cx + 2) / 4.0))
                    if y == fill_top:
                        c = mix(st['liquid'], (255, 255, 255), .4)
                else:
                    c = (18, 20, 26)
                if x == cx - 2 and y < y0 + 30:
                    c = mix(c, (255, 255, 255), .35)
                px[(x, y)] = c
        # needle collar + tip
        for y in range(y0 + 32, y0 + 35):
            for x in range(cx - 2, cx + 3):
                px[(x, y)] = (88, 88, 100) if x < cx + 2 else (40, 40, 50)
        for y in range(y0 + 35, y0 + 38):
            px[(cx, y)] = (170, 176, 190)


def ecg_strip(px, st, key):
    bezel(px, EX0, EY0, EX1, EY1)
    mid = (EY0 + EY1) // 2 + 2
    pattern = [0, 0, 0, 0, 0, -1, -1, 0, 0, 1, -6, 4, 1, 0, 0, 0, -1, -2, -2, -1, 0, 0, 0, 0, 0, 0, 0, 0]
    trace = {}
    for x in range(EX0, EX1 + 1):
        trace[x] = mid + pattern[(x - EX0) % len(pattern)]
    for y in range(EY0, EY1 + 1):
        for x in range(EX0, EX1 + 1):
            if key == 'X':
                c = (5, 9, 13)
            elif key == 'K':
                c = (22, 15, 38)
            else:
                c = AMBER[0]
            px[(x, y)] = c
    prev = trace[EX0]
    for x in range(EX0, EX1 + 1):
        y1 = trace[x]
        for y in range(min(prev, y1), max(prev, y1) + 1):
            # older part of the sweep is dimmer, the newest beat is bright
            fresh = x > EX1 - 40
            px[(x, y)] = st['acc'] if fresh else st['acc_dim']
        prev = y1
    # sweep gap
    for y in range(EY0, EY1 + 1):
        for x in range(EX1 - 3, EX1 + 1):
            px[(x, y)] = (5, 9, 13) if key == 'X' else (22, 15, 38) if key == 'K' else AMBER[0]


# ----------------------------------------------------------------------------- compose
def compose(key, F, paths):
    st = STYLES[key]
    px = {}
    draw_housing(px, st)
    bezel(px, SX0, SY0, SX1, SY1)
    line = {}
    for name, (ax, ay), pts, on in paths:
        for k, p in enumerate(pts):
            if on or k % 3 != 2:
                line[p] = max(line.get(p, 0), 1 if on else 1)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if abs(dx) + abs(dy) <= 1:
                    line[(ax + dx, ay + dy)] = 2
    for y in range(SY0, SY1 + 1):
        for x in range(SX0, SX1 + 1):
            f = F.get((x, y))
            on_line = line.get((x, y), 0)
            if f is not None and f['imp']:
                on_line = 0
            px[(x, y)] = screen_pixel(key, x, y, f, on_line)
    glass_glare(px, SX0, SY0)
    ecg_strip(px, st, key)
    implant_bay(px, st)
    ampoule_rack(px, st)
    img = Image.new('RGB', (HW, HH), (0, 0, 0))
    pix = img.load()
    for (x, y), c in px.items():
        if 0 <= x < HW and 0 <= y < HH:
            pix[x, y] = cl(c)
    return img


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    F = build_fields()
    paths = leader_paths()
    imgs = {}
    for key in 'XKP':
        img = compose(key, F, paths)
        img.save(os.path.join(out, 'scanner_%s_1x.png' % key))
        img.resize((HW * 3, HH * 3), Image.NEAREST).save(os.path.join(out, 'scanner_%s_3x.png' % key))
        imgs[key] = img
    S, gap = 3, 18
    sheet = Image.new('RGB', (HW * S * 3 + gap * 4, HH * S + gap * 2), (14, 10, 22))
    for i, key in enumerate('XKP'):
        sheet.paste(imgs[key].resize((HW * S, HH * S), Image.NEAREST), (gap + i * (HW * S + gap), gap))
    sheet.save(os.path.join(out, 'scanner_probe_XKP.png'))
    print('ok')


if __name__ == '__main__':
    main()
