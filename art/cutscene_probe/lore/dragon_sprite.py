"""The whole dragon as one sprite that grows out of the hand-drawn head, in the head's own language:
light from below in horizontal bands - dark rows 1-2 on top, 3/4 dashes of three in the middle, bright 6676 / 67777 runs
underneath like the jaw - a black outline, the head's crest spikes and horn glyphs. The neck continues the head's neck stub
at the same slope and the same band widths.
    python dragon_sprite.py -> out/dragon_sprite.png
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_erosion
import dragon_head as D

W, H = 228, 152
GROUND = 148
HX, HY = 0, 18
P = {k: np.array(v, np.uint8) for k, v in D.PAL.items()}
SKIN = {str(i): np.array(c, np.uint8) for i, c in enumerate(
    [(14, 6, 10), (30, 10, 16), (50, 16, 20), (74, 24, 24), (100, 34, 28), (132, 50, 34), (166, 74, 44), (196, 104, 60)])}
YY, XX = np.mgrid[0:H, 0:W]

# silhouettes, point by point (canvas pixels). The neck's top edge keeps the stub's slope: 1 down for 3 across.
NECK_BODY = [(56, 30), (71, 35), (86, 40), (100, 45), (130, 46), (160, 48), (176, 53), (190, 58), (200, 64), (198, 76),
             (188, 88), (176, 96), (164, 101), (148, 104), (128, 104), (110, 100), (98, 96), (93, 86), (91, 74), (84, 68),
             (72, 64), (60, 62), (48, 60)]
TAIL = [(186, 60), (200, 62), (212, 72), (220, 88), (222, 106), (216, 124), (204, 136), (188, 142), (172, 144), (160, 142),
        (172, 138), (188, 132), (200, 120), (204, 104), (200, 88), (188, 78)]
FORE = [(98, 76), (106, 72), (114, 76), (116, 88), (114, 100), (110, 112), (104, 124), (104, 134), (110, 146), (86, 148),
        (90, 140), (96, 132), (100, 118), (100, 104), (96, 88)]
FAR_FORE = [(118, 96), (130, 98), (128, 116), (124, 132), (126, 142), (130, 148), (112, 148), (114, 138), (118, 122)]
HIND = [(154, 68), (168, 62), (182, 68), (186, 84), (182, 98), (174, 108), (176, 120), (180, 134), (186, 146), (160, 148),
        (166, 138), (168, 128), (164, 116), (156, 102), (152, 86)]
FAR_HIND = [(186, 96), (198, 98), (200, 116), (204, 132), (208, 148), (190, 148), (192, 136), (188, 118)]
WING = [(106, 52), (112, 32), (122, 16), (136, 6), (152, 2), (192, 0), (186, 12), (210, 18), (196, 30), (210, 42), (190, 44),
        (184, 50), (174, 44), (162, 47), (148, 43), (134, 47), (118, 48)]
WING_BONES = [[(110, 52), (122, 18), (152, 4)], [(152, 4), (192, 1)], [(152, 4), (210, 18)], [(152, 4), (210, 42)],
              [(152, 4), (186, 56)]]
FAR_WING = [(150, 30), (166, 10), (190, 2), (222, 4), (214, 16), (226, 30), (208, 34), (196, 46), (170, 44)]
FAR_BONES = [[(156, 34), (190, 4)], [(190, 4), (222, 4)], [(190, 4), (226, 30)], [(190, 4), (196, 46)]]


def chaikin(pts, n=3):
    p = np.array(pts, float)
    for _ in range(n):
        q = np.roll(p, -1, 0)
        p = np.stack([0.75 * p + 0.25 * q, 0.25 * p + 0.75 * q], 1).reshape(-1, 2)
    return [tuple(v) for v in p]


def mask(pts):
    im = Image.new('L', (W, H), 0)
    ImageDraw.Draw(im).polygon(chaikin(pts), fill=1)
    return np.array(im, bool)


ROWSHIFT = [0, 2, 5, 1, 4, 3, 0, 5, 2, 4, 1, 3]


def dash(a, b, x, y):
    """the head's 333444333: runs of three, each row shifted by its own amount, as typed by hand"""
    return a if ((x + ROWSHIFT[y % 12]) // 3) % 2 == 0 else b


# big forms on the flank: light on the shoulder and the hip, a darker hollow between them, a muscle along the neck
RELIEF = []


def relief(x, y):
    r = 0
    for (cx, cy), (rx, ry), k in RELIEF:
        if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1:
            r = k
    return r


UNDER = ["6676", "67777", "6677", "66766"]


def band_char(d, e, x, y, dark=0):
    """tone for a pixel d rows below the top edge and e rows above the bottom edge, as the head does it"""
    if d == 0 or e == 0:
        return '0'
    if e <= 5:
        s = UNDER[y % 4]
        return str(max(int(s[x % len(s)]) - dark, 1))
    if e <= 8:
        return str(max(int(dash('5', '4', x, y)) - dark, 1))
    if d <= 2:
        return str(max(1, 1))
    if d <= 5:
        return dash('1', '2', x, y)
    if d <= 9:
        return dash('2', '3', x, y)
    rl = relief(x, y)
    a, b = ('4', '5') if rl > 0 else ('2', '3') if rl < 0 else ('3', '4')
    return str(max(int(dash(a, b, x, y)) - dark, 1))


def paint_rows(img, m, dark=0, under=None):
    """fill a part row-band by row-band: distances to its own top and bottom edge in every column"""
    ys, xs = np.nonzero(m)
    top = np.full(W, H)
    bot = np.full(W, -1)
    for x in np.unique(xs):
        col = np.nonzero(m[:, x])[0]
        top[x], bot[x] = col.min(), col.max()
    for y, x in zip(ys, xs):
        d, e = y - top[x], bot[x] - y
        side = not (m[y, x - 1] and m[y, x + 1]) if 0 < x < W - 1 else True
        c = '0' if side else band_char(d, e, x, y, dark)
        if c == '0' and under is not None and under[y, x] and d > 0 and e > 0:
            c = '2'                                       # over another part: a crease, not a black line
        img[y, x] = P[c]


def paint_leg(img, m, dark=0, under=None, root=None):
    """a leg faces the fire in front of it: bright on its front (left) edge, dark behind, plates down the front"""
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        row = np.nonzero(m[y])[0]
        seg = row[(row <= x)]
        l = x - seg[np.nonzero(np.diff(np.r_[-9, seg]) > 1)[0][-1]] if len(seg) else 0
        r = 0
        while x + r + 1 < W and m[y, x + r + 1]:
            r += 1
        bottom = not m[min(y + 1, H - 1), x]
        top = not m[max(y - 1, 0), x]
        if l == 0 or r == 0 or bottom or (top and (root is None or not root[y, x])):
            c = '0'
            if under is not None and under[y, x] and not bottom:
                c = '2'
        elif l <= 2:
            c = UNDER[y % 4][(y // 2) % 4]
        elif l <= 4:
            c = dash('5', '6', y, x)
        elif r <= 2:
            c = '1'
        elif r <= 4:
            c = dash('1', '2', y, x)
        else:
            c = dash('3', '4', y, x)
        if dark and c != '0':
            c = str(max(int(c) - dark, 1))
        img[y, x] = P[c]


def paint_wing(img, m, bones_list, dark=0):
    from scipy.ndimage import distance_transform_edt
    bm = np.zeros((H, W), bool)
    for b in bones_list:
        for (x0, y0), (x1, y1) in zip(b[:-1], b[1:]):
            for t in np.linspace(0, 1, 200):
                bm[int(round(y0 + (y1 - y0) * t)), int(round(x0 + (x1 - x0) * t))] = True
    d = distance_transform_edt(~bm)
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        low = y + 1 >= H or not m[y + 1, x]
        edge = not (m[y - 1, x] and m[y, x - 1] and m[y, x + 1])
        if low:
            c = '6' if not dark else '4'                  # the trailing edge catches the fire from below
        elif edge:
            c = '0'
        elif d[y, x] < 3:
            c = '4'
        elif d[y, x] < 7:
            c = dash('3', '4', x, y)
        elif d[y, x] < 12:
            c = dash('2', '3', x, y)
        else:
            c = '2'
        if dark and c not in '0':
            c = str(max(int(c) - dark, 1))
        img[y, x] = SKIN[c]


def bone(img, pts, w):
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for t in np.linspace(0, 1, n):
            x, y = int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t))
            for k in range(-w - 1, w + 2):
                c = '0' if abs(k) == w + 1 else '2' if k == -w else '5' if k == w else '3'
                if 0 <= y + k < H:
                    img[y + k, x] = P[c]


def put(img, y, x, s):
    for i, ch in enumerate(s):
        if ch != '.' and 0 <= y < H and 0 <= x + i < W:
            img[y, x + i] = P[ch]


def spike(img, x, y, h):
    """the head's crest spike, grown to height h, leaning back"""
    rows = ["0", "0j0", "0jH0", "0jHh0", "0jjHh0", "0jjHhh0", "0jjHHhh0"][:h]
    for k, s in enumerate(rows):
        put(img, y - h + k, x - len(s) // 2 + (h - k) // 3, s)


def claws(img, x, y, n):
    for i in range(n):
        cx = x + i * 6
        put(img, y - 2, cx + 1, '000')
        put(img, y - 1, cx - 1, '0jjH0')
        put(img, y, cx - 3, '0jjHh0')


def main():
    from dragon_body import HEAD_EXTRA
    img = np.zeros((H, W, 3), np.uint8)
    v = np.clip(1 - np.hypot((XX - 80) / 200, (YY - 160) / 120), 0, 1)
    img[:] = (np.array([10, 6, 10]) + v[..., None] ** 1.5 * np.array([110, 40, 22])).astype(np.uint8)
    img[GROUND:] = P['1']
    img[GROUND] = P['3']
    drawn = np.zeros((H, W), bool)
    fw = mask(FAR_WING)
    paint_wing(img, fw, FAR_BONES, dark=1)
    for b in FAR_BONES:
        bone(img, b, 1)
    drawn |= fw
    for pts in (FAR_FORE, FAR_HIND):
        m = mask(pts)
        paint_leg(img, m, dark=2, under=drawn)
        drawn |= m
    t = mask(TAIL)
    paint_rows(img, t, under=drawn)
    drawn |= t
    body = mask(NECK_BODY)
    paint_rows(img, body, under=drawn)
    top = np.array([np.nonzero(body[:, x])[0].min() if body[:, x].any() else H for x in range(W)])
    for x, h in ((78, 4), (88, 5), (98, 5), (110, 6), (193, 4)):
        spike(img, x, top[x], h)
    drawn |= body
    for pts in (HIND, FORE):
        m = mask(pts)
        root = m & (YY < np.nonzero(m.any(1))[0].min() + 8)
        paint_leg(img, m, under=drawn, root=root)
        drawn |= m
    for x, n in ((86, 3), (114, 2), (162, 3), (192, 2)):
        claws(img, x, GROUND - 1, n)
    wm = mask(WING)
    paint_wing(img, wm, WING_BONES)
    for b in WING_BONES:
        bone(img, b, 2 if b is WING_BONES[0] else 1)
    put(img, 0, 150, "00"); put(img, 1, 149, "0jH0"); put(img, 2, 150, "0Hh0")   # the claw at the bend of the wing
    tt = np.array([np.nonzero(t[:, x])[0].min() if t[:, x].any() else H for x in range(W)])
    for x, h in ((204, 6), (212, 6), (218, 5), (221, 4)):
        spike(img, x, tt[x], h)
    # the head, whole, with its extra horns; its neck stub hands over to the body's neck at x 60
    spr = np.zeros((D.H0, D.W0, 4), np.uint8)
    for y, segs in D.ROWS.items():
        for x, s in segs:
            for i, ch in enumerate(s):
                if x + i < D.W0 and ch != '.':
                    spr[y, x + i, :3] = P[ch]
                    spr[y, x + i, 3] = 255
    for y, x, st in D.CREST + [(a, b, c) for a, b, c in HEAD_EXTRA]:
        for i, ch in enumerate(st):
            if x + i < D.W0:
                spr[y, x + i, :3] = P[ch]
                spr[y, x + i, 3] = 255
    hy, hx = np.mgrid[0:D.H0, 0:D.W0]
    # behind the jaw hinge the body's neck takes over; the skull and horns stay whole
    keep = (spr[..., 3] > 0) & ((hy <= 8) | ((hy <= 20) & (hx < 60)) | (hx < 50))
    img[HY:HY + D.H0, HX:HX + D.W0][keep] = spr[..., :3][keep]
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')
    Image.fromarray(img).resize((W * 5, H * 5), Image.NEAREST).save(os.path.join(out, 'dragon_sprite.png'))


if __name__ == '__main__':
    main()
