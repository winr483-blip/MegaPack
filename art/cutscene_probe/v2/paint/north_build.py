"""N1 v2: a readable ruined post station + foreground that tells what happened here.

Story in the frame: a stone road station with a gable and chimney, roof half gone; the door is torn off and lies in
the snow; three huge claw gouges on the wall by the doorway (the beast is three times a man); a cart abandoned on the
road; footprints lead only in. One traveller warms his hands by a fire inside.
"""
import numpy as np, cv2
from north_plate import *
from shapes import rubble_wall

YB = 404                              # station floor line
FIRE2 = (392, 400)


def poly_mask(pts):
    m = np.zeros((AH, AW), np.uint8)
    cv2.fillPoly(m, [np.int32(pts)], 1)
    return m.astype(np.float32)


def line_mask(p0, p1, th):
    m = np.zeros((AH, AW), np.uint8)
    cv2.line(m, tuple(map(int, p0)), tuple(map(int, p1)), 1, th)
    return m.astype(np.float32)


def stone_from_mask(M, seed, size=10):
    """Fill an arbitrary mask with fieldstones, lit by fire and sky."""
    ys, xs = np.nonzero(M > 0.5)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    _, h_, m_, t_ = rubble_wall(x1 - x0, y1 - y0, seed, size=size)
    hgt = np.zeros((AH, AW), np.float32); mort = hgt.copy(); tone = hgt.copy()
    hgt[y0:y1, x0:x1], mort[y0:y1, x0:x1], tone[y0:y1, x0:x1] = h_, m_, t_
    H = (hgt - mort * 0.6) * M
    img, tot = lit_object(M, H, STONE, STONE_WARM, seed + 1, angle=0, nstr=4, tone=tone * M)
    snowcap(img, M, 5, seed + 2)
    from north_props import icicles
    icicles(img, M, seed + 3, 0.35, 7)
    return img


def station():
    # back long wall with a broken top, window and doorway
    top = ridge(AW, 0, 1, 50, 81)
    wall = poly_mask([(196, YB), (196, 288), (330, 288), (360, 296), (420, 290), (470, 300), (520, 318), (566, 330), (566, YB)])
    yy, xx = np.mgrid[0:AH, 0:AW]
    wall *= ~((yy < 300 + 14 * top) & (xx > 330))
    win = poly_mask([(262, YB - 84), (292, YB - 84), (292, YB - 54), (262, YB - 54)])
    door = poly_mask([(478, YB), (478, YB - 66), (508, YB - 66), (508, YB)])
    wall = np.clip(wall - win - door, 0, 1)
    # gable end wall with chimney
    gable = poly_mask([(140, YB + 2), (140, 288), (184, 222), (226, 288), (226, YB + 2)])
    chim = poly_mask([(150, 262), (150, 196), (172, 196), (172, 246)])
    walls = stone_from_mask(np.clip(wall, 0, 1), 82, 10)
    gab = stone_from_mask(np.clip(gable + chim, 0, 1), 85, 9)
    # window: a broken shutter still hanging on one hinge
    sh = poly_mask([(292, YB - 84), (306, YB - 80), (304, YB - 52), (292, YB - 56)])
    # roof that is left: ridge beam from the gable, rafters, a patch of planks under heavy snow
    R = line_mask((184, 224), (330, 232), 4)
    R = np.maximum(R, line_mask((330, 232), (346, 262), 4))                    # snapped and hanging
    for x0 in (214, 250, 286):
        R = np.maximum(R, line_mask((x0, 226), (x0 - 10, 292), 3))
    R = np.maximum(R, line_mask((322, 232), (338, 280), 3))
    planks = poly_mask([(186, 226), (262, 230), (252, 292), (200, 292)])
    pl_h = (np.sin(np.arange(AH) * 2.1)[:, None] > 0.2) * 0.4 + 0.5              # plank rows
    wood = np.clip(R + planks + sh, 0, 1)
    roof, _ = lit_object(wood, cv2.GaussianBlur(R, (0, 0), 0.8) + planks * pl_h, WOOD, WOOD_WARM, 87, angle=0, nstr=4)
    snowcap(roof, wood, 5, 88)
    from north_props import icicles
    icicles(roof, wood, 89, 0.4, 6)
    # claw gouges by the doorway: three deep diagonal tears, longer than a man is tall
    claws = np.zeros((AH, AW), np.float32)
    for i in range(3):                                         # tapered, slightly curved, on the firelit stones
        x0, y0 = 412 + 9 * i, YB - 96 + 4 * i
        for j in range(26):
            t = j / 25
            w = 1 + int(3.2 * np.sin(t * np.pi))
            x = int(x0 + 18 * t + 4 * t * t); y = int(y0 + 52 * t)
            claws[y:y + 2, x - w // 2:x - w // 2 + w] = 1
    cm = (claws > 0) & (walls[..., 3] > 0)
    walls[cm, :3] = STONE[0]
    lip = np.roll(cm, -1, axis=1) & ~cm & (walls[..., 3] > 0)
    walls[lip, :3] = STONE_WARM[4]
    lip2 = np.roll(cm, 1, axis=0) & ~cm & (walls[..., 3] > 0)
    walls[lip2, :3] = STONE[1]                                                    # fresh broken edge catches light
    foot = np.zeros((AH, AW), np.float32)
    foot[YB - 3:YB + 1, 196:566] = 1; foot[YB - 3:YB + 1, 478:508] = 0; foot[YB - 2:YB + 3, 140:226] = 1
    return walls, gab, roof, foot


def foreground():
    """Torn-off door, barrels, a broken fence, rocks and dead grass: all lit, all snow-capped."""
    items = np.zeros((AH, AW), np.float32); hgt = np.zeros((AH, AW), np.float32)
    door = poly_mask([(470, 430), (516, 416), (522, 428), (476, 444)])             # torn off, lying in the snow
    brace = line_mask((474, 432), (518, 424), 2)
    planks_ = (np.sin(np.arange(AW) * 0.9)[None, :] > 0.6) * 0.35
    items += door; hgt += door * (0.55 + planks_) + brace * 0.4
    for bx, by in ((540, YB + 2), (556, YB + 4)):                                 # two barrels by the wall
        b = np.zeros((AH, AW), np.uint8)
        cv2.rectangle(b, (bx - 7, by - 18), (bx + 7, by), 1, -1); cv2.ellipse(b, (bx, by - 18), (7, 2), 0, 0, 360, 1, -1)
        b = b.astype(np.float32); items = np.maximum(items, b)
        xx = np.arange(AW)[None, :]
        hgt = np.maximum(hgt, b * np.clip(1 - np.abs(xx - bx) / 8, 0, 1) ** 0.5)
    img, _ = lit_object(np.clip(items, 0, 1), hgt, WOOD, WOOD_WARM, 91, angle=80, nstr=4, cold=0.45)
    # iron hoops on the barrels
    for bx, by in ((540, YB + 2), (556, YB + 4)):
        for hy in (by - 14, by - 5):
            img[hy, bx - 7:bx + 8, :3] = STONE[1]; img[hy - 1, bx - 6:bx + 7, :3] = STONE[3]
    snowcap(img, np.clip(items, 0, 1), 2, 92)
    return img


def drifts(masks, seed=97, big=4, scale=4):
    """Snow banked against the foot of everything standing in it: hides the hard cut-out base line."""
    M = np.zeros((AH, AW), bool)
    for m in masks:
        M |= m > 0.5
    below = np.zeros_like(M); below[:-1] = M[1:]
    base = M & ~below                                    # lowest pixel of each run
    r = np.random.default_rng(seed)
    nz = noise(AH, AW, scale, seed, octaves=2)
    img = layer()
    ys, xs = np.nonzero(base)
    for y, x in zip(ys, xs):
        if y < HY + 4:
            continue
        k = int(1 + nz[y, x] * big * min(1, (y - HY) / 110))
        for j in range(k + 1):
            yy = y - k + j + 1
            if 0 <= yy < AH:
                lit = 5 - min(j, 2) if j < 2 else 3
                img[yy, x, :3] = SNOW[lit]; img[yy, x, 3] = 1
    # soften: widen the bank by one pixel either side
    a = img[..., 3] > 0
    for dx in (-1, 1):
        sh = np.roll(a, dx, axis=1) & ~a & (np.roll(img[..., 3], dx, axis=1) > 0)
        img[sh, :3] = SNOW[3]; img[sh, 3] = 1
    return img
