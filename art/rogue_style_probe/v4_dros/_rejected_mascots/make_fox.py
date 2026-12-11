# DR-OS v2 mascot: the Draedon tactical saboteur fox, for the high-density 340x208 screen.
# Front-facing bust, 84x84, OLED palette (black screen, 4 greens, crimson accents).
# Every state is one call of fox(state, frame); the sheet and 1x PNGs are written next to this script.
import os, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
FW, FH = 84, 84

def hx(s):
    s = s.lstrip('#'); return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)

# the approved screen palette of DR-01 (make_pager_v2.C)
P = dict(BG=hx('#060908'), G1=hx('#B4FF96'), G2=hx('#48E870'), G3=hx('#1F8A3E'), G4=hx('#0F3F1F'),
         G5=hx('#0A2614'), R1=hx('#FF4545'), R2=hx('#A81C26'), R3=hx('#4A0E14'))
NONE = (0, 0, 0, 0)

YY, XX = np.mgrid[0:FH, 0:FW]

def poly(pts):
    im = Image.new('1', (FW, FH), 0)
    ImageDraw.Draw(im).polygon(pts, fill=1, outline=1)
    return np.array(im, bool)

def mirror_pts(pts):
    """Left-half outline -> full symmetric polygon (mirrored about x = 41.5)."""
    right = [(FW - 1 - x, y) for (x, y) in reversed(pts)]
    return pts + right

def sym(pts): return poly(mirror_pts(pts))

def mir(m): return m[:, ::-1]

def sh(m, dx, dy):
    o = np.zeros_like(m)
    ys = slice(max(dy, 0), FH + min(dy, 0)); yd = slice(max(-dy, 0), FH + min(-dy, 0))
    xs = slice(max(dx, 0), FW + min(dx, 0)); xd = slice(max(-dx, 0), FW + min(-dx, 0))
    o[ys, xs] = m[yd, xd]; return o

def edge(m): return m & ~(sh(m, 1, 0) & sh(m, -1, 0) & sh(m, 0, 1) & sh(m, 0, -1))

def circle(cx, cy, r): return (XX - cx) ** 2 + (YY - cy) ** 2 <= r * r + r * 0.6

def line_pts(x0, y0, x1, y1):
    pts = []
    dx, dy = abs(x1 - x0), -abs(y1 - y0); sx = 1 if x0 < x1 else -1; sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        pts.append((x0, y0))
        if x0 == x1 and y0 == y1: break
        e2 = 2 * err
        if e2 >= dy: err += dy; x0 += sx
        if e2 <= dx: err += dx; y0 += sy
    return pts

def put(img, pts, col):
    for (x, y) in pts:
        if 0 <= x < FW and 0 <= y < FH: img[y, x] = col

def stamp(img, x, y, rows, col):
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c == '#' and 0 <= x + i < FW and 0 <= y + j < FH: img[y + j, x + i] = col

# ------------------------------------------------------------------ shapes (left half; mirrored where symmetric)
def ear_masks(tip_dy=0, droop=False):
    # outer ear: a tall 2:1 / 1:2 triangle; alert lifts the tip, fail flattens it outward
    t = (8, 1 + tip_dy) if not droop else (2, 10)
    outer = poly([(5, 31), t, (t[0] + 3, t[1]), (31, 21)])
    inner = poly([(11, 26), (t[0] + 3, t[1] + 8), (25, 22)])
    return outer, inner

HEAD_L = [(42, 14), (33, 15), (25, 19), (18, 25), (14, 32), (12, 38),
          (4, 44), (11, 46), (3, 51), (12, 53), (7, 58), (16, 59),      # cheek ruff: 3 clean fur points
          (22, 64), (30, 69), (37, 73), (42, 74)]
CHEEK_L = [(13, 42), (20, 46), (28, 47), (35, 50), (37, 57), (38, 65), (42, 74), (37, 73), (30, 69), (22, 64),
           (16, 59), (7, 58), (12, 53), (3, 51), (11, 46), (4, 44), (12, 41)]
BRIDGE_L = [(42, 30), (37, 30), (35, 44), (36, 52), (38, 58), (42, 60)]     # the coloured snout down the middle
HELMET_L = [(42, 12), (33, 13), (26, 16), (21, 21), (19, 25), (42, 25)]
VISOR_L = [(42, 29), (17, 29), (12, 33), (12, 36), (16, 40), (35, 40), (39, 43), (42, 43)]
SCARF = [(10, 68), (22, 67), (32, 73), (52, 73), (62, 67), (74, 68), (79, 75), (83, 83), (0, 83), (4, 75)]
DARKER = {}

def tint(img, m):
    """Visor glass: everything under it one step darker (the face stays readable through it)."""
    order = ['G1', 'G2', 'G3', 'G4', 'G5', 'BG']
    for i, n in enumerate(order[:-1]):
        sel = m & np.all(img == np.array(P[n]), axis=2)
        img[sel] = P[order[i + 1]] if n != 'G5' else P['G5']

def fox(state='idle', frame=0):
    img = np.zeros((FH, FW, 4), np.uint8)
    alert = state == 'alert'
    fail = state == 'hack_fail'
    win = state == 'hack_win'
    # ---------------- ears (behind the head)
    tip = -1 if alert else 1
    eo, ei = ear_masks(tip)
    eo_r, ei_r = mir(eo), mir(ei)
    if state == 'idle' and frame == 1:                       # ear twitch: the right ear tips 2px outward
        eo2, ei2 = ear_masks(2)
        eo_r, ei_r = mir(sh(eo2, -2, 1)), mir(sh(ei2, -2, 1))
    for o, i in ((eo, ei), (eo_r, ei_r)):
        img[o] = P['G3']; img[i] = P['G5']
        img[i & sh(i, 0, -2) & ~sh(i, 0, 3) & (YY >= 20)] = P['G4']        # fluff filling the ear's mouth
    for (x, y) in [(13, 22), (16, 20), (19, 23)]:                         # three fur tufts per ear
        for k in range(3):
            img[y + 1 + k, x - k // 2] = P['G2']; img[y + k, FW - 1 - x + k // 2] = P['G2']
    # ---------------- head: fur, white cheeks and chin, coloured snout bridge, tear marks
    head = sym(HEAD_L)
    img[head] = P['G3']
    cheek = poly(CHEEK_L) | mir(poly(CHEEK_L))
    img[cheek & head] = P['G2']
    img[cheek & head & (YY >= 66)] = P['G1']                     # bright chin
    for (x, y) in [(9, 47), (8, 52), (14, 57), (24, 64), (31, 69)]:  # fur strokes in the ruff (mirrored)
        for k in range(3):
            for xx in (x + k, FW - 1 - x - k):
                if head[y + k // 2, xx]: img[y + k // 2, xx] = P['G3']
    br = sym(BRIDGE_L)
    img[br] = P['G3']
    img[br & (XX >= 40) & (XX <= 43) & (YY <= 50)] = P['G2']        # light down the bridge
    for (pts) in ([(22, 41), (27, 46), (31, 50), (34, 55)],):       # tear marks from the inner eye corner
        for (x, y) in pts:
            for k in (0, 1):
                img[y, x + k] = P['G4']; img[y, FW - 1 - x - k] = P['G4']
    put(img, line_pts(24, 42, 34, 56), P['G4']); put(img, line_pts(FW - 1 - 24, 42, FW - 1 - 34, 56), P['G4'])
    # ---------------- helmet (low half shell over the crown)
    helm = sym(HELMET_L)
    img[helm] = P['G4']
    img[edge(helm) & (YY <= 23)] = P['G3']
    img[helm & (XX >= 41) & (XX <= 42)] = P['G5']
    img[helm & (YY == 24)] = P['G5']
    stamp(img, 27, 19, ['###'], P['G3']); stamp(img, 54, 19, ['###'], P['G3'])
    img[(YY >= 16) & (YY <= 17) & (XX >= 46) & (XX <= 47)] = P['R1'] if not (state == 'idle' and frame == 1) else P['R2']
    # ---------------- eyes (drawn on the face, then the visor glass over them)
    eye(img, state, frame)
    vis = sym(VISOR_L)
    flash = state == 'stealth_ready'
    tint(img, vis & ~EYE[0])
    if flash:
        img[vis & ~EYE[0] & np.all(img == np.array(P['G5']), 2)] = P['G4']
    img[vis & ~sh(vis, 0, 1)] = P['G1'] if flash else P['G2']                     # top rim
    img[vis & ~sh(vis, 0, -1) & ~EYE[0]] = P['G5']
    img[vis & (XX >= 12) & (XX <= 13)] = P['R2']                                  # crimson end caps
    img[vis & (XX >= 70) & (XX <= 71)] = P['R2']
    img[vis & (XX == 70) & (YY >= 32) & (YY <= 33)] = P['R1']
    gx = 15 if frame == 0 else 19
    put(img, [p for p in line_pts(gx, 38, gx + 6, 32) if vis[p[1], p[0]] and not EYE[0][p[1], p[0]]],
          P['G2'] if flash else P['G3'])
    # ---------------- nose and mouth
    stamp(img, 38, 58, ['.######.', '########', '########', '.######.', '..####..'], P['BG'])
    stamp(img, 39, 58, ['###'], P['G2']); img[59, 39] = P['G1']
    mouth(img, state)
    # ---------------- headset: ear cup on the left, boom mic, antenna with a diode
    cup = circle(10, 37, 5)
    img[cup] = P['G4']; img[edge(cup)] = P['G3']
    img[(YY >= 36) & (YY <= 37) & (XX >= 9) & (XX <= 10)] = P['R1']
    put(img, line_pts(11, 42, 13, 50), P['G4'])
    put(img, line_pts(12, 42, 14, 50), P['G3'])
    stamp(img, 12, 50, ['####', '####'], P['G3']); img[50, 13:15] = P['G2']
    put(img, line_pts(8, 32, 4, 6), P['G3'])
    dim = (state == 'idle' and frame == 1)
    stamp(img, 3, 4, ['##', '##'], P['R2'] if dim else P['R1'])
    if alert:
        put(img, [(0, 3), (0, 4), (0, 5), (0, 6)], P['R2']); put(img, [(6, 3), (6, 4), (6, 5), (6, 6)], P['R2'])
        put(img, [(8, 1), (9, 2), (9, 3)], P['R1'])
    # ---------------- scarf / collar, knot and tail on the right
    sc = poly(SCARF)
    img[sc] = P['G4']
    img[sc & ~sh(sc, 0, 1)] = P['G3']
    for x0 in (16, 28, 56):
        put(img, [p for p in line_pts(x0, 71, x0 - 3, 82) if sc[p[1], p[0]]], P['G5'])
    knot = poly([(62, 70), (70, 70), (72, 76), (64, 77)])
    tail = poly([(66, 77), (72, 77), (76, 83), (68, 83)])
    img[knot | tail] = P['G3']; img[edge(knot | tail)] = P['G2']
    img[tail & (YY >= 80) & (XX % 2 == 0)] = P['G4']
    stamp(img, 14, 75, ['####', '#..#', '####'], P['R2']); img[76, 15:17] = P['R1']    # Draedon tab
    # ---------------- paw for the "shh"
    if state == 'stealth_ready':
        fist = poly([(36, 83), (36, 76), (39, 72), (51, 72), (54, 76), (54, 83)])
        finger = poly([(42, 72), (42, 59), (43, 57), (45, 57), (46, 59), (46, 72)])
        img[fist] = P['G2']; img[finger] = P['G1']
        img[edge(fist) | edge(finger)] = P['G4']
        for x in (40, 44, 48):                                                     # knuckles
            img[76:78, x] = P['G3']
    # ---------------- outer contour: a lit 1px line around the silhouette, black gaps between parts
    a = img[..., 3] > 0
    img[edge(a)] = P['G2']
    gap = (edge(helm) & (YY == 25)) | (edge(sc) & (YY <= 69))
    img[gap & ~edge(a)] = P['BG']
    if fail: img = glitch(img)
    return img

EYE = [np.zeros((FH, FW), bool)]

def eye(img, state, frame):
    G1, G2, R1, G5 = P['G1'], P['G2'], P['R1'], P['G5']
    if state == 'idle' and frame == 1:
        L = ['.........', '.........', '.........', '#########', '.#######.']; col = G2      # blink
    elif state == 'stealth_ready':
        L = ['.........', '.........', '.........', '#########', '..#####..']; col = G1      # sly squint
    elif state == 'alert':
        L = ['...####..', '..######.', '.########', '#########', '#########', '.#######.', '..#####..']; col = G1
    elif state == 'hack_win':
        L = ['.........', '...###...', '.##...##.', '#.......#']; col = G1                 # happy arcs
    elif state == 'hack_fail':
        L = ['#.....#', '.#...#.', '..#.#..', '...#...', '..#.#..', '.#...#.', '#.....#']; col = R1
    else:
        L = ['.......##.', '....######', '.#########', '##########', '..######..']; col = G1  # almond, tilted up outside
    m = np.zeros((FH, FW), bool)
    h = len(L); y0 = 30 + (7 - h) // 2 + (0 if state != 'alert' else 0)
    for (x0, flip) in ((20, False), (55, True)):
        rows = [r[::-1] for r in L] if flip else L
        stamp(img, x0, y0, rows, col)
        for j, r in enumerate(rows):
            for i, c in enumerate(r):
                if c == '#': m[y0 + j, x0 + i] = True
        if state in ('idle', 'alert') and not (state == 'idle' and frame == 1):
            cx_ = x0 + (5 if not flip else 3)
            for yy in range(y0 + 2, y0 + h - 1):
                if m[yy, cx_]: img[yy, cx_] = G5                                           # slit pupil
            if state == 'alert':
                img[y0 + 2, cx_ - 1 if not flip else cx_ + 1] = R1                          # red glint
            else:
                img[y0 + 3, cx_ + (2 if not flip else -2)] = P['G1']
    EYE[0] = m

def mouth(img, state):
    if state == 'hack_win':
        stamp(img, 33, 64, ['#................#', '.#..............#.', '..##..........##..', '....##########....', '.....#.#..#.#.....'], P['G4'])
    elif state == 'alert':
        stamp(img, 40, 65, ['.##.', '#..#', '#..#', '.##.'], P['G4'])
    elif state == 'hack_fail':
        stamp(img, 35, 66, ['.#.#.#.#.#.#.', '#.#.#.#.#.#.#'], P['G4'])
    else:                                                          # sly smirk: right corner up
        put(img, [(41, 63), (41, 64), (40, 65), (39, 66), (38, 66), (37, 65)], P['G4'])
        put(img, [(42, 63), (42, 64), (43, 65), (44, 65), (45, 65), (46, 64), (47, 63), (48, 62)], P['G4'])

def glitch(img):
    out = img.copy()
    for (y0, y1, dx) in [(29, 31, 3), (35, 37, -2), (50, 52, 4), (62, 63, -3)]:
        out[y0:y1 + 1] = np.roll(img[y0:y1 + 1], dx, axis=1)
    for (x, y) in [(6, 30), (75, 46), (70, 24), (12, 62)]:                    # sparks: 3x3 pluses
        for (dx, dy) in [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]:
            out[y + dy, x + dx] = P['R1'] if (dx, dy) == (0, 0) else P['G1']
    return out

STATES = ['idle', 'stealth_ready', 'alert', 'hack_win', 'hack_fail']

def up(img, k): return Image.fromarray(img, 'RGBA').resize((img.shape[1] * k, img.shape[0] * k), Image.NEAREST)

if __name__ == '__main__':
    out = os.path.join(HERE, 'fox')
    os.makedirs(out, exist_ok=True)
    frames = [('idle', 0), ('idle', 1)] + [(s, 0) for s in STATES[1:]]
    sheet = Image.new('RGBA', (len(frames) * (FW + 8) * 4 + 32, (FH + 8) * 4 + 32), P['BG'])
    for i, (s, f) in enumerate(frames):
        im = fox(s, f)
        Image.fromarray(im, 'RGBA').save(os.path.join(out, 'fox_%s%s.png' % (s, '_%d' % f if s == 'idle' else '')))
        sheet.alpha_composite(up(im, 4), (16 + i * (FW + 8) * 4, 16))
    sheet.save(os.path.join(HERE, 'fox_sheet.png'))
    print('ok')
