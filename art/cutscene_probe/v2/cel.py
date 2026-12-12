"""Cel drawing for the v2 cutscenes: every part of a figure is a shape with four tones and its own ink line,
lit by a warm lamp from one side and a cold sky from above. Nothing is blended between poses."""
import math
import numpy as np
from PIL import Image, ImageDraw

W, H = 480, 270
A = np.array
YY, XX = np.mgrid[0:H, 0:W]

# material: (shadow, base, light, warm rim)
MAT = {
    'coat':  ((24, 30, 48), (42, 52, 78), (70, 82, 112), (242, 150, 70)),
    'coatf': ((17, 21, 34), (28, 35, 54), (44, 52, 76), (176, 100, 56)),     # the far side of him
    'fur':   ((68, 56, 52), (116, 100, 88), (170, 152, 130), (255, 200, 120)),
    'pants': ((20, 20, 30), (34, 34, 48), (54, 52, 68), (214, 126, 60)),
    'pantsf': ((14, 14, 22), (23, 23, 34), (36, 36, 50), (150, 86, 46)),
    'boot':  ((26, 17, 14), (50, 33, 25), (80, 54, 38), (226, 136, 66)),
    'skin':  ((110, 66, 56), (170, 110, 82), (214, 150, 108), (255, 198, 138)),
    'leath': ((44, 28, 20), (86, 56, 36), (130, 90, 56), (246, 164, 84)),
    'red':   ((70, 18, 24), (128, 32, 34), (182, 54, 42), (255, 140, 76)),
    'steel': ((84, 100, 128), (146, 166, 192), (216, 230, 244), (255, 226, 178)),
    'beast': ((11, 10, 18), (26, 22, 36), (48, 40, 60), (212, 92, 46)),
    'beastf': ((7, 7, 12), (16, 14, 24), (28, 25, 40), (130, 58, 34)),
    'bone':  ((132, 118, 110), (190, 178, 158), (236, 228, 206), (255, 236, 196)),
    'wood':  ((34, 22, 18), (62, 42, 30), (96, 68, 46), (240, 150, 72)),
    'cloth': ((40, 34, 40), (68, 58, 64), (102, 88, 90), (244, 160, 88)),
}
INK = (6, 6, 12)
COLD = (132, 164, 214)
CAM = [1.0, 240.0]          # zoom and the world x in the middle of the picture; the ground line stays where it is
FLOOR = 226


def to_screen(x, y):
    return (240 + (x - CAM[1]) * CAM[0], FLOOR + (y - FLOOR) * CAM[0]) if CAM[0] != 1.0 else (x, y)


def mask(polys):
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    for p in polys:
        if len(p) > 2:
            d.polygon([(round(x), round(y)) for x, y in p], fill=255)
        elif len(p) == 2:
            d.line([(round(x), round(y)) for x, y in p], fill=255, width=1)
    return np.asarray(im) > 0


def shift(m, dx, dy):
    """the mask moved by (dx, dy), without wrapping"""
    out = np.zeros_like(m)
    ys, yd = (slice(0, H - dy), slice(dy, H)) if dy >= 0 else (slice(-dy, H), slice(0, H + dy))
    xs, xd = (slice(0, W - dx), slice(dx, W)) if dx >= 0 else (slice(-dx, W), slice(0, W + dx))
    out[yd, xd] = m[ys, xs]
    return out


def paint(img, polys, mat, warm=1, line=True, flat=None, rim=True):
    """one part. warm = the side the lamp is on (+1 right, -1 left, 0 none)"""
    m = mask(polys)
    if not m.any():
        return m
    if line:
        ring = (shift(m, 1, 0) | shift(m, -1, 0) | shift(m, 0, 1) | shift(m, 0, -1)) & ~m
        img[ring] = INK
    if flat is not None:
        img[m] = flat
        return m
    shadow, base, light, hot = MAT[mat]
    img[m] = base
    side = warm or 1
    img[m & ~shift(m, side * 4, -1)] = shadow                  # the side away from the lamp
    if warm:
        img[m & ~shift(m, -warm * 4, 2)] = light              # a broad lit plane on the lamp side
    if rim:
        img[m & ~shift(m, 0, 2)] = tuple(int(0.55 * c + 0.45 * b) for c, b in zip(COLD, base))     # sky on top edges
        if warm:
            img[m & ~shift(m, -warm, 0)] = hot                  # the lamp's edge
    return m


def capsule(p0, p1, r0, r1, n=7):
    """a tapered limb segment with round ends"""
    (x0, y0), (x1, y1) = p0, p1
    a = math.atan2(y1 - y0, x1 - x0)
    pts = []
    for i in range(n + 1):
        t = a + math.pi / 2 + math.pi * i / n
        pts.append((x0 + math.cos(t) * r0, y0 + math.sin(t) * r0))
    for i in range(n + 1):
        t = a - math.pi / 2 + math.pi * i / n
        pts.append((x1 + math.cos(t) * r1, y1 + math.sin(t) * r1))
    return pts


def ell(cx, cy, rx, ry, rot=0.0, n=18):
    c, s = math.cos(rot), math.sin(rot)
    return [(cx + rx * math.cos(t) * c - ry * math.sin(t) * s, cy + rx * math.cos(t) * s + ry * math.sin(t) * c)
            for t in (2 * math.pi * i / n for i in range(n))]


def place(pts, at, flip=False, s=1.0):
    """figure space (origin on the ground between the feet, y down) -> screen"""
    ax, ay = at
    return [to_screen(ax + (-x if flip else x) * s, ay + y * s) for x, y in pts]


def stroke(img, pts, colour, width=1):
    im = Image.new('L', (W, H), 0)
    ImageDraw.Draw(im).line([(round(x), round(y)) for x, y in pts], fill=255, width=width)
    img[np.asarray(im) > 0] = colour


def dot(img, x, y, colour, r=0):
    x, y = int(round(x)), int(round(y))
    if -r <= x < W + r and -r <= y < H + r:
        img[max(0, y - r):max(0, y + r + 1), max(0, x - r):max(0, x + r + 1)] = colour
