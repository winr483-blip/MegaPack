"""Ink on smoked parchment, 320 x 180 art pixels: the paper, a falling drop, its splash, the blot creeping along the
fibres, and a picture soaking up out of the spot."""
import numpy as np
from PIL import Image, ImageDraw

W, H = 320, 180
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0
B = np.tile(BAYER, (H // 4, W // 4))
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.uint8)


INK, INK2, INK3 = rgb('#080605'), rgb('#120c08'), rgb('#1e140d')
GOLD_HI, GOLD, GOLD_LO = rgb('#e6c77e'), rgb('#b48a44'), rgb('#6e5226')
CIN, CIN_HI, CIN_LO, CIN_DK = rgb('#c2341f'), rgb('#f0663f'), rgb('#7a1d10'), rgb('#3d100a')
PAPER = [rgb(c) for c in ('#1c120a', '#2a1c10', '#382616', '#46311c', '#553d23', '#64492b', '#735634', '#81633d')]


def noise(cell, seed, w=W, h=H, sx=1.0):
    """value noise; sx > 1 stretches it sideways (paper fibres)"""
    rng = np.random.default_rng(seed)
    gw, gh = int(w / (cell * sx)) + 4, int(h / cell) + 4
    g = Image.fromarray(rng.random((gh, gw)).astype(np.float32))
    im = g.resize((int(gw * cell * sx), int(gh * cell)), Image.BICUBIC)
    return np.clip(np.asarray(im)[:h, :w], 0, 1)


def paper(seed=1, light=(0.5, 0.52)):
    """lamp-lit parchment: mottling, fibres, a few old rings, scorched rim"""
    cx, cy = W * light[0], H * light[1]
    r = np.sqrt(((XX - cx) / (W * 0.66)) ** 2 + ((YY - cy) / (H * 0.82)) ** 2)
    f = 0.98 - 0.80 * r ** 1.5
    f += (noise(38, seed) - 0.5) * 0.30 + (noise(11, seed + 1) - 0.5) * 0.16 + (noise(3, seed + 2) - 0.5) * 0.09
    rng = np.random.default_rng(seed + 3)
    for _ in range(4):
        x, y, rad = rng.uniform(20, W - 20), rng.uniform(20, H - 20), rng.uniform(9, 24)
        d = np.sqrt((XX - x) ** 2 + (YY - y) ** 2) + (noise(7, seed + 4) - 0.5) * 8
        f -= np.where(np.abs(d - rad) < 1.2, 0.09, 0.0) + np.where(d < rad, 0.025, 0.0)
    edge = np.minimum(np.minimum(XX, W - 1 - XX), np.minimum(YY, H - 1 - YY))
    edge = edge + (noise(21, seed + 5) - 0.5) * 9 + (noise(4, seed + 6) - 0.5) * 5
    f -= np.clip((18 - edge) / 18, 0, 1) ** 1.6 * 0.85
    n = len(PAPER)
    v = np.clip(f, 0, 1) * (n - 1)
    idx = np.floor(v).astype(int)
    idx += ((v - idx - 0.3) / 0.4 > B)
    out = np.array(PAPER, np.uint8)[np.clip(idx, 0, n - 1)]
    out = out.astype(np.int16)
    for _ in range(420):
        x, y, length = int(rng.integers(0, W - 12)), int(rng.integers(0, H)), int(rng.integers(3, 11))
        out[y, x:x + length] += 9 if rng.random() < 0.62 else -9
    return np.clip(out, 0, 255).astype(np.uint8)


def field(cx, cy, seed, rough=1.0):
    """for every pixel: how far the ink has to travel from the drop to reach it (ragged, creeping along fibres)"""
    wx = (noise(24, seed) - 0.5) * 24 + (noise(8, seed + 1) - 0.5) * 10 + (noise(3, seed + 2) - 0.5) * 4
    wy = (noise(24, seed + 3) - 0.5) * 24 + (noise(8, seed + 4) - 0.5) * 10 + (noise(3, seed + 5) - 0.5) * 4
    d = np.sqrt((XX + wx * rough - cx) ** 2 + (YY + wy * rough - cy) ** 2)
    streak = noise(2, seed + 6, sx=7.0)
    d -= np.clip(streak - 0.60, 0, 1) * 42 * rough * np.clip(d / 24, 0, 1)
    return np.maximum(d, 0)


def blot(img, d, radius, dark=INK, mid=INK2, halo=INK3, seed=0, wet=0.0):
    """paint the spot as it stands at `radius`; wet > 0 adds the shine of fresh ink"""
    if radius <= 0:
        return
    inside = d < radius
    mottle = noise(9, seed + 11) + (noise(3, seed + 12) - 0.5) * 0.4
    img[inside] = dark
    img[inside & (d < radius - 4) & (mottle + (B - 0.5) * 0.3 > 0.62)] = mid
    img[inside & (d < radius - 9) & (mottle < 0.26) & (B < 0.5)] = mid
    img[(d >= radius) & (d < radius + 3) & (B < 0.62)] = halo
    img[(d >= radius + 3) & (d < radius + 8) & (B < 0.22)] = halo
    if wet > 0:
        shine = inside & (d > radius * 0.55) & (d < radius * 0.72) & (noise(5, seed + 13) > 0.70)
        shine &= (XX - YY * 0.2) < np.mean(XX[inside]) if inside.any() else False
        img[shine & (B < wet * 0.55)] = GOLD_LO


def splash(img, cx, cy, f, seed, colour=INK, count=26, reach=1.0):
    """thrown droplets: they fly out in the first frames and stay where they land"""
    if f < 0:
        return
    rng = np.random.default_rng(seed + 100)
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    c = tuple(int(v) for v in colour)
    for i in range(count):
        a = rng.uniform(0, 6.283)
        dist = rng.uniform(14, 52) * reach
        size = float(rng.choice([1, 1, 1, 2, 2, 3]))
        t = min(1.0, f / (3.0 + dist / 14))
        x, y = cx + np.cos(a) * dist * t, cy + np.sin(a) * dist * t * 0.8
        d.ellipse((x - size, y - size, x + size - 0.5, y + size - 0.5), fill=c)
        if size > 1:
            tail = 3 + size * 2 if t < 1 else size + 2
            d.line([(x, y), (x - np.cos(a) * tail, y - np.sin(a) * tail * 0.8)], fill=c, width=1)
    if f < 4:                       # the crown, for a blink
        for i in range(11):
            a = i / 11 * 6.283 + rng.uniform(-0.2, 0.2)
            r0, r1 = 5 + f * 5, 13 + f * 7 + rng.uniform(0, 6)
            p = [(cx + np.cos(a - 0.12) * r0, cy + np.sin(a - 0.12) * r0 * 0.7),
                 (cx + np.cos(a) * r1, cy + np.sin(a) * r1 * 0.7 - (4 - f)),
                 (cx + np.cos(a + 0.12) * r0, cy + np.sin(a + 0.12) * r0 * 0.7)]
            d.polygon(p, fill=c)
    img[:] = np.asarray(im)


def drop(img, cx, cy, t, size=4.0, body=INK, shine=GOLD_HI, rim=GOLD_LO, start=-26):
    """a heavy bead falling onto the sheet (t 0..1), its shadow closing under it"""
    y = start + (cy - start) * t * t
    shade = (((XX - cx) / (3 + size * (1.9 - t))) ** 2 + ((YY - cy - 1) / (1.5 + size * 0.5 * (1.6 - t))) ** 2) < 1
    img[shade & (B < 0.18 + 0.5 * t)] = INK
    stretch = 2.2 + 3.4 * t
    head = ((XX - cx) / size) ** 2 + ((YY - y) / (size * 1.15)) ** 2 <= 1
    up = y - YY
    tail = (up > 0) & (up < size * stretch) & (np.abs(XX - cx) < size * 0.96 * np.clip(1 - up / (size * stretch), 0, 1) ** 0.9)
    m = head | tail
    edge = np.zeros_like(m)
    edge[1:-1, 1:-1] = m[1:-1, 1:-1] & ~(m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:])
    img[m] = body
    img[edge & ((XX - cx) + (YY - y) * 0.7 > 0)] = rim
    glint = ((XX - (cx - size * 0.42)) / (size * 0.24)) ** 2 + ((YY - (y - size * 0.2)) / (size * 0.5)) ** 2 <= 1
    img[glint & m] = shine
    for k in range(3):              # two beads that follow it
        by = y - size * stretch - 5 - k * 7
        if 0 <= by < H - 2 and k < 2:
            img[int(by):int(by) + 2, int(cx):int(cx) + 2 - k] = body


def develop(img, pic, d, reach, lag=34.0):
    """the picture soaks up out of the spot: first its dark shape, then the colours, with a glint on the gold"""
    a = np.asarray(pic)
    here = a[..., 3] > 0
    shape = here & (d + (B - 0.5) * 10 < reach)
    colour = here & (d + (B - 0.5) * 6 < reach - lag)
    img[shape] = INK
    img[colour] = a[..., :3][colour]
    gilt = colour & (d > reach - lag - 9) & (a[..., 0] > 150) & (a[..., 1] > 110)
    img[gilt] = GOLD_HI
