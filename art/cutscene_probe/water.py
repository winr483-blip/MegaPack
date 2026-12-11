"""The Water: a stone bridge over a wide river at night, in slanting rain. A swordsman in a straw hat and cape walks
across; the lantern ahead dies and he stops and draws. An ambush: one drops from the dark above, one comes up from
behind the parapet, one runs at his back. Each turned aside. Then all three at once: the rain stops in the air, one
circle of the blade through three spears, lightning; one goes into the river, one over behind the parapet, one runs.
Last, the puddle.

The parapet hides everybody's feet, so no one is seen sliding. Layers are drawn at twice the screen size and the
camera crops them; the frame goes back onto a night palette with ordered dither.

    python water.py look.png [frames]
    python water.py                     out/water.mp4 (1920x1080, sound) and out/water.gif
"""
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
import gates as G  # noqa: E402
from gates import noise, ease, span, up, down, left, right, font, text_mask  # noqa: E402
import anim  # noqa: E402
from anim import F, Xf, blend  # noqa: E402
from lib import Canvas  # noqa: E402
from sword import lerp_stops, stretched, grid, band, rig_mask  # noqa: E402
from sword2 import shifted, spring  # noqa: E402

A = np.array
W, H, BAR, FPS = G.W, G.H, G.BAR, 24
LW, LH = 960, 540
N = 18 * FPS
OUT = G.OUT
SR = 44100

# ------------------------------------------------------------------ timing
GLOW1 = 54                                               # far lightning while he walks
WALK_END = 96
LAMP_OUT = 110                                           # the lantern ahead gutters and dies: he stops
DRAW = (116, 130)
TA, TB, TC = 150, 194, 238                               # from above, from behind the parapet, from behind his back
T3 = 280                                                 # all three at once
FREEZE = (T3, 292)
CUTF = 284
REL = FREEZE[1]
SHOT_D = 336
LOOKUP = TA - 6                                          # the hat comes up: water pours off the brim
EDGE = BAR + 26                                         # the puddle's far edge in the last shot

SHOTS = [(0, 100, (300, 300, 1.05), (356, 298, 1.12)),
         (100, 140, (420, 288, 1.66), (410, 288, 1.74)),
         (140, REL + 2, (400, 286, 1.42), (392, 288, 1.48)),
         (REL + 2, SHOT_D, (392, 288, 1.48), (430, 410, 1.18))]

# ------------------------------------------------------------------ palette: night, jade, wet stone, amber
PAL = A([(5, 8, 12), (8, 14, 20), (12, 22, 30), (18, 32, 42), (26, 44, 56), (36, 58, 70), (48, 74, 86), (64, 92, 102),
         (84, 112, 120), (108, 136, 142), (140, 164, 168), (180, 200, 202), (226, 236, 234),
         (22, 24, 28), (34, 36, 40), (50, 52, 56), (70, 72, 74), (96, 96, 96),
         (70, 40, 22), (124, 70, 30), (190, 118, 46), (240, 176, 84), (255, 222, 150),
         (14, 48, 50), (24, 82, 80), (46, 128, 118), (110, 196, 176), (200, 240, 228)], np.float32)
INK = (8, 12, 16)
FOG = A([44, 62, 72], np.float32)
STEEL, STEEL2 = (180, 200, 202), (226, 236, 234)
AMBER = A([255, 190, 100], np.float32)
JADE = [(8, 30, 32), (14, 48, 50), (24, 82, 80), (46, 128, 118), (110, 196, 176)]


def quantize(rgb, Bm):
    j = rgb + (Bm[..., None] - 0.5) * 16
    d = ((j[..., None, :] - PAL[None, None]) ** 2).sum(-1)
    return PAL[d.argmin(-1)].astype(np.uint8)


# ------------------------------------------------------------------ the place
DECK, PARA_TOP, FACE_BOT, WATER, FAR_BANK = 352, 326, 370, 470, 300
PIERS = (40, 330, 620, 910)
POLES = ((236, 0.0), (604, 1.7), (880, 3.1))             # lantern poles on the parapet: x, sway phase


def sky():
    yy, xx = grid(LH, LW)
    rgb = lerp_stops(yy / LH, [(0, (6, 10, 16)), (0.35, (14, 24, 34)), (0.55, (34, 50, 60)), (0.6, (46, 64, 72)), (1, (40, 56, 64))])
    cl = stretched(LH, LW, 30, 6, 3)
    rgb += ((cl - 0.5) * 30 * np.clip(1 - yy / 320, 0, 1))[..., None] * A([0.7, 0.9, 1.0])
    return rgb


def far_bank():
    rng = np.random.default_rng(5)
    im = Image.new('RGBA', (LW + 200, LH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = -20
    col = (30, 44, 54, 255)
    wins = []
    while x < LW + 200:
        w = int(rng.integers(40, 90))
        h = int(rng.integers(26, 70))
        base = FAR_BANK
        d.rectangle([x, base - h, x + w, base], fill=col)
        e = 10
        d.polygon([(x - e, base - h), (x + w + e, base - h), (x + w - 6, base - h - 16), (x + 6, base - h - 16)], fill=col)
        d.polygon([(x - e, base - h), (x - e - 4, base - h - 5), (x + 2, base - h - 2)], fill=col)
        d.polygon([(x + w + e, base - h), (x + w + e + 4, base - h - 5), (x + w - 2, base - h - 2)], fill=col)
        if rng.random() < 0.18:                          # a pagoda now and then
            px = x + w // 2
            for k in range(3):
                ww = 30 - k * 7
                yb = base - h - 16 - k * 22
                d.polygon([(px - ww - 6, yb), (px + ww + 6, yb), (px + ww - 4, yb - 10), (px - ww + 4, yb - 10)], fill=col)
                d.rectangle([px - ww + 6, yb - 22, px + ww - 6, yb - 10], fill=col)
        for _ in range(int(rng.integers(0, 3))):
            wins.append((x + int(rng.integers(6, max(7, w - 6))), base - int(rng.integers(8, max(9, h - 4)))))
        x += w + int(rng.integers(4, 30))
    a = np.asarray(im).astype(np.float32)
    rgb, m = a[..., :3], a[..., 3] > 0
    yy, _ = grid(LH, LW + 200)
    rgb = rgb + ((FAR_BANK - yy) / 260.0)[..., None] * A([8, 10, 12])  # the tops fade into the rain
    for wx, wy in wins:
        rgb[wy:wy + 3, wx:wx + 2] = A([200, 130, 60])
    return rgb[:, :LW], m[:, :LW], wins


def river():
    yy, xx = grid(LH, LW)
    rgb = lerp_stops((yy - FAR_BANK) / 240.0, [(0, (26, 40, 50)), (0.3, (14, 24, 32)), (1, (8, 14, 20))])
    streak = stretched(LH, LW, 40, 2, 9)
    rgb += ((streak > 0.62) * 14)[..., None] * A([0.8, 1.0, 1.0])
    return rgb, yy >= FAR_BANK


def stone_texture(h, w, seed):
    return noise(h, w, 6, seed) * 0.5 + noise(h, w, 2, seed + 1, 1) * 0.5


def bridge():
    """deck front and arches, then the parapet as its own layer (it goes in front of the people)"""
    yy, xx = grid(LH, LW)
    body = (yy >= DECK) & (yy < WATER + 4)
    for a, b in zip(PIERS[:-1], PIERS[1:]):              # arch openings
        cx, rx = (a + b) / 2, (b - a) / 2 - 34
        t = np.clip(1 - ((xx - cx) / rx) ** 2, 0, None)
        top = WATER - (WATER - FACE_BOT - 10) * np.sqrt(t)
        body &= ~((np.abs(xx - cx) < rx) & (yy > top) & (t > 0))
    tex = stone_texture(LH, LW, 31)
    rgb = A([40, 44, 48], np.float32) + ((tex - 0.5) * 26)[..., None]
    row = ((yy - DECK) // 13).astype(int)
    joint = ((yy - DECK) % 13 < 1) | (((xx + row * 17) % 34) < 1)
    rgb[joint] *= 0.6
    wet = stretched(LH, LW, 3, 18, 33) > 0.66                # rain running down the stone
    rgb[wet] = rgb[wet] * 0.7 + A([90, 110, 116]) * 0.3
    edge = body & ~down(body)
    rgb[edge] = A([20, 24, 28])
    arch_rim = body & ~up(body) & (yy > FACE_BOT)
    rgb[arch_rim] = A([84, 96, 100])
    para = (yy >= PARA_TOP) & (yy < FACE_BOT)
    for x in range(0, LW, 160):                              # posts a little taller than the wall
        para |= (xx >= x + 60) & (xx < x + 78) & (yy >= PARA_TOP - 8) & (yy < FACE_BOT)
    prgb = A([46, 50, 54], np.float32) + ((stone_texture(LH, LW, 41) - 0.5) * 28)[..., None]
    pj = ((yy - PARA_TOP) % 14 < 1) | ((xx % 46) < 1)
    prgb[pj] *= 0.62
    top = para & ~up(para)
    prgb[top] = A([150, 170, 174])                           # the wet coping catches the sky
    prgb[para & ~up(up(para)) & ~top] = A([92, 108, 112])
    return (rgb, body), (prgb, para)


def foreground():
    """eaves of a roof at the top left, dripping"""
    im = Image.new('RGBA', (LW, LH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(-10, -10), (330, -10), (300, 34), (240, 52), (0, 70)], fill=(6, 9, 12, 255))
    for i in range(14):
        x = 10 + i * 22
        y = 70 - (x / 330) * 30
        d.ellipse([x - 6, y - 8, x + 12, y + 4], fill=(6, 9, 12, 255))
    a = np.asarray(im)
    return a[..., :3].astype(np.float32), a[..., 3] > 0


class Layer:
    def __init__(self, depth, rgb, m):
        self.depth = depth
        self.im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), m * 255.0]).astype(np.uint8), 'RGBA')


def build():
    fr, fm, wins = far_bank()
    (br, bm), (pr, pm) = bridge()
    rr, rm = river()
    fg, fgm = foreground()
    S = dict(sky=Layer(0.15, sky(), np.ones((LH, LW), bool)), far=Layer(0.4, fr, fm), river=Layer(1.0, rr, rm),
             bridge=Layer(1.0, br, bm), para=Layer(1.0, pr, pm), fg=Layer(1.25, fg, fgm))
    S['wins'] = wins
    S['tex'] = stone_texture(LH, LW, 61)
    S['fog'] = stretched(LH, LW + 900, 50, 10, 77) * 0.7 + noise(LH, LW + 900, 30, 78) * 0.3
    return S


# ------------------------------------------------------------------ the camera
def shot(f):
    for a, b, s, e in SHOTS:
        if a <= f < b:
            t = ease(span(f, a, b))
            return tuple(s[k] + (e[k] - s[k]) * t for k in range(3))
    return SHOTS[-1][3]


def shake(f):
    for at, amp in ((TA, 2.5), (TB, 2.0), (TC, 2.0), (CUTF + 1, 4.0), (FREEZE[1], 3.0)):
        if at <= f < at + 8:
            a = amp * (1 - (f - at) / 8)
            return A([np.sin(f * 7.1) * a, np.cos(f * 5.3) * a])
    return A([0.0, 0.0])


def crop(depth, f):
    cx, cy, z = shot(f)
    s = shake(f)
    cx, cy = cx + s[0], cy + s[1]
    zl = 1 + (z - 1) * depth
    w, h = LW / zl, LH / zl
    x = LW / 2 + (cx - LW / 2) * depth - w / 2
    y = LH / 2 + (cy - LH / 2) * depth - h / 2
    return min(max(x, 0), LW - w), min(max(y, 0), LH - h), w, h


def to_screen(p, f, depth=1.0):
    x0, y0, w, h = crop(depth, f)
    return A([(p[0] - x0) * W / w, (p[1] - y0) * H / h]), W / w


def compose(layer, f):
    x0, y0, w, h = crop(layer.depth, f)
    out = np.asarray(layer.im.resize((W, H), Image.BOX, box=(x0, y0, x0 + w, y0 + h)))
    return out[..., :3].astype(np.float32), out[..., 3] > 110


# ------------------------------------------------------------------ lanterns and their light
def lantern(f, i):
    x, ph = POLES[i]
    top = A([x, PARA_TOP - 74.0])
    arm = top + A([16.0, 0.0])
    sway = np.sin(f * 0.09 + ph) * 0.22 + np.sin(f * 0.23 + ph) * 0.06
    body = arm + A([np.sin(sway), np.cos(sway)]) * 18
    return top, arm, body


def lamp(i, f):
    """the lantern ahead of him gutters and goes out"""
    if i != 1 or f < LAMP_OUT - 10:
        return 1.0
    if f < LAMP_OUT:
        return (0.25, 1.0, 0.6, 1.0, 0.1, 0.8, 0.0, 0.5, 0.0, 0.2)[f - LAMP_OUT + 10]
    return 0.0


def lantern_light(rgb, f, lit):
    yy, xx = G.YY, G.XX
    for i in range(len(POLES)):
        _, _, body = lantern(f, i)
        p, k = to_screen(body, f)
        d2 = (xx - p[0]) ** 2 + (yy - p[1]) ** 2
        r = 60 * k
        rgb += (np.exp(-d2 / (2 * (r * 0.35) ** 2)) * 0.55 + np.exp(-d2 / (2 * r ** 2)) * 0.22)[..., None] * AMBER * lit * lamp(i, f)
    return rgb


def draw_lanterns(img, f, lit):
    for i in range(len(POLES)):
        top, arm, body = lantern(f, i)
        base = A([top[0], PARA_TOP + 6.0])               # the post goes down into the parapet, behind the coping
        for a, b, wdt in ((base, top, 3), (top, arm, 2), (arm, body - A([0, 8.0]), 1)):
            pa, k = to_screen(a, f)
            pb, _ = to_screen(b, f)
            line(img, pa, pb, (14, 16, 20), max(1, int(round(wdt * k))))
        p, k = to_screen(body, f)
        rx, ry = 7 * k, 10 * k
        y0, y1 = int(p[1] - ry), int(p[1] + ry) + 1
        x0, x1 = int(p[0] - rx), int(p[0] + rx) + 1
        for y in range(max(y0, 0), min(y1, H)):
            for x in range(max(x0, 0), min(x1, W)):
                u, v = (x - p[0]) / rx, (y - p[1]) / ry
                if u * u + v * v <= 1:
                    rib = abs((v * 3) % 1 - 0.5) < 0.12
                    img[y, x] = (124, 70, 30) if rib else ((255, 222, 150) if u < 0.2 else (240, 176, 84))
                    if lit * lamp(i, f) < 0.5:
                        img[y, x] = (70, 40, 22) if lamp(i, f) > 0 or rib else (34, 26, 20)


def line(img, a, b, col, wdt=1):
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
    for t in np.linspace(0, 1, n + 1):
        x, y = a + (b - a) * t
        for dx in range(wdt):
            for dy in range(wdt):
                xi, yi = int(x) + dx - wdt // 2, int(y) + dy - wdt // 2
                if 0 <= xi < W and 0 <= yi < H:
                    img[yi, xi] = col


# ------------------------------------------------------------------ the swordsman
HERO = (338, 0.95)


def pose_wait(bow=0.0):
    J = dict(F.pose_calm())
    J['near_arm'] = [(3, 24), (9, 36), (14, 45)]
    J['near_arm_kw'] = dict(hand_dir=(1, 0.5), drop=(1, 7))
    J['sword'] = dict(K=A([14.0, 45.0]), ang=0.5, sori=0.08, tsuka=12, blade=42)
    J['saya'] = [(3, 47), (-30, 58)]
    if bow:
        J['head'] = tuple(A(J['head'], float) + A([1.5, 2.5]) * bow)
    return J


def pose_parry_hi():
    J = pose_wait()
    J.update(head=(3, 12), neck=(2, 19), chest=(2, 30))
    J['near_arm'] = [(3, 24), (13, 29), (21, 26)]
    J['sword'] = dict(K=A([21.0, 26.0]), ang=-1.2, sori=0.08, tsuka=12, blade=42)
    return J


def pose_parry_lo():
    J = pose_wait()
    J.update(head=(3, 13), neck=(2, 20), chest=(2, 31))
    J['near_arm'] = [(3, 24), (14, 35), (22, 42)]
    J['sword'] = dict(K=A([22.0, 42.0]), ang=1.0, sori=0.08, tsuka=12, blade=42)
    return J


def pose_guard_flat():
    J = pose_wait()
    J['near_arm'] = [(3, 24), (14, 32), (24, 36)]
    J['far_arm'] = [(-2, 24), (6, 32), (18, 37)]
    J['far_arm_kw'] = dict(hand_dir=(1, 0), drop=(-1, 7))
    J['sword'] = dict(K=A([24.0, 36.0]), ang=-0.12, sori=0.08, tsuka=12, blade=42)
    return J


def pose_low():
    J = pose_wait()
    J.update(head=(2, 15), neck=(1, 22), chest=(1, 33))
    J['near_arm'] = [(2, 27), (12, 40), (18, 48)]
    J['far_arm'] = [(-2, 27), (6, 40), (14, 49)]
    J['sword'] = dict(K=A([18.0, 48.0]), ang=0.95, sori=0.08, tsuka=12, blade=42)
    return J


def pose_follow():
    J = pose_wait()
    J.update(head=(2, 11), neck=(1, 18), chest=(1, 29))
    J['near_arm'] = [(3, 23), (10, 14), (14, 5)]
    J['far_arm'] = [(-2, 23), (4, 14), (12, 6)]
    J['sword'] = dict(K=A([14.0, 5.0]), ang=-2.3, sori=0.08, tsuka=12, blade=42)
    return J


CIRCLE = (FREEZE[0], FREEZE[0] + 9)                     # the blade goes once round, through the held rain
SPIN0, SPIN = -1.3, 5.3                                 # from point-up, forward and down through the spears, round


def circle_ang(t):
    return SPIN0 + SPIN * (t * t * (3 - 2 * t))


def circle_K(ang):
    return A([19.0 + 5 * np.cos(ang), 26.0 + 5 * np.sin(ang)])          # the hands stay high: the blade falls across the shafts


def pose_circle(t):
    J = pose_wait()
    ang = circle_ang(t)
    K = circle_K(ang)
    J.update(head=(2, 13), neck=(1, 20), chest=(1, 31))
    J['near_arm'] = [(3, 24), tuple((A([3.0, 24.0]) + K) / 2 + A([2.0, 3.0])), tuple(K)]
    J['far_arm'] = [(-2, 24), tuple((A([-2.0, 24.0]) + K) / 2 + A([0.0, 4.0])), tuple(K - A([np.cos(ang), np.sin(ang)]) * 3)]
    J['far_arm_kw'] = dict(hand_dir=(np.cos(ang), np.sin(ang)), drop=(-1, 7))
    J['sword'] = dict(K=K, ang=ang, sori=0.08, tsuka=12, blade=42)
    return J


def hero_x(f):
    t = span(f, 0, WALK_END)
    return 150 + (HERO[0] - 150) * (1 - (1 - t) ** 2)


def hero_m(L):
    """a layer point in the hero's own figure units (he stands still once fighting)"""
    return A([(L[0] - HERO[0]) / HERO[1], (L[1] - (DECK - 100 * HERO[1])) / HERO[1]])


def hero_layer(m):
    return A([HERO[0] + m[0] * HERO[1], DECK - 100 * HERO[1] + m[1] * HERO[1]])


MOUTH = A([4.0, 48.0])
HILT = A([16.0, 41.0])


def pose_sheathed():
    J = pose_wait()
    J['sword'] = dict(K=HILT.copy(), ang=2.74, sori=0.06, tsuka=13, blade=8, sheath=True)
    J['saya'] = [(4, 48), (-32, 62)]
    J['near_arm'] = [(3, 24), (6, 36), (7, 48)]
    J['near_arm_kw'] = dict(hand_dir=(0.2, 1), drop=(0, 6))
    J['far_arm'] = [(-2, 24), (-1, 36), (6, 47)]
    J['far_arm_kw'] = dict(hand_dir=(1, 0.2), drop=(-2, 6))
    J['head'] = (2.5, 14.5)
    return J


def pose_walk(f):
    J = pose_sheathed()
    ph = (hero_x(f) - 150) / 13.0 * np.pi
    moving = f < WALK_END - 2
    bob = -abs(np.sin(ph)) * 2.2 if moving else 0.0
    J = shifted(J, (1.5 if moving else 0.0, bob), knee=0.3)
    if moving:
        sw = np.sin(ph)
        J['near_arm'] = [J['near_arm'][0], tuple(A(J['near_arm'][1], float) + A([2 * sw, 0])), tuple(A(J['near_arm'][2], float) + A([5 * sw, -1 * abs(sw)]))]
        for leg, sg in (('near_leg', 1), ('far_leg', -1)):
            p = [A(q, float) for q in J[leg]]
            s_ = sw * sg
            for j in (2, 3):
                p[j] = p[j] + A([8 * s_, -3 * max(0, s_)])
            p[1] = p[1] + A([4 * s_, 0])
            J[leg] = [tuple(q) for q in p]
    return J


def pose_drawing(t):
    """hand to the hilt, the blade drawn out of the saya, then let fall to its low line"""
    if t < 0.35:
        J = pose_sheathed()
        k = ease(t / 0.35)
        J['near_arm'] = [(3, 24), tuple(A([6.0, 36.0]) + (A([11.0, 34.0]) - A([6.0, 36.0])) * k), tuple(A([7.0, 48.0]) + (HILT - A([7.0, 48.0])) * k)]
        return J
    if t < 0.75:
        J = pose_sheathed()
        k = ease((t - 0.35) / 0.4)
        K = HILT + (A([32.0, 35.0]) - HILT) * k
        J['near_arm'] = [(3, 24), tuple((A([3.0, 24.0]) + K) / 2 + A([2.0, 3.0])), tuple(K)]
        J['saya'] = [tuple(A([4.0, 48.0]) - A([3.0, -1.0]) * k), tuple(A([-32.0, 62.0]) - A([3.0, -1.0]) * k)]
        J['sword'] = dict(K=K, ang=float(np.arctan2(MOUTH[1] - K[1], MOUTH[0] - K[0])), sori=0.04, tsuka=12,
                          blade=max(0.0, float(np.linalg.norm(K - MOUTH)) - 2))
        return J
    out = pose_wait()
    out['near_arm'] = [(3, 24), (17, 29), (32, 35)]
    out['sword'] = dict(K=A([32.0, 35.0]), ang=float(np.arctan2(MOUTH[1] - 35, MOUTH[0] - 32)), sori=0.08, tsuka=12, blade=42)
    return blend(out, pose_wait(), ease((t - 0.75) / 0.25))


def contact(i, f, back=5.0):
    J, butt, tip, u = spear_points(i, f)
    if butt is None:
        return hero_m(hero_layer(A([20.0, 30.0])))
    return hero_m(to_layer(i, f, tip - u * back))


PARRY = {0: dict(T=TA, K=A([12.0, 16.0]), push=A([-1.0, -3.0]), head=(2, 12), chest=(1, 30),
                 far=[(-2, 24), (4, 20), (10, 17)]),
         1: dict(T=TB, K=A([17.0, 33.0]), push=A([2.0, 5.0]), head=(3, 13), chest=(2, 31),
                 far=[(-2, 24), (6, 34), (14, 35)]),
         2: dict(T=TC, K=A([-5.0, 22.0]), push=A([-2.0, 3.0]), head=(-0.5, 12.8), chest=(0, 30),
                 far=[(-2, 24), (6, 30), (12, 28)])}


def parry_pose(i, f, k_push):
    P = PARRY[i]
    J = pose_wait()
    J.update(head=P['head'], neck=(1, 19), chest=P['chest'])
    K = P['K'] + P['push'] * k_push
    C = contact(i, max(f, P['T']))
    d = C - K
    elbow = (A([3.0, 24.0]) + K) / 2 + (A([2.0, 3.0]) if i != 2 else A([0.0, 4.0]))
    J['near_arm'] = [(3, 24), tuple(elbow), tuple(K)]
    J['far_arm'] = P['far']
    J['far_arm_kw'] = dict(hand_dir=(1, -0.3), drop=(-1, 7), fist=(i != 2))
    J['sword'] = dict(K=K, ang=float(np.arctan2(d[1], d[0])), sori=0.06, tsuka=12, blade=42)
    return J


def parry(i, f, before, after):
    T = PARRY[i]['T']
    if f < T:                                            # the blade goes out to meet the point as it comes
        return blend(before, parry_pose(i, T, 0.0), ease(span(f, T - 5, T)))
    if f < T + 9:                                        # in contact: it rides the spear off its line
        return parry_pose(i, f, ease(span(f, T, T + 7)))
    return blend(parry_pose(i, T + 9, 1.0), after, ease(span(f, T + 9, T + 18)))


def pose_ready(f):
    """between the attacks: low blade, but the point drifts after whoever is moving, and the head listens behind"""
    J = pose_wait()
    k = ease(span(f, DRAW[1], DRAW[1] + 10))
    sw = dict(J['sword'])
    sw['ang'] = 0.5 + (0.08 * np.sin(f * 0.09) + 0.05 * np.sin(f * 0.23 + 1)) * k
    J['sword'] = sw
    back = ease(span(f, TC - 22, TC - 12)) * (1 - ease(span(f, TC + 8, TC + 20)))
    J['head'] = tuple(A(J['head'], float) + A([-1.5 * back, 0.8 * back]))
    return shifted(J, (np.sin(f * 0.06) * 0.8 * k, 0.6 * k * (1 + np.sin(f * 0.13)) / 2))


def hero_body(f):
    if f < WALK_END:
        return pose_walk(f)
    if f < DRAW[0]:
        return shifted(pose_sheathed(), (spring(f - WALK_END, 1.2, 10, 4), 0))
    if f < DRAW[1]:
        return pose_drawing(span(f, *DRAW))
    for i in range(3):
        T = PARRY[i]['T']
        if T - 6 <= f < T + 20:
            return parry(i, f, pose_ready(f), pose_ready(f))
    if f < T3 - 9:
        return pose_ready(f)
    if f < CIRCLE[0]:                                    # the blade comes up, point to the sky, as the three come in
        return blend(pose_ready(f), pose_circle(0.0), ease(span(f, T3 - 9, T3 - 1)))
    if f < CIRCLE[1]:                                    # inside the stopped moment: one full turn of the blade
        return pose_circle(span(f, *CIRCLE))
    end = pose_circle(1.0)
    if f < FREEZE[1] + 12:
        return shifted(end, (spring(f - CIRCLE[1], 1.5, 9, 4), 0))
    return blend(end, pose_wait(bow=0.4), ease(span(f, FREEZE[1] + 12, FREEZE[1] + 34)))


def hero_pose(f):
    keys = [DRAW[0] - 1, DRAW[1] + 1] + [PARRY[i]['T'] for i in range(3)]
    on_ones = any(abs(f - k) <= 5 for k in keys) or FREEZE[0] - 2 <= f <= FREEZE[1] + 6
    g = f if on_ones else f - f % 2
    J = hero_body(g)
    old = hero_body(g - 3)
    d = A(J['chest'], float) - A(old['chest'], float)
    o = shifted(old, d) if d.any() else old
    J = dict(J)
    for k in ('hair', 'cloak_s'):
        if k in o:
            J[k] = o[k]
    J.pop('ribbons', None)
    if 'hair' in J:
        J['hair'] = [tuple(A(p, float)) for p in J['hair'][:2]]
    frozen = FREEZE[0] <= g < FREEZE[1]
    return anim.alive_pose(J, (FREEZE[0] if frozen else g) / 4.0, 0.0 if frozen else 0.5)


def hero_X(f):
    p, k = to_screen((hero_x(f), DECK), f)
    s = HERO[1] * k
    return Xf(s, p[0], p[1] - 100 * s), k


def colour_figure(img, J, X, ramp, lit_from='left'):
    parts = F.warrior(J, X)
    cv = Canvas(W, H, (255, 0, 255))
    owner = np.zeros((H, W), np.int8)
    folds = np.zeros((H, W), bool)
    first = len(J.get('cloak_s', [])) + (len(J.get('ribbons', [])) if J.get('use_ribbons') else 0)
    m = np.zeros((H, W), bool)
    cx, cy = (int(v) for v in X.pt(A(J['chest'], float) * 0.6 + A(J['waist'], float) * 0.4))
    torso = False
    for i, p in enumerate(parts):
        mk = cv.mask(p.polys)
        if not torso and p.role == 'body' and not p.sep and 0 <= cy < H and 0 <= cx < W and mk[cy, cx] and mk.sum() > 30:
            owner[mk] = 2
            torso = True
        elif p.role == 'line_gold':
            owner[mk] = 3
        elif p.role.startswith('line'):
            folds |= mk & (owner == 2)
        elif i < first or p.role == 'sleeve':
            owner[mk] = 2
        elif p.role == 'gold':
            owner[mk] = 3
        else:
            owner[mk] = 1
            folds &= ~mk
        m |= mk
    sh = left if lit_from == 'left' else right
    inside = m & sh(m) & up(m)
    R = (owner == 2) & inside
    img[R] = ramp[1]
    img[R & ~sh(sh(sh(sh(R)))) & (G.BS < 0.6)] = ramp[2]
    img[R & ~sh(sh(sh(R)))] = ramp[2]
    img[R & ~sh(sh(R))] = ramp[3]
    img[R & (~sh(R) | ~up(R))] = ramp[4]
    img[R & ~(right if lit_from == 'left' else left)(R)] = ramp[0]
    img[folds & R] = ramp[0]
    img[(owner == 3) & m] = (226, 236, 234)


def silhouette(img, m, fog=0.0, rim_left=1.0, lit=1.0):
    ink = A(INK, np.float32) * (1 - fog) + FOG * fog
    img[m] = ink.astype(np.uint8)
    top = m & ~up(m)
    img[top] = (A([108, 136, 142]) * (1 - fog) + FOG * fog * 1.2).astype(np.uint8)
    if rim_left > 0 and lit > 0.5:
        img[m & ~left(m)] = (A([240, 176, 84]) * (1 - fog) + FOG * fog).astype(np.uint8)
        img[m & ~left(left(m)) & left(m) & (G.BS < 0.5 * rim_left)] = (A([124, 70, 30]) * (1 - fog) + FOG * fog).astype(np.uint8)


def blade(img, X, sw, wet=True):
    if sw.get('sheath') or sw.get('blade', 0) < 1:
        return None
    u = A([np.cos(sw['ang']), np.sin(sw['ang'])])
    K = A(sw['K'], float)
    q = None
    for i in range(int(sw['blade'])):
        q = X.pt(K + u * (6 + i))
        if 0 <= int(q[0]) < W and 0 <= int(q[1]) < H:
            img[int(q[1]), int(q[0])] = STEEL2 if i % 9 == 4 else STEEL
    return q


def drips(img, f, tip, k):
    """water running off the blade point"""
    if tip is None or FREEZE[0] <= f < FREEZE[1]:
        return
    for j in range(4):
        born = f - ((f + j * 7) % 28)
        age = f - born
        y = tip[1] + 0.5 * 0.22 * age * age * k * 2
        x = tip[0] + age * 0.1
        if 0 <= int(x) < W and 0 <= int(y) < H and age < 22:
            img[int(y), int(x)] = STEEL
            if int(y) - 1 >= 0:
                img[int(y) - 1, int(x)] = (140, 164, 168)


# ------------------------------------------------------------------ the swordsman's own things: a straw hat and a straw cape
STRAW = [(46, 40, 24), (78, 66, 38), (112, 94, 54), (150, 126, 74), (196, 170, 108)]


def rot(p, c, a):
    d = A(p, float) - c
    return c + A([d[0] * np.cos(a) - d[1] * np.sin(a), d[0] * np.sin(a) + d[1] * np.cos(a)])


def hat_tilt(f):
    if f < LOOKUP:
        return 0.3
    if f < FREEZE[1] + 24:
        return 0.04 + 0.26 * (1 - ease(span(f, LOOKUP, LOOKUP + 8))) + spring(f - LOOKUP - 8, -0.05, 10, 4)
    return 0.04 + 0.12 * ease(span(f, FREEZE[1] + 24, FREEZE[1] + 44))


HAT = [(-19, -1), (-10, -6), (-1, -14), (8, -7), (21, -3), (12, -1), (0, -2), (-12, 0)]


def hat_pts(J, tilt):
    h = A(J['head'], float)
    return [rot(h + A(p, float), h, tilt) for p in HAT]


def fill_poly(pts):
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon([tuple(p) for p in pts], fill=255)
    return np.asarray(m) > 0


def draw_hat(img, J, X, tilt, fog_=0.0):
    pts = hat_pts(J, tilt)
    m = fill_poly([X.pt(p) for p in pts])
    if not m.any():
        return pts
    apex = X.pt(pts[2])
    ang = np.arctan2(G.YY - apex[1], G.XX - apex[0])
    weave = (np.floor(ang * 14) % 2 == 0)
    img[m] = STRAW[2]
    img[m & weave] = STRAW[1]
    img[m & ~up(m)] = (140, 164, 168)                   # rain sheen on the crown
    img[m & ~left(m)] = (240, 176, 84)                  # the lantern behind him
    img[m & ~down(m)] = STRAW[0]
    img[m & ~right(m)] = STRAW[0]
    return pts


def rim_drips(img, J, X, f, tilt, k):
    pts = hat_pts(J, tilt)
    if FREEZE[0] <= f < FREEZE[1]:
        f = FREEZE[0]
    pour = 1.0 if LOOKUP <= f < LOOKUP + 16 else 0.0
    for j, p in enumerate((pts[0], pts[7], pts[4], pts[5])):
        q = X.pt(p)
        n = 2 + (3 if (pour and j < 2) else 0)
        for d in range(n):
            age = (f * (2 if pour else 1) + d * 5 + j * 3) % 14
            y = q[1] + 0.5 * 0.5 * age * age * k
            if 0 <= int(q[0]) < W and 0 <= int(y) < H:
                img[int(y), int(q[0])] = STEEL
                if pour and j < 2 and int(y) - 1 >= 0:
                    img[int(y) - 1, int(q[0])] = (140, 164, 168)


def cape_anchor(J):
    nk, ch, wa = (A(J[k], float) for k in ('neck', 'chest', 'waist'))
    path = [nk + A([5, 2]), nk + A([1, -1]), nk + A([-4, 0]), ch + A([-9, -5]), ch + A([-12, 1]), wa + A([-11, 0])]
    out = []
    for a, b in zip(path[:-1], path[1:]):
        for t in np.linspace(0, 1, 6, endpoint=False):
            out.append(a + (b - a) * t)
    return out


def cape_strands(J, f, wind):
    anchors = cape_anchor(J)
    out = []
    for i, a in enumerate(anchors):
        front = i < 6
        L = (14 + (i % 3) * 2) if front else (30 + (i % 4) * 4 + min(i, 18) * 0.6)
        sway = np.sin(f * 0.18 + i * 0.7) * 1.4 * wind - 2.0 * wind
        mid = a + A([sway * 0.4 - (0 if front else 1.5), L * 0.5])
        end = a + A([sway - (0 if front else 3), L])
        out.append((i, front, a, mid, end))
    return out


def draw_cape(img, J, X, f, k, wind, part, lit=True):
    """part='back': the straw mass hanging behind; 'over': the short layer over the shoulders"""
    wd = max(1, int(round(1.5 * k)))
    for i, front, a, mid, end in cape_strands(J, f, wind):
        if (part == 'over') != front and not (part == 'over' and i % 4 == 0):
            continue
        col = STRAW[1 + (i * 7) % 3]
        pa, pm, pe = X.pt(a), X.pt(mid), X.pt(end)
        line(img, pa, pm, col, wd)
        line(img, pm, pe, STRAW[(i * 5) % 3], wd)
        if lit and i % 3 == 0:
            line(img, pm, pe, (240, 176, 84), 1)
    if part == 'over':                                   # the collar where the straw is tied
        an = cape_anchor(J)
        for a, b in zip(an[:-1], an[1:12]):
            line(img, X.pt(a), X.pt(b), STRAW[0], wd + 1)


def draw_hero(img, J, X, f, k, tilt, wind=0.5):
    draw_cape(img, J, X, f, k, wind, 'back')
    m = rig_mask(F.warrior(J, X))
    silhouette(img, m, 0.0, rim_left=1.0)
    colour_figure(img, J, X, JADE)
    draw_cape(img, J, X, f, k, wind, 'over')
    tip = blade(img, X, J['sword'])
    draw_hat(img, J, X, tilt)
    rim_drips(img, J, X, f, tilt, k)
    return tip


# ------------------------------------------------------------------ the killers: one from above, one from behind the parapet, one from behind him
ATT = [dict(face=-1, s=0.9, L=96), dict(face=-1, s=0.9, L=96), dict(face=1, s=0.9, L=96)]
TARGET = [A([12.0, 4.0]), A([22.0, 44.0]), A([-12.0, 36.0])]   # the hat, the belly, the back (hero units)
AIM = [0.8, -0.04, 0.02]                                 # how each spear comes in (their units, + is down)
REAR = [A([13.0, 9.0]), A([6.0, 48.0]), A([6.0, 48.0])]   # the one from above holds it high, two-handed, point down
HIDE = 440                                               # where the second one has been crouching


def place(i):
    """where he has to be for his point to arrive exactly at its target; the two on the stones keep their feet on
    the deck and tilt the spear to reach it"""
    S = ATT[i]
    t = hero_layer(TARGET[i])
    if i:
        rear_y = DECK - 100 * S['s'] + REAR[i][1] * S['s']
        AIM[i] = float(np.arcsin(np.clip((t[1] - rear_y) / (S['L'] * S['s']), -1, 1)))
    u = A([np.cos(AIM[i]), np.sin(AIM[i])])
    off = REAR[i] + u * S['L']
    if i:
        return A([t[0] - S['face'] * off[0] * S['s'], float(DECK)])
    return A([t[0] - S['face'] * off[0] * S['s'], t[1] - off[1] * S['s'] + 100 * S['s']])


STRIKE = [place(i) for i in range(3)]


def ninja():
    J = dict(F.pose_calm())
    for k in ('sword', 'saya', 'ribbons', 'cloak_s', 'cloak', 'cloak_folds'):
        J.pop(k, None)
    J['flare_near'] = J['flare_far'] = 9
    return J


def crouch(J, k):
    J = shifted(J, (2.0 * k, 14.0 * k), knee=0.55)
    return J


def airborne(J, k):
    tuck = dict(near_leg=[(4, 61), (17, 63), (13, 80), (19, 82)], far_leg=[(-2, 60), (-13, 69), (-24, 74), (-29, 69)])
    J = dict(J)
    for leg in ('near_leg', 'far_leg'):
        a, b = np.asarray(J[leg], float), np.asarray(tuck[leg], float)
        J[leg] = [tuple(q) for q in a + (b - a) * k]
    return J


def lunge(J, k):
    J = shifted(J, (6.0 * k, 3.0 * k), knee=0.3)
    for leg, d in (('near_leg', 9.0), ('far_leg', -9.0)):
        p = [A(q, float) for q in J[leg]]
        p[1] = p[1] + A([d * 0.5 * k, 0])
        p[2] = p[2] + A([d * k, 0])
        p[3] = p[3] + A([d * k, 0])
        J[leg] = [tuple(q) for q in p]
    return J


def running_legs(J, ph):
    J = shifted(J, (6.0, 2.0 - abs(np.sin(ph)) * 5.0), knee=0.3)
    J['head'] = tuple(A(J['head'], float) + A([2.0, 1.5 + abs(np.cos(ph)) * 1.0]))
    for leg, sg in (('near_leg', 1), ('far_leg', -1)):
        p = [A(q, float) for q in J[leg]]
        s_ = np.sin(ph) * sg
        p[1] = p[1] + A([9 * s_, -13 * max(0, s_)])
        p[2] = p[2] + A([14 * s_, -12 * max(0, s_) + 4 * max(0, -s_)])
        p[3] = p[3] + A([16 * s_, -10 * max(0, s_)])
        J[leg] = [tuple(q) for q in p]
    return J


def shoulders(J):
    nk = A(J['neck'], float)
    ch = A(J['chest'], float)
    d = (ch - nk) / (np.linalg.norm(ch - nk) + 1e-6)
    return nk + d * 5 + A([-d[1], d[0]]) * -3, nk + d * 5 + A([-d[1], d[0]]) * 2   # near, far


def arm_ik(s, w, L1=13.0, L2=11.5):
    """shoulder to hand; the elbow hangs down; a stretched arm is allowed to stretch a little, never to let go"""
    s, w = A(s, float), A(w, float)
    d = w - s
    D = float(np.linalg.norm(d)) + 1e-6
    if D > L1 + L2:
        L1, L2 = L1 * D / (L1 + L2) * 1.001, L2 * D / (L1 + L2) * 1.001
    D = max(D, abs(L1 - L2) + 0.5)
    a = (L1 * L1 - L2 * L2 + D * D) / (2 * D)
    h = np.sqrt(max(L1 * L1 - a * a, 0.0))
    base = s + d / D * a
    n = A([-d[1], d[0]]) / D
    e1, e2 = base + n * h, base - n * h
    e = e1 if e1[1] > e2[1] else e2
    return [tuple(s), tuple(e), tuple(w)]


def rotJ(J, a):
    if abs(a) < 1e-4:
        return J
    c = A(J['pelvis'], float)
    J = dict(J)
    R = lambda p: tuple(rot(p, c, a))
    for k in ('head', 'neck', 'chest', 'waist', 'pelvis'):
        J[k] = R(J[k])
    for k in ('near_leg', 'far_leg', 'near_arm', 'far_arm', 'hair'):
        if J.get(k) is not None:
            J[k] = [R(p) for p in J[k]]
    return J


def with_spear(J, rear, ang):
    u = A([np.cos(ang), np.sin(ang)])
    front = rear + u * 14
    J['near_arm'] = [(3, 24), tuple((A([3.0, 24.0]) + front) / 2 + A([0, 3.0])), tuple(front)]
    J['far_arm'] = [(-2, 24), tuple((A([-2.0, 24.0]) + rear) / 2 + A([-1, 3.0])), tuple(rear)]
    J['near_arm_kw'] = dict(hand_dir=tuple(u), drop=(-2, 6))
    J['far_arm_kw'] = dict(hand_dir=tuple(u), drop=(-2, 6))
    return J


def empty_hands(J, up_=1.0):
    """let go: the hands fly up, open"""
    sn, sf = shoulders(J)
    J['near_arm'] = [tuple(sn), None, tuple(sn + A([9.0, 8.0 - 20.0 * up_]))]
    J['far_arm'] = [tuple(sf), None, tuple(sf + A([4.0, 10.0 - 18.0 * up_]))]
    J['open_hands'] = True
    return J


def menace(J, f, i, x, ang, age):
    """not standing still: low, edging sideways a step at a time, the point never quiet"""
    if age < 0:
        return J, x, ang
    k = min(1.0, age / 6.0)
    sway = np.sin(age * 0.11 + i * 2.0)                  # where along his little arc he is
    dx = sway * 10 * k
    ph = dx / 10 * np.pi * 1.5
    J = shifted(J, (1.5 * k, (5 + 1.5 * abs(np.sin(ph))) * k), knee=0.5)
    for leg, sg in (('near_leg', 1), ('far_leg', -1)):
        p = [A(q, float) for q in J[leg]]
        s_ = np.sin(ph) * sg * k
        p[2] = p[2] + A([5 * s_, -2 * max(0, s_)])
        p[3] = p[3] + A([5 * s_, -2 * max(0, s_)])
        J[leg] = [tuple(q) for q in p]
    return J, x + dx, ang + (np.sin(age * 0.31 + i) * 0.05 + np.sin(age * 0.73 + i * 3) * 0.02) * k


def kick_of(f, T):
    return ease(span(f, T, T + 3)) * (1 - ease(span(f, T + 6, T + 16)))


STRIKES = {0: (TA, T3), 1: (TB, T3), 2: (TC, T3)}


def drive(i, f):
    """(pull back along the shaft, body lean): drawn back, then driven; between attacks, feints"""
    pull = lean = 0.0
    busy = False
    for T in STRIKES[i]:
        if T - 11 <= f < T + 14:
            busy = True
            k1 = ease(span(f, T - 11, T - 3))
            k2 = ease(span(f, T - 3, T))
            k3 = ease(span(f, T + 3, T + 14))
            pull = 11 * k1 * (1 - k2)
            lean = -4 * k1 * (1 - k2) + 5 * k2 * (1 - k3)
    if not busy and STRIKES[i][0] + 26 < f < T3 - 12:
        fe = max(0.0, np.sin(f * 0.19 + i * 1.7)) ** 5    # a short jab and back, now and then
        back = max(0.0, np.sin(f * 0.19 + i * 1.7 - 1.0)) ** 5
        pull += -5 * fe + 3 * back
        lean += 2 * fe - 1 * back
    return pull, lean


def body_turn(i, f):
    """(rotation of the body, rotation of what is in his hands)"""
    if i == 0:
        if TA - 22 <= f <= TA:
            return 0.35 * (1 - ease(span(f, TA - 8, TA))), 0.0          # diving, then square for the stab
        if TA < f < TA + 9:
            r = -0.75 * np.sin(np.pi * span(f, TA, TA + 9))              # thrown over backwards in the air
            return r, 0.0
        if T3 - 10 <= f <= T3:
            return 0.3 * np.sin(np.pi * span(f, T3 - 10, T3)), 0.0
        if f >= REL:
            r = -0.32 * (f - REL)
            return r, r
    if i in (1, 2):
        T = STRIKES[i][0]
        if T <= f < T + 16:
            return -0.25 * kick_of(f, T), 0.0
        if f >= REL:
            t = f - REL
            if i == 1:
                r = -1.0 * ease(span(t, 1, 12))
            else:
                r = -0.35 * ease(span(t, 0, 4)) * (1 - ease(span(t, 7, 13)))
            return r, r if t < 3 else 0.0
    return 0.0, 0.0


def state(i, f):
    st = state_base(i, f)
    if st is None:
        return None
    g = FREEZE[0] if FREEZE[0] <= f < FREEZE[1] else f
    J, rear, ang = st['J'], A(st['rear'], float), float(st['ang'])
    pull, lean = drive(i, g) if st['held'] else (0.0, 0.0)
    br, sr = body_turn(i, g)
    if lean:
        J = shifted(J, (lean, abs(lean) * 0.3), knee=0.4)
    J = rotJ(J, br)
    if sr:
        rear = rot(rear, A(J['pelvis'], float), sr)
        ang += sr
    u = A([np.cos(ang), np.sin(ang)])
    rear = rear - u * pull
    J = dict(J)
    sn, sf = shoulders(J)
    if st['held'] and not J.get('open_hands'):
        J['near_arm'] = arm_ik(sn, rear + u * (14 + max(pull, 0.0) * 0.7))
        J['far_arm'] = arm_ik(sf, rear)
        J['near_arm_kw'] = dict(hand_dir=tuple(u), drop=(-2, 5))
        J['far_arm_kw'] = dict(hand_dir=tuple(u), drop=(-2, 5))
    else:
        J['near_arm'] = arm_ik(sn, A(J['near_arm'][2], float))
        J['far_arm'] = arm_ik(sf, A(J['far_arm'][2], float))
        J['near_arm_kw'] = dict(hand_dir=(0.3, -1), drop=(-1, 5), fist=False)
        J['far_arm_kw'] = dict(hand_dir=(0.3, -1), drop=(-1, 5), fist=False)
    st.update(J=J, rear=rear, ang=ang)
    return st


def state_base(i, f):
    """x, feet y, pose, rear hand, spear angle, holding?, seen?, in front of the parapet?, facing"""
    S = ATT[i]
    sx, sy = STRIKE[i]
    face = S['face']
    J = ninja()
    rear, ang = REAR[i].copy(), AIM[i]
    held, seen, front = f < REL + 3, True, False
    dash = False
    if FREEZE[0] <= f < FREEZE[1]:
        f = FREEZE[0]
    if i == 0:
        land_x = sx + 136
        if f < TA - 22:
            return None
        if f <= TA:                                      # dropping out of the dark above, point first
            t = span(f, TA - 22, TA)
            x, y = 640 + (sx - 640) * t, -50 + (sy + 50) * t ** 1.6
            J = airborne(J, 1 - 0.5 * t)
        elif f < TA + 9:                                 # turned aside: thrown back and down onto the stones
            t = span(f, TA, TA + 9)
            x, y = sx + (land_x - sx) * (1 - (1 - t) ** 2), sy + (DECK - sy) * (0.3 * t + 0.7 * t * t) - 14 * np.sin(np.pi * t)
            ang = AIM[0] - 1.6 * ease(span(f, TA, TA + 3))
            J = airborne(J, 0.5 + 0.5 * t)
        elif f < T3 - 18:                                # lands hard, comes up, levels the spear, circles
            x, y = land_x, DECK
            k = 1 - ease(span(f, TA + 9, TA + 28))
            J = crouch(J, 1.6 * k + spring(f - TA - 9, 0.3, 8, 3))
            ang = -0.55 + 1.0 * k                         # point up: he means to come from above again
            rear = A([6.0, 47.0])
            if f > TA + 28:
                J, x, ang = menace(J, f, 0, x, ang, f - TA - 28)
        elif f < T3 - 10:                                # gathers himself
            x, y = land_x, DECK
            J = crouch(J, 1.3 * ease(span(f, T3 - 18, T3 - 11)))
            ang, rear = -0.3, A([5.0, 44.0])
        else:                                            # and leaps again, over the parapet line, down at him
            t = span(f, T3 - 10, T3)
            x = land_x + (sx - land_x) * ease(t)
            y = DECK + (sy - DECK) * t - 46 * np.sin(np.pi * t)
            J = airborne(J, 1 - 0.5 * t)
            ang = -0.3 + (AIM[0] + 0.3) * ease(t)
        if f >= REL:                                     # cut, struck, thrown over the parapet into the river
            t = f - REL
            x, y = sx + 4.2 * t, sy - 3.0 * t + 0.5 * 1.1 * t * t
            J = airborne(J, 1.0)
            J = empty_hands(J, 1.0) if not held else J
            ang = AIM[0] - 0.8 * ease(span(t, 0, 3))
            J['near_leg'], J['far_leg'] = [(4, 61), (14, 70), (8, 88), (14, 92)], [(-2, 60), (-8, 76), (-4, 94), (2, 97)]
            front = True
            if y > WATER + 40:
                return None
    elif i == 1:
        if f < TB - 13:
            return None
        hide_x = HIDE
        if f < TB - 4:                                   # out of the dark where the lantern died, flat out
            t = span(f, TB - 13, TB - 4)
            x = 800 + (sx + 46 - 800) * (1 - (1 - t) ** 1.25)
            y = DECK
            J = shifted(running_legs(J, f * np.pi / 2.0), (4.0, 5.0), knee=0.4)
            ang, rear = AIM[1] - 0.06, A([5.0, 47.0])
            dash = True
        elif f <= TB:                                    # the last stride is a leap, point first
            t = span(f, TB - 4, TB)
            x = sx + 46 * (1 - t)
            y = DECK - 14 * np.sin(np.pi * t)
            J = lunge(airborne(J, 0.7 * np.sin(np.pi * t)), ease(t))
        elif f < TB + 26:                                # the point driven into the stone, then back to guard
            x = sx + (hide_x + 34 - sx) * ease(span(f, TB + 10, TB + 26))
            y = DECK
            J = lunge(J, 1 - ease(span(f, TB + 10, TB + 26)))
            ang = AIM[1] + 0.5 * kick_of(f, TB)
        elif f < T3 - 6:
            x, y = hide_x + 34, DECK
            ang, rear = -0.1, A([5.0, 47.0]) - A([6.0, 0]) * ease(span(f, T3 - 14, T3 - 7))
            J, x, ang = menace(J, f, 1, x, ang, f - TB - 26)
        else:
            x = hide_x + 34 + (sx - hide_x - 34) * ease(span(f, T3 - 6, T3))
            y = DECK
            J = lunge(J, ease(span(f, T3 - 6, T3)))
        if f >= REL:                                     # thrown back, falls behind the parapet out of sight
            t = f - REL
            x = sx + 22 * ease(span(t, 0, 6))
            y = DECK + 70 * span(t, 5, 15) ** 2
            J = crouch(lunge(J, 1 - span(t, 0, 4)), 1.5 * span(t, 3, 12))
            J = empty_hands(J, 0.6) if not held else J
            ang = AIM[1] - 0.7 * ease(span(t, 0, 3))
            if t > 18:
                return None
    else:
        if f < TC - 60:
            return None
        start = 40.0
        if f < TC - 9:                                   # creeping up behind him, low, one careful step at a time
            u = span(f, TC - 60, TC - 9)
            n = 6
            D = sx - 30 - start
            x, y = start + D * (u - np.sin(2 * np.pi * n * u) / (2 * np.pi * n)), DECK
            J = crouch(running_legs(J, np.pi * n * u), 1.15)
            J['head'] = tuple(A(J['head'], float) + A([3.0, 3.0]))
            J = shifted(J, (-3.0, 0.0), knee=0.2)        # weight held back, ready
            ang, rear = 0.12, A([1.0, 50.0])
        elif f <= TC:                                    # and then all at once
            x, y = sx - 30 + 30 * ease(span(f, TC - 9, TC)), DECK
            J = lunge(crouch(J, 1.15 * (1 - ease(span(f, TC - 9, TC - 3)))), ease(span(f, TC - 6, TC)))
        elif f < TC + 24:                                # knocked down and away behind his back
            x = sx - 20 * ease(span(f, TC, TC + 8)) - 16 * ease(span(f, TC + 8, TC + 24))
            y = DECK
            J = lunge(J, 1 - ease(span(f, TC + 6, TC + 20)))
            ang = AIM[2] + 0.5 * kick_of(f, TC)
        elif f < T3 - 6:
            x, y = sx - 36, DECK
            ang, rear = -0.05, A([5.0, 47.0]) - A([6.0, 0]) * ease(span(f, T3 - 14, T3 - 7))
            J, x, ang = menace(J, f, 2, x, ang, f - TC - 24)
        else:
            x, y = sx - 36 + 36 * ease(span(f, T3 - 6, T3)), DECK
            J = lunge(J, ease(span(f, T3 - 6, T3)))
        if f >= REL:                                     # thrown back, scrambles up, runs for it
            t = f - REL
            x = sx - 26 * ease(span(t, 0, 6))
            y = DECK
            if t < 14:
                J = crouch(J, 1.4 * ease(span(t, 2, 6)) * (1 - ease(span(t, 9, 14))))
                J = empty_hands(J, 0.8) if not held else J
                ang = AIM[2] + 0.7 * ease(span(t, 0, 3))
            else:
                face = -1
                x -= 0.6 * min(t - 14, 6) ** 2 + max(0, t - 20) * 7
                J = running_legs(J, t * np.pi / 3.5)
                J = empty_hands(J, 0.2)
    return dict(x=x, y=y, J=J, rear=rear, ang=ang, held=held, front=front, face=face, dash=dash)


def spear_points(i, f):
    st = state(i, f)
    if st is None:
        return None, None, None, None
    u = A([np.cos(st['ang']), np.sin(st['ang'])])
    return st['J'], st['rear'] - u * 24, st['rear'] + u * ATT[i]['L'], u


def to_layer(i, f, m, st=None):
    st = st or state(i, f)
    s = ATT[i]['s']
    return A([st['x'] + st['face'] * m[0] * s, st['y'] - 100 * s + m[1] * s])


def spear_X(i, f, st=None):
    st = st or state(i, f)
    p, k = to_screen((st['x'], st['y']), f)
    s = ATT[i]['s'] * k
    return Xf(s, p[0], p[1] - 100 * s, flip=st['face'] < 0), k


def seg_cross(p, q, a, b):
    r, d = q - p, b - a
    den = r[0] * d[1] - r[1] * d[0]
    if abs(den) < 1e-9:
        return None
    w_ = a - p
    s_ = (w_[0] * d[1] - w_[1] * d[0]) / den
    t_ = (w_[0] * r[1] - w_[1] * r[0]) / den
    return (s_, t_) if 0 <= s_ <= 1 and 0 <= t_ <= 1 else None


_CUTS = {}


def cut_info(i):
    """the first moment of the circle when the blade lies across this spear: (frame, units from the butt)"""
    if i not in _CUTS:
        J, butt, tip, u = spear_points(i, FREEZE[0])
        a, b = hero_m(to_layer(i, FREEZE[0], butt)), hero_m(to_layer(i, FREEZE[0], tip))
        found = None
        for t in np.linspace(0, 1, 800):
            ang = circle_ang(t)
            K = circle_K(ang)
            v = A([np.cos(ang), np.sin(ang)])
            x = seg_cross(K + v * 6, K + v * 48, a, b)
            if x:
                found = (CIRCLE[0] + t * (CIRCLE[1] - CIRCLE[0]), x[1] * np.linalg.norm(tip - butt))
                break
        if found is None:
            found = (CUTF, float(np.linalg.norm(tip - butt) * 0.75))
        _CUTS[i] = found
    return _CUTS[i]


def cut_point(i):
    return cut_info(i)[1]


def hood(J):
    h = A(J['head'], float)
    return [h + A(d, float) for d in ((-8, 3), (-10, -5), (-4, -11), (4, -11), (9, -4), (8, 3), (2, 6))]


def draw_attacker(img, i, f):
    st = state(i, f)
    if st is None:
        return
    if not st['front']:                                  # behind the parapet: nothing of him shows below it
        cut_y = int(np.clip(to_screen((0, FACE_BOT), f)[0][1], 0, H))
        keep = img[cut_y:].copy()
        draw_attacker_(img, i, f, st)
        img[cut_y:] = keep
        return
    draw_attacker_(img, i, f, st)


NIN = [(10, 10, 18), (22, 20, 34), (36, 32, 54), (58, 50, 80), (96, 86, 120)]
WRAP = (150, 138, 118)


def dot(img, p, r, col):
    x0, y0 = int(round(p[0] - r / 2)), int(round(p[1] - r / 2))
    img[max(y0, 0):max(min(y0 + r, H), 0), max(x0, 0):max(min(x0 + r, W), 0)] = col


def draw_attacker_(img, i, f, st):
    J = st['J']
    X, k = spear_X(i, f, st)
    frozen = FREEZE[0] <= f < FREEZE[1]
    ph = FREEZE[0] if frozen else f
    Jb = dict(J)
    Jb['near_arm'] = None
    body = F.warrior(Jb, X, sword=False)
    arm = F.warrior(J, X, sword=False)[len(body):]
    h = A(J['head'], float)
    m = rig_mask(body) | fill_poly([X.pt(p) for p in hood(J)])
    tail = [h + A([-7.0, -2.0]), h + A([-14.0, -1 + np.sin(ph * 0.4 + i) * 2]), h + A([-21.0, 1 + np.sin(ph * 0.4 + i + 1) * 3]),
            h + A([-27.0, 2 + np.sin(ph * 0.4 + i + 2) * 4])]
    wd = max(1, int(round(2.2 * k)))
    for a_, b_ in zip(tail[:-1], tail[1:]):
        pa, pb = X.pt(a_), X.pt(b_)
        n = int(max(abs(pb - pa))) + 1
        for t_ in np.linspace(0, 1, n + 1):
            x_, y_ = (pa + (pb - pa) * t_).astype(int)
            m[max(y_, 0):max(min(y_ + wd, H), 0), max(x_, 0):max(min(x_ + wd, W), 0)] = True
    if st.get('dash') and m.any():                       # he tears through the rain: streaks behind him
        ys, xs = np.nonzero(m)
        r_ = np.random.default_rng(f)
        back_dir = 1 if st['face'] < 0 else -1
        for _ in range(16):
            j = r_.integers(len(ys))
            L = int(r_.uniform(20, 48) * k)
            for d in range(L):
                xi = xs[j] + back_dir * d
                if 0 <= xi < W and G.BS[ys[j], xi] < 1 - d / L:
                    img[ys[j], xi] = (84, 112, 120) if d > 3 else (140, 164, 168)
    silhouette(img, m, 0.0, rim_left=0.8)
    colour_figure(img, Jb, X, NIN)
    hd = fill_poly([X.pt(p) for p in hood(J)])
    img[hd] = INK
    img[hd & ~up(hd)] = (108, 136, 142)
    img[hd & ~left(hd)] = (240, 176, 84)
    eye = X.pt(h + A([4.0, -2.0]))
    dot(img, eye, 1, (255, 222, 150))
    r = max(2, int(round(3.8 * k)))
    far_hand = X.pt(A(J['far_arm'][2], float))
    dot(img, far_hand, r, WRAP)
    if st['held']:
        J_, butt, tip, u = spear_points(i, f)
        cut = f >= REL
        end = butt + u * (cut_point(i) if cut else np.linalg.norm(tip - butt))
        line(img, X.pt(butt), X.pt(end), (120, 98, 70), wd if wd < 3 else 2)
        line(img, X.pt(butt) - A([0, 1.0]), X.pt(end) - A([0, 1.0]), (200, 170, 120), 1)
        if cut:
            dot(img, X.pt(end), 1, (226, 210, 160))
        else:
            line(img, X.pt(tip - u * 12), X.pt(tip), STEEL, max(2, int(round(2.6 * k))))
            line(img, X.pt(tip - u * 12) - A([0, 1]), X.pt(tip) - A([0, 1]), STEEL2, 1)
    am = rig_mask(arm)
    if am.any():
        ring = (up(am) | down(am) | left(am) | right(am)) & ~am
        img[ring & m] = INK
        img[am] = NIN[3]
        img[am & ~up(am)] = NIN[4]
        img[am & ~left(am)] = (240, 176, 84)
        img[am & ~down(am)] = NIN[1]
        s_, e_, w_ = (A(p, float) for p in J['near_arm'])
        line(img, X.pt(e_ + (w_ - e_) * 0.45), X.pt(w_), WRAP, 1)          # wrapped forearm
    dot(img, X.pt(A(J['near_arm'][2], float)), r, WRAP)


# ------------------------------------------------------------------ what the answer sends flying
def piece_start(i):
    J, butt, tip, u = spear_points(i, FREEZE[0])
    return to_layer(i, FREEZE[0], butt + u * cut_point(i)), to_layer(i, FREEZE[0], tip)


def piece_at(i, t):
    a, b = piece_start(i)
    c0 = (a + b) / 2
    away = c0 - hero_layer(A([10.0, 30.0]))
    away = away / (np.linalg.norm(away) + 1e-6)
    v = away * 4.0 + A([0.0, -6.0])
    c = c0 + v * t + A([0, 0.5 * 0.72 * t * t])
    ang = np.arctan2(*(b - a)[::-1]) + (0.42 + 0.08 * i) * t * (-1 if i % 2 else 1)
    d = A([np.cos(ang), np.sin(ang)]) * np.linalg.norm(b - a) / 2
    return c - d, c + d, c


def pieces(f):
    out = []
    if f < REL:
        return out
    for i in range(3):
        t = f - REL
        a, b, c = piece_at(i, t)
        if c[1] < WATER + 30:
            out.append((i, a, b, [piece_at(i, t - 1)[:2]] if t >= 1 else []))
    return out


def dropped(f, front):
    out = []
    for i in range(3):
        if f < REL + 3 or (i == 0) != front:
            continue
        T = REL + 2
        J, butt, tip, u = spear_points(i, T)
        a = to_layer(i, T, butt)
        b = to_layer(i, T, butt + u * cut_point(i))
        t = f - T
        c = (a + b) / 2 + A([1.5 * t if i == 0 else 0.0, 0.5 * 0.8 * t * t])
        ang = np.arctan2(*(b - a)[::-1]) + 0.14 * t * (1 if i % 2 else -1)
        d = A([np.cos(ang), np.sin(ang)]) * np.linalg.norm(b - a) / 2
        if c[1] < (WATER + 30 if i == 0 else PARA_TOP + 40):
            out.append((c - d, c + d))
    return out


def clatter_times():
    return [REL + 10, REL + 12]


def splash_times():
    res = []
    for i in range(3):
        for t in range(0, 90):
            if piece_at(i, t)[2][1] >= WATER + 30:
                res.append((REL + t, piece_at(i, t)[2], 1.0))
                break
    for f in range(REL, REL + 60):                       # the one from above goes in bodily
        st = state(0, f)
        if st is None:
            res.append((f, A([state(0, f - 1)['x'], WATER]), 2.5))
            break
    return res


SPLASH = None



# ------------------------------------------------------------------ rain, rings, splashes, fog
RNG = np.random.default_rng(21)
ND = 260
DROPS = dict(x=RNG.uniform(0, W + 60, ND), y=RNG.uniform(0, H, ND), v=RNG.uniform(7, 12, ND), L=RNG.integers(3, 9, ND),
             near=RNG.random(ND) < 0.3)
SLANT = 0.32


def rain_time(f):
    if f < FREEZE[0]:
        return float(f)
    if f < FREEZE[1]:
        return float(FREEZE[0])
    return float(f - (FREEZE[1] - FREEZE[0]))


def rain(img, f, amount=1.0, frozen_glow=False):
    t = rain_time(f)
    for j in range(int(ND * amount)):
        v = DROPS['v'][j] * (1.5 if DROPS['near'][j] else 1.0)
        y = (DROPS['y'][j] + v * t) % (H + 20) - 10
        x = (DROPS['x'][j] + v * SLANT * t) % (W + 60) - 30
        L = DROPS['L'][j] * (1.6 if DROPS['near'][j] else 1.0)
        col = (180, 200, 202) if DROPS['near'][j] else (84, 112, 120)
        if frozen_glow:
            col = (226, 236, 234) if DROPS['near'][j] else (140, 164, 168)
            L = 2
        for s in range(int(L)):
            xi, yi = int(x - SLANT * s), int(y - s)
            if 0 <= xi < W and 0 <= yi < H and (DROPS['near'][j] or s % 2 == 0):
                img[yi, xi] = col


def rings(img, f, water_top):
    """rain rings on the river"""
    if water_top >= H - BAR - 3:
        return
    if FREEZE[0] <= f < FREEZE[1]:
        f = FREEZE[0]
    for born in range(f - 10, f + 1):
        r = np.random.default_rng(born * 7 + 1003)
        for _ in range(9):
            x, y = r.uniform(0, W), r.uniform(water_top + 2, H - BAR)
            age = f - born
            rx, ry = 1 + age * 0.7, (1 + age * 0.7) * 0.3
            if age > 8:
                continue
            for a in np.linspace(0, 2 * np.pi, 14, endpoint=False):
                xi, yi = int(x + np.cos(a) * rx), int(y + np.sin(a) * ry)
                if 0 <= xi < W and water_top < yi < H and G.BS[yi, xi] < 1 - age / 9:
                    img[yi, xi] = (84, 112, 120)


def coping_splashes(img, f):
    if FREEZE[0] <= f < FREEZE[1]:
        return
    r = np.random.default_rng(f * 13 + 1001)
    for _ in range(10):
        x = r.uniform(0, LW)
        p, k = to_screen((x, PARA_TOP), f)
        for dx, dy in ((0, -1), (-1, -2), (1, -2)):
            xi, yi = int(p[0] + dx), int(p[1] + dy)
            if 0 <= xi < W and 0 <= yi < H:
                img[yi, xi] = (180, 200, 202)


def fog(rgb, f, S, strength):
    x0, y0, w, h = crop(1.0, f)
    xs = (x0 + G.XX * w / W + f * 0.6).astype(int) % (LW + 900)
    ys = np.clip((y0 + G.YY * h / H).astype(int), 0, LH - 1)
    n = S['fog'][ys, xs]
    lay_x = x0 + G.XX * w / W
    lay_y = y0 + G.YY * h / H
    k = np.clip((n - 0.35) * 1.6, 0, 1) * np.clip((lay_x - 380) / 420, 0, 1) * np.clip(1 - np.abs(lay_y - 300) / 140, 0, 1)
    k = k * strength
    return rgb * (1 - k[..., None] * 0.7) + FOG * k[..., None] * 0.7


def reflect(img, f):
    """the river below the bridge mirrors what is above its line, broken by the current"""
    p, _ = to_screen((0, WATER), f)
    wy = int(p[1])
    if wy >= H - BAR:
        return wy
    out = img.copy()
    t = rain_time(f)
    for y in range(max(wy, 0), H):
        sy = 2 * wy - y - 1
        if sy < 0:
            continue
        shift = int(round(np.sin(y * 0.7 + t * 0.35) * (1 + (y - wy) * 0.05)))
        row = np.roll(img[sy], shift, 0).astype(np.float32)
        out[y] = (row * 0.42 + A([8, 14, 20]) * 0.58).astype(np.uint8)
    img[wy:] = out[wy:]
    return wy


# ------------------------------------------------------------------ the strike: a ring of water left in the stopped air
def trail_points():
    J0, k0 = None, None
    pts = []
    r = np.random.default_rng(17)
    for t in np.linspace(0, 1, 160):
        ang = circle_ang(t)
        K = circle_K(ang)
        u = A([np.cos(ang), np.sin(ang)])
        for along in (30, 38, 46):
            m = K + u * (6 + along) + r.normal(0, 1.2, 2)
            lay = A([HERO[0] + m[0] * HERO[1], DECK - 100 * HERO[1] + m[1] * HERO[1]])
            pts.append((t, lay, u, r.random()))
    return pts


TRAIL = None


def water_ring(img, f):
    global TRAIL
    if f < CIRCLE[0]:
        return
    if TRAIL is None:
        TRAIL = trail_points()
    shown = span(f, *CIRCLE)
    fall = max(0, f - FREEZE[1])
    if fall > 26:
        return
    for t, p, u, rr in TRAIL:
        if t > shown + 1e-6:
            continue
        q = p + A([np.sin(rr * 9) * fall * 0.3, 0.5 * 0.5 * fall * fall * (0.6 + rr * 0.6)])
        s, k = to_screen(q, f)
        xi, yi = int(s[0]), int(s[1])
        if not (0 <= xi < W and 0 <= yi < H) or G.BS[yi, xi] > 1 - fall / 27:
            continue
        fresh = shown - t < 0.15 and f < FREEZE[1]
        col = (226, 236, 234) if fresh or rr < 0.25 else ((110, 196, 176) if rr < 0.7 else (140, 164, 168))
        img[yi, xi] = col
        if fall > 2 and yi > 0:
            img[yi - 1, xi] = (84, 112, 120)


def smear(img, X):
    K0, K1, a0, a1 = A([18.0, 48.0]), A([14.0, 5.0]), 0.95, -2.3
    pin, pout = [], []
    for i in range(15):
        t = i / 14
        K = K0 + (K1 - K0) * t
        u = A([np.cos(a0 + (a1 - a0) * t), np.sin(a0 + (a1 - a0) * t)])
        pin.append(X.pt(K + u * 16))
        pout.append(X.pt(K + u * 60))
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon([tuple(p) for p in pout] + [tuple(p) for p in pin[::-1]], fill=255)
    m = np.asarray(m) > 0
    lead = pout[-1]
    dist = np.hypot(G.XX - lead[0], G.YY - lead[1])
    reach = np.hypot(*(pout[0] - lead)) + 1
    img[m & ((1 - dist / reach) * 1.9 > G.BS)] = (200, 240, 228)
    img[m & ~left(m)] = (226, 236, 234)


# ------------------------------------------------------------------ words
LINES = [(18, 132, ['Другие остались внизу, у рек и переправ.', 'Там учились ждать, пока враг ударит первым.']),
         (350, 428, ['Враг бьёт первым.', 'Мастер Воды бьёт последним.'])]


def subtitles(img, f):
    face = font('palab.ttf', 13)
    for a, b, lines in LINES:
        t = min(span(f, a, a + 12), 1 - span(f, b - 10, b))
        if t <= 0:
            continue
        for i, ln in enumerate(lines):
            y = H - BAR + 2 + i * 14
            x = int((W - face.getlength(ln)) / 2)
            assert x > 4, ln
            m = text_mask(W, H, (x, y), ln, face) & (G.BS < t)
            img[(np.roll(m, 1, 0) | np.roll(m, 1, 1)) & ~m] = (0, 0, 0)
            img[m] = (226, 236, 234)


# ------------------------------------------------------------------ the bridge frame
def lightning(f):
    if GLOW1 <= f < GLOW1 + 2 or GLOW1 + 4 <= f < GLOW1 + 5:
        return 0.5
    return 0.0


def bridge_frame(S, f):
    rgb = np.zeros((H, W, 3), np.float32)
    for name in ('sky', 'far', 'river', 'bridge'):
        c, a = compose(S[name], f)
        rgb[a] = c[a]
    glow = lightning(f)
    if glow:
        sky_a = compose(S['sky'], f)[1] & ~compose(S['far'], f)[1] & ~compose(S['bridge'], f)[1]
        p, _ = to_screen((0, FAR_BANK), f)
        sky_a &= G.YY < p[1]
        rgb[sky_a] = rgb[sky_a] * (1 - glow) + A([140, 164, 168]) * glow
    rgb = fog(rgb, f, S, 1.0)
    rgb = lantern_light(rgb, f, 1.0)
    img = quantize(rgb, G.BS)
    draw_lanterns(img, f, 1.0)
    for i in (1, 2, 0):
        st = state(i, f)
        if st is not None and not st['front']:
            draw_attacker(img, i, f)
    J = hero_pose(f)
    X, k = hero_X(f)
    frozen = FREEZE[0] <= f < FREEZE[1]
    tip = draw_hero(img, J, X, FREEZE[0] if frozen else f, k, hat_tilt(f), 0.0 if frozen else 0.6)
    drips(img, f, tip, k)
    water_ring(img, f)
    for i in range(3):                                   # sparks where steel met steel, at the point of contact
        T = PARRY[i]['T']
        if T <= f < T + 4:
            q = X.pt(contact(i, f))
            r = np.random.default_rng(f + 50 * i)
            for _ in range(16):
                d = r.normal(0, 1, 2) * (1.5 + (f - T) * 2.5)
                xi, yi = int(q[0] + d[0]), int(q[1] + d[1] - (f - T))
                if 0 <= xi < W and 0 <= yi < H:
                    img[yi, xi] = (255, 222, 150) if r.random() < 0.5 else (226, 236, 234)
    if TB + 5 <= f < TB + 9:                             # the low one is driven into the coping
        J1, butt, tip_, u = spear_points(1, TB + 5)
        p, k2 = to_screen((to_layer(1, TB + 5, tip_)[0], PARA_TOP), f)
        for d in range(1, 3 + (f - TB - 5)):
            for dx, dy in ((d, -d), (-d, -d), (d * 2, -1), (-d * 2, -1)):
                xi, yi = int(p[0] + dx), int(p[1] + dy)
                if 0 <= xi < W and 0 <= yi < H:
                    img[yi, xi] = (255, 222, 150)
    if FREEZE[0] <= f < FREEZE[1]:                       # each spear parted where the blade went through it
        for i in range(3):
            cf, cp = cut_info(i)
            if f < cf:
                continue
            X1, k1 = spear_X(i, f)
            J1, butt, tip_, u = spear_points(i, f)
            q = X1.pt(butt + u * cp)
            n = A([-u[1], u[0]])
            for s_ in np.linspace(-3.5, 3.5, 9):
                xi, yi = X1.pt(butt + u * cp + n * s_).astype(int)
                if 0 <= xi < W and 0 <= yi < H:
                    img[yi, xi] = (226, 236, 234)
            if f < cf + 2:
                r = np.random.default_rng(f + 9 * i)
                for _ in range(10):
                    d = r.normal(0, 2.2, 2)
                    xi, yi = int(q[0] + d[0]), int(q[1] + d[1])
                    if 0 <= xi < W and 0 <= yi < H:
                        img[yi, xi] = (255, 222, 150)
    for a, b in dropped(f, False):
        pa, k1 = to_screen(a, f)
        pb, _ = to_screen(b, f)
        line(img, pa, pb, (120, 98, 70), max(1, int(round(1.6 * k1))))
    c, a = compose(S['para'], f)
    img[a] = quantize(lantern_light(c.copy(), f, 1.0), G.BS)[a]
    st = state(0, f)
    if st is not None and st['front']:                   # over the parapet and down into the river
        draw_attacker(img, 0, f)
    for a, b in dropped(f, True):
        pa, k1 = to_screen(a, f)
        pb, _ = to_screen(b, f)
        line(img, pa, pb, (120, 98, 70), max(1, int(round(1.6 * k1))))
    for i, a, b, ghosts in pieces(f):
        for g, (ga, gb) in enumerate(ghosts):
            qa, k1 = to_screen(ga, f)
            qb, _ = to_screen(gb, f)
            n = int(max(abs(qb - qa))) + 1
            for t_ in np.linspace(0, 1, n + 1):
                x_, y_ = (qa + (qb - qa) * t_).astype(int)
                if 0 <= x_ < W and 0 <= y_ < H and G.BS[y_, x_] < 0.5 - 0.2 * g:
                    img[y_, x_] = (140, 164, 168)
        pa, k1 = to_screen(a, f)
        pb, _ = to_screen(b, f)
        wd = max(2, int(round(1.8 * k1)))
        line(img, pa, pb, (150, 124, 84), wd)
        line(img, pb - (pb - pa) * 0.35, pb, STEEL2, wd + 1)
    coping_splashes(img, f)
    wy = reflect(img, f)
    rings(img, f, wy)
    for at, p, size in SPLASH:                           # the heads going in, and one man
        age = f - at
        if 0 <= age < 16 * size:
            q, k1 = to_screen((p[0], WATER + 30), f)
            if size > 1:                                 # a man going in: a white column thrown up, falling back
                r = np.random.default_rng(77)
                for _ in range(70):
                    vx, vy = r.normal(0, 2.2), -r.uniform(5.0, 12.0)
                    x_ = q[0] + (vx * age) * k1 * 1.6
                    y_ = q[1] + (vy * age + 0.5 * 0.9 * age * age) * k1 * 1.6
                    if y_ <= q[1] and 0 <= int(x_) < W and 0 <= int(y_) < H:
                        img[int(y_), int(x_)] = (226, 236, 234) if r.random() < 0.6 else (140, 164, 168)
            k1 = k1 * size
            for s in range(10):
                h = (6 - age * 0.6 / size) * k1 * 2
                if h <= 0:
                    break
                xi, yi = int(q[0] + (s - 5) * 0.7 * k1), int(q[1] - abs(np.sin(s * 0.6)) * h)
                if 0 <= xi < W and 0 <= yi < H:
                    img[yi, xi] = (180, 200, 202)
            for a_ in np.linspace(0, 2 * np.pi, 20, endpoint=False):
                rx = (2 + age * 1.6) * k1
                xi, yi = int(q[0] + np.cos(a_) * rx), int(q[1] + np.sin(a_) * rx * 0.3)
                if 0 <= xi < W and 0 <= yi < H:
                    img[yi, xi] = (140, 164, 168)
    c, a = compose(S['fg'], f)
    img[a] = (6, 9, 12)
    frozen = FREEZE[0] <= f < FREEZE[1]
    rain(img, f, 1.0, frozen_glow=frozen)
    if CUTF + 1 <= f < CUTF + 3:                         # lightning on the answer: two tones
        lum = img.astype(int).sum(axis=2)
        img = np.where((lum < 200)[..., None], A(INK, np.uint8), A((200, 240, 228), np.uint8)).astype(np.uint8)
    return img


# ------------------------------------------------------------------ the puddle
PUD = None


def puddle_shape():
    """a ragged sheet of rain water on the deck, laid out on the ground plane (squashed toward the far parapet),
    with him standing in the middle of it and a few loose pools around"""
    FEET, FAR_BOT, HX = 150, 138, W * 0.46
    yy, xx = G.YY, G.XX
    near = np.clip((yy - FAR_BOT) / (H - BAR - FAR_BOT), 0, 1)
    cols = np.clip(((xx - W / 2) * (0.55 + 0.25 * (1 - near)) + W / 2).astype(int), 0, W - 1)   # stretched along the deck
    n1 = noise(H, W, 26, 31)[:, cols[0]]
    n2 = noise(H, W, 12, 32)[:, cols[0]]
    cy = FEET + 26
    fall = 1 - np.hypot((xx - HX) / 215.0, (yy - cy) / (42.0 + 18 * near))
    m = (fall + (n1 - 0.5) * 1.5 + (n2 - 0.5) * 0.55 > 0.05) | ((n1 > 0.7) & (n2 > 0.4) & (yy > FAR_BOT + 16))
    m |= np.hypot((xx - HX) / 30.0, (yy - FEET - 4) / 8.0) < 1          # always water round his feet
    m &= yy > FAR_BOT + 3
    m &= yy < H - BAR
    # keep only sizeable pools: no single wet pixels
    m &= up(m) | down(m)
    m &= left(m) | right(m)
    return m


def puddle_frame(S, f):
    """down on the deck, at the height of a man's knee: he stands in the middle of a rain puddle on the bridge stones,
    the far parapet and a lantern post behind him. The puddle holds all of it upside down: what stands at the parapet
    is mirrored about the parapet's foot, he is mirrored about his own soles"""
    global PUD
    if PUD is None:
        PUD = puddle_shape()
    pud = PUD
    t = f - SHOT_D
    yy, xx = G.YY, G.XX
    FEET = 150
    FAR_TOP, FAR_BOT = 100, 138
    LX = W * 0.8
    HX = W * 0.46
    sway = np.sin(f * 0.09 + 1.7) * 0.18
    lamp_c = A([LX + 15 + np.sin(sway) * 14, FAR_TOP - 46 + np.cos(sway) * 14])
    # ---- what stands behind him: sky, the town over the river, the far parapet, the lantern
    rgb = lerp_stops((yy - BAR) / (FAR_TOP - BAR), [(0, (8, 12, 18)), (1, (22, 34, 44))]).astype(np.float32)
    roof = FAR_TOP - 10 - (noise(1, W, 40, 5)[0] * 26 + (np.sin(xx[0] * 0.09) > 0.6) * 10)
    town = yy > roof[None, :].repeat(H, 0)
    rgb[town] = (14, 22, 30)
    tex = S['tex'][:H, :W] - 0.5
    para = (yy >= FAR_TOP) & (yy < FAR_BOT)
    stone = A([40, 46, 52]) + tex[..., None] * 26
    stone[((xx.astype(int) + 7) % 31 < 1) | ((yy.astype(int) - FAR_TOP) % 13 < 1)] *= 0.6
    rgb[para] = stone[para]
    rgb[(yy >= FAR_TOP) & (yy < FAR_TOP + 2)] = (84, 104, 112)
    d2 = (xx - lamp_c[0]) ** 2 + (yy - lamp_c[1]) ** 2
    glow = (np.exp(-d2 / 260.0) * 0.9 + np.exp(-d2 / 5200.0) * 0.32)[..., None] * AMBER
    back = rgb + glow * (yy < FAR_BOT)[..., None]
    bg = quantize(back, G.BS)
    line(bg, A([LX, FAR_TOP + 1]), A([LX, FAR_TOP - 60]), (14, 16, 20), 3)
    line(bg, A([LX, FAR_TOP - 60]), A([LX + 16, FAR_TOP - 60]), (14, 16, 20), 2)
    line(bg, A([LX + 15, FAR_TOP - 60]), lamp_c - A([0, 8]), (14, 16, 20), 1)
    m_l = ((xx - lamp_c[0]) / 7) ** 2 + ((yy - lamp_c[1]) / 10) ** 2 <= 1
    bg[m_l] = (240, 176, 84)
    bg[m_l & (np.abs(((yy - lamp_c[1]) / 10 * 3) % 1 - 0.5) < 0.12)] = (124, 70, 30)
    bg[m_l & (xx < lamp_c[0] - 2)] = (255, 222, 150)
    # ---- the deck: wet stone courses coming toward us, a sheen of lamplight on them
    depth = np.clip((yy - FAR_BOT) / (H - BAR - FAR_BOT), 0, 1)
    dstone = A([32, 38, 44]) + tex[..., None] * 24
    joint = np.zeros((H, W), bool)
    for r in FAR_BOT + (np.arange(14) ** 1.6) * 3.6:
        joint |= np.abs(yy - r) < 0.6
    joint |= np.abs(((xx - W / 2) / (0.45 + depth * 0.9)) % 30) < 0.5 + depth * 0.6
    dstone[joint] *= 0.55
    sheen = np.exp(-((xx - lamp_c[0]) / 60.0) ** 2) * np.exp(-((yy - FAR_BOT - 18) / 30.0) ** 2) * 0.5
    dstone += sheen[..., None] * AMBER * 0.5
    deck = yy >= FAR_BOT
    img = bg.copy()
    img[deck] = quantize(dstone, G.BS)[deck]
    # ---- him, drawn apart so the water can mirror him about his own soles
    J = anim.alive_pose(dict(pose_wait(bow=0.4)), f / 4.0, 0.5)
    J.pop('ribbons', None)
    X = Xf(1.0, HX, FEET - 100)
    fig = np.full_like(img, 255)
    fig[..., 1] = 0
    tip = draw_hero(fig, J, X, f, 1.0, 0.16)
    fm = ~np.all(fig == A([255, 0, 255], np.uint8), axis=2)
    # ---- ripples bend what the water shows
    P = A([W * 0.66, FEET + 40])
    rings_ = [(14, P, 3.0), (52, A([HX - 30, FEET + 52]), 3.5)]
    for k in range(5):                                   # his feet, shifting a little in the water
        rings_.append((k * 22 - 6, A([HX + 2, FEET + 1]), 1.2))
    r = np.random.default_rng(9)
    ys, xs = np.nonzero(pud)
    for k in range(34):
        j = r.integers(len(ys))
        rings_.append((int(r.integers(-10, 100)), A([xs[j], ys[j]], float), 0.8))
    dx = np.zeros((H, W), np.float32)
    dy = np.zeros((H, W), np.float32)
    bright = np.zeros((H, W), np.float32)
    for at, c, amp in rings_:
        age = t - at
        if age < 0 or age > 50:
            continue
        sq = 2.2 + (c[1] - FAR_BOT) * -0.01               # rings lie flat: squashed, more so far away
        rr = np.hypot(xx - c[0], (yy - c[1]) * (3.2 - depth * 1.4))
        front = age * (2.2 if amp > 1 else 1.4)
        env = np.exp(-((rr - front) / (6 + age * 0.3)) ** 2) * np.exp(-age / 22.0) * amp
        wave_ = np.sin((rr - front) * 0.8) * env
        dx += (xx - c[0]) / (rr + 1e-3) * wave_ * 1.6
        dy += (yy - c[1]) / (rr + 1e-3) * wave_ * 1.6
        bright += np.cos((rr - front) * 0.8) * env
    jit = np.sin(yy * 0.9 + f * 0.3) * 0.5
    sxx = np.clip((xx + dx + jit).round().astype(int), 0, W - 1)
    sy_bg = np.clip((2 * FAR_BOT - yy + dy).round().astype(int), 0, H - 1)
    sy_h = np.clip((2 * FEET - yy + dy).round().astype(int), 0, H - 1)
    refl = bg[sy_bg, sxx].astype(np.float32)
    hero_in = fm[sy_h, sxx] & (yy >= FEET)
    refl[hero_in] = fig[sy_h, sxx][hero_in]
    fres = (0.85 - depth * 0.25)[..., None]              # low over the water it is nearly a mirror
    water = refl * fres * A([0.72, 0.9, 1.08]) + A([6, 14, 22]) * (1 - fres)   # cold: water, not stone
    streak = (np.sin(yy * 2.1 + np.sin(xx * 0.05 + f * 0.1) * 2.0) > 0.92) & (G.BS < 0.35)
    water[streak] = water[streak] * 0.6 + A([84, 112, 120]) * 0.4
    img[pud] = quantize(water, G.BS)[pud]
    img[pud & (bright > 0.9) & (G.BS < 0.7)] = (140, 164, 168)
    img[pud & (bright > 1.6)] = (226, 236, 234)
    lip = pud & ~up(pud)                                 # the far edges catch a line of light, the near ones go dark
    img[lip & (G.BS < 0.7)] = (84, 104, 112)
    img[pud & ~down(pud)] = (20, 26, 32)
    # ---- the spear head comes down out of the night into the water and lies there
    if 6 <= t < 14:
        k = (t - 6) / 8
        a = A([W * 0.9, BAR]) + (P - A([W * 0.9, BAR])) * k
        line(img, a + A([-14, 5]), a + A([12, -5]), (44, 40, 38), 2)
        line(img, a + A([3, -1]), a + A([12, -5]), STEEL2, 2)
    if 14 <= t < 24:
        for s_ in range(16):
            h = (24 - t) * 2.0 * abs(np.sin(s_ * 0.7))
            xi, yi = int(P[0] + (s_ - 8) * 2), int(P[1] - h)
            if 0 <= xi < W and 0 <= yi < H:
                img[yi, xi] = STEEL2
    if t >= 14:
        sink = min(1.0, (t - 14) / 30.0)
        a0, a1 = A([P[0] - 18, P[1] + 3]), A([P[0] + 14, P[1] - 2])
        col = tuple((A([44, 40, 38]) * (1 - 0.5 * sink) + A([12, 22, 30]) * 0.5 * sink).astype(int))
        line(img, a0, a1, col, 2)
        line(img, a1 - (a1 - a0) * 0.35, a1, tuple((A(STEEL) * (1 - 0.6 * sink) + A([12, 22, 30]) * 0.6 * sink).astype(int)), 2)
    if 44 <= t < 52:                                     # one heavy drop off the brim of his hat
        q = A([HX - 30, FEET + 52])
        y = q[1] - (52 - t) * 14
        for s_ in range(6):
            if 0 <= int(y - s_) < H:
                img[int(y - s_), int(q[0])] = STEEL2
    # ---- and him, standing in it
    img[fm] = fig[fm]
    drips(img, f, tip, 1.0)
    rain(img, f, 0.5)
    return img


# ------------------------------------------------------------------ one frame
def frame(S, f):
    global SPLASH
    if SPLASH is None:
        SPLASH = splash_times()
    img = bridge_frame(S, f) if f < SHOT_D else puddle_frame(S, f)
    dark = (G.VIGNETTE - 0.45) * 1.4 > G.BS
    img[dark] = (img[dark] * 0.6).astype(np.uint8)
    fade = span(f, 0, 20) * (1 - span(f, N - 18, N))
    if fade < 1:
        img[G.BS >= fade] = (3, 5, 8)
    img[:BAR] = (3, 5, 8)
    img[H - BAR:] = (3, 5, 8)
    subtitles(img, f)
    return img


# ------------------------------------------------------------------ the sound
def track(seconds):
    rng = np.random.default_rng(4)
    n = int(SR * seconds)
    t = np.arange(n) / SR
    fr = t * FPS
    hush = 1 - np.clip((fr - FREEZE[0]) / 1.0, 0, 1) * np.clip((FREEZE[1] - fr) / 2.0, 0, 1)
    near = np.where(fr >= SHOT_D, 0.75, 1.0)
    out = band(rng, n, 400, 9000) * 0.32 * hush * near + band(rng, n, 60, 380) * 0.18 * hush
    def put(at, x):
        i = int(SR * at / FPS)
        if i < n:
            out[i:i + len(x)] += x[:n - i]
    def rumble(at, dur, amp):
        k = np.arange(int(SR * dur))
        env = np.clip(k / (SR * 0.25), 0, 1) * np.exp(-k / (SR * dur * 0.35))
        put(at, band(rng, len(k), 25, 200) * env * amp)
    rumble(GLOW1 + 22, 3.0, 0.55)
    def step(at, amp, lo=150):
        k = np.arange(int(SR * 0.16))
        put(at, (np.sin(2 * np.pi * 70 * k / SR) * np.exp(-k / SR / 0.04) + band(rng, len(k), lo, 700) * np.exp(-k / SR / 0.02) * 0.6) * amp)
    last = 0
    for f in range(WALK_END):                            # his own steps on the wet stone
        n = int((hero_x(f) - 150) / 13.0)
        if n != last:
            step(f, 0.12)
            last = n
    step(WALK_END - 1, 0.16)
    k = np.arange(int(SR * 0.5))                         # the lantern ahead sputters out
    put(LAMP_OUT - 2, band(rng, len(k), 800, 5000) * np.exp(-k / SR / 0.08) * 0.18)
    k = np.arange(int(SR * 0.6))                         # steel out of the saya, slowly
    env = np.clip(k / (SR * 0.15), 0, 1) * np.exp(-k / SR / 0.25)
    put(DRAW[0] + 5, (band(rng, len(k), 2500, 9000) * env * 0.35 + np.sin(2 * np.pi * 3100 * k / SR) * env * 0.05))
    def whoosh(at, amp):
        k = np.arange(int(SR * 0.35))
        env = np.sin(np.pi * k / len(k)) ** 2
        put(at, band(rng, len(k), 300, 2500) * env * amp)
    for at in (TA - 8, TB - 6, TC - 5, T3 - 6):
        whoosh(at, 0.35)
    for f in range(TB - 13, TB - 4, 2):                  # the second one, flat out on wet stone
        step(f, 0.14 + 0.16 * span(f, TB - 13, TB - 4), lo=300)
    for f in range(TC - 60, TC - 9, 8):                  # the one behind: barely a sound
        step(f + 4, 0.025)
    step(TA + 12, 0.35)                                  # the one from above lands hard
    def clang(at, amp):
        k = np.arange(int(SR * 1.2))
        x = sum(np.sin(2 * np.pi * q * k / SR) for q in (1810, 2690, 3970, 5230)) / 4 * np.exp(-k / SR / 0.32)
        x += band(rng, len(k), 2000, 9000) * np.exp(-k / SR / 0.012)
        put(at, x * amp)
    clang(TA, 0.6)
    clang(TB, 0.5)
    clang(TC, 0.5)
    k = np.arange(int(SR * 0.3))
    put(TB + 5, band(rng, len(k), 1500, 6000) * np.exp(-k / SR / 0.06) * 0.3)
    k = np.arange(int(SR * 0.6))
    put(FREEZE[0], np.sin(2 * np.pi * np.cumsum(np.linspace(180, 60, len(k))) / SR) * np.exp(-k / SR / 0.2) * 0.4)
    k = np.arange(int(SR * 1.6))
    put(CUTF, band(rng, len(k), 3000, 12000) * np.exp(-k / SR / 0.03) * 0.8 + sum(np.sin(2 * np.pi * q * k / SR) for q in (2440, 3720, 5610)) / 3 * np.exp(-k / SR / 0.6) * 0.3)
    k = np.arange(int(SR * 0.25))
    put(CUTF + 1, band(rng, len(k), 100, 9000) * np.exp(-k / SR / 0.05) * 0.7)
    rumble(FREEZE[1] + 2, 3.5, 0.8)
    for at in clatter_times():
        for j, dt in enumerate((0, 3, 5)):
            k = np.arange(int(SR * 0.2))
            put(at + dt, (band(rng, len(k), 600, 3000) * np.exp(-k / SR / 0.03) + np.sin(2 * np.pi * (300 + 90 * j) * k / SR) * np.exp(-k / SR / 0.05)) * (0.22 - 0.05 * j))
    for at, _, size in SPLASH:
        k = np.arange(int(SR * 0.5 * size))
        put(at, band(rng, len(k), 300 / size, 3500) * np.exp(-k / SR / (0.08 * size)) * 0.35 * min(size, 1.8))
    k = np.arange(int(SR * 0.6))
    plop = np.sin(2 * np.pi * np.cumsum(np.linspace(520, 160, len(k))) / SR) * np.exp(-k / SR / 0.09)
    put(SHOT_D + 14, plop * 0.5 + band(rng, len(k), 400, 4000) * np.exp(-k / SR / 0.04) * 0.3)
    k = np.arange(int(SR * 0.4))
    put(SHOT_D + 52, np.sin(2 * np.pi * np.cumsum(np.linspace(1500, 700, len(k))) / SR) * np.exp(-k / SR / 0.07) * 0.4)
    out *= np.clip(t / 1.0, 0, 1) * np.clip((seconds - t) / 1.2, 0, 1)
    return out


def main():
    S = build()
    if len(sys.argv) > 1:
        picks = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [40, 160, 234, 256, 280, 284, 300, 380]
        sheet = Image.new('RGB', (W * 2 * 2 + 6, H * 2 * ((len(picks) + 1) // 2) + 6 * len(picks)), (255, 0, 255))
        for i, f in enumerate(picks):
            sheet.paste(Image.fromarray(frame(S, f)).resize((W * 2, H * 2), Image.NEAREST), (i % 2 * (W * 2 + 6), i // 2 * (H * 2 + 6)))
        sheet.save(sys.argv[1])
        return
    os.makedirs(OUT, exist_ok=True)
    frames = [frame(S, f) for f in range(N)]
    wav, mp4, gif = (os.path.join(OUT, 'water_v7' + e) for e in ('.wav', '.mp4', '.gif'))
    x = track(N / FPS)
    x = np.int16(x / np.abs(x).max() * 0.88 * 32767)
    with wave.open(wav, 'wb') as fh:
        fh.setnchannels(1)
        fh.setsampwidth(2)
        fh.setframerate(SR)
        fh.writeframes(x.tobytes())
    raw = b''.join(im.tobytes() for im in frames)
    base = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-']
    subprocess.run(base + ['-i', wav, '-vf', 'scale=1920:1080:flags=neighbor', '-c:v', 'libx264', '-preset', 'slow', '-crf', '14',
                           '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', mp4],
                   input=raw, check=True)
    subprocess.run(base + ['-filter_complex', 'fps=24,scale=960:540:flags=neighbor,split[a][b];[a]palettegen=max_colors=96:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle',
                           '-loop', '0', gif], input=raw, check=True)
    os.remove(wav)
    print(N, 'frames', 'mp4 %.1f MB' % (os.path.getsize(mp4) / 1e6), 'gif %.1f MB' % (os.path.getsize(gif) / 1e6))


if __name__ == '__main__':
    main()
