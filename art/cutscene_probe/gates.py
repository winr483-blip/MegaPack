"""Probe: how far a landscape built in code can go. The Dragon Gates in a chasm, five depth layers with parallax, glow
from the cracks, heat haze, ash and embers, a slow tilt up the gates, subtitles in a letterbox, a synthesised drone.

    python gates.py look.png     a few frames only
    python gates.py              out/gates.mp4 (1920x1080, sound) and out/gates.gif
"""
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'warrior-style-probe-v3-971f82', 'art', 'warrior_style_probe', 'v3', 'src'))
import anim  # noqa: E402  (the fast Canvas.mask and the figure rig on the path)
from anim import F, Xf, alive_pose, font, text_mask  # noqa: E402
from lib import Canvas, sweep  # noqa: E402
from palettes import PARCH  # noqa: E402

A = np.array
W, H = 480, 270
FPS = 24
N = 13 * FPS
PAN = 360
BAR = 32
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')

COLD = A([(5, 4, 6), (10, 9, 12), (16, 14, 18), (23, 21, 26), (32, 29, 35), (43, 39, 45), (56, 52, 57), (72, 67, 71),
          (90, 85, 87), (112, 106, 105)], np.uint8)
WARM = A([(34, 13, 12), (56, 18, 14), (82, 25, 16), (112, 35, 19), (144, 50, 23), (176, 70, 31), (206, 100, 47),
          (230, 142, 80), (246, 194, 134)], np.uint8)


# ------------------------------------------------------------------ tools
def bayer8():
    m = A([[0]])
    for _ in range(3):
        m = np.block([[4 * m, 4 * m + 2], [4 * m + 3, 4 * m + 1]])
    return (m + 0.5) / 64.0


BAY = bayer8()


def dither(h, w):
    return BAY[np.arange(h)[:, None] % 8, np.arange(w)[None, :] % 8]


def noise(h, w, cell, seed, octaves=3):
    rng = np.random.default_rng(seed)
    out, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
    for o in range(octaves):
        c = max(1, cell >> o)
        g = rng.random((h // c + 3, w // c + 3)).astype(np.float32)
        im = Image.fromarray(g, 'F').resize(((w // c + 3) * c, (h // c + 3) * c), Image.BILINEAR)
        out += np.asarray(im)[:h, :w] * amp
        tot += amp
        amp *= 0.5
    return out / tot


def line_noise(n, cell, seed, octaves=3):
    rng = np.random.default_rng(seed)
    out, amp, tot = np.zeros(n), 1.0, 0.0
    for o in range(octaves):
        c = max(2, cell >> o)
        pts = rng.random(n // c + 3)
        out += np.interp(np.arange(n) / c, np.arange(len(pts)), pts) * amp
        tot += amp
        amp *= 0.5
    return out / tot - 0.5


def box(a, r):
    r = int(r)
    if r < 1:
        return a
    p = np.pad(a, r, mode='edge')
    c = np.vstack([np.zeros((1, p.shape[1])), np.cumsum(p, 0)])
    p = (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)
    c = np.hstack([np.zeros((p.shape[0], 1)), np.cumsum(p, 1)])
    return (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)


def blur(a, sigma):
    for _ in range(3):
        a = box(a, max(1, round(sigma * 0.9)))
    return a


def grid(h, w):
    return np.mgrid[0:h, 0:w].astype(np.float32)


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def span(f, a, b):
    return min(1.0, max(0.0, (f - a) / max(1.0, b - a)))


def down(m):
    """value of the pixel below"""
    return np.vstack([m[1:], m[-1:]])


def up(m):
    return np.vstack([m[:1], m[:-1]])


def right(m):
    return np.hstack([m[:, 1:], m[:, -1:]])


def left(m):
    return np.hstack([m[:, :1], m[:, :-1]])


class Layer:
    def __init__(self, speed, alpha, cold, warm, hot=None, ids=None):
        self.speed, self.alpha, self.cold, self.warm = speed, alpha, cold, warm
        self.hot, self.ids = hot, ids
        self.B = dither(*alpha.shape)

    def window(self, cam):
        top = int(round(self.speed * PAN * (1 - cam)))
        return slice(top, top + H)


def shade(cold, warm, Bm, pulse, hot=None, flick=None):
    ci = np.clip((cold * (len(COLD) - 1) + Bm).astype(int), 0, len(COLD) - 1)
    out = COLD[ci]
    wi = np.floor(warm * pulse * len(WARM) + Bm - 1.0).astype(int)
    m = wi >= 0
    out[m] = WARM[np.minimum(wi[m], len(WARM) - 1)]
    if hot is not None:
        h = hot * (flick if flick is not None else 1.0)
        hm = h > 0.02
        hi = np.clip((2.4 + h * 5.2 + Bm - 0.5).astype(int), 0, 7)
        out[hm] = WARM[hi[hm]]
    return out


# ------------------------------------------------------------------ the layers
def sky_layer():
    """the far opening of the chasm: ash light above, the deep below"""
    h = H + int(0.3 * PAN)
    yy, xx = grid(h, W)
    rim = 70 - ((xx - 250) / 70.0) ** 2 * 30 + line_noise(W, 22, 1)[None, :] * 22 + line_noise(W, 5, 6, 1)[None, :] * 6
    sky = yy < rim
    cold = np.where(sky, 0.78 - yy / 90.0 * 0.3 + (noise(h, W, 18, 2) - 0.5) * 0.35, 0.1 + noise(h, W, 10, 3) * 0.08)
    cold = np.where(~sky & (yy < rim + 2), 0.35, cold)
    warm = np.clip((yy - h * 0.35) / (h * 0.65), 0, 1) ** 1.6 * 0.42 * (0.85 + noise(h, W, 30, 4) * 0.3)
    warm = np.where(sky, 0, warm)
    return Layer(0.3, np.ones((h, W), bool), cold, warm)


def far_layer():
    """the far walls of the chasm, foggy, warmer below"""
    h = H + int(0.5 * PAN)
    yy, xx = grid(h, W)
    narrow = np.clip(1 - yy / 180.0, 0, 1)
    lx = 96 + narrow * 70 + line_noise(h, 30, 11)[:, None] * 40
    rx = 392 - narrow * 70 + line_noise(h, 30, 12)[:, None] * 40
    alpha = (xx < lx) | (xx > rx)
    edge = np.minimum(np.abs(xx - lx), np.abs(xx - rx))
    strata = np.sin((yy + noise(h, W, 20, 13) * 30) * 0.22) * 0.5 + 0.5
    blocks = noise(h, W, 14, 15)
    cold = 0.13 + strata * 0.08 + blocks * 0.1 + np.clip(1 - yy / 120.0, 0, 1) * 0.1
    warm = (np.clip(yy / h, 0, 1) ** 2.6 * 0.18 * (0.3 + blocks) + np.clip(1 - edge / 3.0, 0, 1) * np.clip(yy / h, 0, 1) * 0.3)
    return Layer(0.5, alpha, cold, warm)


def walk(mask, ids, inten, at, ang, length, rng, cid, power, keep, branch=0.05, wide=0):
    """a crack: a jittery walk that thins out and sometimes splits"""
    x, y = at
    run = 0
    for i in range(int(length)):
        run -= 1
        if run <= 0:
            ang += rng.normal(0, 0.55)
            run = int(rng.integers(3, 9))
        x += np.cos(ang)
        y += np.sin(ang)
        xi, yi = int(round(x)), int(round(y))
        if not (0 <= xi < mask.shape[1] - 1 and 0 <= yi < mask.shape[0]) or not keep[yi, xi]:
            break
        v = power * (1 - 0.6 * i / length)
        for dx in range(1 + (i < wide)):
            mask[yi, xi + dx] = True
            ids[yi, xi + dx] = cid
            inten[yi, xi + dx] = max(inten[yi, xi + dx], v)
        if rng.random() < branch and length - i > 12:
            walk(mask, ids, inten, (x, y), ang + rng.choice([-1, 1]) * rng.uniform(0.5, 1.1), (length - i) * 0.5, rng,
                 cid, v * 0.8, keep, branch * 0.5)


SEAL = (250, 300, 54)
DOOR = (150, 520)                               # top and bottom of the leaves


def gate_layer():
    h = H + int(0.75 * PAN)
    yy, xx = grid(h, W)
    lx = 104 + np.clip((260 - yy) / 260.0, 0, 1) * 22 + line_noise(h, 16, 21)[:, None] * 12
    rx = 396 - np.clip((260 - yy) / 260.0, 0, 1) * 22 + line_noise(h, 16, 22)[:, None] * 12
    top = 66 + line_noise(W, 14, 23)[None, :] * 30 + np.abs(xx - 250) * 0.06
    face = (xx > lx) & (xx < rx) & (yy > top)
    tex = noise(h, W, 6, 24) * 0.7 + noise(h, W, 2, 25, 1) * 0.3
    hm = np.where(face, 0.45 + (noise(h, W, 12, 26) - 0.5) * 0.18, 0.0)

    def rect(x0, y0, x1, y1, v):
        hm[int(y0):int(y1), int(x0):int(x1)] = v

    d0, d1 = DOOR
    rect(118, d0 - 46, 382, d0 - 38, 1.0)       # cornice
    rect(126, d0 - 38, 374, d0 - 4, 0.95)       # lintel
    for k, x in enumerate(range(132, 368, 12)):     # carved teeth along it
        rect(x, d0 - 30, x + 7, d0 - 14, 0.8 if k % 2 else 0.72)
    rect(126, d0 - 4, 374, d0, 0.7)
    rect(140, d0, 168, d1, 1.0)                 # jambs
    rect(332, d0, 360, d1, 1.0)
    for y in range(d0 + 30, d1 - 10, 46):
        rect(140, y, 168, y + 3, 0.78)
        rect(332, y, 360, y + 3, 0.78)
    rect(168, d0, 332, d1, 0.8)                 # the two leaves
    for x0, x1 in ((168, 250), (250, 332)):
        for y0, y1 in ((d0 + 12, d0 + 70), (d0 + 80, 236), (364, 430), (440, d1 - 12)):
            rect(x0 + 8, y0, x1 - 8, y1, 0.86)
            rect(x0 + 11, y0 + 3, x1 - 11, y1 - 3, 0.64)
        for y in range(d0 + 6, d1 - 4, 12):
            for sx in (x0 + 3, x1 - 5):
                rect(sx, y, sx + 2, y + 2, 0.98)
    for k, y in enumerate((d1, d1 + 7, d1 + 13)):   # steps up to it
        rect(150 - k * 16, y, 350 + k * 16, y + 7 - (k == 2), 0.9 - k * 0.08)
    cx, cy, r = SEAL
    dd = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    hm[dd < r + 4] = 0.74
    hm[(dd < r) & (dd > r - 8)] = 0.94
    hm[(dd < r - 8)] = 0.6
    ang = np.arctan2(yy - cy, xx - cx)
    hm[(dd < r) & (dd > r - 8) & (np.abs(((ang / (2 * np.pi) * 32) % 1) - 0.5) < 0.12)] = 0.82
    cv = Canvas(W, h, (0, 0, 0))
    relief = np.zeros((h, W), bool)
    groove = np.zeros((h, W), bool)
    import emblems as E
    for p in E.dragon_parts(Xf((r - 10) / 36.0, cx, cy)):
        m = cv.mask(p.polys, p.thr)
        if p.role.startswith('line'):
            groove |= m
        else:
            relief |= m
    hm[relief] = 0.9
    hm[groove & relief] = 0.7

    # the seam between the leaves, the light under them, the cracks
    rng = np.random.default_rng(7)
    cracks = np.zeros((h, W), bool)
    ids = np.zeros((h, W), np.int16)
    inten = np.zeros((h, W), np.float32)
    keep = face.copy()
    seam = (xx >= 249) & (xx <= 250) & (yy >= d0) & (yy < d1)
    hot = np.where(seam, 0.62 + 0.38 * noise(h, W, 9, 31, 2), 0.0).astype(np.float32)
    hot[(yy >= d1 - 2) & (yy < d1) & (xx >= 168) & (xx < 332)] = 0.9
    ids[seam] = 1
    cid = 2
    for _ in range(9):                          # from the seam
        y = rng.uniform(d0 + 10, d1 - 10)
        walk(cracks, ids, inten, (249.5, y), (np.pi if rng.random() < 0.5 else 0) + rng.normal(0, 0.6), rng.uniform(12, 44),
             rng, cid, rng.uniform(0.45, 0.85), keep, branch=0.03)
        cid += 1
    for _ in range(5):                          # from the bottom
        x = rng.uniform(160, 340)
        walk(cracks, ids, inten, (x, d1 - 1), -np.pi / 2 + rng.normal(0, 0.5), rng.uniform(20, 70), rng, cid, rng.uniform(0.45, 0.8), keep, branch=0.02)
        cid += 1
    for at, a0, L in (((214, d0 - 46), 1.75, 150), ((356, d0 - 40), 1.5, 190)):
        walk(cracks, ids, inten, at, a0, L, rng, cid, 0.95, keep, branch=0.015, wide=30)   # the great splits
        cid += 1
    for _ in range(10):                         # old, darker ones in the rock around it
        walk(cracks, ids, inten, (rng.uniform(lx.min() + 20, rx.max() - 20), rng.uniform(top.max(), h)),
             rng.uniform(0, 6.28), rng.uniform(10, 30), rng, cid, rng.uniform(0.12, 0.25), keep, branch=0.0)
        cid += 1
    hot = np.maximum(hot, inten)
    hm[cracks | seam] = 0.1

    src = hot.astype(np.float64)
    L = blur(src, 3) * 1.0 + blur(src, 12) * 5.0 + blur(src, 40) * 22.0
    L = np.clip(L / np.percentile(L[face], 99.0), 0, 1.2) ** 0.8
    abyss = np.clip((yy - 330) / 210.0, 0, 1) ** 1.5 * 0.3
    e_down = np.clip((hm - down(hm)) * 6, -1, 1)
    e_up = np.clip((hm - up(hm)) * 6, -1, 1)
    e_side = np.clip(np.where(xx < 250, hm - right(hm), hm - left(hm)) * 6, -1, 1)
    skylight = np.clip(1 - yy / 260.0, 0, 1)
    strata = np.where(hm < 0.5, np.sin((yy + noise(h, W, 16, 27) * 26) * 0.35) * 0.06, 0)
    cold = 0.27 + (tex - 0.5) * 0.2 + (hm - 0.6) * 0.6 + strata + np.clip(e_up, 0, 1) * 0.3 - np.clip(-e_down, 0, 1) * 0.16
    cold -= np.clip(-e_side, 0, 1) * 0.1
    cold *= 0.72 + 0.28 * np.clip(L * 1.4 + skylight, 0, 1)
    warm = (L * (0.26 + 0.75 * np.clip(e_down, 0, 1) + 0.55 * np.clip(e_side, 0, 1)) * (0.8 + 0.4 * tex)
            + abyss * (0.5 + tex * 0.5) * (0.4 + np.clip(e_down, 0, 1)))
    warm = np.where(hm < 0.2, warm * 0.4, warm)
    alpha = face | (hm > 0)
    return Layer(0.75, alpha, cold, warm, hot, ids), L


def near_layer():
    """the near walls of the chasm, nearly black, with a red edge towards the gates"""
    h = H + PAN
    yy, xx = grid(h, W)
    over = np.clip((200 - yy) / 200.0, 0, 1) ** 1.3
    lx = 46 + over * 84 + line_noise(h, 24, 41)[:, None] * 34 + line_noise(h, 6, 42, 1)[:, None] * 6
    rx = 436 - over * 84 + line_noise(h, 24, 43)[:, None] * 34 + line_noise(h, 6, 44, 1)[:, None] * 6
    alpha = (xx < lx) | (xx > rx)
    edge = np.where(xx < 250, lx - xx, xx - rx)
    low = np.clip(yy / h, 0, 1)
    cold = 0.06 + noise(h, W, 8, 45) * 0.08 + np.clip(1 - edge / 3.0, 0, 1) * 0.1 * (1 - low)
    warm = np.clip(1 - edge / 2.5, 0, 1) * (0.28 + 0.5 * low) + np.clip(1 - edge / 14.0, 0, 1) * low ** 1.5 * 0.3
    return Layer(1.0, alpha, cold, warm)


LEDGE_TOP = 790


def ledge_y(x):
    return LEDGE_TOP + int(round(line_noise(W, 18, 51)[int(x)] * 8 + (x / 240.0) ** 4 * 6))


def fg_layer():
    """the ledge he stands on and a few rocks that pass close to the eye"""
    h = H + int(1.6 * PAN)
    yy, xx = grid(h, W)
    surf = LEDGE_TOP + line_noise(W, 18, 51)[None, :] * 8 + (xx / 240.0) ** 4 * 6
    end = 236 + (yy - LEDGE_TOP) * 0.35 + line_noise(h, 6, 52, 2)[:, None] * 5
    ledge = (yy > surf) & (xx < end)
    rocks = np.zeros((h, W), bool)
    for x0, y0, y1, side, seed in ((0, 380, 540, -1, 53), (480, 150, 330, 1, 54), (0, 40, 120, -1, 55)):
        span_ = y1 - y0
        t = np.clip((yy - y0) / span_, 0, 1)
        reach = np.clip(np.sin(t * np.pi), 0, 1) ** 0.7 * 46 + line_noise(h, 8, seed, 2)[:, None] * 10
        rocks |= (yy > y0) & (yy < y1) & ((xx < reach) if side < 0 else (xx > W - reach))
    alpha = ledge | rocks
    edge_top = ledge & ~up(ledge)
    lit_side = alpha & ~right(alpha)
    cold = 0.03 + noise(h, W, 6, 56) * 0.06
    warm = np.where(edge_top, 0.42, 0.0) + np.where(lit_side, 0.3, 0.0) + np.where(ledge & up(edge_top) & (BAYS(h) < 0.4), 0.2, 0.0)
    return Layer(1.6, alpha, cold, warm)


def BAYS(h):
    return dither(h, W)


# ------------------------------------------------------------------ the swordsman and his broken blade
_CACHE = {}


def swordsman(g):
    if g in _CACHE:
        return _CACHE[g]
    cv = Canvas(140, 140, (255, 0, 255))
    J = alive_pose(F.pose_calm(), g / 3.4, 3.2)
    anim.render_figure(cv, F.warrior(J, Xf(0.5, 70, 8), sword=True), PARCH, light=(1, -1), rim2=False)
    m = ~np.all(cv.img == A((255, 0, 255), np.uint8), axis=2)
    rows = np.nonzero(m.any(1))[0]
    _CACHE[g] = (m, rows.max())
    return _CACHE[g]


def put_swordsman(img, f, y_screen):
    m, foot = swordsman(f - f % 2)
    x0 = 128 - 70
    y0 = y_screen - foot
    hh, ww = m.shape
    ys, xs = np.nonzero(m)
    ys, xs = ys + y0, xs + x0
    ok = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W)
    img[ys[ok], xs[ok]] = (8, 6, 8)
    rim = m & ~right(m)
    rim2 = m & ~right(right(m)) & ~rim
    low = m & ~down(m)
    for mm, col in ((rim2, WARM[1]), (low, WARM[2]), (rim, WARM[4])):
        ys, xs = np.nonzero(mm)
        ys, xs = ys + y0, xs + x0
        ok = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W)
        if mm is rim2:
            ok &= BAY[ys % 8, xs % 8] < 0.5
        img[ys[ok], xs[ok]] = col


def put_blade(img, y_screen, f):
    cv = Canvas(40, 40, (255, 0, 255))
    base = A([18.0, 38.0])
    tip = base + A([7.0, -24.0])
    cv.put(cv.mask(sweep([base, (base + tip) / 2, tip], [1.6, 1.4, 0.4], 6)), (12, 10, 12))
    guard = base + (tip - base) * 0.82
    cv.put(cv.mask(sweep([guard + A([-4, -1.2]), guard + A([4, 1.2])], [1.1, 1.1], 4)), (12, 10, 12))
    hilt = tip + (tip - base) * 0.12
    cv.put(cv.mask(sweep([guard, hilt], [1.0, 0.8], 4)), (18, 14, 16))
    m = ~np.all(cv.img == A((255, 0, 255), np.uint8), axis=2)
    ys, xs = np.nonzero(m)
    y0, x0 = y_screen - 38, 150 - 18
    rim = m & ~right(m)
    for mm, col in ((m, None), (rim, WARM[3])):
        ys, xs = np.nonzero(mm)
        ys, xs = ys + y0, xs + x0
        ok = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W)
        img[ys[ok], xs[ok]] = cv.img[ys[ok] - y0, xs[ok] - x0] if col is None else col
    crack = (int(base[0] + 3), int(base[1] - 9))
    y, x = crack[1] + y0, crack[0] + x0
    if 0 <= y < H and 0 <= x < W:
        img[y, x] = WARM[5 + int(np.sin(f / 5.0) > 0.4)]


# ------------------------------------------------------------------ ash and embers
RNG = np.random.default_rng(17)
ASH = [dict(x=RNG.uniform(0, W), y=RNG.uniform(0, H + 40), d=RNG.uniform(0.3, 1.9), v=RNG.uniform(0.1, 0.32),
            sway=RNG.uniform(1, 6), ph=RNG.uniform(0, 6.28), w=RNG.uniform(0.02, 0.06)) for _ in range(170)]
EMBER = [dict(x=RNG.uniform(60, 420), y=RNG.uniform(0, H + 60), d=RNG.uniform(0.45, 1.5), v=RNG.uniform(0.25, 0.8),
              sway=RNG.uniform(2, 9), ph=RNG.uniform(0, 6.28), w=RNG.uniform(0.03, 0.08), life=RNG.uniform(0.5, 1.0))
         for _ in range(52)]


def particles(img, f, cam, front):
    for p in ASH:
        if (p['d'] >= 1.0) != front:
            continue
        y = (p['y'] + p['v'] * p['d'] * f + cam * PAN * p['d']) % (H + 40) - 20
        x = (p['x'] + np.sin(f * p['w'] + p['ph']) * p['sway'] - f * 0.12 * p['d']) % W
        xi, yi = int(x), int(y)
        big = p['d'] > 1.45
        if 0 <= yi < H - 1 and 0 <= xi < W - 1:
            if p['d'] < 0.7 and p['ph'] > 2.5:
                continue
            col = (44, 41, 44) if p['d'] < 0.7 else (78, 73, 74) if p['d'] < 1.2 else (118, 100, 92)
            img[yi:yi + 1 + big, xi:xi + 1 + big] = col
    for p in EMBER:
        if (p['d'] >= 1.0) != front:
            continue
        travel = (p['y'] - p['v'] * p['d'] * f - cam * PAN * p['d'] * -1) % (H + 60)
        y = travel - 30
        age = 1 - travel / (H + 60)
        x = (p['x'] + np.sin(f * p['w'] + p['ph']) * p['sway']) % W
        xi, yi = int(x), int(y)
        if age > p['life'] or not (0 <= yi < H - 1 and 0 <= xi < W - 1):
            continue
        heat = 1 - age / p['life']
        k = 3 + int(heat * 4 + (np.sin(f * 0.7 + p['ph'] * 3) > 0.6))
        img[yi, xi] = WARM[min(k, 7)]
        if p['d'] > 1.2 and heat > 0.5:
            img[yi + 1, xi] = WARM[max(0, k - 3)]


# ------------------------------------------------------------------ the words
LINES = [(20, 118, ['О четвёртом пути говорят шёпотом.']),
         (136, 286, ['Его принесли снизу — от старых Врат,', 'где боль не обходят, а копят в себе.'])]
YY, XX = np.mgrid[0:H, 0:W]
BS = dither(H, W)


def subtitles(img, f):
    face = font('palab.ttf', 13)
    for a, b, lines in LINES:
        t = min(span(f, a, a + 12), 1 - span(f, b - 10, b))
        if t <= 0:
            continue
        for i, line in enumerate(lines):
            y = H - BAR + (9 if len(lines) == 1 else 2 + i * 14)
            x = int((W - face.getlength(line)) / 2)
            m = text_mask(W, H, (x, y), line, face) & (BS < t)
            sh = (np.roll(m, 1, 0) | np.roll(m, 1, 1)) & ~m
            img[sh] = (0, 0, 0)
            img[m] = (200, 188, 174)


VIGNETTE = ((XX - W / 2) / (W * 0.58)) ** 2 + ((YY - H / 2) / (H * 0.62)) ** 2


# ------------------------------------------------------------------ one frame
def camera(f):
    return ease(span(f, 30, N - 50))


def build():
    sky, far, near, fg = sky_layer(), far_layer(), near_layer(), fg_layer()
    gate, light = gate_layer()
    return dict(sky=sky, far=far, gate=gate, near=near, fg=fg, light=light)


def frame(S, f):
    cam = camera(f)
    t = f
    pulse = 0.9 + 0.07 * np.sin(t / 23.0) + 0.03 * np.sin(t / 6.9)
    img = np.zeros((H, W, 3), np.uint8)
    for name in ('sky', 'far', 'gate'):
        L = S[name]
        win = L.window(cam)
        a, c, w, B = L.alpha[win], L.cold[win], L.warm[win], L.B[win]
        hot = flick = None
        if L.hot is not None:
            hot = L.hot[win]
            ids = L.ids[win]
            table = 0.78 + 0.22 * np.sin(t * (0.05 + (np.arange(4096) % 7) * 0.013) + np.arange(4096) * 1.7)
            flick = table[ids]
        rgb = shade(c, w, B, pulse, hot, flick)
        if name == 'gate':                      # heat haze: rows above the glow waver by a pixel
            Lw = S['light'][win]
            strength = np.clip(Lw.mean(1) * 2.2, 0, 1)
            rows = np.arange(H) + win.start
            offs = np.round(np.sin(rows * 0.31 - t * 0.27) * 1.2 * strength).astype(int)
            cols = np.clip(np.arange(W)[None, :] - offs[:, None], 0, W - 1)
            rgb = rgb[np.arange(H)[:, None], cols]
            a = a[np.arange(H)[:, None], cols]
        img[a] = rgb[a]
    particles(img, f, cam, front=False)
    for name in ('near', 'fg'):
        L = S[name]
        win = L.window(cam)
        a = L.alpha[win]
        rgb = shade(L.cold[win], L.warm[win], L.B[win], pulse)
        img[a] = rgb[a]
        if name == 'fg':
            ly = LEDGE_TOP - win.start
            put_blade(img, ly + 2, f)
            put_swordsman(img, f, ly + 1)
    particles(img, f, cam, front=True)
    dark = (VIGNETTE - 0.42) * 1.6 > BS
    img[dark] = (img[dark] * 0.55).astype(np.uint8)
    fade = span(f, 0, 20) * (1 - span(f, N - 16, N))
    if fade < 1:
        img[BS >= fade] = (3, 2, 3)
    img[:BAR] = (3, 2, 3)
    img[H - BAR:] = (3, 2, 3)
    subtitles(img, f)
    return img


# ------------------------------------------------------------------ the sound: the stone hums, and little else
SR = 44100


def drone(seconds):
    t = np.arange(int(SR * seconds)) / SR
    rng = np.random.default_rng(5)
    hum = (np.sin(2 * np.pi * 41 * t) * 0.5 + np.sin(2 * np.pi * 41.6 * t) * 0.4 + np.sin(2 * np.pi * 82.3 * t) * 0.28
           + np.sin(2 * np.pi * 123.1 * t + np.sin(t * 0.7)) * 0.16 + np.sin(2 * np.pi * 164.5 * t) * 0.07)
    hum *= 0.75 + 0.25 * np.sin(2 * np.pi * 0.11 * t)
    brown = np.cumsum(rng.standard_normal(len(t)))
    brown -= np.convolve(brown, np.ones(4001) / 4001, 'same')
    brown /= np.abs(brown).max() + 1e-9
    wind = brown * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t + 1)) * 0.5
    out = hum * 0.6 + wind
    env = np.clip((t - 0.9) / 2.2, 0, 1) * np.clip((seconds - t) / 1.2, 0, 1)
    out *= env
    for at, size in ((3.4, 1.0), (7.6, 0.7), (10.3, 0.85)):       # stone giving way somewhere
        n = int(SR * 0.9)
        crumble = np.zeros(n)
        for _ in range(int(60 * size)):
            i = int(rng.uniform(0, n * rng.uniform(0.2, 1)))
            k = np.arange(min(400, n - i))
            crumble[i:i + len(k)] += rng.standard_normal(len(k)) * np.exp(-k / 60.0) * rng.uniform(0.2, 1)
        crumble *= np.exp(-np.arange(n) / (SR * 0.35))
        i = int(SR * at)
        out[i:i + n] += crumble[:len(out) - i] * 0.22 * size
    for _ in range(40):                                               # embers ticking
        i = int(rng.uniform(SR * 1.5, len(t) - SR))
        k = np.arange(120)
        out[i:i + 120] += rng.standard_normal(120) * np.exp(-k / 14.0) * rng.uniform(0.02, 0.07) * env[i]
    return out


def write_wav(path, x):
    x = np.int16(x / max(1e-9, np.abs(x).max()) * 0.85 * 32767)
    with wave.open(path, 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(x.tobytes())


def main():
    S = build()
    if len(sys.argv) > 1:
        picks = [0, 26, 70, 120, 170, 220, 262, 300]
        sheet = Image.new('RGB', (W * 2 * 2 + 6, H * 2 * 4 + 18), (255, 0, 255))
        for i, f in enumerate(picks):
            sheet.paste(Image.fromarray(frame(S, f)).resize((W * 2, H * 2), Image.NEAREST), (i % 2 * (W * 2 + 6), i // 2 * (H * 2 + 6)))
        sheet.save(sys.argv[1])
        return
    os.makedirs(OUT, exist_ok=True)
    wav, mp4, gif = (os.path.join(OUT, 'gates' + e) for e in ('.wav', '.mp4', '.gif'))
    write_wav(wav, drone(N / FPS))
    raw = b''.join(frame(S, f).tobytes() for f in range(N))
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
