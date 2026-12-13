"""Shapes for code-painted plates: pines, mountain ridges, stone walls, figures. All in art px."""
import numpy as np, cv2
from kit import AW, AH, noise


def ridge(w, base, amp, scale, seed, sharp=1.0):
    """Mountain/forest top line y(x)."""
    n = noise(1, w, scale, seed, octaves=5)[0]
    return base - amp * n ** sharp


def pine(h, seed, w_ratio=0.42, tiers=None, droop=0.35):
    """One pine: returns (mask, shade 0..1 inside tiers: 1=top lit band, 0=under-branch shadow, snow 0..1)."""
    r = np.random.default_rng(seed)
    w = int(h * w_ratio) + 4
    m = np.zeros((h, w), np.float32); sh = np.zeros((h, w), np.float32); sn = np.zeros((h, w), np.float32)
    cx = w / 2
    tiers = tiers or max(4, int(h / 11))
    trunk_w = max(1, int(h / 40))
    m[int(h * 0.85):, int(cx - trunk_w):int(cx + trunk_w) + 1] = 1
    for i in range(tiers):
        f = i / (tiers - 1)                       # 0 top .. 1 bottom
        top = int(h * (0.02 + 0.72 * f ** 1.1))
        th = int(h * (0.13 + 0.06 * f))
        half = (w / 2 - 1) * (0.18 + 0.82 * f) * r.uniform(0.85, 1.05)
        for y in range(top, min(h, top + th)):
            k = (y - top) / th                    # 0..1 within the tier
            hw = half * k ** 0.8
            # ragged branch tips
            jag = r.uniform(-1.5, 1.5)
            x0, x1 = int(cx - hw + jag), int(cx + hw - jag)
            xs = np.arange(max(0, x0), min(w, x1 + 1))
            yy = np.clip(y + (droop * th * ((xs - cx) / (half + 1)) ** 2).astype(int), 0, h - 1)
            m[yy, xs] = 1
            sh[yy, xs] = np.maximum(sh[yy, xs], 1 - k)
            sn[yy, xs] = np.maximum(sn[yy, xs], (k < 0.38) * (0.6 + 0.4 * r.random(len(xs))))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((2, 2), np.uint8))
    # break the edge so tiers read as needles, not cones
    edge_noise = noise(h, w, 2, seed + 1, octaves=2)
    er = cv2.erode(m, np.ones((3, 3), np.uint8))
    m = np.where((m > 0) & (er == 0) & (edge_noise < 0.38), 0, m)
    return m, sh * m, sn * m


def stamp(dst_mask, src, x, y_base):
    """Paste src (h,w) with its bottom-center at (x, y_base); returns slice region used."""
    h, w = src.shape[:2]
    x0, y0 = int(x - w / 2), int(y_base - h)
    sx0, sy0 = max(0, -x0), max(0, -y0)
    x0c, y0c = max(0, x0), max(0, y0)
    x1c, y1c = min(dst_mask.shape[1], x0 + w), min(dst_mask.shape[0], y0 + h)
    if x1c <= x0c or y1c <= y0c:
        return None
    return (slice(y0c, y1c), slice(x0c, x1c)), (slice(sy0, sy0 + y1c - y0c), slice(sx0, sx0 + x1c - x0c))


def stone_wall(w, h, seed, course=7, broken=None):
    """Masonry: mask, per-pixel height (bevelled blocks), mortar mask. broken: top line y(x) or None."""
    r = np.random.default_rng(seed)
    hgt = np.zeros((h, w), np.float32); mort = np.zeros((h, w), np.float32)
    y = h
    row = 0
    while y > 0:
        ch = course + r.integers(-1, 2)
        y0 = max(0, y - ch)
        x = -r.integers(0, 10) if row % 2 else 0
        while x < w:
            bw = r.integers(9, 17)
            x0, x1 = max(0, x), min(w, x + bw)
            if x1 > x0:
                bh = y - y0
                yy, xx = np.mgrid[0:bh, 0:x1 - x0].astype(np.float32)
                d = np.minimum.reduce([xx + 1, (x1 - x0) - xx, yy + 1, bh - yy]) / 2.5
                hgt[y0:y, x0:x1] = np.clip(d, 0, 1) * r.uniform(0.75, 1.0)
                mort[y0:y, x0:x0 + 1] = 1
            x += bw
        mort[y0:y0 + 1, :] = 1
        y = y0; row += 1
    hgt += noise(h, w, 3, seed + 5, octaves=3) * 0.25
    mask = np.ones((h, w), np.float32)
    if broken is not None:
        yy = np.arange(h)[:, None]
        mask = (yy >= broken[None, :w]).astype(np.float32)
    return mask, hgt * mask, mort * mask


def huddled_figure(h, seed):
    """A sitting figure wrapped in a fur cloak, hood up, seen from the side facing right: mask + height + fur strokes."""
    w = int(h * 0.95)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # cloak body: a leaning dome
    body = ((xx - w * 0.45) / (w * 0.46)) ** 2 + ((yy - h * 0.72) / (h * 0.42)) ** 2 < 1
    body &= yy > h * 0.28
    hood = ((xx - w * 0.58) / (w * 0.2)) ** 2 + ((yy - h * 0.3) / (h * 0.2)) ** 2 < 1
    knees = ((xx - w * 0.78) / (w * 0.17)) ** 2 + ((yy - h * 0.82) / (h * 0.16)) ** 2 < 1
    m = (body | hood | knees).astype(np.float32)
    m[int(h * 0.97):] = 0
    fur = noise(h, w, 2, seed, octaves=2)
    m = np.where((cv2.erode(m, np.ones((3, 3), np.uint8)) == 0) & (fur < 0.15), 0, m)
    face = (((xx - w * 0.7) / (w * 0.07)) ** 2 + ((yy - h * 0.32) / (h * 0.09)) ** 2 < 1).astype(np.float32)
    return m, face * m


def pine2(h, seed, w_ratio=0.46, droop=0.5):
    """Pine built from drooping branch tiers. Returns mask, shade (1 lit top .. 0 under-branch), snow chance."""
    r = np.random.default_rng(seed)
    w = int(h * w_ratio) + 6
    m = np.zeros((h, w), np.float32); sh = np.zeros((h, w), np.float32); sn = np.zeros((h, w), np.float32)
    cx = w / 2 + r.uniform(-1, 1)
    tw = max(1, int(h / 45))
    m[int(h * 0.1):, int(cx - tw):int(cx + tw) + 1] = 1; sh[int(h * 0.1):, int(cx - tw):int(cx + tw) + 1] = 0.08
    tiers = max(5, int(h / 9))
    order = list(range(tiers))[::-1]                          # lower tiers first, upper hang over them
    for i in order:
        f = i / (tiers - 1)
        yt = h * (0.03 + 0.8 * f ** 1.05)
        L = (w / 2 - 2) * (0.12 + 0.88 * f ** 0.9) * r.uniform(0.75, 1.05)
        th = max(2.0, h * (0.035 + 0.03 * f))
        for side in (-1, 1):
            for b in range(2):
                Lb = L * r.uniform(0.7, 1.0) * (1 if b == 0 else 0.8)
                yb = yt + b * th * 0.6 + r.uniform(-1, 1)
                n = max(2, int(Lb))
                for j in range(n + 1):
                    t = j / n
                    x = int(round(cx + side * t * Lb))
                    yc = yb + droop * th * 1.6 * t ** 1.6 - th * 0.4 * (1 - t)
                    thick = th * (1 - 0.7 * t) + 1
                    y0 = int(round(yc - thick / 2))
                    fringe = int(r.integers(0, 3)) if r.random() < 0.6 else 0  # needles hanging down
                    y1 = int(round(yc + thick / 2)) + fringe
                    if not (0 <= x < w):
                        continue
                    ys = np.arange(max(0, y0), min(h, y1 + 1))
                    if len(ys) == 0:
                        continue
                    k = (ys - y0) / max(1, (y1 - y0))
                    m[ys, x] = 1
                    sh[ys, x] = np.clip(1 - k * 1.3, 0.05, 1) * (0.55 + 0.45 * t)
                    sn[ys[0], x] = 1.0 if r.random() < 0.35 + 0.5 * t else 0.0
                    sn[ys[1:], x] = 0
    return m, sh * m, sn * m


def rubble_wall(w, h, seed, size=9, broken=None):
    """Fieldstone wall from Voronoi stones in rough courses: mask, height, mortar, per-stone tone."""
    r = np.random.default_rng(seed)
    pts = []
    for row, y in enumerate(np.arange(size / 2, h + size, size * 0.85)):
        x = r.uniform(0, size)
        while x < w + size:
            pts.append((x + r.uniform(-2, 2), y + r.uniform(-2, 2)))
            x += size * r.uniform(0.8, 1.6)
    pts = np.array(pts, np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx[..., None] - pts[:, 0]) ** 2 + ((yy[..., None] - pts[:, 1]) * 1.15) ** 2)
    idx = np.argsort(d, axis=2)[..., :2]
    d1 = np.take_along_axis(d, idx[..., :1], 2)[..., 0]
    d2 = np.take_along_axis(d, idx[..., 1:2], 2)[..., 0]
    border = d2 - d1
    tone = r.uniform(-0.18, 0.12, len(pts)).astype(np.float32)[idx[..., 0]]
    hgt = np.clip(border / 3.0, 0, 1) ** 0.55 * r.uniform(0.7, 1, len(pts)).astype(np.float32)[idx[..., 0]]
    hgt += noise(h, w, 2, seed + 3, octaves=2) * 0.2
    mort = (border < 1.0).astype(np.float32)
    mask = np.ones((h, w), np.float32)
    if broken is not None:
        mask = (yy >= broken[None, :w]).astype(np.float32)
    return mask, hgt * mask, mort * mask, tone * mask
