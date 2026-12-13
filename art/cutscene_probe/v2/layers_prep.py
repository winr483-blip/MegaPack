"""Prologue (user layers): load, split movable pieces, precompute masks.

Source grid: layers are 2000x1032. Painted detail ~2 px, dither cells 4 px (see STYLE.md).
Nothing painted is warped: pieces are cut out and moved whole (or in 2 px column strips for flags).
"""
import numpy as np, cv2
from PIL import Image
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAY = ROOT / "ref" / "prologue_layers"
W, H = 2000, 1032
PX = 2                     # one art pixel in source px
DC = 4                     # dither cell

FIRES = [  # (x, y, size): hill-left, hill-mid, front
    (374, 444, 0.45), (1129, 449, 0.3), (592, 703, 1.0)]
EYE = (878, 378)
FLAG_BOXES = [(318, 190, 462, 270), (860, 244, 1002, 300), (1340, 126, 1425, 196),
              (1585, 216, 1725, 250), (0, 270, 118, 330)]
HERO_CUT_Y = 592           # upper body above the crossguard breathes, legs stay planted
STAR_STREAK = (1000, 10, 1096, 70)  # painted shooting star, replaced by the animated one


def load(name):
    a = np.array(Image.open(LAY / f"{name}.webp").convert("RGBA")).astype(np.float32) / 255
    a[..., :3] *= a[..., 3:4]          # premultiplied
    return a


def bayer_cells():
    """2x2 ordered threshold at 4 px cells, same checker as the painted sky."""
    yy, xx = np.mgrid[0:H, 0:W]
    b = np.array([[0, 2], [3, 1]], np.float32)
    return (b[(yy // DC) % 2, (xx // DC) % 2] + 0.5) / 4


def smooth_noise(w, h, scale, seed):
    r = np.random.default_rng(seed)
    small = r.random((h // scale + 3, w // scale + 3)).astype(np.float32)
    big = cv2.resize(small, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    return big[:h, :w]


def prep():
    L = {n: load(n) for n in ("sky", "skeleton", "ground", "hero")}

    # sky: remove the painted streak by copying sky from 96 px left (keeps dither phase)
    x0, y0, x1, y1 = STAR_STREAK
    L["sky"][y0:y1, x0:x1] = L["sky"][y0:y1, x0 - 96:x1 - 96]

    # stars: small bright points high in the sky
    lum = L["sky"][..., :3].mean(2)
    m = ((lum > 0.42) & (np.arange(H)[:, None] < 330)).astype(np.uint8)
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    stars = [(int(c[0]), int(c[1]), int(s[4])) for s, c in zip(st[1:], cen[1:]) if s[4] <= 40]

    # flags: reddish cloth inside each box, cut from the skeleton layer
    sk = L["skeleton"]
    flags = []
    for (bx0, by0, bx1, by1) in FLAG_BOXES:
        sub = sk[by0:by1, bx0:bx1]
        a = np.maximum(sub[..., 3], 1e-4)
        r, g, b = (sub[..., i] / a for i in range(3))
        cloth = (sub[..., 3] > 0.1) & (r > g * 1.35) & (r > 0.22)
        cloth = cv2.morphologyEx(cloth.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
        cloth &= sub[..., 3] > 0.1
        piece = np.where(cloth[..., None], sub, 0).copy()
        sub[cloth] = 0
        xs = np.nonzero(cloth.any(0))[0]
        flags.append(dict(x=bx0, y=by0, img=piece, ax=xs.min() if len(xs) else 0,
                          w=max(1, xs.max() - xs.min()) if len(xs) else 1))

    # hero: upper body piece
    he = L["hero"]
    upper = he.copy(); upper[HERO_CUT_Y:] = 0
    lower = he.copy(); lower[:HERO_CUT_Y] = 0

    # eye socket mask for the smoulder
    ex, ey = EYE
    sub = sk[ey - 30:ey + 30, ex - 40:ex + 40]
    a = np.maximum(sub[..., 3], 1e-4)
    eye = ((sub[..., 0] / a > 0.45) & (sub[..., 0] > sub[..., 1] * 1.5)).astype(np.float32)
    eye = cv2.GaussianBlur(eye, (0, 0), 1.0)

    # fire light masks on the ground (ellipses, follow ground alpha)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    lights = []
    for fx, fy, s in FIRES:
        rx, ry = 230 * s, 95 * s
        d = ((xx - fx) / rx) ** 2 + ((yy - fy) / ry) ** 2
        lights.append(np.clip(1 - d, 0, 1) ** 1.6 * L["ground"][..., 3])

    fog = smooth_noise(W * 2, 360, 120, 7) * 0.6 + smooth_noise(W * 2, 360, 40, 8) * 0.4
    return dict(L=L, stars=stars, flags=flags, upper=upper, lower=lower, eye=eye,
                lights=lights, fog=fog, bayer=bayer_cells())
