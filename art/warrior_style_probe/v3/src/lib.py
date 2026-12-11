"""Pixel-art toolkit for the warrior style probe v3.

Shapes are authored as smooth splines (sweeps with a width profile, closed blobs) in
local units, rasterised 4x supersampled and thresholded to hard art pixels.  Nothing is
anti-aliased in the final art grid; the sheet is upscaled point-sampled.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

SS = 4
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.uint8)


# ----------------------------------------------------------------- geometry
def catmull(pts, n=10, closed=False):
    P = [np.asarray(p, float) for p in pts]
    if closed:
        ext = [P[-1]] + P + [P[0], P[1]]
        segs = len(P)
    else:
        ext = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
        segs = len(P) - 1
    out = []
    for i in range(segs):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(P[-1])
    return np.array(out)


def sweep(pts, widths, n=12, caps=(True, True)):
    """Tapered stroke along a smooth centre line. widths: one per control point."""
    C = catmull(pts, n)
    m = len(pts)
    u = np.linspace(0, m - 1, len(C))
    w = np.interp(u, np.arange(m), widths)
    d = np.gradient(C, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    L = C + nrm * w[:, None] / 2
    R = C - nrm * w[:, None] / 2
    polys = [np.concatenate([L, R[::-1]])]
    for end, flag in ((0, caps[0]), (-1, caps[1])):
        if flag and w[end] > 0.6:
            polys.append(circle(C[end], w[end] / 2))
    return polys


def blob(pts, n=10):
    return [catmull(pts, n, closed=True)]


def poly(pts):
    return [np.asarray(pts, float)]


def circle(c, r, n=40):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 1)


def ellipse(c, rx, ry, rot=0.0, n=48):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    x, y = rx * np.cos(a), ry * np.sin(a)
    cr, sr = np.cos(rot), np.sin(rot)
    return [np.stack([c[0] + x * cr - y * sr, c[1] + x * sr + y * cr], 1)]


def ring(c, r0, r1, n=96):
    """annulus as one polygon (outer ccw + inner cw, bridged)"""
    a = np.linspace(0, 2 * np.pi, n + 1)
    o = np.stack([c[0] + r1 * np.cos(a), c[1] + r1 * np.sin(a)], 1)
    i = np.stack([c[0] + r0 * np.cos(a[::-1]), c[1] + r0 * np.sin(a[::-1])], 1)
    return [np.concatenate([o, i])]


class Xf:
    """local units -> art pixels: scale, optional mirror, rotation, offset"""

    def __init__(self, s=1.0, ox=0.0, oy=0.0, flip=False, rot=0.0, pivot=(0, 0)):
        self.s, self.ox, self.oy, self.flip, self.rot, self.pivot = s, ox, oy, flip, rot, np.array(pivot, float)

    def __call__(self, polys):
        out = []
        cr, sr = np.cos(self.rot), np.sin(self.rot)
        for p in polys:
            q = np.asarray(p, float) - self.pivot
            q = np.stack([q[:, 0] * cr - q[:, 1] * sr, q[:, 0] * sr + q[:, 1] * cr], 1) + self.pivot
            x = -q[:, 0] if self.flip else q[:, 0]
            out.append(np.stack([self.ox + x * self.s, self.oy + q[:, 1] * self.s], 1))
        return out

    def pt(self, p):
        return self([np.array([p], float)])[0][0]


# ----------------------------------------------------------------- canvas
def shift(m, dx, dy):
    """value of m at (x+dx, y+dy); outside = False"""
    H, W = m.shape
    out = np.zeros_like(m)
    ys = slice(max(0, -dy), min(H, H - dy))
    xs = slice(max(0, -dx), min(W, W - dx))
    yd = slice(max(0, dy), min(H, H + dy))
    xd = slice(max(0, dx), min(W, W + dx))
    out[ys, xs] = m[yd, xd]
    return out


def erode(m):
    return m & shift(m, 1, 0) & shift(m, -1, 0) & shift(m, 0, 1) & shift(m, 0, -1)


def dilate(m):
    return m | shift(m, 1, 0) | shift(m, -1, 0) | shift(m, 0, 1) | shift(m, 0, -1)


def dither(mask, level, ox=0, oy=0):
    H, W = mask.shape
    b = np.tile(BAYER, (H // 4 + 2, W // 4 + 2))[oy % 4:oy % 4 + H, ox % 4:ox % 4 + W]
    return mask & (b < level)


class Canvas:
    def __init__(self, W, H, bg=(0, 0, 0)):
        self.W, self.H = W, H
        self.img = np.zeros((H, W, 3), np.uint8)
        self.img[:] = bg

    def mask(self, polys, thr=0.5):
        W, H = self.W, self.H
        im = Image.new('L', (W * SS, H * SS), 0)
        d = ImageDraw.Draw(im)
        for p in polys:
            if len(p) >= 3:
                d.polygon([(float(x) * SS, float(y) * SS) for x, y in p], fill=255)
        a = np.asarray(im, np.float32).reshape(H, SS, W, SS).mean(axis=(1, 3)) / 255
        return a >= thr

    def line_mask(self, pts, width=1.0, thr=0.34, n=10):
        """thin continuous stroke"""
        return self.mask(sweep(pts, [width] * len(pts), n), thr)

    def put(self, m, col):
        self.img[m] = col

    def save(self, path, scale=3):
        Image.fromarray(self.img).resize((self.W * scale, self.H * scale), Image.NEAREST).save(path)

    def pil(self, scale=3):
        return Image.fromarray(self.img).resize((self.W * scale, self.H * scale), Image.NEAREST)


# ----------------------------------------------------------------- figure rendering
class Part:
    def __init__(self, polys, role='body', sep=True, thr=0.5, solid=True, hi=False):
        self.polys, self.role, self.sep, self.thr, self.solid, self.hi = polys, role, sep, thr, solid, hi


def render_figure(cv, parts, pal, light=(-1, -1), rim=True, clip=None, sepw=1, inner_tone=True, inner_rim=False, rim2=True, depth=3):
    """Draw parts back-to-front. Where a part overlaps earlier parts its border becomes a gap line
    (negative space) so limbs stay readable inside the silhouette. Returns union mask."""
    H, W = cv.H, cv.W
    acc = np.zeros((H, W), bool)
    owner = np.full((H, W), -1, int)
    gapm = np.zeros((H, W), bool)
    lines = []
    for i, p in enumerate(parts):
        if p.role == 'line' or p.role.startswith('line'):
            lines.append(p)
            continue
        m = cv.mask(p.polys, p.thr)
        if clip is not None:
            m &= clip
        if not m.any():
            continue
        col = pal[p.role] if isinstance(p.role, str) else p.role
        cv.put(m, col)
        gapm &= ~m
        if p.sep and p.solid:
            e = m & ~erode(m)
            nb = dilate(acc & ~m)
            g = e & nb
            if sepw > 1:
                g |= (m & ~erode(erode(m))) & dilate(nb)
            gapm |= g
        if p.solid:
            acc |= m
            owner[m] = i
    body = acc
    if inner_tone and 'body2' in pal:
        dx, dy = light
        near = body & ~shift(body, depth * dx, depth * dy) & ~gapm
        bodyonly = np.isin(owner, [i for i, p in enumerate(parts) if p.role == 'body'])
        cv.put(dither(near & bodyonly, 0.5), pal['body2'])
    cv.put(gapm, pal['gap'])
    if rim:
        dx, dy = light
        r1 = body & ~shift(body, dx, dy)
        r2 = body & ~r1 & ~shift(body, 2 * dx, 2 * dy)
        bodyonly = np.isin(owner, [i for i, p in enumerate(parts) if p.role in ('body', 'cloth', 'sleeve')])
        cv.put(r1 & bodyonly, pal['rim'])
        if rim2:
            cv.put(dither(r2 & bodyonly & ~gapm, 0.5), pal['rim2'])
        # parts in front catch light along their overlap edge as well
        hid = [i for i, p in enumerate(parts) if getattr(p, 'hi', False)]
        if hid:
            inr = np.isin(owner, hid) & ~gapm & shift(gapm, dx, dy) & ~r1
            cv.put(inr, pal['rim'])
        if inner_rim:
            inr = body & ~gapm & shift(gapm, dx, dy) & ~r1 & bodyonly
            cv.put(inr, pal['rim2'])
    inner = erode(body)
    for p in lines:
        m = cv.mask(p.polys, p.thr) & inner
        role = 'gap' if p.role == 'line' else p.role[5:]
        cv.put(m, pal[role])
    return body


# ----------------------------------------------------------------- textures
def value_noise(W, H, cell, seed, octaves=3):
    rng = np.random.default_rng(seed)
    f = np.zeros((H, W), np.float32)
    amp, tot = 1.0, 0.0
    c = cell
    for _ in range(octaves):
        c = max(c, 1.5)
        gw, gh = int(W / c) + 3, int(H / c) + 3
        g = rng.random((gh, gw)).astype(np.float32)
        im = Image.fromarray(g).resize((max(W, int(gw * c)), max(H, int(gh * c))), Image.BICUBIC)
        a = np.asarray(im)[:H, :W]
        f += a * amp
        tot += amp
        amp *= 0.5
        c /= 2
    f /= tot
    f = (f - f.min()) / (f.max() - f.min() + 1e-9)
    return f


def quantize(field, cols, band=0.35, ox=0, oy=0):
    """map 0..1 field onto palette with dithering only near tone borders"""
    H, W = field.shape
    n = len(cols)
    v = np.clip(field, 0, 1) * (n - 1)
    lo = np.floor(v).astype(int)
    fr = v - lo
    t = np.clip((fr - (0.5 - band / 2)) / band, 0, 1)
    b = np.tile(BAYER, (H // 4 + 2, W // 4 + 2))[oy % 4:oy % 4 + H, ox % 4:ox % 4 + W]
    idx = np.clip(lo + (t > b), 0, n - 1)
    out = np.zeros((H, W, 3), np.uint8)
    for i, c in enumerate(cols):
        out[idx == i] = c
    return out


FONT_DIR = 'C:/Windows/Fonts/'


def font(name, size):
    return ImageFont.truetype(FONT_DIR + name, size)


def text_mask(W, H, xy, s, fnt, anchor='la'):
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    d.fontmode = '1'
    d.text(xy, s, font=fnt, fill=255, anchor=anchor)
    return np.asarray(im) > 127
