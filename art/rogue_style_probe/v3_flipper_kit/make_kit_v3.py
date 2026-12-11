# Rogue "DR-01" kit v3: boot animation, pressed-button sheet, stealth HUD, hack minigame.
# The device itself is drawn by the APPROVED v2 generator (imported unchanged), so geometry,
# palette and pixel grid are identical to v2_flipper_exact. Run:  python make_kit_v3.py
import os, sys, random, subprocess, shutil, importlib.util
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
V2_PATH = os.path.join(HERE, '..', 'v2_flipper_exact', 'make_pager_v2.py')
spec = importlib.util.spec_from_file_location('v2', V2_PATH)
v2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(v2)
C, hx, sh, inner, edges, stamp, rect, line, px, text, text_w = (v2.C, v2.hx, v2.sh, v2.inner, v2.edges,
    v2.stamp, v2.rect, v2.line, v2.px, v2.text, v2.text_w)
W, H = v2.W, v2.H
XX, YY = v2.XX, v2.YY

# extra glyphs for the kit's labels (v2 glyphs untouched)
for k, g in {
    'Г': "#####|#....|#....|#....|#....|#....|#....",
    'Ц': "#..#.|#..#.|#..#.|#..#.|#..#.|#####|....#",
    'У': "#...#|#...#|#...#|.####|....#|#...#|.###.",
    'Ч': "#...#|#...#|#...#|.####|....#|....#|....#",
    'Щ': "#.#.#|#.#.#|#.#.#|#.#.#|#.#.#|#####|....#",
    'Б': "#####|#....|#....|####.|#...#|#...#|####.",
    'Ж': "#.#.#|#.#.#|.###.|..#..|.###.|#.#.#|#.#.#",
    'Ф': "..#..|.###.|#.#.#|#.#.#|#.#.#|.###.|..#..",
    '3': "####.|....#|....#|.###.|....#|....#|####.",
    '5': "#####|#....|####.|....#|....#|#...#|.###.",
    '6': ".###.|#....|#....|####.|#...#|#...#|.###.",
    '7': "#####|....#|...#.|..#..|.#...|.#...|.#...",
    '9': ".###.|#...#|#...#|.####|....#|....#|.###.",
    '.': ".....|.....|.....|.....|.....|.....|..#..",
    'Ш': "#...#|#...#|#.#.#|#.#.#|#.#.#|#.#.#|#####",
    ':': ".....|..#..|.....|.....|.....|..#..|.....",
    '(': "...#.|..#..|.#...|.#...|.#...|..#..|...#.",
    ')': ".#...|..#..|...#.|...#.|...#.|..#..|.#...",
    '×': ".....|#...#|.#.#.|..#..|.#.#.|#...#|.....",
}.items():
    v2.FONT[k] = g.split('|')

# geometry constants copied from the approved v2 draw_device (read-only use)
GLASS = (125, 16, 300, 125)
SX, SY = 128, 19                           # screen active-area origin (170x104)
LEFT_LEDS = [(98, 31), (94, 38), (89, 45), (85, 52)]
def along(t): return (int(round(357 + 43 * t)), int(round(15 + 43 * t)))
CHARGE_T = [0.04, 0.16, 0.3, 0.5, 0.64, 0.78]
HARD = [(126 + i * 36, 132, 126 + i * 36 + 30, 143) for i in range(5)]
DPAD_C, DPAD_R = v2.DPAD_C, v2.DPAD_R
BACK_C, BACK_R = v2.BACK_C, v2.BACK_R
SQUARE = v2.SQUARE

def device(on, screen=None):
    """Render the approved device; optionally swap the screen painter."""
    orig = v2.draw_screen
    if screen is not None: v2.draw_screen = screen
    try: return v2.draw_device(on)
    finally: v2.draw_screen = orig

def blank_screen(img, gx0, gy0, gx1, gy1):
    rect(img, gx0, gy0, gx1, gy1, C['SBG'])
    for y in range(gy0, gy1 + 1):
        for x in range(gx0, gx1 + 1):
            if (x - SX) % 3 == 2 or (y - SY) % 3 == 2: img[y, x] = C['SGRID']

# ---------------------------------------------------------------- press transform (palette ramps)
def ramp(*names): return [tuple(C[n][:3]) if n in C else tuple(hx(n)[:3]) for n in names]
RAMPS = [
    ramp('CR_DEEP', 'CR_LO', '#561820', 'CR', '#7A222B', 'CR_HI2', '#8A2A33', 'CR_HI', 'CR_GLINT'),
    ramp('OUT', 'RB_LO', 'RB_DEEP', '#121418', 'RB', '#1D1F24', 'RB_HI2', 'RB_HI', '#3A3F47'),
    ramp('#3A141A', 'CRW_LO', '#6E2B32', 'CRW', 'CRW_HI', '#B26A70'),     # field wear on the crimson paint
]
STEP = {}
for r in RAMPS:
    for i, c in enumerate(r):
        STEP[c] = (r, i)

def shade(img, m, k, keep=()):
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        c = tuple(int(v) for v in img[y, x, :3])
        if c in keep or c not in STEP: continue
        r, i = STEP[c]
        img[y, x, :3] = r[max(0, min(len(r) - 1, i + k))]

ICON_KEEP = {tuple(C[n][:3]) for n in ('ICON', 'G1', 'G2', 'G3', 'R1', 'R2')}

def press_flat(img, m, response=True):
    """Key pushed 1px into the body: content slides down 1px, top highlight gone, face one step darker."""
    old = img.copy()
    src = m & sh(m, 0, 1)
    ys, xs = np.nonzero(src)
    img[ys, xs] = old[ys - 1, xs]
    top = m & ~sh(m, 0, 1)
    shade(img, m, -1, keep=ICON_KEEP)
    ys, xs = np.nonzero(top)
    for y, x in zip(ys, xs):
        img[y, x] = C['OUT']
    if response:                                   # icon answers the press: printed glyph brightens
        icon = m & np.all(img[..., :3] == np.array(C['ICON'][:3]), axis=2)
        img[icon] = hx('#9AA1AB')

def press_dpad(img, direction, glow=False):
    cx, cy = DPAD_C; R = DPAD_R
    d = np.hypot(XX - cx, YY - cy); ang = np.degrees(np.arctan2(YY - cy, XX - cx))
    disk = v2.mask_circle(cx, cy, R)
    if direction == 'center':
        cap = v2.mask_circle(cx, cy, 10)
        press_flat(img, cap, response=False)
        if glow:
            ring = v2.mask_circle(cx, cy, 12) & ~v2.mask_circle(cx, cy, 11)
            img[ring] = C['R2']
            img[ring & (YY < cy) & (XX < cx)] = C['R1']
        return
    a0 = {'up': -90, 'right': 0, 'down': 90, 'left': 180}[direction]
    da = (ang - a0 + 540) % 360 - 180
    sector = disk & (d > 12.5) & (np.abs(da) <= 45)
    opp = disk & (d > R - 3) & (np.abs(da) >= 135)
    shade(img, sector, -2)
    shade(img, sector & (d > R - 2.5), -1)           # pressed rim loses its light
    shade(img, opp, +1)                              # disc tilts: far rim catches light
    ux, uy = {'up': (0, -1), 'right': (1, 0), 'down': (0, 1), 'left': (-1, 0)}[direction]
    for rr in range(16, R - 4):                      # the slot of the pressed direction answers in red
        px(img, cx + ux * rr, cy + uy * rr, C['R2'])
    px(img, cx + ux * (R - 6), cy + uy * (R - 6), C['R1'])

def press_hard(img, i):
    x0, y0, x1, y1 = HARD[i]
    press_flat(img, v2.mask_rrect(x0, y0, x1, y1, 2))
    rect(img, x0 + 4, 129, x1 - 4, 129, C['G2'] if i == 2 else C['G3'])   # light pipe answers

def press_back(img):
    press_flat(img, v2.mask_circle(*BACK_C, BACK_R), response=False)

def press_square(img):
    press_flat(img, v2.mask_rrect(*SQUARE, 3))

# ---------------------------------------------------------------- export helpers
def up(img, k=4): return Image.fromarray(img, 'RGBA').resize((img.shape[1] * k, img.shape[0] * k), Image.NEAREST)
def save_pair(img, name):
    Image.fromarray(img, 'RGBA').save(os.path.join(HERE, name + '_1x.png'))
    up(img).save(os.path.join(HERE, name + '.png'))

def label(sheet, x, y, s, col=None):
    text(sheet, x, y, s, col or hx('#C8CDD3'))

# ================================================================ 1. boot animation
def boot_frames():
    off = device(False)
    on = device(True)
    blank = device(True, blank_screen)
    gx0, gy0, gx1, gy1 = GLASS
    glass = np.zeros((H, W), bool); glass[gy0:gy1 + 1, gx0:gx1 + 1] = True
    crack_cols = {tuple(C['CRACK'][:3]), tuple(C['CRACK_HI'][:3]), (0xC4, 0xCB, 0xD2)}
    crack = glass & np.array([[tuple(int(v) for v in blank[y, x, :3]) in crack_cols for x in range(W)] for y in range(H)])

    def copy_from(dst, src, x0, y0, x1, y1): dst[y0:y1 + 1, x0:x1 + 1] = src[y0:y1 + 1, x0:x1 + 1]
    def lit_led(dst, i): x, y = LEFT_LEDS[i]; copy_from(dst, on, x - 1, y - 1, x + 8, y + 2)
    def lit_charge(dst, t): x, y = along(t); copy_from(dst, on, x - 2, y - 2, x + 5, y + 5)
    def screen_from(dst, src, x0, y0, x1, y1):
        x0, y0 = max(x0, gx0), max(y0, gy0); x1, y1 = min(x1, gx1), min(y1, gy1)
        sub = ~crack[y0:y1 + 1, x0:x1 + 1]
        dst[y0:y1 + 1, x0:x1 + 1][sub] = src[y0:y1 + 1, x0:x1 + 1][sub]

    frames = []
    frames += [off.copy(), off.copy()]                                   # 0-1 idle
    f = off.copy(); press_hard(f, 2); rect(f, HARD[2][0] + 4, 129, HARD[2][2] - 4, 129, C['G3']); frames += [f, f.copy()]  # 2-3 press
    base = off.copy(); copy_from(base, on, HARD[2][0] + 4, 129, HARD[2][2] - 4, 129)   # released, pipe + icon lit
    copy_from(base, on, *HARD[2])
    # 4-7: LEDs run bottom -> top on both sides
    order_left = [3, 2, 1, 0]
    order_right = [[0.78, 0.64], [0.5], [0.3], [0.16, 0.04]]
    for k in range(4):
        lit_led(base, order_left[k])
        for t in order_right[k]: lit_charge(base, t)
        frames.append(base.copy())
    # light the rest of the 'on' body accents (touch, back arrow) together with the flash
    def body_on():
        b = on.copy()
        b[glass] = base[glass]
        return b
    b = body_on()
    # 8-10: OLED flash: hairline -> band -> dim full
    midy = (gy0 + gy1) // 2
    f = b.copy(); f[glass] = C['GLASS']
    rect(f, gx0, midy, gx1, midy, C['G1']); rect(f, gx0, midy - 1, gx1, midy - 1, C['G3']); rect(f, gx0, midy + 1, gx1, midy + 1, C['G3'])
    f[crack] = blank[crack]; frames.append(f)
    f = b.copy(); f[glass] = C['GLASS']
    rect(f, gx0, midy - 14, gx1, midy + 14, C['G3']); rect(f, gx0, midy - 6, gx1, midy + 6, C['G2']); rect(f, gx0, midy - 1, gx1, midy + 1, C['G1'])
    f[crack] = blank[crack]; frames.append(f)
    f = b.copy(); f[glass] = C['G4']; rect(f, gx0, midy - 3, gx1, midy + 3, C['G3'])
    f[crack] = blank[crack]; frames.append(f)
    # 11-13: glitch along the crack
    rnd = random.Random(5)
    ox, oy = gx1 - 9, gy0 + 7
    for g in range(3):
        f = blank.copy()
        for _ in range(7 - g * 2):
            y = rnd.randint(gy0 + 1, gy0 + 40); x0 = rnd.randint(gx1 - 70, gx1 - 12); L = rnd.randint(6, 26)
            rect(f, x0, y, min(gx1, x0 + L), y, C['G2'] if rnd.random() < 0.7 else C['R1'])
            if rnd.random() < 0.5: rect(f, x0, y + 1, min(gx1, x0 + L // 2), y + 1, C['G3'])
        if g == 1:                                   # torn copy of the header, shifted 3px right
            t = on[SY:SY + 9, SX:SX + 120].copy(); f[SY + 2:SY + 11, SX + 3:SX + 123] = t
        for (dx, dy) in [(-3, 2), (3, 3), (-7, 7), (2, -3), (-10, 9), (-13, 14), (-5, 5), (-15, 19)][: 8 - g * 2]:
            px(f, ox + dx, oy + dy, C['R1'] if (dx + g) % 2 else C['G1'])
        f[crack] = blank[crack]
        frames.append(f)
    # 14-19: fast load: header -> chip -> list -> tabs
    f = blank.copy(); screen_from(f, on, SX, SY, SX + 30, SY + 8); frames.append(f.copy())
    screen_from(f, on, SX, SY, SX + 169, SY + 10); frames.append(f.copy())
    screen_from(f, on, SX, SY + 11, SX + 53, SY + 50); frames.append(f.copy())
    screen_from(f, on, SX, SY + 11, SX + 53, SY + 91); screen_from(f, on, SX + 54, SY + 11, SX + 169, SY + 44); frames.append(f.copy())
    screen_from(f, on, SX + 54, SY + 11, SX + 169, SY + 91); frames.append(f.copy())
    frames.append(on.copy())                                            # 19 full
    frames += [on.copy() for _ in range(8)]                             # 20-27 hold
    return frames, on

def export_anim(frames, name, fps=12):
    k = 4
    big = [up(f, k) for f in frames]
    dur = int(round(1000 / fps))
    big[0].save(os.path.join(HERE, name + '.gif'), save_all=True, append_images=big[1:], duration=dur, loop=0,
                disposal=2, optimize=False)
    big[0].save(os.path.join(HERE, name + '.webp'), save_all=True, append_images=big[1:], duration=dur, loop=0,
                lossless=True)
    tmp = os.path.join(HERE, '_frames'); os.makedirs(tmp, exist_ok=True)
    bg = (18, 19, 23)
    for i, im in enumerate(big):
        canvas = Image.new('RGB', im.size, bg); canvas.paste(im, (0, 0), im)
        canvas.save(os.path.join(tmp, 'f%03d.png' % i))
    ff = shutil.which('ffmpeg')
    if ff:
        subprocess.run([ff, '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(tmp, 'f%03d.png'),
                        '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '12', '-tune', 'animation',
                        os.path.join(HERE, name + '.mp4')], check=True)
    else:
        print('ffmpeg not found: mp4 skipped')
    shutil.rmtree(tmp)

# ================================================================ 2. pressed states sheet
def buttons_sheet(on):
    cells = []
    dbox = (DPAD_C[0] - 38, DPAD_C[1] - 38, DPAD_C[0] + 39, DPAD_C[1] + 39)
    def crop(img, b): return img[b[1]:b[3], b[0]:b[2]].copy()
    row1 = [('НОРМА', crop(on, dbox))]
    for dname, lab in [('up', 'ВВЕРХ'), ('down', 'ВНИЗ'), ('left', 'ВЛЕВО'), ('right', 'ВПРАВО'), ('center', 'ЦЕНТР')]:
        f = on.copy(); press_dpad(f, dname); row1.append((lab, crop(f, dbox)))
    row2 = []
    for i, lab in enumerate(['×', 'МЕНЮ', 'ПИТ', 'РАМКА', 'ОК']):
        x0, y0, x1, y1 = HARD[i]; b = (x0 - 3, 127, x1 + 4, 147)
        f = on.copy(); press_hard(f, i)
        row2.append((lab, crop(on, b), crop(f, b)))
    bb = (BACK_C[0] - 15, BACK_C[1] - 15, BACK_C[0] + 16, BACK_C[1] + 16)
    sq = (SQUARE[0] - 4, SQUARE[1] - 4, SQUARE[2] + 6, SQUARE[3] + 6)
    f1 = on.copy(); press_back(f1); f2 = on.copy(); press_square(f2)
    row3 = [('НАЗАД', crop(on, bb), crop(f1, bb)), ('ОКНА', crop(on, sq), crop(f2, sq))]

    SW, SHH = 520, 200
    sheet = np.zeros((SHH, SW, 4), np.uint8); sheet[...] = hx('#101215')
    def paste(img, x, y):
        a = img[..., 3] > 0
        sheet[y:y + img.shape[0], x:x + img.shape[1]][a] = img[a]
    label(sheet, 6, 4, 'КРЕСТОВИНА', hx('#8A919B'))
    x = 6
    for lab, im in row1:
        paste(im, x, 14); label(sheet, x + 38 - text_w(lab) // 2, 94, lab); x += 85
    label(sheet, 6, 106, 'КЛАВИШИ: НОРМА / НАЖАТ', hx('#8A919B'))
    x = 6
    for lab, a, b in row2:
        paste(a, x, 116); paste(b, x + 39, 116)
        label(sheet, x + 39 - text_w(lab) // 2, 138, lab); x += 86
    x = 6
    for lab, a, b in row3:
        paste(a, x, 152); paste(b, x + a.shape[1] + 2, 152)
        label(sheet, x + a.shape[1] - text_w(lab) // 2, 186, lab); x += a.shape[1] * 2 + 24
    return sheet

# ================================================================ 3. stealth HUD
HUD_W, HUD_H = 90, 30          # including the double outline
def hud(state):
    g = np.zeros((HUD_H + 10, HUD_W + 10, 4), np.uint8)
    ox, oy = 5, 5
    h, w = HUD_H, HUD_W
    def R(x0, y0, x1, y1, c): g[oy + y0:oy + y1 + 1, ox + x0:ox + x1 + 1] = c
    def Pp(x, y, c):
        if 0 <= oy + y < g.shape[0] and 0 <= ox + x < g.shape[1]: g[oy + y, ox + x] = c
    # double dark outline: OUT / graphite hairline / OUT
    R(0, 0, w - 1, h - 1, C['OUT']); R(1, 1, w - 2, h - 2, hx('#3B414A')); R(2, 2, w - 3, h - 3, C['OUT'])
    for (x, y) in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]: g[oy + y, ox + x] = 0
    # plate (rubber black) with bevel
    R(3, 3, w - 4, h - 4, C['RB']); R(3, 3, w - 4, 3, C['RB_HI']); R(3, 3, 3, h - 4, C['RB_HI'])
    R(3, h - 4, w - 4, h - 4, C['RB_LO']); R(w - 4, 3, w - 4, h - 4, C['RB_LO'])
    R(5, 5, 13, 5, C['R2'])                                              # crimson accent stripe
    # crimson cap with the eye
    R(5, 8, 17, 21, C['OUT']); R(6, 9, 16, 20, C['CR']); R(6, 9, 16, 9, C['CR_HI']); R(6, 9, 6, 20, C['CR_HI'])
    R(16, 9, 16, 20, C['CR_LO']); R(6, 20, 16, 20, C['CR_DEEP'])
    eye = {0: ["..###..", ".#...#.", "#..#..#", ".#...#.", "..###.."],
           1: [".......", ".#####.", "#..#..#", ".#####.", "......."],
           2: [".......", ".......", "#######", ".#.#.#.", "......."]}[state]
    ec = {0: C['CR_GLINT'], 1: C['CR_GLINT'], 2: C['G1']}[state]
    for ry, row in enumerate(eye):
        for rx, c in enumerate(row):
            if c == '#': Pp(8 + rx, 12 + ry, ec)
    if state == 0: Pp(11, 14, C['R1'])
    if state == 1: Pp(11, 14, C['R2'])
    # phosphor window
    R(20, 5, w - 6, h - 6, C['OUT']); R(21, 6, w - 7, h - 7, C['SBG'])
    for y in range(6, h - 6):
        for x in range(21, w - 6):
            if x % 3 == 2 or y % 3 == 2: Pp(x, y, C['SGRID'])
    # 10-segment stealth bar
    lit = {0: 0, 1: 6, 2: 10}[state]
    for i in range(10):
        x = 24 + i * 5
        if i < lit:
            R(x, 8, x + 3, 13, C['G1'] if state == 2 else C['G2']); R(x, 8, x + 3, 8, C['G1'] if state != 2 else hx('#E6FFD8'))
        elif state == 1 and i == lit:
            R(x, 11, x + 3, 13, C['G3']); R(x, 8, x + 3, 10, C['G5'])
        else:
            R(x, 8, x + 3, 13, C['G5']); R(x, 13, x + 3, 13, C['G4'])
    lamp = {0: C['R1'], 1: C['G3'], 2: C['G1']}[state]
    R(76, 8, 78, 13, lamp); R(76, 8, 78, 8, hx('#FF9A8A') if state == 0 else C['G1'])
    # 3 packet slots
    filled = {0: 0, 1: 1, 2: 3}[state]
    for i in range(3):
        x = 24 + i * 7
        R(x, 16, x + 4, 20, C['G4'])
        if i < filled: R(x + 1, 17, x + 3, 19, C['R1'] if (state == 2 and i == 2) else C['G2'])
        else: R(x + 1, 17, x + 3, 19, C['SBG'])
    s, c = {0: ('0%', C['R1']), 1: ('60%', C['G2']), 2: ('ГОТОВ', C['G1'])}[state]
    text(g, ox + 47, oy + 15, s, c)
    if state == 2:                                   # sharp red/green flash: corner rays + lit rim
        R(3, 3, w - 4, 3, C['G2']); R(3, 3, 3, h - 4, C['G2'])
        for (x, y, dx, dy) in [(-1, -1, -1, -1), (w, -1, 1, -1), (-1, h, -1, 1), (w, h, 1, 1)]:
            for k in range(6):
                Pp(x + dx * k, y + dy * k, C['G1'] if k < 3 else C['R1'])
        for (x, y) in [(w // 2, -2), (w // 2, -3), (w // 2 - 20, -2), (w // 2 + 20, -2), (w // 2, h + 1), (w // 2, h + 2)]:
            Pp(x, y, C['R1'] if x != w // 2 else C['G1'])
    return g

def bg_cave(w, h):
    rnd = random.Random(3)
    b = np.zeros((h, w, 4), np.uint8)
    tones = [hx('#2B2620'), hx('#332C25'), hx('#25211C'), hx('#3A322A')]
    for ty in range(0, h, 8):
        for tx in range(0, w, 8):
            c = tones[rnd.randrange(4)]
            b[ty:ty + 8, tx:tx + 8] = c
            b[ty + 7:ty + 8, tx:tx + 8] = hx('#1C1915'); b[ty:ty + 8, tx + 7:tx + 8] = hx('#1C1915')
            b[ty:ty + 1, tx:tx + 7] = hx('#40372E') if c == tones[3] else c
    # a darker cave void blob for depth
    for ty in range(0, h, 8):                       # cave void: whole tiles darkened, no smooth edge
        for tx in range(0, w, 8):
            if ((tx + 4 - w * 0.55) / (w * 0.42)) ** 2 + ((ty + 4 - h * 0.5) / (h * 0.55)) ** 2 < 1:
                b[ty:ty + 8, tx:tx + 8, :3] = (b[ty:ty + 8, tx:tx + 8, :3].astype(int) * 0.55).astype(np.uint8)
    b[..., 3] = 255
    return b

def bg_day(w, h):
    b = np.zeros((h, w, 4), np.uint8)
    bands = [hx('#5D93F2'), hx('#6AA0F6'), hx('#79ADFA'), hx('#8ABBFD'), hx('#9CC8FF')]
    sky_h = h - 16
    for i, c in enumerate(bands):
        b[i * sky_h // 5:(i + 1) * sky_h // 5] = c
    # a Terraria-ish pixel cloud
    for (cx, cy, r) in [(60, 9, 6), (70, 7, 7), (80, 10, 5), (230, 12, 5), (238, 9, 6)]:
        yy, xx = np.mgrid[0:h, 0:w]
        m = ((xx - cx) ** 2 + (yy - cy) ** 2 <= r * r) & (yy < sky_h)
        b[m] = hx('#F2F6FF')
        b[m & ((xx - cx) ** 2 + (yy - cy - 2) ** 2 > r * r)] = hx('#D5E2F7')
    b[sky_h:sky_h + 3] = hx('#4CAF34'); b[sky_h:sky_h + 1] = hx('#6FD04C')
    for x in range(0, w, 5): b[sky_h - 1, x] = hx('#4CAF34'); b[sky_h - 2, x + 2 if x + 2 < w else x] = hx('#6FD04C')
    rnd = random.Random(8)
    for ty in range(sky_h + 3, h, 8):
        for tx in range(0, w, 8):
            c = [hx('#976B4B'), hx('#8A6045'), hx('#A57755')][rnd.randrange(3)]
            b[ty:ty + 8, tx:tx + 8] = c; b[ty:ty + 8, tx + 7:tx + 8] = hx('#6E4A33')
    b[..., 3] = 255
    return b

def hud_sheet():
    huds = [hud(s) for s in range(3)]
    cw = HUD_W + 10 + 8
    pw, ph = 8 + cw * 3, HUD_H + 10 + 30
    out = np.zeros((ph * 2 + 26, pw, 4), np.uint8); out[...] = hx('#101215')
    label(out, 6, 3, 'ПЕЩЕРА (НОЧЬ)', hx('#8A919B')); label(out, 6, ph + 15, 'ДЕНЬ: НЕБО И ТРАВА', hx('#8A919B'))
    for p, bg in enumerate([bg_cave(pw, ph), bg_day(pw, ph)]):
        y0 = 12 + p * (ph + 12)
        out[y0:y0 + ph] = bg
        for s, g_ in enumerate(huds):
            x, y = 8 + s * cw, y0 + 6
            a = g_[..., 3] > 0
            out[y:y + g_.shape[0], x:x + g_.shape[1]][a] = g_[a]
    strip = np.zeros((HUD_H + 10, (HUD_W + 10) * 3, 4), np.uint8)
    for s, g_ in enumerate(huds): strip[:, s * (HUD_W + 10):(s + 1) * (HUD_W + 10)] = g_
    return out, strip

# ================================================================ 4. hack minigame
def hack_screen(img, gx0, gy0, gx1, gy1):
    blank_screen(img, gx0, gy0, gx1, gy1)
    X, Y = SX, SY
    def T(x, y, s, c): text(img, X + x, Y + y, s, C[c])
    def R(x0, y0, x1, y1, c): rect(img, X + x0, Y + y0, X + x1, Y + y1, C[c])
    def Pp(x, y, c): px(img, X + x, Y + y, C[c])
    # status + timer
    T(0, 0, '[', 'R1'); T(6, 0, 'ВЗЛОМ 2/3', 'G1'); T(60, 0, ']', 'R1')
    stamp(img, X + 104, Y, [".###.", "#.#.#", "#.##.", "#...#", ".###."], C['G2'])
    for i in range(10):
        c = 'G2' if i < 5 else ('R1' if i == 5 else 'G5')
        R(112 + i * 5, 1, 115 + i * 5, 5, c)
    R(0, 9, 169, 9, 'G3')
    # frequency readout
    T(0, 12, '433.92', 'G1'); T(40, 12, 'МГЦ', 'G3')
    for i, hgt in enumerate((2, 3, 5, 7)): R(150 + i * 3, 19 - hgt, 151 + i * 3, 18, 'G2' if i < 3 else 'G4')
    # scope box
    y0, y1 = 22, 72
    R(0, y0, 169, y0, 'G4'); R(0, y1, 169, y1, 'G4'); R(0, y0, 0, y1, 'G4'); R(169, y0, 169, y1, 'G4')
    for gy in range(y0 + 10, y1, 10):
        for gx in range(2, 168, 3): Pp(gx, gy, 'G5')
    for gx in range(17, 169, 17):
        for gy in range(y0 + 2, y1, 3): Pp(gx, gy, 'G5')
    # red trap zone (hatched) and the capture zone (lighter band)
    tz0, tz1 = 30, 45
    R(tz0, y0 + 1, tz1, y1 - 1, 'R3')
    for k in range(-60, 60, 4):
        for t in range(0, 60):
            x, y = tz0 + k + t, y0 + 1 + t
            if tz0 <= x <= tz1 and y0 < y < y1: Pp(x, y, 'R2')
    R(tz0, y0 + 1, tz0, y1 - 1, 'R1'); R(tz1, y0 + 1, tz1, y1 - 1, 'R1')
    cz0, cz1 = 100, 124
    R(cz0, y0 + 1, cz1, y1 - 1, 'G5')
    for gy in range(y0 + 1, y1, 2): Pp(cz0, gy, 'G3'); Pp(cz1, gy, 'G3')
    stamp(img, X + (cz0 + cz1) // 2 - 2, Y + y0 + 2, ["#####", ".###.", "..#.."], C['G3'])
    # waveform: noise in the trap, carrier peak in the capture zone
    mid = (y0 + y1) // 2
    rnd = random.Random(21)
    prev = None
    for x in range(1, 169):
        amp = 4 + 15 * np.exp(-((x - 112) / 11.0) ** 2)
        v = np.sin(x * 0.62) * amp
        if tz0 <= x <= tz1: v = rnd.choice([-1, 1]) * rnd.randint(6, 18)
        y = int(round(mid - v)); y = max(y0 + 2, min(y1 - 2, y))
        col = C['R1'] if tz0 <= x <= tz1 else (C['G1'] if abs(v) > 12 else C['G2'])
        if prev is not None: line(img, X + x - 1, Y + prev, X + x, Y + y, col)
        prev = y
    # cursor
    cx_ = 109
    for gy in range(y0 + 1, y1): Pp(cx_, gy, 'G1') if gy % 2 == 0 else None
    stamp(img, X + cx_ - 2, Y + y0 - 3, ["#####", ".###.", "..#.."], C['G1'])
    stamp(img, X + cx_ - 2, Y + y1 + 1, ["..#..", ".###.", "#####"], C['G1'])
    # scale
    for gx in range(0, 170, 17): R(gx, y1 + 1, gx, y1 + 2, 'G3') if not (cx_ - 2 <= gx <= cx_ + 2) else None
    T(0, 76, '430', 'G3'); T(85 - 8, 76, '433', 'G3'); T(169 - 17, 76, '436', 'G3')
    # sync meter
    T(0, 84, 'СИНХР', 'G3')
    R(33, 85, 120, 89, 'G4'); R(34, 86, 34 + 60, 88, 'G2'); R(34 + 61, 86, 119, 88, 'SBG')
    R(0, 92, 169, 92, 'G3')
    def tab(x, s, w=None):
        w = w or text_w(s) + 6
        R(x, 94, x + w - 1, 103, 'G4'); R(x, 94, x + w - 1, 94, 'G3'); T(x + 3, 96, s, 'G2')
    tab(0, 'ВЫХОД'); tab(170 - (text_w('ЗАХВАТ') + 6), 'ЗАХВАТ')

def hack_device():
    img = device(True, hack_screen)
    press_dpad(img, 'center', glow=True)
    x, y = LEFT_LEDS[1]                                  # left LED blinks red
    rect(img, x, y, x + 7, y, C['R1']); rect(img, x, y + 1, x + 7, y + 1, C['R2']); px(img, x, y, hx('#FF9A8A'))
    rect(img, x - 1, y - 1, x + 8, y - 1, C['R3']); rect(img, x - 1, y + 2, x + 8, y + 2, C['R3'])
    return img

# ================================================================ main
if __name__ == '__main__':
    frames, on = boot_frames()
    export_anim(frames, 'pager_boot_anim')
    print('boot frames:', len(frames), 'duration %.2fs' % (len(frames) / 12))
    save_pair(buttons_sheet(on), 'pager_buttons_states')
    sheet, strip = hud_sheet()
    save_pair(sheet, 'rogue_stealth_hud'); Image.fromarray(strip, 'RGBA').save(os.path.join(HERE, 'rogue_stealth_hud_states_1x.png'))
    save_pair(hack_device(), 'pager_hack_minigame')
    # identity check: kit device == approved v2 device
    v2on = np.array(Image.open(os.path.join(HERE, '..', 'v2_flipper_exact', 'pager_on_1x.png')).convert('RGBA'))
    print('v2 identity:', 'OK' if np.array_equal(v2on, on) else 'MISMATCH %d px' % int((v2on != on).any(2).sum()))
