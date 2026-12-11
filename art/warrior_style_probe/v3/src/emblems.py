"""Emblem pieces: coiled-dragon seal, Hokusai wave, spears, the ancient gate, cracks."""
import numpy as np
from lib import (Xf, sweep, blob, poly, circle, ellipse, ring, catmull, dither, shift, erode, dilate, Part,
                 render_figure, value_noise, quantize)

A = np.array


def unit(v):
    v = A(v, float)
    return v / (np.linalg.norm(v) + 1e-9)


def perp(v):
    return A([-v[1], v[0]])


# ------------------------------------------------------------------ spears
def spear_parts(X, tip, ang, L=60, broken=False):
    u = A([np.cos(ang), np.sin(ang)])
    tip = A(tip, float)
    tail = tip - u * L
    P = []
    neck = tip - u * 8
    neck = tip - u * 10
    P.append(Part(X(sweep([tail, neck], [2.2, 2.4], 4, (False, False))), 'body', sep=False, thr=0.4))
    P.append(Part(X(sweep([neck - u * 1.5, neck + u * 0.5], [4.0, 4.0], 2, (False, False))), 'gold', sep=False))
    P.append(Part(X(sweep([neck, neck + u * 4.5, tip], [2.6, 4.8, 0], 6, (False, False))), 'blade', sep=False, thr=0.4))
    if not broken:
        P.append(Part(X(sweep([tail, tail + u * 3], [2.6, 0.5], 3, (False, False))), 'body', sep=False))
    return P


# ------------------------------------------------------------------ wave
def wave(cv, P, X, pts, widths, outer=1, claws=(0.45, 0.97), nclaw=9, stripes=5, foam_cols=None, n=16):
    """Hokusai wave tongue: dense body, flow stripes, claw foam on the outer crest."""
    C = catmull([A(p, float) for p in pts], n)
    m = len(pts)
    u = np.linspace(0, m - 1, len(C))
    w = np.interp(u, np.arange(m), widths)
    d = np.gradient(C, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    nr = np.stack([-d[:, 1], d[:, 0]], 1) * outer
    body = cv.mask(X(sweep(pts, widths, n, (True, False))))
    if P['name'] == 'basalt':
        base, stripe, edge, foam = P['gold_dk'], P['gold_lo'], P['rim'], P['gold_hi']
        deep = P['body']
    else:
        base, stripe, edge, foam = P['ink'], P['bg'][4], P['rim'], P['gold_hi']
        deep = P['bg'][1]
    cv.put(body, base)
    # inner dark band along the inside of the curl
    inner = cv.mask(X([np.concatenate([C - nr * w[:, None] * 0.5, (C - nr * w[:, None] * 0.15)[::-1]])]))
    cv.put(dither(inner & body, 0.5), deep)
    for k in range(stripes):
        f = -0.32 + 0.64 * k / max(1, stripes - 1)
        line = C + nr * w[:, None] * f
        # stripes start late and end early, like engraved flow lines
        a0 = int(len(C) * (0.05 + 0.05 * k))
        a1 = int(len(C) * (0.92 - 0.04 * abs(k - stripes // 2)))
        seg = line[a0:a1]
        # broken into long dashes so it reads as moving water, not rings
        L = len(seg)
        rng = np.random.default_rng(k * 7 + 1)
        j = 0
        while j < L - 3:
            run = int(rng.integers(L // 5, L // 2 + 2))
            piece = seg[j:min(L, j + run)]
            if len(piece) > 2:
                cv.put(cv.line_mask(list(X([piece])[0]), 0.9, 0.38, 1) & body, stripe)
            j += run + int(rng.integers(2, max(3, L // 10)))
    rim = body & ~shift(body, 0, -1)
    cv.put(rim, edge)
    foam_cols = foam_cols or [foam, edge]
    for i in range(nclaw):
        t = claws[0] + (claws[1] - claws[0]) * i / max(1, nclaw - 1)
        k = int(t * (len(C) - 1))
        E = C[k] + nr[k] * w[k] * 0.42
        dd, nn = d[k], nr[k]
        s = 0.7 + 0.6 * (1 - abs(t - 0.75))
        cl = [E - dd * 1.0, E + nn * 2.6 * s + dd * 1.6 * s, E + nn * 3.0 * s + dd * 4.4 * s, E + nn * 1.6 * s + dd * 5.6 * s]
        mm = cv.mask(X(sweep(cl, [2.6 * s, 2.0 * s, 1.2 * s, 0], 6, (False, False))), 0.42)
        cv.put(mm, foam_cols[i % len(foam_cols)])
        # spray dots beyond the claws
        q = X([np.array([E + nn * 6.5 * s + dd * 6 * s])])[0][0].astype(int)
        if 0 <= q[0] < cv.W and 0 <= q[1] < cv.H and i % 2 == 0:
            cv.img[q[1], q[0]] = foam
    return body


# ------------------------------------------------------------------ dragon seal
DRAGON_BODY = [(9, -23), (21, -19), (29, -7), (29, 8), (20, 21), (5, 27), (-10, 25), (-22, 16), (-27, 1),
               (-22, -11), (-12, -16), (-5, -10), (-9, -2), (-17, 1)]
DRAGON_W = [7.0, 8.0, 8.6, 8.8, 8.6, 8.2, 7.6, 7.0, 6.2, 5.2, 4.2, 3.0, 1.8, 0.0]


def dragon_parts(X, with_pearl=True):
    """coiled dragon, ~ radius 33 units around (0,0)"""
    Pt = []
    ad = lambda polys, role='body', **k: Pt.append(Part(X(polys), role, **k))
    ln = lambda pts, w=1.0, role='line': Pt.append(Part(X(sweep([A(p, float) for p in pts], [w] * len(pts), 6,
                                                                (False, False))), role, thr=0.4))
    C = catmull([A(p, float) for p in DRAGON_BODY], 10)
    m = len(DRAGON_BODY)
    uu = np.linspace(0, m - 1, len(C))
    w = np.interp(uu, np.arange(m), DRAGON_W)
    d = np.gradient(C, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    nr = np.stack([-d[:, 1], d[:, 0]], 1)  # points outward for this clockwise coil
    # dorsal fins on the outer edge
    for k in range(6, len(C) - 20, 9):
        b = C[k] + nr[k] * w[k] * 0.4
        ad(sweep([b - d[k] * 1.6, b + nr[k] * 3.6 + d[k] * 1.0, b + nr[k] * 5.4 + d[k] * 3.6], [3.2, 1.8, 0], 5,
                 (False, False)))
    # rear leg (behind body) and tail tuft
    ad(sweep([(-24, 12), (-31, 19), (-34, 27)], [4.6, 3.4, 2.4], 6))
    for a in (-0.5, 0.1, 0.7):
        b = A([-34, 27.0])
        ad(sweep([b, b + A([np.cos(1.9 + a), np.sin(1.9 + a)]) * 5.0], [2.0, 0], 3, (False, False)), 'gold_hi', sep=False)
    ad(sweep([(-17, 1), (-21, 5), (-26, 3), (-24, -2)], [2.8, 3.6, 2.6, 0], 6, (False, False)))
    ad(sweep(DRAGON_BODY, DRAGON_W, 10, (True, False)))
    # belly scutes: short cross lines on the inner side
    for k in range(4, len(C) - 30, 4):
        a0 = C[k] - nr[k] * w[k] * 0.45
        a1 = C[k] - nr[k] * w[k] * 0.05 + d[k] * 0.8
        ln([a0, a1], 0.9)
    ln([C[k] for k in range(3, len(C) - 25, 2)], 0.9)
    # front leg with talons, reaching across the coil
    ad(sweep([(25, 6), (33, 13), (36, 22)], [5.2, 4.0, 3.2], 6))
    for a in (-0.6, 0.0, 0.6):
        b = A([36, 22.0])
        u2 = A([np.cos(1.3 + a), np.sin(1.3 + a)])
        ad(sweep([b, b + u2 * 3.4, b + u2 * 4.6 + perp(u2) * 1.6], [2.2, 1.4, 0], 4, (False, False)), 'gold_hi', sep=False)
    # mane on the neck
    for i, (x, y) in enumerate([(12, -27), (17, -25), (22, -22), (26, -17)]):
        ad(sweep([(x - 2, y + 2), (x + 2, y - 3), (x + 6, y - 4)], [3.2, 1.8, 0], 4, (False, False)))
    # head, facing left over the top of the coil
    ad(blob([(10, -27), (6, -33), (-1, -34.5), (-6, -32.5), (-14, -31.5), (-18.5, -29.5), (-17.5, -27.2),
             (-11, -26.6), (-6, -26.0), (-13, -24.5), (-17.5, -22.5), (-14.5, -20.5), (-5, -20.2), (5, -19.5),
             (11, -21)], 8))
    ad(poly([(-17.0, -26.8), (-6.2, -26.2), (-12.5, -24.6)]), 'mouth', sep=False)
    ad(poly([(-15.5, -26.8), (-14.6, -26.8), (-15.1, -25.0)]), 'bone', sep=False)
    ad(poly([(-10.5, -26.4), (-9.6, -26.4), (-10.1, -24.9)]), 'bone', sep=False)
    ad(poly([(-4.4, -30.4), (0.8, -31.6), (-0.4, -29.3)]), 'eye', sep=False)
    ln([(-7, -32.2), (-1, -33.6), (5, -32.4)], 1.0)
    # antler horns sweeping back
    ad(sweep([(2, -33), (8, -39), (16, -42), (23, -40)], [3.4, 2.8, 2.0, 0], 8, (True, False)))
    ad(sweep([(9, -39), (11, -45), (9, -48)], [1.8, 1.2, 0], 4, (False, False)))
    ad(sweep([(5, -31.5), (13, -35), (20, -34)], [2.6, 2.0, 0], 6, (True, False)))
    # whiskers trailing back
    ad(sweep([(-18, -29), (-21, -35), (-17, -39), (-11, -38.5), (-6, -42)], [1.4, 1.2, 1.1, 0.9, 0.3], 8,
             (False, False)), thr=0.38, sep=False)
    ad(sweep([(-17, -22), (-21, -17), (-18, -13), (-12, -12)], [1.4, 1.2, 1.0, 0.3], 8, (False, False)), thr=0.38,
       sep=False)
    if with_pearl:
        ad([circle((2, 2), 5.2)], 'pearl', sep=False)
        for a in np.linspace(0, 2 * np.pi, 7, endpoint=False):
            u2 = A([np.cos(a), np.sin(a)])
            ad(sweep([A([2, 2]) + u2 * 5.0, A([2, 2]) + u2 * 8.2 + perp(u2) * 1.6], [2.2, 0], 4, (False, False)),
               'flame', sep=False)
    return Pt


def seal(cv, P, cx, cy, r, cracked=False, mode=None, seed=1):
    """the Dragon God seal: ring band with ticks + coiled dragon. mode 'stamp' = cinnabar hanko on paper."""
    mode = mode or ('stamp' if P['name'] == 'parch' else 'gilt')
    yy, xx = np.mgrid[0:cv.H, 0:cv.W]
    dd = np.sqrt((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2)
    s = r / 44.0
    X = Xf(s, cx, cy)
    if mode == 'gilt':
        cv.put(dd < r, P['cin_dk'])
        cv.put(dither((dd < r * 0.80) & (dd > r * 0.55), 0.25), P['cin_lo'])
        cv.put(dither((dd < r * 0.55), 0.5), P['cin_lo'])
        band = (dd >= r * 0.82) & (dd < r)
        cv.put(band, P['body'])
        cv.put((dd >= r - 1) & (dd < r), P['gold'])
        cv.put((dd >= r * 0.82) & (dd < r * 0.82 + 1), P['gold_lo'])
        cv.put((dd >= r * 0.91 - 0.5) & (dd < r * 0.91 + 0.5), P['cin_lo'])
        ang = np.arctan2(yy + 0.5 - cy, xx + 0.5 - cx)
        ticks = band & (np.abs(((ang / (2 * np.pi) * 24) % 1) - 0.5) < 0.06 * max(1, 30 / r))
        cv.put(ticks, P['gold_lo'])
        pal = dict(P)
        pal.update(body=P['gold'], body2=P['gold_hi'], gap=P['cin_dk'], rim=P['gold_hi'], rim2=P['gold'],
                   pearl=P['gold_hi'], flame=P['cin_hi'], mouth=P['cin'], eye=P['cin_hi'], bone=P['gold_hi'])
        pal['gold_hi'] = P['gold_hi']
        render_figure(cv, dragon_parts(X), pal, light=(-1, -1), rim2=False, inner_tone=False)
    else:
        # ink roundel: black disc, cinnabar rings, cinnabar dragon
        cv.put(dd < r, P['ink'])
        cv.put((dd >= r - 1.2) & (dd < r), P['gold'])
        cv.put((dd >= r * 0.86) & (dd < r * 0.86 + 1.2), P['cin'])
        cv.put((dd >= r * 0.92) & (dd < r * 0.92 + 1.0), P['cin_lo'])
        pal = dict(P)
        pal.update(body=P['cin'], body2=P['cin_hi'], gap=P['ink'], rim=P['cin_hi'], rim2=P['cin'],
                   pearl=P['gold_hi'], flame=P['gold'], mouth=P['ink'], eye=P['gold_hi'], bone=P['gold_hi'],
                   gold_hi=P['gold_hi'])
        render_figure(cv, dragon_parts(X), pal, light=(-1, -1), rim2=False, inner_tone=False)
    if cracked:
        crack(cv, P, [(cx + r * 0.15, cy - r * 1.02), (cx + r * 0.05, cy - r * 0.55), (cx + r * 0.28, cy - r * 0.2),
                      (cx - r * 0.06, cy + r * 0.25), (cx + r * 0.12, cy + r * 0.62), (cx - r * 0.05, cy + r * 1.02)],
              clip=dd < r + 1)


def crack(cv, P, pts, clip=None, glow=True, w=1.0, seed=0, jag=1.4):
    rng = np.random.default_rng(seed)
    dense = []
    for i in range(len(pts) - 1):
        a, b = A(pts[i], float), A(pts[i + 1], float)
        n = max(2, int(np.linalg.norm(b - a) / 3))
        nv = perp(unit(b - a))
        for k in range(n):
            t = k / n
            off = rng.uniform(-jag, jag) if 0 < k else 0
            dense.append(a + (b - a) * t + nv * off)
    dense.append(A(pts[-1], float))
    core = np.zeros((cv.H, cv.W), bool)
    for i in range(len(dense) - 1):
        core |= cv.mask(sweep([dense[i], dense[i + 1]], [w, w], 1, (True, True)), 0.3)
    if clip is not None:
        core &= clip
    edge = dilate(core) & ~core
    if clip is not None:
        edge &= clip
    cv.put(edge, P['body'])
    cv.put(core, P['cin_hi'] if glow else P['body'])
    return core
