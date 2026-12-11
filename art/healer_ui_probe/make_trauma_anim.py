"""Animation of the cleaned grid copy: only existing pixels move or light up, nothing is redrawn.

All coordinates are written in reference.jpg pixels and divided by CELL.
Output: trauma_anim.gif (48 frames, 60 ms, 2x).
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from make_trauma_clean import LEADERS as ART_LEADERS, clean, quantize, shared_palette
from make_trauma_grid import CELL, HERE

N = 48
BEAT = 16                       # frames per heartbeat, shared by the heart and the triage ECG
BASE = np.array(clean(), float)
H, W = BASE.shape[:2]
YY, XX = np.mgrid[0:H, 0:W].astype(float)

R, G, B = BASE[..., 0], BASE[..., 1], BASE[..., 2]
COL = {
    'cyan': (G > 105) & (B > 115) & (R < G * .8),
    'orange': (R > 140) & (G > 45) & (G < R * .85) & (B < R * .65),
    'red': (R > 120) & (G < R * .6) & (B < R * .8),
    'magenta': (R > 120) & (B > 80) & (G < R * .65),
    'green': (G > 100) & (G > R * 1.25) & (G > B * 1.05),
    'purple': (B > 140) & (G < 120) & (R > 55),
    'warm': (R > 110) & (R > B * 1.1),
    'lit': BASE.max(axis=2) > 110,
}
HOT = {'cyan': (225, 255, 255), 'orange': (255, 238, 180), 'red': (255, 190, 170), 'magenta': (255, 200, 255),
       'green': (220, 255, 210), 'purple': (245, 200, 255), 'warm': (255, 225, 170), 'lit': (255, 255, 255)}


def g(v):
    return int(round(v / float(CELL)))


def rect(x0, y0, x1, y1):
    m = np.zeros((H, W), bool)
    m[g(y0):g(y1) + 1, g(x0):g(x1) + 1] = True
    return m


def light(img, weight, hot):
    """pull pixels towards a hot colour; weight is a 0..1 map"""
    w = np.clip(weight, 0, 1)[..., None]
    img += (np.array(hot, float) - img) * w


def dim(img, mask, k):
    """k < 1 darkens, k > 1 brightens; either way the detail inside stays"""
    img[mask] *= k


def halo(img, x, y, col, radius, strength):
    d = np.hypot(XX - x, YY - y)
    w = np.clip(1 - d / radius, 0, 1) ** 2 * strength
    img += w[..., None] * np.array(col, float)


def point_at(pts, frac):
    seg = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    d = (frac % 1.0) * sum(seg)
    for i, length in enumerate(seg):
        if d <= length or i == len(seg) - 1:
            t = d / length if length else 0
            return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t)
        d -= length


def flow(img, f, path, colour, cycles=2, phase=0.0, radius=5.0, glow=.22):
    """a packet of light running along a cable or a line"""
    pts = [(x / CELL, y / CELL) for x, y in path]
    length = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
    head = f / float(N) * cycles + phase
    weight = np.zeros((H, W))
    for k in range(7):
        frac = head % 1.0 - k * 3.0 / length
        if frac < 0:
            continue
        x, y = point_at(pts, frac)
        d = np.hypot(XX - x, YY - y)
        weight = np.maximum(weight, np.clip(1.4 - d / radius, 0, 1) * (1 - k / 7.5))
    light(img, weight * COL[colour], HOT[colour])
    x, y = point_at(pts, head % 1.0)
    halo(img, x, y, HOT[colour], 7, glow)


def pulse(img, mask, colour, amount):
    light(img, mask * amount, HOT[colour])


def wave(t, cycles=1, phase=0.0):
    return .5 + .5 * math.sin(2 * math.pi * (t * cycles + phase))


# ----------------------------------------------------------------------------- cables and leader lines
CABLES = [
    ([(67, 172), (40, 210), (35, 380), (50, 425), (75, 442)], 'cyan', 0.0),
    ([(60, 248), (37, 280), (40, 330), (47, 390), (75, 422)], 'orange', .45),
    ([(85, 576), (45, 600), (30, 650), (30, 915), (50, 970), (95, 1000), (152, 1005)], 'orange', .2),
    ([(80, 685), (52, 710), (55, 890), (75, 935), (115, 946), (152, 946)], 'cyan', .7),
    ([(1234, 0), (1234, 205), (1220, 230), (1192, 242)], 'orange', .6),
    ([(1220, 0), (1220, 250), (1222, 525), (1205, 567), (1182, 574)], 'cyan', .1),
    ([(1214, 260), (1212, 355), (1180, 392)], 'cyan', .8),
    ([(1220, 389), (1236, 397), (1238, 444), (1234, 486), (1205, 527), (1180, 531)], 'orange', .35),
    ([(1177, 692), (1210, 710), (1222, 750), (1222, 860), (1180, 935), (1115, 952)], 'cyan', .55),
    ([(795, 0), (795, 62)], 'cyan', .3),
    ([(806, 0), (806, 62)], 'cyan', .65),
    ([(820, 0), (820, 62)], 'orange', .05),
]
VESSELS = [
    [(660, 487), (660, 610)],
    [(672, 500), (675, 530), (665, 545), (682, 575), (697, 615)],
    [(297, 482), (295, 530), (320, 565), (350, 600), (390, 625), (420, 645)],
]


def anim_lines(img, f):
    for path, col, ph in CABLES:
        flow(img, f, path, col, cycles=1, phase=ph, radius=6, glow=.2)
    for i, pts in enumerate(ART_LEADERS[:9]):
        path = [(x * CELL, y * CELL) for x, y in pts]
        flow(img, f, path, 'orange', cycles=2, phase=i * .29, radius=4, glow=.18)
    for i, path in enumerate(VESSELS):
        flow(img, f, path, 'red', cycles=3, phase=i * .33, radius=4, glow=.1)


# ----------------------------------------------------------------------------- main screen
HEART = [(624, 428), (630, 415), (650, 410), (662, 388), (680, 386), (684, 405), (697, 410), (695, 430), (702, 450), (702, 480),
         (695, 489), (670, 488), (645, 475), (627, 455)]
_hm = Image.new('L', (W, H), 0)
ImageDraw.Draw(_hm).polygon([(x / CELL, y / CELL) for x, y in HEART], fill=255)
HEART_MASK = (np.array(_hm) > 0) & (R > 60) & (R > G * 1.5)


def anim_heart(img, f):
    k = f % BEAT
    scale = {0: 1.10, 1: 1.07, 2: 1.02, 4: 1.05, 5: 1.02}.get(k, 1.0)
    glow = {0: .34, 1: .26, 2: .12, 4: .2, 5: .1}.get(k, 0.0)
    ys, xs = np.nonzero(HEART_MASK)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    if scale > 1:
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        size = (int(round((x1 - x0) * scale)), int(round((y1 - y0) * scale)))
        patch = Image.fromarray(img[y0:y1, x0:x1].astype(np.uint8)).resize(size, Image.NEAREST)
        mask = Image.fromarray((HEART_MASK[y0:y1, x0:x1] * 255).astype(np.uint8)).resize(size, Image.NEAREST)
        canvas = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
        canvas.paste(patch, (int(round(cx - size[0] / 2.0)), int(round(cy - size[1] / 2.0))), mask)
        img[:] = np.array(canvas, float)
    if glow:
        dim(img, HEART_MASK, 1 + glow * .8)
        halo(img, (x0 + x1) / 2.0, (y0 + y1) / 2.0 + 4, (255, 60, 40), 46, glow * .55)


def anim_brain(img, f):
    t = f / float(N)
    area = rect(270, 218, 482, 392) & COL['cyan']
    # thoughts firing: small flashes travelling over the folds
    spots = [(300, 280), (345, 240), (440, 270), (320, 340), (455, 330), (405, 235), (370, 345), (285, 310)]
    for i, (x, y) in enumerate(spots):
        k = (t * 3 + i * .125) % 1.0
        if k < .35:
            a = 1 - k / .35
            d = np.hypot(XX - x / CELL, YY - y / CELL)
            light(img, np.clip(1 - np.abs(d - k * 40) / 4.0, 0, 1) * area * a, HOT['cyan'])
    core = rect(377, 267, 401, 291)
    on = (f // 4) % 2 == 0
    light(img, core * (.45 if on else .05), (120, 230, 255))
    if on:
        halo(img, 389 / CELL, 279 / CELL, (90, 180, 255), 16, .22)
    pins = rect(338, 230, 450, 325) & COL['magenta']
    band = np.clip(1 - np.abs(((np.hypot(XX - 389 / CELL, YY - 279 / CELL) - t * 3 * 40) % 40) - 20) / 6.0, 0, 1)
    light(img, pins * band * .8, HOT['magenta'])


def anim_spine(img, f):
    t = f / float(N)
    discs = rect(862, 366, 1000, 662) & COL['warm'] & (R > G * 1.3)
    head = g(360) + ((t * 2) % 1.0) * (g(660) - g(360) + 30)
    w = np.clip(1 - np.abs(YY - head) / 16.0, 0, 1)
    light(img, discs * w * .85, HOT['red'])
    bones = rect(862, 366, 1000, 662) & COL['cyan']
    light(img, bones * w * .45, HOT['cyan'])


def anim_screen(img, f):
    t = f / float(N)
    # CRT refresh band
    screen = rect(204, 170, 1050, 762)
    y = g(170) + ((t * 1.0) % 1.0) * (g(762) - g(170))
    w = np.clip(1 - (y - YY) / 22.0, 0, 1) * (YY <= y)
    img += (screen * w)[..., None] * np.array((6, 20, 30), float)
    # calibration trace is re-read left to right
    graph = rect(826, 214, 1032, 290) & COL['cyan'] & (G > 140)
    x = g(826) + ((t * 2) % 1.0) * (g(1032) - g(826))
    light(img, graph * np.clip(1 - np.abs(XX - x) / 9.0, 0, 1), HOT['cyan'])


# ----------------------------------------------------------------------------- triage
def scroll_trace():
    """split the ECG into a clean grid background and a one-beat strip of the trace"""
    x0, x1, y0, y1 = g(1364), g(1715), g(144), g(268)
    area = BASE[y0:y1, x0:x1].copy()
    mask = Image.fromarray(((area[..., 1] > 82) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
    mask = np.array(mask) > 0
    # rebuild the empty grid from its measured lines, so no ghost of the old spikes is left behind
    green = area[..., 1]
    vcols = np.arange(9, area.shape[1], 14)
    hrows = np.array([4, 19, 35, 52])
    base = np.median(area[green < 28], axis=0)
    vline = np.median(area[:, vcols][green[:, vcols] < 56], axis=0)
    hline = np.median(area[hrows][green[hrows] < 58], axis=0)
    bg = np.empty_like(area)
    bg[:] = base
    bg[hrows] = hline
    bg[:, vcols] = vline
    mask = green > bg[..., 1] + 9
    ink = np.clip(area - bg, 0, None) * mask[..., None]
    start = g(1370) - x0
    period = g(1470) - g(1370)
    return (x0, x1, y0, y1), bg, ink[:, start:start + period], period


ECG_BOX, ECG_BG, ECG_BEAT, ECG_P = scroll_trace()


def anim_triage(img, f):
    t = f / float(N)
    x0, x1, y0, y1 = ECG_BOX
    shift = int(round((f % BEAT) * ECG_P / float(BEAT)))
    cols = (np.arange(x1 - x0) + shift - (g(1370) - x0)) % ECG_P
    ink = ECG_BEAT[:, cols]
    fade = np.clip((x1 - np.arange(x0, x1)) / float(x1 - g(1665)), 0, 1)
    img[y0:y1, x0:x1] = ECG_BG + ink * fade[None, :, None]
    np.clip(img[y0:y1, x0:x1], 0, 255, out=img[y0:y1, x0:x1])
    # STATUS: CRITICAL blinks, the warning bands march
    alarm = wave(t, 3)
    text = rect(1548, 326, 1710, 390) & COL['red']
    dim(img, text, .74 + .38 * alarm)
    for bx in ((1546, 306, 1710, 322, 'red', 1), (1546, 398, 1710, 414, 'red', -1),
               (1358, 434, 1474, 454, 'orange', 1), (1704, 434, 1822, 454, 'orange', -1)):
        march(img, f, *bx)
    marks = (rect(1488, 433, 1512, 452) | rect(1662, 433, 1688, 452)) & COL['red']
    dim(img, marks, .35 if (f // 6) % 2 else 1.0)
    # one tool icon is selected at a time
    icons = [(x, y) for y in (288, 332, 376) for x in (1732, 1776)]
    x, y = icons[(f // 8) % 6]
    cell = rect(x, y, x + 38, y + 38)
    light(img, cell * COL['cyan'] * .7, HOT['cyan'])
    img += cell[..., None] * np.array((8, 34, 42), float)
    # header diodes and the lower service lamp
    for i, x in enumerate((1352, 1366, 1378)):
        led = rect(x, 77, x + 10, 90) & COL['lit']
        dim(img, led, 1.0 if (f // 4) % 3 == i else .4)
    lamp = rect(1516, 509, 1660, 518) & COL['warm']
    pulse(img, lamp, 'red', wave(t, 3) * .55)
    # stylus tip
    tip = rect(1934, 112, 1952, 134) & COL['cyan']
    pulse(img, tip, 'cyan', wave(t, 2) * .8)
    halo(img, 1944 / CELL, 119 / CELL, (80, 230, 255), 10, wave(t, 2) * .3)


def march(img, f, x0, y0, x1, y1, colour, direction):
    """slide a striped band: same period, slant, phase and two colours as measured on the sheet"""
    ax, bx, ay, by = g(x0), g(x1), g(y0), g(y1)
    band = BASE[ay:by, ax:bx]
    red = band[..., 0]
    cut_ = (np.percentile(red, 15) + np.percentile(red, 85)) / 2
    on = red > cut_
    x = np.arange(bx - ax)
    sig = on - on.mean()
    periods = np.arange(5.0, 20.0, .05)
    power = [np.abs((sig * np.exp(-2j * np.pi * x / p)).sum(axis=1)).sum() for p in periods]
    period = periods[int(np.argmax(power))]
    phase = np.unwrap(np.angle((sig * np.exp(-2j * np.pi * x / period)).sum(axis=1)))
    slope, start = np.polyfit(np.arange(by - ay), phase, 1)
    shift = direction * f * period / 8.0
    rows = np.arange(by - ay)[:, None]
    stripes = np.cos(2 * np.pi * (x[None, :] - shift) / period + start + slope * rows) > 0
    bright = np.median(band[on], axis=0)
    dark = np.median(band[~on], axis=0)
    img[ay:by, ax:bx] = np.where(stripes[..., None], bright, dark)


# ----------------------------------------------------------------------------- autoinjector and PSYCH
def psych_parts():
    x0, x1, y0, y1 = g(258), g(454), g(927), g(1010)
    area = BASE[y0:y1, x0:x1].copy()
    bars = (area[..., 1] > 75) & (area[..., 2] > 80) & (area[..., 0] < area[..., 1] * .8)
    quiet = np.nanmedian(np.where(bars[..., None], np.nan, area), axis=1)           # per scanline
    quiet = np.where(np.isnan(quiet), np.nanmedian(quiet, axis=0), quiet)
    bg = np.where(bars[..., None], quiet[:, None, :], area)
    groups, ids, last = np.zeros(x1 - x0, int), 0, False
    for x in range(x1 - x0):
        tall = (area[:, x, 1] > 105).sum() > 4
        if tall and not last:
            ids += 1
        groups[x] = ids if tall else 0
        last = tall
    return (x0, x1, y0, y1), area, bars, bg, groups


PS_BOX, PS_AREA, PS_BARS, PS_BG, PS_GROUPS = psych_parts()


def anim_psych(img, f):
    t = f / float(N)
    x0, x1, y0, y1 = PS_BOX
    out = PS_BG.copy()
    mid = g(971.5) - y0
    for x in range(x1 - x0):
        k = PS_GROUPS[x]
        s = 1.0
        if k:
            s = .35 + .85 * wave(t, 3 + k % 3, k * .377) * (.55 + .45 * wave(t, 2, k * .19))
        src = np.clip(np.round(mid + (np.arange(y1 - y0) - mid) / s).astype(int), 0, y1 - y0 - 1)
        on = PS_BARS[src, x] & ((PS_AREA[src, x, 1] > 95) | (not k))
        out[on, x] = PS_AREA[src[on], x]
    img[y0:y1, x0:x1] = out
    marks = (rect(416, 894, 474, 920) | rect(447, 1018, 474, 1040)) & COL['red']
    dim(img, marks, .35 if (f // 6) % 2 else 1.0)
    seg = [(288, 360), (368, 440)]
    for i, (a, b) in enumerate(seg):
        bar = rect(a, 1019, b, 1037) & COL['red']
        x = g(a) + ((t * 2 + i * .5) % 1.0) * (g(b) - g(a))
        light(img, bar * np.clip(1 - np.abs(XX - x) / 8.0, 0, 1), HOT['red'])
    charge = rect(236, 1020, 280, 1038) & COL['cyan']
    dim(img, charge, .55 + .45 * wave(t, 2))


def anim_injector(img, f):
    t = f / float(N)
    k = f % BEAT
    press = wave(f / float(BEAT), 1, .25)
    button = rect(594, 906, 704, 1018) & COL['warm']
    dim(img, button, 1 + press * .16)
    halo(img, 649 / CELL, 962 / CELL, (255, 70, 20), 50, press * .13)
    if k < 3:
        halo(img, 649 / CELL, 962 / CELL, (255, 120, 40), 60, (3 - k) * .025)
    lamp = rect(1018, 952, 1036, 1000) & COL['warm']
    pulse(img, lamp, 'warm', wave(t, 4) * .6)
    diode = rect(986, 864, 1010, 888) & COL['cyan']
    pulse(img, diode, 'cyan', wave(t, 2) * .7)
    halo(img, 998 / CELL, 875 / CELL, (80, 230, 255), 11, wave(t, 2) * .3)


# ----------------------------------------------------------------------------- hardware diodes
def anim_diodes(img, f):
    t = f / float(N)
    for i, x in enumerate((215, 237, 256, 275, 295)):
        led = rect(x, 111, x + 17, 129) & COL['lit']
        dim(img, led, 1.0 if (f * 10 // N) % 5 == i else .45)
    for (box, col, ph) in (((86, 214, 102, 226), 'green', 0), ((86, 235, 102, 247), 'orange', .5),
                           ((88, 673, 102, 696), 'cyan', .25), ((88, 710, 102, 734), 'orange', .75),
                           ((1149, 676, 1164, 706), 'orange', .1), ((1150, 716, 1163, 742), 'orange', .6)):
        led = rect(*box) & COL['lit']
        dim(img, led, .45 + .55 * (1.0 if wave(t, 4, ph) > .5 else 0.0))
    red = rect(1150, 214, 1166, 260) & COL['warm']
    dim(img, red, .55 + .45 * wave(t, 3))
    halo(img, 1158 / CELL, 237 / CELL, (255, 80, 30), 16, wave(t, 3) * .25)
    # charge column on the right edge fills from the bottom
    bar = rect(1134, 370, 1146, 572) & COL['cyan']
    level = g(572) - ((t * 2) % 1.0) * (g(572) - g(370))
    dim(img, bar, .45)
    img[bar & (YY >= level)] /= .45
    light(img, bar * np.clip(1 - np.abs(YY - level) / 5.0, 0, 1), HOT['cyan'])


# ----------------------------------------------------------------------------- vials
LIQUIDS = [((1306, 770, 1342, 902), 'green', 5, 3), ((1419, 815, 1456, 904), 'warm', 4, 2),
           ((1530, 772, 1584, 930), 'red', 9, 7), ((1727, 688, 1757, 818), 'purple', 6, 11)]


def anim_vials(img, f):
    t = f / float(N)
    for (x0, y0, x1, y1), col, count, seed in LIQUIDS:
        liquid = rect(x0, y0, x1, y1) & COL[col]
        rnd = np.random.RandomState(seed)
        for i in range(count):
            bx = rnd.uniform(g(x0) + 3, g(x1) - 3)
            offset = rnd.rand()
            speed = 1 + (i % 2)
            k = (t * speed + offset) % 1.0
            by = g(y1) - 2 - k * (g(y1) - g(y0) - 6)
            x = int(round(bx + math.sin(2 * math.pi * (k * 3 + offset)) * 1.2))
            y = int(round(by))
            size = 2 if i % 3 == 0 else 1
            bubble = np.zeros((H, W), bool)
            bubble[y:y + size, x:x + size] = True
            light(img, bubble * liquid * .8, HOT[col])
        # surface shimmer sliding up the glass
        sweep = g(y1) + 12 - ((t + seed * .13) % 1.0) * (g(y1) - g(y0) + 24)
        light(img, liquid * np.clip(1 - np.abs(YY - sweep - (XX - g(x0)) * .6) / 6.0, 0, 1) * .32, HOT[col])
        halo(img, (g(x0) + g(x1)) / 2.0, (g(y0) + g(y1)) / 2.0, BASE[liquid].mean(axis=0), (g(y1) - g(y0)) * .55,
             .05 + .06 * wave(t, 1, seed * .21))
    for i, x in enumerate((1320, 1436, 1772)):
        digits = rect(x - 16, 925 if i < 2 else 868, x + 16, 985 if i < 2 else 920) & COL['cyan']
        dim(img, digits, .7 + .3 * wave(t, 2, i * .33))


def anim_hud(img, f):
    t = f / float(N)
    trace = rect(1826, 736, 1972, 778) & COL['red']
    x = g(1826) + ((t * 3) % 1.0) * (g(1972) - g(1826))
    behind = (x - XX) % (g(1972) - g(1826))
    dim(img, trace, .7)
    light(img, trace * np.clip(1 - behind / 34.0, 0, 1), (255, 120, 110))
    halo(img, x, g(757), (255, 70, 60), 8, .2)
    for box, col, ph in (((1866, 683, 1964, 690), 'cyan', 0.0), ((1866, 727, 1906, 733), 'orange', .5)):
        bar = rect(*box) & COL[col]
        px = g(box[0]) + ((t * 2 + ph) % 1.0) * (g(box[2]) - g(box[0]) + 12) - 6
        light(img, bar * np.clip(1 - np.abs(XX - px) / 6.0, 0, 1), HOT[col])
    shield = (rect(1828, 656, 1860, 690) | rect(1940, 1004, 1964, 1026)) & COL['cyan']
    pulse(img, shield, 'cyan', wave(t, 2) * .45)
    cross = (rect(1828, 699, 1860, 730) | rect(1940, 1036, 1964, 1056)) & COL['orange']
    pulse(img, cross, 'orange', wave(t, 2, .33) * .45)
    beat = rect(1936, 1068, 1968, 1092) & COL['red']
    pulse(img, beat, 'red', .6 if f % BEAT < 3 else 0.0)


def frame(f):
    img = BASE.copy()
    anim_screen(img, f)
    anim_brain(img, f)
    anim_spine(img, f)
    anim_heart(img, f)
    anim_lines(img, f)
    anim_triage(img, f)
    anim_psych(img, f)
    anim_injector(img, f)
    anim_diodes(img, f)
    anim_vials(img, f)
    anim_hud(img, f)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def main():
    frames = [frame(f) for f in range(N)]
    # one shared palette, weighted so that small accents (green vial, diodes) keep their own colours
    out = [fr.resize((W * CELL, H * CELL), Image.NEAREST) for fr in quantize(frames, shared_palette(frames))]
    out[0].save(os.path.join(HERE, 'trauma_anim.gif'), save_all=True, append_images=out[1:], duration=60, loop=0, disposal=1)
    print('ok', len(out))


if __name__ == '__main__':
    main()
