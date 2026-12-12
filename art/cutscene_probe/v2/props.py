"""What tells the story, drawn on the plate's own 2 px grid: who brought the beast down (the ballista, the bolt in its skull,
the pikes), what it cost (the fallen, their shields), and who is left (the camp under the tail, a man walking back to it).
Everything human stays small: the monster is the size of the picture."""
import math
import numpy as np
from PIL import Image, ImageDraw

PW, PH = 1520, 656
GLOW = (815, 320)                       # the light in the picture: edges facing it are warm
DARK, MID, RIM = (16, 13, 18), (40, 30, 28), (176, 112, 60)
IRON, WOOD = (78, 72, 78), (62, 43, 30)


def layer():
    return Image.new('RGBA', (PW // 2, PH // 2), (0, 0, 0, 0))


def poly(d, pts, colour):
    d.polygon([(x / 2, y / 2) for x, y in pts], fill=colour + (255,))


def line(d, pts, colour, w=2):
    d.line([(x / 2, y / 2) for x, y in pts], fill=colour + (255,), width=max(1, int(w / 2)))


def rimmed(im, cx, strength=1.0):
    """a warm edge on the side of each shape that looks at the glow"""
    a = np.asarray(im).copy()
    m = a[..., 3] > 0
    side = 1 if cx < GLOW[0] else -1
    edge = m & ~np.roll(m, -side, axis=1)
    top = m & ~np.roll(m, 1, axis=0)
    for e, k in ((top, 0.45), (edge, 0.8)):
        for c in range(3):
            v = a[..., c].astype(float)
            v[e] = v[e] * (1 - k * strength) + RIM[c] * k * strength
            a[..., c] = v.astype(np.uint8)
    return Image.fromarray(a)


def shield(d, x, y, w, lean):
    """a kite shield driven point first into the ground, or left leaning"""
    def P(px, py):
        return (x + px * w + lean * (-py) * w, y + py * w)
    outline = [P(-0.6, -1.9), P(-0.3, -2.05), P(0.3, -2.05), P(0.62, -1.9), P(0.55, -1.0), P(0.28, -0.35), P(0.0, 0.0), P(-0.28, -0.35), P(-0.55, -1.0)]
    poly(d, outline, (30, 22, 24))
    poly(d, [P(-0.45, -1.8), P(0.45, -1.8), P(0.4, -1.05), P(0.0, -0.3), P(-0.4, -1.05)], (66, 30, 28))
    poly(d, [P(-0.07, -1.8), P(0.07, -1.8), P(0.06, -0.4), P(-0.06, -0.4)], (128, 102, 76))
    poly(d, [P(-0.42, -1.36), P(0.42, -1.36), P(0.41, -1.2), P(-0.41, -1.2)], (128, 102, 76))
    line(d, [P(0.62, -1.9), P(0.55, -1.0), P(0.28, -0.35)], (112, 92, 82), 3)
    line(d, [P(-0.3, -1.65), P(-0.08, -1.45)], (20, 14, 16), 2)
    line(d, [P(0.12, -0.95), P(0.3, -0.75)], (20, 14, 16), 2)


def helmet(d, x, y, r):
    poly(d, [(x - r, y), (x - r * 0.7, y - r * 0.9), (x + r * 0.3, y - r * 1.05), (x + r, y - r * 0.4), (x + r, y)], (50, 44, 50))
    line(d, [(x - r * 0.2, y - r * 0.5), (x + r * 0.9, y - r * 0.4)], (20, 16, 20), 3)


def fallen(d, x, y, s, flip=1):
    """a man lying where he dropped: legs, a body in mail, the helmet rolled a little off"""
    P = lambda pts: [(x + px * s * flip, y + py * s) for px, py in pts]
    poly(d, P([(-30, 0), (-28, -6), (-12, -9), (-8, -2)]), MID)
    poly(d, P([(-14, -2), (-12, -12), (10, -14), (20, -8), (18, 0), (-2, 1)]), (46, 36, 36))
    line(d, P([(4, -11), (14, -20), (22, -18)]), DARK, 5 * s)
    poly(d, P([(18, -8), (24, -14), (32, -11), (30, -3), (22, -2)]), IRON)
    poly(d, P([(-6, -13), (8, -15), (2, -6), (-20, -3), (-24, -6)]), (72, 26, 24))       # his cloak


def broken_sword(d, x, y, s, lean):
    line(d, [(x, y), (x + lean * s, y - 30 * s)], (132, 122, 120), 5 * s)
    line(d, [(x + lean * s - 8 * s, y - 27 * s), (x + lean * s + 8 * s, y - 33 * s)], WOOD, 5 * s)
    line(d, [(x + lean * s, y - 31 * s), (x + lean * 1.3 * s, y - 42 * s)], (44, 28, 22), 5 * s)


def ballista(d, x, y):
    """the thing that did it: a heavy bolt-thrower on its sledge, still aimed at the head"""
    line(d, [(x - 62, y - 4), (x + 52, y - 4)], WOOD, 8)                                      # the sledge
    line(d, [(x - 30, y - 6), (x - 2, y - 46), (x + 26, y - 6)], WOOD, 8)                     # its A-frame
    for wx in (x - 46, x + 40):
        pts = [(wx + math.cos(t) * 13, y - 11 + math.sin(t) * 13) for t in np.linspace(0, 2 * math.pi, 14)]
        poly(d, pts, DARK)
        line(d, [(wx - 9, y - 20), (wx + 9, y - 2)], WOOD, 3)
        line(d, [(wx + 9, y - 20), (wx - 9, y - 2)], WOOD, 3)
    line(d, [(x - 66, y - 34), (x + 58, y - 70)], (78, 52, 34), 10)                           # the long stock, raised
    limb_up = [(x + 46, y - 68), (x + 44, y - 92), (x + 32, y - 108), (x + 16, y - 116)]       # two limbs curving back
    limb_dn = [(x + 46, y - 66), (x + 58, y - 46), (x + 56, y - 28), (x + 44, y - 16)]
    for limb in (limb_up, limb_dn):
        line(d, limb, DARK, 10)
        line(d, limb[1:], (92, 66, 46), 4)
    line(d, [limb_up[-1], (x - 40, y - 42), limb_dn[-1]], (168, 142, 108), 2)                 # the slack string
    line(d, [(x - 66, y - 34), (x - 78, y - 30)], IRON, 8)                                    # the winch
    for k in range(3):                                                                        # bolts left beside it
        line(d, [(x - 100 + k * 9, y - 2), (x - 90 + k * 9, y - 44)], (96, 66, 44), 4)
        poly(d, [(x - 93 + k * 9, y - 44), (x - 88 + k * 9, y - 56), (x - 85 + k * 9, y - 43)], (128, 116, 112))


def skull_bolt(d):
    """the same kind of bolt, deep in the skull"""
    line(d, [(556, 182), (646, 256)], (24, 17, 16), 11)
    line(d, [(557, 180), (647, 254)], (122, 82, 50), 3)
    for k in (0, 11):                                     # short dark fletching, split and ragged
        poly(d, [(556 + k, 182 + k * 0.82), (546 + k, 172 + k * 0.82), (568 + k, 191 + k * 0.82)], (84, 36, 32))
        poly(d, [(556 + k, 182 + k * 0.82), (556 + k, 170 + k * 0.82), (568 + k, 191 + k * 0.82)], (58, 26, 26))
    for a, b in (((648, 256), (668, 250)), ((648, 256), (656, 276)), ((648, 256), (634, 268))):     # the bone split round it
        line(d, [a, b], (26, 20, 22), 3)


def tent(d, x, y, w, h):
    poly(d, [(x - w / 2 - 6, y), (x - 2, y - h), (x + 2, y - h), (x + w / 2 + 6, y)], (40, 28, 30))
    poly(d, [(x, y - h), (x + w / 2, y - 2), (x + w * 0.12, y - 2)], (86, 56, 42))
    poly(d, [(x, y - h), (x - w / 2, y - 2), (x - w * 0.3, y - 2)], (60, 42, 38))
    poly(d, [(x - w * 0.1, y - 1), (x - 1, y - h * 0.5), (x + w * 0.09, y - 1)], (188, 108, 50))
    line(d, [(x, y - h - 8), (x, y - h + 2)], WOOD, 3)
    line(d, [(x - w / 2 - 14, y), (x - w / 2 - 2, y - h * 0.35)], (70, 58, 52), 2)


def man(d, x, y, h, step=0, torch=False, sit=False):
    """far off: a few pixels, but a head, a back and two legs"""
    top = y - h * (0.7 if sit else 1.0)
    poly(d, [(x - 3, top), (x + 3, top), (x + 3, top + 6), (x - 3, top + 6)], (64, 50, 44))
    poly(d, [(x - 5, top + 6), (x + 5, top + 6), (x + 4, y - h * 0.32), (x - 4, y - h * 0.32)], DARK)
    if sit:
        line(d, [(x - 2, y - h * 0.32), (x + 9, y - 4), (x + 10, y)], DARK, 4)
    else:
        line(d, [(x - 2, y - h * 0.34), (x - 3 - step, y)], DARK, 4)
        line(d, [(x + 2, y - h * 0.34), (x + 3 + step, y)], DARK, 4)
    if torch:
        line(d, [(x + 4, top + 10), (x + 10, top - 2)], WOOD, 3)


def still():
    """the props that never move, as two layers: the far field (with the monster) and the near ground"""
    far = []
    im = layer(); d = ImageDraw.Draw(im); ballista(d, 160, 382); far.append(rimmed(im, 160))
    im = layer(); d = ImageDraw.Draw(im); skull_bolt(d); far.append(rimmed(im, 600, 0.6))
    im = layer(); d = ImageDraw.Draw(im)
    fallen(d, 372, 386, 1.1); helmet(d, 426, 390, 9); shield(d, 312, 390, 14, 0.18)
    broken_sword(d, 566, 392, 0.9, 8); shield(d, 752, 376, 9, -0.3)
    line(d, [(470, 372), (540, 350)], WOOD, 4); line(d, [(546, 348), (560, 356)], WOOD, 4)    # a snapped pike
    far.append(rimmed(im, 400))
    im = layer(); d = ImageDraw.Draw(im)
    fallen(d, 1152, 374, 0.9, -1); shield(d, 1200, 380, 10, 0.35); broken_sword(d, 918, 374, 0.8, -7)
    for x, h, w in ((1394, 42, 58), (1452, 34, 48), (1496, 28, 38)):
        tent(d, x, 336, w, h)
    man(d, 1418, 351, 30, sit=True); man(d, 1446, 352, 28, sit=True); man(d, 1362, 343, 34)
    line(d, [(1452, 302), (1452, 268)], WOOD, 3)
    far.append(rimmed(im, 1400, 0.7))

    im = layer(); d = ImageDraw.Draw(im)
    shield(d, 236, 592, 27, 0.32); helmet(d, 770, 580, 17); shield(d, 1416, 598, 21, -0.24)
    broken_sword(d, 640, 584, 1.5, -9)
    line(d, [(1112, 590), (1232, 556)], WOOD, 8); poly(d, [(1232, 556), (1258, 548), (1238, 566)], IRON)
    line(d, [(1262, 596), (1330, 590)], WOOD, 8)
    near = rimmed(im, 500, 0.6)
    return far, near


def banner(img_d, f):
    """the victors' one banner over their camp, as small as a banner is next to that"""
    pts = [(1452, 268), (1452 + 9, 270 + math.sin(f * 0.5) * 2), (1452 + 20, 268 + math.sin(f * 0.5 - 1.2) * 3),
           (1452 + 19, 278 + math.sin(f * 0.5 - 1.2) * 3), (1452 + 9, 281 + math.sin(f * 0.5) * 2), (1452, 280)]
    poly(img_d, pts, (132, 40, 30))
