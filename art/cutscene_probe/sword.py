"""The Sword: a stone plateau above a sea of clouds at dawn. Students stand in the same stance along the edge, the camera
moves in on the master. The wind dies, a leaf drifts past, one cut nobody sees, the leaf falls in two, the blade goes home.

Layers are drawn at twice the screen size and the camera crops them (a push-in without blur), then the frame is put
back on the palette with ordered dither.

    python sword.py look.png     a few frames only
    python sword.py              out/sword.mp4 (1920x1080, sound) and out/sword.gif
"""
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
import gates as G  # noqa: E402
from gates import noise, line_noise, BAY, ease, span, up, down, left, right, font, text_mask  # noqa: E402
import anim  # noqa: E402
from anim import F, Xf, Canvas, render_figure, blend  # noqa: E402

A = np.array
W, H, BAR, FPS = G.W, G.H, G.BAR, 24
LW, LH = 960, 540
N = 16 * FPS
OUT = G.OUT

QUIET, CUT, HOME = 196, 232, 298

PAL = A([(10, 14, 34), (16, 24, 52), (26, 38, 74), (40, 56, 100), (60, 78, 126), (88, 102, 150),
         (70, 64, 108), (96, 86, 130), (128, 112, 152), (160, 136, 166),
         (196, 150, 150), (226, 170, 140), (244, 196, 150), (252, 222, 170), (255, 242, 206),
         (12, 10, 20), (22, 20, 34), (34, 30, 48), (48, 42, 62),
         (180, 120, 60), (222, 164, 82), (250, 206, 120), (150, 80, 90), (190, 70, 40)], np.float32)
INK, INK2 = (12, 10, 20), (22, 20, 34)
RIM, RIM2, RIM3 = (250, 206, 120), (222, 164, 82), (180, 120, 60)
LIGHT = (255, 242, 206)


def quantize(rgb, Bm):
    j = rgb + (Bm[..., None] - 0.5) * 18
    d = ((j[..., None, :] - PAL[None, None]) ** 2).sum(-1)
    return PAL[d.argmin(-1)].astype(np.uint8)


def lerp_stops(t, stops):
    t = np.clip(t, 0, 1)
    xs = [s for s, _ in stops]
    out = np.zeros(t.shape + (3,), np.float32)
    for k in range(3):
        out[..., k] = np.interp(t, xs, [c[k] for _, c in stops])
    return out


def stretched(h, w, cx, cy, seed, octaves=3):
    """noise long in x: clouds and haze"""
    n = noise(h // cy + 2, w // cx + 2, 2, seed, octaves)
    im = Image.fromarray(n.astype(np.float32), 'F').resize(((w // cx + 2) * cx, (h // cy + 2) * cy), Image.BILINEAR)
    return np.asarray(im)[:h, :w]


def grid(h, w):
    return np.mgrid[0:h, 0:w].astype(np.float32)


class Layer:
    def __init__(self, depth, rgb, alpha, extra_w=0):
        self.depth = depth
        a = (alpha * 255).astype(np.uint8)
        self.im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), a]), 'RGBA')
        self.extra = extra_w


SUN = (700, 318)
HORIZON = 330


# ------------------------------------------------------------------ far things
def sky():
    yy, xx = grid(LH, LW)
    rgb = lerp_stops(yy / LH, [(0, (12, 16, 40)), (0.3, (34, 50, 92)), (0.5, (96, 92, 134)), (0.58, (200, 150, 146)),
                                 (0.62, (246, 206, 160)), (1, (250, 214, 166))])
    d = np.sqrt((xx - SUN[0]) ** 2 + ((yy - SUN[1]) * 1.6) ** 2)
    rgb += (np.exp(-d / 120.0) * 0.9 + np.exp(-d / 420.0) * 0.3)[..., None] * A([255, 196, 120], np.float32) * 0.6
    streak = stretched(LH, LW, 24, 3, 3)
    band = np.exp(-((yy - 190) / 70.0) ** 2)
    cl = (streak * band > 0.36)
    under = cl & ~down(cl)
    rgb[cl] = rgb[cl] * 0.55 + A([110, 100, 150], np.float32) * 0.45
    rgb[under] = A([226, 160, 150], np.float32)
    disc = d < 30
    rgb[disc] = A([255, 244, 214], np.float32)
    return Layer(0.0, rgb, np.ones((LH, LW)))


def peaks():
    yy, xx = grid(LH, LW)
    rgb = np.zeros((LH, LW, 3), np.float32)
    alpha = np.zeros((LH, LW), bool)
    x = np.arange(LW, dtype=np.float32)
    for base, spec, body, snow, lit, seed in (
            (HORIZON + 6, ((120, 92, 150), (300, 120, 170), (520, 70, 130), (880, 110, 160)), (104, 100, 146), (150, 140, 176), (230, 176, 156), 61),
            (HORIZON + 10, ((40, 60, 120), (430, 176, 190), (760, 84, 140)), (62, 60, 98), (132, 124, 162), (240, 186, 142), 62)):
        ridge = np.full(LW, float(base))
        tops = np.zeros(LW)
        for cx, hgt, wid in spec:
            prof = hgt * np.clip(1 - np.abs(x - cx) / wid, 0, 1) ** 1.25
            better = base - prof < ridge
            ridge = np.where(better, base - prof, ridge)
            tops = np.where(better, prof / max(1, hgt), tops)
        ridge += line_noise(LW, 14, seed) * 10 + line_noise(LW, 4, seed + 1, 1) * 4
        m = yy > ridge[None, :]
        smooth = np.convolve(np.pad(ridge, 12, mode='edge'), np.ones(25) / 25, 'valid')
        slope = np.gradient(smooth)
        facing = np.clip(slope * 1.6, -1, 1)[None, :]       # > 0: the slope faces the sun on the right
        depth = (yy - ridge[None, :])
        reach = np.exp(-np.clip(depth, 0, None) / (30 + 50 * tops[None, :]))
        snowy = m & (depth < 26 * tops[None, :] + noise(LH, LW, 6, seed + 2) * 10 - 4) & (tops[None, :] > 0.35)
        c = np.broadcast_to(A(body, np.float32), (LH, LW, 3)).copy()
        c[snowy] = A(snow, np.float32)
        l = (np.clip(facing, 0, 1) * reach)[..., None]
        sh = (np.clip(-facing, 0, 1) * 0.25)[..., None]
        c = c * (1 - l) + A(lit, np.float32) * l
        c = np.where(snowy[..., None], c * (1 - l) + A((252, 222, 190), np.float32) * l, c)
        c = c * (1 - sh)
        rgb = np.where(m[..., None], c, rgb)
        alpha |= m
    return Layer(0.12, rgb, alpha)


CLOUD_W = 1500


def clouds():
    yy, xx = grid(LH, CLOUD_W)
    n = stretched(LH, CLOUD_W, 10, 5, 71) * 0.6 + noise(LH, CLOUD_W, 18, 72) * 0.4
    puff = n + (yy - HORIZON) / 110.0
    m = puff > 0.78
    first = np.argmax(m, axis=0)
    depth = yy - first[None, :]
    # second bank, lower and nearer
    n2 = stretched(LH, CLOUD_W, 14, 6, 73) * 0.6 + noise(LH, CLOUD_W, 26, 74) * 0.4
    m2 = (n2 + (yy - 430) / 80.0) > 0.8
    first2 = np.argmax(m2, axis=0)
    d2 = yy - first2[None, :]
    inner = noise(LH, CLOUD_W, 8, 75)
    # lit where the puff is thin (its edges and tops), darker inside and lower down: no per-column banding
    tone = np.clip((puff - 0.78) * 0.8 + (yy - HORIZON) / 420.0 + (inner - 0.5) * 0.16, 0, 1)
    rgb = lerp_stops(tone, [(0, (252, 222, 170)), (0.05, (244, 196, 150)), (0.14, (226, 170, 140)), (0.3, (196, 150, 150)),
                            (0.5, (128, 112, 152)), (0.75, (96, 86, 130)), (1, (70, 64, 108))])
    p2 = n2 + (yy - 430) / 80.0
    tone2 = np.clip((p2 - 0.8) * 1.0 + (yy - 430) / 300.0 + (inner - 0.5) * 0.16, 0, 1)
    rgb2 = lerp_stops(tone2, [(0, (244, 196, 150)), (0.1, (196, 150, 150)), (0.35, (128, 112, 152)), (1, (70, 64, 108))])
    rgb = np.where(m2[..., None], rgb2, rgb)
    return Layer(0.28, rgb, m | m2, CLOUD_W - LW)


def shrine():
    """an old shrine on a spur of rock behind them, in the haze"""
    im = Image.new('RGBA', (LW, LH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rock, lit, dark = (52, 48, 80, 255), (222, 164, 130, 255), (40, 36, 64, 255)
    spur = [(20, 420), (60, 330), (110, 290), (140, 262), (250, 258), (282, 286), (300, 330), (340, 420)]
    d.polygon(spur, fill=rock)
    for i in range(10):                                  # steps up to the gate
        y = 330 - i * 7
        x = 300 - i * 5
        d.line([(x - 14, y), (x, y)], fill=dark, width=2)
        d.line([(x, y), (x, y - 6)], fill=lit, width=1)
    gate = (150, 80, 90, 255)
    for px in (182, 222):
        d.rectangle((px - 3, 204, px + 3, 260), fill=gate)
    d.polygon([(160, 196), (244, 196), (250, 188), (232, 192), (172, 192), (154, 188)], fill=gate)
    d.rectangle((172, 206, 232, 211), fill=gate)
    d.line([(244, 196), (250, 188)], fill=lit, width=2)
    for lx in (146, 258):                                # stone lanterns
        d.rectangle((lx - 2, 246, lx + 2, 260), fill=dark)
        d.rectangle((lx - 5, 240, lx + 5, 246), fill=dark)
        d.polygon([(lx - 7, 240), (lx + 7, 240), (lx, 233)], fill=dark)
        d.point((lx + 1, 243), fill=(252, 222, 170, 255))
    a = np.asarray(im)
    rgb = a[..., :3].astype(np.float32)
    m = a[..., 3] > 0
    yy, xx = grid(LH, LW)
    rock_px = np.all(a[..., :3] == A(rock[:3]), axis=2)
    tex = noise(LH, LW, 10, 51) * 0.6 + noise(LH, LW, 3, 52, 1) * 0.4
    rgb[rock_px] = rgb[rock_px] * (0.75 + 0.5 * tex[rock_px])[:, None]
    glow = np.clip((xx - 200) / 100.0, 0, 1) * np.clip(1 - (yy - 260) / 140.0, 0, 1)
    rgb[rock_px] = rgb[rock_px] * (1 - glow[rock_px, None] * 0.5) + A(lit[:3], np.float32) * glow[rock_px, None] * 0.5
    edge = m & ~right(m)
    rgb[edge] = A(lit[:3], np.float32)
    return Layer(0.45, rgb, m)


# ------------------------------------------------------------------ the plateau and what is close
EDGE_X, TOP_Y = 820, 400
POSTS = (120, 300)


def plateau():
    yy, xx = grid(LH, LW)
    surf = TOP_Y + line_noise(LW, 30, 81)[None, :] * 4
    cliff = EDGE_X + (yy - TOP_Y) * 0.18 + line_noise(LH, 10, 82, 2)[:, None] * 10
    m = (yy > surf) & (xx < cliff)
    strata = np.sin((yy + noise(LH, LW, 20, 83) * 30) * 0.18) * 0.5 + 0.5
    tone = 0.2 + strata * 0.25 + noise(LH, LW, 6, 84) * 0.3
    rgb = lerp_stops(tone, [(0, INK), (0.4, INK2), (0.7, (34, 30, 48)), (1, (48, 42, 62))])
    top = m & ~up(m)
    near_edge = np.clip(1 - (EDGE_X - xx) / 700.0, 0, 1)
    for k, c in ((0, RIM), (1, RIM2), (2, RIM3)):
        band = m & (yy > surf + k) & (yy <= surf + k + 1)
        rgb[band & (BAYS(LH, LW) < 0.35 + near_edge * 0.65 - k * 0.2)] = A(c, np.float32)
    face = m & (xx > cliff - 16)
    glow = np.clip(1 - (cliff - xx) / 16.0, 0, 1) * np.clip(1 - (yy - TOP_Y) / 140.0, 0, 1)
    sel = face & (BAYS(LH, LW) < glow)
    rgb[sel] = A(RIM3, np.float32)
    rgb[m & ~right(m)] = A(RIM, np.float32)
    for px in POSTS:                                     # posts for the rope
        post = (np.abs(xx - px) < 4) & (yy > TOP_Y - 76) & (yy <= surf)
        rgb[post] = A(INK, np.float32)
        rgb[post & ~right(post)] = A(RIM2, np.float32)
        m |= post
    for bx, by, r in ((420, TOP_Y + 2, 10), (470, TOP_Y + 2, 6), (60, TOP_Y + 2, 14)):
        rock = ((xx - bx) ** 2 / r ** 2 + (yy - by) ** 2 / (r * 0.6) ** 2 < 1) & (yy <= by + 2)
        rgb[rock] = A(INK2, np.float32)
        rgb[rock & ~up(rock)] = A(RIM3, np.float32)
        m |= rock
    return Layer(0.8, rgb, m)


def BAYS(h, w):
    return BAY[np.arange(h)[:, None] % 8, np.arange(w)[None, :] % 8]


def foreground():
    im = Image.new('RGBA', (LW, LH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = INK + (255,)
    d.polygon([(0, 470), (60, 452), (130, 470), (170, 540), (0, 540)], fill=ink)
    rng = np.random.default_rng(91)
    trunk = [(-30, 30), (80, 52), (170, 60), (260, 86), (330, 92)]
    d.line(trunk, fill=ink, width=9)
    for i in range(len(trunk) - 1):
        (x0, y0), (x1, y1) = trunk[i], trunk[i + 1]
        for t in np.linspace(0.1, 0.9, 4):
            bx, by = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            tip = (bx + rng.uniform(20, 60), by + rng.uniform(-30, 30))
            d.line([(bx, by), tip], fill=ink, width=3)
            for k in range(14):                              # a fan of needles
                a = rng.uniform(0, 2 * np.pi)
                L = rng.uniform(10, 22)
                d.line([tip, (tip[0] + np.cos(a) * L, tip[1] + np.sin(a) * L * 0.7)], fill=ink, width=2)
    a = np.asarray(im)
    m = a[..., 3] > 0
    rgb = a[..., :3].astype(np.float32)
    rgb[m & ~down(m) & (BAYS(LH, LW) < 0.5)] = A(RIM3, np.float32)
    return Layer(1.15, rgb, m)


# ------------------------------------------------------------------ the camera
TARGET = (742, 352)                                      # the master, in the plateau's pixels


def zoom(f):
    return 1 + 0.5 * ease(span(f, 16, HOME + 10))


def crop(layer, f):
    z = 1 + (zoom(f) - 1) * layer.depth
    w, h = LW / z, LH / z
    x0 = TARGET[0] * (1 - 1 / z)
    y0 = TARGET[1] * (1 - 1 / z)
    if layer.extra:
        x0 += 60 + f * 0.9
    return x0, y0, w, h


def to_screen(layer, f, p):
    x0, y0, w, h = crop(layer, f)
    return ((p[0] - x0) * W / w, (p[1] - y0) * H / h), W / w


def compose(layer, f, im=None):
    x0, y0, w, h = crop(layer, f)
    src = layer.im if im is None else im
    out = np.asarray(src.resize((W, H), Image.BOX, box=(x0, y0, x0 + w, y0 + h)))
    return out[..., :3].astype(np.float32), out[..., 3] > 110


# ------------------------------------------------------------------ the rope, its papers, the grass: the wind
def wind_level(f):
    return 1.0 - 0.9 * ease(span(f, QUIET, QUIET + 26)) * (1 - ease(span(f, CUT + 14, CUT + 50)))


def plateau_live(base, f):
    im = base.im.copy()
    d = ImageDraw.Draw(im)
    wl = wind_level(f)
    (x0, x1) = POSTS
    y = TOP_Y - 70
    pts = []
    for i in range(21):
        t = i / 20
        sag = np.sin(np.pi * t) * 22
        pts.append((x0 + (x1 - x0) * t, y + sag + np.sin(f * 0.21 + t * 5) * 2 * wl))
    d.line(pts, fill=INK + (255,), width=4)
    for k, i in enumerate((4, 8, 12, 16)):               # the zigzag papers
        px, py = pts[i]
        sway = (np.sin(f * 0.5 + k * 1.7) * 6 + 10) * wl
        zig = [(px, py), (px + 4 - sway * 0.3, py + 8), (px - 4 - sway * 0.6, py + 14), (px + 2 - sway, py + 22), (px - 4 - sway * 1.3, py + 30)]
        d.line(zig, fill=(244, 236, 214, 255), width=4)
    rng = np.random.default_rng(93)
    for _ in range(46):                                  # grass along the edge
        gx = rng.uniform(380, EDGE_X - 6)
        gh = rng.uniform(10, 26)
        bend = (np.sin(f * 0.3 + gx * 0.1) * 3 + 8) * wl + 1
        d.line([(gx, TOP_Y + 1), (gx - bend * 0.4, TOP_Y - gh * 0.6), (gx - bend, TOP_Y - gh)], fill=INK + (255,), width=2)
    return im


# ------------------------------------------------------------------ the people
STUDENTS = [(250, 0.72, 0.0), (370, 0.74, 1.3), (490, 0.76, 2.1), (610, 0.78, 3.4)]
MASTER = (742, 0.84)
_CV = {}


def rig_mask(parts):
    cv = Canvas(W, H, (255, 0, 255))
    render_figure(cv, parts, anim.P, light=(1, -1), rim2=False)
    return ~np.all(cv.img == A((255, 0, 255), np.uint8), axis=2)


def backlit(img, m):
    """black against the dawn, the sun on the right edge and the top"""
    img[m] = INK
    img[m & ~up(m)] = RIM2
    sec = m & ~right(right(m)) & right(m)
    sel = sec & (G.BS < 0.5)
    img[sel] = RIM3
    img[m & ~right(m)] = RIM


def master_pose(f):
    stance, cut, home, calm = F.pose_stance(), F.pose_slash(), F.pose_sheathe(), F.pose_calm()
    if f < CUT:
        J = stance
    elif f < CUT + 30:
        J = cut
    else:
        J = blend(cut, home, ease(span(f, CUT + 30, HOME - 10)))
        if f >= HOME - 10:
            sw = dict(J['sword'])
            sw['blade'] = 8 - 7 * ease(span(f, HOME - 8, HOME))
            J = dict(J, sword=sw)
    return anim.alive_pose(J, f / 3.0, 1.0 + 3.0 * wind_level(f))


def people(img, S, f):
    plat = S['plateau']
    for x, s, ph in STUDENTS:
        (sx, sy), k = to_screen(plat, f, (x, TOP_Y + 1))
        J = anim.alive_pose(F.pose_stance(), f / 3.0 + ph, 1.0 + 3.0 * wind_level(f))
        backlit(img, rig_mask(F.warrior(J, Xf(s * k, sx, sy - 108 * s * k))))
    (sx, sy), k = to_screen(plat, f, (MASTER[0], TOP_Y + 1))
    J = master_pose(f)
    X = Xf(MASTER[1] * k, sx, sy - 108 * MASTER[1] * k)
    backlit(img, rig_mask(F.warrior(J, X)))
    sw = J['sword']
    if not sw.get('sheath') and sw.get('blade', 44) >= 20:
        u = A([np.cos(sw['ang']), np.sin(sw['ang'])])
        K = A(sw['K'], float)
        for i in range(int(sw['blade'])):
            q = X.pt(K + u * (6 + i))
            if 0 <= int(q[0]) < W and 0 <= int(q[1]) < H:
                img[int(q[1]), int(q[0])] = LIGHT
    return X, J


def cut_line(S):
    """the line of the cut on screen: along the blade as it ends, through the whole frame"""
    if 'cut' not in _CV:
        J = F.pose_slash()
        (sx, sy), k = to_screen(S['plateau'], CUT, (MASTER[0], TOP_Y + 1))
        X = Xf(MASTER[1] * k, sx, sy - 108 * MASTER[1] * k)
        sw = J['sword']
        u = A([np.cos(sw['ang']), np.sin(sw['ang'])])
        a = X.pt(A(sw['K'], float) + u * 6)
        b = X.pt(A(sw['K'], float) + u * (6 + sw['blade']))
        dvec = (b - a) / np.linalg.norm(b - a)
        mid = (a + b) / 2
        _CV['cut'] = (mid, dvec)
    return _CV['cut']


# ------------------------------------------------------------------ the leaf
def leaf_at(S, f):
    mid, dvec = cut_line(S)
    p = mid + dvec * 4
    if f <= CUT:
        t = span(f, CUT - 64, CUT)
        start = A([W + 6, p[1] - 40])
        q = start + (p - start) * t
        q = q + A([0, np.sin(t * 9) * 8 * (1 - t)])
        return [(q, (f // 4) % 2)]
    a = f - CUT
    return [(p + A([-1.6 * a, 0.5 * a + 0.03 * a * a + np.sin(a * 0.4) * 3]), (a // 3) % 2),
            (p + A([-0.6 * a, -0.4 * a + 0.05 * a * a + np.sin(a * 0.3 + 1) * 4]), (a // 5) % 2 + 2)]


def draw_leaf(img, q, kind):
    x, y = int(q[0]), int(q[1])
    shapes = {0: ((0, 0), (1, 0), (2, 0), (1, -1), (3, -1)), 1: ((0, 0), (1, 0), (1, 1), (2, 1), (0, -1)),
              2: ((0, 0), (1, 0), (1, -1)), 3: ((0, 0), (0, 1), (1, 1))}
    for dx, dy in shapes[kind]:
        for ex in (0, 1):
            for ey in (0, 1):
                px, py = x + dx * 2 + ex, y + dy * 2 + ey
                if 0 <= px < W and 0 <= py < H:
                    img[py, px] = (190, 70, 40) if (dx + dy) % 2 else (222, 120, 60)


# ------------------------------------------------------------------ dust in the light
RNG = np.random.default_rng(5)
MOTES = [dict(x=RNG.uniform(0, W), y=RNG.uniform(40, 230), v=RNG.uniform(0.3, 1.2), ph=RNG.uniform(0, 6.28)) for _ in range(40)]


def motes(img, f):
    wl = wind_level(f)
    for p in MOTES:
        x = (p['x'] - f * p['v'] * (0.3 + wl)) % W
        y = p['y'] + np.sin(f * 0.05 + p['ph']) * 6
        xi, yi = int(x), int(y)
        if 0 <= xi < W and 0 <= yi < H:
            img[yi, xi] = (252, 222, 170) if p['v'] > 0.8 else (226, 170, 140)


# ------------------------------------------------------------------ words
LINES = [(28, 172, ['Одни ушли в горы, выше облаков.', 'Годами отбрасывали всё лишнее и оставили скорость.']),
         (270, 366, ['Лучший бой заканчивается раньше,', 'чем враг успевает поднять клинок.'])]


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
            img[m] = (236, 226, 206)


# ------------------------------------------------------------------ one frame
def build():
    return dict(sky=sky(), peaks=peaks(), clouds=clouds(), shrine=shrine(), plateau=plateau(), fg=foreground())


def frame(S, f):
    rgb = np.zeros((H, W, 3), np.float32)
    for name in ('sky', 'peaks', 'clouds', 'shrine', 'plateau', 'fg'):
        L = S[name]
        im = plateau_live(L, f) if name == 'plateau' else None
        c, a = compose(L, f, im)
        if name == 'fg':
            sway = int(round(np.sin(f * 0.13) * 1.5 * wind_level(f)))
            c, a = np.roll(c, sway, 0), np.roll(a, sway, 0)
        rgb[a] = c[a]
    img = quantize(rgb, G.BS)
    motes(img, f)
    people(img, S, f)
    for q, kind in leaf_at(S, f):
        draw_leaf(img, q, kind)
    mid, dvec = cut_line(S)
    nrm = A([-dvec[1], dvec[0]])
    side = (G.XX - mid[0]) * nrm[0] + (G.YY - mid[1]) * nrm[1]
    if CUT <= f < CUT + 2:                               # the blink
        lum = img.astype(int).sum(axis=2)
        img = np.where((lum < 330)[..., None], A(INK, np.uint8), A(LIGHT, np.uint8)).astype(np.uint8)
        img[np.abs(side) < 1.2] = (255, 255, 255)
    elif CUT + 2 <= f < CUT + 30:                         # the world slips along the cut, and settles back
        o = 4 * ease(span(f, CUT + 2, CUT + 6)) * (1 - ease(span(f, CUT + 18, CUT + 30)))
        if o > 0.4:
            shift = dvec * o
            moved = np.roll(img, (int(round(shift[1])), int(round(shift[0]))), (0, 1))
            above = side < 0
            img = np.where(above[..., None], moved, img)
        line = np.abs(side) < 0.9
        fade = 1 - span(f, CUT + 10, CUT + 30)
        img[line & (G.BS < fade)] = LIGHT
    dark = (G.VIGNETTE - 0.48) * 1.4 > G.BS
    img[dark] = (img[dark] * 0.6).astype(np.uint8)
    fade = span(f, 0, 20) * (1 - span(f, N - 16, N))
    if fade < 1:
        img[G.BS >= fade] = (4, 4, 8)
    img[:BAR] = (4, 4, 8)
    img[H - BAR:] = (4, 4, 8)
    subtitles(img, f)
    return img


# ------------------------------------------------------------------ the sound: high wind, wooden plates, the cut
SR = 44100


def band(rng, n, lo, hi):
    spec = np.fft.rfft(rng.standard_normal(n))
    freq = np.fft.rfftfreq(n, 1 / SR)
    spec *= np.clip((freq - lo * 0.7) / (lo * 0.3 + 1), 0, 1) * np.clip((hi * 1.3 - freq) / (hi * 0.3), 0, 1)
    out = np.fft.irfft(spec, n)
    return out / (np.abs(out).max() + 1e-9)


def track(seconds):
    rng = np.random.default_rng(8)
    n = int(SR * seconds)
    t = np.arange(n) / SR
    fr = t * FPS
    wl = np.array([wind_level(x) for x in np.arange(0, N + 1)])
    env = np.interp(fr, np.arange(len(wl)), wl)
    env = np.where((fr > CUT - 10) & (fr < CUT + 10), env * 0.0, env)
    windy = band(rng, n, 250, 2600) * (0.35 + 0.15 * np.sin(2 * np.pi * 0.17 * t)) * env
    whistle = np.sin(2 * np.pi * np.cumsum(980 + 220 * np.sin(2 * np.pi * 0.23 * t)) / SR) * 0.035 * env
    out = windy + whistle
    for at in np.arange(30, N, 38) + rng.integers(-6, 6, len(np.arange(30, N, 38))):   # wooden plates knocking
        if QUIET - 6 < at < CUT + 40:
            continue
        i = int(SR * at / FPS)
        k = np.arange(int(SR * 0.18))
        knock = sum(np.sin(2 * np.pi * fq * k / SR) for fq in (640, 910, 1370)) / 3 * np.exp(-k / SR / 0.03)
        out[i:i + len(k)] += knock[:n - i] * 0.25
    i = int(SR * CUT / FPS)
    k = np.arange(int(SR * 2.2))
    swish = band(rng, len(k), 3000, 12000) * np.exp(-k / SR / 0.025)
    ring = sum(np.sin(2 * np.pi * fq * k / SR) for fq in (2440, 3720, 5610)) / 3 * np.exp(-k / SR / 0.7)
    out[i:i + len(k)] += (swish * 0.8 + ring * 0.3)[:n - i]
    i = int(SR * HOME / FPS)
    k = np.arange(int(SR * 0.3))
    click = band(rng, len(k), 1500, 7000) * np.exp(-k / SR / 0.006) + sum(np.sin(2 * np.pi * fq * k / SR) for fq in (1760, 2630)) / 2 * np.exp(-k / SR / 0.05)
    out[i:i + len(k)] += (click * 0.6)[:n - i]
    out *= np.clip(t / 1.0, 0, 1) * np.clip((seconds - t) / 1.0, 0, 1)
    return out


def main():
    S = build()
    if len(sys.argv) > 1:
        picks = [30, 150, 214, 231, 232, 236, 262, 330]
        sheet = Image.new('RGB', (W * 2 * 2 + 6, H * 2 * 4 + 18), (255, 0, 255))
        for i, f in enumerate(picks):
            sheet.paste(Image.fromarray(frame(S, f)).resize((W * 2, H * 2), Image.NEAREST), (i % 2 * (W * 2 + 6), i // 2 * (H * 2 + 6)))
        sheet.save(sys.argv[1])
        return
    os.makedirs(OUT, exist_ok=True)
    wav, mp4, gif = (os.path.join(OUT, 'sword' + e) for e in ('.wav', '.mp4', '.gif'))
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
