"""Probe: North school, shot N1 (snowy night road, ruined post station, fire, the beast's eyes), painted by code.

python v2/paint/north_plate.py -> v2/out/north_plate.png (2000x1032) + layers in v2/out/north_layers/
"""
import numpy as np, cv2
from pathlib import Path
from kit import *
from shapes import ridge, pine2 as pine, stamp, stone_wall, rubble_wall, huddled_figure

OUT = Path(__file__).resolve().parent.parent / "out"
HY = 292                      # horizon / vanishing line
VPX = 640
FIRE = (392, 400)
R = np.random.default_rng(11)

SKY = ramp("05080d", "080c13", "0b111a", "101824", "16202e", "1d2a3b", "273649", "33445a")
MOUNT = ramp("0e151f", "141d29", "1b2634", "243243", "324257", "455872")
HAZE_PINE = ramp("0c121b", "111925", "17212e", "22303f")
PINE = ramp("05080a", "090e11", "0e1618", "152020", "1e2b29")
PINE_WARM = ramp("120a07", "2a150c", "4a2614", "6e3a1c", "8e5228")
SNOW = ramp("18202d", "212b3b", "2c384b", "3a485e", "4c5c74", "62748c", "7c8ea6", "9aabbf", "bccbda", "d8e2ec")
SNOW_WARM = ramp("2a1c16", "3e281c", "5a3822", "7c4c2c", "a06438", "c27e46", "dc9a5a", "eeb676", "f8cf98", "fde4bc")
STONE = ramp("0c0c0e", "141416", "1d1c1f", "28262a", "35322f", "47413b")
STONE_WARM = ramp("1a100c", "33190f", "552a16", "7a3e1e", "a2582a", "c8793a")
WOOD = ramp("0b0807", "15100c", "211810", "2f2216", "3f2e1c")
WOOD_WARM = ramp("1a0e08", "3a1c0e", "5e2e14", "86441c", "aa5e28")
FUR = ramp("070707", "0e0d0d", "171514", "221f1c", "302b27")
FUR_WARM = ramp("1e120c", "3e2214", "64361c", "905028", "b87038", "dc9a58")


def lights(n, cold_dir=(-0.35, -0.75, 0.45), amb=0.12, cold=0.35, fire=1.25, shadow=None, fire_z=30):
    lc = amb + cold * dir_light(n, cold_dir)
    lf, fall = point_light(n, FIRE[0], FIRE[1] - 8, fire_z, 230)
    lf = lf * fire
    if shadow is not None:
        lf = lf * shadow
    tot = np.clip(lc + lf, 0, 1)
    return tot, np.clip(lf * 2.2, 0, 1)


def sky():
    yy, xx = np.mgrid[0:AH, 0:AW].astype(np.float32)
    v = np.clip(1 - (HY - 40 - yy) / 260, 0, 1) ** 2.2 * 0.6
    glow = np.exp(-(((xx - 600) / 380) ** 2 + ((yy - 190) / 60) ** 2)) * 0.4
    bands = cv2.resize(noise(AH, AW // 8, 6, 3, octaves=3), (AW, AH)) - 0.5        # long horizontal cloud bands
    v = np.clip(v + glow + bands * 0.18 * np.clip(1 - np.abs(yy - 150) / 120, 0, 1), 0, 1)
    col = SKY[dither_levels(v, len(SKY))]
    st = R.random((AH, AW)) > 0.9992
    st &= yy < 170
    col[st] = np.clip(col[st] + 0.25 + R.random((st.sum(), 1)) * 0.35, 0, 1)
    img = layer(); img[..., :3] = col; img[..., 3] = 1
    return img


def mountains():
    top = ridge(AW, HY - 70, 95, 160, 21, sharp=1.6)
    yy = np.arange(AH)[:, None].astype(np.float32)
    m = (yy >= top[None, :]) & (yy < HY + 30)
    hgt = noise(AH, AW, 40, 22, octaves=5) * 0.7 + np.clip((yy - top) / 50, 0, 1) * 0.3
    n = normals(hgt, 9)
    lit = 0.15 + 0.6 * dir_light(n, (-0.6, -0.5, 0.35))
    lit -= np.clip((yy - top) / 70, 0, 1) * 0.35                                    # haze swallows the foot
    st = strokes(AH, AW, 23, angle=-55, length=6)
    col = paint(np.clip(lit, 0, 1), MOUNT, st, rough=0.7)
    img = layer(); put(img, col, m.astype(np.float32))
    return img


def forest(count, hmin, hmax, ybase, spread, mat, haze, seed, avoid=None, warm=False, xs=None):
    img = layer()
    r = np.random.default_rng(seed)
    xs = np.sort(r.uniform(-20, AW + 20, count)) if xs is None else xs
    for i, x in enumerate(xs):
        if avoid and avoid[0] < x < avoid[1]:
            continue
        h = int(r.uniform(hmin, hmax))
        m, sh, sn = pine(h, seed * 100 + i)
        yb = ybase + r.uniform(0, spread)
        reg = stamp(img[..., 3], m, x, yb)
        if reg is None:
            continue
        (dy, dx), (sy, sx) = reg
        mm, ss, nn = m[sy, sx], sh[sy, sx], sn[sy, sx]
        lit = 0.04 + 0.7 * ss ** 1.4
        stk = strokes(*mm.shape, seed + i, angle=-20, length=3, scale=1)
        col = paint(np.clip(lit, 0, 1), mat, stk, rough=0.5)
        if warm:
            hh, ww = mm.shape
            yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
            xx += dx.start; yy += dy.start
            d = np.hypot(xx - FIRE[0], (yy - FIRE[1]) * 1.3)
            facing = np.clip(0.5 - (xx - x) * np.sign(x - FIRE[0]) / (ww / 2 + 1), 0, 1)  # side toward the fire
            wf = np.clip(1 - d / 380, 0, 1) ** 2 * (0.3 + 0.7 * ss) * facing
            wcol = PINE_WARM[np.clip(np.floor(wf * len(PINE_WARM) * 1.4 + stk * 0.4), 0, len(PINE_WARM) - 1).astype(int)]
            k = np.clip(wf * 2, 0, 1)[..., None]
            col = col * (1 - k) + wcol * k
        sncol = SNOW[np.clip((3 + ss * 2.5 + stk).astype(int), 0, 6)]
        snowy = nn > 0.5
        col[snowy] = sncol[snowy]
        hz = np.clip(haze, 0, 1)
        col = col * (1 - hz) + HAZE_PINE[2] * hz
        sub = img[dy, dx]
        mk = mm > 0.5
        sub[mk, :3] = col[mk]; sub[mk, 3] = 1
    return img


def path_center(y):
    """Trodden path from the bottom of the frame to the fire: x of its middle at row y."""
    t = np.clip((AH - y) / (AH - FIRE[1] - 6), 0, 1)
    return 470 - 80 * t + 18 * np.sin(t * 3.2)


def ground_maps():
    yy, xx = np.mgrid[0:AH, 0:AW].astype(np.float32)
    d = np.maximum(yy - HY, 1.0)
    X = (xx - VPX) / d
    Z = 1 / d
    tex = noise(2048, 2048, 60, 31, octaves=4)
    h = cv2.remap(tex, (X * 600) % 2048, (Z * 150000) % 2048, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP) * 0.25
    drift = cv2.remap(noise(1024, 1024, 120, 34, octaves=3), (X * 220) % 1024, (Z * 40000) % 1024, cv2.INTER_LINEAR,
                      borderMode=cv2.BORDER_WRAP)
    h += drift * 0.7                                                                  # soft snow mounds
    # the path: trodden down to the mud, ragged edges, a few snow islands left in it
    pc = path_center(yy)
    w = np.clip(3 + (yy - FIRE[1]) * 0.22, 3, 40)
    edge = noise(AH, AW, 5, 36, octaves=2)
    path = ((np.abs(xx - pc) < w * (0.75 + 0.5 * edge)) & (yy > FIRE[1] + 4)).astype(np.float32)
    h -= cv2.GaussianBlur(path, (0, 0), 2.0) * 0.6
    h = h * np.clip(d / 40, 0.15, 1)                                                  # flatten toward the horizon
    return h, X, (yy > HY).astype(np.float32), path


def footprint_shadow(foot):
    """1 where the fire sees the ground, 0 behind a footprint (wall bases, figure)."""
    yy, xx = np.mgrid[0:AH, 0:AW].astype(np.float32)
    sh = np.ones((AH, AW), np.float32)
    for k in np.linspace(0.08, 0.92, 22):
        px = (xx + (FIRE[0] - xx) * k).astype(int).clip(0, AW - 1)
        py = (yy + (FIRE[1] - yy) * k).astype(int).clip(0, AH - 1)
        sh *= 1 - foot[py, px]
    return cv2.GaussianBlur(sh, (0, 0), 1.2)


MUD = ramp("0d0908", "17100c", "221811", "2f2117", "3d2c1f", "4d3a2a")
MUD_WARM = ramp("1a0e08", "33190d", "552a14", "7a4020", "a0582c", "c47a42")


def ground(shadow, occl=None):
    h, X, m, path = ground_maps()
    n = normals(cv2.GaussianBlur(h, (0, 0), 2.0), 3)
    tot, warm = lights(n, shadow=shadow, cold_dir=(0.25, -0.55, 0.8), cold=0.42, amb=0.3, fire_z=45)
    yy = np.arange(AH)[:, None].astype(np.float32)
    tot = tot * np.clip((yy - HY) / 70, 0.45, 1)                                      # forest shade on the far snow
    if occl is not None:
        tot = tot * (1 - 0.5 * occl)                                                  # contact shadows, blue
    st = cv2.GaussianBlur(noise(AH, AW, 3, 33, octaves=2), (0, 0), 0.7) - 0.5
    col = paint(np.clip(tot + (BAYER - 0.5) * 0.08, 0, 1), SNOW, st, warm, SNOW_WARM, rough=0.45)
    isl = noise(AH, AW, 3, 37, octaves=2) > 0.72                                       # snow islands in the mud
    P = (path > 0.5) & ~isl
    mcol = paint(np.clip(tot * 0.8 + st * 0.15, 0, 1), MUD, st, warm, MUD_WARM, rough=0.6)
    col[P] = mcol[P]
    img = layer(); put(img, col, m)
    return img


def lit_object(mask, hgt, mat, warm_mat, seed, angle=90, nstr=6, cold=0.35, rough=0.55, shadow=None, tone=None, fire_z=30, fire_k=1.25):
    n = normals(hgt, nstr)
    tot, warm = lights(n, cold=cold, shadow=shadow, fire_z=fire_z, fire=fire_k)
    if tone is not None:
        tot = np.clip(tot + tone, 0, 1)
    st = strokes(AH, AW, seed, angle=angle, length=4, scale=1)
    col = paint(tot, mat, st, warm, warm_mat, rough=rough)
    col = outline(mask, col, mat[0], tot)
    img = layer(); put(img, col, mask)
    return img, tot


def full(mask_small, x0, y0):
    M = np.zeros((AH, AW), np.float32)
    h, w = mask_small.shape
    M[y0:y0 + h, x0:x0 + w] = mask_small
    return M


def snowcap(img, mask, depth=2, seed=0):
    m = (mask > 0.5).astype(np.uint8)
    above = np.zeros_like(m); above[1:] = m[:-1]
    top = (m > 0) & (above == 0)
    cap = top.copy()
    r = noise(AH, AW, 3, seed, octaves=2)
    for k in range(1, depth + 1):
        sh = np.zeros_like(top); sh[k:] = top[:-k]
        cap |= sh & (m > 0) & (r > 0.25 * k)
    col = SNOW[7] * (1 - (r[..., None] > 0.6)) + SNOW[8] * (r[..., None] > 0.6)
    below = np.zeros_like(cap); below[:-1] = cap[1:]
    col = np.where((cap & ~below)[..., None], SNOW[5], col)                         # cap's shaded underside
    img[cap, :3] = col[cap]
