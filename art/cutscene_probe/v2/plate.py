"""The user's prologue frame cut into what the animation needs: the background without the big flags and without the knight,
and the knight on a layer of his own."""
import os
import numpy as np
import cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, '..', 'ref', 'warrior_prologue_user_ref.webp')
PW, PH = 1520, 656            # the picture above the subtitle bar

FLAGS = [   # the cloth of the five big flags, traced by hand
    [(0, 206), (40, 212), (72, 224), (98, 240), (94, 266), (72, 272), (58, 258), (28, 254), (0, 250)],
    [(244, 148), (270, 148), (322, 154), (348, 168), (356, 198), (338, 204), (320, 190), (300, 200), (280, 196), (262, 202), (244, 194)],
    [(658, 188), (702, 186), (738, 188), (764, 196), (770, 216), (756, 222), (768, 236), (750, 240), (732, 232), (720, 236), (690, 236), (660, 238)],
    [(1028, 96), (1048, 95), (1066, 102), (1080, 112), (1072, 122), (1090, 142), (1078, 150), (1064, 140), (1050, 144), (1034, 138), (1018, 138), (1022, 116)],
    [(1214, 166), (1242, 172), (1270, 168), (1316, 170), (1316, 208), (1302, 218), (1284, 212), (1260, 218), (1218, 218)]]
# the poles stay: they are the pikes of the people who brought it down (tail end -> iron head)
PIKES = [((287, 336), (250, 150)), ((657, 340), (665, 190)), ((946, 342), (1034, 106)), ((1234, 326), (1221, 172))]
KNIGHT = [(996, 364), (1043, 370), (1050, 398), (1042, 412), (1074, 416), (1088, 448), (1076, 460), (1076, 538), (1060, 544),
          (1008, 542), (944, 541), (942, 527), (974, 505), (954, 497), (976, 470), (984, 432), (948, 418), (950, 400), (984, 400), (994, 382)]


def load():
    im = np.asarray(Image.open(REF).convert('RGB'))
    return im[:PH, :PW].copy(), im[655:783, :PW].copy()


def cut():
    plate, bar = load()
    r, g, b = (plate[..., i].astype(int) for i in range(3))
    red = (r - g > 9) & (r - b > 14) & (r > 34)
    cloth = np.zeros((PH, PW), np.uint8)
    for i, poly in enumerate(FLAGS):
        one = np.zeros((PH, PW), np.uint8)
        cv2.fillPoly(one, [np.array(poly)], 255)
        if i in (2, 4):                      # over the horns and the spine: by colour
            one[~red] = 0
        cloth = np.maximum(cloth, one)
    cloth = cv2.dilate(cloth, np.ones((5, 5), np.uint8))
    bg = cv2.inpaint(plate, cloth, 6, cv2.INPAINT_TELEA)
    # grain back on what was painted over, or it reads as a smudge
    rng = np.random.default_rng(3)
    grain = rng.integers(-5, 6, (PH // 2, PW // 2)).repeat(2, 0).repeat(2, 1)
    soft = cloth > 0
    bg[soft] = np.clip(bg[soft].astype(int) + grain[soft][:, None], 0, 255)
    for tail, head in PIKES:
        dx, dy = head[0] - tail[0], head[1] - tail[1]
        d = np.hypot(dx, dy)
        ux, uy = dx / d, dy / d
        cv2.line(bg, tail, head, (34, 24, 22), 6)
        cv2.line(bg, (tail[0] + 2, tail[1]), (head[0] + 2, head[1]), (112, 76, 50), 1)
        tip = (int(head[0] + ux * 22), int(head[1] + uy * 22))
        side = [(int(head[0] - uy * 6), int(head[1] + ux * 6)), tip, (int(head[0] + uy * 6), int(head[1] - ux * 6)), (int(head[0] - ux * 5), int(head[1] - uy * 5))]
        cv2.fillPoly(bg, [np.array(side)], (62, 56, 62))
        cv2.line(bg, side[0], tip, (128, 108, 94), 1)

    # the knight: a rough outline, refined by what differs from the field painted in behind him
    hole = np.zeros((PH, PW), np.uint8)
    cv2.fillPoly(hole, [np.array(KNIGHT)], 255)
    behind = cv2.inpaint(bg, cv2.dilate(hole, np.ones((19, 19), np.uint8)), 9, cv2.INPAINT_TELEA)
    gc = np.where(hole > 0, cv2.GC_PR_FGD, cv2.GC_BGD).astype(np.uint8)
    gc[cv2.erode(hole, np.ones((13, 13), np.uint8)) > 0] = cv2.GC_PR_FGD
    bgm, fgm = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(bg, gc, None, bgm, fgm, 6, cv2.GC_INIT_WITH_MASK)
    alpha = np.where((gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    sword = np.zeros_like(alpha)
    cv2.line(sword, (1068, 420), (1068, 538), 255, 9)            # the thin blade and grip the cut tends to lose
    cv2.line(sword, (1052, 452), (1084, 452), 255, 8)
    alpha = np.maximum(alpha, sword)
    knight = np.dstack([bg, alpha])
    keep = cv2.dilate(np.maximum(alpha, hole), np.ones((11, 11), np.uint8)) > 0
    back = bg.copy()
    back[keep] = behind[keep]
    back[keep] = np.clip(back[keep].astype(int) + grain[keep][:, None], 0, 255)
    return back.astype(np.uint8), knight, bar.copy()
