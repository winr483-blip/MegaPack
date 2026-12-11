# DR-OS v2 mascot: the otter saboteur. Hand-pixelled: silhouettes are given row by row (span tables),
# features are hand-drawn character blocks. No ellipses or polygon fills.
# Frame 76x76, OLED palette, facing left (the speech bubble sits on the left of the screen).
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FW, FH = 76, 76
def hx(s): s = s.lstrip('#'); return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)
COL = {'k': hx('#060908'), '1': hx('#B4FF96'), '2': hx('#48E870'), '3': hx('#1F8A3E'), '4': hx('#0F3F1F'),
       '5': hx('#0A2614'), 'r': hx('#FF4545'), 's': hx('#A81C26'), 't': hx('#4A0E14')}

def spans(table):
    """{y: (x0, x1)} -> mask"""
    m = np.zeros((FH, FW), bool)
    for y, (a, b) in table.items(): m[y, a:b + 1] = True
    return m

def rows_to_table(y0, rows):
    return {y0 + i: r for i, r in enumerate(rows)}

def blit(img, x, y, art, mask=None):
    """Hand-drawn block: '.' leaves the pixel, any palette key paints it."""
    for j, row in enumerate(art.strip('\n').split('\n')):
        for i, c in enumerate(row):
            if c != '.' and 0 <= x + i < FW and 0 <= y + j < FH:
                if mask is None or mask[y + j, x + i]: img[y + j, x + i] = COL[c]

def sh(m, dx, dy):
    o = np.zeros_like(m)
    ys = slice(max(dy, 0), FH + min(dy, 0)); yd = slice(max(-dy, 0), FH + min(-dy, 0))
    xs = slice(max(dx, 0), FW + min(dx, 0)); xd = slice(max(-dx, 0), FW + min(-dx, 0))
    o[ys, xs] = m[yd, xd]; return o

def edge(m): return m & ~(sh(m, 1, 0) & sh(m, -1, 0) & sh(m, 0, 1) & sh(m, 0, -1))

def shade(img, m, base, lit, dark, deep=None):
    """Fur shading by hand rules: base fill, 1px lit rim top-left, 2px shade bottom-right."""
    img[m] = COL[base]
    img[m & ~sh(m, 2, 2) & ~sh(m, -1, -1)] = COL[dark]
    if deep: img[m & ~sh(m, 1, 1) & ~sh(m, -1, -1)] = COL[deep]
    img[m & ~sh(m, 1, 1) & sh(m, -1, -1)] = COL[lit]

# ------------------------------------------------------------------ silhouettes (hand span tables)
HEAD = rows_to_table(8, [
    (30, 46), (26, 50), (24, 53), (22, 55), (21, 56), (20, 57), (19, 58), (18, 58), (18, 59), (17, 59),   # 8-17
    (17, 59), (17, 59), (17, 59), (17, 59), (16, 59), (15, 59),                                         # 18-23
    (14, 59), (12, 59), (10, 58), (8, 58), (7, 58), (6, 57), (6, 57), (6, 56), (6, 56), (7, 55),         # 24-33
    (8, 55), (9, 54), (11, 54), (13, 53), (15, 53), (17, 52), (18, 51), (19, 50), (21, 49), (23, 48),    # 34-43
    (26, 46), (29, 44)])                                                                               # 44-45
CAP = rows_to_table(8, [
    (30, 46), (26, 50), (24, 53), (22, 55), (21, 56), (20, 57), (19, 58), (18, 58), (18, 59), (17, 59),
    (17, 59), (17, 59), (17, 59), (17, 59), (16, 59), (15, 59),
    (49, 59), (49, 59), (49, 58), (50, 58), (50, 58), (50, 57), (50, 57), (50, 56), (50, 56), (50, 55),   # ear flap
    (50, 55), (50, 54), (51, 54), (51, 53)])
EAR = rows_to_table(9, [(53, 57), (52, 59), (52, 60), (52, 61), (53, 61), (54, 61), (55, 60)])
EAR_UP = rows_to_table(5, [(55, 57), (54, 58), (53, 59), (53, 60), (52, 61), (52, 61), (53, 61), (54, 61), (55, 60)])
BODY = rows_to_table(43, [
    (24, 52), (21, 56), (19, 58), (17, 60), (15, 62), (14, 63), (13, 64), (12, 65), (12, 65), (11, 66),   # 43-52
    (11, 66), (11, 66), (11, 67), (10, 67), (10, 67), (10, 67), (10, 68), (10, 68), (9, 68), (9, 68),    # 53-62
    (9, 68), (9, 69), (9, 69), (9, 69), (8, 69), (8, 69), (8, 70), (8, 70), (8, 70), (8, 70), (8, 70),   # 63-73
    (8, 70), (8, 70)])                                                                                 # 74-75
TAIL = rows_to_table(46, [
    (68, 71), (67, 73), (67, 74), (67, 74), (67, 74), (67, 74), (67, 73), (67, 73), (67, 73), (67, 73),
    (67, 72), (67, 72), (67, 72), (67, 72), (67, 72), (66, 72), (66, 72), (66, 72), (66, 72), (66, 72),
    (66, 72), (66, 72), (66, 72), (66, 72), (66, 72), (66, 72), (66, 72), (66, 72), (66, 72), (66, 72)])
# pale fur: muzzle, cheeks, throat, chest
PALE = rows_to_table(27, [
    (9, 22), (8, 26), (7, 29), (7, 31), (7, 34), (7, 37), (8, 40), (9, 43), (10, 46), (12, 48), (14, 49),
    (16, 49), (18, 48), (19, 48), (21, 47), (23, 46), (26, 45), (28, 44), (28, 44), (27, 45), (26, 45),   # 38-47
    (25, 46), (25, 46), (25, 46), (26, 45), (26, 45), (27, 44), (28, 43), (29, 42), (30, 41), (31, 40)])  # 48-57

def otter(state='idle', frame=0):
    img = np.zeros((FH, FW, 4), np.uint8)
    idle1 = state == 'idle' and frame == 1
    ready, alert, win, fail = state == 'ready', state == 'alert', state == 'win', state == 'fail'
    tail = spans(TAIL); body = spans(BODY); head = spans(HEAD); cap = spans(CAP)
    ear = spans(EAR_UP if alert else EAR)
    # ---- tail behind, body, head
    shade(img, tail, '3', '2', '4')
    blit(img, 68, 47, "11\n.2")                                                 # wet glint on the tail tip
    shade(img, body, '3', '2', '4')
    shade(img, ear, '3', '2', '4'); blit(img, 55, 11 if not alert else 8, "44\n45\n.4")
    shade(img, head, '3', '2', '4')
    pale = spans(PALE)
    img[pale & (head | body)] = COL['2']
    img[pale & (head | body) & ~sh(pale, -2, -1)] = COL['3']                    # pale fur shades into the brown
    for (x, y) in [(28, 43), (30, 46), (27, 50), (29, 54), (31, 57)]:           # fur tufts on the throat
        blit(img, x, y, "3.\n.3")
    # ---- vest over the body
    vest = body & ~pale & (spans(rows_to_table(47, [(10, 70)] * 29)))
    img[vest] = COL['4']
    img[vest & ~sh(vest, 1, 1)] = COL['3']
    for y in range(49, 76, 1):                                                  # harness strap, 2:1 diagonal
        x = 48 + (y - 49) // 2
        if vest[y, x]: img[y, x] = COL['5']; img[y, x + 1] = COL['3'] if vest[y, x + 1] else img[y, x + 1]
    blit(img, 56, 58, "sss\nsrs\nsss")                                          # Draedon tab
    blit(img, 50, 51, "222\n2.2\n222")                                          # buckle
    # ---- leather aviator cap with seams and an ear flap
    shade(img, cap, '4', '3', '5')
    for (x0, y0) in [(38, 9), (46, 10)]:                                         # stitched seams over the crown
        for k in range(12):
            if cap[y0 + k, x0 + k // 4]: img[y0 + k, x0 + k // 4] = COL['5' if k % 2 else '3']
    blit(img, 15, 22, "3333333333333333333333333333333333")                     # front rim
    blit(img, 15, 23, "5555555555555555555555555555555555", head)
    blit(img, 50, 36, "2222\n2kk2\n2222")                                       # flap buckle
    # ---- goggles: pushed up on the cap, or pulled down over the eyes ('ready')
    gy = 23 if ready else 12
    G = """
.2222222....2222222.
2555555522225555552.
25511555..25115555k2
2551155k..2511555k.2
255555k...255555k..2
.2222222....2222222.
""" if not ready else """
.2222222....2222222.
2111111122221111112.
2111111122.21111112.
2111111122.21111112.
2111111122.21111112.
.2222222....2222222.
"""
    blit(img, 18, gy, G)
    if not ready: img[gy + 2, 35] = COL['r']
    for x in range(38, 52):                                                     # goggle strap round the cap
        y = gy + 2 + (x - 38) // 5
        if cap[y, x] or head[y, x]: img[y, x] = COL['5']; img[y + 1, x] = COL['3']
    # ---- eyes (front eye bigger, far eye smaller), states change them
    if not ready:
        if idle1:
            blit(img, 21, 27, "kkkkk\n.333.")
            blit(img, 38, 26, "kkkk\n.33.")
        elif win:
            blit(img, 21, 26, ".kkk.\nk...k")
            blit(img, 38, 25, ".kk.\nk..k")
        elif fail:
            blit(img, 21, 25, "r...r\n.r.r.\n..r..\n.r.r.\nr...r")
            blit(img, 38, 25, "r..r\n.rr.\n.rr.\nr..r")
        elif alert:
            blit(img, 20, 24, ".kkkk.\nkk1kkk\nkr1kkk\nkkkkkk\nkkkkkk\n.kkkk.")
            blit(img, 38, 24, ".kkk.\nk1kkk\nkkkkk\nkkkkk\n.kkk.")
        else:
            blit(img, 21, 25, ".kkk.\nk11kk\nk1kkk\nkkkkk\n.kkk.")
            blit(img, 38, 25, ".kk.\nk1kk\nkkkk\n.kk.")
    # ---- nose, mouth, whisker pads, whiskers
    blit(img, 6, 26, """
..kkkk..
.kkkkkk.
k22kkkkk
k2kkkkkk
.kkkkkk.
..kkkk..
""")
    if win:
        blit(img, 9, 32, """
.k............
.k...........k
..kkkkkkkkkkk.
..kssssssssk..
...kkkkkkkk...
""")
    elif alert:
        blit(img, 9, 32, ".k...\n.k...\n..kk.\n.k..k\n..kk.")
    elif fail:
        blit(img, 9, 32, ".k.......\n.k.......\n..k.k.k.k\n...k.k.k.")
    else:
        blit(img, 9, 32, ".k.........\n.k.........\n..kk.....kk\n....kkkkk..")   # a sly smile, longer on the far side
    for (x, y) in [(14, 31), (17, 31), (20, 32), (15, 34), (18, 34)]:           # whisker pads
        img[y, x] = COL['3']
    wk = '1' if not fail else '2'
    lw = [((13, 31), (0, 28)), ((13, 33), (0, 34)), ((14, 34), (2, 39))]       # whiskers: long, thin, fanned
    if alert: lw = [((13, 31), (0, 25)), ((13, 33), (0, 31)), ((14, 34), (1, 37))]
    for (a, b) in lw:
        draw_line(img, a, b, wk, keep_inside=False)
    if idle1:                                                                   # a whisker twitches
        draw_line(img, (13, 31), (0, 29), wk, keep_inside=False)
    # ---- paws holding a tiny DR-01 at the chest (or one paw raised: "shh")
    blit(img, 22, 49, """
.kkkkkkkkkkkkkkk.
k444444444444444k
k4kk22222222kk34k
k4kk2k2k2k22kks4k
k4kk22222222kk44k
k444444444444444k
.kkkkkkkkkkkkkkk.
""")
    if not ready:
        blit(img, 18, 52, ".k333k\nk32323\nk3k3k3\n.k3333\n..kkk.")         # left paw grips the side
        blit(img, 36, 52, "k333k.\n32323k\n3k3k3k\n3333k.\n.kkk..")         # right paw
    else:
        blit(img, 36, 52, "k333k.\n32323k\n3k3k3k\n3333k.\n.kkk..")
        blit(img, 7, 33, """
...k22k
..k2332k
.k23332k
.k23332k
k233332k
k233332k
k23332k.
.k333k..
..k3k...
""")                                                                            # paw raised to the mouth
        for (x, y) in [(0, 22), (2, 20), (0, 18)]:
            img[y, x] = COL['2']
    if alert:
        blit(img, 4, 6, "rr\nrr\nrr\nrr\n..\nrr")
    # ---- antenna on the cap with a Draedon diode
    for k in range(10):
        x, y = 50 + k // 2 + (k // 4), 9 - k
        if 0 <= y: img[y, x] = COL['3']
    blit(img, 56, 0, "rr\nrr" if not idle1 else "ss\nss")
    # ---- inking: dark lines between parts, then a lit outer contour
    a = img[..., 3] > 0
    for m in (head & ~cap, cap, ear, body, tail):
        e = edge(m) & a & ~edge(a)
        keep = np.isin(img[..., :3].reshape(-1, 3).view([('', np.uint8)] * 3).ravel(),
                       np.array([tuple(COL[c][:3]) for c in 'r'], dtype=[('', np.uint8)] * 3)).reshape(FH, FW)
        img[e & ~keep] = COL['k']
    img[edge(a)] = COL['2']
    if win:
        for (x, y) in [(4, 14), (12, 6), (66, 30)]:
            blit(img, x - 1, y - 1, ".1.\n111\n.1.")
    if fail:
        img = glitch(img, frame)
    return img

def draw_line(img, a, b, c, keep_inside=True):
    (x0, y0), (x1, y1) = a, b
    dx, dy = abs(x1 - x0), -abs(y1 - y0); sx = 1 if x0 < x1 else -1; sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        if 0 <= x0 < FW and 0 <= y0 < FH: img[y0, x0] = COL[c]
        if x0 == x1 and y0 == y1: break
        e2 = 2 * err
        if e2 >= dy: err += dy; x0 += sx
        if e2 <= dx: err += dx; y0 += sy

def glitch(img, frame):
    out = img.copy()
    bands = [(12, 15, 3), (25, 28, -3), (40, 42, 4), (55, 57, -2)] if frame == 0 else \
            [(9, 11, -3), (20, 23, 4), (33, 35, -2), (48, 51, 3)]
    for (y0, y1, dx) in bands:
        out[y0:y1 + 1] = np.roll(img[y0:y1 + 1], dx, axis=1)
    for (x, y) in ([(6, 16), (30, 4), (70, 36)] if frame == 0 else [(12, 10), (4, 44), (64, 20)]):
        blit(out, x - 1, y - 1, ".1.\n1r1\n.1.")
    return out

FRAMES = [('idle', 0), ('idle', 1), ('ready', 0), ('alert', 0), ('win', 0), ('fail', 0), ('fail', 1)]
NAMES = ['idle0', 'idle1', 'ready', 'alert', 'win', 'fail0', 'fail1']

if __name__ == '__main__':
    strip = np.zeros((FH, FW * len(FRAMES), 4), np.uint8)
    for i, (s, f) in enumerate(FRAMES):
        strip[:, i * FW:(i + 1) * FW] = otter(s, f)
    Image.fromarray(strip, 'RGBA').save(os.path.join(HERE, 'otter.png'))
    sheet = Image.new('RGBA', ((FW + 6) * len(FRAMES) * 4 + 24, (FH + 6) * 4 + 24), COL['k'])
    for i in range(len(FRAMES)):
        fr = Image.fromarray(strip[:, i * FW:(i + 1) * FW], 'RGBA')
        sheet.alpha_composite(fr.resize((FW * 4, FH * 4), Image.NEAREST), (12 + i * (FW + 6) * 4, 12))
    sheet.save(os.path.join(HERE, 'otter_sheet.png'))
    big = Image.fromarray(strip[:, :FW], 'RGBA')
    bg = Image.new('RGBA', (FW * 8, FH * 8), COL['k']); bg.alpha_composite(big.resize((FW * 8, FH * 8), Image.NEAREST))
    bg.save(os.path.join(HERE, 'otter_idle_x8.png'))
    print('ok')
