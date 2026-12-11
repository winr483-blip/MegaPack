"""The Sword, second cut. Four shots instead of one push-in (wide, the students, the master close, wide again), the sun
coming up through the whole scene, figures standing on the rock with shadows, and an iai cut where only the arms and
the blade move. The cut does something to the world: the sea of clouds is split along it.

    python sword2.py look.png    a few frames only
    python sword2.py             out/sword_v2.mp4 (1920x1080, sound) and out/sword_v2.gif
"""
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
import sword as S0  # noqa: E402
from sword import (G, A, W, H, BAR, FPS, LW, LH, INK, INK2, RIM, RIM2, RIM3, LIGHT, HORIZON, TOP_Y, MASTER, STUDENTS,  # noqa: E402
                   quantize, lerp_stops, stretched, grid, plateau_live, rig_mask, backlit, draw_leaf, subtitles, band)
from gates import ease, span, up, down, left, right, noise  # noqa: E402
import anim  # noqa: E402
from anim import F, Xf, blend  # noqa: E402

N = 18 * FPS
CUT = 290
FLICK, NOTO, HOME = 326, 344, 378
QUIET = 226
OUT = G.OUT

SHOTS = [(0, 100, (470, 300, 1.0), (505, 300, 1.08)),
         (100, 196, (415, 352, 1.9), (452, 352, 2.0)),
         (196, CUT + 24, (708, 330, 2.0), (716, 333, 2.0)),
         (CUT + 24, N, (520, 300, 1.0), (500, 296, 1.05))]

S0.LINES = [(24, 190, ['Одни ушли в горы, выше облаков.', 'Годами отбрасывали всё лишнее и оставили скорость.']),
            (322, 420, ['Лучший бой заканчивается раньше,', 'чем враг успевает поднять клинок.'])]


def wind_level(f):
    return 1.0 - 0.92 * ease(span(f, QUIET, QUIET + 36)) * (1 - ease(span(f, CUT + 30, CUT + 70)))


S0.wind_level = wind_level                               # the rope, the papers, the grass, the dust follow it


def sunrise(f):
    return ease(span(f, 0, CUT)) * 0.8 + 0.2 * ease(span(f, CUT + 24, CUT + 80))


# ------------------------------------------------------------------ the camera: shots
def shot(f):
    for i, (a, b, s, e) in enumerate(SHOTS):
        if a <= f < b:
            t = ease(span(f, a, b))
            return i, tuple(s[k] + (e[k] - s[k]) * t for k in range(3))
    return len(SHOTS) - 1, SHOTS[-1][3]


def crop(layer, f):
    _, (cx, cy, z) = shot(f)
    d = layer.depth
    zl = 1 + (z - 1) * d
    w, h = LW / zl, LH / zl
    x = LW / 2 + (cx - LW / 2) * d - w / 2
    y = LH / 2 + (cy - LH / 2) * d - h / 2
    if layer.extra:
        x += 60 + f * 0.9
        x = min(max(x, 0), LW + layer.extra - w)
    else:
        x = min(max(x, 0), LW - w)
    y = min(max(y, 0), LH - h)
    return x, y, w, h


def to_screen(layer, f, p):
    x0, y0, w, h = crop(layer, f)
    return ((p[0] - x0) * W / w, (p[1] - y0) * H / h), W / w


def compose(layer, f, im):
    x0, y0, w, h = crop(layer, f)
    out = np.asarray(im.resize((W, H), Image.BOX, box=(x0, y0, x0 + w, y0 + h)))
    return out[..., :3].astype(np.float32), out[..., 3] > 110


# ------------------------------------------------------------------ the light: two states of the far things, mixed
def sky_arr(level):
    yy, xx = grid(LH, LW)
    pre = lerp_stops(yy / LH, [(0, (8, 10, 28)), (0.3, (22, 30, 64)), (0.5, (60, 62, 104)), (0.58, (120, 96, 126)),
                                 (0.62, (176, 128, 128)), (1, (186, 140, 132))])
    day = lerp_stops(yy / LH, [(0, (12, 16, 40)), (0.3, (34, 50, 92)), (0.5, (96, 92, 134)), (0.58, (200, 150, 146)),
                                 (0.62, (246, 206, 160)), (1, (250, 214, 166))])
    rgb = pre * (1 - level) + day * level
    sy = 360 - 66 * level
    d = np.sqrt((xx - S0.SUN[0]) ** 2 + ((yy - sy) * 1.6) ** 2)
    rgb += (np.exp(-d / 120.0) * 0.9 + np.exp(-d / 420.0) * 0.3)[..., None] * A([255, 196, 120], np.float32) * (0.25 + 0.4 * level)
    streak = stretched(LH, LW, 24, 3, 3)
    band_ = np.exp(-((yy - 190) / 70.0) ** 2)
    cl = (streak * band_ > 0.36)
    under = cl & ~down(cl)
    rgb[cl] = rgb[cl] * 0.55 + A([110, 100, 150], np.float32) * 0.45
    rgb[under] = A([226, 160, 150], np.float32) * (0.55 + 0.45 * level) + A([90, 80, 120], np.float32) * (0.45 - 0.45 * level)
    return rgb


class Lit:
    """a layer kept in two lights; the frame mixes them"""
    def __init__(self, layer, dim):
        self.depth, self.extra = layer.depth, layer.extra
        a = np.asarray(layer.im).astype(np.float32)
        self.day = a[..., :3]
        self.alpha = a[..., 3]
        self.pre = dim(self.day)

    def image(self, level, edit=None):
        rgb = self.pre * (1 - level) + self.day * level
        alpha = self.alpha.copy()
        if edit is not None:
            rgb, alpha = edit(rgb, alpha)
        return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha]).astype(np.uint8), 'RGBA')


def dim(rgb):
    lum = rgb.mean(-1, keepdims=True)
    cold = A([70, 70, 120], np.float32)
    return rgb * 0.55 + cold * 0.25 + lum * 0.05


class SkyLayer:
    depth, extra = 0.0, 0

    def __init__(self):
        self.pre, self.day = sky_arr(0.0), sky_arr(1.0)

    def image(self, level, f):
        rgb = self.pre * (1 - level) + self.day * level
        yy, xx = grid(LH, LW)
        sy = 360 - 66 * level
        disc = (xx - S0.SUN[0]) ** 2 + (yy - sy) ** 2 < 30 ** 2
        rgb[disc] = A([255, 244, 214], np.float32)
        return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.full((LH, LW), 255.0)]).astype(np.uint8), 'RGBA')


# ------------------------------------------------------------------ the cut through the sea of clouds
def cloud_gap(f):
    g = 18 * ease(span(f, CUT + 24, CUT + 64))
    scroll = 60 + f * 0.9                                # the clouds drift; the crack stays where the blade sent it

    def edit(rgb, alpha):
        if g <= 0.2:
            return rgb, alpha
        hh, ww = alpha.shape
        yy, xx = grid(hh, ww)
        xs = xx - scroll
        line = HORIZON + 20 + (xs - 300) * 0.07        # one long slice through the whole sea, behind them all
        d = yy - line
        near = np.clip((xs - 300) / 600.0, 0.3, 1.0)    # opening wider towards the sun
        gw = g * near
        lift = np.where(d < 0, -gw * 0.5, gw * 0.5)
        src = np.clip((yy - lift).round().astype(int), 0, hh - 1)
        rgb = rgb[src, xx.astype(int)]
        alpha = alpha[src, xx.astype(int)].copy()
        live = (xs > 300) & (yy > HORIZON - 4)
        gap = live & (np.abs(d) < gw * 0.5)
        inner = 1 - np.abs(d) / np.maximum(gw * 0.5, 0.5)    # dawn shining up through the slit
        glow = A([255, 214, 160], np.float32) * (1 - inner[..., None]) + A([255, 246, 220], np.float32) * inner[..., None]
        rgb = np.where(gap[..., None], glow, rgb)
        alpha[gap] = 255
        lip = live & (np.abs(np.abs(d) - gw * 0.5) < 1.5) & (alpha > 0)
        rgb[lip] = A([255, 236, 196], np.float32)
        lip2 = live & (np.abs(np.abs(d) - gw * 0.5 - 2.5) < 1.2) & (alpha > 0) & (G.BAY[yy.astype(int) % 8, xx.astype(int) % 8] < 0.5)
        rgb[lip2] = A([244, 196, 150], np.float32)
        return rgb, alpha

    return edit


# ------------------------------------------------------------------ poses: the legs never move in the cut
def pose_draw(over=0.0):
    J = dict(F.pose_stance())
    J.update(head=(16, 26), neck=(12, 31), chest=(10, 40))
    J['near_arm'] = [(12, 35), (27, 38), (41, 37 - 2 * over)]
    J['near_arm_kw'] = dict(hand_dir=(1, -0.2), drop=(-3, 6))
    J['far_arm'] = [(8, 35), (3, 47), (9, 56)]
    J['sword'] = dict(K=A([41.0, 37.0 - 2 * over]), ang=-0.22 - 0.12 * over, sori=0.08, tsuka=12, blade=46)
    return J


def pose_flick():
    J = pose_draw()
    J['near_arm'] = [(12, 35), (26, 42), (38, 48)]
    J['sword'] = dict(K=A([38.0, 48.0]), ang=0.75, sori=0.08, tsuka=12, blade=46)
    return J


MOUTH = A([9.0, 56.0])


def pose_noto(t):
    """the blade slides home along the saya; the hand ends where it started"""
    J = blend(pose_flick(), F.pose_stance(), ease(t))
    J = dict(J)
    K = A([36.0, 47.0]) + (A([23.6, 52.6]) - A([36.0, 47.0])) * ease(t)
    J['near_arm'] = [(12 - 3 * t, 35), (25 - 5 * t, 42), (float(K[0]), float(K[1]))]
    vis = max(0.0, float(np.linalg.norm(K - MOUTH)) - 2)
    if t >= 1:
        return F.pose_stance()
    ang = float(np.arctan2(MOUTH[1] - K[1], MOUTH[0] - K[0]))
    J['sword'] = dict(K=K, ang=ang, sori=0.04, tsuka=12, blade=vis)
    return J


def shifted(J, d, knee=0.5, cloth=True):
    """move the upper body by d with the feet planted; the knees take half of it"""
    d = A(d, float)
    if not d.any():
        return J
    J = dict(J)
    P = lambda p, k=1.0: tuple(A(p, float) + d * k)
    for k in ('head', 'neck', 'chest', 'waist', 'pelvis', 'glint'):
        if k in J:
            J[k] = P(J[k])
    for k in ('near_arm', 'far_arm'):
        if J.get(k) is not None:
            J[k] = [P(p) for p in J[k]]
    for k in ('near_leg', 'far_leg'):
        pts = list(J[k])
        pts[0], pts[1] = P(pts[0]), P(pts[1], knee)
        J[k] = pts
    if 'saya' in J:
        J['saya'] = [P(p) for p in J['saya']]
    if 'sword' in J and 'K' in J['sword']:
        J['sword'] = dict(J['sword'], K=A(J['sword']['K'], float) + d)
    if cloth:
        for k in ('hair', 'cloak'):
            if k in J:
                J[k] = [P(p) for p in J[k]]
        for k in ('ribbons', 'cloak_folds'):
            if k in J:
                J[k] = [[P(p) for p in r] for r in J[k]]
        if 'cloak_s' in J:
            J['cloak_s'] = [([P(p) for p in pts], ws) for pts, ws in J['cloak_s']]
    return J


def spring(t, amp, period=7.0, decay=4.0):
    """an overshoot that rings out"""
    return amp * np.exp(-t / decay) * np.cos(t * 2 * np.pi / period) if t >= 0 else 0.0


def master_body(f):
    """the key drawing for frame f, before the cloth and the wind"""
    if f < CUT - 34:
        return F.pose_stance()
    if f < CUT:                                          # anticipation: sinks, leans back, goes still
        k = ease(span(f, CUT - 34, CUT - 12))
        J = shifted(F.pose_stance(), (-2.5 * k, 3.0 * k))
        return shifted(J, (0, 0), cloth=False)
    if f < FLICK - 4:                                    # the draw: thrown past the mark, springs back
        t = f - CUT
        J = pose_draw(over=max(0.0, 1 - t / 3))
        return shifted(J, (1.0 + spring(t, 5.0, 9, 4), -0.5 + spring(t, -1.5, 9, 4)))
    if f < FLICK:                                        # wind up for the flick
        k = ease(span(f, FLICK - 4, FLICK))
        J = pose_draw(over=1.0 + 0.8 * k)
        return shifted(J, (1.0 - 1.5 * k, -0.5))
    if f < NOTO:                                         # the flick snaps and settles
        t = f - FLICK
        J = pose_flick()
        J['sword'] = dict(J['sword'], ang=0.75 + spring(t, 0.35, 8, 3))
        return shifted(J, (-0.5 + spring(t, 2.0, 8, 3), 0.5))
    t = span(f, NOTO, HOME)
    J = pose_noto(t)
    if f >= HOME:                                        # home: one small exhale
        k = ease(span(f, HOME + 2, HOME + 16))
        J = shifted(J, (0, 1.2 * k))
        J['head'] = tuple(A(J['head'], float) + A([0.6, 0.8]) * k)
    return J


CLOTH = ('hair', 'ribbons', 'cloak', 'cloak_s', 'cloak_folds')


def with_lag(body, f, lag=4):
    """hair and cloth come from a few frames back, carried along with the body: they follow, they do not lead"""
    J = dict(body(f))
    old = body(f - lag)
    d = A(J['chest'], float) - A(old['chest'], float)
    o = shifted({k: v for k, v in old.items()}, d) if d.any() else old
    for k in CLOTH:
        if k in o and k in J:
            J[k] = o[k]
    return J


def twos(f):
    return f - f % 2


def gust(f, x):
    """the wave of air the cut throws out, reaching each figure in turn"""
    t = f - (CUT + abs(MASTER[0] - x) / 45.0)
    return 0.0 if t < 0 else 7.0 * np.exp(-t / 6.0)


def master_pose(f):
    near_cut = CUT - 2 <= f <= CUT + 8 or FLICK - 1 <= f <= FLICK + 4
    g = f if near_cut else twos(f)                       # held on twos, on ones only through the strikes
    J = with_lag(master_body, g)
    still = 1 - 0.85 * ease(span(g, CUT - 16, CUT - 8)) * (1 - ease(span(g, CUT + 2, CUT + 20)))
    return anim.alive_pose(J, g / 3.0 * still + 40, (1.0 + 2.6 * wind_level(g)) * still + gust(g, MASTER[0]) * 0.4)


SMEAR = {'draw': (CUT, CUT + 2), 'flick': (FLICK, FLICK + 2)}


def smear(img, X, f):
    """the strike drawn as one swept shape across the frames it skipped"""
    for kind, (a, b) in SMEAR.items():
        if not a <= f < b:
            continue
        age = f - a
        if kind == 'draw':
            K0, K1, a0, a1 = A([20.0, 54.0]), A([41.0, 35.0]), 0.55, -0.34
        else:
            K0, K1, a0, a1 = A([41.0, 33.0]), A([38.0, 48.0]), -0.6, 0.95
        lift = A([1.0, -0.5])
        pts_in, pts_out = [], []
        for i in range(13):
            t = i / 12
            K = K0 + (K1 - K0) * t + lift
            u = A([np.cos(a0 + (a1 - a0) * t), np.sin(a0 + (a1 - a0) * t)])
            pts_in.append(X.pt(K + u * (14 + 20 * t)))
            pts_out.append(X.pt(K + u * 52))
        poly = [tuple(p) for p in pts_out] + [tuple(p) for p in pts_in[::-1]]
        m = Image.new('L', (W, H), 0)
        from PIL import ImageDraw
        ImageDraw.Draw(m).polygon(poly, fill=255)
        m = np.asarray(m) > 0
        # strong at the leading edge, breaking into dither towards where the blade came from
        q = np.array(pts_out)
        lead = q[-1]
        dist = np.hypot(G.XX - lead[0], G.YY - lead[1])
        reach = np.hypot(*(q[0] - lead)) + 1
        keep = (1 - dist / reach) * (1.9 - 0.9 * age) > G.BS
        if kind == 'flick':                            # small and quick: only the tip's arc, solid
            if age == 0:
                for p, q2 in zip(pts_out[:-1], pts_out[1:]):
                    for t in np.linspace(0, 1, 12):
                        x_, y_ = (p + (q2 - p) * t).astype(int)
                        if 0 <= x_ < W and 0 <= y_ < H:
                            img[y_, x_] = LIGHT
            continue
        img[m & keep] = LIGHT
        edge = m & ~up(m)
        img[edge & (G.BS < 0.8 - 0.3 * age)] = (255, 255, 255)


# ------------------------------------------------------------------ people on the rock
def stand(img, J, s, foot, k, shadow=True):
    """draw the figure so that its lowest pixel touches the ground, and lay its shadow back along the rock"""
    fx, fy = foot
    X = Xf(s * k, fx, fy - 100 * s * k)
    m = rig_mask(F.warrior(J, X))
    rows = np.nonzero(m.any(1))[0]
    if len(rows):
        dy = int(round(fy)) - rows.max()
        if dy:
            m = np.roll(m, dy, 0)
            X = Xf(s * k, fx, fy - 100 * s * k + dy)
    if shadow:
        cols = np.nonzero(m[int(fy) - 1])[0] if 0 < fy < H else []
        x1 = int(cols.max()) if len(cols) else int(fx)
        length = int(70 * s * k)
        for i in range(length):
            x = x1 - i
            y = int(round(fy)) + 1
            if 0 <= x < W and 0 <= y < H and G.BAY[y % 8, x % 8] < 1 - i / length:
                img[y, x] = INK2
                if y + 1 < H and i < length * 0.5:
                    img[y + 1, x] = INK2
    backlit(img, m)
    return X


def people(img, layers, f):
    plat = layers['plateau']
    for x, s, ph in STUDENTS:
        foot, k = to_screen(plat, f, (x, TOP_Y + 1))
        g = twos(f + int(ph * 3))                         # each on its own twos, so they never tick together
        breath = shifted(F.pose_stance(), (0, 0.6 + 0.6 * np.sin(g * 0.05 + ph)), cloth=False)
        J = anim.alive_pose(breath, g / 3.0 + ph, 1.0 + 2.6 * wind_level(g) + gust(g, x))
        stand(img, J, s, foot, k)
    foot, k = to_screen(plat, f, (MASTER[0], TOP_Y + 1))
    J = master_pose(f)
    X = stand(img, J, MASTER[1], foot, k)
    smear(img, X, f)
    sw = J['sword']
    if not sw.get('sheath') and sw.get('blade', 44) >= 1:
        u = A([np.cos(sw['ang']), np.sin(sw['ang'])])
        Kp = A(sw['K'], float)
        for i in range(int(sw['blade'])):
            q = X.pt(Kp + u * (6 + i))
            if 0 <= int(q[0]) < W and 0 <= int(q[1]) < H:
                img[int(q[1]), int(q[0])] = LIGHT
    if HOME <= f < HOME + 5:                             # the click as it goes home
        q = X.pt(MOUTH)
        for d in range(1, 2 + (f - HOME)):
            for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d)):
                x_, y_ = int(q[0] + dx), int(q[1] + dy)
                if 0 <= x_ < W and 0 <= y_ < H:
                    img[y_, x_] = LIGHT
    return X


_CUT = {}


def cut_line(layers):
    if 'c' not in _CUT:
        J = pose_draw()
        foot, k = to_screen(layers['plateau'], CUT, (MASTER[0], TOP_Y + 1))
        X = Xf(MASTER[1] * k, foot[0], foot[1] - 100 * MASTER[1] * k)
        sw = J['sword']
        u = A([np.cos(sw['ang']), np.sin(sw['ang'])])
        a = X.pt(A(sw['K'], float) + u * 6)
        b = X.pt(A(sw['K'], float) + u * (6 + sw['blade']))
        dvec = (b - a) / np.linalg.norm(b - a)
        _CUT['c'] = (a + (b - a) * 0.6, dvec)
    return _CUT['c']


def leaf_at(layers, f):
    p, dvec = cut_line(layers)
    if f < CUT - 70:
        return []
    if f <= CUT:
        t = span(f, CUT - 70, CUT)
        start = A([W + 8, p[1] - 50])
        q = start + (p - start) * t + A([0, np.sin(t * 9) * 9 * (1 - t)])
        return [(q, (f // 4) % 2)]
    a = f - CUT
    if a > 30:
        return []
    return [(p + A([-1.8 * a, 0.6 * a + 0.04 * a * a + np.sin(a * 0.4) * 3]), (a // 3) % 2),
            (p + A([-0.7 * a, -0.5 * a + 0.06 * a * a + np.sin(a * 0.3 + 1) * 4]), (a // 5) % 2 + 2)]


# ------------------------------------------------------------------ birds far off, early on
BIRDS = [(-20 - i * 14, 150 + (i % 3) * 7, 0.55 + 0.05 * (i % 2), i * 1.3) for i in range(6)]


def birds(img, layers, f):
    if f >= 196:
        return
    for x0, y0, v, ph in BIRDS:
        p, k = to_screen(layers['sky'], f, (x0 + f * v * 3.2, y0 + np.sin(f * 0.05 + ph) * 3))
        x, y = int(p[0]), int(p[1])
        up_ = (f // 3 + int(ph)) % 2
        for dx, dy in ((-1, -up_), (0, 0), (1, -up_)):
            if 0 <= x + dx < W and 0 <= y + dy < H:
                img[y + dy, x + dx] = (40, 36, 60)


# ------------------------------------------------------------------ one frame
def build():
    base = S0.build()
    return dict(sky=SkyLayer(), peaks=Lit(base['peaks'], dim), clouds=Lit(base['clouds'], dim),
                shrine=Lit(base['shrine'], dim), plateau=base['plateau'], fg=base['fg'])


def frame(L, f):
    level = sunrise(f)
    rgb = np.zeros((H, W, 3), np.float32)
    for name in ('sky', 'peaks', 'clouds', 'shrine', 'plateau', 'fg'):
        layer = L[name]
        if name == 'sky':
            im = layer.image(level, f)
        elif name == 'clouds':
            im = layer.image(level, cloud_gap(f))
        elif name in ('peaks', 'shrine'):
            im = layer.image(level)
        elif name == 'plateau':
            im = plateau_live(layer, f)
        else:
            im = layer.im
        c, a = compose(layer, f, im)
        if name == 'fg':
            sway = int(round(np.sin(f * 0.13) * 1.5 * wind_level(f)))
            c, a = np.roll(c, sway, 0), np.roll(a, sway, 0)
        rgb[a] = c[a]
    img = quantize(rgb, G.BS)
    birds(img, L, f)
    S0.motes(img, f)
    people(img, L, f)
    for q, kind in leaf_at(L, f):
        draw_leaf(img, q, kind)
    p, dvec = cut_line(L)
    nrm = A([-dvec[1], dvec[0]])
    side = (G.XX - p[0]) * nrm[0] + (G.YY - p[1]) * nrm[1]
    if CUT + 1 <= f < CUT + 3:
        lum = img.astype(int).sum(axis=2)
        img = np.where((lum < 330)[..., None], A(INK, np.uint8), A(LIGHT, np.uint8)).astype(np.uint8)
        img[np.abs(side) < 1.2] = (255, 255, 255)
    elif CUT + 3 <= f < CUT + 24:
        o = 4 * ease(span(f, CUT + 3, CUT + 7)) * (1 - ease(span(f, CUT + 14, CUT + 24)))
        if o > 0.4:
            shift = dvec * o
            moved = np.roll(img, (int(round(shift[1])), int(round(shift[0]))), (0, 1))
            img = np.where((side < 0)[..., None], moved, img)
        fade = 1 - span(f, CUT + 8, CUT + 24)
        img[(np.abs(side) < 0.9) & (G.BS < fade)] = LIGHT
    dark = (G.VIGNETTE - 0.48) * 1.4 > G.BS
    img[dark] = (img[dark] * 0.6).astype(np.uint8)
    fade = span(f, 0, 20) * (1 - span(f, N - 16, N))
    if fade < 1:
        img[G.BS >= fade] = (4, 4, 8)
    img[:BAR] = (4, 4, 8)
    img[H - BAR:] = (4, 4, 8)
    subtitles(img, f)
    return img


# ------------------------------------------------------------------ the sound
SR = 44100


def track(seconds):
    rng = np.random.default_rng(8)
    n = int(SR * seconds)
    t = np.arange(n) / SR
    fr = t * FPS
    wl = np.array([wind_level(x) for x in range(N + 1)])
    env = np.interp(fr, np.arange(len(wl)), wl)
    env = np.where((fr > CUT - 12) & (fr < CUT + 12), 0.0, env)
    out = band(rng, n, 250, 2600) * (0.35 + 0.15 * np.sin(2 * np.pi * 0.17 * t)) * env
    out += np.sin(2 * np.pi * np.cumsum(980 + 220 * np.sin(2 * np.pi * 0.23 * t)) / SR) * 0.035 * env
    for at in range(30, N, 38):
        at += int(rng.integers(-6, 6))
        if QUIET - 6 < at < CUT + 40:
            continue
        i = int(SR * at / FPS)
        k = np.arange(int(SR * 0.18))
        knock = sum(np.sin(2 * np.pi * fq * k / SR) for fq in (640, 910, 1370)) / 3 * np.exp(-k / SR / 0.03)
        out[i:i + len(k)] += knock[:n - i] * 0.25
    i = int(SR * CUT / FPS)
    k = np.arange(int(SR * 2.4))
    swish = band(rng, len(k), 3000, 12000) * np.exp(-k / SR / 0.025)
    ring = sum(np.sin(2 * np.pi * fq * k / SR) for fq in (2440, 3720, 5610)) / 3 * np.exp(-k / SR / 0.8)
    out[i:i + len(k)] += (swish * 0.8 + ring * 0.3)[:n - i]
    i = int(SR * (CUT + 26) / FPS)                       # the clouds parting: a low, soft swell
    k = np.arange(int(SR * 3.0))
    swell = sum(np.sin(2 * np.pi * fq * k / SR) for fq in (110, 165, 220, 330)) / 4 * np.sin(np.pi * k / len(k)) ** 2
    out[i:i + len(k)] += (swell * 0.18 + band(rng, len(k), 200, 1200) * np.sin(np.pi * k / len(k)) ** 2 * 0.1)[:n - i]
    i = int(SR * FLICK / FPS)
    k = np.arange(int(SR * 0.25))
    out[i:i + len(k)] += (band(rng, len(k), 1500, 6000) * np.sin(np.pi * k / len(k)) ** 2 * 0.35)[:n - i]
    i = int(SR * HOME / FPS)
    k = np.arange(int(SR * 0.3))
    click = band(rng, len(k), 1500, 7000) * np.exp(-k / SR / 0.006) + sum(np.sin(2 * np.pi * fq * k / SR) for fq in (1760, 2630)) / 2 * np.exp(-k / SR / 0.05)
    out[i:i + len(k)] += (click * 0.6)[:n - i]
    out *= np.clip(t / 1.0, 0, 1) * np.clip((seconds - t) / 1.0, 0, 1)
    return out


def main():
    L = build()
    if len(sys.argv) > 1:
        picks = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [40, 150, 250, 291, 296, 330, 360, 400]
        sheet = Image.new('RGB', (W * 2 * 2 + 6, H * 2 * ((len(picks) + 1) // 2) + 6 * len(picks)), (255, 0, 255))
        for i, f in enumerate(picks):
            sheet.paste(Image.fromarray(frame(L, f)).resize((W * 2, H * 2), Image.NEAREST), (i % 2 * (W * 2 + 6), i // 2 * (H * 2 + 6)))
        sheet.save(sys.argv[1])
        return
    os.makedirs(OUT, exist_ok=True)
    wav, mp4, gif = (os.path.join(OUT, 'sword_v2' + e) for e in ('.wav', '.mp4', '.gif'))
    x = track(N / FPS)
    x = np.int16(x / np.abs(x).max() * 0.88 * 32767)
    with wave.open(wav, 'wb') as fh:
        fh.setnchannels(1)
        fh.setsampwidth(2)
        fh.setframerate(SR)
        fh.writeframes(x.tobytes())
    raw = b''.join(frame(L, f).tobytes() for f in range(N))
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
