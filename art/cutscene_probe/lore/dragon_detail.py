"""Detail passes for the dragon body: scales that follow each part's form, soft joins, and the small things
(the god-spear wound, scars, wing claws, veins and tears, the tail blade). Used by dragon_body.py.
The scale shapes are drawn by hand below as tone offsets: '=' two darker, '-' one darker, '+' one lighter, '.' unchanged.
"""
import numpy as np

GLYPHS = {
    'small': ["=--=",
              "-..-",
              ".++."],
    'mid': [".=--=.",
            "-....-",
            ".++++."],
    'big': ["..=--=..",
            ".-....-.",
            "-......-",
            ".+++++.."],
    'plate': ["=----=",
              "-.++.-",
              "-....-",
              ".++++."],
}
OFF = {'=': -2, '-': -1, '+': 1, '.': 0}


def tone_index(img, tones):
    """which ramp step each pixel holds (-1 where it is not the body ramp)"""
    idx = np.full(img.shape[:2], -1, int)
    for i, t in enumerate(tones):
        idx[np.all(img == t, axis=2)] = i
    return idx


def hash2(a, b):
    return ((a * 73856093) ^ (b * 19349663)) % 1000 / 1000.0


def scales(img, m, U, V, half, tones, lit_sign=1, step=(7, 4), skip_lit=0.7, seed=0):
    """scales on a lattice that runs along the part (U) and across it (V). Big on the shadow side, small toward the light;
    none in the darkest tones (lost in shadow) and none on the plates of the lit side."""
    idx = tone_index(img, tones)
    ys, xs = np.nonzero(m)
    if not len(ys):
        return
    su, sv = step
    across = lit_sign * V / np.maximum(half, 1)               # -1 shadow side .. +1 lit side
    row = np.floor(V / sv).astype(int)
    col = np.floor((U + (row % 2) * su / 2) / su).astype(int)
    seen = set()
    for y, x in zip(ys, xs):
        key = (row[y, x], col[y, x])
        if key in seen:
            continue
        seen.add(key)
        a = across[y, x]
        if a > skip_lit or idx[y, x] < 2:
            continue
        if hash2(key[0] + seed, key[1]) < 0.12:              # a few missing or broken scales
            continue
        g = GLYPHS['big'] if a < -0.35 else GLYPHS['mid'] if a < 0.25 else GLYPHS['small']
        gy, gx = y + int(hash2(key[1], key[0] + seed) * 2), x + int(hash2(key[0], key[1] + 7) * 3)
        stamp(img, idx, m, g, gx, gy, tones)


def stamp(img, idx, m, g, gx, gy, tones):
    H, W = m.shape
    h, w = len(g), len(g[0])
    if gy + h >= H or gx + w >= W or not m[gy:gy + h, gx:gx + w].all():
        return
    for r, line in enumerate(g):
        for c, ch in enumerate(line):
            o = OFF[ch]
            if o and idx[gy + r, gx + c] >= 0:
                k = int(np.clip(idx[gy + r, gx + c] + o, 1, len(tones) - 1))
                img[gy + r, gx + c] = tones[k]
                idx[gy + r, gx + c] = k


def soft_edge(img, m, under, tones, root=None):
    """outline only against the sky; where a part lies over another part, a darker crease instead of black,
    and nothing at all at its root, so the limb grows out of the body"""
    from scipy.ndimage import binary_erosion
    edge = m & ~binary_erosion(m)
    over = edge & under
    idx = tone_index(img, tones)
    k = np.clip(idx - 2, 1, len(tones) - 1)
    crease = over & (idx >= 0)
    if root is not None:
        crease &= ~root
        img[over & root] = img[np.roll(over & root, 0, 0)]  # leave the root pixels as shaded
    img[crease] = np.stack(tones)[k][crease]
    img[edge & ~under] = tones[0]


def line(img, pts, col, w=1):
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for t in np.linspace(0, 1, n):
            x, y = int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t))
            img[y:y + w, x:x + w] = col


def scar(img, pts, tones):
    """an old healed cut: a pale raised line with a dark lip under it"""
    line(img, [(x, y + 1) for x, y in pts], tones[1])
    line(img, pts, tones[5])


def spear(img, base, tip, glow_mask):
    """the god-spear in the flank: a white-gold shaft with a halo, and the wound glowing round it"""
    H, W = img.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    bx, by = base
    tx, ty = tip
    dx, dy = tx - bx, ty - by
    L = np.hypot(dx, dy)
    t = np.clip(((xx - bx) * dx + (yy - by) * dy) / L ** 2, 0, 1)
    d = np.hypot(xx - bx - dx * t, yy - by - dy * t)
    from kit import BS
    halo = (d < 5) & (d >= 1.6) & (BS[:H, :W] < 0.5 - d * 0.08)
    img[halo] = np.clip(img[halo] * 0.5 + np.array([255, 210, 130]) * 0.5, 0, 255).astype(np.uint8)
    img[d < 1.6] = (255, 236, 176)
    img[(d < 0.7)] = (255, 252, 236)
    # jagged cracks out of the wound: each walks in short zigzags and splits once; hot near the wound, cooling outward
    rng = np.random.default_rng(4)

    def crack(x, y, ang, ln, depth):
        for k in range(ln):
            ang += rng.uniform(-0.9, 0.9) if k % 2 else 0
            step = 1.0 if k % 3 else 1.4
            x, y = x + np.cos(ang) * step, y + np.sin(ang) * step
            xi, yi = int(round(x)), int(round(y))
            if not (0 <= yi < H and 0 <= xi < W and glow_mask[yi, xi]):
                return
            heat = 1 - k / ln
            img[yi, xi] = (255, 214, 130) if heat > 0.7 and depth == 0 else (236, 128, 52) if heat > 0.35 else (150, 58, 34)
            if depth == 0 and k == ln // 2:
                crack(x, y, ang + rng.choice([-1, 1]) * 0.9, ln // 2, 1)

    for ang, ln in ((3.3, 16), (2.5, 11), (4.0, 12), (0.4, 10), (1.5, 8)):
        crack(float(bx), float(by), ang, ln, 0)
    for r, c in ((3, (255, 150, 70)), (1.5, (255, 230, 170))):
        img[(np.hypot(xx - bx, yy - by) < r) & glow_mask] = c


def put(img, y, x, s, pal):
    for i, ch in enumerate(s):
        if ch != '.' and 0 <= y < img.shape[0] and 0 <= x + i < img.shape[1]:
            img[y, x + i] = pal[ch]


def thumb_claw(img, x, y, pal):
    """the claw at the bend of the wing, hooked forward"""
    for r, (dx, s) in enumerate([(-5, "00"), (-4, "0jH0"), (-2, "0jHh0"), (0, "0Hhh0"), (1, "0hh0")]):
        put(img, y - 4 + r, x + dx, s, pal)


def tail_blade(img, x, y, pal):
    """a flat bony blade at the tip of the tail"""
    rows = ["....00",
            "..00jH0",
            ".0jjHHh0",
            "0jjHHhh0",
            ".0Hhhh0",
            "..000"]
    for r, s in enumerate(rows):
        put(img, y + r, x, s, pal)


def veins(img, m, start, ends, col):
    """thin veins running from the arm into the skin, splitting once"""
    for e in ends:
        mid = ((start[0] + e[0]) / 2 + 4, (start[1] + e[1]) / 2 + 6)
        for a, b in ((start, mid), (mid, e), (mid, (mid[0] + (e[0] - mid[0]) * 0.6 + 6, mid[1] + (e[1] - mid[1]) * 0.6 + 8))):
            n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
            for t in np.linspace(0, 1, n):
                xi, yi = int(round(a[0] + (b[0] - a[0]) * t)), int(round(a[1] + (b[1] - a[1]) * t))
                if 0 <= yi < m.shape[0] and 0 <= xi < m.shape[1] and m[yi, xi]:
                    img[yi, xi] = col


def tears(img, m, bg, holes):
    """ragged holes near the trailing edge"""
    for (cx, cy, r) in holes:
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                if 0 <= y < m.shape[0] and 0 <= x < m.shape[1] and m[y, x]:
                    d = np.hypot((x - cx) / 1.3, y - cy) + hash2(x, y) * 0.8
                    if d < r:
                        img[y, x] = bg[y, x]
                    elif d < r + 1:
                        img[y, x] = (14, 6, 10)
