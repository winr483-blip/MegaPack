"""Three still sketches of the dragon, before any animation. Drawn by hand-placed spline shapes, clean tones, no noise.
A: a black silhouette against the burning sky, rim-lit, eye and wound glowing, the god-spear in its side.
B: only the head, close, coming out of the smoke; a man at its feet for scale.
C: the same pose as A, but lit from the fire below: three clean tones per part.
    python sketch.py   -> out/dragon_sketch_A.png, _B.png, _C.png and out/dragon_sketches.png
"""
import os
import numpy as np
from PIL import Image
import kit
from kit import A, W, H, BAR, BS, raster, sweep, catmull, ellipse, lerp

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
GROUND = 204


def ramp(cols, v):
    k = np.clip(v * (len(cols) - 1) + (BS - 0.5) * 0.7, 0, len(cols) - 1)
    return A(cols, np.uint8)[np.floor(k + 0.5).astype(int).clip(0, len(cols) - 1)]


def closed(pts, n=8):
    return [np.asarray(catmull([A(p, float) for p in pts], n, closed=True))]


# ------------------------------------------------------------------ the sky and the land
def sky(glow_x=300, glow_y=GROUND, cols=None, rx=330, ry=150):
    cols = cols or [(10, 6, 12), (20, 9, 16), (34, 12, 18), (56, 18, 20), (92, 30, 24), (140, 52, 30), (196, 90, 44),
                    (236, 146, 72), (255, 206, 120)]
    d = np.sqrt(((XX - glow_x) / rx) ** 2 + ((YY - glow_y) / ry) ** 2)
    img = ramp(cols, np.clip(1 - d, 0, 1) ** 1.4)
    # long thin smoke bands lying across the glow
    for y0, x0, x1, th in ((86, 40, 300, 3), (104, 180, 470, 2), (122, 0, 210, 2), (70, 260, 470, 2), (140, 300, 480, 2)):
        band = (np.abs(YY - y0 - np.sin(XX * 0.03 + y0) * 3) < th) & (XX > x0) & (XX < x1) & (BS < 0.85)
        img[band] = (img[band].astype(np.float32) * 0.55).astype(np.uint8)
    return img


def land(img, top_fn, cols, light=0.0):
    ys = top_fn(np.arange(W, dtype=np.float32))
    m = YY >= ys[None, :]
    v = np.clip(1 - (YY - ys[None, :]) / 30, 0, 1) * 0.5 + light
    img[m] = ramp(cols, np.clip(v, 0, 1))[m]
    img[m & ~np.roll(m, 1, 0)] = cols[-1]
    return m


def ridges(img):
    land(img, lambda x: 168 - 18 * np.abs(np.sin(x * 0.011 + 0.5)) - 9 * np.abs(np.sin(x * 0.037)), [(30, 12, 18), (44, 18, 22), (66, 28, 28)])
    land(img, lambda x: 186 - 8 * np.abs(np.sin(x * 0.02 + 2)) - 4 * np.abs(np.sin(x * 0.07)), [(18, 8, 12), (26, 12, 16), (40, 18, 20)])
    land(img, lambda x: GROUND + 2 * np.sin(x * 0.05), [(8, 5, 8), (12, 7, 10), (20, 10, 12), (60, 26, 22)])


# ------------------------------------------------------------------ the dragon, pose A (screen px)
HEAD_AT, HEAD_S = A([206.0, 70.0]), 1.25


def head_pts(o, s, jaw=0.18):
    """head in profile facing left: heavy skull, brow over the eye, deep jaw, ONE horn swept back, a frill under the jaw.
    Returns skull, jaw, mouth-inside, horn, eye, frill"""
    T = lambda pts: [o + A(p, float) * s for p in pts]
    skull = [(10, -2), (9, -9), (2, -14), (-7, -15), (-14, -13), (-18, -14), (-21, -11), (-29, -10), (-39, -9), (-45, -8),
             (-50, -5), (-52, -1), (-50, 2), (-44, 3), (-34, 4), (-22, 5), (-12, 6), (-4, 9), (3, 12), (9, 9), (12, 3)]
    c, sn = np.cos(jaw), np.sin(jaw)
    piv = A([2.0, 8.0])
    jw = [(2, 8), (-8, 8), (-26, 7), (-46, 4), (-49, 6), (-45, 10), (-31, 13), (-16, 15), (-2, 16), (8, 13), (10, 9)]
    jw = [tuple(piv + np.array([[c, -sn], [sn, c]]) @ (A(p, float) - piv)) for p in jw]
    inside = [(2, 8), (-46, 3.5)] + [jw[3], jw[2], jw[1]]
    horn = [(2, -12), (12, -19), (24, -24), (36, -26), (46, -22)]
    frill = [[(6, 14), (14, 18), (20, 17)], [(10, 10), (18, 12), (25, 10)]]
    return dict(skull=T(skull), jaw=T(jw), inside=T(inside), horn=T(horn), eye=o + A((-17, -8), float) * s,
                frill=[T(f) for f in frill], brow=T([(-9, -14), (-15, -12), (-21, -11), (-17, -9.6), (-11, -11)]),
                nostril=o + A((-46, -4.5), float) * s, s=s, o=o)


def dragon_parts(jaw=0.18):
    """a dict of shapes, back to front. The neck and body share one spine so they join cleanly."""
    P = {}
    spine = [A(p, float) for p in [(214, 76), (232, 90), (246, 112), (258, 136), (286, 152), (322, 162), (358, 172), (390, 186),
                                    (424, 196), (462, 194), (500, 186)]]
    widths = [22, 26, 30, 44, 60, 58, 48, 30, 16, 8, 3]
    P['far_wing'] = dict(arm=[(290, 124), (270, 70), (262, 36)],
                         tips=[(220, 28), (222, 52), (232, 78), (248, 102)], back=(270, 122))
    P['far_leg'] = [(280, 164), (296, 186), (288, 202), (276, 205)]
    P['body'] = sweep(spine, widths, 10)
    P['belly'] = sweep([s + A([0, w * 0.3]) for s, w in zip(spine[2:9], widths[2:9])], [w * 0.4 for w in widths[2:9]], 10)
    P['hind'] = dict(thigh=closed([(334, 146), (372, 150), (386, 176), (366, 194), (332, 182)]),
                     leg=[(364, 186), (350, 198), (370, 205)], foot=(370, 205))
    P['fore'] = [(268, 150), (246, 168), (230, 160)]          # the raised near arm, claws out at the men
    P['near_wing'] = dict(arm=[(296, 128), (316, 72), (336, 26)],
                          tips=[(392, 12), (430, 36), (456, 72), (466, 112), (440, 152)], back=(372, 158))
    P['head'] = head_pts(HEAD_AT, HEAD_S, jaw)
    P['wound'] = A([326.0, 160.0])
    P['spines'] = [(spine[i] + spine[i + 1]) / 2 for i in range(1, 8)]
    P['spine'] = spine
    P['widths'] = widths
    return P


def wing_shapes(w):
    arm = [A(p, float) for p in w['arm']]
    wrist = arm[-1]
    tips = [A(p, float) for p in w['tips']]
    ring = [arm[0], arm[1], wrist]
    pts = tips + [A(w['back'], float)]
    for i, q in enumerate(tips):
        ring.append(q)
        nxt = pts[i + 1]
        ring.append((q + nxt) / 2 + (wrist - (q + nxt) / 2) * 0.2)     # the scallop between finger tips
    ring.append(A(w['back'], float))
    membrane = [np.asarray(ring)]
    bones = sweep(arm, [9, 7, 5], 6) + sum((sweep([wrist, lerp(wrist, q, 0.5) + A([0, 2]), q], [3.6, 2.4, 0.8], 6) for q in tips), [])
    return membrane, bones, wrist


def holes(m, seed):
    """a few torn holes in a membrane, round-ish, not noise"""
    r = np.random.default_rng(seed)
    ys, xs = np.nonzero(m)
    out = np.zeros_like(m)
    if not len(ys):
        return out
    for _ in range(4):
        i = r.integers(len(ys))
        out |= raster(ellipse(A([xs[i], ys[i]], float), r.uniform(2.5, 5), r.uniform(1.5, 3), r.uniform(0, 3)))
    return out & m & ~np.roll(~m, 3, 0) & ~np.roll(~m, -3, 0)


# ------------------------------------------------------------------ drawing
# hue-shifted ramps: cold violet in the shadow, warm ochre where the fire hits
SCALE = [(9, 6, 12), (17, 10, 18), (27, 14, 22), (40, 19, 25), (56, 25, 27), (76, 34, 29), (100, 46, 32), (128, 62, 38),
         (160, 84, 46), (194, 114, 60)]
BELLY = [(22, 13, 16), (38, 22, 22), (58, 34, 28), (84, 50, 34), (112, 70, 42), (146, 96, 54), (182, 128, 72), (214, 164, 96)]
MEMB = [(18, 8, 14), (30, 12, 18), (46, 16, 20), (66, 22, 22), (90, 32, 26), (118, 46, 30)]


def along(spine, shape):
    """(u, v) for every pixel: u = distance along the spine, v = signed distance across it"""
    hh, ww = shape
    yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
    best = np.full(shape, 1e9, np.float32)
    U = np.zeros(shape, np.float32)
    V = np.zeros(shape, np.float32)
    acc = 0.0
    for a, b in zip(spine[:-1], spine[1:]):
        d = b - a
        L = float(np.hypot(*d)) + 1e-6
        t = np.clip(((xx - a[0]) * d[0] + (yy - a[1]) * d[1]) / L ** 2, 0, 1)
        px, py = a[0] + d[0] * t, a[1] + d[1] * t
        dist = np.hypot(xx - px, yy - py)
        cross = ((xx - a[0]) * d[1] - (yy - a[1]) * d[0]) / L
        sel = dist < best
        best[sel], U[sel], V[sel] = dist[sel], acc + t[sel] * L, cross[sel]
        acc += L
    return U, V


def scales(img, m, U, V, size, strength=1.0):
    """fish-scale rows: each scale lit on its upper middle, a dark crescent at its lower edge, overlapping the next.
    Works on what paint() already put down, so the big form light stays and the scales ride on it."""
    if not m.any():
        return
    row = np.floor(V / (size * 0.8))
    fu = (U / size + 0.5 * (row % 2)) % 1.0
    fv = (V / (size * 0.8)) % 1.0
    r = np.hypot((fu - 0.5) * 1.15, fv)
    lum = img.astype(np.float32).sum(-1)
    lit = np.clip((lum - 40) / 260, 0.25, 1.0) * strength
    edge = m & (r > 0.8) & (r < 1.02)
    hi = m & (r < 0.34) & (fv < 0.3) & (BS < 0.6 * lit)
    mid = m & (r > 0.45) & (r < 0.8) & (BS < 0.35 * lit)
    f = img.astype(np.float32)
    f[edge] *= 0.6
    f[mid] *= 0.86
    f[hi] = f[hi] * 1.22 + 6
    img[:] = np.clip(f, 0, 255).astype(np.uint8)


def plates(img, m, U, V, step, ramp_dark):
    """belly plates: wide bands across the belly, each lighter at its front edge, a dark seam behind it"""
    if not m.any():
        return
    fu = (U / step) % 1.0
    f = img.astype(np.float32)
    seam = m & (fu > 0.86)
    front = m & (fu < 0.22) & (BS < 0.7)
    f[seam] = f[seam] * 0.55
    f[front] = f[front] * 1.15 + 4
    img[:] = np.clip(f, 0, 255).astype(np.uint8)


def membrane(img, m, bones, ramp, L):
    """wing skin: lighter and thinner near the finger bones, darker and sagging between them, with fold lines"""
    from scipy.ndimage import distance_transform_edt
    if not m.any():
        return
    kit.paint(img, m, ramp, light=L, R=14, outline=False, lz=0.5)
    d = distance_transform_edt(~bones)
    f = img.astype(np.float32)
    k = np.clip(d / 18, 0, 1)
    f[m] *= (1.25 - 0.6 * k[m])[:, None]
    folds = m & (np.abs(np.sin(d * 0.42)) < 0.14) & (d > 5) & (BS < 0.7)
    f[folds] *= 0.72
    veins = m & (np.abs(np.sin(d * 0.42 + 1.6)) < 0.07) & (d > 7)
    f[veins] = f[veins] * 1.2 + 6
    img[:] = np.clip(f, 0, 255).astype(np.uint8)
HORN = [(16, 12, 12), (40, 32, 28), (80, 64, 50), (130, 108, 82), (184, 158, 118)]
INK_ = (12, 7, 9)


def masks(P):
    M = {}
    mf, bf, _ = wing_shapes(P['far_wing'])
    M['far_memb'], M['far_bones'] = raster(mf), raster(bf)
    M['far_leg'] = raster(sweep([A(p, float) for p in P['far_leg']], [16, 11, 7, 5], 6))
    M['body'] = raster(P['body'])
    M['belly'] = raster(P['belly']) & M['body']
    sp = []
    for i, c in enumerate(P['spines']):                 # a ridge of spines along the back, biggest at the shoulders
        a, b = P['spine'][i + 1], P['spine'][i + 2]
        d = (b - a) / (np.linalg.norm(b - a) + 1e-9)
        n = A([d[1], -d[0]])
        if n[1] > 0:
            n = -n
        w = P['widths'][i + 1] * 0.5
        h = 5 + 5 * np.sin(np.pi * (i + 1) / 8)
        sp.append(np.asarray([c + n * (w * 0.45) - d * 5, c + n * (w * 0.45 + h + 4) + d * 3, c + n * (w * 0.45) + d * 6]))
    M['spines'] = raster(sp)
    hd = P['hind']
    M['thigh'] = raster(hd['thigh'])
    M['hind'] = raster(sweep([A(p, float) for p in hd['leg']], [12, 8, 6], 6))
    claws = []
    for foot, ang in ((A(hd['foot'], float), np.pi * 0.95), (A(P['fore'][-1], float), np.pi * 1.05), (A(P['far_leg'][-1], float), np.pi)):
        for k in (-0.45, 0, 0.45):
            a = ang + k
            claws += sweep([foot, foot + A([np.cos(a), np.sin(a)]) * 7 + A([0, 1.5]), foot + A([np.cos(a), np.sin(a)]) * 10], [2.4, 1.4, 0], 4)
    M['claws'] = raster(claws)
    M['fore'] = raster(sweep([A(p, float) for p in P['fore']], [14, 9, 6], 6))
    h = P['head']
    M['jaw'] = raster([np.asarray(h['jaw'])])
    M['inside'] = raster([np.asarray(h['inside'])]) & ~M['jaw']
    M['skull'] = raster([np.asarray(h['skull'])])
    M['horn'] = raster(sweep(h['horn'], [7, 6, 4.5, 3, 0.6], 6))
    M['hspines'] = raster(sum((sweep(f, [3.0, 2.0, 0.3], 4) for f in h['frill']), []))
    mn, bn, _ = wing_shapes(P['near_wing'])
    M['memb'], M['bones'] = raster(mn), raster(bn)
    M['memb_holes'] = holes(M['memb'], 5)
    M['far_holes'] = holes(M['far_memb'], 6)
    return M


def rim_from(img, m, sky_img, k=1.15, width=2):
    """the edge of a dark shape takes the colour of the bright sky right behind it"""
    out = ~m
    for w in range(1, width + 1):
        edge = m.copy()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            edge &= np.roll(m, (dy * w, dx * w), (0, 1))
        e = m & ~edge
        best = np.zeros(img.shape, np.float32)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb = np.roll(out, (-dy * w, -dx * w), (0, 1))
            col = np.roll(sky_img, (-dy * w, -dx * w), (0, 1)).astype(np.float32)
            best = np.where((nb & (col.sum(-1) > best.sum(-1)))[..., None], col, best)
        sel = e & (best.sum(-1) > 90)
        if w > 1:
            sel &= BS < 0.5
        img[sel] = np.clip(best[sel] * (k if w == 1 else 0.6), 0, 255).astype(np.uint8)
        m = edge


def spear(img, wound, top=A([470.0, -30.0])):
    d = top - wound
    core = raster(sweep([wound - d * 0.04, top], [3.4, 2.4], 4))
    halo = raster(sweep([wound - d * 0.04, top], [11, 9], 4))
    hz = halo & ~core & (BS < 0.45)
    img[hz] = np.clip(img[hz].astype(np.float32) * 0.5 + A([255, 210, 130]) * 0.5, 0, 255).astype(np.uint8)
    img[core] = (255, 236, 170)
    img[raster(sweep([wound - d * 0.04, top], [1.2, 1.0], 4))] = (255, 252, 236)


CRACKS = [[(0, 0), (-8, -4), (-15, -3), (-22, -8)], [(0, 0), (6, -9), (9, -16)], [(0, 0), (10, 4), (19, 3), (27, 8)],
          [(0, 0), (-5, 8), (-12, 11)], [(0, 0), (-12, 2), (-20, 7), (-30, 6)]]


def wound_cracks(img, wound, body):
    for c in CRACKS:
        pts = [wound + A(p, float) for p in c]
        m = raster(sweep(pts, [1.6, 1.2, 0.9, 0.6][:len(pts)], 3)) & body
        img[m] = (236, 120, 48)
        img[m & (BS < 0.4)] = (255, 190, 100)
    for r, col in ((4, (255, 150, 70)), (2, (255, 230, 170))):
        img[raster(ellipse(wound, r, r * 0.8)) & body] = col


def eye(img, p, s=1.0):
    img[raster(ellipse(p, 2.6 * s, 1.1 * s, -0.15))] = (255, 150, 60)
    img[raster(ellipse(p + A([0.4, 0]) * s, 1.0 * s, 0.9 * s))] = (255, 236, 170)
    kit.glow(img, p[0], p[1], 10 * s, (255, 140, 60), 0.8)


def founders(img, xs=(118, 132, 146), s=0.15, y=GROUND):
    import body as B
    import figures as F
    for x, who, J in zip(xs, ('water', 'sword', 'north'), (F.pose_calm(), F.pose_stance(), F.pose_sheathe())):
        B.draw(img, J, Xf(s, x, y - 100 * s), B.costume(who), light=(0.8, -0.3), rim_col=(255, 196, 120), rim_side=(1, 0), dim=0.35)


from kit import Xf  # noqa: E402


def embers(img, n=60, seed=3, box=(0, BAR, W, GROUND)):
    r = np.random.default_rng(seed)
    for _ in range(n):
        x, y = int(r.uniform(box[0], box[2])), int(r.uniform(box[1], box[3]))
        img[y, x] = (255, 200, 110) if r.random() < 0.4 else (220, 110, 50)


ORDER = ['far_memb', 'far_bones', 'far_leg', 'body', 'spines', 'thigh', 'hind', 'claws', 'jaw', 'skull', 'horn', 'hspines', 'fore',
         'memb', 'bones']


def sketch_A():
    """silhouette against the fire: almost black, but the scales still catch the glow behind"""
    bg = sky(glow_x=320, glow_y=176, rx=300, ry=170)
    ridges(bg)
    img = bg.copy()
    P = dragon_parts()
    M = masks(P)
    textured(img, bg, P, M, (0.7, -0.5), ramp_k=0.42, rim_w=2, rim_k=1.15)
    wound_cracks(img, P['wound'], M['body'])
    eye(img, P['head']['eye'])
    spear(img, P['wound'])
    founders(img)
    embers(img)
    return img


def textured(img, bg, P, M, L, ramp_k=1.0, rim_w=1, rim_k=1.0):
    """the dragon painted part by part with a real surface: scales along the body, plates on the belly, skin on the wings"""
    U, V = along(P['spine'], (H, W))
    SU, SV = XX * 0.8 + YY * 0.6, YY * 0.8 - XX * 0.6          # screen lattice, tilted, for limbs and head
    dim = lambda r: [tuple(int(c * ramp_k) for c in t) for t in r]
    union = np.zeros((H, W), bool)
    for k in ORDER:
        m = M[k]
        if not m.any():
            continue
        if k in ('far_memb', 'memb'):
            hole = M['memb_holes' if k == 'memb' else 'far_holes']
            bones = M['bones' if k == 'memb' else 'far_bones']
            membrane(img, m, bones, dim(MEMB if k == 'memb' else MEMB[:4]), L)
            img[hole] = bg[hole]
            union |= m & ~hole
            continue
        horny = k in ('horn', 'claws', 'spines', 'hspines')
        rmp = dim(HORN if horny else SCALE)
        if k.startswith('far'):
            rmp = [tuple(int(c * 0.55) for c in t) for t in rmp]
        kit.paint(img, m, rmp, light=L, R=9 if k == 'body' else 4, lz=0.5)
        union |= m
        if horny:                                    # growth rings on horn and claws
            ring = m & (np.abs(np.sin((XX + YY) * 0.7)) < 0.18) & (BS < 0.5)
            img[ring] = (img[ring] * 0.8).astype(np.uint8)
        elif k == 'body':
            scales(img, m & ~M['belly'], U, V, 7.0)
            b = M['belly']
            kit.paint(img, b, dim(BELLY), light=L, R=6, outline=False, lz=0.5)
            plates(img, b, U, V, 7.5, BELLY[0])
        elif k in ('skull', 'jaw'):
            scales(img, m, SU, SV, 3.6, 0.8)
        else:
            scales(img, m, SU, SV, 4.6)
    img[M['inside']] = (170, 54, 26)
    img[M['inside'] & (BS < 0.5)] = (236, 120, 48)
    h = P['head']
    br = raster([np.asarray(h['brow'])])
    img[br & M['skull']] = (img[br & M['skull']] * 0.55).astype(np.uint8)
    img[raster(ellipse(h['nostril'], 2.2 * h['s'] / 1.25, 1.0, -0.2))] = (8, 4, 8)
    for i in range(7):                               # teeth along the lip: uneven, off-white, darker at the root
        top = h['o'] + A([-8 - i * 5.6, 7.2]) * h['s']
        ln = (2.0 + (i * 5 % 3) * 0.9) * h['s']
        t = raster([np.asarray([top - A([1.1, 0]) * h['s'], top + A([0.2, ln / h['s']]) * h['s'], top + A([1.1, 0]) * h['s']])])
        img[t] = (206, 188, 150)
        img[t & (YY < top[1] + 1.5)] = (120, 100, 80)
    rim_from(img, union, bg, k=rim_k, width=rim_w)
    return union


def sketch_C():
    """the same pose, lit from the fire below and in front, with scales, plates and skin"""
    bg = sky(glow_x=330)
    ridges(bg)
    img = bg.copy()
    P = dragon_parts()
    M = masks(P)
    textured(img, bg, P, M, (-0.45, 0.8))
    wound_cracks(img, P['wound'], M['body'])
    eye(img, P['head']['eye'])
    spear(img, P['wound'])
    founders(img)
    embers(img)
    return img


def sketch_B():
    """the head alone, huge, coming out of the smoke; one of the three below it"""
    bg = sky(glow_x=200, glow_y=GROUND + 20, cols=[(8, 6, 10), (16, 9, 14), (28, 12, 16), (48, 18, 20), (80, 28, 24),
                                                  (124, 46, 30), (176, 80, 42), (220, 130, 66)])
    land(bg, lambda x: GROUND + 2 * np.sin(x * 0.05), [(8, 5, 8), (12, 7, 10), (20, 10, 12), (70, 30, 22)])
    img = bg.copy()
    o, s = A([392.0, 112.0]), 3.4
    h = head_pts(o, s, jaw=0.22)
    nspine = [o + A([0, 6]), o + A([40, 34]), o + A([70, 90]), o + A([90, 160])]
    nw = [56, 70, 84, 96]
    neck = raster(sweep(nspine, nw, 8))
    jaw = raster([np.asarray(h['jaw'])])
    skull = raster([np.asarray(h['skull'])])
    horn = raster(sweep(h['horn'], [18, 15, 11, 7, 1.5], 8))
    frill = raster(sum((sweep(f, [8, 5, 0.8], 5) for f in h['frill']), []))
    inside = raster([np.asarray(h['inside'])]) & ~jaw
    L = (-0.6, 0.75)
    U, V = along(nspine, (H, W))
    SU, SV = XX * 0.85 + YY * 0.5, YY * 0.85 - XX * 0.5
    kit.paint(img, neck, SCALE, light=L, R=22, lz=0.5)
    throat = neck & (V < -9)
    kit.paint(img, throat, BELLY, light=L, R=10, outline=False, lz=0.5)
    scales(img, neck & ~throat, U, V, 13.0)
    plates(img, throat, U, V, 14.0, BELLY[0])
    nsp = []
    for i in range(5):                                   # spines down the back of the neck
        c = o + A([14 + i * 16, 18 + i * 22])
        nsp.append(np.asarray([c + A([-6, -2]), c + A([6, -18 + i]), c + A([8, 2])]))
    for m in (raster(nsp), frill):
        kit.paint(img, m, HORN, light=L, R=3, lz=0.5)
        ring = m & (np.abs(np.sin((XX + YY) * 0.5)) < 0.2) & (BS < 0.5)
        img[ring] = (img[ring] * 0.8).astype(np.uint8)
    img[inside] = (170, 54, 26)
    img[inside & (BS < 0.55)] = (236, 120, 48)
    kit.paint(img, jaw, SCALE, light=L, R=10, lz=0.5)
    scales(img, jaw, SU, SV, 8.0, 0.9)
    kit.paint(img, skull, SCALE, light=L, R=12, lz=0.5)
    scales(img, skull, SU, SV, 8.0, 0.9)
    kit.paint(img, horn, HORN, light=L, R=5, lz=0.5)
    ring = horn & (np.abs(np.sin((XX * 0.4 + YY) * 0.5)) < 0.16)
    img[ring] = (img[ring] * 0.78).astype(np.uint8)
    for i in range(7):                                   # teeth, uneven, darker at the root
        top = o + A([-8 - i * 5.2, 3.2 + i * 0.1]) * s
        ln = (2.0 + (i * 5 % 3) * 0.9) * s
        t = raster([np.asarray([top - A([1.1 * s, 0]), top + A([0.2 * s, ln]), top + A([1.1 * s, 0])])]) & (inside | skull)
        img[t] = (206, 188, 150)
        img[t & (XX > top[0])] = (150, 130, 104)
        img[t & (YY < top[1] + 3)] = (110, 90, 72)
    br = raster([np.asarray(h['brow'])])
    img[br & skull] = (img[br & skull] * 0.5).astype(np.uint8)
    img[raster(ellipse(h['nostril'], 2.0 * s, 0.9 * s, -0.2))] = (8, 4, 6)
    rim_from(img, neck | jaw | skull | horn | frill, bg, k=1.0, width=2)
    eye(img, h['eye'], 2.2)
    import body as B
    import figures as F
    J = F.pose_stance()
    J['head'] = tuple(A(J['head'], float) + A([0, -2]))
    B.draw(img, J, Xf(0.42, 92, GROUND - 42), B.costume('sword'), light=(0.8, -0.2), rim_col=(255, 196, 120), rim_side=(1, 0), dim=0.6)
    embers(img, 80, 9)
    return img


def main():
    out = os.path.join(kit.OUT)
    ims = []
    for name, fn in (('A', sketch_A), ('B', sketch_B), ('C', sketch_C)):
        img = fn()
        kit.bars(img)
        im = Image.fromarray(img).resize((W * 4, H * 4), Image.NEAREST)
        im.save(os.path.join(out, 'dragon_sketch_%s.png' % name))
        ims.append(Image.fromarray(img).resize((W * 2, H * 2), Image.NEAREST))
    sheet = Image.new('RGB', (W * 2, H * 2 * 3 + 12), (255, 0, 255))
    for i, im in enumerate(ims):
        sheet.paste(im, (0, i * (H * 2 + 6)))
    sheet.save(os.path.join(out, 'dragon_sketches.png'))


if __name__ == '__main__':
    main()
