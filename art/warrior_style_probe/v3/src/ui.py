"""ui_v3_2styles.png - 'Path choice · 3 + 1' window mock in both palettes."""
import os
import numpy as np
from PIL import Image, ImageDraw
from lib import Canvas, Xf, render_figure, dither, shift, dilate, erode, sweep, ellipse, poly, font, value_noise, \
    quantize, circle, Part
import scene as S
import emblems as E
import schools as SC
from palettes import BASALT, PARCH

A = np.array
WW, WH = 540, 336
SC_ = 2
OUT = os.path.join(os.path.dirname(__file__), '..')


def rect(cv, x0, y0, x1, y1, col, fill=False):
    if fill:
        cv.img[y0:y1, x0:x1] = col
    else:
        cv.img[y0, x0:x1] = col
        cv.img[y1 - 1, x0:x1] = col
        cv.img[y0:y1, x0] = col
        cv.img[y0:y1, x1 - 1] = col


def meander(cv, P, x0, x1, y, flip=False):
    """running Greek key, 1px gold line on a dark band, unit 10 x 7"""
    band = (P['body'] if P['name'] == 'basalt' else P['ink'])
    cv.img[y - 2:y + 9, x0:x1] = band
    cv.img[y - 2, x0:x1] = P['gold_lo']
    cv.img[y + 8, x0:x1] = P['gold_lo']
    m = np.zeros((cv.H, cv.W), bool)

    def L(a, b):
        (ax, ay), (bx, by) = a, b
        if ay == by:
            m[ay, min(ax, bx):max(ax, bx) + 1] = True
        else:
            m[min(ay, by):max(ay, by) + 1, ax] = True

    for u in range(x0 + 2, x1 - 9, 10):
        pts = [(u, 6), (u, 0), (u + 7, 0), (u + 7, 4), (u + 3, 4), (u + 3, 2), (u + 5, 2)]
        pts = [(px, y + (6 - py if flip else py)) for px, py in pts]
        for a, b in zip(pts, pts[1:]):
            L(a, b)
        L((u, y + (0 if flip else 6)), (u + 10, y + (0 if flip else 6)))
    cv.put(m, P['gold'])
    # lit upper-left pixels of the key
    cv.put(m & ~shift(m, -1, 0) & ~shift(m, 0, -1), P['gold_hi'])


def corner(cv, P, x, y, s=18):
    """carved corner block: bevelled gold square, inset diamond, rosette dot"""
    cv.img[y:y + s, x:x + s] = P['gold_lo']
    cv.img[y, x:x + s] = P['gold_hi']
    cv.img[y:y + s, x] = P['gold_hi']
    cv.img[y + s - 1, x:x + s] = P['gold_dk']
    cv.img[y:y + s, x + s - 1] = P['gold_dk']
    rect(cv, x + 2, y + 2, x + s - 2, y + s - 2, P['gold'])
    c = s // 2
    yy, xx = np.mgrid[0:s, 0:s]
    dm = (np.abs(xx - c + 0.5) + np.abs(yy - c + 0.5)) < c - 2.5
    edge = dm & ~((np.abs(xx - c + 0.5) + np.abs(yy - c + 0.5)) < c - 3.5)
    sub = cv.img[y:y + s, x:x + s]
    sub[dm] = P['body'] if P['name'] == 'basalt' else P['ink']
    sub[edge] = P['gold']
    sub[c - 2:c + 1, c - 2:c + 1] = P['gold']
    sub[c - 1, c - 1] = P['gold_hi']
    for (dx, dy) in ((3, 3), (s - 4, 3), (3, s - 4), (s - 4, s - 4)):
        sub[dy, dx] = P['gold_hi']


def window_bg(cv, P):
    W, H = cv.W, cv.H
    yy, xx = np.mgrid[0:H, 0:W]
    n = value_noise(W, H, 30, 77)
    if P['name'] == 'basalt':
        f = 0.35 + (n - 0.5) * 0.6
        cv.img[:] = quantize(f, P['bg'][1:5], band=0.5)
        # large dressed blocks, joints engraved
        for r, y in enumerate(range(0, H, 34)):
            cv.img[y, :] = P['bg'][0]
            off = 0 if r % 2 else 45
            for x in range(off, W, 90):
                cv.img[y:y + 34, x] = P['bg'][0]
    else:
        cx, cy = W / 2, H / 2
        v = np.sqrt(((xx - cx) / (W * 0.6)) ** 2 + ((yy - cy) / (H * 0.62)) ** 2)
        f = 0.92 - 0.7 * v + (n - 0.5) * 0.5
        cv.img[:] = quantize(f, P['bg'][0:6], band=0.5)
        rng = np.random.default_rng(5)
        for _ in range(W * H // 700):
            x, y = rng.integers(0, W), rng.integers(0, H)
            Lx = rng.integers(4, 16)
            cv.img[y, x:min(W, x + Lx)] = np.clip(cv.img[y, x:min(W, x + Lx)].astype(int) + 9, 0, 255)


def double_frame(cv, P, x0, y0, x1, y1, hi=False, cracked=None):
    o, i = (P['gold_hi'], P['gold']) if hi else (P['gold'], P['gold_lo'])
    rect(cv, x0, y0, x1, y1, o)
    rect(cv, x0 + 1, y0 + 1, x1 - 1, y1 - 1, P['gold_dk'])
    rect(cv, x0 + 3, y0 + 3, x1 - 3, y1 - 3, i)
    # corner brackets
    for (cx, cy, sx, sy) in ((x0, y0, 1, 1), (x1 - 1, y0, -1, 1), (x0, y1 - 1, 1, -1), (x1 - 1, y1 - 1, -1, -1)):
        for k in range(6):
            cv.img[cy + sy * 2, cx + sx * (2 + k)] = P['gold_hi'] if hi else P['gold']
            cv.img[cy + sy * (2 + k), cx + sx * 2] = P['gold_hi'] if hi else P['gold']
        cv.img[cy + sy * 2, cx + sx * 2] = P['gold_hi']
    if cracked:
        for (x, y, h) in cracked:
            cv.img[y:y + h, x:x + 2] = P['body']
            cv.img[y + h // 2, x - 1:x + 3] = P['cin_hi']


def pips(cv, P, x, y, n, filled, gap=7):
    for k in range(n):
        cx = x + k * gap
        on = k < filled
        for dy in range(-2, 3):
            w = 2 - abs(dy)
            cv.img[y + dy, cx - w:cx + w + 1] = (P['gold_hi'] if on else P['gold_dk'])
        if not on:
            cv.img[y, cx] = P['body'] if P['name'] == 'basalt' else P['ink']


# ------------------------------------------------------------------ rank medallions
def medal_base(cv, P, cx, cy, r, tone):
    yy, xx = np.mgrid[0:cv.H, 0:cv.W]
    d = np.sqrt((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2)
    dark = P['body'] if P['name'] == 'basalt' else P['ink']
    ring_cols = {'iron': (P['bg'][4] if P['name'] == 'basalt' else P['bg'][5], P['gold_dk']),
                 'silver': (P['gold_lo'], P['gold_dk']),
                 'gold': (P['gold'], P['gold_lo']),
                 'sun': (P['gold_hi'], P['gold'])}[tone]
    cv.put(d < r, ring_cols[0])
    cv.put((d < r) & (yy + 0.5 - cy > (xx + 0.5 - cx) * -1 + r * 0.3), ring_cols[1])
    cv.put(d < r - 3, dark)
    cv.put((d >= r - 1) & (d < r), P['gold_dk'])
    cv.put((d >= r - 4) & (d < r - 3), ring_cols[1])
    return d


def mini_sword(cv, P, base, ang, L=20, col=None):
    u = A([np.cos(ang), np.sin(ang)])
    b = A(base, float)
    cv.put(cv.mask(sweep([b, b + u * 5], [2.0, 2.0], 2, (False, False)), 0.4), P['gold_lo'])
    g = b + u * 5
    nv = A([-u[1], u[0]])
    cv.put(cv.mask(sweep([g - nv * 2.4, g + nv * 2.4], [1.4, 1.4], 2, (False, False)), 0.4), P['gold'])
    cv.put(cv.mask(sweep([g, g + u * L * 0.6, g + u * L], [1.6, 1.4, 0], 6, (False, False)), 0.36), col or P['blade'])


def medal_novice(cv, P, cx, cy, r=16):
    medal_base(cv, P, cx, cy, r, 'iron')
    mini_sword(cv, P, (cx, cy + 9), -np.pi / 2, 17)


def medal_saint(cv, P, cx, cy, r=16):
    d = medal_base(cv, P, cx, cy, r, 'silver')
    for a in np.linspace(0, 2 * np.pi, 8, endpoint=False):
        u = A([np.cos(a), np.sin(a)])
        p0 = A([cx, cy]) + u * (r + 1)
        cv.put(cv.mask(sweep([p0, p0 + u * 4], [2.4, 0], 2, (False, False))), P['gold'])
    cv.put((d >= 7) & (d < 8.2) & (np.mgrid[0:cv.H, 0:cv.W][0] < cy - 1), P['gold_hi'])
    mini_sword(cv, P, (cx, cy + 10), -np.pi / 2, 18)


def medal_king(cv, P, cx, cy, r=16):
    medal_base(cv, P, cx, cy, r, 'gold')
    mini_sword(cv, P, (cx - 7, cy + 8), np.radians(-60), 15)
    mini_sword(cv, P, (cx + 7, cy + 8), np.radians(-120), 15)
    # crown above the cross
    crown = [(cx - 6, cy - 2), (cx - 6, cy - 9), (cx - 3, cy - 5), (cx, cy - 11), (cx + 3, cy - 5), (cx + 6, cy - 9),
             (cx + 6, cy - 2)]
    m = cv.mask([A(crown, float)])
    cv.put(m, P['gold'])
    cv.put(m & ~shift(m, -1, -1), P['gold_hi'])
    for x in (cx - 6, cx, cx + 6):
        cv.img[int(cy - 10 - (2 if x == cx else 0)) + 1, int(x)] = P['cin_hi']
    # notched rim
    for a in np.linspace(0, 2 * np.pi, 12, endpoint=False):
        u = A([np.cos(a), np.sin(a)])
        p0 = A([cx, cy]) + u * (r + 0.5)
        cv.put(cv.mask(sweep([p0, p0 + u * 2.5], [3, 2], 2, (False, False))), P['gold'])


def medal_god(cv, P, cx, cy, r=22):
    # sun corona: long and short rays alternating, then the dragon seal at the heart
    for i, a in enumerate(np.linspace(0, 2 * np.pi, 16, endpoint=False)):
        u = A([np.cos(a), np.sin(a)])
        L = 9 if i % 2 == 0 else 5
        p0 = A([cx, cy]) + u * (r - 2)
        nv = A([-u[1], u[0]])
        tri = [p0 - nv * 3.0, p0 + u * L, p0 + nv * 3.0]
        m = cv.mask([A(tri)])
        cv.put(m, P['gold'] if i % 2 == 0 else P['cin'])
        cv.put(m & ~shift(m, -1, -1), P['gold_hi'] if i % 2 == 0 else P['cin_hi'])
    E.seal(cv, P, cx, cy, r)


# ------------------------------------------------------------------ window
def window(P):
    cv = Canvas(WW, WH)
    window_bg(cv, P)
    T = []  # text items: (x, y, text, font_key, colour_key, anchor)
    # outer double frame + meander bands
    double_frame(cv, P, 0, 0, WW, WH, hi=True)
    meander(cv, P, 6, WW - 6, 7)
    meander(cv, P, 6, WW - 6, WH - 15, flip=True)
    for x, y in ((0, 0), (WW - 18, 0), (0, WH - 18), (WW - 18, WH - 18)):
        corner(cv, P, x, y)
    # title plaque
    px0, px1 = WW // 2 - 96, WW // 2 + 96
    dark = P['body'] if P['name'] == 'basalt' else P['ink']
    cv.img[20:44, px0:px1] = dark
    double_frame(cv, P, px0, 20, px1, 44)
    T.append((WW / 2, 32, 'ВЫБОР ПУТИ  ·  3 + 1', 'title', 'gold_hi', 'mm'))
    T.append((22, 50, 'ТРИ ЧЕЛОВЕЧЕСКИЕ ШКОЛЫ', 'label', 'gold', 'la'))
    T.append((414, 50, 'ЧЕТВЁРТЫЙ ПУТЬ', 'label', 'cin_hi', 'la'))

    # three human schools
    cards = [(SC.icon_sword, 'СТИЛЬ БОГА МЕЧА', 'скорость · чистый разрез', 3, True),
             (SC.icon_water, 'СТИЛЬ БОГА ВОДЫ', 'парирование · сила вспять', 1, False),
             (SC.icon_north, 'СТИЛЬ БОГА СЕВЕРА', 'обман · удар в спину', 0, False)]
    cy0, cy1 = 62, 232
    for k, (fn, name, motto, lvl, sel) in enumerate(cards):
        x0 = 16 + k * 126
        x1 = x0 + 120
        cv.img[cy0:cy1, x0:x1] = dark
        double_frame(cv, P, x0, cy0, x1, cy1, hi=sel)
        ic = fn(P).img[8:120, 8:120]
        cv.img[cy0 + 4:cy0 + 116, x0 + 4:x0 + 116] = ic
        rect(cv, x0 + 4, cy0 + 4, x0 + 116, cy0 + 116, P['gold_lo'])
        T.append(((x0 + x1) / 2, cy0 + 127, name, 'card', 'gold_hi' if sel else 'gold', 'mm'))
        T.append(((x0 + x1) / 2, cy0 + 141, motto, 'small', 'text', 'mm'))
        pips(cv, P, x0 + 39, cy0 + 156, 7, lvl)
        if sel:
            # selected: cinnabar tab hanging from the top edge
            cv.img[cy0 - 3:cy0 + 9, x1 - 30:x1 - 10] = P['cin']
            cv.img[cy0 - 3, x1 - 30:x1 - 10] = P['cin_hi']
            cv.img[cy0 + 9, x1 - 30:x1 - 20] = P['cin_lo']
            for j in range(4):
                cv.img[cy0 + 9 + j, x1 - 30 + j * 0:x1 - 30 + (10 - j * 2)] = P['cin']
                cv.img[cy0 + 9 + j, x1 - 20 + j * 2:x1 - 10] = P['cin']
            cv.img[cy0 + 1:cy0 + 4, x1 - 21:x1 - 18] = P['gold_hi']

    # partition: a cracked pillar between the human schools and the forbidden path
    xs = 397
    cv.img[58:236, xs - 2:xs + 3] = dark
    cv.img[58:236, xs - 2] = P['gold_lo']
    cv.img[58:236, xs + 2] = P['gold_lo']
    E.crack(cv, P, [(xs, 70), (xs + 1, 110), (xs - 1, 150), (xs, 200), (xs, 230)], seed=11, jag=0.8)

    # the Dragon card: darker, taller, cracked frame, seal
    dx0, dx1, dy0, dy1 = 406, 526, 56, 238
    cv.img[dy0:dy1, dx0:dx1] = P['cin_dk'] if P['name'] == 'basalt' else P['ink']
    yy, xx = np.mgrid[0:WH, 0:WW]
    rr = np.sqrt(((xx - (dx0 + dx1) / 2) / 60) ** 2 + ((yy - 120) / 90) ** 2)
    zone = (xx >= dx0) & (xx < dx1) & (yy >= dy0) & (yy < dy0 + 118)
    cv.put(dither(zone & (rr < 0.9), 0.25), P['cin_lo'])
    double_frame(cv, P, dx0, dy0, dx1, dy1, cracked=[(dx0 + 30, dy0, 4), (dx1 - 2, dy0 + 70, 6), (dx0, dy0 + 120, 5),
                                                     (dx0 + 84, dy1 - 4, 4)])
    ic = SC.icon_dragon(P).img[8:120, 8:120]
    cv.img[dy0 + 4:dy0 + 116, dx0 + 4:dx0 + 116] = ic
    rect(cv, dx0 + 4, dy0 + 4, dx0 + 116, dy0 + 116, P['cin_lo'])
    T.append(((dx0 + dx1) / 2, dy0 + 127, 'СТИЛЬ БОГА ДРАКОНА', 'card', 'cin_hi', 'mm'))
    T.append(((dx0 + dx1) / 2, dy0 + 141, '+1 · запретный путь', 'small', 'text', 'mm'))
    T.append(((dx0 + dx1) / 2, dy0 + 152, 'Врата откроются лишь', 'tiny', 'text', 'mm'))
    T.append(((dx0 + dx1) / 2, dy0 + 161, 'Королю любой школы', 'tiny', 'cin_hi', 'mm'))
    # small seal-lock under the text
    E.seal(cv, P, (dx0 + dx1) // 2, dy1 - 9, 5)

    # rank track: seven steps, four key medallions
    ty = 274
    xs7 = np.linspace(46, 494, 7)
    cv.img[ty - 1:ty + 2, 46:494] = P['gold_lo']
    cv.img[ty - 1, 46:494] = P['gold']
    for i, x in enumerate(xs7):
        x = int(x)
        if i in (0, 3, 4, 6):
            continue
        for dy in range(-4, 5):
            w = 4 - abs(dy)
            cv.img[ty + dy, x - w:x + w + 1] = P['gold_lo']
        for dy in range(-2, 3):
            w = 2 - abs(dy)
            cv.img[ty + dy, x - w:x + w + 1] = dark
        cv.img[ty, x] = P['gold']
    T.append((WW / 2, 247, 'СТУПЕНИ МАСТЕРСТВА  ·  7', 'label', 'gold', 'mm'))
    medal_novice(cv, P, int(xs7[0]), ty, 18)
    medal_saint(cv, P, int(xs7[3]), ty, 18)
    medal_king(cv, P, int(xs7[4]), ty, 18)
    medal_god(cv, P, int(xs7[6]), ty, 22)
    for i, name in ((0, 'НОВИЧОК'), (3, 'СВЯТОЙ'), (4, 'КОРОЛЬ'), (6, 'БОГ')):
        T.append((xs7[i], 306, name, 'card', 'cin_hi' if i == 6 else 'gold', 'mm'))
    for i, num in enumerate(['I', 'II', 'III', 'IV', 'V', 'VI', 'VII']):
        if i in (1, 2, 5):
            T.append((xs7[i], 286, num, 'tiny', 'text', 'mm'))
    return cv, T


def render(P, scale=SC_):
    cv, T = window(P)
    im = cv.pil(scale)
    d = ImageDraw.Draw(im)
    F = {'title': font('palab.ttf', 13 * scale), 'label': font('palab.ttf', 6 * scale), 'card': font('palab.ttf', 7 * scale),
         'small': font('pala.ttf', 6 * scale), 'tiny': font('pala.ttf', 5 * scale)}
    textc = (150, 130, 95) if P['name'] == 'basalt' else (190, 160, 115)
    for x, y, s, fk, ck, anc in T:
        col = textc if ck == 'text' else tuple(int(c) for c in P[ck])
        # a one-pixel drop shadow keeps text crisp on stone/paper
        d.text((x * scale + 1, y * scale + 1), s, font=F[fk], fill=(6, 5, 4), anchor=anc)
        d.text((x * scale, y * scale), s, font=F[fk], fill=col, anchor=anc)
    return im


def sheet(path):
    a, b = render(BASALT), render(PARCH)
    pad = 28
    W = pad * 3 + a.width * 2
    H = 110 + a.height + 30
    im = Image.new('RGB', (W, H), (11, 11, 12))
    d = ImageDraw.Draw(im)
    d.text((pad, 26), 'ОКНО «ВЫБОР ПУТИ · 3 + 1»', font=font('palab.ttf', 38), fill=(226, 191, 106))
    d.text((pad, 74), 'I · ТЁМНЫЙ БАЗАЛЬТ', font=font('palab.ttf', 22), fill=tuple(int(c) for c in BASALT['gold']))
    d.text((pad * 2 + a.width, 74), 'II · ПРОКУРЕННЫЙ ПЕРГАМЕНТ', font=font('palab.ttf', 22),
           fill=tuple(int(c) for c in PARCH['gold']))
    im.paste(a, (pad, 110))
    im.paste(b, (pad * 2 + a.width, 110))
    im.save(path)


def sheet_parch(path, scale=3):
    a = render(PARCH, scale)
    pad = 32
    im = Image.new('RGB', (pad * 2 + a.width, 120 + a.height + pad), (14, 10, 7))
    d = ImageDraw.Draw(im)
    d.text((pad, 30), 'ОКНО «ВЫБОР ПУТИ · 3 + 1»', font=font('palab.ttf', 44), fill=tuple(int(c) for c in PARCH['gold_hi']))
    d.text((pad, 84), 'прокуренный пергамент · три школы, запретный путь Дракона, 7 ступеней мастерства',
           font=font('pala.ttf', 22), fill=(190, 160, 115))
    im.paste(a, (pad, 120))
    im.save(path)


if __name__ == '__main__':
    import sys
    if 'both' in sys.argv:
        sheet(os.path.join(OUT, 'ui_v3_2styles.png'))
    sheet_parch(os.path.join(OUT, 'ui_v3_parchment.png'))
