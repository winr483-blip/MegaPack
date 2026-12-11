# DR-OS v2 mascot: Draedon's field dolphin. Own drawing; takes the Flipper One screen mascot's STYLE
# (chunky cartoon dolphin, 3/4 head facing left toward the speech bubble, pilot helmet with goggles pushed up,
# big round eye, open smiling beak, flight suit, clean contour line) - not its drawing.
# 84x84 per frame, OLED palette. Frames: idle0 idle1 ready alert win fail0 fail1 -> mascot.png + mascot.txt
import os
import numpy as np
from PIL import Image
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('fox', os.path.join(HERE, 'make_fox.py'))
F = importlib.util.module_from_spec(spec); spec.loader.exec_module(F)
P, FW, FH, XX, YY = F.P, F.FW, F.FH, F.XX, F.YY
poly, sh, edge, circle, line_pts, put, stamp = F.poly, F.sh, F.edge, F.circle, F.line_pts, F.put, F.stamp
BG, G1, G2, G3, G4, G5, R1, R2, R3 = (P[k] for k in ('BG', 'G1', 'G2', 'G3', 'G4', 'G5', 'R1', 'R2', 'R3'))

def ell(cx, cy, a, b): return ((XX - cx) / a) ** 2 + ((YY - cy) / b) ** 2 <= 1.0

def mascot(state='idle', frame=0):
    img = np.zeros((FH, FW, 4), np.uint8)
    idle1 = state == 'idle' and frame == 1
    ready, alert, win, fail = state == 'ready', state == 'alert', state == 'win', state == 'fail'
    lines = []
    # ---------------- dorsal fin (behind)
    dor = poly([(64, 46), (76, 36), (82, 33), (79, 44), (70, 54)])
    img[dor] = G3; img[dor & ~sh(dor, 1, 0)] = G4
    # ---------------- flight suit body
    body = ell(55, 70, 23, 20)
    img[body] = G4
    img[body & ~sh(body, 1, 1)] = G3                                            # lit top-left edge
    lines.append(body)
    collar = ell(50, 53, 15, 4) & body
    img[collar] = G3; img[collar & ~sh(collar, 0, -1)] = G2
    for (x0, y0, x1, y1) in [(38, 58, 58, 83), (64, 56, 52, 83)]:              # harness straps
        put(img, [p for p in line_pts(x0, y0, x1, y1) if body[p[1], p[0]] and not collar[p[1], p[0]]], G5)
        put(img, [p for p in line_pts(x0 + 1, y0, x1 + 1, y1) if body[p[1], p[0]] and not collar[p[1], p[0]]], G3)
    stamp(img, 66, 66, ['####', '#..#', '####'], R2); img[67, 67:69] = R1                # Draedon tab
    stamp(img, 49, 70, ['###', '#.#', '###'], G2)                                        # strap buckle
    # ---------------- head
    head = ell(46, 32, 21, 19)
    img[head] = G3
    img[head & ~sh(head, 2, 2)] = G2                                            # light rim upper-left
    img[head & ell(38, 44, 12, 7)] = G2                                         # pale cheek / throat
    img[head & ~sh(head, -2, -1) & (YY > 36)] = G4                              # shade lower-right
    lines.append(head)
    # ---------------- beak: upper jaw, lower jaw (open), mouth
    if win:
        up = poly([(30, 30), (18, 30), (8, 32), (3, 35), (6, 38), (29, 39)])
        lo = poly([(30, 48), (15, 50), (8, 53), (10, 56), (20, 57), (33, 54)])
        mouth = poly([(29, 39), (6, 38), (15, 50), (30, 48)])
    elif ready or alert:
        up = poly([(30, 32), (18, 33), (8, 35), (4, 38), (7, 41), (29, 42)])
        lo = poly([(30, 43), (15, 43), (9, 45), (11, 48), (20, 49), (32, 48)])
        mouth = np.zeros((FH, FW), bool)
    else:
        up = poly([(30, 31), (18, 32), (8, 34), (4, 37), (7, 40), (29, 41)])
        lo = poly([(30, 45), (15, 46), (9, 48), (11, 51), (20, 52), (33, 50)])
        mouth = poly([(29, 41), (7, 40), (15, 46), (30, 45)])
    img[mouth] = BG
    tongue = mouth & (XX >= 21) & (YY >= (45 if win else 43))
    img[tongue] = R2; img[tongue & ~sh(tongue, 0, 1)] = R1
    img[up] = G3; img[up & ~sh(up, 0, 1)] = G2; img[up & ~sh(up, 0, -1)] = G4
    img[lo] = G2; img[lo & ~sh(lo, 0, -1)] = G3
    lines += [up, lo]
    put(img, [(31, 30), (30, 31), (30, 32), (29, 33)], G4)                      # crease where the beak leaves the melon
    if not mouth.any():
        put(img, line_pts(6, 42, 30, 43), BG)
    put(img, [(31, 44), (32, 43), (33, 42)], BG)                                 # the smile turns up toward the eye
    # ---------------- eye
    eye = circle(38, 33, 6)
    if idle1 or ready:
        img[eye] = G3
        y = 34 if ready else 35
        put(img, line_pts(32, y, 44, y), BG)
        put(img, line_pts(33, y + 1, 43, y + 1), G1 if ready else G2)
    elif win:
        img[eye] = G3
        put(img, [(33, 36), (34, 34), (35, 33), (36, 32), (37, 32), (38, 32), (39, 32), (40, 33), (41, 34), (42, 36)], BG)
    elif fail:
        img[eye] = G3
        for k in range(-3, 4):
            img[33 + k, 38 + k] = R1; img[33 + k, 38 - k] = R1
    else:
        img[eye] = G1
        img[circle(36, 34, 3) if not alert else circle(37, 33, 2)] = BG
        img[32, 35] = G1 if not alert else R1; img[33, 35] = G1 if not alert else R1
    lines.append(eye)
    # ---------------- helmet with ridges, rim, goggles pushed up (pulled down over the eye in 'ready')
    helm = ell(47, 29, 24, 20) & (YY <= 24 + (XX - 24) // 8)
    img[helm] = G4
    img[helm & ~sh(helm, 1, 1)] = G2
    for x in (45, 53, 61):                                                      # crown ridges
        rid = helm & (XX == x + (YY - 16) // 6) & (YY <= 21)
        img[rid] = G3; img[sh(rid, 1, 0) & helm] = G5
    rim = helm & ~sh(helm, 0, -2)
    img[rim] = G3; img[rim & ~sh(rim, 0, -1)] = G5
    lines.append(helm)
    gy = 31 if ready else 17
    strap = (YY >= gy + (XX - 30) // 10) & (YY <= gy + 1 + (XX - 30) // 10) & (XX >= 30) & (XX <= 70) & (helm | head)
    img[strap] = G5
    for gx in (29, 41):
        lens = poly([(gx, gy - 3), (gx + 8, gy - 3), (gx + 9, gy - 1), (gx + 9, gy + 2), (gx + 8, gy + 3),
                     (gx, gy + 3), (gx - 1, gy + 2), (gx - 1, gy - 1)])
        img[lens] = G1 if ready else G5
        img[lens & ~sh(lens, 0, 1)] = G2 if ready else G3
        if not ready:
            put(img, [p for p in line_pts(gx + 1, gy + 1, gx + 4, gy - 2) if lens[p[1], p[0]]], G2)   # glare
            if gx == 41: img[gy + 1, gx + 7] = R1
        lines.append(lens)
    # ---------------- antenna on the helmet's back
    put(img, line_pts(64, 13, 74, 2), G3)
    stamp(img, 73, 0, ['##', '##'], R2 if idle1 else R1)
    if alert:
        put(img, [(70, 0), (70, 1), (70, 2), (70, 3)], R2); put(img, [(77, 0), (77, 1), (77, 2), (77, 3)], R2)
    # ---------------- fin arm: resting, or raised to the beak ("shh")
    if ready:
        fin = poly([(40, 60), (30, 52), (24, 44), (27, 42), (34, 49), (44, 56)])
    else:
        fin = poly([(42, 60), (32, 65), (24, 73), (28, 75), (44, 67)] if not idle1 else
                   [(42, 60), (32, 66), (24, 74), (28, 76), (44, 67)])
    img[fin] = G3; img[fin & ~sh(fin, 1, 1)] = G2
    lines.append(fin)
    # ---------------- inking: dark part lines, then a lit outer contour
    a = img[..., 3] > 0
    for m in lines:
        img[edge(m) & a & ~edge(a)] = BG
    img[edge(a)] = G2
    if win:
        for (x, y) in [(10, 28), (18, 20), (78, 52)]:
            for (dx, dy) in [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]:
                img[y + dy, x + dx] = G1
    if alert:
        stamp(img, 14, 14, ['##', '##', '##', '##', '##', '..', '##'], R1)               # "!"
    if ready:
        for r in (4, 7):
            for (dx, dy) in [(-r, -3), (-r - 1, -1), (-r - 1, 1), (-r, 3)]:
                x, y = 6 + dx, 44 + dy
                if 0 <= x < FW: img[y, x] = G2
    if fail: img = glitch(img, frame)
    return img

def glitch(img, frame):
    out = img.copy()
    bands = [(18, 21, 3), (30, 32, -3), (44, 46, 4), (60, 62, -2)] if frame == 0 else \
            [(14, 16, -3), (26, 29, 4), (38, 40, -2), (52, 55, 3)]
    for (y0, y1, dx) in bands:
        out[y0:y1 + 1] = np.roll(img[y0:y1 + 1], dx, axis=1)
    sparks = [(12, 26), (24, 12), (6, 52)] if frame == 0 else [(16, 18), (8, 34), (28, 8)]
    for (x, y) in sparks:
        for (dx, dy) in [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]:
            out[y + dy, x + dx] = R1 if (dx, dy) == (0, 0) else G1
    return out

FRAMES = [('idle', 0), ('idle', 1), ('ready', 0), ('alert', 0), ('win', 0), ('fail', 0), ('fail', 1)]
NAMES = ['idle0', 'idle1', 'ready', 'alert', 'win', 'fail0', 'fail1']

if __name__ == '__main__':
    strip = np.zeros((FH, FW * len(FRAMES), 4), np.uint8)
    for i, (s, f) in enumerate(FRAMES):
        strip[:, i * FW:(i + 1) * FW] = mascot(s, f)
    Image.fromarray(strip, 'RGBA').save(os.path.join(HERE, 'mascot.png'))
    with open(os.path.join(HERE, 'mascot.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('frame %d %d\n' % (FW, FH))
        f.write('anchor %d %d\n' % (FW // 2, FH - 1))
        f.write('frames %s\n' % ' '.join(NAMES))
    sheet = Image.new('RGBA', ((FW + 6) * len(FRAMES) * 4 + 24, (FH + 6) * 4 + 24), BG)
    for i in range(len(FRAMES)):
        fr = Image.fromarray(strip[:, i * FW:(i + 1) * FW], 'RGBA')
        sheet.alpha_composite(fr.resize((FW * 4, FH * 4), Image.NEAREST), (12 + i * (FW + 6) * 4, 12))
    sheet.save(os.path.join(HERE, 'mascot_sheet.png'))
    print('ok')
