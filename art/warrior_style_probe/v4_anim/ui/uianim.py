"""Warrior UI animation: school hover loops, the 'Path choice · 3 + 1' window showcase, the rank carving.

Built on the approved parchment art in v3/src. Every frame is re-rasterised on the art grid and upscaled
nearest-neighbour; 24 fps; card loops are 58 frames and use only functions periodic in that span.

    python uianim.py   -> schools_hover_loops.*, ui_window_showcase.*, rank_carving_showcase.*,
                          ui_anim_keyframes_sheet.png
"""
import os
import sys
import copy
import shutil
import subprocess
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'v3', 'src'))

from lib import (Canvas, Xf, render_figure, dither, shift, dilate, erode, sweep, ellipse, poly, font, catmull,  # noqa
                 value_noise, quantize)
import figures as F  # noqa: E402
import scene as S  # noqa: E402
import emblems as E  # noqa: E402
import schools as SC  # noqa: E402
import ui as UI  # noqa: E402
from palettes import PARCH as P  # noqa: E402

A = np.array
FPS = 24
NL = 58                 # hover loop: 58 frames at 24 fps = 2.42 s
ID = Xf(1.0, 0, 0)
SHEET_BG = (14, 10, 7)
TEXT = (190, 160, 115)


def rgb(c):
    return tuple(int(v) for v in c)


def unit(v):
    v = A(v, float)
    return v / (np.linalg.norm(v) + 1e-9)


def mix(a, b, t):
    return (A(a, float) * (1 - t) + A(b, float) * t).astype(np.uint8)


def windy(J, k, amp=1.5, hair_amp=1.2, hem=0.9):
    J = copy.deepcopy(J)
    ph = k * np.pi / 2
    if 'cloak_s' in J:
        out = []
        for pts, ws in J['cloak_s']:
            n = len(pts)
            out.append(([(x, y + amp * (i / (n - 1)) ** 1.3 * np.sin(ph + i * 1.2)) for i, (x, y) in enumerate(pts)], ws))
        J['cloak_s'] = out
    if 'hair' in J:
        n = len(J['hair'])
        J['hair'] = [(x, y + hair_amp * (i / (n - 1)) * np.sin(ph + 0.8 + i)) for i, (x, y) in enumerate(J['hair'])]
    J['flare_far'] = 15.5 + hem * np.sin(ph)
    J['flare_near'] = 15.5 + hem * np.sin(ph + 1.7)
    return J


def star(cv, c, r):
    x, y = int(round(c[0])), int(round(c[1]))
    for k in range(-r, r + 1):
        col = P['gold_hi'] if abs(k) <= max(1, r // 2) else P['gold']
        for (px, py) in ((x + k, y), (x, y + k)):
            if 0 <= px < cv.W and 0 <= py < cv.H:
                cv.img[py, px] = col
    if r >= 3:
        for (px, py) in ((x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1), (x + 1, y + 1)):
            if 0 <= px < cv.W and 0 <= py < cv.H:
                cv.img[py, px] = P['gold']
    if 0 <= x < cv.W and 0 <= y < cv.H:
        cv.img[y, x] = (255, 244, 214)


def put_px(cv, x, y, col):
    x, y = int(round(x)), int(round(y))
    if 0 <= x < cv.W and 0 <= y < cv.H:
        cv.img[y, x] = col


def path_mask(cv, pts, s0, s1, w):
    """mask of the stretch [s0, s1] (pixels of arc length) of a polyline"""
    pts = [A(p, float) for p in pts]
    seg = np.cumsum([0] + [np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])])

    def at(s):
        s = np.clip(s, 0, seg[-1])
        i = min(np.searchsorted(seg, s, side='right') - 1, len(pts) - 2)
        t = (s - seg[i]) / max(1e-9, seg[i + 1] - seg[i])
        return pts[i] + (pts[i + 1] - pts[i]) * t

    q = [at(s) for s in np.linspace(s0, s1, 6)]
    return cv.mask(sweep(q, [0.4, w, w, w, w, 0.4], 3, (False, False)), 0.35), at(s1), seg[-1]


# =================================================================== 1. school icons, animated
def icon_sword_a(i):
    t = i / NL
    cv = SC.base(P, 101, disc=(104, 30, 18))
    J = windy(F.pose_slash(), int(8 * t) % 4, amp=1.6, hair_amp=1.2)
    ang = np.radians(-22)
    J['sword'] = dict(J['sword'], ang=ang)
    WX = Xf(0.5, 14, 65)
    K = J['sword']['K']
    u = A([np.cos(ang), np.sin(ang)])
    tip = WX.pt(K + u * 58)
    a, b = WX.pt(K) - u * 18, tip + u * 80
    s, ox, oy = 0.52, 66, 63
    up = S.half_plane(cv, a, b, True)
    S.ground_shadow(cv, P, 96, 115, 28)
    render_figure(cv, F.beast(Xf(s, ox, oy)), P, light=(-1, -1), clip=~up)
    off = u * 7.0 + A([u[1], -u[0]]) * 3.0
    up2 = S.half_plane(cv, a + off, b + off, True)
    render_figure(cv, F.beast(Xf(s, ox + off[0], oy + off[1])), P, light=(-1, -1), clip=up2)
    S.ground_shadow(cv, P, 18, 115, 14)
    render_figure(cv, F.warrior(J, WX), P, light=(1, -1), rim2=False)
    S.slash(cv, P, [tip - u * 4, tip + u * 25, tip + u * 50, b], 2.6)
    S.sparks(cv, P, tip + u * 28, 12, 5, r=(3, 12))
    # a hot cinnabar pulse runs from the guard down the blade and out along the cut
    tsuba = WX.pt(K + u * 12)
    route = [tsuba, tip, tip + u * 25, tip + u * 50, b]
    p0, p1 = 0.08, 0.50
    if p0 <= t < p1:
        q = (t - p0) / (p1 - p0)
        m, head, L = path_mask(cv, route, 0, 0, 1)
        s1 = q * (L + 10)
        m, head, _ = path_mask(cv, route, max(0, s1 - 9), s1, 2.4)
        core, _, _ = path_mask(cv, route, max(0, s1 - 4), s1, 1.0)
        cv.put(m, P['cin_hi'])
        cv.put(core, P['gold_hi'])
        rng = np.random.default_rng(i // 2)
        for _ in range(3):
            put_px(cv, head[0] + rng.integers(-3, 4), head[1] + rng.integers(-4, 2), P['gold_hi'] if _ else P['cin_hi'])
    S.frame_border(cv, P)
    return cv


def wave_a(cv, pts, widths, outer, claws, nclaw, stripes, phase):
    """E.wave with travelling stripe dashes and claws that roll forward; periodic in phase (0..1)"""
    X = ID
    n = 16
    C = catmull([A(p, float) for p in pts], n)
    m = len(pts)
    uu = np.linspace(0, m - 1, len(C))
    w = np.interp(uu, np.arange(m), widths)
    d = np.gradient(C, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    nr = np.stack([-d[:, 1], d[:, 0]], 1) * outer
    body = cv.mask(X(sweep(pts, widths, n, (True, False))))
    base, stripe, edge, foam, deep = P['ink'], P['bg'][4], P['rim'], P['gold_hi'], P['bg'][1]
    cv.put(body, base)
    inner = cv.mask(X([np.concatenate([C - nr * w[:, None] * 0.5, (C - nr * w[:, None] * 0.15)[::-1]])]))
    cv.put(dither(inner & body, 0.5), deep)
    period = 26
    for k in range(stripes):
        f = -0.32 + 0.64 * k / max(1, stripes - 1)
        line = C + nr * w[:, None] * f
        a0 = int(len(C) * (0.05 + 0.05 * k))
        a1 = int(len(C) * (0.92 - 0.04 * abs(k - stripes // 2)))
        dash = 15 + (k % 3) * 2
        sh = int(round(phase * period)) + k * 7
        for j in range(a0 - period, a1, period):
            s0 = max(a0, j + sh % period)
            s1 = min(a1, j + sh % period + dash)
            if s1 - s0 > 2:
                cv.put(cv.line_mask(list(line[s0:s1]), 0.9, 0.38, 1) & body, stripe)
    rim = body & ~shift(body, 0, -1)
    cv.put(rim, edge)
    for ci in range(nclaw):
        tt = (ci + phase) / nclaw
        t = claws[0] + (claws[1] - claws[0]) * tt
        k = int(t * (len(C) - 1))
        Ep = C[k] + nr[k] * w[k] * 0.42
        dd, nn = d[k], nr[k]
        s = (0.7 + 0.6 * (1 - abs(t - 0.75))) * (0.35 + 0.65 * np.sin(np.pi * tt))
        cl = [Ep - dd * 1.0, Ep + nn * 2.6 * s + dd * 1.6 * s, Ep + nn * 3.0 * s + dd * 4.4 * s,
              Ep + nn * 1.6 * s + dd * 5.6 * s]
        mm = cv.mask(X(sweep(cl, [2.6 * s, 2.0 * s, 1.2 * s, 0], 6, (False, False))), 0.42)
        cv.put(mm, foam if ci % 2 == 0 else edge)
        if ci % 2 == 0:
            put_px(cv, *(Ep + nn * 6.5 * s + dd * 6 * s), foam)
    return body


def icon_water_a(i):
    t = i / NL
    cv = SC.base(P, 202, ground_y=0)
    yy, xx = np.mgrid[0:128, 0:128]
    S.draw_disc(cv, P, 66, 66, 17)
    wave_a(cv, [(-6, 140), (-2, 112), (6, 86), (18, 62), (36, 42), (60, 28), (86, 24), (106, 32), (118, 48),
                (116, 64), (106, 72), (96, 68), (95, 58), (101, 54)],
           [44, 40, 35, 30, 25, 21, 18, 16, 14, 11, 8, 5, 2, 0], -1, (0.4, 0.93), 16, 5, t)
    wave_a(cv, [(136, 126), (124, 110), (110, 102), (97, 104), (90, 112), (94, 120), (101, 118)],
           [22, 20, 15, 11, 6, 3, 0], 1, (0.25, 0.75), 7, 3, (t * 2) % 1)
    spears = (((100, 20), np.radians(-112), 46), ((122, 82), np.radians(-150), 40), ((24, 40), np.radians(-58), 40))
    for k, (tip, ang, L) in enumerate(spears):
        render_figure(cv, E.spear_parts(ID, tip, ang, L), P, light=(-1, -1), rim2=False)
        # the point flashes where the water turns it aside
        lt = (t - (0.12 + k * 0.3)) % 1
        if lt < 0.1:
            star(cv, A(tip, float) - A([np.cos(ang), np.sin(ang)]) * 2, 2 if lt < 0.05 else 1)
    sea = yy >= 117
    cv.put(sea, P['body'])
    cv.put(sea & ~shift(sea, 0, -1), P['gold'])
    S.ground_shadow(cv, P, 64, 118, 18)
    # the swordsman stays still: only the hem and cloak tail breathe
    J = windy(F.pose_calm(), int(4 * t) % 4, amp=0.7, hair_amp=0.4, hem=0.6)
    render_figure(cv, F.warrior(J, Xf(0.68, 62, 50)), P, light=(1, -1), rim2=False)
    S.frame_border(cv, P)
    return cv


def icon_north_a(i):
    t = i / NL
    cv = SC.base(P, 303, disc=(92, 34, 21))
    J = F.pose_calm()
    XD = Xf(0.54, 22, 60)
    cut = S.half_plane(cv, (0, 74), (44, 94), True)
    # the husk shimmers: its dither pattern walks, and flecks peel off it
    parts = F.warrior(J, XD, sword=False)
    m = np.zeros((128, 128), bool)
    for p in parts:
        if not p.role.startswith('line'):
            m |= cv.mask(p.polys, p.thr)
    out = np.zeros_like(m)
    inner = np.zeros_like(m)
    for clip, (dx, dy) in ((cut, (-5, -6)), (~cut, (1, 2))):
        piece = shift(m & clip, -dx, -dy)
        out |= piece & ~erode(piece)
        inner |= erode(piece)
    ph = (i // 6) % 4   # slow shimmer, no strobing
    cv.put(dither(inner, 0.25, ph, ph // 2), P['bg'][1])
    cv.put(dither(out, 0.75 if ph % 2 == 0 else 0.6, ph, 0), P['rim'])
    rng = np.random.default_rng(3)
    for k in range(10):
        c = A([rng.uniform(4, 44), rng.uniform(62, 100)])
        r = rng.uniform(1.4, 3.0)
        a0 = rng.uniform(0, 6.28)
        drift = A([rng.uniform(-1.5, -0.5), rng.uniform(-1.2, -0.3)])
        lt = (t + k / 10) % 1
        c = c + drift * lt * 12
        r = r * (1 - 0.6 * lt)
        tri = [c + A([np.cos(a0 + q * 2.2 + lt), np.sin(a0 + q * 2.2 + lt)]) * r * (1 if q else 1.7) for q in range(3)]
        mm = cv.mask([A(tri)])
        cv.put(mm, P['rim2'])
        cv.put(mm & ~shift(mm, -1, -1), P['rim'] if lt < 0.6 else P['rim2'])
    ys, xs = np.where(out)
    rng2 = np.random.default_rng(17)
    for k in rng2.choice(len(ys), 14, replace=False):
        lt = (t + rng2.random()) % 1
        put_px(cv, xs[k] - lt * 9, ys[k] - lt * 6, P['gold_lo'] if lt > 0.5 else P['rim'])
    S.ground_shadow(cv, P, 74, 115, 28)
    render_figure(cv, F.beast(Xf(0.52, 40, 62), 'grab'), P, light=(-1, -1))
    # the true swordsman drives the blade in: a 2px thrust, then a cinnabar burst at the wound
    hit = 0.22 <= t < 0.30
    WX = Xf(0.56, 92, 14 + (2 if hit else 0), flip=True)
    render_figure(cv, F.warrior(F.pose_plunge(), WX), P, light=(-1, -1), rim2=False)
    tip = Xf(0.56, 92, 14, flip=True).pt((8.5, 33 + 65))
    S.sparks(cv, P, tip, 5, 7, r=(1, 4), cols=[P['gold'], P['cin']])
    lt = t - 0.22
    if 0 <= lt < 0.2:
        k = int(lt / 0.2 * 5)
        S.sparks(cv, P, tip, 10, 70 + k, r=(1 + k, 4 + 2 * k), cols=[P['cin_hi'], P['gold_hi'], P['cin']])
        if k < 2:
            star(cv, tip, 3 - k)
    S.frame_border(cv, P)
    return cv


SPEARS_D = (((44, 66), 24, 48), ((46, 82), 10, 50), ((47, 97), -6, 46),
            ((84, 64), 156, 48), ((82, 80), 170, 50), ((81, 95), 186, 46))


def seal_pulse(cv, cx, cy, r, lvl, cracked=True):
    """the dragon roundel with a muted pulse: only rim light and an outer halo change, never the drawing"""
    P2 = dict(P)
    if lvl == 0:
        P2['cin_hi'] = P['cin']
    if lvl >= 2:
        yy, xx = np.mgrid[0:cv.H, 0:cv.W]
        d = np.sqrt((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2)
        cv.put(dither((d >= r) & (d < r + 2.5), 0.5 if lvl == 2 else 0.75), P['cin_lo'])
    E.seal(cv, P2, cx, cy, r, cracked=cracked)


def icon_dragon_a(i, seal_lvl=None):
    t = i / NL
    cv = SC.base(P, 404, ground_y=0)
    yy, xx = np.mgrid[0:128, 0:128]
    d = np.sqrt(((xx - 64) / 34.0) ** 2 + ((yy - 96) / 46.0) ** 2)
    glow = [P['cin_dk'], P['cin_lo'], P['cin'], P['gold_hi']]
    g = quantize(np.clip(1.15 - d, 0, 1) ** 1.2, [cv.img[0, 0]] + glow, band=0.6)
    mm = d < 1.15
    cv.img[mm] = g[mm]
    # embers and heat rising through the gate's mouth
    rng = np.random.default_rng(44)
    for k in range(16):
        x0 = rng.uniform(46, 82)
        ph = rng.random()
        sp = 1 + (k % 2)
        lt = (t * sp + ph) % 1
        y = 112 - lt * 56
        x = x0 + np.sin(lt * 6.28 * 1.5 + k) * 1.6
        col = P['cin_lo'] if lt > 0.6 else (P['cin'] if k % 3 else P['cin_hi'])
        put_px(cv, x, y, col)
        if k % 4 == 0 and lt < 0.5:
            put_px(cv, x, y + 1, P['cin_lo'])
    gate = render_figure(cv, SC.gate_parts(), P, light=(-1, -1), rim2=False)
    # cracks smoulder, each on its own beat
    levels = [P['cin_lo'], P['cin'], P['cin_hi'], P['cin']]
    for k, (pts, seed) in enumerate((([(44, 20), (42, 27), (46, 32), (43, 37)], 1),
                                    ([(27, 38), (24, 52), (29, 66), (25, 80)], 2),
                                    ([(101, 56), (105, 70), (100, 84), (103, 96)], 3))):
        P2 = dict(P)
        P2['cin_hi'] = levels[int(4 * ((t * 2 + k * 0.37) % 1))]
        E.crack(cv, P2, pts, clip=gate, seed=seed)
    # the stopped spears tremble against the barrier
    hits = []
    for k, (tip, ang, L) in enumerate(SPEARS_D):
        a = np.radians(ang)
        u = A([np.cos(a), np.sin(a)])
        o = int(round(np.sin(2 * np.pi * (t * 4 + k * 0.29))))
        tp = A(tip, float) - u * (1 + o)
        render_figure(cv, E.spear_parts(ID, tp, a, L), P, light=(-1, -1), rim2=False)
        hits.append(A(tip, float))
    for k, h in enumerate(hits):
        S.sparks(cv, P, h, 5, 20 + k, r=(1, 4), cols=[P['gold_hi'], P['cin_hi'], P['gold_hi']])
    S.ground_shadow(cv, P, 64, 114, 10, 1.5)
    render_figure(cv, F.warrior(F.pose_guard(), Xf(0.5, 63, 64)), P, light=(1, -1), rim2=False)
    if seal_lvl is None:
        seal_lvl = [0, 1, 2, 2, 1, 0][int(6 * t) % 6] if False else int(round(1 + np.sin(2 * np.pi * t)))
    seal_pulse(cv, 64, 38, 19, seal_lvl)
    S.frame_border(cv, P)
    return cv


ICONS_A = [icon_sword_a, icon_water_a, icon_north_a, icon_dragon_a]
NAMES = [('СТИЛЬ БОГА МЕЧА', 'скорость · один чистый разрез'), ('СТИЛЬ БОГА ВОДЫ', 'парирование · сила вспять'),
         ('СТИЛЬ БОГА СЕВЕРА', 'обман · удар в спину'), ('СТИЛЬ БОГА ДРАКОНА  +1', 'древние Врата · запретный путь')]
_ICON_CACHE = {}


def icon(k, i):
    key = (k, i % NL)
    if key not in _ICON_CACHE:
        _ICON_CACHE[key] = ICONS_A[k](i % NL).img.copy()
    return _ICON_CACHE[key]


# ------------------------------------------------------------------ hover strip
HX = [8, 144, 280, 432]
HW, HH = 568, 144


def hover_frame(i, scale=3):
    cv = Canvas(HW, HH, SHEET_BG)
    for k in range(4):
        cv.img[8:136, HX[k]:HX[k] + 128] = icon(k, i)
    cv.img[8:136, 421:423] = P['cin_lo']
    im = cv.pil(scale)
    band = Image.new('RGB', (im.width, 96), SHEET_BG)
    d = ImageDraw.Draw(band)
    for k, (name, motto) in enumerate(NAMES):
        x = HX[k] * scale
        d.text((x, 12), name, font=font('palab.ttf', 25), fill=rgb(P['cin_hi'] if k == 3 else P['gold']))
        d.text((x, 50), motto, font=font('pala.ttf', 20), fill=TEXT)
    out = Image.new('RGB', (im.width, im.height + 96), SHEET_BG)
    out.paste(im, (0, 0))
    out.paste(band, (0, im.height))
    return out


# =================================================================== 2. window showcase
WW, WH = UI.WW, UI.WH
SCALE_W = 3
CARD_X = [16, 142, 268]
CY0, CY1 = 62, 232
DX0, DX1, DY0, DY1 = 406, 526, 56, 238
DARK = P['ink']
CARDS = [('СТИЛЬ БОГА МЕЧА', 'скорость · чистый разрез', 3), ('СТИЛЬ БОГА ВОДЫ', 'парирование · сила вспять', 1),
         ('СТИЛЬ БОГА СЕВЕРА', 'обман · удар в спину', 0)]


def drawn(cv, fn):
    """run a drawing fn on a copy; return (mask of changed pixels, new colours)"""
    before = cv.img.copy()
    tmp = Canvas(cv.W, cv.H)
    tmp.img = before.copy()
    fn(tmp)
    m = (tmp.img != before).any(-1)
    return m, tmp.img


def paste_shifted(cv, m, img, dx, dy):
    if dx == 0 and dy == 0:
        cv.img[m] = img[m]
        return
    ms = shift(m, -dx, -dy)
    src = np.zeros_like(img)
    H, W = cv.H, cv.W
    ys = slice(max(0, -dy), min(H, H - dy))
    xs = slice(max(0, -dx), min(W, W - dx))
    yd = slice(max(0, dy), min(H, H + dy))
    xd = slice(max(0, dx), min(W, W + dx))
    src[yd, xd] = img[ys, xs]
    cv.img[ms] = src[ms]


def frame_layer(cv):
    UI.double_frame(cv, P, 0, 0, WW, WH, hi=True)
    UI.meander(cv, P, 6, WW - 6, 7)
    UI.meander(cv, P, 6, WW - 6, WH - 15, flip=True)
    for x, y in ((0, 0), (WW - 18, 0), (0, WH - 18), (WW - 18, WH - 18)):
        UI.corner(cv, P, x, y)


def plaque(cv):
    px0, px1 = WW // 2 - 96, WW // 2 + 96
    cv.img[20:44, px0:px1] = DARK
    UI.double_frame(cv, P, px0, 20, px1, 44)


def card(cv, k, ic, focus=False):
    x0 = CARD_X[k]
    x1 = x0 + 120
    cv.img[CY0:CY1, x0:x1] = DARK
    UI.double_frame(cv, P, x0, CY0, x1, CY1, hi=focus)
    cv.img[CY0 + 4:CY0 + 116, x0 + 4:x0 + 116] = ic[8:120, 8:120]
    UI.rect(cv, x0 + 4, CY0 + 4, x0 + 116, CY0 + 116, P['gold_hi'] if focus else P['gold_lo'])
    UI.pips(cv, P, x0 + 39, CY0 + 156, 7, CARDS[k][2])


def flag(cv, k, p):
    """cinnabar 'chosen' tab unrolling down from the card's top edge; p in 0..1.1"""
    x1 = CARD_X[k] + 120
    full = 17
    h = int(round(full * min(p, 1.0))) + (1 if p > 1.0 else 0)
    if h <= 0:
        return
    tab = Canvas(24, 20)
    tab.img[:] = 0
    tab.img[0:12, 2:22] = P['cin']
    tab.img[0, 2:22] = P['cin_hi']
    tab.img[12, 2:12] = P['cin_lo']
    for j in range(4):
        tab.img[12 + j, 2:2 + (10 - j * 2)] = P['cin']
        tab.img[12 + j, 12 + j * 2:22] = P['cin']
    tab.img[4:7, 11:14] = P['gold_hi']
    mt = (tab.img != 0).any(-1)
    y0 = CY0 - 3
    rows = slice(full - h, full)
    region = cv.img[y0:y0 + h, x1 - 32:x1 - 8]
    sub_m = mt[rows]
    region[sub_m] = tab.img[rows][sub_m]
    if h < full:  # the roll still being let down
        cv.img[y0 + h - 1, x1 - 30:x1 - 10] = P['cin_lo']


def separator(cv, p=1.0):
    xs = 397
    yb = 58 + int(178 * p)
    cv.img[58:yb, xs - 2:xs + 3] = DARK
    cv.img[58:yb, xs - 2] = P['gold_lo']
    cv.img[58:yb, xs + 2] = P['gold_lo']
    m, img = drawn(cv, lambda c: E.crack(c, P, [(xs, 70), (xs + 1, 110), (xs - 1, 150), (xs, 200), (xs, 230)],
                                         seed=11, jag=0.8))
    m &= np.arange(WH)[:, None] < yb
    cv.img[m] = img[m]


def dragon_card(cv, ic, focus=False, run=None):
    dx0, dx1, dy0, dy1 = DX0, DX1, DY0, DY1
    cv.img[dy0:dy1, dx0:dx1] = DARK
    yy, xx = np.mgrid[0:WH, 0:WW]
    rr = np.sqrt(((xx - (dx0 + dx1) / 2) / 60) ** 2 + ((yy - 120) / 90) ** 2)
    zone = (xx >= dx0) & (xx < dx1) & (yy >= dy0) & (yy < dy0 + 118)
    cv.put(dither(zone & (rr < 0.9), 0.25), P['cin_lo'])
    PF = dict(P)
    if focus:  # the forbidden card lights cinnabar, not gold
        PF.update(gold_hi=P['cin_hi'], gold=P['cin'], gold_lo=P['cin_lo'])
    UI.double_frame(cv, PF, dx0, dy0, dx1, dy1, hi=focus,
                    cracked=[(dx0 + 30, dy0, 4), (dx1 - 2, dy0 + 70, 6), (dx0, dy0 + 120, 5), (dx0 + 84, dy1 - 4, 4)])
    cv.img[dy0 + 4:dy0 + 116, dx0 + 4:dx0 + 116] = ic[8:120, 8:120]
    UI.rect(cv, dx0 + 4, dy0 + 4, dx0 + 116, dy0 + 116, P['cin'] if focus else P['cin_lo'])
    E.seal(cv, P, (dx0 + dx1) // 2, dy1 - 9, 5)
    if run is not None:
        # cinnabar running round the cracked frame
        per = 2 * ((dx1 - dx0) + (dy1 - dy0))
        for s in range(int(run * per) - 40, int(run * per)):
            s %= per
            w, h = dx1 - dx0, dy1 - dy0
            if s < w:
                x, y = dx0 + s, dy0
            elif s < w + h:
                x, y = dx1 - 1, dy0 + s - w
            elif s < 2 * w + h:
                x, y = dx1 - 1 - (s - w - h), dy1 - 1
            else:
                x, y = dx0, dy1 - 1 - (s - 2 * w - h)
            cv.img[y, x] = P['cin_hi']
            cv.img[min(WH - 1, y + (1 if y == dy0 else 0)), x] = P['cin_hi']


def rank_track_full(cv):
    ty = 274
    xs7 = np.linspace(46, 494, 7)
    cv.img[ty - 1:ty + 2, 46:494] = P['gold_lo']
    cv.img[ty - 1, 46:494] = P['gold']
    for i, x in enumerate(xs7):
        x = int(x)
        if i in (0, 3, 4, 6):
            continue
        for dy in range(-4, 5):
            w = 4 - abs(dy)
            cv.img[ty + dy, x - w:x + w + 1] = P['gold_lo']
        for dy in range(-2, 3):
            w = 2 - abs(dy)
            cv.img[ty + dy, x - w:x + w + 1] = DARK
        cv.img[ty, x] = P['gold']
    UI.medal_novice(cv, P, int(xs7[0]), ty, 18)
    UI.medal_saint(cv, P, int(xs7[3]), ty, 18)
    UI.medal_king(cv, P, int(xs7[4]), ty, 18)
    UI.medal_god(cv, P, int(xs7[6]), ty, 22)


# timeline of the showcase (frames at 12 fps)
OPEN = 15
FOCUS = [(0, 14), (1, 14), (2, 14), (3, 15)]
SELECT = 7
NW = 2 * (OPEN + sum(n for _, n in FOCUS) + SELECT)  # 158 frames at 24 fps = 6.58 s
CARD_IN = [5, 7, 9]                                   # first frame of each human card's slide
SLIDE = [14, 6, 2, 0]
DRAGON_IN = 11
DROP = [-24, -10, 1, 0]                               # heavy drop with a 1px settle


def focus_at(f):
    g = f - OPEN
    if g < 0:
        return None, 0
    for k, n in FOCUS:
        if g < n:
            return k, g
        g -= n
    return 0, g  # back on the Sword for the choice


def window_frame(f24):
    f = f24 / 2.0          # the schedule is written in 12 fps beats; 24 fps samples it at half steps
    cv = Canvas(WW, WH)
    UI.window_bg(cv, P)
    T = []
    # --- frame drawn from the corner diamonds
    pf = np.clip((f - 2) / 3.0, 0, 1) if f >= 2 else -1
    if pf >= 0:
        m, img = drawn(cv, frame_layer)
        yy, xx = np.mgrid[0:WH, 0:WW]
        dist = np.minimum(np.minimum(xx, WW - 1 - xx), np.where((yy < 20) | (yy > WH - 21), 1e9, 1e9))
        dside = np.minimum(yy, WH - 1 - yy)
        near_tb = (yy < 20) | (yy > WH - 21)
        dd = np.where(near_tb, np.minimum(xx, WW - 1 - xx), dside)
        corner = ((xx < 18) | (xx >= WW - 18)) & ((yy < 18) | (yy >= WH - 18))
        show = m & ((dd <= pf * (WW / 2)) | corner)
        cv.img[show] = img[show]
    # --- title plaque, then its words
    if f >= 4:
        plaque(cv)
    if f >= 5:
        tc = P['gold_lo'] if f < 6 else (P['gold'] if f < 7 else P['gold_hi'])
        T.append((WW / 2, 32, 'ВЫБОР ПУТИ  ·  3 + 1', 'title', tc, 'mm', 0, 0))
    if f >= 7:
        T.append((22, 50, 'ТРИ ЧЕЛОВЕЧЕСКИЕ ШКОЛЫ', 'label', P['gold'], 'la', 0, 0))
    if f >= 8:
        rank_track_full(cv)
        T.append((WW / 2, 247, 'СТУПЕНИ МАСТЕРСТВА  ·  7', 'label', P['gold'], 'mm', 0, 0))
        xs7 = np.linspace(46, 494, 7)
        for i_, name in ((0, 'НОВИЧОК'), (3, 'СВЯТОЙ'), (4, 'КОРОЛЬ'), (6, 'БОГ')):
            T.append((xs7[i_], 306, name, 'card', P['cin_hi'] if i_ == 6 else P['gold'], 'mm', 0, 0))
        for i_, num in ((1, 'II'), (2, 'III'), (5, 'VI')):
            T.append((xs7[i_], 286, num, 'tiny', TEXT, 'mm', 0, 0))
    fk, fl = focus_at(f)
    selecting = f >= OPEN + sum(n for _, n in FOCUS)
    # --- three human cards slide up in turn
    for k in range(3):
        if f < CARD_IN[k]:
            continue
        dy = int(round(np.interp(f - CARD_IN[k], range(len(SLIDE)), SLIDE)))
        active = fk == k
        ic = icon(k, int(fl * 2)) if active and not selecting else icon(k, 0)
        if selecting and k == 0:
            ic = icon(0, 0)
        m, img = drawn(cv, lambda c, k=k, ic=ic, a=active: card(c, k, ic, focus=a))
        paste_shifted(cv, m, img, 0, dy)
        x0 = CARD_X[k]
        name, motto, _ = CARDS[k]
        T.append(((x0 + 60), CY0 + 127, name, 'card', P['gold_hi'] if active else P['gold'], 'mm', 0, dy))
        T.append(((x0 + 60), CY0 + 141, motto, 'small', TEXT, 'mm', 0, dy))
    # --- the forbidden path: the cracked divider cuts down, then the Dragon card drops in, heavy
    if f >= DRAGON_IN - 2:
        separator(cv, np.clip((f - (DRAGON_IN - 2)) / 2.0, 0, 1))
    if f >= DRAGON_IN + 2:  # the heading only once the card has landed under it
        T.append((414, 50, 'ЧЕТВЁРТЫЙ ПУТЬ', 'label', P['cin_hi'] if f > DRAGON_IN + 2 else P['cin'], 'la', 0, 0))
    jolt = 0
    if f >= DRAGON_IN:
        j = f - DRAGON_IN
        dy = int(round(np.interp(j, range(len(DROP)), DROP)))
        jolt = 1 if 2 <= j < 2.5 else 0
        active = fk == 3
        if active:
            ic = icon(3, int(fl * 2))
        elif DRAGON_IN + 2 <= f < DRAGON_IN + 4:
            ic = icon_dragon_a(0, seal_lvl=2 + int(f - DRAGON_IN - 2)).img  # the seal flares as it lands
        else:
            ic = icon(3, 0)
        run = (f - DRAGON_IN - 2) / 4.0 if 0 <= f - DRAGON_IN - 2 < 4 else None
        m, img = drawn(cv, lambda c: dragon_card(c, ic, focus=active, run=run))
        paste_shifted(cv, m, img, 0, dy)
        for x, y, s, fkey, c in (((DX0 + DX1) / 2, DY0 + 127, 'СТИЛЬ БОГА ДРАКОНА', 'card', P['cin_hi']),
                                 ((DX0 + DX1) / 2, DY0 + 141, '+1 · Запретный путь', 'small', TEXT),
                                 ((DX0 + DX1) / 2, DY0 + 152, 'Открыт с начала', 'tiny', P['gold_hi']),
                                 ((DX0 + DX1) / 2, DY0 + 161, 'Клятва навсегда', 'tiny', P['cin_hi'])):
            T.append((x, y, s, fkey, c, 'mm', 0, dy))
    # --- the choice: focus back on the Sword, the cinnabar flag lets down
    if selecting:
        g = f - (OPEN + sum(n for _, n in FOCUS))
        x0 = CARD_X[0]
        UI.double_frame(cv, P, x0, CY0, x0 + 120, CY1, hi=True)
        UI.rect(cv, x0 + 4, CY0 + 4, x0 + 116, CY0 + 116, P['gold_hi'])
        flag(cv, 0, float(np.interp(g, range(7), [0.25, 0.5, 0.75, 0.95, 1.1, 1.0, 1.0])))
    if jolt:  # the whole panel takes the weight for one frame
        img = cv.img.copy()
        cv.img[1:] = img[:-1]
    # --- the panel unrolls from its middle like a scroll
    if f < 3:
        h = float(np.interp(f, [0, 1, 2, 3], [0.12, 0.45, 0.8, 1.0]))
        half = int(WH * h / 2)
        mid = WH // 2
        out = np.zeros_like(cv.img)
        out[:] = SHEET_BG
        out[mid - half:mid + half] = cv.img[mid - half:mid + half]
        for yr in (mid - half - 3, mid + half):
            out[max(0, yr):yr + 3] = P['gold_lo']
            out[max(0, yr):yr + 1] = P['gold']
            out[yr + 2:yr + 3] = P['gold_dk']
        cv.img = out
        T = []
    return cv, T


def render_window(f24):
    cv, T = window_frame(f24)
    f = f24 / 2.0
    sc = SCALE_W
    im = cv.pil(sc)
    d = ImageDraw.Draw(im)
    FN = {'title': font('palab.ttf', 13 * sc), 'label': font('palab.ttf', 6 * sc), 'card': font('palab.ttf', 7 * sc),
          'small': font('pala.ttf', 6 * sc), 'tiny': font('pala.ttf', 5 * sc)}
    for x, y, s, fk, col, anc, dx, dy in T:
        if DRAGON_IN + 2 <= f < DRAGON_IN + 2.5:
            dy += 1
        d.text(((x + dx) * sc + 1, (y + dy) * sc + 1), s, font=FN[fk], fill=(6, 5, 4), anchor=anc)
        d.text(((x + dx) * sc, (y + dy) * sc), s, font=FN[fk], fill=rgb(col), anchor=anc)
    return im


# =================================================================== 3. rank carving
RW, RH = 540, 96
RTY = 48
RX = np.linspace(46, 494, 7)
KEYS = {0: ('НОВИЧОК', 18, UI.medal_novice, 'iron'), 3: ('СВЯТОЙ', 18, UI.medal_saint, 'silver'),
        4: ('КОРОЛЬ', 18, UI.medal_king, 'gold'), 6: ('БОГ', 22, None, 'sun')}
CARVE = {0: 3, 3: 15, 4: 22, 6: 33}       # frame each key medallion is struck
NR = 108                                   # 4.5 s at 24 fps


def fill_x(f):
    """head of the gold line: holds while each medallion is carved, then runs on"""
    pts = [(0, RX[0]), (3, RX[0]), (5, RX[0]), (15, RX[3]), (18, RX[3]), (22, RX[4]), (25, RX[4]), (33, RX[6])]
    fs = [p[0] for p in pts]
    xs = [p[1] for p in pts]
    return float(np.interp(f, fs, xs))


def god_rays(cv, cx, cy, r, carved, glint=None):
    for i, a in enumerate(np.linspace(0, 2 * np.pi, 16, endpoint=False)):
        u = A([np.cos(a), np.sin(a)])
        L = 9 if i % 2 == 0 else 5
        p0 = A([cx, cy]) + u * (r - 2)
        nv = A([-u[1], u[0]])
        m = cv.mask([A([p0 - nv * 3.0, p0 + u * L, p0 + nv * 3.0])])
        if not carved:
            cv.put(m, P['gold_dk'])
            continue
        if glint is not None and i == glint:
            cv.put(m, P['gold_hi'])
            cv.put(m & ~shift(m, -1, -1), (255, 244, 214))
        elif glint is not None and i == (glint - 1) % 16:
            cv.put(m, P['gold'] if i % 2 == 0 else P['cin_hi'])
            cv.put(m & ~shift(m, -1, -1), P['gold_hi'])
        else:
            cv.put(m, P['gold'] if i % 2 == 0 else P['cin'])
            cv.put(m & ~shift(m, -1, -1), P['gold_hi'] if i % 2 == 0 else P['cin_hi'])


def blank_medal(cv, cx, cy, r, tone):
    UI.medal_base(cv, P, cx, cy, r, 'iron' if tone == 'sun' else tone)


def rank_frame(f24):
    f = f24 / 2.0          # schedule in 12 fps beats, sampled at half steps
    cv = Canvas(RW, RH)
    UI.window_bg(cv, P)
    UI.double_frame(cv, P, 0, 0, RW, RH, hi=True)
    T = [(RW / 2, 14, 'СТУПЕНИ МАСТЕРСТВА  ·  7', 'label', P['gold'], 'mm')]
    hx = fill_x(f)
    x0 = int(RX[0])
    x1 = int(RX[6])
    # unfilled groove, then the gold that has run so far
    cv.img[RTY - 1:RTY + 2, x0:x1] = P['gold_dk']
    cv.img[RTY, x0:x1] = DARK
    hxi = int(hx)
    if hxi > x0:
        cv.img[RTY - 1:RTY + 2, x0:hxi] = P['gold_lo']
        cv.img[RTY - 1, x0:hxi] = P['gold']
        if hxi < x1 - 2:
            cv.img[RTY - 2:RTY + 3, hxi - 1:hxi + 1] = P['gold_hi']
            rng = np.random.default_rng(f24)
            for _ in range(3):
                put_px(cv, hxi - rng.integers(2, 9), RTY + rng.integers(-3, 4), P['gold'])
    for i_, num in ((1, 'II'), (2, 'III'), (5, 'VI')):
        x = int(RX[i_])
        lit = hx >= x
        for dy in range(-4, 5):
            w = 4 - abs(dy)
            cv.img[RTY + dy, x - w:x + w + 1] = P['gold'] if lit else P['gold_dk']
        for dy in range(-2, 3):
            w = 2 - abs(dy)
            cv.img[RTY + dy, x - w:x + w + 1] = DARK
        cv.img[RTY, x] = P['gold_hi'] if lit else P['gold_dk']
        T.append((RX[i_], 62, num, 'tiny', TEXT if lit else rgb(P['gold_dk']), 'mm'))
    for i_, (name, r, fn, tone) in KEYS.items():
        cx = int(RX[i_])
        c = f - CARVE[i_]
        jolt = 1 if 0 <= c < 0.5 else (-1 if 1 <= c < 1.5 else 0)
        sub = Canvas(RW, RH)
        sub.img = cv.img.copy()
        if c < 0:
            if tone == 'sun':
                god_rays(sub, cx, RTY, r, False)
            blank_medal(sub, cx, RTY, r, tone)
        elif tone == 'sun':
            glint = int(c - 3) % 16 if c >= 3 else None
            god_rays(sub, cx, RTY, r, True, glint)
            if c < 2:
                blank_medal(sub, cx, RTY, r, tone)
            else:
                lvl = 2 if c < 4 else int(round(1 + np.sin(2 * np.pi * (c - 4) / 12)))
                seal_pulse(sub, cx, RTY, r, lvl, cracked=False)
        else:
            if c < 2:
                blank_medal(sub, cx, RTY, r, tone)
                if c >= 1:  # the symbol's cut glows before it settles
                    m, img = drawn(sub, lambda s_: fn(s_, P, cx, RTY, r))
                    base_m, _ = drawn(sub, lambda s_: UI.medal_base(s_, P, cx, RTY, r, tone))
                    sym = m & ~base_m
                    sub.put(sym, P['gold_hi'])
            else:
                fn(sub, P, cx, RTY, r)
        m = (sub.img != cv.img).any(-1)
        paste_shifted(cv, m, sub.img, 0, jolt)
        if 0 <= c < 1:  # the chisel strikes: a ring of gold chips (flying out over two frames)
            rng = np.random.default_rng(i_ + 5)
            for a in np.linspace(0, 2 * np.pi, 12, endpoint=False):
                u = A([np.cos(a + rng.uniform(-0.2, 0.2)), np.sin(a + rng.uniform(-0.2, 0.2))])
                p0 = A([cx, RTY]) + u * (r + 2 + 3 * c)
                mm = cv.mask(sweep([p0, p0 + u * rng.uniform(3, 6)], [1.4, 0], 2, (False, False)), 0.3)
                cv.put(mm, P['gold_hi'] if a < 3 else P['gold'])
            star(cv, (cx + r * 0.7, RTY - r * 0.7), 3)
        elif 1 <= c < 2:
            rng = np.random.default_rng(i_ + 9)
            for a in np.linspace(0, 2 * np.pi, 8, endpoint=False):
                u = A([np.cos(a), np.sin(a)])
                put_px(cv, *(A([cx, RTY]) + u * (r + 7 + rng.uniform(0, 3))), P['gold_lo'])
        lit = c >= 2
        col = (P['cin_hi'] if i_ == 6 else P['gold_hi']) if lit else P['gold_dk']
        T.append((RX[i_], 82, name, 'card', col, 'mm'))
    return cv, T


def render_rank(f, sc=3):
    cv, T = rank_frame(f)  # f in 24 fps frames
    im = cv.pil(sc)
    d = ImageDraw.Draw(im)
    FN = {'label': font('palab.ttf', 6 * sc), 'card': font('palab.ttf', 7 * sc), 'tiny': font('pala.ttf', 5 * sc)}
    for x, y, s, fk, col, anc in T:
        d.text((x * sc + 1, y * sc + 1), s, font=FN[fk], fill=(6, 5, 4), anchor=anc)
        d.text((x * sc, y * sc), s, font=FN[fk], fill=rgb(col), anchor=anc)
    return im


# =================================================================== output
def save_all(frames, stem):
    fdir = os.path.join(HERE, 'frames_' + stem)
    if os.path.isdir(fdir):
        shutil.rmtree(fdir)
    os.makedirs(fdir)
    for k, im in enumerate(frames):
        im.save(os.path.join(fdir, 'f%03d.png' % k))
    ims, starts = [], []
    for k, im in enumerate(frames):
        if not (ims and np.array_equal(np.asarray(ims[-1]), np.asarray(im))):
            ims.append(im)
            starts.append(k)
    starts.append(len(frames))
    cs = [int(round(k * 100 / FPS)) for k in starts]
    durs = [(b - a) * 10 for a, b in zip(cs, cs[1:])]
    pal = [im.convert('P', palette=Image.ADAPTIVE, colors=255, dither=Image.NONE) for im in ims]
    pal[0].save(os.path.join(HERE, stem + '.gif'), save_all=True, append_images=pal[1:], duration=durs, loop=0,
                disposal=1)
    exe = shutil.which('ffmpeg')
    if exe:
        pat = os.path.join(fdir, 'f%03d.png')
        w, h = frames[0].size
        vf = 'pad=ceil(iw/2)*2:ceil(ih/2)*2' if (w % 2 or h % 2) else 'null'
        subprocess.run([exe, '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', pat, '-vf', vf, '-c:v',
                        'libx264', '-pix_fmt', 'yuv420p', '-crf', '10', '-tune', 'animation', '-movflags',
                        '+faststart', os.path.join(HERE, stem + '.mp4')], check=True)
        subprocess.run([exe, '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', pat, '-c:v', 'libwebp_anim',
                        '-lossless', '1', '-loop', '0', os.path.join(HERE, stem + '.webp')], check=False)


def keyframes_sheet(hover, win, rank, path):
    pad, gap, cap = 28, 18, 44
    hs = [0, 10, 18, 28]
    ws = [2 * k for k in (1, 4, 10, DRAGON_IN + 2, OPEN + 6, OPEN + 14 + 6, OPEN + 28 + 4, OPEN + 42 + 6)] + [NW - 1]
    rs = [0, 6, 8, 30, 44, 66, 72, NR - 1]
    th = [hover[k].resize((hover[k].width * 2 // 3, hover[k].height * 2 // 3), Image.NEAREST) for k in hs]
    tw = [win[k].resize((win[k].width * 2 // 3, win[k].height * 2 // 3), Image.NEAREST) for k in ws]
    tr = [rank[k].resize((rank[k].width * 2 // 3, rank[k].height * 2 // 3), Image.NEAREST) for k in rs]
    W = pad * 2 + max(th[0].width * 2 + gap, tw[0].width * 3 + gap * 2, tr[0].width * 2 + gap)
    H = 110 + 60 + 2 * (th[0].height + cap) + 60 + 3 * (tw[0].height + cap) + 60 + 4 * (tr[0].height + cap) + pad
    sheet = Image.new('RGB', (W, H), SHEET_BG)
    d = ImageDraw.Draw(sheet)
    d.text((pad, 26), 'ВОИН · АНИМАЦИЯ ИНТЕРФЕЙСА — ключевые кадры', font=font('palab.ttf', 40), fill=rgb(P['gold_hi']))
    d.text((pad, 76), '24 fps · пергамент · сетка арта ×3 (уменьшено до ×2 для листа)', font=font('pala.ttf', 22),
           fill=TEXT)
    y = 120
    labels = {'h': ['петля 0 · %.2f с', 'импульс клинка · %.2f с', 'копьё вспыхнуло · %.2f с', 'фаза петли · %.2f с'],
              'w': ['разворот панели', 'рамка от углов', 'карточки выезжают', 'Дракон падает, толчок',
                    'фокус: Меч', 'фокус: Вода', 'фокус: Север', 'фокус: Дракон', 'выбран Меч, флажок'],
              'r': ['до резца', 'резец: Новичок', 'Новичок прорезан', 'Святой', 'Король', 'Бог: удар резца',
                    'Бог: блик по зубцам', 'Бог: импульс печати']}

    def block(title, ims, idxs, cols, names, y):
        d.text((pad, y), title, font=font('palab.ttf', 28), fill=rgb(P['gold']))
        y += 46
        for j, im in enumerate(ims):
            x = pad + (j % cols) * (im.width + gap)
            yy = y + (j // cols) * (im.height + cap)
            sheet.paste(im, (x, yy))
            nm = names[j] % (idxs[j] / FPS) if '%' in names[j] else names[j]
            d.text((x, yy + im.height + 8), '%s · кадр %d · %.2f с' % (nm, idxs[j], idxs[j] / FPS)
                   if '%' not in names[j] else 'кадр %d · %s' % (idxs[j], nm), font=font('pala.ttf', 20), fill=TEXT)
        rows = (len(ims) + cols - 1) // cols
        return y + rows * (ims[0].height + cap) + 14

    y = block('1 · schools_hover_loops — 4 карточки, петля 2.42 с', th, hs, 2, labels['h'], y)
    y = block('2 · ui_window_showcase — окно «Выбор пути · 3 + 1», 6.5 с', tw, ws, 3, labels['w'], y)
    y = block('3 · rank_carving_showcase — 7 ступеней, 4.5 с', tr, rs, 2, labels['r'], y)
    sheet.crop((0, 0, W, y)).save(path)


if __name__ == '__main__':
    which = sys.argv[1:] or ['hover', 'window', 'rank']

    def build(name, stem, fn, n):
        if name in which:
            fr = [fn(k) for k in range(n)]
            save_all(fr, stem)
            return fr
        return [Image.open(os.path.join(HERE, 'frames_' + stem, 'f%03d.png' % k)).convert('RGB') for k in range(n)]

    hover = build('hover', 'schools_hover_loops', hover_frame, NL)
    win = build('window', 'ui_window_showcase', render_window, NW)
    rank = build('rank', 'rank_carving_showcase', render_rank, NR)
    keyframes_sheet(hover, win, rank, os.path.join(HERE, 'ui_anim_keyframes_sheet.png'))
    print('hover', len(hover), 'window', len(win), 'rank', len(rank))
