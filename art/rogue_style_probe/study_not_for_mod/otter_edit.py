# Otter derived by EDITING the transferred pixel art (dolphin_idx.npy): the beak is removed, an otter muzzle,
# ears and whiskers are drawn in the same 4 tones and line weight. Tones: 0 ink, 1 dark, 2 mid, 3 paper.
import sys
import numpy as np
from PIL import Image, ImageDraw
idx0 = np.load('dolphin_idx.npy'); pal = np.load('dolphin_pal.npy')
H, W = idx0.shape

def blit(m, x, y, art):
    for j, row in enumerate(art.strip('\n').split('\n')):
        for i, c in enumerate(row):
            if c != '.' and 0 <= y + j < H and 0 <= x + i < W: m[y + j, x + i] = int(c)

def erase_beak(m):
    # beak tip in front of the visor, then the jaws below it, back to the head's front contour
    for y in range(62, 81):
        m[y, :max(0, 22 - (80 - y) // 3)] = 3
    for y in range(80, 112):
        m[y, :62] = 3

def save(m, name, scale=6, grid=False):
    img = Image.fromarray(pal[m]).resize((W * scale, H * scale), Image.NEAREST)
    if grid:
        d = ImageDraw.Draw(img)
        for v in range(0, W, 10): d.line([(v * scale, 0), (v * scale, H * scale)], fill=(0, 120, 255)); d.text((v * scale + 2, 2), str(v), fill=(0, 0, 255))
        for v in range(0, H, 10): d.line([(0, v * scale), (W * scale, v * scale)], fill=(0, 120, 255)); d.text((2, v * scale + 2), str(v), fill=(0, 0, 255))
    img.save(name)

if __name__ == '__main__' and sys.argv[1:] == ['hole']:
    m = idx0.copy(); erase_beak(m); save(m, 'otter_hole_grid_x6.png', grid=True)

MUZZLE = {76: (38, 64), 77: (36, 64), 78: (34, 64), 79: (32, 64), 80: (30, 64), 81: (29, 64), 82: (28, 64)}
MUZZLE.update({y: (27, 64) for y in range(83, 97)})
MUZZLE.update({97: (28, 64), 98: (28, 63), 99: (29, 63), 100: (30, 63), 101: (31, 63), 102: (32, 63), 103: (33, 63),
               104: (34, 62), 105: (36, 62), 106: (38, 62), 107: (40, 61), 108: (43, 60), 109: (47, 59), 110: (51, 57)})

def line(m, a, b, t):
    (x0, y0), (x1, y1) = a, b
    dx, dy = abs(x1 - x0), -abs(y1 - y0); sx = 1 if x0 < x1 else -1; sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        if 0 <= x0 < W and 0 <= y0 < H: m[y0, x0] = t
        if x0 == x1 and y0 == y1: break
        e2 = 2 * err
        if e2 >= dy: err += dy; x0 += sx
        if e2 <= dx: err += dx; y0 += sy

def muzzle(m, mouth='smile', whisk='long'):
    mz = np.zeros((H, W), bool)
    for y, (a, b) in MUZZLE.items(): mz[y, a:b + 1] = True
    m[mz] = 3
    inner = mz.copy()
    inner[1:-1, 1:-1] = mz[1:-1, 1:-1] & mz[:-2, 1:-1] & mz[2:, 1:-1] & mz[1:-1, :-2] & mz[1:-1, 2:]
    e = mz & ~inner
    e[:, 60:] = False                                  # the right side runs into the head: no line there
    e[76:78, 50:] = False                              # top tucks under the visor
    m[e] = 0
    for y in range(90, 110):                           # lower muzzle in shade: a band along the front-bottom line
        for x in range(MUZZLE[y][0] + 1, min(MUZZLE[y][1], 59)):
            if m[y, x] == 3 and (x <= MUZZLE[y][0] + 2 or y >= 99 and (MUZZLE.get(y + 3) is None or x < MUZZLE[y + 3][0] + 2 or x > MUZZLE[y + 3][1] - 6)):
                m[y, x] = 2
    for y in range(103, 110):                          # chin in mid tone, one row inside the line
        for x in range(MUZZLE[y][0] + 1, min(MUZZLE[y][1], 60)):
            if m[y, x] == 3 and m[y + 1, x] == 0 or (m[y, x] == 3 and y >= 105): m[y, x] = 2
    # nose: wide, flat-topped, with a highlight
    blit(m, 25, 78, """
....0000000000....
..00000000000000..
.0002222000000000.
00222200000000000.
0022000000000000..
.00000000000000...
..000000000000....
....000000000.....
......00000.......
""")
    line(m, (33, 87), (33, 89), 0); line(m, (34, 87), (34, 89), 0)                     # philtrum
    if mouth == 'smile':
        blit(m, 26, 89, """
.....00..............
...000.000...........
.000.....0000.....000
00..........000000000
""")
    elif mouth == 'open':
        blit(m, 27, 88, """
......00...........
....000.000........
..00000000000000...
.0111111111111110..
.0112222222211110..
..01122222221110...
...00111111110.....
.....000000000.....
""")
    elif mouth == 'tooth':
        blit(m, 26, 89, """
.....00..........
...000.000.......
.000.....00000000
00...03330.......
.....0330........
.....000.........
""")
    for (x, y) in [(43, 84), (46, 83), (49, 85), (44, 87), (47, 87), (50, 88)]:   # whisker pads
        m[y, x] = 1
    ln = {'long': [((42, 85), (10, 78)), ((43, 87), (8, 88)), ((44, 89), (12, 98))],
          'short': [((42, 85), (18, 80)), ((43, 87), (16, 88)), ((44, 89), (19, 95))]}[whisk]
    for a, b in ln: line(m, a, b, 0)

def ear2(m):
    blit(m, 84, 19, """
..00000..
.0333330.
033111330
031111130
""")

def scar(m):
    line(m, (46, 92), (56, 101), 0); line(m, (47, 92), (57, 101), 3)
    blit(m, 95, 24, '...0..|..030.|...0..'.replace('|', chr(10)))      # a notch torn out of the ear

def ear(m):
    blit(m, 95, 24, """
...00000....
..0333330...
.033111330..
.031111130..
0331111130..
031111113300
03111111133.
""")

def otter(mouth, whisk, extra=()):
    m = idx0.copy(); erase_beak(m)
    if 'ear2' in extra: ear2(m)
    muzzle(m, mouth, whisk); ear(m)
    if 'scar' in extra: scar(m)
    m[94:98, 60:68] = np.where(m[94:98, 60:68] == 0, 2, m[94:98, 60:68])   # the old beak corner, softened
    return m

if __name__ == '__main__' and sys.argv[1:] == ['variants']:
    vs = [('smile', 'long', ()), ('open', 'short', ('ear2',)), ('tooth', 'short', ('scar',))]
    sheet = Image.new('RGB', (len(vs) * (W * 4 + 16), H * 4), (40, 20, 5))
    for k, (mo, wh, ex) in enumerate(vs):
        m = otter(mo, wh, ex)
        Image.fromarray(pal[m]).save('otter_v%d_1x.png' % (k + 1))
        sheet.paste(Image.fromarray(pal[m]).resize((W * 4, H * 4), Image.NEAREST), (k * (W * 4 + 16), 0))
    sheet.save('otter_variants.png')
