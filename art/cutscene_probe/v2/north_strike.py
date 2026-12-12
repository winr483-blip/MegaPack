"""Test shot of the new approach (North): the beast takes the double, the man comes from behind. 4.5 s, five cuts.
python north_strike.py            -> out/north_strike.gif + .mp4
python north_strike.py sheet.png  -> a few frames side by side"""
import math
import os
import subprocess
import sys
import numpy as np
from PIL import Image

import cel
from cel import W, H, XX, YY, mask, paint, ell, stroke, dot
import hero
import others

FPS, N = 24, 108
GROUND = 226
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0
BM = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]


def pines(img, seed, base, hmin, hmax, step, colour, snow):
    rng = np.random.default_rng(seed)
    x = -20.0
    while x < W + 20:
        h = rng.uniform(hmin, hmax)
        y, w = base - h, h * 0.2
        tiers = 6
        left, right = [], []
        for t in range(1, tiers + 1):
            yy = y + h * t / tiers
            ww = w * (0.35 + 0.75 * t / tiers)
            left += [(x - ww, yy + rng.uniform(-2, 3)), (x - ww * 0.35, yy - 4)]
            right += [(x + ww, yy + rng.uniform(-2, 3)), (x + ww * 0.35, yy - 4)]
        paint(img, [[(x, y)] + right + [(x, base)] + left[::-1]], 'beast', 0, line=False, flat=colour)
        for t in range(2, tiers + 1, 2):
            yy = y + h * t / tiers
            ww = w * (0.35 + 0.75 * t / tiers)
            stroke(img, [(x - ww * 0.8, yy - 2), (x - ww * 0.3, yy - 6)], snow)
        x += rng.uniform(step * 0.6, step * 1.4)


def backdrop(fire_x):
    img = np.zeros((H, W, 3), np.uint8)
    cols = np.array([(10, 13, 28), (16, 22, 42), (26, 36, 62), (38, 52, 84)], np.float32)
    v = np.clip(YY / 170.0, 0, 1) * 3
    i = np.clip((v + BM - 0.5).round(), 0, 3).astype(int)
    img[:] = cols[i].astype(np.uint8)
    for x, y, r, c in ((84, 48, 17, (58, 76, 112)), (84, 48, 13, (206, 220, 240)), (89, 44, 11, (226, 236, 250))):
        paint(img, [ell(x, y, r, r)], 'steel', 0, line=False, flat=c)
    pines(img, 3, 190, 60, 110, 26, (26, 36, 60), (52, 68, 102))
    pines(img, 11, 204, 90, 160, 62, (13, 17, 32), (44, 58, 88))
    # the broken wall of an old post station
    top = [(148, 206), (150, 178), (168, 172), (176, 180), (196, 166), (220, 168), (226, 184), (250, 186), (262, 170),
           (300, 164), (310, 176), (332, 178), (344, 196), (356, 206)]
    paint(img, [top], 'cloth', 0, line=True, flat=(34, 38, 58))
    for row, y in enumerate(range(178, 206, 7)):
        for x in range(154 + (row % 2) * 8, 342, 17):
            if mask([top])[y - 3, x]:
                stroke(img, [(x, y), (x + 12, y)], (48, 54, 78))
    for p in zip(top[:-1], top[1:]):
        stroke(img, [(p[0][0], p[0][1] - 1), (p[1][0], p[1][1] - 1)], (150, 170, 208), 2)
    # snow, with the fire's pool of light in three flat steps
    img[YY >= 206] = (88, 104, 142)
    img[(YY >= 206) & (YY < 209)] = (130, 148, 186)
    img[YY >= 238] = (70, 84, 120)
    d = ((XX - fire_x) / 118.0) ** 2 + ((YY - GROUND) / 30.0) ** 2
    for lim, c in ((1.0, (112, 104, 132)), (0.45, (160, 116, 112)), (0.14, (214, 140, 96))):
        img[(d + (BM - 0.5) * (0.5 * lim) < lim) & (YY >= 209)] = c
    for x0, y0, x1 in ((20, 250, 120), (170, 258, 250), (300, 246, 380), (60, 219, 130), (400, 254, 470)):
        stroke(img, [(x0, y0), ((x0 + x1) / 2, y0 - 2), (x1, y0)], (130, 148, 186))
    return img


def fire(img, x, f, out=False):
    for k, (dx, a) in enumerate(((-11, 0.35), (10, -0.4))):
        paint(img, [cel.capsule((x + dx, GROUND - 2), (x - dx * 0.7, GROUND - 6), 3, 2.5)], 'wood', 0)
    if out:
        return
    ph = (f // 2) * 1.7
    for h, w, c in ((30, 11, (196, 70, 30)), (22, 8, (246, 142, 44)), (13, 5, (255, 226, 130))):
        s, t = math.sin(ph + h) * 4, math.cos(ph * 1.3 + h) * 3
        flame = [(x - w, GROUND - 4), (x - w * 0.7 + t, GROUND - h * 0.5), (x - w * 0.15, GROUND - h * 0.45),
                 (x + s, GROUND - h), (x + w * 0.35, GROUND - h * 0.5), (x + w * 0.9 - t, GROUND - h * 0.65), (x + w, GROUND - 4)]
        paint(img, [flame], 'red', 0, line=False, flat=c)
    for k in range(9):
        a = (f * 1.5 + k * 13) % 48
        dot(img, x + math.sin(k * 2.1 + a * 0.13) * (4 + a * 0.3), GROUND - 14 - a * 1.6, (255, 170, 70) if a < 30 else (170, 80, 50))


def snowfall(img, f, front):
    rng = np.random.default_rng(5 if front else 9)
    for _ in range(46 if front else 150):
        x, y, v = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0.6, 1.0)
        speed = (3.0 if front else 1.2) * v
        yy = (y + f * speed) % H
        xx = (x - f * speed * 0.8 + math.sin((f + x) * 0.07) * 3) % W
        if front:
            stroke(img, [(xx, yy), (xx - 2, yy + 2)], (206, 220, 246))
        else:
            dot(img, xx, yy, (146, 164, 204))


def burst(img, x, y, age, n, seed, colours, spread=3.6, grav=0.22):
    rng = np.random.default_rng(seed)
    for k in range(n):
        a, v = rng.uniform(-math.pi, 0.25), rng.uniform(1.2, spread)
        px, py = x + math.cos(a) * v * age, y + math.sin(a) * v * age + grav * age * age * 0.5
        if py < GROUND + 14 and age < 9 + k % 9:
            c = colours[k % len(colours)]
            stroke(img, [(px, py), (px - math.cos(a) * 3, py - math.sin(a) * 3)], c, 2 if k % 5 == 0 else 1)


def shake(img, dx, dy):
    return np.asarray(Image.fromarray(img).transform((W, H), Image.AFFINE, (1, 0, dx, 0, 1, dy), Image.NEAREST)).copy()


def smear(img, cx, cy, a0, a1, r0, r1):
    """the arc the blade went through in one drawing: thin at the tail, broad at the head"""
    def arc(rin, rout, colour):
        n = 22
        outer, inner = [], []
        for i in range(n + 1):
            t = i / n
            a = math.radians(a0 + (a1 - a0) * t)
            outer.append((cx + math.cos(a) * rout, cy + math.sin(a) * rout))
            thick = (rout - rin) * math.sin(math.pi * min(0.92, t * 0.95)) * t ** 1.4
            inner.append((cx + math.cos(a) * (rout - thick), cy + math.sin(a) * (rout - thick)))
        paint(img, [outer + inner[::-1]], 'steel', 0, line=False, flat=colour)
    arc(r0, r1, (122, 156, 214))
    arc(r0 + (r1 - r0) * 0.3, r1 - 2, (210, 230, 255))
    arc(r1 - (r1 - r0) * 0.3, r1 - 3, (255, 255, 255))


def eyes(f):
    """close-up: under the hood, the fire in his eyes, then they open"""
    img = np.zeros((H, W, 3), np.uint8)
    img[:] = (12, 14, 26)
    img[(((XX - 440) / 210.0) ** 2 + ((YY - 190) / 150.0) ** 2 + (BM - 0.5) * 0.1) < 1] = (44, 30, 40)
    opened = f >= 50
    paint(img, [[(96, 270), (78, 130), (104, 54), (180, 14), (300, 10), (382, 52), (410, 130), (392, 270)]], 'coat', 1)
    paint(img, [[(130, 250), (120, 130), (150, 76), (240, 56), (330, 74), (362, 128), (350, 250)]], 'coatf', 0)
    paint(img, [[(146, 108), (240, 88), (338, 108), (342, 196), (240, 214), (142, 196)]], 'skin', 1, rim=False)
    paint(img, [[(146, 108), (240, 88), (338, 108), (338, 124), (240, 112), (146, 126)]], 'skin', 0, line=False, flat=(62, 40, 46))
    paint(img, [[(232, 128), (250, 128), (262, 176), (244, 182), (236, 176)]], 'skin', 0, line=False, flat=(196, 134, 98))
    for cx, side in ((192, -1), (292, 1)):
        lift = 0 if opened else 5
        white = [(cx - 25, 148), (cx - 8, 139 + lift), (cx + 12, 139 + lift), (cx + 26, 147), (cx + 8, 156), (cx - 12, 155)]
        paint(img, [white], 'bone', 0, line=False, flat=(186, 168, 160))
        ix = cx + 6
        clip = mask([white])
        for r, c in ((9, (60, 34, 30)), (7, (128, 72, 36)), (4, (20, 10, 12))):
            img[mask([ell(ix, 148, r, r)]) & clip] = c
        if opened:
            dot(img, ix + 4, 144, (255, 236, 190), 1)
            dot(img, ix + 5, 151, (246, 140, 60) if (f // 3) % 2 else (255, 182, 90))
        stroke(img, [(cx - 27, 149), (cx - 8, 138 + lift), (cx + 12, 138 + lift), (cx + 28, 147)], (24, 12, 18), 4)
        stroke(img, [(cx - 12, 157), (cx + 8, 158), (cx + 22, 152)], (132, 82, 68))
        drop = 7 if opened else 0
        brow = [(cx - side * -30, 122), (cx, 118 + drop // 2), (cx - side * 24, 124 + drop)]
        stroke(img, brow, (38, 22, 26), 6)
    stroke(img, [(318, 166), (334, 182)], (232, 176, 140), 2)                            # an old scar
    paint(img, [[(138, 186), (196, 178), (240, 190), (290, 178), (346, 186), (352, 270), (132, 270)]], 'red', 1)
    for x0, y0, x1, y1 in ((160, 206, 232, 220), (252, 222, 330, 204), (180, 240, 300, 246)):
        stroke(img, [(x0, y0), (x1, y1)], (78, 20, 28), 3)
    ridge = [(x, 236 + 9 * math.sin(x * 0.021) + (8 if (x // 13) % 2 else 0) + (x * 5) % 7) for x in range(70, 420, 13)]
    paint(img, [[(60, 270)] + ridge + [(430, 270)]], 'fur', 1)
    for x in range(84, 408, 11):
        y = 250 + (x * 13) % 11
        stroke(img, [(x, y), (x - 5, y + 9)], (84, 70, 68), 2)
        stroke(img, [(x + 4, y - 4), (x + 1, y + 2)], (170, 152, 130), 1)
    for k, x in enumerate((168, 184, 330)):
        stroke(img, [(x, 92), (x - 6 + k * 3, 118 + k * 5), (x - 14 + (f // 4) % 2 * 2, 138 + k * 6)], (30, 18, 20), 2)
    return img


def scene_frame(f):
    """one drawing of the story at frame f (figures change on twos)"""
    g = f // 2 * 2
    if 44 <= f < 56:
        img = eyes(f)
        snowfall(img, f, True)
        return img
    if f < 44:
        fx = 356
        img = backdrop(fx)
        snowfall(img, f, False)
        sit = (300, GROUND)
        fire(img, fx, f)
        if f < 28:                                                       # the eyes, then the shape, then it sinks to spring
            others.sitter(img, sit, hands=(f // 8) % 2 * 2)
            if f < 12:
                if f >= 4 and f != 9:
                    for ex in (84, 96):
                        dot(img, ex, 196, (255, 208, 80), 1)
            else:
                others.beast(img, 'crouch' if f < 20 else 'coil', (82 if f < 20 else 78, GROUND), warm=1)
        elif f < 34:                                                     # in the air
            x, y = {28: (108, 214), 30: (162, 194), 32: (218, 196)}[g]
            others.sitter(img, sit)
            others.beast(img, 'leap', (x, y))
            for k in range(5):
                stroke(img, [(x - 96 - k * 7, y - 26 - k * 11), (x - 54 - k * 7, y - 34 - k * 11)], (146, 164, 204))
            burst(img, 70, GROUND - 2, f - 27, 24, 2, ((206, 220, 246), (146, 164, 204)))
        else:                                                            # it lands on an empty coat
            k = 0 if f < 38 else 1 if f < 40 else 2
            others.empty_coat(img, (306, GROUND), k)
            others.beast(img, 'maul', (262, GROUND))
            burst(img, 310, GROUND - 16, f - 33, 70, 4, ((232, 240, 255), (176, 192, 228), (120, 138, 180)))
        snowfall(img, f, True)
        if f in (34, 35):
            img = shake(img, 4 if f == 34 else -3, 2)
        return img
    return strike_frame(f)


ZOOM, MID = 1.45, 274


def strike_frame(f):
    cel.CAM[:] = [ZOOM, MID]
    try:
        return strike_drawing(f)
    finally:
        cel.CAM[:] = [1.0, 240.0]


def strike_drawing(f):
    T = cel.to_screen                                    # effects are placed in the same world as the figures
    Z = ZOOM
    fx = int(T(428, GROUND)[0])
    g = f // 2 * 2
    if f in (68, 69):                                    # the impact: two drawings in black on white
        img = np.zeros((H, W, 3), np.uint8)
        img[:] = (238, 230, 210)
        img[YY >= GROUND] = (196, 180, 172)
        others.beast(img, 'hit', (294, GROUND), flat=(112, 36, 40), eyes=False)
        hero.draw(img, 'strike', (222, GROUND), flat=(8, 6, 12))
        smear(img, *T(264, 160), -140, -2, 46 * Z, 68 * Z)
        stroke(img, [T(244, 204), T(372, 128)], (214, 40, 36), 6)
        stroke(img, [T(278, 184), T(348, 141)], (255, 255, 255), 2)
        burst(img, *T(318, 164), 6, 60, 8, ((8, 6, 12), (150, 24, 30)), 7.0)
        return img
    img = backdrop(fx)
    snowfall(img, f, False)
    fire(img, fx, f)
    others.empty_coat(img, (356, GROUND), 2)
    sway = (0, 3, 1, -2)[(f // 4) % 4]
    if f < 66:                                           # it tears at the coat; behind it something gathers
        others.beast(img, 'maul', (280 + (1 if (f // 3) % 2 else 0), GROUND))
        hero.draw(img, 'coil', (168 + (0 if f < 62 else -5), GROUND), sway=sway)
        if 60 <= f < 66:
            dot(img, *T(168 - 40, GROUND - 40), (255, 255, 255), 2 if f < 63 else 1)
    elif f < 68:                                         # the cut: the blade is only an arc
        others.beast(img, 'maul', (282, GROUND))
        hero.draw(img, 'strike', (214, GROUND), sway=8)
        smear(img, *T(256, 160), -168, -2, 36 * Z, 68 * Z)
        burst(img, *T(166, GROUND - 2), 3, 26, 6, ((232, 240, 255), (146, 164, 204)))
    elif f < 78:                                         # held: both stopped at the moment of contact
        others.beast(img, 'hit', (296, GROUND))
        hero.draw(img, 'strike', (224, GROUND), sway=-4 if f < 74 else 2)
        stroke(img, [T(288, 180), T(350, 142)], (255, 255, 255), 4 if f < 73 else 1)
        burst(img, *T(318, 164), f - 68, 80, 8, ((214, 40, 36), (140, 20, 32), (255, 190, 120)), 5.4)
    elif f < 88:                                         # he goes through
        others.beast(img, 'hit' if f < 82 else 'fall', (296 if f < 82 else 272, GROUND))
        hero.draw(img, 'follow', (362 + (f - 78) // 2 * 2, GROUND), sway=12 - (g - 78))
        burst(img, *T(318, 164), f - 68, 80, 8, ((140, 20, 32), (80, 14, 24)), 5.4)
        burst(img, *T(338, GROUND - 2), f - 77, 30, 12, ((232, 240, 255), (146, 164, 204)))
        if f >= 82:
            burst(img, *T(296, GROUND - 4), f - 81, 40, 14, ((232, 240, 255), (176, 192, 228)))
    else:                                                # stands without looking back; the beast goes to ash
        ash = max(0.0, (f - 94) / 12.0)
        before = img.copy()
        others.beast(img, 'fall', (272, GROUND), eyes=f < 92)
        if ash > 0:
            left = T(194, GROUND)[0]
            ragged = 16 * np.sin(YY * 0.31) + 26 * (np.random.default_rng(1).random((H // 3 + 1, W // 3 + 1)).repeat(3, 0).repeat(3, 1)[:H, :W] - 0.5)
            gone = (XX < left + ash * 250 + ragged) | (np.random.default_rng(2).random((H, W)) < ash * 0.55)
            lost = gone & np.any(img != before, axis=2)
            img[lost] = before[lost]
            ys, xs = np.nonzero(lost)
            for i in range(0, len(ys), 29):
                t = (f - 94) * (0.6 + (i % 7) * 0.2)
                dot(img, xs[i] + t * 5.0, ys[i] - t * 3.0 + math.sin(i) * 3, (110, 92, 100) if i % 5 else (232, 120, 60), i % 11 == 0)
        pose = 'flick' if 92 <= f < 96 else 'stand'
        hero.draw(img, pose, (380, GROUND), sway=sway * 2)
        if 92 <= f < 98:
            burst(img, *T(430, GROUND - 60), f - 91, 16, 20, ((214, 40, 36), (140, 20, 32)), 5.0, 0.8)
    snowfall(img, f, True)
    if 70 <= f < 75:
        img = shake(img, (6, -5, 4, -2, 1)[f - 70], (3, -2, 1, 0, 0)[f - 70])
    return img


def frame(f):
    img = scene_frame(f).copy()
    img[:16] = 0
    img[-16:] = 0
    return img


def main():
    if len(sys.argv) > 1:
        picks = [2, 22, 30, 36, 42, 47, 53, 62, 66, 68, 72, 80, 90, 100]
        sheet = Image.new('RGB', (W * 2 + 6, H * 7 + 36), (255, 0, 255))
        for i, f in enumerate(picks):
            sheet.paste(Image.fromarray(frame(f)), (i % 2 * (W + 6), i // 2 * (H + 6)))
        sheet.save(sys.argv[1])
        return
    os.makedirs(OUT, exist_ok=True)
    raw = b''.join(frame(f).tobytes() for f in range(N))
    base = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-']
    subprocess.run(base + ['-vf', 'scale=1920:1080:flags=neighbor', '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p',
                           os.path.join(OUT, 'north_strike.mp4')], input=raw, check=True)
    subprocess.run(base + ['-filter_complex', 'scale=960:540:flags=neighbor,split[a][b];[a]palettegen=max_colors=128:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle',
                           '-loop', '0', os.path.join(OUT, 'north_strike.gif')], input=raw, check=True)
    print(N, 'frames')


if __name__ == '__main__':
    main()
