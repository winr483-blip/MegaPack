"""The whole dragon around the hand-drawn head, in the head's own manner: the same palette, the tones lying in short dashed
bands lit from the fire below, a dark outline, scales and belly plates placed one by one, horn-coloured spikes and claws.
The silhouette points are placed by hand; nothing here is noise.
    python dragon_body.py -> out/dragon_full.png
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_erosion
import dragon_head as D
import dragon_detail as DD
from scipy.ndimage import distance_transform_edt

CW, CH = 320, 196
GROUND = 182
HX, HY = 34, 22
P = {k: np.array(v, np.uint8) for k, v in D.PAL.items()}
TONE = [P[str(i)] for i in range(8)]
# wing skin: the body ramp pulled toward red and darker, so it reads as thin skin, not scale
SKIN = [np.array(c, np.uint8) for c in [(14, 6, 10), (30, 10, 16), (50, 16, 20), (74, 24, 24), (100, 34, 28), (132, 50, 34),
                                        (166, 74, 44), (196, 104, 60)]]

# hand-placed silhouettes. Each part: points, spine (for the form light), lit side sign, tone range
PARTS = [
    ('wing_back', [(174, 62), (184, 40), (200, 22), (222, 10), (248, 6), (270, 4), (264, 18), (286, 22), (296, 34), (278, 36), (288, 50),
              (296, 66), (274, 62), (268, 76), (254, 70), (240, 80), (230, 68), (210, 74), (194, 70)], None, 0, (1, 3)),
    ('far_fore', [(150, 116), (166, 118), (168, 134), (160, 152), (158, 168), (166, 178), (162, 182), (144, 182), (146, 170),
                  (148, 150), (152, 134)], [(158, 118), (156, 150), (154, 180)], 1, (1, 3)),
    ('far_hind', [(236, 112), (256, 110), (266, 128), (262, 146), (272, 168), (278, 180), (256, 182), (256, 170), (248, 150),
                  (240, 132)], [(248, 112), (256, 146), (266, 180)], 1, (1, 3)),
    ('tail', [(236, 70), (256, 74), (276, 82), (292, 94), (304, 110), (310, 128), (306, 146), (296, 160), (282, 170), (268, 176),
              (254, 178), (256, 172), (270, 166), (282, 156), (290, 142), (290, 126), (284, 112), (272, 102), (254, 96),
              (236, 96)], [(236, 84), (270, 90), (296, 112), (300, 140), (284, 164), (256, 176)], -1, (1, 6)),
    ('body', [(112, 64), (126, 52), (146, 46), (170, 46), (196, 52), (222, 62), (242, 72), (252, 86), (250, 104), (238, 118),
              (220, 128), (196, 134), (168, 136), (142, 132), (122, 122), (110, 106), (106, 86)], None, 1, (1, 7)),
    ('neck', [(92, 34), (106, 30), (118, 36), (128, 48), (134, 64), (134, 84), (124, 100), (112, 108), (104, 96), (100, 80),
              (96, 68), (90, 60)], [(98, 48), (116, 54), (126, 74), (120, 100)], 1, (1, 7)),
    ('hind', [(206, 84), (226, 78), (246, 84), (256, 100), (254, 120), (244, 136), (236, 146), (242, 164), (252, 176),
              (256, 182), (226, 182), (226, 174), (232, 166), (224, 150), (212, 132), (202, 112)],
     [(226, 86), (232, 124), (234, 150), (240, 178)], 1, (2, 7)),
    ('wing', [(132, 70), (138, 44), (150, 24), (166, 10), (182, 4), (228, 0), (222, 14), (248, 20), (232, 34), (246, 48),
              (226, 50), (222, 64), (198, 58), (174, 64), (152, 72)], None, 0, (2, 5)),
    ('fore', [(112, 90), (120, 80), (136, 78), (148, 88), (150, 116), (142, 134), (134, 150), (132, 166), (138, 176), (140, 182), (110, 182),
              (112, 174), (118, 166), (120, 148), (124, 132), (118, 114)], [(132, 94), (134, 132), (126, 178)], 1, (2, 7)),
]
WING_BONES_FAR = [(lambda L: [[(x + 34, y + 4) for x, y in b] for b in L])([[(146, 60), (158, 30), (180, 12), (214, 2)], [(214, 2), (236, 0)], [(214, 2), (252, 18)], [(214, 2), (262, 30), (262, 62)],
              [(214, 2), (234, 72)], [(214, 2), (206, 76)]])][0]
WING_BONES = [[(136, 64), (150, 26), (182, 6)], [(182, 6), (228, 2)], [(182, 6), (246, 22)], [(182, 6), (244, 48)],
              [(182, 6), (220, 62)]]
CREASES = []


def chaikin(pts, n=3):
    p = np.array(pts, float)
    for _ in range(n):
        q = np.roll(p, -1, 0)
        p = np.stack([0.75 * p + 0.25 * q, 0.25 * p + 0.75 * q], 1).reshape(-1, 2)
    return [tuple(v) for v in p]


def poly_mask(pts):
    pts = chaikin(pts)
    im = Image.new('L', (CW, CH), 0)
    ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1)
    return np.array(im, bool)


YY, XX = np.mgrid[0:CH, 0:CW]
DASH = (((XX + (YY % 2) * 2) // 3) % 2) * 0.55 - 0.27      # the head's "333444333" dashes


def along(spine):
    best = np.full((CH, CW), 1e9)
    U = np.zeros((CH, CW))
    V = np.zeros((CH, CW))
    acc = 0.0
    for (ax, ay), (bx, by) in zip(spine[:-1], spine[1:]):
        dx, dy = bx - ax, by - ay
        L = np.hypot(dx, dy) + 1e-6
        t = np.clip(((XX - ax) * dx + (YY - ay) * dy) / L ** 2, 0, 1)
        d = np.hypot(XX - ax - dx * t, YY - ay - dy * t)
        cr = ((XX - ax) * dy - (YY - ay) * dx) / L
        sel = d < best
        best[sel], U[sel], V[sel] = d[sel], acc + t[sel] * L, cr[sel]
        acc += L
    return U, V


def shade(img, m, lo, hi, ramp=TONE, spine=None, sign=1, plates_every=0, gamma=1.1):
    """tones in short dashed bands like the head. With a spine: light across the part (lit side = sign).
    Without: light from below (fire on the ground)."""
    from scipy.ndimage import distance_transform_edt
    if spine is None:
        ys = np.nonzero(m.any(1))[0]
        v = np.clip((YY - ys.min()) / max(ys.max() - ys.min(), 1), 0, 1)
        U = XX.astype(float)
    else:
        U, V = along(spine)
        d = distance_transform_edt(m)
        v = np.clip((sign * V / (np.abs(V) + d + 1e-6) + 1) / 2, 0, 1)
    val = lo + (hi - lo) * v ** gamma
    fr = val - np.floor(val)
    near = np.abs(fr - 0.5) < 0.16                      # dashes only where two bands meet, like on the head
    q = np.clip(np.floor(val + 0.5 + np.where(near, DASH * 1.4, 0)), lo, hi).astype(int)
    img[m] = np.stack(ramp)[q][m]
    if plates_every:                                    # plates on the lit band, a seam across every few pixels
        band = m & (v > 0.72)
        seam = band & (np.floor(U) % plates_every == 0)
        img[seam] = TONE[max(hi - 2, 1)]


def put(img, y, x, s):
    for i, ch in enumerate(s):
        if ch != '.' and 0 <= x + i < CW and 0 <= y < CH:
            img[y, x + i] = P[ch]


def spike(img, x, y, h, lean=1):
    """a horn-coloured spike standing on (x, y), h tall, leaning back"""
    for k in range(h):
        w = max(1, (h - k) * 2 // 3)
        x0 = x - w // 2 + (k * lean) // 3
        row = '0' + ('j' + 'H' * max(w - 2, 0) + 'h' if w >= 2 else 'H') + '0'
        put(img, y - k, x0, row)
    put(img, y - h, x + (h * lean) // 3, '0')


def claws(img, x, y, n=3):
    """three toes on the front of the foot, each claw hooking forward and down to the ground"""
    for i in range(n):
        cx = x + i * 6
        put(img, y - 3, cx + 1, '000')
        put(img, y - 2, cx - 1, '0jjH0')
        put(img, y - 1, cx - 3, '0jjHh0')
        put(img, y, cx - 4, '00hh0')


def scales(img, m, every=7, rows=5, lo_y=0, hi_y=CH):
    """single scale plates: a light top, a dark lower lip; staggered rows"""
    for y in range(lo_y, hi_y, rows):
        off = (y // rows) % 2 * (every // 2)
        for x in range(off, CW - 5, every):
            if m[y, x] and m[min(y + 2, CH - 1), min(x + 4, CW - 1)] and m[y, max(x - 1, 0)]:
                base = img[y, x].astype(int)
                light = np.clip(base * 1.25 + 8, 0, 255).astype(np.uint8)
                dark = (base * 0.62).astype(np.uint8)
                img[y, x + 1:x + 3] = light
                img[y + 1, x] = dark
                img[y + 1, x + 3] = dark
                img[y + 2, x + 1:x + 3] = dark


def plates(img, m, line, every=6):
    """belly plates like the jaw underside: bright bands with a darker seam; line(x) is the plates' upper edge"""
    band = m & (YY >= line(XX)) & ~(m & ~binary_erosion(m))
    seam = band & ((XX - YY // 3) % every == 0)
    img[band & ~seam & (img.sum(-1) > 0)] = np.where(((XX + YY) % 2 == 0)[band & ~seam & (img.sum(-1) > 0)][:, None],
                                                    TONE[6], TONE[7])
    img[seam] = TONE[5]


# extra head pieces, in head pixels: a cheek horn swept back along the jaw, a nose horn, two little spikes behind the brow
HEAD_EXTRA = [
    (9, 12, "0"), (10, 11, "0j0"), (11, 10, "0jH0"),
    (4, 42, "0"), (5, 41, "0j0"), (6, 40, "0jH0"), (5, 45, "0"), (6, 44, "0j0"),
    (17, 47, "000"), (18, 45, "00jjH00"), (19, 44, "0jjHHhh000"), (20, 45, "0HHhhhhhh00"), (21, 47, "00hhhhhhh00"),
    (22, 50, "000hhhh0"), (23, 54, "0000"),
]


def bones(img, pts, w=2):
    """a wing bone: horn-coloured, light along its upper side, outlined"""
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for t in np.linspace(0, 1, n):
            x, y = int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t))
            for k in range(-w - 1, w + 2):
                c = '0' if abs(k) == w + 1 else ('2' if k == -w else ('3' if k < w else '5'))
                if 0 <= y + k < CH and 0 <= x < CW:
                    img[y + k, x] = P[c]


def main():
    img = np.zeros((CH, CW, 3), np.uint8)
    v = np.clip(1 - np.hypot((XX - 120) / 260, (YY - 200) / 150), 0, 1)
    img[:] = (np.array([10, 6, 10]) + v[..., None] ** 1.5 * np.array([110, 40, 22])).astype(np.uint8)
    img[GROUND:] = TONE[1]
    img[GROUND] = TONE[3]
    bg = img.copy()
    drawn = np.zeros((CH, CW), bool)
    MASK = {}
    for name, pts, spine, sign, (lo, hi) in PARTS:
        if name == 'wing':                                  # back spikes go under the near wing
            for x, y, h in ((108, 30, 5), (118, 34, 6), (127, 44, 6), (134, 58, 6), (146, 47, 7), (160, 46, 8), (174, 47, 8), (188, 50, 8), (202, 55, 7), (216, 60, 7), (230, 66, 6), (250, 76, 6), (266, 80, 6), (280, 88, 5),
                            (292, 98, 5), (302, 112, 4), (306, 128, 4)):
                spike(img, x, y, h)
        m = poly_mask(pts)
        if name.startswith('wing') and name != 'wing_far':
            from scipy.ndimage import distance_transform_edt
            bm = np.zeros((CH, CW), bool)
            tmp = img.copy()
            WB = WING_BONES if name == 'wing' else WING_BONES_FAR
            for bpts in WB:
                bones(tmp, bpts, 1)
            bm = np.any(tmp != img, axis=2)
            d = distance_transform_edt(~bm)
            val = lo + (hi - lo) * (1 - np.clip(d / 16, 0, 1)) ** 1.3 + (YY / CH) * 1.2
            fr = val - np.floor(val)
            q = np.clip(np.floor(val + 0.5 + np.where(np.abs(fr - 0.5) < 0.16, DASH * 1.4, 0)), lo, hi + 1).astype(int)
            img[m] = np.stack(SKIN)[q][m]
            low = m & ~np.roll(m, -1, 0)
            img[low] = SKIN[6]
            img[m & ~binary_erosion(m) & ~low] = TONE[0]
            for bpts in WB:
                bones(img, bpts, 2 if bpts is WB[0] else 1)
            wx, wy = WB[0][-1]
            if name == 'wing':
                DD.veins(img, m, (wx, wy), [(236, 10), (238, 34), (232, 52), (208, 58)], SKIN[2])
                DD.tears(img, m, bg, [(238, 44, 2.5), (214, 56, 2.0), (247, 26, 1.6)])
                for bpts in WB:
                    bones(img, bpts, 2 if bpts is WB[0] else 1)
            else:
                DD.tears(img, m, bg, [(276, 60, 2.5), (290, 40, 1.8)])
            DD.thumb_claw(img, wx - 1, wy + 2, P)
            drawn |= m
            MASK[name] = m
            continue
        plates_every = {'neck': 5, 'tail': 6, 'body': 7}.get(name, 0)
        if name == 'body':
            shade(img, m, 1, 5, spine=[(112, 84), (160, 74), (210, 80), (250, 96)], sign=-1, gamma=2.2)
            sel = m & (YY > np.interp(XX, [106, 140, 200, 250], [104, 122, 124, 100]))
            # belly plates in the jaw's manner: rows of 6 and 7 in runs, a dark seam between plates
            run = ((XX + (YY % 3) * 2) // 4) % 2
            img[sel] = np.where(run[sel][:, None] == 0, TONE[6], TONE[7])
            top_row = sel & ~np.roll(sel, 1, 0)
            img[top_row] = TONE[5]
            img[sel & ((XX - YY // 4) % 8 == 0)] = TONE[4]
            spine, sign = [(112, 84), (160, 74), (210, 80), (250, 96)], -1
            plate_band = sel
        else:
            shade(img, m, lo, hi, spine=spine, sign=sign, plates_every=plates_every)
            plate_band = np.zeros_like(m)
        U, V = along(spine)
        half = np.abs(V) + distance_transform_edt(m)
        big = name in ('body', 'tail', 'neck')
        DD.scales(img, m & ~plate_band, U, V, half, TONE, lit_sign=sign, step=(8, 5) if big else (6, 4),
                  skip_lit=0.55, seed=len(name))
        Um = np.where(m, U, np.nan)
        root = None
        if name in ('fore', 'hind', 'far_fore', 'far_hind', 'tail'):
            root = m & (U < 12)
        elif name == 'neck':
            root = m & (U > np.nanmax(Um) - 16)
        DD.soft_edge(img, m, drawn, TONE, root)
        drawn |= m
        MASK[name] = m
        for c in CREASES:
            for (x0, y0), (x1, y1) in zip(c[:-1], c[1:]):
                for t in np.linspace(0, 1, 40):
                    x, y = int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t)
                    if m[y, x] and name in ('body', 'neck', 'hind'):
                        img[y, x] = (img[y, x] * 0.6).astype(np.uint8)
    for x, y in ((112, 181), (146, 181), (229, 181), (259, 181)):
        claws(img, x, y)
    spike(img, 148, 102, 5)
    spike(img, 250, 104, 5)
    for sc in ([(104, 60), (110, 66), (118, 69)], [(150, 92), (158, 95), (164, 95)], [(228, 100), (233, 108)]):
        DD.scar(img, sc, TONE)
    DD.tail_blade(img, 246, 171, P)
    DD.spear(img, (188, 104), (252, 22), MASK['body'] & ~MASK['wing'])
    spr = D.sprite()
    for y, x, st in HEAD_EXTRA:
        for i, ch in enumerate(st):
            spr[y, x + i, :3] = P[ch]
            spr[y, x + i, 3] = 255
    a = spr[..., 3] > 0
    img[HY:HY + D.H0, HX:HX + D.W0][a] = spr[..., :3][a]
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')
    Image.fromarray(img).resize((CW * 4, CH * 4), Image.NEAREST).save(os.path.join(out, 'dragon_full.png'))


if __name__ == '__main__':
    main()
