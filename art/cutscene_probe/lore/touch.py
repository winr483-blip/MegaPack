"""Shot 3: the touch, through his own eyes. Kneeling, the half sword across his knees, the red-corded hilt in his left fist;
his right thumb and fingers run along the blade and wipe the soot off. The clean steel shows the sky - and then a dawn that
is not this night's. White: the first memory begins. Built on the accepted close-up's hands (prologue.py), relit by the rift.
    python touch.py look.png [frames]      python touch.py  -> out/warrior_lore_touch
"""
import sys
import numpy as np
import kit
from kit import A, W, H, BS, ease, span, clamp, lerp
import fx
import prologue as P

N = 72
WIPE = (8, 46)
DAWN = (44, 60)
WHITE = 58

# the rift's cold light from high above instead of a campfire
P.SKIN = [(14, 10, 14), (38, 26, 30), (86, 62, 66), (150, 118, 124), (206, 186, 214)]
P.CLOTH = [(8, 8, 14), (16, 16, 26), (28, 28, 42), (50, 48, 70), (84, 78, 110)]
SOOT = [(16, 14, 16), (26, 22, 24), (38, 32, 32)]
RED = [(40, 8, 12), (96, 20, 24), (170, 40, 36), (220, 80, 56)]
N1 = fx.noise(H, W, 3, 410)


def background(f):
    yy, xx = fx.YY, fx.XX
    v = np.clip(1 - yy / 260, 0, 1) ** 2 * 0.55 + (N1 - 0.5) * 0.08
    img = fx.ramp_at([(6, 6, 12), (12, 12, 22), (20, 18, 36), (34, 28, 58), (52, 42, 86)], np.clip(v, 0, 1))
    grass = (yy > 150) & (np.abs(np.sin(xx * 0.9 + N1 * 9)) < 0.12) & (BS < 0.5)
    img[grass] = (18, 24, 26)
    return img


def blade(img, f, pos, dy):
    """the half blade: soot ahead of his fingers, bright steel behind them, the snapped end jagged"""
    BU, BN, BL0, BL1 = P.BU, P.BN, P.BL0, P.BL1
    q0, q1 = BL0 + A([0, dy]), BL1 + A([0, dy])
    jag = [q1 + BN * 7, q1 + BU * 3 + BN * 2, q1 - BU * 4, q1 + BU * 2 - BN * 4, q1 - BU * 3 - BN * 9]
    bm = P.WA.fill_poly([q0 + BN * 7, *jag, q0 - BN * 9])
    xx, yy = fx.XX, fx.YY
    across = (xx - q0[0]) * BN[0] + (yy - q0[1]) * BN[1]
    along = ((xx - q0[0]) * BU[0] + (yy - q0[1]) * BU[1]) / P.BLEN
    clean = bm & (along < pos)
    dirty = bm & ~clean
    img[dirty] = SOOT[1]
    img[dirty & (N1 > 0.55)] = SOOT[2]
    img[dirty & (N1 < 0.35)] = SOOT[0]
    img[clean] = (40, 40, 60)
    bevel = clean & (across > 2.5)
    img[bevel] = (86, 84, 120)
    sky = np.exp(-((along - 0.3) / 0.2) ** 2)                    # the rift's violet in the flat of the blade
    img[clean & ~bevel & (sky * 0.8 > BS)] = (110, 96, 170)
    img[clean & (np.abs(across - 2.5) < 0.6)] = (24, 22, 36)
    dawn = ease(span(f, *DAWN))                                    # and then a sunrise that is not in this sky
    if dawn > 0:                                               # a small upside-down world in the steel: peaks, a pink sky, a sun
        band = clean & (np.abs(along - 0.55) < 0.45 * dawn)
        v = np.clip((across + 9) / 16, 0, 1)                         # 0 at the spine, 1 at the edge
        peaks = 0.32 + 0.12 * np.abs(np.sin(along * 38)) + 0.06 * np.sin(along * 97)
        sky_c = fx.ramp_at([(120, 70, 110), (200, 110, 110), (240, 160, 110), (255, 214, 150)], v)
        img[band] = sky_c[band]
        img[band & (v < peaks)] = (70, 52, 92)
        img[band & (v < peaks - 0.05) & (BS < 0.5)] = (52, 40, 76)
        sun = band & (np.hypot((along - 0.6) * P.BLEN, across - 1.0) < 3.5)
        img[sun] = (255, 246, 220)
        img[band & ~P.up(band)] = (255, 236, 200)
    edge = bm & ~P.up(bm)
    img[edge & clean] = (230, 232, 246)
    img[edge & dirty] = SOOT[2]
    img[bm & ~P.down(bm)] = (12, 10, 16)
    for q in jag[1:4]:
        P.dot(img, q, 2, (200, 200, 220))
    return clean


def cord(img, f, dy):
    """the red cord off the pommel, hanging, swinging a little"""
    pom = P.BL0 + A([0, dy]) - P.BU * 70
    pts = [pom]
    for i in range(1, 6):
        pts.append(pts[-1] + A([np.sin(f * 0.12 + i * 0.6) * 1.5, 6.0]))
    m = kit.raster(kit.sweep(pts, [3.0, 2.8, 2.6, 2.4, 2.0, 1.6], 6))
    img[m] = RED[1]
    img[m & ~P.left(m)] = RED[2]
    for s in (-1.5, 1.5):
        e = kit.raster(kit.sweep([pts[-1], pts[-1] + A([s, 7.0])], [1.4, 0.8], 3))
        img[e] = RED[1]


def frame(f):
    dy = 0.0
    img = background(f)
    P.knees(img, dy)
    t = ease(span(f, *WIPE))
    pos = 0.06 + 0.88 * t
    blade(img, f, pos, dy)
    P.draw_left(img, dy)
    cord(img, f, dy)
    c = P.BL0 + P.BU * P.BLEN * min(pos, 0.9) + P.BN * 1.0
    lift = ease(span(f, WIPE[1], WIPE[1] + 8))                     # done: the hand comes off the blade
    c = c + A([0.0, 30.0 * lift]) + P.BU * 10 * lift
    w, fore = P.arm(img, P.SHOULDER_R, c - P.BN * 19 + P.BU * 3, A([1.0, 0.3]), dy)
    P.grip(img, c, w, fore, -1, 8.5, 15.0, scars=True)
    if WIPE[0] <= f < WIPE[1]:                                     # soot falling off under his fingers
        r = np.random.default_rng(f)
        for _ in range(6):
            p = c + P.BU * r.uniform(-14, 4) + A([0, r.uniform(4, 20)])
            kit.dot(img, p, 1, SOOT[2])
    if f >= WHITE - 6:
        kit.glow(img, *(P.BL0 + P.BU * P.BLEN * 0.55), 90 * ease(span(f, WHITE - 6, N)), (255, 230, 190), 2.0)
    if f >= WHITE:
        kit.fade(img, span(f, WHITE, N - 2), (255, 246, 226))
    kit.bars(img)
    kit.subtitles(img, f, [(4, 56, ['Я стёр с него копоть, и в чистой стали', 'увидел не своё небо, а чужой рассвет.'])])
    return img


def main():
    if len(sys.argv) > 1:
        picks = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [6, 20, 34, 46, 54, 64]
        kit.sheet(frame, picks, sys.argv[1])
        return
    print(kit.write('warrior_lore_touch', [frame(f) for f in range(N)]))


if __name__ == '__main__':
    main()
