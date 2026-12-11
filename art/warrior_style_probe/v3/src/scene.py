"""Shared scene pieces: backgrounds, ground, light discs, slashes, sparks, speed lines, frames."""
import numpy as np
from lib import (Canvas, Xf, sweep, blob, poly, circle, ellipse, ring, value_noise, quantize, dither, shift, erode,
                 dilate, render_figure, catmull, BAYER)

A = np.array


def grid(cv):
    return np.mgrid[0:cv.H, 0:cv.W]


def background(cv, P, seed, disc=None, glow=0.0, dark_top=True):
    H, W = cv.H, cv.W
    yy, xx = grid(cv)
    n = value_noise(W, H, 26, seed)
    if P['name'] == 'basalt':
        f = 0.10 + 0.50 * (yy / H) + (n - 0.5) * 0.40
        cols = P['bg'][0:5]
    else:
        cx, cy = W / 2, H * 0.55
        v = np.sqrt(((xx - cx) / (W * 0.62)) ** 2 + ((yy - cy) / (H * 0.75)) ** 2)
        f = 0.95 - 0.75 * v + (n - 0.5) * 0.55
        cols = P['bg'][0:6]
    if disc is not None:
        dx, dy, r = disc
        d = np.sqrt((xx - dx) ** 2 + (yy - dy) ** 2)
        f = f + np.clip(1 - (d - r) / (r * 1.6), 0, 1) * (0.18 + glow)
    cv.img[:] = quantize(f, cols, band=0.5)
    if P['name'] == 'parch':
        # paper fibres: faint long horizontal strokes
        rng = np.random.default_rng(seed + 7)
        for _ in range(int(W * H / 900)):
            x, y = rng.integers(0, W), rng.integers(0, H)
            L = rng.integers(4, 14)
            base = cv.img[y, max(0, x):min(W, x + L)].astype(int)
            cv.img[y, max(0, x):min(W, x + L)] = np.clip(base + (10 if rng.random() < 0.6 else -8), 0, 255)
    if disc is not None:
        draw_disc(cv, P, *disc)


def draw_disc(cv, P, x, y, r):
    yy, xx = grid(cv)
    d = np.sqrt((xx - x + 0.5) ** 2 + (yy - y + 0.5) ** 2)
    inside = d < r
    if P['name'] == 'basalt':
        # carved gilt moon: dark face with dithered gold toward the lit rim, two engraved rings
        t = np.clip((d / r), 0, 1)
        cv.put(inside, P['bg'][5])
        cv.put(dither(inside & (t < 0.5), 0.25), P['gold_dk'])
        cv.put(dither(inside & (t > 0.55), 0.5), P['gold_dk'])
        cv.put(inside & (t > 0.80), P['gold_dk'])
        cv.put(dither(inside & (t > 0.86), 0.5), P['gold_lo'])
        cv.put((d >= r - 1) & (d < r), P['gold'])
        cv.put((d >= r + 2) & (d < r + 3), P['gold_lo'])
        cv.put(dither((d >= r * 0.62) & (d < r * 0.62 + 1), 0.75), P['gold_dk'])
    else:
        # aged-gold sun brushed onto the paper
        t = np.clip(d / r, 0, 1)
        cv.put(inside, P['gold_lo'])
        cv.put(dither(inside & (t < 0.7), 0.5), P['gold'])
        cv.put(inside & (t < 0.45), P['gold'])
        cv.put(dither(inside & (t > 0.9), 0.5), P['gold_dk'])


def ridge(cv, P, pts, col, base_y=None):
    """far crag silhouette, hand-placed points"""
    C = catmull(pts, 6)
    base_y = base_y or cv.H + 2
    pl = np.concatenate([C, [[C[-1][0], base_y], [C[0][0], base_y]]])
    m = cv.mask([pl])
    cv.put(m, col)
    return m


def ground(cv, P, y0, y1=None, seed=3, xr=None):
    """ground band; y1 lets it tilt (left y0, right y1)"""
    W, H = cv.W, cv.H
    y1 = y0 if y1 is None else y1
    yy, xx = grid(cv)
    gy = y0 + (y1 - y0) * xx / W
    rng = np.random.default_rng(seed)
    if P['name'] == 'basalt':
        m = yy >= gy
        n = value_noise(W, H, 10, seed)
        cv.img[m] = quantize(0.15 + (yy - gy) / 60 + (n - 0.5) * 0.5, P['bg'][0:4], band=0.5)[m]
        top = m & ~shift(m, 0, -1)
        cv.put(top, P['gold'])
        cv.put(shift(top, 0, -1) & m, P['gold_lo'])
        # engraved cracks
        for _ in range(int(W / 18)):
            x = rng.uniform(0, W)
            pts = [(x, gy[0, int(min(W - 1, x))] + 2)]
            for k in range(4):
                pts.append((pts[-1][0] + rng.uniform(-5, 5), pts[-1][1] + rng.uniform(2, 6)))
            cv.put(cv.line_mask(pts, 0.8) & m & ~top, P['bg'][0])
    else:
        # dry-brush ink band, ragged top edge
        n = value_noise(W, H, 5, seed)
        edge = gy - 1.5 + (n - 0.5) * 5
        m = yy >= edge
        cv.put(m, P['ink'])
        streak = value_noise(W, H, 3, seed + 1)
        cv.put(m & (yy < edge + 5) & (streak > 0.72), P['bg'][2])
        cv.put(dither(m & (yy < edge + 2) & (streak > 0.6), 0.5), P['bg'][3])
    return m


def ground_shadow(cv, P, x, y, rx, ry=2.0):
    m = cv.mask(ellipse((x, y), rx, ry))
    cv.put(m, P['body'] if P['name'] == 'parch' else P['bg'][0])


def frame_border(cv, P):
    W, H = cv.W, cv.H
    m = np.zeros((H, W), bool)
    m[0, :] = m[-1, :] = True
    m[:, 0] = m[:, -1] = True
    cv.put(m, P['gold_lo'])
    m2 = np.zeros((H, W), bool)
    m2[2, 2:-2] = m2[-3, 2:-2] = True
    m2[2:-2, 2] = m2[2:-2, -3] = True
    cv.put(m2, P['gold'])
    cv.put(np.pad(np.ones((H - 2, W - 2), bool), 1) & ~np.pad(np.ones((H - 4, W - 4), bool), 2) & ~m, P['body'])
    for cx, cy in ((0, 0), (W - 6, 0), (0, H - 6), (W - 6, H - 6)):
        cv.img[cy:cy + 6, cx:cx + 6] = P['gold']
        cv.img[cy + 1:cy + 5, cx + 1:cx + 5] = P['gold_lo']
        cv.img[cy + 2:cy + 4, cx + 2:cx + 4] = P['gold_hi']


def speed_lines(cv, P, n, seed, box, ang=0.0, cols=None, lmin=10, lmax=40, clip=None):
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = box
    u = A([np.cos(ang), np.sin(ang)])
    cols = cols or [P['rim2'], P['gold_lo'], P['rim']]
    for i in range(n):
        p = A([rng.uniform(x0, x1), rng.uniform(y0, y1)])
        L = rng.uniform(lmin, lmax)
        w = rng.choice([0.8, 1.0, 1.4])
        m = cv.mask(sweep([p, p + u * L * 0.5, p + u * L], [0, w, 0], 6, (False, False)), 0.3)
        if clip is not None:
            m &= clip
        cv.put(m, cols[i % len(cols)])


def slash(cv, P, pts, width=4.5, halo=True):
    """the decisive cut: white-gold core, cinnabar body, dithered ember halo"""
    k = len(pts)
    prof = [0.0] + [1.0] * (k - 2) + [0.0]
    if halo:
        hm = cv.mask(sweep(pts, [w * (width + 7) for w in prof], 16, (False, False)))
        cv.put(dither(hm, 0.45), P['cin_lo'])
    m1 = cv.mask(sweep(pts, [w * (width + 2.5) for w in prof], 16, (False, False)), 0.4)
    cv.put(m1, P['cin'])
    m2 = cv.mask(sweep(pts, [w * width * 0.7 for w in prof], 16, (False, False)), 0.4)
    cv.put(m2, P['cin_hi'])
    m3 = cv.mask(sweep(pts, [w * max(1.0, width * 0.28) for w in prof], 16, (False, False)), 0.35)
    cv.put(m3, P['gold_hi'])
    return m1


def sparks(cv, P, origin, n, seed, spread=(0, 2 * np.pi), r=(4, 18), cols=None):
    rng = np.random.default_rng(seed)
    cols = cols or [P['gold_hi'], P['cin_hi'], P['gold'], P['cin']]
    o = A(origin, float)
    for i in range(n):
        a = rng.uniform(*spread)
        u = A([np.cos(a), np.sin(a)])
        d0 = rng.uniform(1, r[0])
        L = rng.uniform(r[0], r[1])
        p0 = o + u * d0
        p1 = p0 + u * L + A([0, L * L * 0.004])
        m = cv.mask(sweep([p0, (p0 + p1) / 2, p1], [rng.uniform(1.0, 1.8), 1.0, 0], 6, (False, False)), 0.3)
        cv.put(m, cols[i % len(cols)])
        if rng.random() < 0.5:
            q = (p1 + u * rng.uniform(2, 5)).astype(int)
            if 0 <= q[0] < cv.W and 0 <= q[1] < cv.H:
                cv.img[q[1], q[0]] = cols[(i + 1) % len(cols)]


def half_plane(cv, a, b, upper=True):
    """mask of pixels on one side of the line a->b (upper = smaller y side)"""
    yy, xx = grid(cv)
    a, b = A(a, float), A(b, float)
    cross = (b[0] - a[0]) * (yy + 0.5 - a[1]) - (b[1] - a[1]) * (xx + 0.5 - a[0])
    s = (b[0] - a[0]) * (-1e6)  # sign for a point far above the line
    return (cross * np.sign(s) > 0) if upper else (cross * np.sign(s) <= 0)
