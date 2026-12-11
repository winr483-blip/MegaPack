"""The reference sheet as clean pixel art, without the image generator's artefacts.

1. base_art(): grain and mottling are flattened at full resolution, the result is brought down to the grid with a
   limited palette, and lonely pixels and one-pixel edge bumps are removed over the whole sheet.
2. Everything the generator only sketched is drawn again with whole pixels: screen backgrounds, rulers, frames,
   leader lines, the chip, every graph, icons, displays, the HUD and all lettering (mock text becomes real readouts).
Coordinates are art pixels (1000x558).
Outputs: trauma_clean_1x.png (the asset) and trauma_clean_2x.png (preview).
"""
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from make_trauma_grid import CELL, HERE
from pixel_font import BIG, SMALL, head, head_width, text_width, write

W, H = 1000, 558
CY = (74, 226, 236)
CY_T = (92, 212, 226)
CY_M = (36, 148, 184)
CY_D = (22, 84, 122)
RED = (232, 72, 90)
RED_D = (112, 30, 60)
ORANGE = (246, 150, 76)
LEAD = (255, 146, 84)
LEAD_D = (104, 36, 52)
BACKDROP = (25, 26, 36)

REF = cv2.imread(os.path.join(HERE, 'reference.jpg'))


# ============================================================================ 1. base
def _lab(a):
    return cv2.cvtColor(a.astype(np.float32) / 255.0, cv2.COLOR_RGB2Lab)


def _nearest(points, centre):
    out = np.empty(len(points), int)
    for i in range(0, len(points), 40000):
        part = points[i:i + 40000]
        d = (part ** 2).sum(1)[:, None] - 2 * part @ centre.T + (centre ** 2).sum(1)[None]
        out[i:i + 40000] = d.argmin(1)
    return out


def shared_palette(frames, size=256, rounds=14):
    """k-means in Lab, weighted so that small accents (green vial, diodes) keep their own colours"""
    px = np.concatenate([np.asarray(fr, dtype=np.uint8).reshape(-1, 3) for fr in frames[::3]]).astype(np.int64)
    packed, count = np.unique((px[:, 0] << 16) | (px[:, 1] << 8) | px[:, 2], return_counts=True)
    col = np.stack([packed >> 16, (packed >> 8) & 255, packed & 255], axis=1).astype(np.uint8)
    points = _lab(col[None])[0]
    weight = (count ** .4).astype(np.float32)
    size = min(size, len(col))
    rnd = np.random.RandomState(3)
    centre = points[rnd.choice(len(points), size, replace=False, p=weight / weight.sum())].copy()
    for _ in range(rounds):
        near = _nearest(points, centre)
        total = np.bincount(near, weights=weight, minlength=size)
        for ch in range(3):
            summed = np.bincount(near, weights=weight * points[:, ch], minlength=size)
            centre[total > 0, ch] = summed[total > 0] / total[total > 0]
    near = _nearest(points, centre)
    total = np.bincount(near, weights=weight, minlength=size)
    rgb = np.zeros((size, 3))
    for ch in range(3):
        summed = np.bincount(near, weights=weight * col[:, ch], minlength=size)
        rgb[total > 0, ch] = summed[total > 0] / total[total > 0]
    return np.round(rgb[total > 0])


def quantize(images, colours):
    pal = Image.new('P', (1, 1))
    pal.putpalette(colours.astype(np.uint8).ravel().tolist())
    return [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in images]


def _neighbours(idx):
    pad = np.pad(idx, 1, mode='edge')
    return np.stack([pad[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx])


def _despeckle(idx, lab, max_de):
    around = _neighbours(idx)
    res = idx.copy()
    for y, x in zip(*np.nonzero((around == idx).sum(0) == 0)):
        vals, c = np.unique(around[:, y, x], return_counts=True)
        vals = vals[c >= 2] if (c >= 2).any() else around[:, y, x]
        d = np.linalg.norm(lab[vals] - lab[idx[y, x]], axis=1)
        if d.min() < max_de:
            res[y, x] = vals[d.argmin()]
    return res


def _trim_bumps(idx, lab, max_de):
    pad = np.pad(idx, 1, mode='edge')
    up, down, left, right = pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]
    res = idx.copy()
    for a, b, c in ((up, down, left), (up, down, right), (left, right, up), (left, right, down)):
        m = (a == b) & (b == c) & (a != idx) & (np.linalg.norm(lab[a] - lab[idx], axis=2) < max_de)
        res[m] = a[m]
    return res


def _merge_islands(idx, lab, size, max_de):
    res = idx.copy()
    for v in np.unique(idx):
        label, n = ndimage.label(idx == v)
        if not n:
            continue
        sizes = np.bincount(label.ravel())
        for i, box in enumerate(ndimage.find_objects(label), 1):
            if sizes[i] > size:
                continue
            y0, y1 = max(0, box[0].start - 1), min(H, box[0].stop + 1)
            x0, x1 = max(0, box[1].start - 1), min(W, box[1].stop + 1)
            m = label[y0:y1, x0:x1] == i
            vals, c = np.unique(idx[y0:y1, x0:x1][ndimage.binary_dilation(m) & ~m], return_counts=True)
            best = vals[c.argmax()]
            if np.linalg.norm(lab[best] - lab[v]) < max_de:
                res[y0:y1, x0:x1][m] = best
    return res


def base_art():
    smooth = cv2.pyrMeanShiftFiltering(REF, 5, 17)
    smooth = cv2.bilateralFilter(smooth, 5, 22, 3)
    small = cv2.resize(smooth, (W, H), interpolation=cv2.INTER_AREA)
    sharp = cv2.addWeighted(small, 1.3, cv2.GaussianBlur(small, (0, 0), .8), -.3, 0)
    sharp = cv2.cvtColor(sharp, cv2.COLOR_BGR2RGB)
    pal = shared_palette([Image.fromarray(sharp)], 128).astype(np.uint8)
    lab = _lab(pal[None])[0]
    idx = _nearest(_lab(sharp).reshape(-1, 3), lab).reshape(H, W)
    idx = _merge_islands(idx, lab, 5, 14)
    idx = _despeckle(idx, lab, 36)
    idx = _trim_bumps(idx, lab, 26)
    idx = _despeckle(idx, lab, 36)
    return pal[idx].astype(float)


# ============================================================================ drawing helpers
def fill(a, x0, y0, x1, y1, col):
    a[y0:y1 + 1, x0:x1 + 1] = col


def _mask(pts, width=1):
    mask = Image.new('L', (W, H), 0)
    ImageDraw.Draw(mask).line([(int(x), int(y)) for x, y in pts], fill=255, width=width)
    return np.array(mask) > 0


def line(a, pts, col, width=1):
    a[_mask(pts, width)] = col


def frame(a, x0, y0, x1, y1, col):
    a[y0, x0:x1 + 1] = col
    a[y1, x0:x1 + 1] = col
    a[y0:y1 + 1, x0] = col
    a[y0:y1 + 1, x1] = col


def stamp(a, x, y, art, col):
    for dy, row in enumerate(art.split()):
        for dx, bit in enumerate(row):
            if bit == '#':
                a[y + dy, x + dx] = col


def glow_line(a, pts, core, halo):
    m = _mask(pts)
    ring = ndimage.binary_dilation(m) & ~m
    a[ring] = a[ring] * .45 + np.array(halo, float) * .55
    a[m] = core


# ============================================================================ 2. main screen
SCREEN = [(104, 83), (528, 83), (533, 88), (533, 378), (528, 383), (104, 383), (99, 378), (99, 88)]


def _screen_field():
    yy, xx = np.mgrid[0:H, 0:W]
    t = np.clip(np.hypot((xx - 316) / 260.0, (yy - 233) / 190.0), 0, 1)
    steps = np.array([(12, 34, 72), (11, 31, 66), (10, 28, 60), (9, 25, 54), (8, 22, 48)], float)
    colour = steps[np.clip((t * len(steps)).astype(int), 0, len(steps) - 1)]
    grid_line = ((xx - 106) % 17 == 0) | ((yy - 86) % 17 == 0)
    colour[grid_line] = colour[grid_line] * .55 + np.array((22, 66, 108), float) * .45
    return colour


FIELD = _screen_field()


def field(a, x0, y0, x1, y1):
    """clear a rectangle of the main screen back to its empty field"""
    a[y0:y1 + 1, x0:x1 + 1] = FIELD[y0:y1 + 1, x0:x1 + 1]


def screen_background(a):
    """one calm gradient with an even grid, in place of the mottled one"""
    mask = Image.new('L', (W, H), 0)
    ImageDraw.Draw(mask).polygon(SCREEN, fill=255)
    inside = np.array(mask) > 0
    back = inside & (a[..., 1] < 56) & (a[..., 2] < 108) & (a[..., 2] > a[..., 0] + 12)
    # glow around the drawings stays: only pixels that belong to the flat field are repainted
    repaint = back & (ndimage.uniform_filter(back.astype(float), 3) > .75)
    a[repaint] = FIELD[repaint]


def rulers(a):
    field(a, 105, 87, 182, 100)
    fill(a, 108, 91, 122, 93, CY_M)
    for x, w in ((125, 8), (135, 9), (146, 10), (158, 8)):
        fill(a, x, 91, x + w - 1, 91, CY_D)
    for top, bottom in ((103, 223), (240, 362)):
        field(a, 107, top - 1, 126, bottom + 1)
        field(a, 127, top - 1, 126 + 1, bottom + 1)
        fill(a, 128, top, 128, bottom, CY_D)
        for i, y in enumerate(range(top, bottom + 1, 6)):
            fill(a, 119 if i % 4 == 0 else 123, y, 127, y, CY_M if i % 4 == 0 else CY_D)
    field(a, 105, 372, 200, 379)
    for x0, x1, col in ((107, 119, CY_D), (121, 123, CY_D), (125, 139, CY_M), (141, 143, CY_D), (146, 148, CY_D),
                        (151, 172, CY_M), (175, 179, CY_D), (182, 186, CY_D)):
        fill(a, x0, 375, x1, 377, col)
    fill(a, 205, 375, 217, 377, CY_M)
    field(a, 470, 372, 524, 379)
    for x0, x1 in ((473, 489), (493, 494), (498, 500), (503, 505), (509, 518)):
        fill(a, x0, 375, x1, 377, CY_D)


def panels(a):
    rounded = lambda x0, y0, x1, y1: [(x0 + 3, y0), (x1 - 3, y0), (x1, y0 + 3), (x1, y1 - 3), (x1 - 3, y1), (x0 + 3, y1),
                                      (x0, y1 - 3), (x0, y0 + 3), (x0 + 3, y0)]
    shapes = [rounded(127, 102, 247, 205), rounded(258, 154, 400, 307), rounded(424, 180, 503, 335),
              [(130, 238), (243, 238), (246, 241), (246, 305), (253, 312), (270, 312), (270, 359), (267, 362),
               (130, 362), (127, 359), (127, 241), (130, 238)]]
    for pts in shapes:
        band = ndimage.binary_dilation(_mask(pts))
        a[band & (a[..., 1] > 90) & (a[..., 0] < a[..., 1] * .75)] = (10, 30, 64)
        glow_line(a, pts, (60, 196, 220), (14, 66, 104))


LEADERS = [
    [(212, 132), (234, 110), (251, 110)],
    [(192, 163), (192, 211), (204, 223), (284, 223)],
    [(196, 163), (196, 211), (204, 219), (280, 219)],
    [(214, 188), (214, 199), (229, 214), (272, 214)],
    [(372, 207), (404, 207), (409, 203), (409, 173), (406, 170), (400, 170)],
    [(386, 183), (409, 183)],
    [(378, 216), (407, 216), (411, 220), (411, 272), (415, 276), (423, 276)],
    [(266, 320), (374, 320), (385, 309)],
    [(364, 319), (374, 309)],
    [(186, 272), (194, 264), (197, 264)],
    [(272, 329), (281, 329), (288, 337)],
]


def leaders(a):
    for pts in LEADERS:
        band = ndimage.binary_dilation(_mask(pts), iterations=2)
        old = band & (a[..., 0] > 70) & (a[..., 0] > a[..., 1] * .95)
        source = np.where(old[..., None], np.nan, a)
        for y, x in zip(*np.nonzero(old)):
            patch = source[y - 3:y + 4, x - 3:x + 4].reshape(-1, 3)
            patch = patch[~np.isnan(patch[:, 0])]
            a[y, x] = np.median(patch, axis=0) if len(patch) else (10, 30, 64)
    for pts in LEADERS:
        glow_line(a, pts, LEAD, LEAD_D)


def chip(a):
    # clear the muddy pins back to brain tissue
    area = a[114:168, 170:232]
    junk = ((area[..., 0] > area[..., 1] * .9) & (area[..., 0] > 55)) | (area.max(axis=2) < 38)
    area[junk] = np.median(area[(~junk) & (area[..., 1] < 110)], axis=0)
    dark, pin, tip = (8, 10, 30), (206, 62, 140), (244, 204, 232)
    for y in (134, 139, 143):
        fill(a, 175, y - 1, 183, y + 1, dark); fill(a, 176, y, 183, y, pin); fill(a, 176, y, 177, y, tip)
        fill(a, 206, y - 1, 215, y + 1, dark); fill(a, 206, y, 214, y, pin); fill(a, 213, y, 214, y, tip)
    for x in (191, 195, 200):
        fill(a, x - 1, 121, x + 1, 129, dark); fill(a, x, 122, x, 129, pin); fill(a, x, 122, x, 123, tip)
        fill(a, x - 1, 150, x + 1, 160, dark); fill(a, x, 150, x, 159, pin); fill(a, x, 158, x, 159, tip)
    line(a, [(195, 121), (195, 118), (199, 115), (201, 115)], pin)
    line(a, [(214, 143), (219, 144), (223, 148), (223, 157), (218, 162), (209, 163), (205, 159), (205, 150)], (150, 34, 96))
    line(a, [(214, 139), (222, 139), (227, 144), (227, 160), (224, 160)], pin)
    fill(a, 184, 129, 206, 150, dark)
    fill(a, 185, 130, 205, 149, (104, 140, 190))
    fill(a, 185, 130, 205, 131, (160, 192, 228)); fill(a, 185, 130, 186, 149, (160, 192, 228))
    fill(a, 188, 133, 202, 146, (50, 70, 118))
    frame(a, 188, 133, 202, 146, (150, 186, 224))
    fill(a, 191, 136, 199, 143, (36, 44, 82))


def screen_text(a):
    for (x0, y0, x1, y1), rows in (((253, 100, 300, 125), ('ЧИП: ОК', 'НЕЙРО 82%', 'СИНАПС+')),
                                   ((198, 254, 244, 272), ('ВОЛОКНА', 'ТОНУС 74%')),
                                   ((282, 338, 330, 366), ('ПУЛЬС 128', 'ШОК 40%', 'БУФЕР ОК'))):
        field(a, x0, y0, x1, y1)
        for i, row in enumerate(rows):
            write(a, SMALL, x0 + 1, y0 + 2 + i * 8, row, CY_T)


def calibration(a):
    field(a, 406, 86, 524, 153)
    bg, grid_line = np.array((9, 28, 62), float), np.array((26, 78, 124), float)
    fill(a, 413, 102, 516, 145, bg)
    for x in range(413, 517, 8):
        fill(a, x, 102, x, 145, grid_line)
    for y in range(102, 146, 7):
        fill(a, 413, y, 516, y, grid_line)
    frame(a, 413, 102, 516, 145, (40, 120, 168))
    pts = [(414, 143), (425, 143), (429, 142), (434, 139), (438, 133), (441, 126), (445, 123), (449, 121), (454, 120),
           (459, 119), (464, 117), (468, 119), (473, 121), (477, 119), (482, 117), (486, 119), (492, 121), (496, 126),
           (499, 123), (503, 120), (507, 122), (511, 123), (515, 120)]
    glow_line(a, pts, CY, (16, 90, 124))
    for x in range(414, 517, 3):
        a[149, x] = CY_M
    for y in range(103, 145, 4):
        fill(a, 409, y, 410, y + 1, CY_M)
    title = 'КАЛИБРОВКА CRT/LED'
    write(a, BIG, 517 - text_width(BIG, title), 91, title, CY_T)


def headings(a):
    plate = np.median(a[45:56, 232:238].reshape(-1, 3), axis=0)
    fill(a, 238, 43, 386, 57, plate)
    title = '«КАРТА ТРАВМ»'
    head(a, 311 - head_width(title, 1) // 2, 45, title, CY)
    for x, y, word, box in ((258, 141, 'TORSO', (256, 139, 314, 152)), (130, 191, 'CORE', (129, 190, 178, 202)),
                            (130, 318, 'ARMS', (129, 317, 178, 329))):
        field(a, *box)
        head(a, x, y, word, CY)
    field(a, 422, 165, 476, 177)                                 # the duplicate SPINE above the panel
    field(a, 129, 330, 205, 345)
    write(a, SMALL, 131, 332, 'СИНТЕТИЧЕСКИЕ', CY_T)
    write(a, SMALL, 131, 339, 'ВОЛОКНА', CY_T)
    field(a, 422, 337, 509, 367)
    head(a, 425, 339, 'SPINE', CY)
    write(a, SMALL, 425, 353, 'СЕГМЕНТИРОВАННЫЙ', CY_T)
    write(a, SMALL, 425, 361, 'ИМПЛАНТ', CY_T)
    # autoinjector plate, without the stray last letter
    plate = np.median(a[408:420, 254:258].reshape(-1, 3), axis=0)
    fill(a, 256, 406, 379, 421, plate)
    word = 'АВТОИНЪЕКТОР'
    head(a, 316 - head_width(word, 1) // 2, 409, word, CY_T)
    for x0, x1 in ((230, 252), (381, 397)):
        fill(a, x0, 412, x1, 414, plate)
        fill(a, x0, 413, x1, 413, (240, 96, 80))


# ============================================================================ 3. triage
ICONS = [
    '....##.... ....##.... ....##.... .########. .########. ....##.... ....##.... ....##....',
    '...####... ...#..#... ########## #...##...# #.######.# #...##...# #........# ##########',
    '....#..... ....#..... ...##..... ...#.#..#. ####.#.### .....#.#.. .....##... ......#...',
    '...####... ....##.... ....##.... ...#..#... ..#....#.. ..######.. .########. ##########',
    '........## .......### ......###. .....#.#.. ....#.#... ...###.... ..###..... .##.......',
    '....##.... .....##... ....###... ...#..#... ...#...... ....#.#... .....#.... ..######..',
]
TRIANGLE = '.....#..... ....###.... ....#.#.... ...##.##... ...#.#.#... ..##.#.##.. ..#.....#.. .##..#..##. ###########'


def stripes(a, x0, y0, x1, y1, period, light, dark):
    yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
    on = ((xx + yy) % period) < (period + 1) // 2
    a[y0:y1 + 1, x0:x1 + 1] = np.where(on[..., None], np.array(light, float), np.array(dark, float))


def triage(a):
    bg = np.array((13, 24, 52), float)
    # header strip and its two window buttons
    fill(a, 741, 60, 889, 68, (42, 84, 118))
    fill(a, 890, 59, 913, 69, bg)
    stamp(a, 892, 62, '####### .#####. ..###.. ...#...', CY_M)
    frame(a, 905, 60, 912, 68, CY_M)
    stamp(a, 907, 62, '#..# .##. .##. #..#', CY)
    fill(a, 681, 58, 731, 69, (10, 24, 50))
    head(a, 683, 59, 'ТРИАЖ', CY)
    # electrocardiogram on an even grid
    grid_line = (24, 52, 86)
    fill(a, 681, 71, 858, 135, (11, 22, 50))
    for x in range(691, 859, 14):
        fill(a, x, 71, x, 135, grid_line)
    for y in (76, 91, 107, 124):
        fill(a, 681, y, 858, y, grid_line)
    beat = [(-15, 108), (-12, 108), (-9, 103), (-6, 108), (-5, 108), (-3, 111), (0, 77), (3, 123), (5, 108), (10, 108),
            (13, 101), (15, 101), (19, 108), (35, 108)]
    pts = [(681, 108)]
    for peak in (705, 755, 805, 855):
        pts += [(peak + dx, y) for dx, y in beat if 681 <= peak + dx <= 857]
    m = _mask(pts)
    thick = m | np.roll(m, 1, axis=1)
    near = ndimage.binary_dilation(thick) & ~thick
    far = ndimage.binary_dilation(thick, iterations=2) & ~thick & ~near
    for mm, col, k in ((far, (16, 96, 120), .35), (near, (20, 120, 146), .6), (thick, CY, 1.0)):
        for y, x in zip(*np.nonzero(mm)):
            if 71 <= y <= 135 and 681 <= x <= 858:
                fade = 1.0 if x < 832 else max(0.0, (858 - x) / 26.0)
                a[y, x] = a[y, x] * (1 - k * fade) + np.array(col, float) * k * fade
    frame(a, 680, 70, 859, 136, (52, 106, 146))
    # progress strip
    fill(a, 679, 138, 862, 147, bg)
    for x0, x1 in ((681, 683), (685, 687), (689, 690), (766, 768), (771, 775), (778, 781), (845, 847), (849, 855), (857, 860)):
        fill(a, x0, 140, x1, 140, CY_M)
    for x0, x1 in ((681, 707), (709, 736), (739, 768), (771, 801), (804, 820)):
        fill(a, x0, 144, x1, 145, (52, 118, 158))
    fill(a, 821, 144, 823, 145, RED)
    fill(a, 824, 144, 852, 145, (62, 70, 92))
    fill(a, 855, 144, 860, 145, (52, 118, 158))
    # vital readouts
    fill(a, 680, 148, 769, 210, bg)
    for i, (row, col) in enumerate((('ПАЦИЕНТ 07', CY_T), ('ПУЛЬС 128', RED), ('ДАВЛЕНИЕ 90/60', CY_T),
                                    ('КИСЛОРОД 91%', CY_T), ('РАЗРЫВ АОРТЫ!', RED), ('БУФЕР ШОКА 40%', ORANGE),
                                    ('ПСИХОЗ 12%', CY_T))):
        write(a, SMALL, 683, 151 + i * 8, row, col)
    # body zones, right column
    fill(a, 864, 72, 911, 139, bg)
    fill(a, 866, 74, 886, 75, RED)
    fill(a, 888, 74, 897, 75, (92, 112, 160))
    fill(a, 899, 74, 909, 75, (52, 118, 158))
    for i, (row, col) in enumerate((('ЯДРО ОК', CY_T), ('ТОРС !!', RED), ('РУКИ ОК', CY_T), ('СПИНА 60', ORANGE),
                                    ('ПСИХ 12', CY_T))):
        write(a, SMALL, 866, 80 + i * 9, row, col)
    for y, w, col in ((127, 40, ORANGE), (131, 28, RED), (135, 18, CY_M)):
        fill(a, 866, y, 909, y + 1, (36, 48, 80))
        fill(a, 866, y, 866 + w, y + 1, col)
    # tools
    for i, art in enumerate(ICONS):
        x, y = 866 + (i % 2) * 22, 144 + (i // 2) * 22
        fill(a, x, y, x + 19, y + 19, bg)
        frame(a, x, y, x + 19, y + 19, (46, 110, 150))
        stamp(a, x + 5, y + 6, art, CY)
    # alarm
    stripes(a, 773, 153, 854, 160, 6, RED, (116, 26, 92))
    stripes(a, 773, 199, 854, 206, 6, RED, (116, 26, 92))
    fill(a, 771, 162, 856, 197, (46, 22, 52))
    head(a, 814 - head_width('STATUS:', 1) // 2, 165, 'STATUS:', RED, tall=True)
    head(a, 814 - head_width('CRITICAL', 1) // 2, 182, 'CRITICAL', RED, tall=True)
    # footer
    fill(a, 679, 216, 910, 227, (22, 16, 30))
    stripes(a, 679, 217, 736, 226, 10, ORANGE, (36, 20, 30))
    stripes(a, 852, 217, 910, 226, 10, ORANGE, (36, 20, 30))
    fill(a, 739, 216, 849, 227, bg)
    fill(a, 737, 216, 738, 227, (52, 106, 146))
    fill(a, 850, 216, 851, 227, (52, 106, 146))
    stamp(a, 745, 218, TRIANGLE, RED)
    stamp(a, 833, 218, TRIANGLE, RED)
    word = 'МЕДИЦИНСКИЙ'
    write(a, BIG, 794 - text_width(BIG, word) // 2, 219, word, RED)


# ============================================================================ 4. PSYCH
BARS = [(135, 483, 494), (139, 475, 491), (143, 466, 503), (147, 476, 494), (151, 481, 489), (155, 480, 498),
        (159, 465, 501), (164, 478, 493), (168, 482, 489), (172, 483, 491), (176, 468, 494), (180, 481, 503),
        (184, 483, 492), (188, 476, 494), (192, 480, 494), (196, 479, 494), (201, 471, 498), (205, 477, 493),
        (209, 482, 492), (213, 480, 491), (217, 480, 496), (221, 485, 488)]


def psych(a):
    bg = np.array((5, 17, 44), float)
    fill(a, 115, 447, 240, 521, bg)
    head(a, 118, 450, 'PSYCH', CY)
    for y in (468, 502):
        for x in range(130, 226, 4):
            fill(a, x, y, x + 2, y, (30, 60, 104))
    fill(a, 129, 486, 227, 486, (42, 190, 208))
    for x, top, bottom in BARS:
        fill(a, x, top, x, bottom, CY)
        fill(a, x + 1, top + 1, x + 1, bottom - 1, (24, 128, 160))
    red = (214, 62, 86)
    for x, sx in ((118, 1), (235, -1)):
        for y, sy in ((464, 1), (501, -1)):
            xa, xb = sorted((x, x + sx * 6))
            ya, yb = sorted((y, y + sy * 12))
            fill(a, xa, min(y, y + sy), xb, max(y, y + sy), red)
            fill(a, min(x, x + sx), ya, max(x, x + sx), yb, red)
    fill(a, 121, 485, 123, 485, red)
    fill(a, 230, 485, 232, 485, red)
    # alarm triangles
    stamp(a, 209, 450, '.....##..... ....####.... ....#..#.... ...##..##... ...##..##... ..########.. ..###..###.. .##########. ############',
          (238, 56, 62))
    stamp(a, 225, 450, TRIANGLE, (238, 70, 92))
    stamp(a, 225, 510, TRIANGLE, (222, 66, 88))
    # charge indicator and its two slots
    frame(a, 118, 511, 138, 519, (46, 190, 210))
    for x in (120, 124, 128):
        fill(a, x, 513, x + 2, 517, CY)
    fill(a, 139, 513, 140, 517, (46, 190, 210))
    fill(a, 141, 515, 143, 515, (46, 190, 210))
    for x0, x1 in ((144, 180), (184, 220)):
        frame(a, x0, 511, x1, 518, red)
    fill(a, 181, 515, 183, 515, (46, 190, 210))


# ============================================================================ 5. instruments
def displays(a):
    """the three little readouts on the syringes and the injector gun"""
    for x0, y0, x1, y1, cx, cy, mark in ((653, 464, 668, 498, 657, 469, (72, 232, 140)),
                                         (711, 464, 726, 498, 715, 469, (206, 66, 236)),
                                         (877, 430, 892, 462, 881, 434, (70, 214, 236))):
        fill(a, x0, y0, x1, y1, (14, 34, 60))
        for i in range(3):
            y = cy + i * 6
            frame(a, cx, y, cx + 7, y + 4, CY)
            fill(a, cx + 2, y + 2, cx + 5, y + 2, (22, 96, 128))
        stamp(a, cx, y1 - 5, '.##..##. ###..### ###..###', mark)


def bubbles(a):
    """liquids: straight vertical highlights instead of wavy blotches, then a few deliberate bubbles"""
    for body, spots, glint in (((652, 402, 671, 445), (656, 404, 668, 442), (150, 255, 190)),
                               ((711, 418, 729, 449), (715, 420, 724, 446), (255, 206, 112)),
                               ((758, 394, 799, 466), (771, 396, 786, 460), (242, 84, 104)),
                               ((862, 360, 881, 404), (867, 362, 874, 398), (226, 128, 250))):
        x0, y0, x1, y1 = body
        area = a[y0:y1, x0:x1]
        liquid = area.max(axis=2) - area.min(axis=2) > 90
        for x in range(area.shape[1]):
            if liquid[:, x].sum() > area.shape[0] * .6:
                colours, count = np.unique(area[liquid[:, x], x], axis=0, return_counts=True)
                area[liquid[:, x], x] = colours[count.argmax()]
        sx0, sy0, sx1, sy1 = spots
        rnd = np.random.RandomState(sx0)
        for i, y in enumerate(range(sy0 + 3, sy1 - 3, 9)):
            x = rnd.randint(sx0, sx1 - 2)
            if i % 2:
                fill(a, x, y, x, y, glint)
            else:
                frame(a, x, y, x + 2, y + 2, glint)
    # the checkered rubber of the injector grip
    yy, xx = np.mgrid[462:490, 826:862]
    grip = a[462:490, 826:862]
    rubber = (grip.max(axis=2) < 84) & (grip.min(axis=2) > 30)
    inner = ndimage.binary_erosion(rubber, iterations=2)
    grip[inner & ((xx + yy * 2) % 4 == 0)] = (74, 90, 124)


# ============================================================================ 6. HUD
SHIELD = '############# #...........# #.#########.# #.#########.# #.#########.# #.#########.# #..#######..# .#..#####..#. ..#..###..#.. ...#..#..#... ....#...#.... .....###.....'
CROSS = '....#####.... ....#####.... ....#####.... ....#####.... ############# ############# ############# ############# ....#####.... ....#####.... ....#####.... ....#####....'


def hud(a):
    fill(a, 910, 321, 991, 394, BACKDROP)
    fill(a, 912, 323, 988, 392, (10, 24, 50))
    for x, sx in ((911, 1), (989, -1)):
        for y, sy in ((322, 1), (393, -1)):
            line(a, [(x + sx * 5, y), (x + sx * 2, y), (x, y + sy * 2), (x, y + sy * 5)], CY)
    fill(a, 911, 328, 911, 387, CY_M)
    fill(a, 989, 328, 989, 387, CY_M)
    stamp(a, 916, 331, SHIELD, CY)
    stamp(a, 916, 351, CROSS, ORANGE)
    write(a, SMALL, 933, 333, 'БИОЩИТ', CY_T)
    fill(a, 933, 341, 985, 343, (38, 48, 80))
    fill(a, 933, 341, 981, 343, CY)
    write(a, SMALL, 933, 353, 'БУФЕР ШОКА', ORANGE)
    fill(a, 933, 364, 985, 366, (38, 48, 80))
    fill(a, 933, 364, 952, 366, ORANGE)
    write(a, SMALL, 933, 372, 'ЭКГ', RED)
    trace = [(914, 383), (918, 383), (919, 380), (921, 383), (922, 383), (923, 372), (925, 389), (927, 380), (929, 383),
             (962, 383), (964, 380), (966, 383), (967, 372), (969, 388), (971, 383), (973, 379), (975, 383), (985, 383)]
    glow_line(a, trace, RED, RED_D)


def legend(a):
    panel = np.array((24, 26, 38), float)
    fill(a, 887, 490, 995, 555, BACKDROP)
    fill(a, 894, 499, 986, 550, panel)
    frame(a, 894, 499, 986, 550, CY)
    for x, sx in ((889, 1), (991, -1)):
        for y, sy in ((493, 1), (553, -1)):
            fill(a, min(x, x + sx * 6), min(y, y + sy), max(x, x + sx * 6), max(y, y + sy), CY_M)
            fill(a, min(x, x + sx), min(y, y + sy * 6), max(x, x + sx), max(y, y + sy * 6), CY_M)
    write(a, BIG, 900, 505, 'Биощит', CY_T)
    write(a, BIG, 900, 520, 'Буфер Шока', ORANGE)
    write(a, BIG, 900, 536, 'ЭКГ', RED)
    stamp(a, 971, 503, '########### ########### ########### ########### ########### .#########. .#########. ..#######.. ...#####... ....###....', CY)
    stamp(a, 971, 519, '...#####... ...#####... ...#####... ########### ########### ########### ...#####... ...#####... ...#####...', ORANGE)
    glow_line(a, [(969, 540), (972, 540), (974, 535), (976, 545), (978, 538), (980, 540), (983, 540)], RED, RED_D)


# ============================================================================ 7. hardware
def backdrop(a):
    """the table behind the devices is one colour"""
    a[np.abs(a - np.array(BACKDROP, float)).max(axis=2) < 8] = BACKDROP


SCREW = '..#####.. .#ooooo#. #ooooo--# #oooo--o# #ooo--oo# #oo--ooo# #o--oooo# .#ooooo#. ..#####..'


def screws_and_grip(a):
    """real details the smoothing had washed out"""
    for x, y, body in ((81, 398, (52, 66, 104)), (544, 398, (52, 66, 104)), (660, 46, (62, 68, 82)),
                       (928, 46, (62, 68, 82)), (661, 246, (62, 68, 82)), (927, 247, (62, 68, 82))):
        for dy, row in enumerate(SCREW.split()):
            for dx, ch in enumerate(row):
                if ch != '.':
                    a[y - 4 + dy, x - 4 + dx] = {'#': (9, 10, 20), 'o': body, '-': (14, 18, 34)}[ch]
        a[y - 3, x - 2:x + 2] = (110, 128, 166)
    # ribbed rubber on the autoinjector handle
    yy, xx = np.mgrid[504:520, 432:522]
    slant = (xx >= 432 + np.maximum(0, 512 - yy)) & (((xx + yy) % 4) == 0)
    a[504:520, 432:522][slant] = (44, 56, 92)


def panel_smudge(a):
    a[163:197, 49:57] = np.median(a[168:196, 57:60].reshape(-1, 3), axis=0)


def loose_cable(a):
    """the orange cable stopped in mid-air: carry it up and turn it in behind the cyan trunk"""
    before = a.copy()
    row = before[232, 608:632]
    orange = np.nonzero((row[:, 0] > 140) & (row[:, 2] < row[:, 0] * .65))[0]
    cx = 608 + int(round(orange.mean()))
    ink = row[orange]
    body = tuple(int(v) for v in np.median(ink, axis=0))
    shine = tuple(int(v) for v in ink[ink.sum(axis=1).argmax()])
    a[184:250, 614:628] = BACKDROP
    path = [(cx - 2, 249), (cx, 240), (cx + 1, 222), (cx + 2, 204), (cx + 1, 198), (cx - 2, 195), (609, 194)]
    im = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.line(path[:-1], fill=(10, 11, 18), width=len(orange) + 3, joint='curve')
    d.line(path, fill=body, width=len(orange), joint='curve')
    d.line(path, fill=shine, width=1)
    a[:] = np.array(im, float)
    a[180:252, 604:614] = before[180:252, 604:614]


def clean():
    a = base_art()
    backdrop(a)
    panel_smudge(a)
    loose_cable(a)
    screen_background(a)
    rulers(a)
    panels(a)
    leaders(a)
    chip(a)
    screen_text(a)
    calibration(a)
    headings(a)
    triage(a)
    psych(a)
    screws_and_grip(a)
    displays(a)
    bubbles(a)
    hud(a)
    legend(a)
    art = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return quantize([art], shared_palette([art]))[0].convert('RGB')


def main():
    art = clean()
    art.save(os.path.join(HERE, 'trauma_clean_1x.png'), optimize=True)
    art.resize((W * CELL, H * CELL), Image.NEAREST).save(os.path.join(HERE, 'trauma_clean_2x.png'), optimize=True)
    print(art.size)


if __name__ == '__main__':
    main()
