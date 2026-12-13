"""Painter kit: code-drawn layers at the level of the user's reference (see STYLE.md).

Work in art pixels (AW x AH = 1000 x 516), output x2 nearest. Volume comes from light: every shape has a height map,
normals from it, lit by a warm source (horizon / fire) and cold ambient, then split into 3-5 tones of its material ramp
with ragged, stroke-like borders. Sky, haze and glows use the 4 px (2 art px) checker in close tones.
"""
import numpy as np, cv2

AW, AH = 1000, 516


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def ramp(*hexes):
    return np.stack([hexc(h) for h in hexes])


def noise(h, w, scale, seed, octaves=4, gain=0.5):
    """fbm value noise in 0..1."""
    r = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32); amp, tot = 1.0, 0.0
    for o in range(octaves):
        s = max(1, int(scale / 2 ** o))
        small = r.random((h // s + 3, w // s + 3)).astype(np.float32)
        big = cv2.resize(small, (small.shape[1] * s, small.shape[0] * s), interpolation=cv2.INTER_CUBIC)
        out += amp * big[:h, :w]; tot += amp; amp *= gain
    out /= tot
    return (out - out.min()) / (np.ptp(out) + 1e-6)


def strokes(h, w, seed, angle=0.0, length=9, scale=3):
    """Anisotropic noise: short brush strokes along an angle (degrees). Mean 0, ~unit range."""
    r = np.random.default_rng(seed)
    n = cv2.resize(r.random((h // scale + 2, w // scale + 2)).astype(np.float32), None, fx=scale, fy=scale,
                   interpolation=cv2.INTER_NEAREST)[:h, :w]
    k = np.zeros((length * 2 + 1, length * 2 + 1), np.float32)
    c = length; a = np.radians(angle)
    for t in np.linspace(-length, length, length * 4):
        k[int(round(c + t * np.sin(a))), int(round(c + t * np.cos(a)))] = 1
    n = cv2.filter2D(n, -1, k / k.sum())
    n = (n - n.mean()) / (n.std() + 1e-6)
    return np.clip(n * 0.5, -1, 1)


def bayer2():
    b = np.array([[0, 2], [3, 1]], np.float32)
    yy, xx = np.mgrid[0:AH, 0:AW]
    return (b[(yy // 2) % 2, (xx // 2) % 2] + 0.5) / 4   # 2 art px cells = 4 px on the 2000 canvas


BAYER = bayer2()


def dither_levels(v, levels):
    """Quantize 0..1 field to `levels` steps with the 2-art-px checker (close tones)."""
    return np.clip(np.floor(v * (levels - 1) + BAYER), 0, levels - 1).astype(np.int32)


def mask_height(mask, soft=6.0, bulge=0.6):
    """Pseudo height for a flat silhouette: rounded from the edge inwards (like a pillow)."""
    m = (mask > 0.5).astype(np.uint8)
    d = cv2.distanceTransform(m, cv2.DIST_L2, 3).astype(np.float32)
    return np.clip(d / soft, 0, 1) ** bulge


def normals(height, strength=4.0):
    height = np.asarray(height, np.float32)
    gx = cv2.Sobel(height, cv2.CV_32F, 1, 0, ksize=3) * strength
    gy = cv2.Sobel(height, cv2.CV_32F, 0, 1, ksize=3) * strength
    n = np.dstack([-gx, -gy, np.ones_like(height)])
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def dir_light(n, d):
    d = np.asarray(d, np.float32); d /= np.linalg.norm(d)
    return np.clip((n * d).sum(2), 0, 1)


def point_light(n, px, py, pz, radius, zplane=None):
    """Lambert from a point at (px,py) art px, pz above the picture plane; smooth falloff."""
    yy, xx = np.mgrid[0:AH, 0:AW].astype(np.float32)
    v = np.dstack([px - xx, py - yy, np.full_like(xx, pz)])
    dist = np.linalg.norm(v, axis=2)
    lam = np.clip((n * v).sum(2) / (dist + 1e-6), 0, 1)
    fall = np.clip(1 - dist / radius, 0, 1) ** 2
    return lam * fall, fall


def paint(light, mat, stroke, warm=None, warm_ramp=None, rough=0.55):
    """Map light 0..1 to a material ramp with ragged stroke borders. warm 0..1 blends to a firelit ramp."""
    n = len(mat)
    idx = np.clip(np.floor(light * n + stroke * rough), 0, n - 1).astype(np.int32)
    col = mat[idx]
    if warm is not None:
        wi = np.clip(np.floor(warm * 3 + stroke * 0.4), 0, 3) / 3.0
        wcol = warm_ramp[np.clip(np.floor(light * len(warm_ramp) + stroke * rough), 0, len(warm_ramp) - 1).astype(np.int32)]
        col = col * (1 - wi[..., None]) + wcol * wi[..., None]
    return col


def outline(mask, col, dark, lit, thresh=0.35):
    """Darker same-hue edge where the shape is not lit; lit edges keep their highlight."""
    m = (mask > 0.5).astype(np.uint8)
    edge = (m - cv2.erode(m, np.ones((3, 3), np.uint8))) > 0
    e = edge & (lit < thresh)
    col[e] = col[e] * 0.25 + dark * 0.75
    return col


def layer(h=AH, w=AW):
    return np.zeros((h, w, 4), np.float32)


def put(dst, col, mask):
    """Non-premultiplied over with hard alpha (pixel art)."""
    m = mask > 0.5
    dst[m, :3] = col[m]; dst[m, 3] = 1.0


def over(dst, src):
    a = src[..., 3:4]
    dst[..., :3] = dst[..., :3] * (1 - a) + src[..., :3] * a
    dst[..., 3:4] = dst[..., 3:4] * (1 - a) + a


def upscale(img, k=2):
    return np.repeat(np.repeat(img, k, 0), k, 1)


def save(path, img):
    rgb = np.clip(img[..., :3], 0, 1)
    cv2.imwrite(str(path), (upscale(rgb) * 255).astype(np.uint8)[..., ::-1])
