"""The North: a fire by a broken wall on a snowed-in road. The wind takes the fire, a beast comes out of the dark at the
man by the fire, and he was never there; the real one steps in from the side. Same engine as the Gates probe.

    python north.py look.png     a few frames only
    python north.py              out/north.mp4 (1920x1080, sound) and out/north.gif
"""
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
import gates as G  # noqa: E402
from gates import noise, line_noise, dither, BAY, ease, span, grid, up, down, left, right, font, text_mask  # noqa: E402
import anim  # noqa: E402
from anim import F, Xf, Canvas, render_figure, blend  # noqa: E402

A = np.array
W, H, BAR, FPS = G.W, G.H, G.BAR, 24
N = 16 * FPS
PAN = 140
OUT = G.OUT

GUST, LUNGE, HIT, STEP = 178, 196, 222, 228
DASH, STRIKE, HOME = 252, 260, 300

NIGHT = [(5, 6, 10), (9, 12, 20), (14, 19, 30), (20, 27, 42), (28, 37, 56), (38, 49, 70), (50, 63, 86), (64, 79, 104),
         (82, 98, 124), (104, 120, 146), (130, 146, 170), (160, 174, 196), (194, 204, 222), (226, 232, 240)]
FIRE = [(40, 18, 16), (70, 30, 20), (104, 46, 26), (142, 66, 34), (182, 96, 48), (220, 136, 72), (242, 182, 108), (255, 226, 160)]
LIT = [(46, 42, 46), (66, 56, 56), (92, 70, 64), (122, 88, 76), (156, 112, 92), (190, 140, 108)]
PAL = A(NIGHT + FIRE + LIT, np.float32)
EMBER_COL = A((255, 150, 70), np.float32) / 255.0


def quantize(rgb, Bm):
    j = rgb + (Bm[..., None] - 0.5) * 16
    d = ((j[..., None, :] - PAL[None, None]) ** 2).sum(-1)
    return PAL[d.argmin(-1)].astype(np.uint8)


def ramp(v, cols=NIGHT):
    """a value 0..1 along the night colours, as float rgb"""
    c = A(cols, np.float32)
    x = np.clip(v, 0, 1) * (len(c) - 1)
    i = np.floor(x).astype(int)
    k = np.minimum(i + 1, len(c) - 1)
    t = (x - i)[..., None]
    return c[i] * (1 - t) + c[k] * t


class Layer:
    def __init__(self, speed, alpha, rgb, recv=None):
        self.speed, self.alpha, self.rgb, self.recv = speed, alpha, rgb, recv
        self.B = dither(*alpha.shape)

    def window(self, cam):
        x = int(round(self.speed * PAN * cam))
        return slice(x, x + W)


def width(speed):
    return W + int(np.ceil(speed * PAN)) + 2


# ------------------------------------------------------------------ the layers
def sky_layer():
    w = width(0.05)
    yy, xx = grid(H, w)
    v = 0.1 + yy / H * 0.32 + (noise(H, w, 30, 1) - 0.5) * 0.14 + np.clip(np.sin(yy * 0.09 + noise(H, w, 40, 2) * 4), 0, 1) * 0.04
    return Layer(0.05, np.ones((H, w), bool), ramp(v))


def forest(speed, seed, base, hmin, hmax, count, tone, fog):
    w = width(speed)
    yy, xx = grid(H, w)
    rng = np.random.default_rng(seed)
    alpha = np.zeros((H, w), bool)
    snow = np.zeros((H, w), bool)
    for _ in range(count):
        x0 = rng.uniform(-10, w + 10)
        h = rng.uniform(hmin, hmax)
        b = base + rng.uniform(-3, 4)
        top = b - h
        d = yy - top
        tier = (d % (h / rng.uniform(5, 8))) / (h / 6.5)
        half = d * 0.3 * (0.62 + 0.38 * np.clip(tier, 0, 1)) + 0.6
        m = (d > 0) & (yy < b) & (np.abs(xx - x0) < half)
        trunk = (np.abs(xx - x0) < max(1, h * 0.02)) & (yy >= b - 6) & (yy < b + 2)
        alpha |= m | trunk
        snow |= m & (np.abs(np.abs(xx - x0) - half) < 1.2) & (tier < 0.25)
    ground = yy > base + 1 + line_noise(w, 30, seed + 5)[None, :] * 4
    alpha |= ground
    v = tone + (yy - base + 40) / 120.0 * fog
    v = np.where(ground, tone + 0.18 + (yy - base) / 90.0 * 0.12, v)
    v = np.where(snow & ~ground, v + 0.16, v)
    return Layer(speed, alpha, ramp(v))


FX, FY = 300, 208                                   # the fire, in the road layer's own pixels
SIT = (FX - 30, 208)
BEAST_X = SIT[0] + 4 + 74                           # where it lands, past the empty cloak


def road_layer():
    w = width(0.75)
    yy, xx = grid(H, w)
    horizon = 182 + line_noise(w, 40, 31)[None, :] * 5
    ground = yy > horizon
    depth = np.clip((yy - 182) / 70.0, 0, 1)
    drift = noise(H, w, 16, 32) - 0.5
    v = 0.5 + depth * 0.22 + drift * 0.12
    for k, (x0, slope) in enumerate(((90, 1.9), (150, 2.6))):          # wheel ruts toward the wall
        rx = x0 + (yy - 182) * slope + line_noise(H, 20, 33 + k)[:, None] * 3
        rut = ground & (np.abs(xx - rx) < 1.2 + depth * 1.5)
        v = np.where(rut, v - 0.16, v)
    rgb = ramp(v)
    recv = np.where(ground, 0.85, 0.0)

    # the broken wall behind the fire
    top = 186 - (34 + line_noise(w, 26, 34)[None, :] * 26 + line_noise(w, 5, 35, 1)[None, :] * 8)
    top = np.where((xx > 352) & (xx < 392), 186 - 6 - np.abs(xx - 372) * 0.4, top)    # the breach
    wall = (xx > 140) & (xx < 486) & (yy > top) & (yy <= 186)
    wall &= ~((xx - 140) < (186 - yy) * 0.5) & ~((486 - xx) < (186 - yy) * 0.7)
    row = (yy // 7).astype(int)
    off = np.where(row % 2, 6, 0)
    bw = 13
    col = ((xx + off) // bw).astype(int)
    mortar = ((yy % 7) == 0) | (((xx + off) % bw) == 0)
    rng = np.random.default_rng(36)
    tone = rng.uniform(-0.06, 0.06, (40, 60))[row % 40, col % 60]
    face = 0.3 + tone + (noise(H, w, 4, 37, 2) - 0.5) * 0.08 - mortar * 0.1
    cap = wall & ~up(wall)
    cap2 = wall & up(cap)
    wrgb = ramp(face)
    wrgb[cap] = A(NIGHT[11], np.float32)
    wrgb[cap2] = A(NIGHT[9], np.float32)
    rubble = np.zeros((H, w), bool)
    for bx, by, s in ((372, 190, 7), (388, 194, 5), (402, 191, 6), (360, 196, 4), (420, 197, 4)):
        rubble |= (np.abs(xx - bx) < s) & (yy > by - s * 0.7) & (yy < by + 2)
    rgb = np.where(wall[..., None], wrgb, rgb)
    rgb = np.where(rubble[..., None], ramp(0.28 + (noise(H, w, 3, 38) - 0.5) * 0.1), rgb)
    rgb = np.where((rubble & ~up(rubble))[..., None], A(NIGHT[10], np.float32), rgb)
    recv = np.where(wall | rubble, 1.0, recv)
    recv = np.where(mortar & wall, 0.4, recv)
    alpha = ground | wall | rubble
    return Layer(0.75, alpha, rgb, recv)


def fg_layer():
    w = width(1.5)
    yy, xx = grid(H, w)
    bank = yy > 228 + line_noise(w, 40, 41)[None, :] * 14 + line_noise(w, 9, 42, 1)[None, :] * 4
    alpha = bank.copy()
    stalk = np.zeros((H, w), bool)
    rng = np.random.default_rng(43)
    im = Image.new('L', (w, H), 0)
    d = ImageDraw.Draw(im)
    for _ in range(70):
        x = rng.uniform(0, w)
        if 200 < x < 560 and rng.random() < 0.75:
            continue
        y0 = 236 + rng.uniform(-6, 4)
        hgt = rng.uniform(10, 34)
        lean = rng.uniform(-5, 7)
        d.line([(x, y0), (x + lean * 0.5, y0 - hgt * 0.6), (x + lean, y0 - hgt)], fill=255, width=1)
    for x, hgt, lean in ((44, 78, 9), (632, 64, -7)):                   # old fence posts
        d.polygon([(x - 3, 240), (x + 3, 240), (x + lean + 2, 240 - hgt), (x + lean - 2, 240 - hgt)], fill=255)
        d.line([(x + lean * 0.4, 240 - hgt * 0.45), (x + lean * 0.4 + 30 * np.sign(lean or 1), 240 - hgt * 0.55)], fill=255, width=2)
    stalk = np.asarray(im) > 0
    alpha |= stalk
    v = np.where(bank, 0.3 + (noise(H, w, 10, 44) - 0.5) * 0.1, 0.03)
    v = np.where(bank & ~up(bank), 0.62, v)
    v = np.where(stalk & ~up(stalk) & ~bank, 0.55, v)
    return Layer(1.5, alpha, ramp(v), np.where(alpha, 0.35, 0.0))


# ------------------------------------------------------------------ the fire and its light
def fire_level(f):
    calm = 1.0 + 0.08 * np.sin(f * 0.9) + 0.06 * np.sin(f * 2.3 + 1) + 0.05 * np.sin(f * 0.37)
    out = span(f, GUST, GUST + 14)
    return calm * (1 - 0.88 * out)


def light_at(xx, yy, fx, fy, level):
    d2 = (xx - fx) ** 2 + ((yy - fy) * 1.5) ** 2
    return level * (520.0 / (520.0 + d2) * 0.8 + 0.4 * 7000.0 / (7000.0 + d2))


def draw_fire(img, f, x, y, level):
    d = ImageDraw.Draw(img)
    for k, (dx, dy) in enumerate(((-7, 1), (-3, 2), (2, 2), (6, 1), (-1, 0))):       # stones and logs
        d.ellipse((x + dx * 1.3 - 2, y + dy, x + dx * 1.3 + 2, y + dy + 2), fill=(38, 49, 70))
    d.line([(x - 8, y + 1), (x + 6, y - 2)], fill=(14, 19, 30), width=2)
    d.line([(x - 6, y - 2), (x + 8, y + 1)], fill=(20, 27, 42), width=2)
    rng = np.random.default_rng(f // 2)
    for layer, (col, scale, wid) in enumerate(((FIRE[3], 1.0, 4), (FIRE[5], 0.72, 3), (FIRE[7], 0.4, 2))):
        for k in range(5):
            hgt = (7 + 7 * abs(np.sin(f * 0.6 + k * 1.9)) + rng.uniform(0, 3)) * scale * level
            if hgt < 1.5:
                continue
            bx = x - 5 + k * 2.5
            sway = np.sin(f * 0.45 + k) * 1.5 - (span(f, GUST - 10, GUST + 10) * 6)
            d.polygon([(bx - wid / 2, y), (bx + wid / 2, y), (bx + sway, y - hgt)], fill=col)
    if level < 0.4:                                     # embers left in the ash
        for k in range(7):
            if np.sin(f * 0.8 + k * 2.1) > -0.2:
                px = x - 6 + k * 2
                d.point((px, y), fill=FIRE[4 + (k % 2)])


# ------------------------------------------------------------------ the man by the fire, his blades, his double
def sitter_mask():
    im = Image.new('L', (40, 46), 0)
    d = ImageDraw.Draw(im)
    ox, oy = 18, 44
    pts = [(-13, 0), (-13, -8), (-10, -18), (-6, -26), (-1, -30), (4, -29), (8, -24), (11, -15), (13, -8), (18, -6), (18, 0)]
    d.polygon([(ox + x, oy + y) for x, y in pts], fill=255)
    d.polygon([(ox + x, oy + y) for x, y in ((-3, -27), (-6, -36), (-1, -41), (5, -38), (7, -31), (3, -26))], fill=255)   # hood
    d.line([(ox + 6, oy - 20), (ox + 14, oy - 14), (ox + 19, oy - 13)], fill=255, width=2)                                 # arm to the fire
    return np.asarray(im) > 0, (ox, oy)


SITTER, SIT_O = sitter_mask()

SIT_BODY = [(-13, 0), (-13, -8), (-10, -18), (-6, -26), (-1, -30), (4, -29), (8, -24), (11, -15), (13, -8), (18, -6), (18, 0)]
SIT_HOOD = [(-3, -27), (-6, -36), (-1, -41), (5, -38), (7, -31), (3, -26)]
HEAP_BODY = [(-15, 0), (-14, -3), (-10, -6), (-5, -8), (0, -8), (5, -7), (9, -5), (12, -4), (15, -3), (20, -1), (22, 0)]
HEAP_HOOD = [(-19, -1), (-21, -5), (-17, -8), (-12, -7), (-11, -3), (-15, 0)]
CLOAK_O = (34, 52)


def cloak_mask(a, f):
    """what is left of the double: the cloak with nobody in it, billowing, then sinking into the snow"""
    im = Image.new('L', (80, 60), 0)
    d = ImageDraw.Draw(im)
    ox, oy = CLOAK_O
    lift = np.sin(np.pi * span(a, 0, 7))                 # the blow throws it open
    sink = ease(span(a, 5, 17))

    def shape(sit, heap, puff):
        out = []
        for (x0, y0), (x1, y1) in zip(sit, heap):
            x = x0 + (x1 - x0) * sink + (x0 * 0.18 + 3) * puff
            y = y0 + (y1 - y0) * sink - abs(x0) * 0.12 * puff - 2 * puff
            if sink >= 1 and y < -2:                     # an edge of it still lifts in the wind
                x += np.sin(f * 0.35 + x0) * 0.8
                y += np.sin(f * 0.27 + x0 * 0.5) * 0.6
            out.append((ox + x, oy + y))
        return out

    d.polygon(shape(SIT_BODY, HEAP_BODY, lift), fill=255)
    d.polygon(shape(SIT_HOOD, HEAP_HOOD, lift), fill=255)
    if a < 12:                                          # empty inside: the snow behind shows through
        hole = 1 - span(a, 3, 12)
        inner = [(ox + 1 + x * 0.55 * hole + 2 * lift, oy - 14 + (y + 14) * 0.55 * hole - 2 * lift) for x, y in SIT_BODY[1:-1]]
        if hole > 0.15:
            d.polygon(inner, fill=0)
    m = np.asarray(im) > 0
    return m, (ox, oy)


def put_mask(img, m, x0, y0, colour):
    ys, xs = np.nonzero(m)
    ys, xs = ys + y0, xs + x0
    ok = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W)
    img[ys[ok], xs[ok]] = colour
    return ys[ok], xs[ok]


def figure_lit(rgb, m, x0, y0, level, fire_xy, side=1):
    """a dark figure: the fire paints the edge that faces it, the sky a little of the top"""
    put_mask(rgb, m, x0, y0, A(NIGHT[1], np.float32))
    put_mask(rgb, m & ~up(m), x0, y0, A(NIGHT[7], np.float32))
    edge = m & ~(right(m) if side > 0 else left(m))
    edge2 = m & ~(right(right(m)) if side > 0 else left(left(m))) & ~edge
    ys, xs = np.nonzero(edge)
    if len(ys):
        L = light_at(xs + x0, ys + y0, *fire_xy, level)
        for y, x, l in zip(ys + y0, xs + x0, L):
            if 0 <= y < H and 0 <= x < W and l > 0.15:
                rgb[y, x] = A(FIRE[min(6, int(1 + l * 6))], np.float32)
    ys, xs = np.nonzero(edge2)
    for y, x in zip(ys + y0, xs + x0):
        if 0 <= y < H and 0 <= x < W and level > 0.5 and BAY[y % 8, x % 8] < 0.5:
            rgb[y, x] = A(FIRE[2], np.float32)


def blades(rgb, sx, sy, level, fire_xy):
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    a, b = (sx - 20, sy), (sx - 22, sy - 27)            # a long straight one, chipped
    d.line([a, b], fill=255, width=2)
    d.line([(b[0] - 4 + 0.6, b[1] + 6), (b[0] + 4 + 0.6, b[1] + 6)], fill=255, width=1)
    d.line([(sx - 30, sy), (sx - 31, sy - 10), (sx - 33, sy - 18)], fill=255, width=2)     # a short curved one
    d.ellipse((sx - 36, sy - 22, sx - 30, sy - 17), outline=255)
    m = np.asarray(im) > 0
    m[int(sy - 14), int(sx - 21)] = False
    rgb[m] = A(NIGHT[4], np.float32)
    rgb[m & ~left(m)] = A(NIGHT[10], np.float32)
    lit = m & ~right(m)
    if level > 0.3:
        rgb[lit] = A(FIRE[5], np.float32)


# ------------------------------------------------------------------ figures from the rig, as silhouettes
def rig_mask(parts):
    cv = Canvas(W, H, (255, 0, 255))
    render_figure(cv, parts, anim.P, light=(-1, -1), rim2=False)
    return ~np.all(cv.img == A((255, 0, 255), np.uint8), axis=2)


def beast_at(f, road_x0):
    """where the beast is and how it holds itself"""
    loom, grab = F.beast_joints('loom'), F.beast_joints('grab')
    lunge = dict(grab, head=(-9, 6))
    if f < HIT:
        t = ease(span(f, LUNGE, HIT))
        J = blend(loom, lunge, ease(span(f, LUNGE, LUNGE + 12)))
        x = 60 + (SIT[0] + 4 - 60) * t ** 1.6
        y = SIT[1] - 2 - 22 * np.sin(np.pi * span(f, HIT - 12, HIT)) * (f > HIT - 12)
    elif f >= STRIKE:
        x, y = BEAST_X, SIT[1] - 2 + 3 * ease(span(f, STRIKE, ASH_AT))
        low = dict(F.beast_joints('low'), head=(-4, 22), head_rot=-0.35)
        J = blend(dict(grab, head=(-6, -2), head_rot=0.3), low, 0.35 * ease(span(f, STRIKE, ASH_AT)))
    else:
        a = f - HIT
        J = blend(lunge, grab, ease(span(f, HIT + 4, HIT + 18)))
        x = SIT[0] + 4 + 74 * (1 - np.exp(-a / 3.5))
        y = SIT[1] - 2
        look = ease(span(f, HIT + 20, DASH))                     # it lifts its head, looking for him
        J = dict(J, head=(J['head'][0] + 3 * look, J['head'][1] - 8 * look), head_rot=0.3 * look)
    J = dict(J)
    J['tail'] = [(px, py + np.sin(f / 4.0 - i * 0.9) * i * 1.2) for i, (px, py) in enumerate(J['tail'])]
    s = 0.44
    return J, Xf(s, x - road_x0, y + 3 - 103 * s, flip=True)


def swordsman_at(f, road):
    """returns the pose and where he is: near the eye at first, then in the road beside the beast"""
    guard, lunge, home = F.pose_guard(), F.pose_lunge(), F.pose_sheathe()
    bx = BEAST_X - road - 8
    near = (-60 + 104 * ease(span(f, STEP, STEP + 12)), 262, 1.15)
    far = (bx + 30, SIT[1] + 3, 0.5)
    t = ease(span(f, DASH, STRIKE)) ** 1.3
    x = near[0] + (far[0] - near[0]) * t
    feet = near[1] + (far[1] - near[1]) * t
    s = near[2] + (far[2] - near[2]) * t
    if f < DASH:
        J = guard
    elif f < STRIKE + 12:
        J = blend(guard, lunge, ease(span(f, DASH, DASH + 3)))
    else:
        J = blend(lunge, home, ease(span(f, STRIKE + 12, STRIKE + 30)))
        if f >= HOME - 8:
            sw = dict(J['sword'])
            sw['blade'] = 8 - 7 * ease(span(f, HOME - 8, HOME))
            J = dict(J, sword=sw)
    J = anim.alive_pose(J, f / 3.2, 2.6 + 3 * (DASH <= f < STRIKE))
    return J, Xf(s, x, feet - 108 * s)


def blade_light(img, X, J, f):
    sw = J['sword']
    u = A([np.cos(sw['ang']), np.sin(sw['ang'])])
    K = A(sw['K'], float)
    if sw.get('sheath') or sw.get('blade', 44) < 20:
        return
    pts = [X.pt(K + u * (6 + i)) for i in range(int(sw['blade']))]
    for i, q in enumerate(pts):
        x, y = int(q[0]), int(q[1])
        if 0 <= x < W and 0 <= y < H:
            img[y, x] = NIGHT[11] if i % 3 else NIGHT[12]
    at = int((f - STEP - 12) * 2.6)
    if 0 <= at < len(pts):
        x, y = int(pts[at][0]), int(pts[at][1])
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0)):
            if 0 <= x + dx < W and 0 <= y + dy < H:
                img[y + dy, x + dx] = (240, 244, 250)


# ------------------------------------------------------------------ snow, sparks, breath, the double coming apart
RNG = np.random.default_rng(23)
SNOW = [dict(x=RNG.uniform(0, W), y=RNG.uniform(0, H), d=RNG.uniform(0.3, 1.9), v=RNG.uniform(0.6, 1.4),
             ph=RNG.uniform(0, 6.28), gust=RNG.random() < 0.55) for _ in range(330)]
SPARKS = [dict(x=RNG.uniform(-4, 4), t0=RNG.uniform(0, 60), v=RNG.uniform(0.6, 1.3), life=RNG.uniform(18, 40), ph=RNG.uniform(0, 6.28))
          for _ in range(22)]
BREATH = [36, 88, 140]
SHARDS = []
_r = np.random.default_rng(29)
_ys, _xs = np.nonzero(SITTER)
for i in _r.choice(len(_xs), 34, replace=False):
    ang = _r.uniform(-np.pi, 0.2)
    sp = _r.uniform(0.8, 3.6)
    SHARDS.append(dict(x=_xs[i] - SIT_O[0], y=_ys[i] - SIT_O[1], vx=np.cos(ang) * sp * 0.6 + 0.5, vy=np.sin(ang) * sp * 0.6 - 0.4,
                       spark=False, size=_r.integers(1, 3)))


def wind(f):
    g = span(f, GUST - 8, GUST + 6) * (1 - span(f, HIT + 10, HIT + 60) * 0.6)
    return 1.0 + 4.5 * g, g


def snow(img, f, cam, front):
    speed, g = wind(f)
    for p in SNOW:
        if (p['d'] >= 1.0) != front or (p['gust'] and g < 0.2) or (p['gust'] and p['ph'] > 4.2):
            continue
        drift = -0.55 * p['d'] * speed
        x = (p['x'] + drift * f - cam * PAN * p['d'] + np.sin(f * 0.07 + p['ph']) * 3 * p['d']) % (W + 20) - 10
        y = (p['y'] + p['v'] * p['d'] * f * (1 + g * 0.4)) % (H + 10) - 5
        xi, yi = int(x), int(y)
        if not (0 <= yi < H - 2 and 1 <= xi < W - 5):
            continue
        col = NIGHT[8] if p['d'] < 0.7 else NIGHT[11] if p['d'] < 1.4 else NIGHT[12]
        streak = int(g * 2.6 * p['d'])
        size = 1 + (p['d'] > 1.55)
        img[yi:yi + size, xi:xi + size] = col
        for k in range(1, streak + 1):                  # a short slanted tail, thinning out
            ty, tx = yi - k // 2, xi + k
            if ty >= 0 and BAY[ty % 8, tx % 8] < 1 - k / (streak + 1.5):
                img[ty, tx] = NIGHT[9] if col != NIGHT[8] else NIGHT[7]


def sparks(img, f, fx, fy, level):
    if level < 0.3:
        return
    for p in SPARKS:
        age = (f - p['t0']) % p['life']
        y = fy - 8 - age * p['v']
        x = fx + p['x'] + np.sin(age * 0.3 + p['ph']) * 2 + age * 0.15
        xi, yi = int(x), int(y)
        if 0 <= yi < H and 0 <= xi < W:
            img[yi, xi] = FIRE[6 if age < 6 else 5 if age < p['life'] * 0.6 else 3]


def breath(img, f, mx, my):
    for t0 in BREATH:
        a = f - t0
        if not 0 <= a < 34:
            continue
        rng = np.random.default_rng(t0)
        for k in range(9):
            x = mx + a * rng.uniform(0.25, 0.6) + rng.uniform(-1, 1) * a * 0.12
            y = my - a * rng.uniform(0.12, 0.35) + rng.uniform(-1, 1)
            if BAY[int(y) % 8, int(x) % 8] < 1 - a / 34 and 0 <= int(y) < H and 0 <= int(x) < W:
                img[int(y), int(x)] = NIGHT[9] if a < 14 else NIGHT[8]


DUST = []
_r = np.random.default_rng(31)
for _ in range(90):
    ang = _r.uniform(-np.pi, 0)
    sp = _r.uniform(0.3, 2.2)
    DUST.append(dict(x=_r.uniform(-30, 6), y=_r.uniform(-28, 0), vx=np.cos(ang) * sp, vy=np.sin(ang) * sp * 0.7,
                     dark=_r.random() < 0.5, size=int(_r.integers(1, 3))))


ASH_AT = STRIKE + 6
_ASH = {}


def ash_cloud(S):
    """every pixel of the beast as it stood when the cut went through, in the road's own pixels"""
    if 'p' in _ASH:
        return _ASH['p']
    road = S['road'].window(camera(ASH_AT)).start
    J, X = beast_at(ASH_AT, road)
    m = rig_mask(F.beast(X, 'grab', J=J))
    ys, xs = np.nonzero(m)
    rng = np.random.default_rng(41)
    xs = xs + road
    edge = (m & ~up(m))[ys, xs - road]
    span_x = xs.max() - xs.min() + 1
    # the wind blows to the left: the side facing it (the right) goes first, the cut speeds it
    start = ASH_AT + 6 + (xs.max() - xs) / span_x * 30 + rng.uniform(0, 8, len(xs))
    p = dict(x=xs.astype(float), y=ys.astype(float), start=start, vx=rng.uniform(1.0, 2.6, len(xs)), vy=rng.uniform(-0.7, 0.1, len(xs)),
             ph=rng.uniform(0, 6.28, len(xs)), life=rng.uniform(26, 46, len(xs)), edge=edge, ember=rng.random(len(xs)) < 0.07,
             grey=rng.uniform(0, 6, len(xs)))
    _ASH['p'] = p
    return p


ASH_COL = A([(8, 7, 9), (30, 28, 31), (52, 49, 52), (74, 70, 72), (96, 92, 92)], np.uint8)


def beast_ash(img, S, f, road):
    p = ash_cloud(S)
    a = f - ASH_AT
    if a < 0:
        return
    sx = p['x'] - road
    grey = np.clip((a - p['grey']) / 10.0, 0, 1)        # black to ash, all over in a few frames
    age = f - p['start']
    held = age < 0
    # still standing: grey body, embers crawling in it
    hx, hy = sx[held].astype(int), p['y'][held].astype(int)
    ok = (hx >= 0) & (hx < W) & (hy >= 0) & (hy < H)
    idx = np.clip((grey[held] * 3 + BAY[hy % 8, hx % 8] * 0.9).astype(int), 0, 3)
    idx = np.where(p['edge'][held], np.minimum(idx + 1, 4), idx)
    col = ASH_COL[idx]
    emb = p['ember'][held] & (np.sin(f * 0.9 + p['ph'][held] * 5) > -0.3) & (grey[held] > 0.2)
    col[emb] = A(FIRE[5], np.uint8)
    img[hy[ok], hx[ok]] = col[ok]
    # gone: carried off
    go = ~held & (age < p['life'])
    t = age[go]
    x = sx[go] - p['vx'][go] * t - 0.03 * t * t + np.sin(t * 0.25 + p['ph'][go]) * 2.5
    y = p['y'][go] + p['vy'][go] * t - 0.012 * t * t + np.sin(t * 0.18 + p['ph'][go] * 2) * 1.8
    keep = np.arange(go.sum()) % 3 == 0                 # it thins out as it goes
    keep |= t < 4
    xi, yi = x.astype(int), y.astype(int)
    ok = keep & (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
    life = t / p['life'][go]
    ok &= BAY[yi % 8, xi % 8] < 1.05 - life
    idx = np.clip(4 - (life * 4.2).astype(int), 1, 4)
    col = ASH_COL[idx]
    hot = p['ember'][go] & (life < 0.4)
    col[hot] = A(FIRE[4], np.uint8)
    img[yi[ok], xi[ok]] = col[ok]


def beast_dust(img, f, bx, by):
    """the beast coming apart: black flakes and snow"""
    a = f - STRIKE - 10
    if not 0 <= a < 40:
        return
    for p in DUST:
        x = bx + p['x'] + p['vx'] * a - a * 0.3
        y = by + p['y'] + p['vy'] * a + 0.05 * a * a
        xi, yi = int(x), int(y)
        if 0 <= yi < H - 2 and 0 <= xi < W - 2 and BAY[yi % 8, xi % 8] < 1.1 - a / 40:
            img[yi:yi + p['size'], xi:xi + p['size']] = NIGHT[1] if p['dark'] else NIGHT[11]


def shards(img, f, sx, sy):
    a = f - HIT
    if not 0 <= a < 40:
        return
    for p in SHARDS:
        x = sx + p['x'] + p['vx'] * a
        y = sy + p['y'] + p['vy'] * a + 0.09 * a * a
        xi, yi = int(x), int(y)
        if 0 <= yi < H - 2 and 0 <= xi < W - 2 and BAY[yi % 8, xi % 8] < 1.1 - a / 40:
            col = FIRE[6 - min(4, a // 6)] if p['spark'] else NIGHT[12 - min(4, a // 8)]
            img[yi:yi + p['size'], xi:xi + p['size']] = col


# ------------------------------------------------------------------ words and the frame
LINES = [(30, 168, ['На северных трактах школ не строили.', 'Там жили наёмники, охотники и беглецы.']),
         (276, 366, ['Ложный шаг, тень в метели, клинок в спину.', 'Всё, что спасало на дороге, стало ремеслом.'])]


def subtitles(img, f):
    face = font('palab.ttf', 13)
    for a, b, lines in LINES:
        t = min(span(f, a, a + 12), 1 - span(f, b - 10, b))
        if t <= 0:
            continue
        for i, line in enumerate(lines):
            y = H - BAR + 2 + i * 14
            x = int((W - face.getlength(line)) / 2)
            assert x > 4, line
            m = text_mask(W, H, (x, y), line, face) & (G.BS < t)
            img[(np.roll(m, 1, 0) | np.roll(m, 1, 1)) & ~m] = (0, 0, 0)
            img[m] = (206, 212, 222)


def camera(f):
    return 0.15 + 0.85 * (f / N) * (1 - 0.3 * span(f, HIT, N))


def build():
    return dict(sky=sky_layer(), far=forest(0.18, 11, 168, 24, 52, 70, 0.2, 0.22),
                near=forest(0.42, 12, 176, 50, 130, 26, 0.1, 0.12), road=road_layer(), fg=fg_layer())


def frame(S, f):
    cam = camera(f)
    level = fire_level(f)
    rgb = np.zeros((H, W, 3), np.float32)
    for name in ('sky', 'far', 'near', 'road'):
        L = S[name]
        win = L.window(cam)
        a = L.alpha[:, win]
        rgb[a] = L.rgb[:, win][a]
    road = S['road'].window(cam).start
    fx, fy = FX - road, FY
    yy, xx = G.YY, G.XX
    light = light_at(xx, yy, fx, fy, level)
    recv = S['road'].recv[:, S['road'].window(cam)]
    rgb += (recv * light)[..., None] * EMBER_COL[None, None] * 105 * (0.55 + 0.45 * np.clip(rgb.mean(-1) / 120.0, 0, 1))[..., None]
    sx = SIT[0] - road
    if f < HIT:
        figure_lit(rgb, SITTER, sx - SIT_O[0], SIT[1] - SIT_O[1], level, (fx, fy))
    else:
        cm, (cox, coy) = cloak_mask(f - HIT, f)
        figure_lit(rgb, cm, sx - cox, SIT[1] - coy, level, (fx, fy))
    blades(rgb, sx, SIT[1], level, (fx, fy))
    if LUNGE <= f < ASH_AT:
        J, X = beast_at(f, road)
        m = rig_mask(F.beast(X, 'grab', J=J))
        rgb[m] = A(NIGHT[0], np.float32)
        rgb[m & ~up(m)] = A(NIGHT[7], np.float32)
        rgb[m & ~left(m) & ~up(m)] = A(NIGHT[9], np.float32)
    L = S['fg']
    win = L.window(cam)
    a = L.alpha[:, win]
    rgb[a] = L.rgb[:, win][a] + (L.recv[:, win] * light)[a][..., None] * EMBER_COL * 60
    img = quantize(rgb, G.BS)
    pil = Image.fromarray(img)
    draw_fire(pil, f, fx, fy, level)
    img = np.asarray(pil).copy()
    sparks(img, f, fx, fy, level)
    breath(img, f, sx + 6, SIT[1] - 34)
    shards(img, f, sx, SIT[1])
    snow(img, f, cam, front=False)
    beast_ash(img, S, f, road)
    if DASH + 2 <= f < STRIKE + 8:                      # what he leaves in the air behind him
        for back, level in ((6, 0.18), (4, 0.32), (2, 0.5)):
            if f - back >= DASH:
                Jg, Xg = swordsman_at(min(f - back, STRIKE), road)
                mg = rig_mask(F.warrior(Jg, Xg, sword=False)) & (G.BS < level * (1 - span(f, STRIKE, STRIKE + 8)))
                img[mg] = NIGHT[3]
    if f >= STEP:
        J, X = swordsman_at(f, road)
        m = rig_mask(F.warrior(J, X))
        img[m] = NIGHT[0]
        img[m & ~left(m)] = NIGHT[6]
        img[m & ~up(m)] = NIGHT[8]
        blade_light(img, X, J, f)
        if HOME - 1 <= f < HOME + 5:                    # the click of the blade going home
            k = X.pt(A(J['sword']['K'], float))
            for d in range(1, 2 + (f - HOME + 1)):
                for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d)):
                    x_, y_ = int(k[0] + dx), int(k[1] + dy)
                    if 0 <= x_ < W and 0 <= y_ < H:
                        img[y_, x_] = NIGHT[12]
    if STRIKE <= f < STRIKE + 8:                        # the cut through its back
        bx, by = BEAST_X - road - 4, SIT[1]
        fade = 1 - span(f, STRIKE + 2, STRIKE + 8)
        pil = Image.fromarray(img)
        dr = ImageDraw.Draw(pil)
        dr.line([(bx - 62, by - 40), (bx - 20, by - 26), (bx + 18, by - 8)], fill=NIGHT[13], width=max(1, int(3 * fade)))
        img = np.asarray(pil).copy()
    snow(img, f, cam, front=True)
    for at in (HIT, STRIKE):
        if at <= f < at + 2:                            # the blink of a blow
            lum = img.astype(int).sum(axis=2)
            img = np.where((lum < 150)[..., None], A(NIGHT[0], np.uint8), A(NIGHT[13], np.uint8)).astype(np.uint8)
        if at + 2 <= f < at + 10:
            img = np.roll(img, (int(np.sin(f * 7) * (5 - (f - at) // 2)), int(np.cos(f * 5) * (4 - (f - at) // 2))), (0, 1))
    dark = (G.VIGNETTE - 0.42) * 1.6 > G.BS
    img[dark] = (img[dark] * 0.55).astype(np.uint8)
    fade = span(f, 0, 20) * (1 - span(f, N - 16, N))
    if fade < 1:
        img[G.BS >= fade] = (3, 3, 5)
    img[:BAR] = (3, 3, 5)
    img[H - BAR:] = (3, 3, 5)
    subtitles(img, f)
    return img


# ------------------------------------------------------------------ the sound: wind, fire, the gust, the thud, the draw
SR = 44100


def band(rng, n, lo, hi):
    spec = np.fft.rfft(rng.standard_normal(n))
    freq = np.fft.rfftfreq(n, 1 / SR)
    spec *= np.clip((freq - lo * 0.7) / (lo * 0.3 + 1), 0, 1) * np.clip((hi * 1.3 - freq) / (hi * 0.3), 0, 1)
    out = np.fft.irfft(spec, n)
    return out / (np.abs(out).max() + 1e-9)


def track(seconds):
    rng = np.random.default_rng(3)
    n = int(SR * seconds)
    t = np.arange(n) / SR
    sec = lambda fr: fr / FPS
    gust = np.clip((t - sec(GUST - 10)) / 0.8, 0, 1) * (1 - np.clip((t - sec(HIT + 10)) / 2.5, 0, 1) * 0.65)
    windy = band(rng, n, 150, 1400) * (0.32 + 0.12 * np.sin(2 * np.pi * 0.13 * t) + 0.55 * gust)
    howl = np.sin(2 * np.pi * np.cumsum(420 + 140 * np.sin(2 * np.pi * 0.21 * t) + 260 * gust) / SR) * 0.05 * (0.4 + gust)
    out = windy + howl
    fire = np.clip(1 - (t - sec(GUST)) / 0.6, 0, 1)
    crackle = np.zeros(n)
    for _ in range(260):
        i = int(rng.uniform(0, n - 600))
        k = np.arange(500)
        crackle[i:i + 500] += rng.standard_normal(500) * np.exp(-k / rng.uniform(20, 70)) * rng.uniform(0.1, 0.5)
    out += crackle * fire * 0.5 + band(rng, n, 60, 260) * fire * 0.12
    i = int(SR * sec(HIT))
    k = np.arange(int(SR * 0.9))
    thud = np.sin(2 * np.pi * np.cumsum(44 + 70 * np.exp(-k / SR / 0.06)) / SR) * np.exp(-k / SR / 0.3)
    puff = band(rng, len(k), 300, 6000) * np.exp(-k / SR / 0.18) * 0.5
    out[i:i + len(k)] += (thud * 0.9 + puff)[:n - i]
    i = int(SR * sec(STEP + 4))
    k = np.arange(int(SR * 1.4))
    draw = band(rng, len(k), 2500, 9000) * np.sin(np.clip(k / (SR * 0.35), 0, 1) * np.pi) ** 2 * 0.4
    ring = sum(np.sin(2 * np.pi * fq * k / SR) for fq in (2210, 3480, 5130)) / 3 * np.exp(-k / SR / 0.5) * np.clip(k / SR / 0.3 - 0.8, 0, 1)
    out[i:i + len(k)] += (draw + ring * 0.35)[:n - i]
    i = int(SR * sec(DASH))
    k = np.arange(int(SR * 0.4))
    out[i:i + len(k)] += band(rng, len(k), 400, 3000) * np.sin(np.linspace(0, np.pi, len(k))) ** 3 * 0.6
    i = int(SR * sec(STRIKE))
    k = np.arange(int(SR * 1.0))
    cut = band(rng, len(k), 2000, 10000) * np.exp(-k / SR / 0.03) * 0.7
    tone = sum(np.sin(2 * np.pi * fq * k / SR) for fq in (1690, 2910, 4130)) / 3 * np.exp(-k / SR / 0.15) * 0.6
    body = np.sin(2 * np.pi * np.cumsum(52 + 60 * np.exp(-k / SR / 0.05)) / SR) * np.exp(-k / SR / 0.25) * 0.8
    out[i:i + len(k)] += (cut + tone + body)[:n - i]
    i = int(SR * sec(STRIKE + 12))
    k = np.arange(int(SR * 0.7))
    out[i:i + len(k)] += (band(rng, len(k), 80, 500) * np.exp(-k / SR / 0.12) * 0.6)[:n - i]
    i = int(SR * sec(HOME))
    k = np.arange(int(SR * 0.3))
    click = band(rng, len(k), 1500, 7000) * np.exp(-k / SR / 0.006) + sum(np.sin(2 * np.pi * fq * k / SR) for fq in (1760, 2630)) / 2 * np.exp(-k / SR / 0.05)
    out[i:i + len(k)] += (click * 0.6)[:n - i]
    out *= np.clip(t / 1.0, 0, 1) * np.clip((seconds - t) / 1.0, 0, 1)
    return out


def main():
    S = build()
    if len(sys.argv) > 1:
        picks = [221, 224, 228, 240, 268, 278, 290, 306]
        sheet = Image.new('RGB', (W * 2 * 2 + 6, H * 2 * 4 + 18), (255, 0, 255))
        for i, f in enumerate(picks):
            sheet.paste(Image.fromarray(frame(S, f)).resize((W * 2, H * 2), Image.NEAREST), (i % 2 * (W * 2 + 6), i // 2 * (H * 2 + 6)))
        sheet.save(sys.argv[1])
        return
    os.makedirs(OUT, exist_ok=True)
    wav, mp4, gif = (os.path.join(OUT, 'north_v3' + e) for e in ('.wav', '.mp4', '.gif'))
    x = track(N / FPS)
    x = np.int16(x / np.abs(x).max() * 0.88 * 32767)
    with wave.open(wav, 'wb') as fh:
        fh.setnchannels(1)
        fh.setsampwidth(2)
        fh.setframerate(SR)
        fh.writeframes(x.tobytes())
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
