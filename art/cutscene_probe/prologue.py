"""The prologue: before the four ways. A field after an old battle at dusk, broken shields and spears, banners still
flapping, and on the horizon the carcass of something far bigger than any man. A survivor kneels by a sword stuck in
the earth, gets up, pulls: it comes out far too easily - it is only half a sword - and he staggers back. Night: a
whetstone, a wrapped hand, three strokes along what is left of the edge, sparks; the last spark goes up and up and
turns into the light of the dawn the next scene opens on.

    python prologue.py look.png [frames]
    python prologue.py                  out/prologue.mp4 (1920x1080, sound) and out/prologue.gif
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
from sword import lerp_stops, stretched, band, rig_mask, Layer  # noqa: E402
from sword2 import shifted, spring  # noqa: E402
import water as WA  # noqa: E402
from water import arm_ik, rot, line, dot  # noqa: E402

A = np.array
W, H, BAR, FPS = G.W, G.H, G.BAR, 24
LW, LH = 960, 540
N = 13 * FPS
OUT = G.OUT
SR = 44100

# ------------------------------------------------------------------ timing
CUT1, CUT2 = 84, 158                                     # wide pan | the survivor | the whetstone
RISE, PULL, POP = 100, 112, 128
STROKES = [178, 210, 242]                                # the moment each stroke starts to drive
SPARK = 262                                              # the last spark leaves the stone
WHITE = 296

SHOTS = [(0, CUT1, (300, 330, 1.36), (560, 332, 1.46)),
         (CUT1, CUT2, (652, 352, 2.45), (650, 346, 2.6))]

# ------------------------------------------------------------------ palette: dusk ash, embers, leather, steel
PAL = A([(5, 6, 9), (9, 11, 16), (13, 16, 23), (18, 22, 31), (24, 29, 40), (32, 38, 51), (42, 49, 63), (54, 62, 77),
         (68, 76, 91), (86, 93, 107), (108, 114, 126), (134, 138, 146), (166, 168, 172), (204, 204, 204),
         (40, 22, 18), (66, 34, 24), (100, 50, 30), (142, 72, 36), (186, 104, 50), (226, 148, 76), (250, 196, 124),
         (255, 236, 196), (255, 250, 236),
         (34, 26, 24), (52, 40, 34), (76, 58, 46), (104, 80, 60), (134, 106, 80),
         (70, 26, 24), (104, 38, 30), (172, 180, 186), (222, 228, 230)], np.float32)
INK = (6, 7, 10)
HAZE = A([62, 64, 74], np.float32)
EMBER = A([255, 160, 80], np.float32)
STEEL, STEEL2 = (172, 180, 186), (222, 228, 230)
LEATHER = [(18, 14, 14), (34, 26, 24), (52, 40, 34), (76, 58, 46), (104, 80, 60)]


def quantize(rgb, Bm):
    j = rgb + (Bm[..., None] - 0.5) * 16
    d = ((j[..., None, :] - PAL[None, None]) ** 2).sum(-1)
    return PAL[d.argmin(-1)].astype(np.uint8)


YY, XX = np.mgrid[0:LH, 0:LW].astype(np.float32)
HORIZON, MIDLINE, GROUND = 300, 336, 420
GLOW_X = 600                                             # the last of the sun, right behind the carcass


# ------------------------------------------------------------------ layers
# No battle any more: a quiet valley at sundown, Terraria-like layers (sky, mountains, wooded hills, the near slope),
# and across the hills the bones of something enormous that fell here long ago and has been grown over since.
# Everything is lit from the low sun on the left, so the bones have a lit side and a shadow side, not a flat silhouette.
from scipy.ndimage import distance_transform_edt as EDT, gaussian_filter, binary_erosion  # noqa: E402

BONE = [(30, 24, 34), (52, 42, 52), (86, 70, 72), (132, 104, 94), (200, 152, 118)]
BONE_FG = [(6, 6, 10), (12, 12, 18), (20, 18, 26), (36, 30, 38), (120, 84, 70)]
BONE_FAR = [(20, 18, 30), (30, 28, 42), (44, 40, 56), (64, 56, 68), (96, 78, 80)]
IRON = [(12, 12, 16), (26, 26, 32), (46, 44, 52), (80, 74, 80), (150, 116, 96)]
MOUNT = [(26, 26, 44), (40, 36, 60), (62, 50, 78), (104, 72, 92), (170, 108, 104)]
HILLS = [(18, 22, 34), (26, 30, 46), (38, 40, 58), (58, 54, 72), (96, 76, 82)]
TURF = [(12, 18, 22), (18, 28, 28), (28, 42, 34), (46, 60, 42), (84, 84, 56)]
WOOD = [(8, 14, 16), (14, 24, 24), (22, 36, 30), (38, 54, 38), (70, 80, 50)]
GRASS = [(10, 14, 14), (18, 26, 22), (30, 42, 30), (50, 66, 40), (98, 102, 58)]
DIRT = [(16, 12, 14), (28, 22, 24), (44, 34, 34), (66, 50, 44), (100, 72, 56)]
SKYC = [(8, 10, 20), (14, 18, 34), (24, 28, 52), (44, 40, 70), (86, 58, 84), (150, 84, 82), (214, 126, 86), (250, 186, 120),
        (255, 226, 170), (200, 208, 220), (150, 160, 180)]
PAL = np.concatenate([PAL, A(BONE + BONE_FAR + BONE_FG + IRON + MOUNT + HILLS + TURF + WOOD + GRASS + DIRT + SKYC, np.float32)])
HAZE = A([70, 62, 84], np.float32)
GLOW_X, GLOW_Y = 100, 224                                # the sun, low on the left (sky layer coordinates)
RNG_L = np.random.default_rng(2024)


def volume(mask, ramp, light=(-0.8, -0.45), lz=0.62, R=9.0, outline=True, bias=0.0):
    """a form, not a flat fill: the mask gets a rounded profile, each pixel is lit by the low sun on the left, and the
    light is put down in the ramp's own few tones; the edge away from the light gets a darker line of the same hue"""
    if not mask.any():
        return np.zeros(mask.shape + (3,), np.float32)
    d = EDT(mask)
    h = gaussian_filter(np.sqrt(np.minimum(d, R) / R), 1.2)
    gy, gx = np.gradient(h)
    nx, ny = -gx * R * 0.9, -gy * R * 0.9
    n = np.sqrt(nx * nx + ny * ny + 1)
    L = A([light[0], light[1], lz])
    L = L / np.linalg.norm(L)
    lam = np.clip((nx * L[0] + ny * L[1] + L[2]) / n + bias, 0, 1)
    idx = np.clip(np.round(lam ** 1.3 * (len(ramp) - 1) + 0.15).astype(int), 0, len(ramp) - 1)
    rgb = A(ramp, np.float32)[idx]
    if outline:
        edge = mask & ~binary_erosion(mask, iterations=2)
        dark = edge & (nx * L[0] + ny * L[1] < 0.05)
        rgb[dark] = A(ramp[0], np.float32) * 0.7
    return rgb


def tube(d, pts, r0, r1, steps=6):
    """a bone or a horn along a path, thick at the root and thin at the tip"""
    pts = [A(p, float) for p in pts]
    seg = []
    for a, b in zip(pts[:-1], pts[1:]):
        for t in np.linspace(0, 1, steps, endpoint=False):
            seg.append(a + (b - a) * t)
    seg.append(pts[-1])
    for i, p in enumerate(seg):
        r = r0 + (r1 - r0) * i / (len(seg) - 1)
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=255)


def bez(p0, p1, p2, n=12):
    p0, p1, p2 = A(p0, float), A(p1, float), A(p2, float)
    return [tuple((1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2) for t in np.linspace(0, 1, n)]


def canvas():
    im = Image.new('L', (LW, LH), 0)
    return im, ImageDraw.Draw(im)


def mask_of(im):
    return np.asarray(im) > 0


class Paint:
    """paints shaded forms back to front into one layer"""
    def __init__(self):
        self.rgb = np.zeros((LH, LW, 3), np.float32)
        self.a = np.zeros((LH, LW), bool)

    def put(self, m, ramp, **kw):
        c = volume(m, ramp, **kw)
        self.rgb[m] = c[m]
        self.a |= m

    def haze(self, base_y, depth, amount):
        """mist lying in the low ground: thickest at the layer's foot"""
        k = np.clip((YY - (base_y - depth)) / depth, 0, 1) * amount
        self.rgb = self.rgb * (1 - k[..., None]) + HAZE * k[..., None]


def sky():
    t = np.clip((YY - 20) / (HORIZON - 20), 0, 1)
    rgb = lerp_stops(t, [(0, (8, 10, 20)), (0.45, (16, 20, 38)), (0.7, (36, 34, 62)), (0.88, (90, 58, 84)), (1, (160, 88, 82))])
    dx, dy = XX - GLOW_X, YY - GLOW_Y
    glow = np.exp(-(dx / 300.0) ** 2 - (dy / 120.0) ** 2)
    rgb += glow[..., None] * A([120, 64, 26])
    rgb += np.exp(-(dx ** 2 + dy ** 2) / 2400.0)[..., None] * A([90, 60, 30])
    sun = dx ** 2 + dy ** 2 < 26 ** 2
    rgb[sun] = (255, 226, 170)
    rgb[sun & (dx ** 2 + dy ** 2 > 22 ** 2)] = (250, 186, 120)
    cl = stretched(LH, LW, 150, 5, 5)                    # long thin clouds, lit from under where the sun reaches
    streak = (cl > 0.62) & (YY < HORIZON - 20) & (YY > 60)
    rgb[streak] = rgb[streak] * 0.5 + A([20, 18, 34]) * 0.5
    under = streak & ~np.roll(streak, -1, 0)
    lit = np.exp(-((XX - GLOW_X) / 380.0) ** 2) * np.clip((YY - 60) / 200, 0, 1)
    rgb[under] += A([150, 80, 40]) * lit[under][..., None]
    cross = (np.abs(YY - GLOW_Y + 4) < 2.5) & (np.abs(XX - GLOW_X) < 60)       # one thin cloud across the sun
    rgb[cross] = (150, 84, 82)
    r = np.random.default_rng(7)                          # stars, only where the sky has gone dark
    for _ in range(260):
        x, y = int(r.uniform(0, LW)), int(r.uniform(0, 200))
        if XX[0, x] > GLOW_X + 200 or y < 90:
            b = r.uniform(0.4, 1.0)
            rgb[y, x] = A([200, 208, 220]) * b
    mx, my = 790, 92                                     # the moon, a thin one
    dm = (XX - mx) ** 2 + (YY - my) ** 2
    moon = (dm < 15 ** 2) & ((XX - mx + 6) ** 2 + (YY - my + 3) ** 2 > 13 ** 2)
    rgb[moon] = (200, 208, 220)
    rgb += np.exp(-dm / 900.0)[..., None] * A([20, 22, 30])
    return rgb


def mountains():
    P = Paint()
    ridge = np.full(LW, HORIZON - 30.0)
    r = np.random.default_rng(5)
    for x0, hgt, w in ((40, 70, 120), (180, 110, 150), (330, 80, 110), (470, 130, 170), (640, 95, 130), (790, 140, 160),
                       (930, 90, 120)):
        xs = np.arange(LW)
        peak = HORIZON - 30 - hgt * np.clip(1 - np.abs(xs - x0) / w, 0, 1) ** 1.2
        ridge = np.minimum(ridge, peak)
    ridge += noise(1, LW, 14, 3)[0] * 8 - 4
    m = YY > ridge[None, :]
    P.put(m, MOUNT, R=34, light=(-0.9, -0.2), lz=0.45)
    snow = m & (YY < ridge[None, :] + 10) & (ridge[None, :] < HORIZON - 110)
    P.rgb[snow & (P.rgb.sum(-1) > 200)] = (200, 170, 170)
    P.haze(HORIZON, 70, 0.75)
    P.rgb = P.rgb * 0.7 + A([48, 46, 76]) * 0.3           # far off, gone blue in the air
    return P


def far_hills():
    P = Paint()
    top = HORIZON - 12 + (noise(1, LW, 90, 17)[0] - 0.5) * 30
    m = YY > top[None, :]
    im, d = canvas()
    r = np.random.default_rng(12)
    for x in np.arange(0, LW, 7) + r.uniform(-3, 3, len(np.arange(0, LW, 7))):    # a fringe of tiny trees on the crest
        y = top[int(np.clip(x, 0, LW - 1))]
        if r.random() < 0.7:
            h = r.uniform(5, 12)
            d.polygon([(x - 3, y + 2), (x, y - h), (x + 3, y + 2)], fill=255)
    m |= mask_of(im)
    P.put(m, HILLS, R=10)
    P.haze(HORIZON + 10, 40, 0.6)
    return P


SKULL = dict(eye=(456, 236), spear_top=(352, 142))


def colossus():
    """the fallen one: a long horned skull lying on its left cheek, a spine of plated vertebrae arching over the hill,
    ribs like the frame of a wrecked ship, a clawed forefoot, a broken war-spear in its eye, chains still pegged to
    the ground. Grass and small trees have grown on it."""
    P = Paint()
    spine = bez((528, 262), (700, 150), (960, 292), 16)
    # far ribs, in shadow
    for k, i in enumerate(range(3, 13)):
        s = A(spine[i])
        im, d = canvas()
        bow = 40 - abs(i - 7) * 2.5
        tube(d, bez(s + (9, 2), s + (9 - bow * 0.8, 40), s + (2, 300 - s[1]), 12), 3, 2)
        P.put(mask_of(im), BONE_FAR, R=3, lz=0.4)
    # the hill it lies on
    top = 298 + (noise(1, LW, 70, 23)[0] - 0.5) * 10
    hill = YY > top[None, :]
    P.put(hill, TURF, R=14, light=(-0.6, -0.8))
    # the spine: each vertebra its own form, a plate standing up from each
    for i, p in enumerate(spine[1:], 1):
        p = A(p)
        rr = 7.5 - i * 0.25
        im, d = canvas()
        d.ellipse([p[0] - rr, p[1] - rr * 0.75, p[0] + rr * 0.8, p[1] + rr * 0.75], fill=255)
        sh = 24 - i * 1.0                                 # a dorsal spike, swept back
        d.polygon([(p[0] - rr * 0.5, p[1] - rr * 0.5), (p[0] + sh * 0.35, p[1] - sh), (p[0] + rr * 0.6, p[1] - rr * 0.4)], fill=255)
        P.put(mask_of(im), BONE, R=4, lz=0.55)
    # near ribs, some broken
    for k, i in enumerate(range(3, 13)):
        s = A(spine[i])
        im, d = canvas()
        bow = 40 - abs(i - 7) * 2.5
        path = bez(s + (-2, 6), s + (-bow, 46), s + (-10, 302 - s[1]), 12)
        if k in (2, 6, 8):                                # broken: a jagged stump, the rest lying in the grass
            path = path[:7 if k != 6 else 5]
        tube(d, path, 3.6, 2.4)
        P.put(mask_of(im), BONE, R=3, lz=0.55)
    # the forefoot, three long claws dug into the ground
    im, d = canvas()
    tube(d, [(600, 262), (586, 286), (572, 300)], 9, 7)
    for c in ((-16, 0), (0, 4), (14, 2)):
        tube(d, bez((572, 298), (550 + c[0], 300 + c[1] - 14), (530 + c[0] * 1.6, 306 + c[1]), 6), 4.5, 1)
    P.put(mask_of(im), BONE, R=5)
    # the skull
    im, d = canvas()
    d.polygon([(395, 302), (392, 270), (410, 240), (440, 222), (478, 212), (514, 220), (536, 244), (540, 274), (526, 298), (500, 306)], fill=255)
    d.polygon([(300, 290), (306, 274), (340, 262), (380, 248), (414, 240), (424, 294), (402, 300), (340, 298)], fill=255)
    d.polygon([(410, 238), (430, 226), (446, 214), (440, 236)], fill=255)                  # brow ridge
    sk = mask_of(im)
    for (x0, y0, x1, y1) in ((446, 228, 470, 250), (488, 236, 518, 262), (318, 266, 332, 276)):   # eye, temple, nostril: open
        h = Image.new('L', (LW, LH), 0)
        ImageDraw.Draw(h).ellipse([x0, y0, x1, y1], fill=255)
        sk &= ~mask_of(h)
    P.put(sk, BONE, R=9, lz=0.55)
    cheek = sk & (np.abs((YY - 276) - (XX - 400) * -0.12) < 1.0) & (XX > 360) & (XX < 500)   # the line of the jaw hinge
    P.rgb[cheek] = BONE[1]
    under = sk & ~np.roll(sk, -3, 0)
    P.rgb[under] = BONE[0]
    eye = Image.new('L', (LW, LH), 0)
    ImageDraw.Draw(eye).ellipse([446, 228, 470, 250], fill=255)
    em = mask_of(eye)
    P.rgb[em] = BONE[0]
    P.a |= em
    teeth = np.zeros((LH, LW), bool)
    for x in range(312, 412, 9):                          # teeth, down from the upper jaw and up from the sunk lower one
        im, d = canvas()
        y = 294 + (x - 312) * 0.06
        d.polygon([(x, y - 2), (x + 3, y + 9), (x + 6, y - 2)], fill=255)
        if x < 396:
            d.polygon([(x + 4, 306), (x + 6.5, 298), (x + 9, 306)], fill=255)
        teeth |= mask_of(im)
    P.put(teeth, BONE, R=2, outline=False, bias=0.15)
    # horns
    for pts, r0, r1, ramp in (([(520, 236), (560, 214), (596, 210), (628, 220)], 9, 2, BONE_FAR),
                              ([(498, 222), (516, 192), (544, 168), (580, 152), (618, 148), (644, 156)], 12, 2.5, BONE)):
        im, d = canvas()
        tube(d, pts, r0, r1, 10)
        hm = mask_of(im)
        P.put(hm, ramp, R=6, lz=0.55)
        for t in np.linspace(0.15, 0.8, 6):               # ring ridges round the horn
            q = A(pts[int(t * (len(pts) - 1))]) + (A(pts[min(int(t * (len(pts) - 1)) + 1, len(pts) - 1)]) - A(pts[int(t * (len(pts) - 1))])) * (t * (len(pts) - 1) % 1)
            rr = (r0 + (r1 - r0) * t) * 0.9
            ring = hm & ((XX - q[0]) ** 2 + (YY - q[1]) ** 2 < rr * rr) & (np.abs(XX - q[0] - (YY - q[1]) * 0.4) < 1.2)
            P.rgb[ring] = A(ramp[1])
    # the mound the skull has sunk into
    im, d = canvas()
    d.polygon([(290, 312), (300, 300), (340, 296), (400, 300), (460, 304), (520, 300), (560, 306), (600, 316)], fill=255)
    P.put(mask_of(im) & ~hill | (mask_of(im) & hill), TURF, R=6, light=(-0.6, -0.8))
    # the broken war-spear in its eye, and the chains
    im, d = canvas()
    tube(d, [(458, 240), SKULL['spear_top']], 3.2, 2.6, 20)
    P.put(mask_of(im), IRON, R=3)
    for a, b, sag in (((614, 150), (700, 302), 30), ((640, 186), (604, 304), 18), ((760, 190), (812, 300), 22),
                      ((380, 252), (330, 300), 10)):
        a, b = A(a, float), A(b, float)
        L = int(np.linalg.norm(b - a) / 3.2)
        for j in range(L + 1):
            t = j / L
            p = a + (b - a) * t + A([0, sag * 4 * t * (1 - t)])
            im, d = canvas()
            if j % 2:
                d.ellipse([p[0] - 2.2, p[1] - 1.4, p[0] + 2.2, p[1] + 1.4], outline=255, width=1)
            else:
                d.ellipse([p[0] - 1.2, p[1] - 2.2, p[0] + 1.2, p[1] + 2.2], fill=255)
            m = mask_of(im)
            P.rgb[m] = IRON[2] if j % 2 else IRON[1]
            P.a |= m
        d_ = ImageDraw.Draw(im := Image.new('L', (LW, LH), 0))
        d_.polygon([(b[0] - 3, b[1] + 3), (b[0] - 2, b[1] - 8), (b[0] + 2, b[1] - 8), (b[0] + 3, b[1] + 3)], fill=255)
        P.put(mask_of(im), IRON, R=2)
    # what grew on it: grass along every upward edge, two crooked little pines
    up_edge = P.a & ~np.roll(P.a, 1, 0) & (YY < 296)
    ys, xs = np.nonzero(up_edge)
    r = np.random.default_rng(41)
    for y, x in zip(ys, xs):
        if r.random() < 0.55:
            h = int(r.integers(1, 5))
            P.rgb[max(y - h, 0):y + 1, x] = A(GRASS[3] if r.random() < 0.5 else GRASS[2])
            P.a[max(y - h, 0):y + 1, x] = True
    for x, y, h in ((472, 214, 26), (690, 178, 34), (742, 186, 22)):
        im, d = canvas()
        d.line([(x, y + 2), (x, y - h)], fill=255, width=2)
        for k in range(4):
            yy = y - h + k * h / 4.5
            w = 3 + k * 2.6
            d.polygon([(x - w, yy + h / 4), (x, yy - 2), (x + w, yy + h / 4)], fill=255)
        P.put(mask_of(im), WOOD, R=3)
    P.haze(304, 50, 0.45)
    P.rgb = P.rgb * 0.9 + HAZE * 0.1                      # it is far: the air sits between us and it
    return P


def mid_wood():
    """a wooded rise in the middle distance, trees at both sides so the bones stay clear"""
    P = Paint()
    top = MIDLINE + (noise(1, LW, 80, 29)[0] - 0.5) * 16
    m = YY > top[None, :]
    P.put(m, TURF, R=16, light=(-0.6, -0.8))
    r = np.random.default_rng(3)
    tex = noise(LH, LW, 3, 31)
    meadow = m & (YY > top[None, :] + 3)
    P.rgb[meadow & (tex > 0.62)] = A(TURF[2])
    P.rgb[meadow & (tex < 0.3)] = A(TURF[0])
    for _ in range(500):                                  # grass strokes, longer toward us
        x = r.uniform(0, LW)
        y0 = top[int(x)] + r.uniform(0, LH - top[int(x)])
        h = 2 + (y0 - MIDLINE) * 0.05
        P.rgb[int(y0 - h):int(y0) + 1, int(x)] = A(TURF[3] if r.random() < 0.4 else TURF[1])
    for _ in range(14):                                   # bushes across the meadow
        x = r.uniform(0, LW)
        y = top[int(x)] + r.uniform(4, 40)
        im, d = canvas()
        for _ in range(4):
            cx, cy, rr = x + r.uniform(-8, 8), y - r.uniform(0, 6), r.uniform(4, 8)
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr * 0.8], fill=255)
        P.put(mask_of(im), WOOD, R=4)
    trees = [(x, 'round' if r.random() < 0.5 else 'pine') for x in list(r.uniform(0, 230, 6)) + list(r.uniform(820, 960, 4))]
    for x, kind in sorted(trees, key=lambda t: -abs(t[0] - 480)):
        y = top[int(np.clip(x, 0, LW - 1))] + 4
        im, d = canvas()
        h = r.uniform(40, 80)
        d.line([(x, y), (x, y - h * 0.55)], fill=255, width=4)
        if kind == 'round':
            for _ in range(7):
                cx, cy = x + r.uniform(-14, 14), y - h * r.uniform(0.6, 1.0)
                rr = r.uniform(9, 15)
                d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=255)
        else:
            for k in range(5):
                yy = y - h + k * h / 5.5
                w = 4 + k * 4
                d.polygon([(x - w, yy + h / 4.5), (x, yy - 3), (x + w, yy + h / 4.5)], fill=255)
        P.put(mask_of(im), WOOD, R=8)
    P.haze(MIDLINE + 6, 20, 0.25)
    return P


SX, SS = 660, 0.95                                       # the survivor: where he kneels, his size


def near_slope():
    P = Paint()
    gl = GROUND + noise(1, LW, 60, 11)[0] * 8 - 4
    m = YY >= gl[None, :]
    dirt = m & (YY > gl[None, :] + 6)
    P.put(m, GRASS, R=6, light=(-0.6, -0.8))
    P.put(dirt, DIRT, R=20, light=(-0.6, -0.8), outline=False)
    P.rgb[m & (YY <= gl[None, :] + 1.5)] = GRASS[4]                           # the lit lip of the turf
    r = np.random.default_rng(13)
    for x, y, rx, ry in ((120, GROUND + 18, 16, 9), (318, GROUND + 30, 22, 12), (880, GROUND + 22, 18, 10), (520, GROUND + 6, 8, 5)):
        im, d = canvas()
        d.ellipse([x - rx, y - ry, x + rx, y + ry], fill=255)
        P.put(mask_of(im), DIRT, R=5)
    for _ in range(260):                                  # grass blades along the crest
        x = r.uniform(0, LW)
        y = gl[int(x)] + r.uniform(-1, 10)
        h = r.uniform(3, 10)
        im, d = canvas()
        d.line([(x, y), (x + r.uniform(-3, 3), y - h)], fill=255, width=1)
        mm = mask_of(im)
        P.rgb[mm] = A(GRASS[2] if r.random() < 0.6 else GRASS[3])
        P.a |= mm
    for _ in range(26):                                   # small pale flowers closing for the night
        x = r.uniform(0, LW)
        y = int(gl[int(x)] + r.uniform(-4, 30))
        P.rgb[y - 1:y + 1, int(x):int(x) + 2] = A([(170, 150, 170), (200, 200, 180), (150, 120, 150)][r.integers(3)])
    return P


def foreground():
    """a giant's rib-end rising out of the grass right in front of us, and tall grass"""
    im, d = canvas()
    tube(d, bez((60, 560), (90, 430), (170, 330), 14), 26, 9, 8)
    rib = mask_of(im)
    rgb = volume(rib, BONE_FG, R=10, lz=0.3)
    a = rib.copy()
    r = np.random.default_rng(14)
    im, d = canvas()
    for _ in range(110):
        x = r.uniform(0, LW)
        h = r.uniform(20, 70)
        d.line([(x, LH), (x + r.uniform(-14, 14), LH - h)], fill=255, width=2)
    gm = mask_of(im) & ~rib
    rgb[gm] = (8, 12, 12)
    a |= gm
    return rgb, a.astype(np.float32)


def build():
    out = {}
    for name, depth, fn in (('mount', 0.2, mountains), ('hills', 0.28, far_hills), ('bones', 0.4, colossus),
                            ('mid', 0.62, mid_wood), ('near', 1.0, near_slope)):
        P = fn()
        out[name] = Layer(depth, P.rgb, P.a.astype(np.float32))
    gr, gm = foreground()
    out['sky'] = Layer(0.12, sky(), np.ones((LH, LW)))
    out['fg'] = Layer(1.35, gr, gm)
    return out


# ------------------------------------------------------------------ the camera
def shot(f):
    for a, b, s, e in SHOTS:
        if a <= f < b:
            t = ease(span(f, a, b))
            return tuple(s[k] + (e[k] - s[k]) * t for k in range(3))
    return SHOTS[-1][3]


def crop(depth, f):
    cx, cy, z = shot(f)
    if POP <= f < POP + 6:                               # the jolt when it comes out
        a = 2.0 * (1 - (f - POP) / 6)
        cx, cy = cx + np.sin(f * 7.1) * a, cy + np.cos(f * 5.3) * a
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


# ------------------------------------------------------------------ the field, alive
def rag(img, f):
    """a strip of cloth still tied below the spear's broken end"""
    top = A(SKULL['spear_top'], float) + A([5, 9])
    pts_a, pts_b = [], []
    for s in np.linspace(0, 1, 8):
        wave_ = np.sin(f * 0.35 - s * 4.0) * 3 * s + np.sin(f * 0.8 - s * 7) * 1.0 * s
        p = top + A([s * 26, wave_ + s * 5])
        pts_a.append(p)
        pts_b.append(p + A([0, 6 - s * 3]))
    poly = [to_screen(p, f, 0.4)[0] for p in pts_a + pts_b[::-1]]
    m = WA.fill_poly(poly)
    img[m] = (70, 26, 24)
    img[m & ~up(m)] = (104, 38, 30)


CROWS = [dict(x0=600, y0=222, vx=1.6, vy=-0.5, t0=6, ph=0.0), dict(x0=640, y0=200, vx=1.3, vy=-0.7, t0=14, ph=1.0),
         dict(x0=690, y0=190, vx=2.0, vy=-0.4, t0=20, ph=2.0), dict(x0=560, y0=226, vx=1.1, vy=-0.6, t0=30, ph=0.5)]


def crows(img, f):
    for c in CROWS:
        t = f - c['t0']
        if t < 0:
            continue
        p, k = to_screen((c['x0'] + c['vx'] * t, c['y0'] + c['vy'] * t - 0.004 * t * t * 10), f, 0.4)
        up_ = (f // 3 + int(c['ph'] * 3)) % 2
        for dx in range(-3, 4):
            dy = -abs(dx) * (1 if up_ else -0.5)
            xi, yi = int(p[0] + dx), int(p[1] + dy)
            if 0 <= xi < W and 0 <= yi < H:
                img[yi, xi] = (8, 9, 12)


RNG = np.random.default_rng(31)
ASH = [dict(x=RNG.uniform(0, W), y=RNG.uniform(0, H), v=RNG.uniform(0.2, 0.6), ph=RNG.uniform(0, 6.3), hot=RNG.random() < 0.3)
       for _ in range(70)]
FLIES = [dict(x=RNG.uniform(380, 940), y=RNG.uniform(340, 440), ph=RNG.uniform(0, 6.3), sp=RNG.uniform(0.03, 0.07), d=RNG.uniform(0.7, 1.1))
         for _ in range(30)]


def ash(img, f, amount=1.0, hot=True):
    for j, a in enumerate(ASH[:int(len(ASH) * amount)]):
        x = (a['x'] + f * 0.8 + np.sin(f * 0.05 + a['ph']) * 6) % W
        y = (a['y'] + (f * a['v'] if not a['hot'] else -f * a['v'])) % H
        if a['hot']:
            if hot and (f + j) % 9 < 7:
                img[int(y), int(x)] = (250, 196, 124) if (f + j) % 5 else (226, 148, 76)
        else:
            img[int(y), int(x)] = (86, 93, 107)


def fireflies(img, f):
    """the first fireflies over the grass as the light goes"""
    for j, q in enumerate(FLIES):
        on = np.sin(f * q['sp'] * 3 + q['ph'] * 5)
        if on < 0.2:
            continue
        p = A([q['x'] + np.sin(f * q['sp'] + q['ph']) * 18, q['y'] + np.sin(f * q['sp'] * 1.7 + q['ph'] * 2) * 8 - f * 0.08])
        s, k = to_screen(p, f, q['d'])
        xi, yi = int(s[0]), int(s[1])
        if 1 <= xi < W - 1 and 1 <= yi < H - 1:
            img[yi, xi] = (240, 250, 170) if on > 0.6 else (170, 190, 90)
            if on > 0.8 and k > 1.6:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    img[yi + dy, xi + dx] = (120, 140, 60)


# ------------------------------------------------------------------ the survivor
def pose_kneel():
    J = dict(F.pose_calm())
    for k in ('sword', 'saya', 'ribbons'):
        J.pop(k, None)
    J.update(head=(6, 36), neck=(4, 42), chest=(3, 52), waist=(1, 63), pelvis=(0, 71))
    J['near_leg'] = [(3, 72), (17, 74), (17, 97.5), (24, 100)]
    J['far_leg'] = [(-3, 72), (-5, 97), (-24, 98), (-30, 100)]
    return J


def pose_stand(bend=0.0, back=0.0):
    J = dict(F.pose_calm())
    for k in ('sword', 'saya', 'ribbons'):
        J.pop(k, None)
    J['near_leg'] = [(3, 53), (9, 75), (12, 97.5), (19, 100)]
    J['far_leg'] = [(-3, 53), (-7, 75), (-10, 97.5), (-4, 100)]
    if bend:
        J = shifted(J, (7 * bend, 12 * bend), knee=0.5)
        J['head'] = tuple(A(J['head'], float) + A([3, 2]) * bend)
    if back:
        J = shifted(J, (-6 * back, 5 * back), knee=0.45)
        J['head'] = tuple(A(J['head'], float) + A([-3, 0]) * back)
    return J


def cloth(J, f, gust=1.0):
    """his own things: a short ragged cape off the shoulders and one long scarf, both taking the wind from the left"""
    nk, ch = A(J['neck'], float), A(J['chest'], float)
    base = (nk + ch) / 2 + A([-5.0, 0.0])
    cape = [base]
    for s in np.linspace(0.2, 1, 5):
        wav = np.sin(f * 0.3 - s * 3.0) * 2.5 * s * gust + np.sin(f * 0.8 - s * 6) * 0.8 * s
        cape.append(base + A([-10 * s * gust - 3 * s, 30 * s + wav]))
    scarf = [nk + A([1.0, 1.0])]
    for s in np.linspace(0.2, 1, 6):
        wav = np.sin(f * 0.45 - s * 5.0) * 4 * s + np.sin(f * 1.1 - s * 9) * 1.2 * s
        scarf.append(nk + A([-30 * s * gust, 4 * s + wav]))
    J = dict(J)
    J['cloak_s'] = [([tuple(p) for p in cape], [10, 11, 10, 9, 6, 0]), ([tuple(p) for p in scarf], [3.4, 3.0, 2.6, 2.2, 1.8, 1.2, 0])]
    J['hair'] = [tuple(A(J['head'], float) + A([-4, -4])), tuple(A(J['head'], float) + A([-10, -3 + np.sin(f * 0.4) * 1.5])),
                 tuple(A(J['head'], float) + A([-15, -1 + np.sin(f * 0.4 - 1) * 2.5]))]
    return J


HILT_TOP = A([26.0, 54.0])                               # the stuck sword, in his units: pommel, and where it enters the ground
STUCK_GROUND = A([28.0, 100.0])
BLADE_LEFT = 24.0                                        # only this much of it is left past the guard


def sword_state(f):
    """(pommel, direction of the blade from the pommel, how much blade shows)"""
    stuck_dir = (STUCK_GROUND - HILT_TOP) / np.linalg.norm(STUCK_GROUND - HILT_TOP)
    if f < POP:
        jig = A([np.sin(f * 2.3), 0.0]) * 0.4 if f >= PULL + 6 else A([0.0, 0.0])
        return HILT_TOP + jig, stuck_dir, float(np.linalg.norm(STUCK_GROUND - HILT_TOP)) - 13 + 1.5   # down into the earth
    t = f - POP
    k = 1 - (1 - min(t / 4.0, 1.0)) ** 2                # out and up, then he holds it up to look
    look = ease(span(f, POP + 8, POP + 16))
    lower = ease(span(f, POP + 30, POP + 40))
    pommel = HILT_TOP + A([-10.0, -14.0]) * k + A([-2.0, 22.0]) * look + A([2.0, 8.0]) * lower
    ang0 = np.arctan2(stuck_dir[1], stuck_dir[0])
    ang = ang0 + (-0.8 * k) + (-2.0 * look) + (1.6 * lower)
    return pommel, A([np.cos(ang), np.sin(ang)]), BLADE_LEFT


def survivor_pose(f):
    g = f if POP - 2 <= f <= POP + 6 else f - f % 2         # on twos, on ones at the pop
    if g < RISE:
        J = pose_kneel()
        J['head'] = tuple(A(J['head'], float) + A([1.0, 2.0 + np.sin(g * 0.08) * 0.5]))
    elif g < PULL:
        k = ease(span(g, RISE, PULL - 2))
        J = blend(pose_kneel(), pose_stand(bend=1.0), k)
    elif g < POP:
        k = ease(span(g, PULL, PULL + 8))
        J = blend(pose_stand(bend=1.0), pose_stand(bend=0.4, back=1.0), k)
        if g >= PULL + 6:                                # straining: nothing gives
            J = shifted(J, (np.sin(g * 2.9) * 0.6, np.cos(g * 3.7) * 0.4), knee=0.2)
    else:
        t = g - POP
        J = pose_stand(back=1.0)
        J = shifted(J, (-7 * ease(span(t, 0, 3)) + spring(t - 3, 2.0, 9, 4), 2 * np.sin(np.pi * span(t, 0, 5))), knee=0.4)
        # the far foot goes back to catch him: lifted, then planted
        st = span(t, 0, 4)
        p = [A(q, float) for q in J['far_leg']]
        dx = -12 * ease(st)
        lift = -5 * np.sin(np.pi * st)
        for j in (2, 3):
            p[j] = p[j] + A([dx, lift])
        p[1] = p[1] + A([dx * 0.5, lift * 0.5])
        J['far_leg'] = [tuple(q) for q in p]
        look = ease(span(g, POP + 8, POP + 16)) * (1 - ease(span(g, POP + 30, POP + 40)))
        J['head'] = tuple(A(J['head'], float) + A([2.0, 3.0]) * look)
        if g >= POP + 30:                                # and then he lifts his head to the thing on the horizon
            J['head'] = tuple(A(J['head'], float) + A([0.5, -1.5]) * ease(span(g, POP + 32, POP + 42)))
    pommel, u, Lb = sword_state(g)
    sn, sf = WA.shoulders(J)
    if g < RISE:
        J['near_arm'] = arm_ik(sn, pommel + u * 1.0)
        J['far_arm'] = arm_ik(sf, A(J['waist'], float) + A([4.0, 6.0]))
    else:
        J['near_arm'] = arm_ik(sn, pommel + u * 2.0)
        J['far_arm'] = arm_ik(sf, pommel + u * 7.0)
    J['near_arm_kw'] = dict(hand_dir=tuple(u), drop=(-2, 5))
    J['far_arm_kw'] = dict(hand_dir=tuple(u), drop=(-2, 5))
    return cloth(J, g, 1.0), pommel, u, Lb


def survivor_X(f):
    p, k = to_screen((SX, GROUND), f)
    s = SS * k
    return Xf(s, p[0], p[1] - 100 * s), k


def draw_sword(img, X, pommel, u, Lb, k, f):
    wd = max(1, int(round(1.6 * k)))
    tsuka_end = pommel + u * 13
    line(img, X.pt(pommel), X.pt(tsuka_end), (34, 26, 24), wd + 1)
    for s in np.linspace(0.15, 0.9, 5):                  # the wrap
        dot(img, X.pt(pommel + u * 13 * s), 1, (104, 80, 60))
    n = A([-u[1], u[0]])
    line(img, X.pt(tsuka_end - n * 3), X.pt(tsuka_end + n * 3), (52, 40, 34), wd + 1)      # guard
    tip = tsuka_end + u * Lb
    line(img, X.pt(tsuka_end), X.pt(tip), STEEL, wd + 1)
    line(img, X.pt(tsuka_end) + A([0, -1]), X.pt(tip) + A([0, -1]), STEEL2, 1)
    if f >= POP:                                         # the jagged end where it snapped, and a glint off it
        for j, o in enumerate((-1.5, 0.5, 2.0)):
            q = X.pt(tip + u * (1.5 if j == 1 else -0.5) + n * o)
            dot(img, q, 1, STEEL2)
        if POP + 14 <= f < POP + 22:
            q = X.pt(tip)
            a = int((1 - abs(f - POP - 18) / 4) * 4 * k)
            for d in range(-a, a + 1):
                for xy in ((d, 0), (0, d)):
                    xi, yi = int(q[0] + xy[0]), int(q[1] + xy[1])
                    if 0 <= xi < W and 0 <= yi < H:
                        img[yi, xi] = (255, 236, 196)


def draw_survivor(img, f):
    J, pommel, u, Lb = survivor_pose(f)
    X, k = survivor_X(f)
    J = anim.alive_pose(J, f / 4.0, 0.0)
    parts = F.warrior(J, X, sword=False)
    m = rig_mask(parts)
    p, _ = to_screen((SX, GROUND), f)
    for dx in range(-int(16 * k), int(16 * k)):          # his shadow on the ground, long, away from the glow
        xi, yi = int(p[0] + dx + 10 * k), int(p[1])
        if 0 <= xi < W and 0 <= yi < H and G.BS[yi, xi] < 0.7:
            img[yi, xi] = INK
    WA.silhouette(img, m, 0.0, rim_left=1.0)
    WA.colour_figure(img, J, X, LEATHER)
    if f < POP or True:
        draw_sword(img, X, pommel, u, Lb, k, f)
    if f < POP:                                          # the earth round the blade
        q = X.pt(STUCK_GROUND)
        for dx in (-2, -1, 1, 2):
            dot(img, q + A([dx * k, 0]), 1, (52, 40, 34))
    if POP <= f < POP + 10:                              # clods thrown up as it comes free
        q = X.pt(STUCK_GROUND)
        r = np.random.default_rng(5)
        t = f - POP
        for _ in range(10):
            v = A([r.normal(0, 1.4), -r.uniform(2, 4)])
            pt = q + (v * t + A([0, 0.5 * 0.6 * t * t])) * k
            dot(img, pt, max(1, int(k)), (52, 40, 34))


# ------------------------------------------------------------------ the field frame
def field_frame(S, f):
    rgb = np.zeros((H, W, 3), np.float32)
    for name in ('sky', 'mount', 'hills', 'bones', 'mid', 'near'):
        c, a = compose(S[name], f)
        rgb[a] = c[a]
    img = quantize(rgb, G.BS)
    crows(img, f)
    rag(img, f)
    draw_survivor(img, f)
    c, a = compose(S['fg'], f)
    img[a] = quantize(c, G.BS)[a]
    fireflies(img, f)
    ash(img, f, 0.5, hot=False)
    return img


# ------------------------------------------------------------------ the whetstone, close
# seen through his own eyes: he sits by the fire, the half sword across his knee, the hilt in his left fist, the stone
# in his right; both arms come up from the bottom of the frame, from his own shoulders. The fire is ahead and to the left.
BL0, BL1 = A([130.0, 186.0]), A([424.0, 112.0])          # the blade on screen: guard end, snapped end
BU = (BL1 - BL0) / np.linalg.norm(BL1 - BL0)
BN = A([BU[1], -BU[0]])                                  # toward the edge (away from him, up the screen)
BLEN = float(np.linalg.norm(BL1 - BL0))
SHOULDER_L, SHOULDER_R = A([60.0, 430.0]), A([330.0, 404.0])
UPPER, FORE = 150.0, 130.0
FIRE = A([-30.0, 40.0])


def stroke_at(f):
    """(where along the edge the stone is 0..1, how hard it presses 0..1, is it driving)"""
    pos, press, drive = 0.12, 0.0, False
    for i, T in enumerate(STROKES):
        if T - 10 <= f < T + 16:
            if f < T:                                    # back to the guard, lifted a hair, then set down
                k = ease(span(f, T - 10, T))
                pos = 0.72 * (1 - k) + 0.1 * k if i else 0.12
                press = 0.3 * k
            elif f < T + 9:                              # the drive: fast along the edge
                k = span(f, T, T + 9)
                pos = 0.1 + 0.62 * (1 - (1 - k) ** 2)
                press, drive = 1.0, True
            else:
                pos = 0.72 + spring(f - T - 9, 0.02, 7, 3)
                press = 0.3 * (1 - span(f, T + 9, T + 16))
            return pos, press, drive
        if f >= T + 16:
            pos = 0.72
    if f >= STROKES[-1] + 16:
        pos = 0.72 + 0.06 * ease(span(f, STROKES[-1] + 16, STROKES[-1] + 30))
    return pos, press, drive


def local(o, a, pts):
    """points given along a (forward) and b (to the left of a) round o"""
    b = A([a[1], -a[0]])
    return [o + a * x + b * y for x, y in pts]


def shade_mask(img, m, ramp):
    """a shape lit by the fire ahead and to the left: a hot rim on the top and left edges, warm light falling off
    over a few pixels, a readable mid tone inside, the darkest tone only along the far side"""
    lit = m & (~left(m) | ~up(m))
    depth = np.full(m.shape, 99, np.int16)
    depth[lit] = 0
    reach = lit.copy()
    for k in range(1, 8):
        reach = (reach | right(reach) | down(reach)) & m
        depth[reach & (depth == 99)] = k
    img[m] = ramp[1]
    img[m & (depth >= 6) & (G.BS < 0.35)] = ramp[0]
    img[m & (depth <= 5) & (G.BS < 0.45)] = ramp[2]
    img[m & (depth <= 3)] = ramp[2]
    img[m & (depth <= 2) & (G.BS < 0.5)] = ramp[3]
    img[m & (depth <= 1)] = ramp[3]
    img[m & ~left(m) & ~up(m)] = ramp[4]
    img[m & (~right(m) | ~down(m)) & (depth > 1)] = ramp[0]


SKIN = [(16, 10, 10), (40, 22, 18), (100, 50, 30), (186, 104, 50), (250, 196, 124)]
WRAPC = [(14, 12, 12), (34, 26, 24), (76, 58, 46), (134, 106, 80), (226, 148, 76)]
CLOTH = [(9, 10, 14), (18, 22, 31), (32, 38, 51), (100, 50, 30), (186, 104, 50)]
STONE = [(24, 29, 40), (54, 62, 77), (86, 93, 107), (166, 168, 172), (250, 196, 124)]


def arm(img, shoulder, hand, out_dir, dy):
    """the arm from his shoulder (below the frame) to the wrist: upper arm and forearm in wraps, wider nearer to us.
    returns (wrist, direction the hand points)"""
    s, w = shoulder + A([0, dy]), hand
    d = w - s
    D = float(np.linalg.norm(d))
    L1, L2 = UPPER, FORE
    if D > L1 + L2:
        L1, L2 = L1 * D / (L1 + L2), L2 * D / (L1 + L2)
    a = (L1 * L1 - L2 * L2 + D * D) / (2 * D)
    h = np.sqrt(max(L1 * L1 - a * a, 0.0))
    n = A([-d[1], d[0]]) / D
    e = s + d / D * a + n * h * (1 if np.dot(n, out_dir) > 0 else -1)          # the elbow goes outward
    fore = (w - e) / np.linalg.norm(w - e)
    for p0, p1, r0, r1, wrap in ((e, w, 17.0, 10.5, True), (s, e, 24.0, 18.0, False)):
        u = (p1 - p0) / np.linalg.norm(p1 - p0)
        side = A([-u[1], u[0]])
        L = float(np.linalg.norm(p1 - p0))
        el, er = [], []
        for t in np.linspace(0, 1, 15):
            bump = 1.2 if wrap and int(t * 14) % 2 else 0.0
            r = r0 + (r1 - r0) * t + bump
            el.append(p0 + u * L * t + side * r)
            er.append(p0 + u * L * t - side * r)
        m = WA.fill_poly(el + er[::-1])
        shade_mask(img, m, WRAPC if wrap else CLOTH)
        if wrap:                                         # the turns of the wrapping, slanting a little
            for t in np.linspace(0.08, 0.95, 11):
                r = r0 + (r1 - r0) * t + 1
                c = p0 + u * L * t
                line(img, c + side * r + u * 3, c - side * r - u * 2, WRAPC[0], 1)
                line(img, c + side * r + u * 4.5, c - side * (r * 0.3) + u * 2.5, WRAPC[2], 1)
    return w, fore


def contact(pos, dy):
    return BL0 + BU * BLEN * pos + BN * 7 + A([0, dy])


def grip(img, c, w, fore, thumb, kn, half=14.0, scars=False):
    """a hand closed round something lying along the blade's line (the hilt, the stone), seen from above: the back
    of the hand comes from the wrist, the row of knuckles runs ALONG the thing held, the fingers go over its far side
    and down out of sight, the thumb lies along the near side"""
    def P(u, n):
        return c + BU * u + BN * n
    side = A([-fore[1], fore[0]])
    wl, wr = w + side * 10, w - side * 10
    if np.dot(wl - wr, BU) > 0:
        wl, wr = wr, wl
    back = WA.fill_poly([wl, P(-half - 1, -4), P(-half, kn - 1), P(-half + 4, kn + 1.5), P(half - 4, kn + 1.5),
                         P(half, kn - 1), P(half + 1, -4), wr])
    s = thumb
    tm = WA.fill_poly([P(s * (half - 4), -13), P(s * (half + 8), -10), P(s * (half + 13), -6), P(s * (half + 12), -2),
                       P(s * (half + 4), -3), P(s * (half - 4), -5)])
    shade_mask(img, back, SKIN)
    for k, u in enumerate(np.linspace(-half * 0.75, half * 0.75, 4)):     # the fingers, bent over the far side
        L = 5.5 if k in (1, 2) else 4.5
        fm = WA.fill_poly([P(u - 3.4, kn - 1), P(u - 3.2, kn + L - 1), P(u - 1.5, kn + L + 0.6), P(u + 1.5, kn + L + 0.6),
                           P(u + 3.2, kn + L - 1), P(u + 3.4, kn - 1)])
        shade_mask(img, fm, SKIN)
        if k:
            line(img, P(u - 3.5, kn - 2), P(u - 3.5, kn + L), SKIN[0], 1)          # the crease to the next finger
        dot(img, P(u - 1, kn + 0.5), 1, SKIN[4])                                  # its knuckle catches the fire
        line(img, P(u, kn - 3), w + (P(u, kn) - w) * 0.35, SKIN[2], 1)           # tendon down the back of the hand
    shade_mask(img, tm, SKIN)
    line(img, P(s * (half + 4), -3), P(s * (half + 12), -2), SKIN[0], 1)
    dot(img, P(s * (half + 11), -5), 1, SKIN[3])                                 # thumbnail
    if scars:
        for (u0, n0), (u1, n1) in (((-9, -6), (2, 1)), ((4, -9), (10, -4))):
            line(img, P(u0, n0), P(u1, n1), SKIN[3], 1)


def draw_right(img, f, pos, press, dy):
    """the right hand, palm down on the stone, the stone riding the edge"""
    c = contact(pos, dy) + BN * (5 - press * 2)
    stone = [c + BU * x + BN * y for x, y in ((-34, -6), (34, -6), (32, 7), (-32, 7))]
    sm = WA.fill_poly(stone)
    shade_mask(img, sm, STONE)
    face = WA.fill_poly([c + BU * x + BN * y for x, y in ((-34, -6), (34, -6), (34, -2), (-34, -2))])
    img[face & sm] = STONE[1]
    img[face & sm & (G.BS < 0.3)] = STONE[0]
    w, fore = arm(img, SHOULDER_R, c - BN * 19 + BU * 3, A([1.0, 0.3]), dy)
    grip(img, c, w, fore, -1, 8.5, 15.0, scars=True)
    return c


def draw_left(img, dy):
    """the left fist round the hilt, the arm coming up from his left shoulder"""
    g = BL0 + A([0, dy])
    pommel = g - BU * 66
    tm = WA.fill_poly([g + BN * 5, g - BN * 5, pommel - BN * 5, pommel + BN * 5])
    img[tm] = (30, 22, 20)
    for t in np.linspace(0.05, 0.95, 9):                 # the wrap on the hilt
        q = pommel + BU * 66 * t
        line(img, q + BN * 4, q - BN * 4 + BU * 3, (104, 80, 60), 1)
    gm = WA.fill_poly([g + BN * 12 - BU * 2, g + BN * 12 + BU * 3, g - BN * 13 + BU * 3, g - BN * 13 - BU * 2])
    shade_mask(img, gm, [(14, 12, 12), (40, 34, 30), (70, 58, 48), (120, 96, 72), (226, 148, 76)])
    cap = WA.fill_poly([pommel + BN * 6, pommel - BN * 6, pommel - BU * 5 - BN * 5, pommel - BU * 5 + BN * 5])
    shade_mask(img, cap, [(14, 12, 12), (40, 34, 30), (70, 58, 48), (120, 96, 72), (226, 148, 76)])
    fist_c = g - BU * 32
    w, fore = arm(img, SHOULDER_L, fist_c - BN * 17 - BU * 2, A([-1.0, 0.2]), dy)
    grip(img, fist_c, w, fore, +1, 6.5, 13.0)


def knees(img, dy):
    for cx, cy, rx, ry in ((166, 214, 64, 34), (404, 240, 78, 42)):
        m = ((G.XX - cx) / rx) ** 2 + ((G.YY - cy - dy) / ry) ** 2 < 1
        m |= (np.abs(G.XX - cx) < rx * 0.9) & (G.YY > cy + dy)                # the thigh runs on toward us
        shade_mask(img, m, CLOTH)
        for k in range(5):                                                    # folds of the trousers
            x0 = cx - rx * 0.6 + k * rx * 0.3
            line(img, A([x0, cy + dy + ry * 0.3]), A([x0 + 6, cy + dy + ry * 1.4]), CLOTH[0], 1)


GROUND_N = noise(H, W, 5, 91)


def close_frame(f):
    rise = 0.0
    if f >= SPARK:                                       # the eyes go up after the last spark
        rise = 150 * ease(span(f, SPARK + 4, WHITE + 6))
    yy, xx = G.YY, G.XX
    fl = 0.85 + 0.1 * np.sin(f * 0.5) + 0.05 * np.sin(f * 1.7)
    d2 = (xx - FIRE[0]) ** 2 + (yy - FIRE[1] - rise) ** 2
    rgb = (A([7, 8, 11]) + (np.exp(-d2 / 60000.0) * 0.95)[..., None] * A([150, 70, 30]) * fl).astype(np.float32)
    rgb += ((GROUND_N - 0.5) * 12)[..., None]
    sky = np.clip((rise - 60 - yy) / 60, 0, 1)            # tilting up: the dark line of the land and the sky over it
    rgb = rgb * (1 - sky[..., None]) + A([20, 22, 32]) * sky[..., None]
    img = quantize(rgb, G.BS)
    dy = rise
    knees(img, dy)
    q0, q1 = BL0 + A([0, dy]), BL1 + A([0, dy])
    jag = [q1 + BN * 7, q1 + BU * 3 + BN * 2, q1 - BU * 4 + BN * 0, q1 + BU * 2 - BN * 4, q1 - BU * 3 - BN * 9]
    bm = WA.fill_poly([q0 + BN * 7, *jag, q0 - BN * 9])
    if bm.any():
        across = (xx - q0[0]) * BN[0] + (yy - q0[1]) * BN[1]        # + toward the edge
        along = ((xx - q0[0]) * BU[0] + (yy - q0[1]) * BU[1]) / BLEN
        img[bm] = (32, 38, 51)                                       # the flat
        bevel = bm & (across > 2.5)
        img[bevel] = (68, 76, 91)                                    # the ground bevel, turned to the fire
        refl = np.exp(-((along - 0.22 - 0.04 * np.sin(f * 0.2)) / 0.18) ** 2) * (0.85 + 0.15 * np.sin(f * 0.5))
        img[bm & ~bevel & (refl * 0.9 > G.BS)] = (100, 50, 30)
        img[bm & ~bevel & (refl * 0.55 > G.BS)] = (186, 104, 50)
        img[bevel & (refl * 0.8 > G.BS)] = (226, 148, 76)
        img[bm & ~up(bm)] = STEEL2                                   # the edge
        img[bm & up(bm) & ~up(up(bm))] = STEEL
        img[bm & (np.abs(across - 2.5) < 0.6)] = (24, 29, 40)
        img[bm & ~down(bm)] = (13, 16, 23)                           # the spine
        for q in jag[1:4]:
            dot(img, q, 2, STEEL2)
    draw_left(img, dy)
    pos, press, drive = stroke_at(f)
    draw_right(img, f, pos, press, dy)
    for i, T in enumerate(STROKES):                      # sparks off the leading end of the stone
        age = f - T
        if 0 <= age < 30:
            r = np.random.default_rng(T)
            for j in range(70):
                born = r.uniform(0, 9)
                if born > age:
                    continue
                a_ = age - born
                k = born / 9
                start = contact(0.1 + 0.62 * (1 - (1 - k) ** 2), dy) + BU * 22
                v = BU * r.uniform(2, 7) + BN * r.uniform(0.5, 5) + A([0, r.uniform(-1, 1)])
                p = start + v * a_ + A([0, 0.5 * 0.3 * a_ * a_])
                life = r.uniform(5, 15)
                if a_ > life:
                    continue
                prev = p - (v + A([0, 0.3 * a_])) * 0.8
                col = (255, 250, 236) if a_ < 3 else ((250, 196, 124) if a_ < life * 0.6 else (186, 104, 50))
                line(img, prev, p, col, 1)
        if 0 <= age < 9:                                 # the bright run along the edge behind the stone
            k = span(f, T, T + 9)
            p = contact(0.1 + 0.62 * (1 - (1 - k) ** 2), dy)
            line(img, p - BU * 50, p - BU * 20, (250, 196, 124), 1)
            line(img, p - BU * 30, p - BU * 20, (255, 250, 236), 1)
    if f >= SPARK:                                       # the last spark: up, and up, and it becomes the light
        a_ = f - SPARK
        start = contact(0.72, 0) + BU * 22
        p = start + A([a_ * 0.6, -a_ * 2.2 + 0.02 * a_ * a_]) + A([0, dy])
        p[1] = max(p[1], 70)
        r = 1 + int(span(f, SPARK + 18, WHITE) * 6)
        for d in range(-r * 2, r * 2 + 1):
            for xy in ((d, 0), (0, d)):
                xi, yi = int(p[0] + xy[0]), int(p[1] + xy[1])
                if 0 <= xi < W and 0 <= yi < H:
                    img[yi, xi] = (255, 236, 196) if abs(d) > r else (255, 250, 236)
        glow = span(f, SPARK + 20, WHITE + 8)
        if glow > 0:
            dd = np.hypot(xx - p[0], yy - p[1])
            k_ = np.clip(glow * 1.6 - dd / (40 + 400 * glow), 0, 1)
            col = (A([255, 236, 196]) * (1 - glow * 0.3) + A([255, 250, 236]) * glow * 0.3)
            img[k_ > G.BS] = col.astype(np.uint8)
    ash(img, f, 0.35)
    return img


# ------------------------------------------------------------------ words
LINES = [(14, 150, ['Когда-то мечом владел любой, кто мог его поднять.', 'Но здесь простого железа быстро перестало хватать.']),
         (172, 290, ['Выжившие разошлись по разным краям.', 'Каждый искал, как устоять против того, что сильнее человека.'])]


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
            img[m] = (222, 228, 230)


def frame(S, f):
    img = field_frame(S, f) if f < CUT2 else close_frame(f)
    if f < WHITE:
        dark = (G.VIGNETTE - 0.45) * 1.4 > G.BS
        img[dark] = (img[dark] * 0.6).astype(np.uint8)
    fade = span(f, 0, 20)
    if fade < 1:
        img[G.BS >= fade] = (3, 4, 6)
    if f >= WHITE:                                       # the light of the next morning
        k = span(f, WHITE, N - 4)
        img[G.BS < k] = (255, 246, 226)
    img[:BAR] = (3, 4, 6)
    img[H - BAR:] = (3, 4, 6)
    subtitles(img, f)
    return img


# ------------------------------------------------------------------ the sound
def track(seconds):
    rng = np.random.default_rng(4)
    n = int(SR * seconds)
    t = np.arange(n) / SR
    fr = t * FPS
    field = np.clip((CUT2 - fr) / 4.0, 0, 1)
    out = band(rng, n, 80, 900) * 0.22 * (0.6 + 0.4 * np.sin(t * 0.7) ** 2) * field              # wind over the field
    out += band(rng, n, 25, 120) * 0.25 * field                                                    # a far low rumble
    night = 1 - field
    out += band(rng, n, 200, 3000) * 0.05 * night * (1 + 0.5 * (rng.random(n) < 0.0008))         # the fire, close

    def put(at, x):
        i = int(SR * at / FPS)
        if i < n:
            out[i:i + len(x)] += x[:n - i]
    for at in (10, 37, 61):                               # the chains creak when the wind leans on them
        k = np.arange(int(SR * 0.5))
        fq = 420 + 60 * np.sin(2 * np.pi * 3 * k / SR)
        put(at, np.sin(2 * np.pi * np.cumsum(fq) / SR) * np.sign(np.sin(2 * np.pi * 31 * k / SR)) * np.sin(np.pi * k / len(k)) * 0.025)
    for at in range(2, CUT2, 7):                          # crickets in the grass
        k = np.arange(int(SR * 0.09))
        put(at + (at * 5) % 3, np.sin(2 * np.pi * 4300 * k / SR) * (np.sin(2 * np.pi * 45 * k / SR) > 0) * np.exp(-k / SR / 0.04) * 0.02)
    for c in CROWS:                                       # crows going up off the carcass
        k = np.arange(int(SR * 0.22))
        caw = np.sin(2 * np.pi * np.cumsum(np.linspace(900, 620, len(k))) / SR) * np.sign(np.sin(2 * np.pi * 70 * k / SR))
        put(c['t0'] + 2, caw * np.exp(-k / SR / 0.08) * 0.05)
    for at in range(PULL + 6, POP, 3):                    # the blade grinding in the earth as he strains
        k = np.arange(int(SR * 0.1))
        put(at, band(rng, len(k), 150, 900) * np.exp(-k / SR / 0.04) * 0.12)
    k = np.arange(int(SR * 0.5))                          # out: a dull tearing thud, clods falling
    put(POP, band(rng, len(k), 60, 500) * np.exp(-k / SR / 0.07) * 0.6)
    for j in range(6):
        k = np.arange(int(SR * 0.05))
        put(POP + 6 + j * 1.5, band(rng, len(k), 400, 2500) * np.exp(-k / SR / 0.01) * 0.1)
    k = np.arange(int(SR * 0.25))
    put(POP + 6, (np.sin(2 * np.pi * 70 * k / SR) * np.exp(-k / SR / 0.05) + band(rng, len(k), 150, 700) * np.exp(-k / SR / 0.02)) * 0.3)
    k = np.arange(int(SR * 1.2))                          # the glint off the snapped end
    put(POP + 16, sum(np.sin(2 * np.pi * q * k / SR) for q in (3120, 4710)) / 2 * np.exp(-k / SR / 0.3) * 0.06)
    for T in STROKES:                                     # steel on stone: dry, rising, then a short clean ring
        L = int(SR * 9 / FPS)
        k = np.arange(L)
        env = np.sin(np.pi * k / L) ** 0.6
        sweep = band(rng, L, 1800, 7000) * env
        put(T, sweep * 0.45)
        k = np.arange(int(SR * 0.8))
        put(T + 9, sum(np.sin(2 * np.pi * q * k / SR) for q in (2240, 3390, 5120)) / 3 * np.exp(-k / SR / 0.22) * 0.12)
    k = np.arange(int(SR * 2.4))                          # the last one rings on, clean, and swells into the light
    ring = sum(np.sin(2 * np.pi * q * k / SR) for q in (1680, 2520, 3360)) / 3
    put(SPARK, ring * np.exp(-k / SR / 1.2) * 0.25)
    k = np.arange(int(SR * 1.6))
    put(WHITE - 14, band(rng, len(k), 200, 6000) * (k / len(k)) ** 2 * 0.3)
    out *= np.clip(t / 1.0, 0, 1) * np.clip((seconds - t) / 0.5, 0, 1)
    return out


def main():
    S = build()
    if len(sys.argv) > 1:
        picks = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [20, 70, 96, 120, 130, 146, 190, 270]
        sheet = Image.new('RGB', (W * 2 * 2 + 6, H * 2 * ((len(picks) + 1) // 2) + 6 * len(picks)), (255, 0, 255))
        for i, f in enumerate(picks):
            sheet.paste(Image.fromarray(frame(S, f)).resize((W * 2, H * 2), Image.NEAREST), (i % 2 * (W * 2 + 6), i // 2 * (H * 2 + 6)))
        sheet.save(sys.argv[1])
        return
    os.makedirs(OUT, exist_ok=True)
    frames = [frame(S, f) for f in range(N)]
    wav, mp4, gif = (os.path.join(OUT, 'prologue_v2' + e) for e in ('.wav', '.mp4', '.gif'))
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
