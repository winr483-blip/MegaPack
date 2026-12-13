"""Effects drawn every frame: dragon fire, embers, smoke, dust, blade smears, and painted skies/grounds for close sets."""
import numpy as np
from kit import A, W, H, BS, BAR, noise, raster, sweep, ellipse, lerp, clamp

FIRE = [(60, 20, 16), (122, 36, 20), (190, 70, 28), (236, 120, 44), (252, 182, 84), (255, 232, 160), (255, 252, 232)]
SMOKE = [(14, 10, 12), (26, 18, 20), (40, 28, 28), (58, 40, 36)]
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
N1 = noise(H, W, 6, 101)
N2 = noise(H, W, 14, 202)


def ramp_at(ramp, v):
    """v 0..1 per pixel -> ramp colour, band edges broken by the dither"""
    k = np.clip(v * (len(ramp) - 1) + (BS - 0.5) * 0.9, 0, len(ramp) - 1)
    return A(ramp, np.uint8)[np.floor(k + 0.5).astype(int).clip(0, len(ramp) - 1)]


FT = noise(256, 256, 10, 303, octaves=3)
FT2 = noise(256, 256, 4, 304, octaves=2)


def fire_jet(img, o, d, L, wid, f, t0, reach=1.0, cut=None, gap=0.0, seed=1, k=1.0, start=0.0):
    """dragon breath from o along d: a flame field, not particles. Flowing noise runs down the jet and tears its edge
    into tongues. reach 0..1: how far the front has got. cut: (point, normal) - past that point the flame is split
    along the line and pushed apart, leaving a clean gap that widens to `gap`."""
    o, d = A(o, float), A(d, float) / np.linalg.norm(d)
    n = A([-d[1], d[0]])
    dx, dy = XX - o[0], YY - o[1]
    a = dx * d[0] + dy * d[1]
    c = dx * n[0] + dy * n[1]
    age = f - t0
    if cut is not None:
        cp, cn = A(cut[0], float), A(cut[1], float)
        ac = np.dot(cp - o, d)
        side = np.sign((XX - cp[0]) * cn[0] + (YY - cp[1]) * cn[1])
        past = np.clip((a - ac) / 30, 0, 1)
        push = past * gap * 0.5
        cc = np.dot(cp - o, n)
        # sample the flame as if each half had been shoved outward from the cut line
        c = c - side * push * (cn[0] * n[0] + cn[1] * n[1])
        hole = (a > ac) & (np.abs((XX - cp[0]) * cn[0] + (YY - cp[1]) * cn[1]) < push * (0.75 + 0.5 * FT[(YY.astype(int) * 3) % 256, (XX.astype(int) * 2 - int(f) * 5) % 256]))
    w = wid * (0.2 + 0.9 * np.clip(a / L, 0, 1))
    ia = ((a * 0.35 - age * 6.0) % 256).astype(int)
    ic = ((c * 0.9 + 128) % 256).astype(int)
    turb = FT[ic, ia]
    ia2 = ((a * 0.9 - age * 11.0) % 256).astype(int)
    ic2 = ((c * 1.6 + 64) % 256).astype(int)
    turb = turb * 0.6 + FT2[ic2, ia2] * 0.4
    edge = 1 - np.abs(c) / np.maximum(w, 1)
    front = reach * L
    lo = start * L
    heat = edge * 1.4 + (turb - 0.5) * 1.3
    heat -= np.clip((a - front) / 20, 0, 9) + np.clip((lo - a) / 20, 0, 9) + np.clip(-a / 4, 0, 9)
    heat *= (1.1 - 0.6 * np.clip(a / L, 0, 1)) * k
    if cut is not None:
        heat[hole] = -1
    on = heat > 0.12
    img[on] = ramp_at(FIRE, np.clip(heat * 0.9, 0, 1))[on]
    soot = (heat > -0.05) & ~on & (a > L * 0.35) & (BS < 0.5)
    img[soot] = SMOKE[2]
    return heat


def ground_light(img, x, y, r, k, col=(255, 150, 70), mask=None):
    """the light of a fire laid on whatever is under it"""
    d = np.sqrt(((XX - x) / r) ** 2 + ((YY - y) / (r * 0.45)) ** 2)
    a = np.clip(1 - d, 0, 1) ** 1.5 * k
    on = BS < a
    if mask is not None:
        on &= mask
    img[on] = np.clip(img[on].astype(np.float32) * 0.7 + A(col, np.float32) * 0.3 + 12, 0, 255).astype(np.uint8)


class Embers:
    """sparks going up off the burning field; frozen when time stops"""
    def __init__(self, n, box, seed, up=0.7, hot=0.5):
        r = np.random.default_rng(seed)
        x0, y0, x1, y1 = box
        self.p = np.stack([r.uniform(x0, x1, n), r.uniform(y0, y1, n)], 1)
        self.v = np.stack([r.uniform(-0.3, 0.3, n), -r.uniform(0.3, 1.0, n) * up], 1)
        self.ph = r.uniform(0, 6.28, n)
        self.hot = r.random(n) < hot
        self.box = box

    def draw(self, img, f, wind=(0.6, 0.0), cam=(0, 0), frozen_at=None):
        g = f if frozen_at is None else frozen_at
        x0, y0, x1, y1 = self.box
        q = self.p + self.v * g + A(wind) * g * 0.6
        q[:, 0] = x0 + (q[:, 0] - x0) % (x1 - x0) - cam[0]
        q[:, 1] = y0 + (q[:, 1] - y0) % (y1 - y0) - cam[1]
        for (x, y), ph, hot in zip(q, self.ph, self.hot):
            xi, yi = int(x + np.sin(g * 0.13 + ph) * 2), int(y)
            if 0 <= xi < W and BAR <= yi < H - BAR:
                fl = 0.5 + 0.5 * np.sin(g * 0.4 + ph)
                img[yi, xi] = FIRE[5] if hot and fl > 0.5 else (FIRE[4] if hot else FIRE[3])


def smear(img, c, r0, r1, a0, a1, k=1.0, col=(255, 246, 226), col2=(250, 190, 120)):
    """the blade's path in one frame: a crescent between radii r0..r1 from angle a0 to a1 (thin at both ends)"""
    ang = np.arctan2(YY - c[1], XX - c[0])
    rr = np.sqrt((XX - c[0]) ** 2 + (YY - c[1]) ** 2)
    lo, hi = min(a0, a1), max(a0, a1)
    u = (np.unwrap(ang) if False else ang)
    inside = np.zeros((H, W), bool)
    for off in (-2 * np.pi, 0, 2 * np.pi):
        uu = u + off
        t = (uu - lo) / max(hi - lo, 1e-6)
        ok = (t >= 0) & (t <= 1)
        thick = np.sin(np.clip(t, 0, 1) * np.pi) ** 0.7
        rmid = (r0 + r1) / 2
        half = (r1 - r0) / 2 * thick
        inside |= ok & (np.abs(rr - rmid) <= half)
    tail = inside & (BS < k)
    img[tail] = col2
    core = inside & (np.abs(rr - r1 + 1) < 1.2) & (BS < k + 0.2)
    img[core] = col


def straight_smear(img, a, b, w, k=1.0, col=(255, 246, 226), col2=(250, 190, 120)):
    m = raster(sweep([A(a, float), lerp(A(a, float), A(b, float), 0.5), A(b, float)], [0.5, w, 0.5], 8, (False, False)))
    img[m & (BS < k)] = col2
    m2 = raster(sweep([A(a, float), A(b, float)], [0.4, max(1.0, w * 0.3)], 4, (False, False)))
    img[m2] = col


def dust(img, x, y, age, size=30, col=(70, 52, 44), seed=3, n=18):
    """a burst of earth and ash thrown up where something heavy lands"""
    if age < 0 or age > 40:
        return
    r = np.random.default_rng(seed)
    for i in range(n):
        a = -np.pi * r.uniform(0.05, 0.95)
        sp = r.uniform(0.4, 1.0) * size
        t = age / 40
        p = A([x + np.cos(a) * sp * (1 - (1 - t) ** 2) * 1.2, y + np.sin(a) * sp * (1 - (1 - t) ** 2) + 22 * t * t])
        rad = max(1, int((1 - t) * r.uniform(2, 6)))
        for dx in range(-rad, rad + 1):
            for dy in range(-rad, rad + 1):
                if dx * dx + dy * dy <= rad * rad:
                    xi, yi = int(p[0]) + dx, int(p[1]) + dy
                    if 0 <= xi < W and 0 <= yi < H and BS[yi, xi] < 1 - t * 0.7:
                        img[yi, xi] = col


def sky(top, mid, glow, glow_y, seed=5, smoke=0.6, x_glow=None):
    """a painted sky: gradient through 3 ramps, soot clouds lit from below by the fire"""
    v = np.clip((YY - BAR) / (glow_y - BAR), 0, 1)
    if x_glow is not None:
        v = v * (0.75 + 0.25 * np.exp(-((XX - x_glow) / 220) ** 2))
    cols = list(top) + list(mid) + list(glow)
    img = ramp_at(cols, v ** 1.2)
    from PIL import Image as _I
    small = noise(H // 2 + 2, W // 6 + 2, 6, seed, octaves=3)
    cl = np.asarray(_I.fromarray(small, 'F').resize((W, H), _I.BICUBIC))
    yk = np.clip((YY - BAR) / (glow_y - BAR), 0, 1)
    band = (cl > 0.58 - smoke * 0.06) & (YY < glow_y + 6)
    below = np.roll(band, -2, 0)
    under = band & ~below
    body = band & below
    dark = (img.astype(np.float32) * 0.72 + A(SMOKE[1], np.float32) * 0.28).astype(np.uint8)
    img[body] = dark[body]
    lit = (img.astype(np.float32) * 0.55 + A([190, 92, 50], np.float32) * 0.45 * yk[..., None] + 10).clip(0, 255).astype(np.uint8)
    img[under & (BS < 0.85)] = lit[under & (BS < 0.85)]
    return img


def ridge(img, base, amp, cell, seed, ramp, light=0.4, x_off=0):
    """a far ridge: a jagged top line, the face shaded toward the glow"""
    xs = np.arange(W) + x_off
    rng = np.random.default_rng(seed)
    g = rng.random(W // cell + 40)
    top = np.interp(xs / cell, np.arange(len(g)), g) * amp
    top += np.interp(xs / (cell / 3), np.arange(len(g)), rng.random(len(g))) * amp * 0.25
    y = base - top
    m = YY >= y[None, :]
    v = np.clip(1 - (YY - y[None, :]) / 40, 0, 1) * light
    img[m] = ramp_at(ramp, v)[m]
    return m, y
