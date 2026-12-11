"""What happens inside each sheet of the warrior's cutscene: the swordsman, the beast and the dragon move.

The figures are the approved ink rig; a movement is a blend of its joint poses, with cloth and hair carried by the wind.
Characters are redrawn on twos (12 drawings a second), effects every frame. `layer(kind, f)` gives the drawing over the
paper, `finish(kind, f, img)` the whole-frame effects (impact flash, shake).
"""
import numpy as np
from PIL import Image, ImageDraw

import ink
from ink import W, H, B, XX, YY
import lib
from lib import Canvas, Xf, render_figure, sweep, font, text_mask
import figures as F
import emblems as E
import scene as SC
from palettes import PARCH as P

A = np.array
KEY = (255, 0, 255)
ID = Xf(1.0, 0, 0)
DRAGON_AT = (90, 82)
DRAGON_REST = [tuple(p) for p in E.DRAGON_BODY]
LEN = {'warrior': 172, 'sword': 128, 'water': 124, 'north': 130, 'dragon': 140}
# the sheet's own frame at the moment the join into it ends: its clock already runs (below zero) while the join is still
# uncovering it, so cloth, water and the dragon never stand still and the first blow comes at once
START = {'warrior': 18, 'sword': 18, 'water': 10, 'north': 16, 'dragon': 8}


def _mask(self, polys, thr=0.5):
    """the rig's rasteriser, working only inside each shape's own box (the same pixels, many times faster)"""
    out = np.zeros((self.H, self.W), bool)
    pts = [np.asarray(p, float) for p in polys if len(p) >= 3]
    if not pts:
        return out
    every = np.concatenate(pts)
    x0, y0 = max(0, int(every[:, 0].min()) - 2), max(0, int(every[:, 1].min()) - 2)
    x1, y1 = min(self.W, int(every[:, 0].max()) + 3), min(self.H, int(every[:, 1].max()) + 3)
    if x1 <= x0 or y1 <= y0:
        return out
    s = lib.SS
    im = Image.new('L', ((x1 - x0) * s, (y1 - y0) * s), 0)
    d = ImageDraw.Draw(im)
    for p in pts:
        d.polygon([(float(x - x0) * s, float(y - y0) * s) for x, y in p], fill=255)
    a = np.asarray(im, np.float32).reshape(y1 - y0, s, x1 - x0, s).mean(axis=(1, 3)) / 255
    out[y0:y1, x0:x1] = a >= thr
    return out


Canvas.mask = _mask


# ------------------------------------------------------------------ small helpers
def clamp(t):
    return max(0.0, min(1.0, t))


def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def span(f, a, b):
    return clamp((f - a) / max(1.0, b - a))


def _resample(pts, n):
    pts = np.asarray(pts, float)
    if len(pts) == n:
        return pts
    u = np.linspace(0, 1, len(pts))
    v = np.linspace(0, 1, n)
    return np.stack([np.interp(v, u, pts[:, k]) for k in range(pts.shape[1])], 1) if pts.ndim == 2 else np.interp(v, u, pts)


def blend(a, b, t, key=''):
    """a pose between two poses"""
    if t <= 0:
        return a
    if t >= 1:
        return b
    if a is None or b is None:
        return a if t < 0.5 else b
    if isinstance(a, dict):
        out = {}
        for k in list(a) + [k for k in b if k not in a]:
            if k in a and k in b:
                out[k] = blend(a[k], b[k], t, k)
            else:
                v = a.get(k) if t < 0.5 else b.get(k)
                if v is not None:
                    out[k] = v
        return out
    if isinstance(a, (bool, str)):
        return a if t < 0.5 else b
    if key == 'ang':
        d = (b - a + np.pi) % (2 * np.pi) - np.pi
        return a + d * t
    if isinstance(a, (int, float, np.floating)):
        return a + (b - a) * t
    if key == 'cloak_s':
        out = []
        for (pa, wa), (pb, wb) in zip(a, b):
            n = max(len(pa), len(pb))
            out.append((_resample(pa, n) * (1 - t) + _resample(pb, n) * t, _resample(wa, n) * (1 - t) + _resample(wb, n) * t))
        return out
    if key in ('ribbons', 'cloak_folds'):
        return [blend(list(x), list(y), t, 'line') for x, y in zip(a, b)]
    n = max(len(a), len(b))
    return _resample(a, n) * (1 - t) + _resample(b, n) * t


def alive_pose(J, ph, wind=2.4):
    """breath in the chest, the wind in the cloth"""
    J = dict(J)
    lift = A([0.0, np.sin(ph * 0.55) * 0.7])
    for k in ('head', 'neck', 'chest'):
        if k in J:
            J[k] = tuple(A(J[k], float) + lift)
    for k in ('near_arm', 'far_arm'):
        if J.get(k) is not None:
            J[k] = [tuple(A(p, float) + lift * (1 - i * 0.3)) for i, p in enumerate(J[k])]

    def wave(pts, amp, shift=0.0):
        pts = np.asarray(pts, float)
        n = max(1, len(pts) - 1)
        return [tuple(p + A([np.sin(ph - i * 0.9 + shift) * amp * 0.35, np.sin(ph - i * 1.1 + shift) * amp]) * (i / n)) for i, p in enumerate(pts)]

    if 'hair' in J:
        J['hair'] = wave(J['hair'], wind * 1.1)
    if 'ribbons' in J:
        J['ribbons'] = [wave(r, wind * 1.3, k) for k, r in enumerate(J['ribbons'])]
    if 'cloak_s' in J:
        J['cloak_s'] = [(wave(pts, wind * 1.5, k * 1.7), ws) for k, (pts, ws) in enumerate(J['cloak_s'])]
    return J


def canvas(draw):
    cv = Canvas(W, H, KEY)
    draw(cv)
    alpha = np.where(np.all(cv.img == A(KEY, np.uint8), axis=2), 0, 255).astype(np.uint8)
    return np.dstack([cv.img.copy(), alpha])


def stroke(cv, pts, widths, colour, n=14):
    cv.put(cv.mask(sweep([A(p, float) for p in pts], widths, n)), colour)


def man(cv, J, x, y, s, flip=False, sword=True):
    X = Xf(s, x, y, flip=flip)
    render_figure(cv, F.warrior(J, X, sword=sword), P, light=(1, -1), rim2=False)
    return X


def ghost(cv, J, x, y, s, level, colour=None, flip=False):
    m = np.zeros((H, W), bool)
    for p in F.warrior(J, Xf(s, x, y, flip=flip), sword=False):
        if not p.role.startswith('line'):
            m |= cv.mask(p.polys, p.thr)
    cv.put(m & (B < level), P['ink'] if colour is None else colour)
    edge = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    cv.put(edge & (B < min(1.0, level * 1.7)), P['gold'])


def glint(cv, X, J, ph):
    """light running up the blade"""
    sw = J.get('sword')
    if not sw or sw.get('sheath') or sw.get('blade', 44) < 20:
        return
    u = A([np.cos(sw['ang']), np.sin(sw['ang'])])
    at = (ph * 9) % 120
    if at < sw.get('blade', 44):
        q = X.pt(A(sw['K'], float) + u * (at + 6))
        x, y = int(q[0]), int(q[1])
        if 2 <= x < W - 2 and 2 <= y < H - 2:
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                cv.img[y + dy, x + dx] = (255, 244, 214)


def spear(cv, tip, ang, L=46, broken=False):
    render_figure(cv, E.spear_parts(ID, tip, ang, L, broken=broken), P, light=(-1, -1), rim2=False)


def burst(cv, at, age, n=16, seed=3, reach=18):
    if 0 <= age < 9:
        lo = 2 + age * 1.6
        SC.sparks(cv, P, at, max(3, n - age), seed, r=(lo, max(lo + 1, min(reach, 6 + age * 2.6))))


def ground(cv, y, x0, x1, seed=0):
    mid = (x0 + x1) / 2
    stroke(cv, [(x0, y + 1), (mid, y - 1), (x1, y)], [0.5, 3.6, 0.3], P['ink'])
    rng = np.random.default_rng(seed)
    for _ in range(26):
        x = rng.uniform(x0, x1 - 14)
        yy = y + rng.uniform(-3, 5)
        stroke(cv, [(x, yy), (x + rng.uniform(5, 16), yy + rng.uniform(-0.6, 0.6))], [0.5, 0.2], P['ink'], 4)
    stroke(cv, [(x0 + 12, y - 3.5), (mid, y - 4.5), (x1 - 20, y - 3)], [0.2, 0.7, 0.2], P['gold_lo'])


# ------------------------------------------------------------------ the words
LIGHT = A([242, 228, 190], np.uint8)
STYLES = {
    'sword': dict(at=(10, 4), text_at=(152, 12), name='МЕЧА',
                  lines=['Ставка на скорость.', 'Копит Концентрацию', 'и тратит на один разрез.']),
    'water': dict(at=(192, 6), name='ВОДЫ', lines=['Ждёт удара врага,', 'отбивает его', 'и бьёт в ответ.']),
    'north': dict(at=(178, 4), name='СЕВЕРА', lines=['Побеждает обманом:', 'враг бьёт двойника,', 'мечник бьёт сзади.']),
    'dragon': dict(at=(166, 36), name='ДРАКОНА', red=True,
                   lines=['Запретный путь.', 'Врата гасят часть урона', 'и копят Давление.', 'Потом идёт волна.']),
}


def write(cv, x, y, text, size, colour=None, t=1.0):
    """Palatino without smoothing; `t` writes it in from the left"""
    if t <= 0:
        return
    face = font('palab.ttf', size)
    wide = face.getlength(text)
    assert x + wide < W - 1, (text, x + wide)
    m = text_mask(W, H, (x, y), text, face)
    if t < 1:
        m &= XX + (B - 0.5) * 14 < x - 7 + (wide + 14) * t
    edge = m.copy()
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (2, 2)):
        edge |= np.roll(m, (dy, dx), (0, 1))
    cv.put(edge, P['ink'])
    cv.put(m, LIGHT if colour is None else colour)


def style_words(cv, kind, f):
    """the style's full name and what its fighter does"""
    s = STYLES[kind]
    x, y = s['at']
    t0 = START[kind] - 12
    red = s.get('red', False)
    main = P['cin_hi'] if red else P['gold_hi']
    write(cv, x + 1, y, 'Стиль Бога', 13, None, span(f, t0, t0 + 8))
    big = font('palab.ttf', 28)
    t = span(f, t0 + 4, t0 + 14)
    write(cv, x, y + 13, s['name'], 28, main, t)
    wide = int(big.getlength(s['name']))
    if t > 0:
        stroke(cv, [(x - 2, y + 46), (x + wide * 0.6 * t, y + 44), (x + wide * t + 6, y + 45)], [0.4, 1.8, 0.2], P['cin'])
    lx, ly = s.get('text_at', (x + 1, y + 50))
    for i, line in enumerate(s['lines']):
        write(cv, lx, ly + i * 13, line, 12, None, span(f, t0 + 12 + i * 9, t0 + 24 + i * 9))


def story(cv, f):
    """before the four styles are shown: that there are four, and one of them is forbidden"""
    x = 180
    write(cv, x, 14, 'Есть четыре', 17, P['gold_hi'], span(f, 12, 24))
    write(cv, x, 32, 'стиля меча.', 17, P['gold_hi'], span(f, 22, 34))
    write(cv, x, 58, 'Три из них', 13, None, span(f, 58, 68))
    write(cv, x, 72, 'человеческие.', 13, None, span(f, 66, 78))
    write(cv, x, 94, 'Четвёртый', 13, P['cin_hi'], span(f, 104, 114))
    write(cv, x, 108, 'под запретом.', 13, P['cin_hi'], span(f, 112, 124))
    for i, (mx, at) in enumerate(((194, 68), (228, 76), (262, 84), (299, 116))):
        t = span(f, at, at + 10)
        if t > 0:
            mark(cv, i, mx, 147, ease(t), f)


def mark(cv, i, cx, cy, t, f):
    """one sign a style: a blade, a curling wave, the north star, the dragon's seal"""
    ring = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2)
    r = 15 * t
    if i == 3:
        if r > 6:
            E.seal(cv, P, cx, cy, max(7, int(r)), mode='stamp')
        return
    cv.put((ring < r) & (B < 0.9), P['ink'])
    cv.put(np.abs(ring - r) < 1.0, P['gold_hi'])
    if t < 0.7:
        return
    light = A([255, 244, 214], np.uint8)
    if i == 0:
        stroke(cv, [(cx - 5, cy + 5), (cx + 2, cy - 3), (cx + 10, cy - 9)], [1.6, 1.4, 0.2], light)
        stroke(cv, [(cx - 10, cy + 10), (cx - 6, cy + 6)], [1.4, 1.4], P['gold'])
        stroke(cv, [(cx - 8, cy + 2), (cx - 2, cy + 8)], [1.0, 1.0], P['gold_hi'])
    elif i == 1:
        roll = np.sin(f / 7.0) * 0.25
        a = np.linspace(2.7 + roll, 7.9 + roll, 22)
        rad = np.linspace(10.5, 2.0, 22)
        stroke(cv, [(cx + np.cos(t_) * q, cy + 1 + np.sin(t_) * q) for t_, q in zip(a, rad)], list(np.linspace(2.4, 0.4, 22)), P['gold_hi'])
        stroke(cv, [(cx - 10, cy + 8), (cx, cy + 10), (cx + 10, cy + 7)], [0.3, 1.4, 0.3], light)
    else:
        for k in range(4):
            u = A([np.cos(k * np.pi / 2), np.sin(k * np.pi / 2)])
            c = A([cx, cy], float)
            stroke(cv, [c, c + u * 12], [2.6, 0.2], light)
            v = A([np.cos(k * np.pi / 2 + np.pi / 4), np.sin(k * np.pi / 2 + np.pi / 4)])
            stroke(cv, [c, c + v * 7], [1.4, 0.2], P['gold'])


# ------------------------------------------------------------------ the first sheet: he draws
def enso(cv, grow):
    rng = np.random.default_rng(4)
    ang = np.linspace(np.radians(-52), np.radians(272), 30)
    for k in range(15):
        off = (k - 7) * 0.85 + rng.uniform(-0.3, 0.3)
        end = 30 - int(abs(k - 7) * rng.uniform(0.2, 1.4)) - int(rng.integers(0, 5))
        end = int(end * clamp(grow))
        if end < 2:
            continue
        pts = [(98 + np.cos(a) * (66 + off * (1 - i / 40)), 86 + np.sin(a) * (66 + off * (1 - i / 40))) for i, a in enumerate(ang[:end])]
        widths = [max(0.25, 1.15 - 0.9 * (i / 29.0)) for i in range(end)]
        stroke(cv, pts, widths, P['gold_dk'] if k not in (3, 4) else P['gold_lo'], 4)


def warrior_sheet(cv, f, g):
    enso(cv, 0.45 + 0.55 * ease(span(f, 4, 26)))
    ground(cv, 160, 36, 190, 2)
    a, b, c = F.pose_stance(), F.pose_slash(), F.pose_calm()
    if g < 12:
        J, x = a, 96
    elif g < 18:
        J, x = blend(a, b, ease(span(g, 12, 17))), 96 + span(g, 12, 17) * 4
    elif g < 24:
        J, x = b, 100
    elif g < 100:
        J, x = blend(b, c, ease(span(g, 24, 38))), 100
    elif g < 146:
        J, x = blend(c, F.pose_guard(), ease(span(g, 100, 114))), 100
    else:
        J, x = blend(F.pose_guard(), a, ease(span(g, 146, 158))), 100
    J = alive_pose(J, g / 3.2)
    if 14 <= f < 24:                                    # the path the point has just cut through the air
        t = span(f, 14, 18)
        arc = [(70 + 100 * u, 128 - 92 * np.sin(u * 1.9) ) for u in np.linspace(0, t, 14)]
        fade = 1 - span(f, 18, 24)
        stroke(cv, arc, [max(0.2, 4.5 * fade * (i / 13)) for i in range(14)], P['gold_hi'])
    X = man(cv, J, x, 38, 1.22)
    glint(cv, X, J, g - 36)
    story(cv, f)


# ------------------------------------------------------------------ the Sword: spears, a dash, the seam, the click
SPEARS = [((330, 98), 118, 0), ((356, 118), 150, 2), ((344, 138), 132, 4)]       # start, where it stops, delay
SEAM = (A([66.0, 176.0]), A([232.0, 44.0]))


def sword_sheet(cv, f, g):
    ground(cv, 160, 8, 312, 5)
    stance, lunge, home = F.pose_stance(), F.pose_lunge(), F.pose_sheathe()
    # the spears come, freeze when he moves, and fall apart on the click
    for i, ((x0, y), stop, delay) in enumerate(SPEARS):
        x = x0 + (stop - x0) * span(f, delay, 24)
        if f < 54:
            spear(cv, (x, y), np.pi, 44)
        else:
            t = f - 54
            for side, (ox, up, spin) in enumerate(((-6, -1.6, -0.09), (26, -0.9, 0.12))):
                px = stop + ox + (-1.1 if side == 0 else 1.3) * t
                py = y + up * t + 0.17 * t * t
                if py < 190:
                    spear(cv, (px, py), np.pi + spin * t, 22, broken=side == 1)
    if f >= 34:                                         # the seam hangs there, then bursts
        a, b = SEAM
        if f < 54:
            stroke(cv, [a, (a + b) / 2, b], [0.3, 1.0 + 0.5 * ((f // 3) % 2), 0.3], P['cin_hi'])
        else:
            fade = 1 - span(f, 54, 70)
            if fade > 0:
                stroke(cv, [a, (a + b) / 2, b], [0.4, 8 * fade, 0.4], P['cin'])
                stroke(cv, [a, (a + b) / 2, b], [0.2, 3 * fade, 0.2], P['gold_hi'])
        for k, u in enumerate((0.2, 0.45, 0.7)):
            burst(cv, a + (b - a) * u, f - 54 - k, 18, 20 + k, 20)
    if f < 24:
        crouch = ease(span(f, 14, 22))
        J = alive_pose(stance, g / 3.2, 1.6)
        man(cv, J, 52 - 3 * crouch, 50 + 3 * crouch, 1.1)
    elif f < 30:
        x = 52 + 190 * ease(span(f, 24, 30))
        for back, level in ((96, 0.22), (60, 0.38), (28, 0.6)):
            if x - back > 40:
                ghost(cv, lunge, x - back, 50, 1.1, level)
        man(cv, alive_pose(lunge, g / 2.0, 3.5), x, 50, 1.1)
        stroke(cv, [(40, 120), ((40 + x) / 2, 114), (x + 36, 112)], [0.2, 1.6, 0.4], P['gold_hi'])
    elif f >= 84:                                       # out once more, a flick, and down
        calm, cut = F.pose_calm(), F.pose_slash()
        if g < 100:
            J = blend(home, cut, ease(span(g, 84, 92)))
        else:
            J = blend(cut, calm, ease(span(g, 100, 114)))
        if 87 <= f < 97:
            t, fade = span(f, 87, 91), 1 - span(f, 91, 97)
            arc = [(224 + 96 * u, 130 - 66 * np.sin(u * 1.9)) for u in np.linspace(0, t, 14)]
            stroke(cv, arc, [max(0.2, 4.5 * fade * (i / 13)) for i in range(14)], P['gold_hi'])
        X = man(cv, alive_pose(J, g / 3.2), 256, 50, 1.1)
        glint(cv, X, J, g - 106)
    else:
        settle = ease(span(g, 30, 40))
        J = blend(lunge, home, settle)
        sw = dict(J['sword'])
        if f >= 44:                                     # the blade slides home
            sw['blade'] = 8 - 7 * ease(span(f, 46, 54))
            J = dict(J, sword=sw)
        X = man(cv, alive_pose(J, g / 3.2), 256, 50, 1.1)
        if 53 <= f < 60:
            burst(cv, X.pt(J['sword']['K']), f - 53, 10, 31, 9)


# ------------------------------------------------------------------ the Water: three blows turned, then the answer
def water_sheet(cv, f, g):
    sway = np.sin(g / 7.0)
    base = [(-14, 190), (-8, 146), (6, 104), (28, 68), (60, 42), (98, 30), (136, 32), (164, 46), (178, 68), (172, 88), (156, 94),
            (146, 86), (148, 74), (157, 70)]
    pts = [(x + np.sin(g / 6.0 - i * 0.55) * 3.2 * (i / 13), y + np.cos(g / 6.0 - i * 0.55) * 2.6 * (i / 13)) for i, (x, y) in enumerate(base)]
    E.wave(cv, P, ID, pts, [56, 50, 43, 35, 28, 23, 19, 16, 13, 10, 7, 5, 2, 0], outer=-1, claws=(0.4, 0.93), nclaw=20, stripes=6)
    for hit in (22, 44, 62):                            # rings on the water at every parry
        age = f - hit
        if 0 <= age < 26:
            for k, col in ((0, 'gold_hi'), (7, 'gold')):
                r = 14 + max(0, age - k) * 4.2
                a = np.linspace(0, 6.283, 44)
                stroke(cv, [(122 + np.cos(t) * r, 160 + np.sin(t) * r * 0.17) for t in a], [max(0.3, 1.1 - age / 30)] * 44, P[col], 3)
    a = np.linspace(0, 6.283, 40)
    stroke(cv, [(122 + np.cos(t) * (30 + sway * 2), 160 + np.sin(t) * 5) for t in a], [0.6] * 40, P['gold_lo'], 3)

    calm, cut, guard, stance, lunge = F.pose_calm(), F.pose_slash(), F.pose_guard(), F.pose_stance(), F.pose_lunge()
    flip, x, J = False, 118, calm
    if 14 <= g < 22:
        J = blend(calm, cut, ease(span(g, 14, 22)))
    elif 22 <= g < 30:
        J = cut
    elif 30 <= g < 36:
        J = blend(cut, calm, span(g, 30, 36))
    elif 36 <= g < 44:
        J, flip = blend(calm, cut, ease(span(g, 36, 44))), True
    elif 44 <= g < 50:
        J, flip = cut, True
    elif 50 <= g < 54:
        J = calm
    elif 54 <= g < 70:
        J = blend(calm, guard, ease(span(g, 54, 60)))
    elif 70 <= g < 76:
        J = blend(guard, stance, ease(span(g, 70, 76)))
    elif 76 <= g < 86:
        J, x = lunge, 118 + 26 * ease(span(g, 76, 80))
    elif g >= 86:
        J, x = blend(lunge, calm, ease(span(g, 86, 98))), 144 - 20 * ease(span(g, 86, 98))
    X = man(cv, alive_pose(J, g / 3.4), x, 62, 0.98, flip=flip)
    glint(cv, X, J, g - 4)

    # the blows: in, struck, away
    def blow(f0, hit, start, at, ang, away, spin, shatter=False):
        if f0 <= f < hit:
            t = span(f, f0, hit)
            spear(cv, (start[0] + (at[0] - start[0]) * t, start[1] + (at[1] - start[1]) * t), ang, 50)
        elif hit <= f < hit + 22:
            t = f - hit
            p = (at[0] + away[0] * t, at[1] + away[1] * t + 0.12 * t * t)
            if shatter:
                spear(cv, p, ang + spin * t, 24)
                spear(cv, (at[0] - away[0] * t, at[1] + away[1] * t * 0.6 + 0.2 * t * t), ang - spin * t, 22, broken=True)
            else:
                spear(cv, p, ang + spin * t, 50)
        burst(cv, at, f - hit, 18, hit, 18)

    blow(12, 22, (340, 66), (176, 98), np.radians(200), (4.4, -5.0), 0.34)
    blow(33, 44, (-30, 62), (66, 98), np.radians(-20), (-4.2, -5.2), -0.34)
    blow(50, 62, (300, 4), (140, 82), np.radians(148), (3.6, -2.4), 0.3, shatter=True)
    if 76 <= f < 92:                                    # the answering cut, a crest of water thrown forward
        t = ease(span(f, 76, 84))
        fade = 1 - span(f, 84, 92)
        cx = 160 + 130 * t
        arc = [(cx + np.cos(a) * 34, 112 + np.sin(a) * 52) for a in np.linspace(-1.25, 1.25, 16)]
        wid = np.sin(np.linspace(0.05, 3.09, 16))
        stroke(cv, arc, list(wid * 9 * fade + 0.2), P['gold'])
        stroke(cv, [(px + 4, py) for px, py in arc], list(wid * 4 * fade + 0.2), A([255, 244, 214], np.uint8))


# ------------------------------------------------------------------ the North: the beast takes the double
def beast_pose(g):
    loom, grab, low = F.beast_joints('loom'), F.beast_joints('grab'), F.beast_joints('low')
    lunge = dict(grab, head=(-9, 6))
    down = dict(low, head=(-4, 22), head_rot=-0.35)
    if g < 18:
        J = blend(loom, grab, 0.15 + 0.1 * np.sin(g / 4.0))
    elif g < 30:
        J = blend(loom, lunge, ease(span(g, 18, 28)))
    elif g < 50:
        J = blend(lunge, grab, ease(span(g, 34, 46)))
    else:
        J = blend(grab, down, ease(span(g, 50, 62)))
    breath = np.sin(g / 4.5) * 0.8
    J = dict(J)
    J['torso'] = [(x, y - breath * max(0, (50 - y) / 50)) for x, y in J['torso']]
    J['tail'] = [(x, y + np.sin(g / 4.0 - i * 0.9) * i * 1.3) for i, (x, y) in enumerate(J['tail'])]
    return J


def north_sheet(cv, f, g):
    ground(cv, 164, 20, 300, 8)
    bx = 164 - 82 * ease(span(g, 18, 29)) + 14 * ease(span(g, 52, 64))
    calm = F.pose_calm()
    if f < 30:                                          # looks like him
        man(cv, alive_pose(calm, g / 3.4), 58, 70, 0.94)
    elif f < 58:
        t = span(f, 30, 58)
        ghost(cv, calm, 58 - 10 * t, 70 - 6 * t, 0.94, 0.55 * (1 - t))
        rng = np.random.default_rng(3)
        for i in range(22):
            x0, y0 = 60 + rng.uniform(-16, 18), 96 + rng.uniform(-24, 60)
            vx, vy = rng.uniform(-3.4, 1.2), rng.uniform(-3.0, 0.4)
            age = f - 30
            c = A([x0 + vx * age, y0 + vy * age + 0.13 * age * age])
            r = max(0.0, rng.uniform(2.0, 4.6) * (1 - t * 0.7))
            a0 = rng.uniform(0, 6.28) + age * 0.3
            tri = [c + A([np.cos(a0 + k * 2.2), np.sin(a0 + k * 2.2)]) * r * (1 if k else 1.8) for k in range(3)]
            cv.put(cv.mask([A(tri)]), P['ink'] if i % 4 else P['gold'])
    render_figure(cv, F.beast(Xf(0.9, bx, 74 + 7 * ease(span(g, 86, 104))), 'grab', J=beast_pose(g)), P, light=(-1, -1))
    burst(cv, (84, 116), f - 29, 22, 5, 24)

    plunge, dive = F.pose_plunge(), F.pose_dive()
    if f >= 84:
        t = span(f, 84, 100)
        x = 134 + (56 - 134) * t
        y = 28 + (70 - 28) * t - 44 * np.sin(np.pi * t)
        if t < 1:
            J = blend(plunge, dive, ease(span(g, 84, 90)))
        else:
            J = blend(dive, F.pose_calm(), ease(span(g, 100, 108)))
        X = Xf(0.95, x, y, flip=t < 0.55)
        render_figure(cv, F.warrior(alive_pose(J, g / 3.0), X), P, light=(-1, -1), rim2=False)
        burst(cv, (58, 162), f - 100, 14, 41, 18)
    elif f >= 36:
        t = span(f, 36, 50)
        y = -150 + 168 * t * t
        x = 156 - 28 * t
        J = blend(dive, plunge, ease(span(g, 40, 48)))
        if 40 <= f < 52:
            for k in (3, 2, 1):
                stroke(cv, [(x - 10 + k * 7, y - 20 - k * 6), (x - 6 + k * 8, y + 30 - k * 2)], [0.8, 0.2], P['gold_lo'])
        if f >= 50:
            y += 3 * np.sin(span(f, 50, 56) * np.pi) + 10 * ease(span(g, 52, 64))
            x += 6 * ease(span(g, 52, 64))
        X = Xf(0.96, x, y, flip=True)
        render_figure(cv, F.warrior(alive_pose(J, g / 3.0), X), P, light=(-1, -1), rim2=False)
        if f >= 50:
            tip = X.pt((8.5, 84))
            burst(cv, tip, f - 50, 24, 11, 26)
            burst(cv, tip, f - 55, 18, 13, 20)


# ------------------------------------------------------------------ the Dragon: the blows are held, then given back
HELD = [((66, 108), 0.24, (-68, 78), 6), ((58, 140), 0.02, (-88, 142), 11), ((124, 106), 2.90, (272, 70), 16), ((130, 140), 3.12, (292, 142), 21)]


def dragon_sheet(cv, f, g):
    cx, cy = DRAGON_AT
    release = 62
    ph = g / 4.2
    E.DRAGON_BODY = [(x * (1 + 0.065 * np.sin(i * 0.95 - ph)), y * (1 + 0.065 * np.sin(i * 0.95 - ph))) for i, (x, y) in enumerate(DRAGON_REST)]
    E.seal(cv, P, cx, cy, 74, mode='gilt')
    E.DRAGON_BODY = DRAGON_REST
    charge = ease(span(f, 28, release))
    heat = charge if f < release else max(0.0, 1 - span(f, release, release + 8))
    ring = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2)
    cv.put((ring < 18 + 10 * heat + 2 * np.sin(f / 3.0)) & (B < 0.06 + 0.12 * heat) & (ring > 11), P['cin_hi'])
    ground(cv, 166, 18, 168, 12)

    for tip, ang, start, arrive in HELD:
        t = span(f, arrive, arrive + 8)
        if t <= 0:
            continue
        x = start[0] + (tip[0] - start[0]) * t
        y = start[1] + (tip[1] - start[1]) * t
        if f < release:
            if t >= 1:
                y += (1 if (f // 2) % 2 else -1) * (0.4 + charge)             # held, shaking
            spear(cv, (x, y), ang, 54)
        elif f < release + 20:
            a = f - release
            out = -1 if tip[0] < cx else 1
            spear(cv, (x + out * 6 * a, y - 3 * a + 0.24 * a * a), ang + out * 0.35 * a, 28, broken=True)
        age = f - (arrive + 8)
        if 0 <= age < 10:                               # the gate stops it
            a = np.linspace(0, 6.283, 30)
            stroke(cv, [(tip[0] + np.cos(t_) * (3 + age * 1.6), tip[1] + np.sin(t_) * (3 + age * 1.6)) for t_ in a],
                   [max(0.25, 1.2 - age * 0.1)] * 30, P['gold_hi'], 3)
        burst(cv, tip, age, 12, int(tip[0] + tip[1]), 10)

    if 28 <= f < release:                               # what was stopped runs into him
        rng = np.random.default_rng(5)
        for i in range(34):
            src = A(HELD[i % 4][0], float)
            t = ((f - 28) * 0.07 + rng.uniform(0, 1)) % 1.0
            p = src + (A([cx, 134.0]) - src) * t + A([0, -np.sin(t * np.pi) * rng.uniform(4, 22)])
            x, y = int(p[0]), int(p[1])
            if 1 <= x < W - 2 and 1 <= y < H - 2:
                cv.img[y:y + 2, x:x + 1 + (i % 3 == 0)] = (240, 198, 110) if i % 2 else (240, 102, 63)

    guard, stance, cut = F.pose_guard(), F.pose_stance(), F.pose_slash()
    if g < 40:
        J = guard
    elif g < release:
        J = blend(guard, stance, ease(span(g, 40, 54)))
    elif g < release + 6:
        J = blend(stance, cut, ease(span(g, release - 1, release + 4)))
    else:
        J = blend(cut, F.pose_calm(), ease(span(g, 90, 108)))
    shake = (1 if (f // 2) % 2 else -1) if 52 <= f < release else 0
    halo = ((XX - cx - 2) / 27.0) ** 2 + ((YY - 130) / 44.0) ** 2
    cv.put((halo < 1) & (B < 0.78 * (1 - halo) + 0.1), P['gold_lo'])
    cv.put((halo < 0.4) & (B < 0.4), P['gold'])
    X = man(cv, alive_pose(J, g / 2.6, 2.0 + 4.0 * charge), cx + shake, 78, 0.88)
    glint(cv, X, J, g - 20)
    if release <= f < release + 24:                     # the wave: heavy, red
        t = ease(span(f, release, release + 18))
        wx = 120 + 250 * t
        grow = 0.5 + 0.8 * t
        arc = [(wx + np.cos(a) * 30 * grow, 118 + np.sin(a) * 62 * grow) for a in np.linspace(-1.3, 1.3, 18)]
        wid = np.sin(np.linspace(0.05, 3.09, 18))
        stroke(cv, [(x - 14, y) for x, y in arc], list(wid * 9 + 0.3), P['cin_dk'])
        stroke(cv, arc, list(wid * 15 + 0.3), P['cin'])
        stroke(cv, [(x + 5, y) for x, y in arc], list(wid * 7 + 0.3), P['cin_hi'])
        stroke(cv, [(x + 9, y) for x, y in arc], list(wid * 2.4 + 0.2), P['gold_hi'])


SHEETS = {'warrior': warrior_sheet, 'sword': sword_sheet, 'water': water_sheet, 'north': north_sheet, 'dragon': dragon_sheet}


def layer(kind, f):
    def draw(cv):
        SHEETS[kind](cv, f, f - f % 2)
        if kind in STYLES:
            style_words(cv, kind, f)

    return canvas(draw)


def shaken(img, seed, amp):
    r = np.random.default_rng(seed)
    return np.roll(img, (int(r.integers(-amp, amp + 1)), int(r.integers(-amp, amp + 1))), (0, 1))


def finish(kind, f, img):
    """impact frames and the camera's jolts"""
    if kind == 'sword':
        if 30 <= f < 34:
            two = np.zeros_like(img) + A([194, 52, 31], np.uint8)
            two[img.astype(int).sum(axis=2) < 175] = (8, 6, 5)
            line = np.abs((YY - SEAM[0][1]) * (SEAM[1][0] - SEAM[0][0]) - (XX - SEAM[0][0]) * (SEAM[1][1] - SEAM[0][1])) / np.linalg.norm(SEAM[1] - SEAM[0])
            two[line < (3.0 if f < 32 else 1.4)] = (255, 244, 214)
            return two
        if 54 <= f < 60:
            return shaken(img, f, 4 - (f - 54) // 2)
    if kind == 'water' and (22 <= f < 25 or 44 <= f < 47 or 62 <= f < 65):
        return shaken(img, f, 2)
    if kind == 'north':
        if 50 <= f < 52:
            two = np.zeros_like(img) + A([230, 199, 126], np.uint8)
            two[img.astype(int).sum(axis=2) < 175] = (8, 6, 5)
            return two
        if 29 <= f < 33 or 52 <= f < 60:
            return shaken(img, f, 3)
    if kind == 'dragon' and 62 <= f < 74:
        if f < 64:
            lit = img.astype(int) + 90
            return np.clip(lit, 0, 255).astype(np.uint8)
        return shaken(img, f, max(1, 7 - (f - 64) // 2))
    return img
