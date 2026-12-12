"""The beast of the north road and the man by the fire (the double that stays an empty coat). One drawing per pose."""
import math
from cel import paint, capsule, ell, place, stroke, dot, INK

# ---------------------------------------------------------------- the beast: faces right, origin on the ground under its belly
# back = the hump's outline from rump to neck; head (x, y, turn); jaw = how far open; legs: (shoulder, joint, paw)
BEAST = {
    'crouch': dict(back=[(-44, -30), (-30, -52), (-8, -62), (14, -56), (30, -38)], head=(42, -30, 0.25), jaw=2,
                   fore=((20, -34), (34, -18), (38, 0)), fore2=((10, -34), (20, -16), (24, 0)),
                   hind=((-32, -30), (-20, -16), (-38, 0)), hind2=((-40, -32), (-32, -14), (-50, 0))),
    'coil': dict(back=[(-50, -22), (-36, -46), (-12, -52), (12, -40), (30, -24)], head=(42, -20, 0.35), jaw=5,
                 fore=((20, -22), (38, -12), (44, 0)), fore2=((10, -22), (26, -10), (30, 0)),
                 hind=((-36, -24), (-18, -20), (-40, 0)), hind2=((-44, -24), (-30, -16), (-54, 0))),
    'leap': dict(back=[(-48, -34), (-30, -60), (-4, -70), (20, -66), (36, -52)], head=(52, -48, 0.15), jaw=10,
                 fore=((26, -50), (48, -34), (70, -30)), fore2=((18, -52), (40, -46), (60, -52)),
                 hind=((-36, -36), (-52, -18), (-70, -6)), hind2=((-42, -40), (-62, -28), (-78, -22))),
    'maul': dict(back=[(-46, -34), (-28, -58), (-4, -64), (18, -52), (32, -34)], head=(46, -22, 0.75), jaw=4,
                 fore=((22, -36), (40, -22), (52, -4)), fore2=((12, -36), (26, -20), (34, -2)),
                 hind=((-34, -32), (-20, -18), (-36, 0)), hind2=((-42, -34), (-36, -14), (-52, 0))),
    'hit': dict(back=[(-44, -24), (-28, -50), (-6, -66), (16, -70), (28, -56)], head=(30, -76, -0.85), jaw=11,
                fore=((22, -48), (44, -40), (56, -52)), fore2=((12, -48), (32, -34), (40, -42)),
                hind=((-32, -28), (-14, -18), (-28, 0)), hind2=((-40, -28), (-28, -12), (-48, 0))),
    'fall': dict(back=[(-46, -12), (-30, -30), (-6, -34), (18, -28), (32, -18)], head=(48, -9, 0.1), jaw=6,
                 fore=((22, -18), (42, -8), (60, -2)), fore2=((12, -18), (30, -6), (44, 0)),
                 hind=((-34, -14), (-48, -6), (-66, 0)), hind2=((-40, -16), (-58, -8), (-74, -3))),
}


def beast(img, pose, at, flip=False, warm=1, flat=None, eyes=True):
    B = BEAST[pose]
    P = lambda pts: [place(pts, at, flip)]
    kw = dict(flat=flat)

    def leg(joints, mat):
        (a, b, c) = joints
        paint(img, P(capsule(a, b, 11, 6)), mat, warm, **kw)
        paint(img, P(capsule(b, (c[0], c[1] - 4), 6, 4)), mat, warm, **kw)
        x, y = c
        paint(img, P([(x - 6, y - 8), (x + 4, y - 7), (x + 11, y - 1), (x + 7, y - 2), (x + 6, y + 0), (x + 1, y - 3), (x - 1, y), (x - 7, y - 2)]), mat, warm, **kw)
        for k in (3, 7, 11):                              # claws
            paint(img, P([(x + k - 3, y - 2), (x + k, y)]), 'bone', 0, line=False, flat=flat or (190, 178, 158))

    leg(B['fore2'], 'beastf')
    leg(B['hind2'], 'beastf')
    back = B['back']
    (rx, ry), (nx, ny) = back[0], back[-1]
    # the tail, then spines standing along the hump, then the body over their roots
    paint(img, P([(rx + 4, ry - 4), (rx - 22, ry - 10), (rx - 34, ry + 2), (rx - 18, ry), (rx - 26, ry + 12), (rx + 2, ry + 10)]), 'beastf', warm, **kw)
    for i in range(len(back) - 1):
        (x0, y0), (x1, y1) = back[i], back[i + 1]
        for t in (0.15, 0.55):
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            paint(img, P([(x - 5, y + 3), (x - 11, y - 14 + 3 * t), (x + 6, y + 1)]), 'beast', warm, **kw)
    body = list(back) + [(nx + 8, ny + 14), (B['fore'][0][0] + 2, B['fore'][0][1] + 16), (0, ry + 8), (B['hind'][0][0] + 8, B['hind'][0][1] + 14), (rx - 2, ry + 12)]
    paint(img, P(body), 'beast', warm, **kw)
    if flat is None:                                      # fur lying along the flank
        for k in range(14):
            x = rx + 8 + k * (nx - rx - 6) / 14.0
            y = min(back[1][1], back[2][1]) + 18 + (k * 37 % 23)
            paint(img, P([(x, y), (x - 6, y + 4)]), 'beast', 0, line=False, flat=(58, 48, 70))
    leg(B['hind'], 'beast')
    # head: a long wedge with a lower jaw of its own
    hx, hy, turn = B['head']
    c, s = math.cos(turn), math.sin(turn)
    R = lambda pts: P([(hx + x * c - y * s, hy + x * s + y * c) for x, y in pts])
    paint(img, P(capsule((nx - 2, ny + 6), (hx - 6 * c, hy - 6 * s), 14, 10)), 'beast', warm, **kw)
    j = B['jaw']
    paint(img, R([(-4, 4), (22, 7 + j), (27, 4 + j), (20, 13 + j), (2, 14), (-8, 9)]), 'beastf', warm, **kw)
    for k in (8, 14, 20):
        paint(img, R([(k, 7 + j * k / 24), (k + 2, 2 + j * k / 24), (k + 4, 8 + j * k / 24)]), 'bone', 0, line=False, flat=flat or (206, 196, 176))
    paint(img, R([(-12, -8), (-2, -13), (10, -8), (28, -3), (30, 2), (24, 5), (6, 5), (-10, 8)]), 'beast', warm, **kw)
    for k in (9, 15, 21, 27):
        paint(img, R([(k - 2, 4), (k, 9), (k + 2, 4)]), 'bone', 0, line=False, flat=flat or (236, 228, 206))
    paint(img, R([(-8, -8), (-18, -24), (0, -12)]), 'beast', warm, **kw)       # ears
    paint(img, R([(-2, -10), (-6, -22), (6, -9)]), 'beastf', warm, **kw)
    leg(B['fore'], 'beast')
    if eyes:
        (ex, ey), = [R([(9, -4)])[0][0]]
        dot(img, ex, ey, (255, 208, 80))
        dot(img, ex + (-1 if flip else 1), ey, (255, 240, 190))
        dot(img, ex - (-1 if flip else 1), ey, (214, 96, 40))


def head_point(pose, at, flip=False):
    """where the neck is: what the blade must cross"""
    hx, hy, _ = BEAST[pose]['head']
    nx, ny = BEAST[pose]['back'][-1]
    return place([((hx + nx) / 2, (hy + ny) / 2 + 6)], at, flip)[0]


# ---------------------------------------------------------------- the man by the fire: cross-legged, hands to the warmth
def sitter(img, at, hands=0, warm=1, flat=None):
    P = lambda pts: [place(pts, at)]
    kw = dict(flat=flat)
    paint(img, P([(-30, 0), (-32, -12), (-18, -20), (4, -18), (6, 0)]), 'coatf', warm, **kw)              # the coat's tail on the snow
    paint(img, P(capsule((-10, -14), (22, -18), 9, 7)), 'pantsf', warm, **kw)                             # far leg, folded
    paint(img, P([(-16, -8), (-22, -36), (-14, -54), (0, -58), (10, -48), (10, -26), (4, -10)]), 'coat', warm, **kw)   # back, bent to the fire
    paint(img, P(capsule((-8, -12), (20, -9), 10, 7)), 'pants', warm, **kw)                               # near leg across
    paint(img, P([(12, -16), (26, -14), (32, -6), (32, -2), (14, -2)]), 'boot', warm, **kw)
    d = hands
    paint(img, P(capsule((-2, -44), (10, -28), 7.5, 6)), 'coat', warm, **kw)                              # near arm: down to the elbow...
    paint(img, P(capsule((10, -28), (26 + d, -34 - d), 6, 3.8)), 'coat', warm, **kw)                      # ...and forward to the fire
    for k, (ox, oy) in enumerate(((0, 0), (-1, -5))):                                                     # two open hands, thumbs up
        x, y = 30 + d + ox, -35 - d + oy
        paint(img, P([(x - 4, y - 2), (x + 3, y - 3), (x + 6, y - 1), (x + 3, y + 2), (x - 3, y + 3)]), 'skin', warm, **kw)
        paint(img, P([(x - 2, y - 3), (x, y - 6), (x + 1, y - 2)]), 'skin', warm, line=False, **kw)
    x, y = 4, -66
    paint(img, P([(x - 8, y - 12), (x + 5, y - 13), (x + 12, y - 5), (x + 11, y + 8), (x + 3, y + 13), (x - 9, y + 11), (x - 13, y)]), 'coat', warm, **kw)
    paint(img, P([(x + 2, y - 7), (x + 9, y - 3), (x + 12, y + 2), (x + 9, y + 4), (x + 9, y + 8), (x + 3, y + 8)]), 'skin', warm, line=False, **kw)
    paint(img, P([(x + 2, y + 5), (x + 10, y + 4), (x + 8, y + 10), (x + 1, y + 10)]), 'red', warm, **kw)
    paint(img, P([(-16, -54), (-12, -60), (-2, -60), (10, -56), (14, -50), (6, -46), (0, -49), (-8, -45), (-14, -48)]), 'fur', warm, **kw)


def empty_coat(img, at, k, warm=1, flat=None):
    """what is left when the claws meet nobody: k = 0 still standing, 1 folding, 2 flat on the snow"""
    P = lambda pts: [place(pts, at)]
    kw = dict(flat=flat)
    body = [[(-34, 0), (-30, -14), (-22, -40), (-8, -56), (12, -52), (8, -32), (16, -14), (24, -4), (6, 0)],
            [(-40, 0), (-34, -12), (-20, -20), (-6, -34), (14, -24), (16, -14), (28, -8), (32, 0), (4, -3)],
            [(-42, 0), (-34, -6), (-18, -9), (-4, -7), (10, -12), (22, -6), (34, -4), (36, 0), (0, -2)]][k]
    hood = [[(-6, -66), (8, -72), (18, -62), (14, -50), (2, -52)],
            [(2, -40), (16, -44), (24, -32), (16, -24), (6, -28)],
            [(18, -12), (32, -13), (40, -4), (30, 0), (20, -2)]][k]
    paint(img, P(body), 'coat', warm, **kw)
    paint(img, P(hood), 'coat', warm, **kw)
    if k == 0:
        paint(img, P([(0, -62), (10, -66), (13, -58), (5, -55)]), 'coatf', 0, line=False, flat=flat or (8, 8, 14))  # nobody inside
    fx, fy = ((-14, -52), (-10, -30), (-20, -8))[k]
    paint(img, P([(fx - 6, fy + 3), (fx, fy - 6), (fx + 12, fy - 5), (fx + 20, fy + 1), (fx + 10, fy + 5), (fx, fy + 4)]), 'fur', warm, **kw)
