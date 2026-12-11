"""The warrior's cutscene: a drop falls in the dark, the parchment shows where it lands, and a picture grows out of the
spot. Each school's drop behaves like the school.

    python warrior_ink.py stills     key frames into out/warrior_ink_stills.png
    python warrior_ink.py            out/warrior_ink.mp4 (1280 x 720)
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
PROBE = r'C:\Projects\RagnarokFargoDLC\.claude\worktrees\warrior-style-probe-v3-971f82\art\warrior_style_probe\v3\src'
sys.path.append(PROBE)

import ink  # noqa: E402
from ink import W, H, B, XX, YY, INK, INK2, INK3, GOLD_HI, GOLD, GOLD_LO, CIN, CIN_HI, CIN_LO, CIN_DK  # noqa: E402
from lib import Canvas, Xf, render_figure, sweep, font, text_mask  # noqa: E402
import figures as F  # noqa: E402
import emblems as E  # noqa: E402
import scene as SC  # noqa: E402
from palettes import PARCH as P  # noqa: E402
import anim  # noqa: E402

A = np.array
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
FPS = 24
KEY = (255, 0, 255)
ID = Xf(1.0, 0, 0)
BLACK = np.zeros((H, W, 3), np.uint8) + A([6, 4, 3], np.uint8)


def layer(draw):
    cv = Canvas(W, H, KEY)
    draw(cv)
    alpha = np.where(np.all(cv.img == A(KEY, np.uint8), axis=2), 0, 255).astype(np.uint8)
    return np.dstack([cv.img.copy(), alpha])


def put(img, pic, mask=None):
    m = pic[..., 3] > 0
    if mask is not None:
        m &= mask
    img[m] = pic[..., :3][m]


def stroke(cv, pts, widths, colour, n=16):
    cv.put(cv.mask(sweep([A(p, float) for p in pts], widths, n)), colour)


def ground(cv, y, x0, x1, seed=0):
    """one dry brush stroke to stand on"""
    mid = (x0 + x1) / 2
    stroke(cv, [(x0, y + 1), (mid, y - 1), (x1, y)], [0.5, 3.6, 0.3], P['ink'])
    rng = np.random.default_rng(seed)
    for _ in range(26):
        x = rng.uniform(x0, x1 - 14)
        yy = y + rng.uniform(-3, 5)
        stroke(cv, [(x, yy), (x + rng.uniform(5, 16), yy + rng.uniform(-0.6, 0.6))], [0.5, 0.2], P['ink'], 4)
    stroke(cv, [(x0 + 12, y - 3.5), (mid, y - 4.5), (x1 - 20, y - 3)], [0.2, 0.7, 0.2], P['gold_lo'])


def words(cv, x, y, name, line, colour=None, anchor='la'):
    """Palatino without smoothing, as on the approved warrior sheets"""
    big, small = font('palab.ttf', 30), font('palab.ttf', 11)
    m = text_mask(W, H, (x, y), name, big, anchor)
    sh = text_mask(W, H, (x + 2, y + 2), name, big, anchor)
    cv.put(sh, P['ink'])
    cv.put(m, P['gold_hi'] if colour is None else colour)
    cv.put(m & (YY > y + (20 if anchor[1] == 'a' else 5)) & (B < 0.55), P['gold'] if colour is None else P['cin_lo'])
    width = int(big.getlength(name))
    x0 = x if anchor[0] == 'l' else x - width // 2
    stroke(cv, [(x0 - 2, y + 37), (x0 + width * 0.6, y + 35), (x0 + width + 8, y + 36)], [0.4, 2.0, 0.2], P['cin'])
    for i, part in enumerate(line.split('|') if line else []):
        s = text_mask(W, H, (x + 1, y + 44 + i * 13), part, small, anchor)
        cv.put(text_mask(W, H, (x + 2, y + 45 + i * 13), part, small, anchor), P['ink'])
        cv.put(s, A([226, 208, 166], np.uint8))


def spear(cv, tip, ang, L, broken=False):
    render_figure(cv, E.spear_parts(ID, tip, ang, L, broken=broken), P, light=(-1, -1), rim2=False)


def man(cv, pose, x, y, s, flip=False, sword=True):
    render_figure(cv, F.warrior(pose, Xf(s, x, y, flip=flip), sword=sword), P, light=(1, -1), rim2=False)


# ------------------------------------------------------------------ the pictures
def pic_warrior(cv):
    # a circle brushed in one turn, the bristles running dry towards the end
    rng = np.random.default_rng(4)
    ang = np.linspace(np.radians(-52), np.radians(272), 30)
    for k in range(15):
        off = (k - 7) * 0.85 + rng.uniform(-0.3, 0.3)
        end = 30 - int(abs(k - 7) * rng.uniform(0.2, 1.4)) - int(rng.integers(0, 5))
        pts = [(98 + np.cos(a) * (66 + off * (1 - i / 40)), 86 + np.sin(a) * (66 + off * (1 - i / 40))) for i, a in enumerate(ang[:end])]
        widths = [max(0.25, 1.15 - 0.9 * (i / 29.0)) for i in range(end)]
        stroke(cv, pts, widths, P['gold_dk'] if k not in (3, 4) else P['gold_lo'], 4)
    ground(cv, 160, 36, 190, 2)
    man(cv, F.pose_calm(), 102, 28, 1.32)
    words(cv, 194, 70, 'ВОИН', '')


def pic_sword(cv):
    # one stroke across the whole sheet, and what stood in its way
    stroke(cv, [(-12, 168), (70, 138), (165, 90), (250, 48), (336, 6)], [0.5, 9, 7, 3, 0.4], P['cin'], 20)
    stroke(cv, [(-12, 168), (70, 138), (165, 90), (250, 48), (336, 6)], [0.2, 3, 2.4, 1, 0.2], P['cin_hi'], 20)
    stroke(cv, [(10, 163), (90, 129), (200, 72), (300, 23)], [0.2, 0.9, 0.7, 0.2], P['gold_hi'], 20)
    for tip, ang, L in (((150, 52), 0.55, 44), ((204, 36), 0.9, 36), ((178, 130), 3.7, 40), ((150, 150), 3.45, 34)):
        spear(cv, tip, ang, L, broken=True)
    for tip, ang, L in (((112, 70), 1.25, 22), ((276, 56), 2.5, 22), ((198, 164), 4.1, 20)):
        spear(cv, tip, ang, L, broken=True)
    ground(cv, 166, 8, 130, 5)
    man(cv, F.pose_lunge(), 62, 76, 0.92)
    SC.sparks(cv, P, (150, 96), 20, 3, r=(3, 20))
    words(cv, 212, 112, 'МЕЧ', '')


def pic_water(cv):
    E.wave(cv, P, ID, [(-14, 190), (-8, 146), (6, 104), (28, 68), (60, 42), (98, 30), (136, 32), (164, 46), (178, 68),
                       (172, 88), (156, 94), (146, 86), (148, 74), (157, 70)],
           [56, 50, 43, 35, 28, 23, 19, 16, 13, 10, 7, 5, 2, 0], outer=-1, claws=(0.4, 0.93), nclaw=20, stripes=6)
    # rings on the water he stands on
    for i, (rx, col) in enumerate(((26, 'gold_hi'), (44, 'gold'), (66, 'gold_lo'))):
        a = np.linspace(0, 6.283, 40)
        pts = [(122 + np.cos(t) * rx, 160 + np.sin(t) * rx * 0.17) for t in a]
        stroke(cv, pts, [0.7] * len(pts), P[col], 3)
    man(cv, F.pose_stance(), 122, 62, 0.98)
    # two blows turned aside
    spear(cv, (176, 100), np.radians(214), 52)
    spear(cv, (66, 96), np.radians(-34), 46)
    SC.sparks(cv, P, (170, 100), 16, 7, r=(2, 13))
    SC.sparks(cv, P, (72, 98), 12, 9, r=(2, 10))
    words(cv, 208, 24, 'ВОДА', '')


def husk(cv, pose, x, y, s, flip=False):
    parts = F.warrior(pose, Xf(s, x, y, flip=flip), sword=False)
    m = np.zeros((H, W), bool)
    for p in parts:
        if not p.role.startswith('line'):
            m |= cv.mask(p.polys, p.thr)
    edge = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    cv.put(m & (B < 0.22), P['gold_lo'])
    cv.put(edge & (B < 0.75), P['gold'])


def pic_north(cv):
    ground(cv, 164, 20, 220, 8)
    husk(cv, F.pose_calm(), 36, 82, 0.8)
    husk(cv, F.pose_guard(), 210, 86, 0.76, flip=True)
    render_figure(cv, F.beast(Xf(0.72, 58, 76), 'grab'), P, light=(-1, -1))
    x = Xf(0.82, 146, 4, flip=True)
    render_figure(cv, F.warrior(F.pose_plunge(), x), P, light=(-1, -1), rim2=False)
    tip = x.pt((8.5, 98))
    SC.sparks(cv, P, tip, 18, 11, r=(2, 14))
    stroke(cv, [(188, -6), (170, 18), (158, 40)], [0.2, 1.2, 0.2], P['gold_lo'])
    stroke(cv, [(205, 2), (186, 30), (172, 54)], [0.2, 1.0, 0.2], P['gold_lo'])
    words(cv, 206, 24, 'СЕВЕР', '')


def pic_dragon(cv):
    E.seal(cv, P, 90, 82, 74, mode='gilt')
    ground(cv, 166, 18, 168, 12)
    man(cv, F.pose_guard(), 90, 108, 0.6)
    for tip, ang, L in (((60, 130), 0.28, 56), ((62, 148), 0.02, 56), ((120, 128), 2.86, 56), ((118, 148), 3.12, 56)):
        spear(cv, tip, ang, L)
        SC.sparks(cv, P, tip, 7, int(tip[0] + tip[1]), r=(2, 7), cols=[P['gold_hi'], P['cin_hi'], P['gold_hi']])
    words(cv, 170, 70, 'ДРАКОН', '', colour=P['cin_hi'])


def pic_end(cv):
    E.seal(cv, P, 160, 60, 30, mode='stamp')
    for y, size, text, colour in ((104, 18, 'Выбери один стиль.', P['gold_hi']),
                                  (126, 13, 'Сменить его потом нельзя.', anim.LIGHT),
                                  (150, 14, 'Свиток: клавиша K', P['gold_hi'])):
        face = font('palab.ttf', size)
        cv.put(text_mask(W, H, (161, y + 1), text, face, 'ma'), P['ink'])
        cv.put(text_mask(W, H, (160, y), text, face, 'ma'), colour)


PAGES = None


def build():
    global PAGES
    if PAGES is None:
        spots = {'warrior': (104, 92), 'sword': (128, 108), 'water': (122, 130), 'north': (150, 80), 'dragon': anim.DRAGON_AT}
        seeds = {'warrior': (1, (0.36, 0.5)), 'sword': (11, (0.45, 0.55)), 'water': (21, (0.42, 0.5)), 'north': (31, (0.5, 0.52)), 'dragon': (41, (0.35, 0.5))}
        PAGES = {k: (ink.paper(*seeds[k]), anim.layer(k, 0), spots[k]) for k in spots}
        PAGES['end'] = (ink.paper(51, (0.5, 0.45)), layer(pic_end), (160, 60))
    return PAGES


def alive(img, f, kind):
    """small motion while a picture holds"""
    d = Image.fromarray(img)
    dr = ImageDraw.Draw(d)
    rng = np.random.default_rng(3)
    for i in range(26):
        x0, y0, sp = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0.15, 0.6)
        if kind == 'dragon':
            x, y, c = x0 * 0.5 + 40 + np.sin(f / 9 + i) * 3, (y0 - f * sp * 2) % H, (CIN_HI, GOLD_HI, CIN)[i % 3]
        elif kind == 'water':
            x, y, c = (x0 + f * sp) % W, y0 * 0.5 + 18 + np.sin(f / 7 + i) * 4, (GOLD_HI, GOLD, GOLD_LO)[i % 3]
        else:
            x, y, c = (x0 - f * sp * 2) % W, (y0 + f * sp * 0.7) % H, (GOLD_LO, CIN_LO, GOLD)[i % 3]
        dr.rectangle((int(x), int(y), int(x) + (i % 5 == 0), int(y)), fill=tuple(int(v) for v in c))
    img[:] = np.asarray(d)


# ------------------------------------------------------------------ the film
def opening():
    """black; one drop; where it lands the sheet appears, and he with it"""
    page, pic, (cx, cy) = build()['warrior']
    d = ink.field(cx, cy, 3)
    for f in range(10):
        yield BLACK.copy()
    for f in range(18):
        img = BLACK.copy()
        glow = np.sqrt(((XX - cx) / 1.6) ** 2 + (YY - cy) ** 2)
        img[(glow < 10 + f * 2.4) & (B < 0.2 + f * 0.016)] = ink.PAPER[1]
        img[(glow < 5 + f * 1.4) & (B < 0.34 + f * 0.01)] = ink.PAPER[2]
        img[(glow < 3 + f * 0.6) & (B < 0.4)] = ink.PAPER[4]
        ink.drop(img, cx, cy, (f + 1) / 18, 7.0, body=A([70, 48, 26], np.uint8), rim=GOLD_HI, shine=A([255, 244, 210], np.uint8), start=6)
        yield img
    for f in range(48):
        img = BLACK.copy()
        wet = 24 + 24 * min(1.0, f / 3.0) + 262 * max(0.0, min(1.0, (f - 4) / 24.0)) ** 1.5   # the sheet shows where it is wet
        shown = d + (B - 0.5) * 14 < wet
        img[shown] = page[shown]
        img[(np.abs(d - wet) < 2.5) & (B < 0.7)] = GOLD_HI if f < 6 else GOLD_LO
        spot = 40 * (1 - np.exp(-f / 7.0))
        fade = max(0.0, min(1.0, (f - 14) / 30.0))              # the spot is drunk by the picture
        if fade < 1:
            under = img.copy()
            ink.blot(img, d, spot * (1 - fade * 0.55), seed=3, wet=max(0.0, 1 - f / 16))
            img[B < fade] = under[B < fade]
        light = img.copy()
        ink.splash(light, cx, cy, f, 3, ink.PAPER[6], 40, 1.5)
        dark = img.copy()
        ink.splash(dark, cx, cy, f, 3, INK, 40, 1.5)
        img = np.where(shown[..., None], dark, light)
        if f < 5:
            ring = np.sqrt(((XX - cx) / 1.4) ** 2 + (YY - cy) ** 2)
            img[(np.abs(ring - 14 - f * 11) < 1.6) & (B < 0.85 - f * 0.14)] = GOLD_HI
        if f > 12:
            ink.develop(img, anim.layer('warrior', f - 48 + anim.START['warrior']), d, (f - 10) * 7.5)
        if f > 34:
            alive(img, f, 'warrior')
        if f < 4:
            amp = 3 - f // 2
            img = np.roll(img, (amp if f % 2 else -amp, amp), (0, 1))
        yield img
    yield from play('warrior', anim.START['warrior'])


def still(kind, f=0):
    page, _, (cx, cy) = build()[kind]
    out = page.copy()
    if kind == 'warrior':
        ink.splash(out, cx, cy, 99, 3, INK, 40, 1.5)          # the first drop stays on this sheet
    put(out, anim.layer(kind, f))
    alive(out, f, kind)
    return anim.finish(kind, f, out)


def play(kind, start=0):
    for f in range(start, anim.LEN[kind]):
        yield still(kind, f)


# ------------------------------------------------------------------ five joins, each its own move
def incoming(kind, i, total):
    """the sheet being uncovered, already in motion: `i` counts the join's frames"""
    return still(kind, anim.START[kind] - total + i)


def carry(out, src, mask, dx, dy):
    """move the pixels under `mask` by whole art pixels"""
    ys, xs = np.nonzero(mask)
    ny, nx = ys + dy, xs + dx
    ok = (ny >= 0) & (ny < H) & (nx >= 0) & (nx < W)
    out[ny[ok], nx[ok]] = src[ys[ok], xs[ok]]


def cut_to_sword(old):
    """the blade: one line, a held blink, and the old sheet falls apart along it"""
    line = 170 - (XX + 10) * 0.49
    for f in range(4):
        im = Image.fromarray(old.copy())
        x = -10 + 345 * (f + 1) / 3
        d = ImageDraw.Draw(im)
        d.line([(-10, 170), (x, 170 - (x + 10) * 0.49)], fill=(240, 226, 190), width=2 if f < 3 else 1)
        yield np.asarray(im).copy()
    for f in range(5):
        two = np.zeros_like(old) + CIN
        two[old.astype(int).sum(axis=2) < 175] = INK
        two[np.abs(YY - line) < 1.6] = (255, 244, 214)
        yield two
    up = YY < line
    for f in range(30):
        n = int(round(200 * (f / 24.0) ** 2.3)) + min(f, 6)
        out = incoming('sword', 9 + f, 39)
        for mask, sx, sy in ((up, -1, -1), (~up, 1, 1)):
            part = old.copy()
            part[mask & (np.abs(YY - line) < 2.2)] = GOLD_HI
            carry(out, part, mask, sx * n // 2, sy * n)
        if f < 14:
            near = (np.abs(YY - line) < 1.2) & (B < 0.9 - f * 0.065)
            out[near] = CIN_HI
        yield out


def wave_to_water(old):
    """the water: one great wave goes through and leaves the next picture behind it"""

    def draw(cv):
        E.wave(cv, P, Xf(1.0, 0, 0), [(150, 214), (132, 170), (108, 128), (84, 92), (62, 62), (46, 38), (40, 18), (48, 4),
                                      (66, -4), (80, 4), (80, 18), (70, 22)],
               [74, 66, 56, 46, 36, 28, 21, 16, 11, 7, 3, 0], outer=1, claws=(0.35, 0.95), nclaw=22, stripes=7)

    crest = layer(draw)
    flow = ink.noise(3, 91, sx=11.0)
    rng = np.random.default_rng(6)
    for f in range(40):
        t = min(1.0, f / 36.0)
        x = int(round(330 - 640 * (t * t * (3 - 2 * t))))
        out = old.copy()
        edge = x + 108 + np.sin(YY / 17.0 + f / 3.0) * 10 + np.sin(YY / 6.0 - f / 2.0) * 3
        tail = edge + 96
        new = incoming('water', f, 40)
        out[XX >= tail] = new[XX >= tail]
        body = (XX >= edge) & (XX < tail)
        out[body] = INK
        out[body & (flow > 0.58)] = INK3
        out[body & (flow > 0.74) & (B < 0.7)] = GOLD_LO
        out[body & (flow > 0.84)] = GOLD
        out[(XX >= tail - 3) & (XX < tail)] = GOLD_HI
        out[(XX >= tail) & (XX < tail + 7) & (B < 0.45)] = GOLD
        moved = np.zeros_like(crest)
        carry(moved, crest, crest[..., 3] > 0, x, 0)
        put(out, moved)
        for i in range(70):
            px = int(x + 40 + rng.uniform(-36, 190))
            py = int(rng.uniform(0, H - 2))
            if 0 <= px < W - 2:
                out[py:py + 1 + (i % 3 == 0), px:px + 1 + (i % 7 == 0)] = GOLD_HI if i % 3 else A([255, 244, 214], np.uint8)
        yield out


def page_to_north(old):
    """the north: the sheet is turned over, and the next scene was lying under it"""
    paper_back = ink.paper(61, (0.5, 0.5)).astype(np.int16)
    light = np.clip(paper_back + 44, 0, 255).astype(np.uint8)
    plain = np.clip(paper_back + 24, 0, 255).astype(np.uint8)
    shade = np.clip(paper_back - 6, 0, 255).astype(np.uint8)
    bleed = (old[:, ::-1].astype(int).sum(axis=2) < 120) & (B < 0.2)       # the old ink shows through the sheet
    torn = (ink.noise(7, 62) - 0.5) * 9 + (ink.noise(2, 63) - 0.5) * 3
    for f in range(34):
        t = (f + 1) / 34.0
        e = t * t * (3 - 2 * t)
        fold = 384 - 520 * e + (YY - H) * -0.22 * (1 - e * 0.55)
        lifted = XX - fold                                   # right of the fold the old sheet is already up
        reach = np.clip((W - fold) * 0.9, 0, 138)
        out = old.copy()
        new = incoming('north', f, 34)
        out[lifted >= 0] = new[lifted >= 0]
        out[(lifted >= 0) & (lifted < 26) & (B < 0.8 - lifted / 34.0)] = INK              # shadow in the gutter
        free = reach + torn
        out[(lifted < 0) & (-lifted >= free) & (-lifted < free + 16) & (B < 0.62 - (-lifted - free) / 30.0)] = INK
        flap = (lifted < 0) & (-lifted < free) & (reach > 3)
        u = -lifted / np.maximum(free, 1)
        out[flap] = plain[flap]
        out[flap & (u + (B - 0.5) * 0.12 < 0.13)] = shade[flap & (u + (B - 0.5) * 0.12 < 0.13)]
        roll = flap & (np.abs(u - 0.34 + (B - 0.5) * 0.14) < 0.13)
        out[roll] = light[roll]
        out[flap & bleed] = INK3
        out[flap & (u < 0.035)] = INK3
        out[flap & (-lifted > free - 2.2)] = GOLD_LO
        out[flap & (-lifted > free - 1.0)] = INK
        out[(np.abs(lifted) < 1) & (reach > 3)] = INK
        yield out


def burn_to_dragon(old):
    """the dragon: the sheet catches and burns through to what was under it"""
    _, _, (cx, cy) = build()['dragon']
    d = np.minimum(np.minimum(ink.field(cx, cy, 71, 1.3), ink.field(262, 142, 72, 1.3) + 34), ink.field(236, 28, 73, 1.3) + 58)
    flicker = [ink.noise(5, 80 + i) for i in range(6)]
    sparks = []
    rng = np.random.default_rng(9)
    white, yellow, orange = A([255, 244, 206], np.uint8), A([255, 206, 84], np.uint8), A([255, 128, 34], np.uint8)
    for f in range(46):
        r = 3 + 205 * (f / 44.0) ** 1.45
        e = d + (flicker[f % 6] - 0.5) * 6
        out = old.copy()
        scorch = (e >= r + 3) & (e < r + 12)
        out[scorch & (B < 1.0 - (e - r - 3) / 9.0)] = INK3
        out[(e >= r) & (e < r + 4)] = INK
        new = incoming('dragon', f, 46)
        out[e < r] = new[e < r]
        out[(e >= r - 1.5) & (e < r + 0.8)] = yellow
        out[(e >= r - 3.5) & (e < r - 1.5)] = orange
        out[(e >= r - 6) & (e < r - 3.5) & (B < 0.7)] = CIN
        out[(e >= r - 9) & (e < r - 6) & (B < 0.4)] = CIN_DK
        out[(np.abs(e - r) < 1.2) & (flicker[(f + 3) % 6] > 0.68)] = white
        edge_y, edge_x = np.nonzero(np.abs(e - r) < 1.0)
        if len(edge_x):
            for i in rng.integers(0, len(edge_x), 9):
                sparks.append([edge_x[i], edge_y[i], rng.normal(0, 0.5), -rng.uniform(0.8, 2.4), 0, int(rng.integers(8, 22))])
        for s in sparks:
            s[0] += s[2] + np.sin(s[4] / 3.0) * 0.4
            s[1] += s[3]
            s[4] += 1
        sparks[:] = [s for s in sparks if s[4] < s[5] and 0 <= s[0] < W - 1 and 0 <= s[1] < H - 2]
        for x, y, _, _, age, life in sparks:
            c = white if age < 3 else yellow if age < life * 0.4 else orange if age < life * 0.75 else CIN_LO
            out[int(y):int(y) + 1 + (age < 4), int(x)] = c
        yield out


def gather_to_end(old):
    """the end: everything on the sheet is drawn into one seal"""
    page = build()['dragon'][0]
    pic = anim.layer('dragon', anim.LEN['dragon'] - 1)
    cy_, cx = anim.DRAGON_AT[1], anim.DRAGON_AT[0]
    end_page, end_pic, (ex, ey) = build()['end']
    rng = np.random.default_rng(12)
    sy, sx = np.nonzero(pic[..., 3] > 0)
    ty, tx = np.nonzero((end_pic[..., 3] > 0) & (np.sqrt((XX - ex) ** 2 + (YY - ey) ** 2) < 33))
    take = rng.choice(len(sx), min(7000, len(sx)), replace=False)
    sx, sy = sx[take], sy[take]
    order = np.argsort(np.arctan2(sy - sy.mean(), sx - sx.mean()))
    sx, sy = sx[order], sy[order]
    spots = np.argsort(np.arctan2(ty - ey, tx - ex))
    spots = spots[(np.arange(len(sx)) * len(spots)) // len(sx)]
    tx, ty = tx[spots], ty[spots]
    far = np.sqrt((sx - sx.mean()) ** 2 + (sy - sy.mean()) ** 2)
    delay = (1 - far / far.max()) * 12 + rng.uniform(0, 4, len(sx))
    start = pic[sy, sx, :3]
    final = end_pic[ty, tx, :3]
    seal_only = end_pic.copy()
    seal_only[(np.sqrt((XX - ex) ** 2 + (YY - ey) ** 2) >= 33)] = 0
    for f in range(40):
        out = page.copy()
        m = B < min(1.0, f / 26.0)
        out[m] = end_page[m]
        t = np.clip((f - delay) / 20.0, 0, 1)
        t = t * t * (3 - 2 * t)
        swirl = np.sin(t * np.pi) * 26
        ang = np.arctan2(sy - ey, sx - ex) + np.pi / 2
        x = np.clip(np.round(sx + (tx - sx) * t + np.cos(ang) * swirl), 0, W - 1).astype(int)
        y = np.clip(np.round(sy + (ty - sy) * t + np.sin(ang) * swirl), 0, H - 1).astype(int)
        out[y, x] = np.where((t > 0.8)[:, None], final, start)
        yield out
    stamped = end_page.copy()
    put(stamped, seal_only)
    words_only = end_pic.copy()
    words_only[(np.sqrt((XX - ex) ** 2 + (YY - ey) ** 2) < 33)] = 0
    for f in range(52):
        out = stamped.copy()
        put(out, words_only, B < min(1.0, max(0.0, (f - 4) / 12.0)))
        if f < 12:
            ring = np.sqrt((XX - ex) ** 2 + (YY - ey) ** 2)
            out[(np.abs(ring - 34 - f * 9) < 1.4) & (B < 0.9 - f * 0.07)] = GOLD_HI
        if f < 6:
            out = np.roll(out, (int(rng.integers(-4 + f // 2, 5 - f // 2)), int(rng.integers(-4 + f // 2, 5 - f // 2))), (0, 1))
        yield out
    last = out
    for f in range(16):
        out = last.copy()
        out[B < f / 15] = BLACK[0, 0]
        yield out


def film():
    last = None
    for last in opening():
        yield last
    for move, kind in ((cut_to_sword, 'sword'), (wave_to_water, 'water'), (page_to_north, 'north'), (burn_to_dragon, 'dragon')):
        for last in move(last):
            yield last
        for last in play(kind, anim.START[kind]):
            yield last
    yield from gather_to_end(last)


def main():
    os.makedirs(OUT, exist_ok=True)
    if 'stills' in sys.argv:
        pages = build()
        sheet = Image.new('RGB', (W * 4 + 8, H * 6 + 16), (255, 0, 255))
        for i, (page, pic, _) in enumerate(pages.values()):
            full = page.copy()
            put(full, pic)
            sheet.paste(Image.fromarray(full).resize((W * 2, H * 2), Image.NEAREST), (i % 2 * (W * 2 + 8), i // 2 * (H * 2 + 8)))
        sheet.save(os.path.join(OUT, 'warrior_ink_stills.png'))
        return
    mp4 = os.path.join(OUT, 'warrior_ink.mp4')
    pipe = subprocess.Popen(
        ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS),
         '-i', '-', '-vf', 'scale=%d:%d:flags=neighbor' % (W * 4, H * 4), '-c:v', 'libx264', '-preset', 'slow', '-crf', '16',
         '-pix_fmt', 'yuv420p', '-movflags', '+faststart', mp4], stdin=subprocess.PIPE)
    thumbs, n = [], 0
    for img in film():
        pipe.stdin.write(img.tobytes())
        if n % 9 == 4:
            thumbs.append((n, Image.fromarray(img.copy())))
        n += 1
    pipe.stdin.close()
    pipe.wait()
    cols = 6
    sheet = Image.new('RGB', (cols * 214, (len(thumbs) + cols - 1) // cols * 122), (255, 0, 255))
    for i, (at, t) in enumerate(thumbs):
        sheet.paste(t.resize((212, 120), Image.NEAREST), (i % cols * 214, i // cols * 122))
    sheet.save(os.path.join(OUT, 'warrior_ink_sheet.png'))
    print(n, 'frames', '%.1f s' % (n / FPS), '%.1f MB' % (os.path.getsize(mp4) / 1e6))


if __name__ == '__main__':
    main()
