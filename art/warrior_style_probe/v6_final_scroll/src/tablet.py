"""v6 - the warrior's window as a physical scroll-tablet: side rollers with forged knobs, ragged and scorched paper,
bookmark tabs, cinnabar cords with wax, school ornament borders, the Dragon's stone slab breaking through.

Page content is authored in the old 540x336 window space and laid onto the paper at O = (30, 24)."""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw

SRC = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SRC)
sys.path.insert(0, os.path.join(ROOT, '..', 'v5_remaining_ui', 'src'))   # read-only: v5 toolkit (imports v3)

from common import (Canvas, Layer, P, A, FPS, SHEET_BG, TEXT, WHITE_HOT, rgb, sweep, dither, shift, erode, dilate,  # noqa
                    font, ellipse, poly, glyph, wax, star, sparks_ring, stroke, put_px, save_anim, value_noise, quantize)
import scroll as S5  # noqa: E402  (v5: school bands, plaques, buttons)
import ui as UI  # noqa: E402
import emblems as E  # noqa: E402

CW, CH = 600, 384          # whole artifact
PW, PH = 540, 336          # page (old window space)
O = (30, 24)
SC = 3


def hx(h):
    h = h.lstrip('#')
    return A([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.uint8)


WOOD = [hx(c) for c in ('1f140b', '2e1d10', '432a17', '5a3a20', '74502d', '946a3c')]
STONE = [hx(c) for c in ('17130f', '231e19', '302923', '3d352d', '4b4238')]


# ------------------------------------------------------------------ page and paper
def page(theme='sword'):
    """540x336 parchment page with the school's ornament running along the top and bottom inner edge"""
    pg = Canvas(PW, PH)
    UI.window_bg(pg, P)
    th = S5.THEMES[theme]
    S5.band(pg, th, 8, PW - 8, 9)
    S5.band(pg, th, 8, PW - 8, PH - 17, flip=True)
    gl = P['gold_lo'] if not th['dark'] else P['gold_dk']
    pg.img[20:PH - 20, 6] = gl
    pg.img[20:PH - 20, PW - 7] = gl
    pg.img[20:PH - 20, 8] = P['gold_dk']
    pg.img[20:PH - 20, PW - 9] = P['gold_dk']
    return pg


def edge_profile(n, seed, amp=2.2, bites=5):
    rng = np.random.default_rng(seed)
    nz = value_noise(n, 2, 9, seed)[0]
    prof = np.round((nz - 0.5) * 2 * amp).astype(int)
    for _ in range(bites):  # torn bites in the paper edge
        c = rng.integers(20, n - 20)
        w = rng.integers(3, 9)
        dpt = rng.integers(2, 5)
        for x in range(c - w, c + w):
            prof[x] += int(round(dpt * (1 - abs(x - c) / w)))
    return prof


def paper_mask(seed=3):
    """ragged paper of the scroll on the CWxCH canvas; returns mask and per-column top/bottom"""
    x0, x1 = O[0] - 4, O[0] + PW + 4
    top = O[1] - 6 + edge_profile(CW, seed, 2.6, 7)
    bot = O[1] + PH + 5 - edge_profile(CW, seed + 11, 2.6, 7)
    yy, xx = np.mgrid[0:CH, 0:CW]
    m = (xx >= x0) & (xx < x1) & (yy >= top[None, :]) & (yy <= bot[None, :])
    return m, top, bot


def scorch(cv, m, top, bot, spots, seed=5):
    """age the edges: a darker margin, a few burnt patches with embers"""
    near = m & ~erode(erode(erode(m)))
    cv.put(dither(near, 0.5), P['bg'][1])
    cv.put(m & ~erode(m), P['bg'][4])          # the torn fibre edge catches the light
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:CH, 0:CW]
    for (x, side, w) in spots:
        y = top[x] if side == 'top' else bot[x]
        d = np.sqrt(((xx - x) / w) ** 2 + ((yy - y) / (w * 0.55)) ** 2)
        burnt = m & (d < 1.0)
        cv.put(burnt & (d < 0.55), P['ink'])
        cv.put(dither(burnt & (d >= 0.55), 0.5), P['ink'])
        cv.put(burnt & (d >= 0.55) & (d < 0.75) & ~dither(burnt, 0.5), P['bg'][1])
        for _ in range(3):
            put_px(cv, x + rng.integers(-w // 2, w // 2 + 1), y + (rng.integers(0, 3) if side == 'top' else -rng.integers(0, 3)),
                   P['cin_hi'] if rng.random() < 0.5 else P['cin'])


# ------------------------------------------------------------------ rollers and knobs
def roller(cv, x0, x1, y0, y1):
    w = x1 - x0
    for x in range(x0, x1):
        t = (x - x0 + 0.5) / w
        shade = 1 - abs(t - 0.36) * 2.1          # light from the upper left
        k = int(np.clip(shade, 0, 0.999) * (len(WOOD) - 1) + 0.5)
        cv.img[y0:y1, x] = WOOD[k]
    rng = np.random.default_rng(x0)
    for _ in range(9):  # grain
        x = rng.integers(x0 + 2, x1 - 2)
        y = rng.integers(y0 + 10, y1 - 40)
        L = rng.integers(14, 60)
        col = cv.img[y, x].astype(int) - 14
        cv.img[y:y + L, x] = np.clip(col, 0, 255)
    cv.img[y0:y1, x0] = WOOD[0]
    cv.img[y0:y1, x1 - 1] = WOOD[0]
    gold = [P['gold_dk'], P['gold_lo'], P['gold'], P['gold_hi'], P['gold'], P['gold_lo'], P['gold_dk']]
    for by in (y0 + 6, y0 + 22, (y0 + y1) // 2 - 2, y1 - 26, y1 - 10):
        for x in range(x0 - 1, x1 + 1):
            t = (x - x0 + 1.5) / (w + 2)
            k = int(np.clip(1 - abs(t - 0.36) * 2.1, 0, 0.999) * (len(gold) - 1) + 0.5)
            cv.img[by:by + 4, x] = gold[k]
        cv.img[by + 3, x0 - 1:x1 + 1] = P['gold_dk']
        cv.img[by, x0 - 1:x1 + 1] = np.maximum(cv.img[by, x0 - 1:x1 + 1].astype(int) - 0, 0)


KNOB = [(0, 14), (1, 14), (2, 13), (3, 7), (4, 6), (5, 8), (6, 9), (7, 9), (8, 8), (9, 5), (10, 3), (11, 4), (12, 4),
        (13, 2), (14, 1), (15, 0)]   # (distance from the roller end, half width): a turned, forged finial


def knob(cv, cx, y, up=True):
    s = -1 if up else 1
    m = np.zeros((cv.H, cv.W), bool)
    for dy, hw in KNOB:
        yy = y + s * dy
        if not (0 <= yy < cv.H):
            continue
        for x in range(cx - hw, cx + hw + 1):
            rel = (x - cx) / max(hw, 1)
            col = P['gold_hi'] if rel < -0.45 else (P['gold'] if rel < 0.25 else (P['gold_lo'] if rel < 0.7 else P['gold_dk']))
            if dy in (1, 2, 8):  # forged collars read darker
                col = P['gold_lo'] if rel < 0.5 else P['gold_dk']
            cv.img[yy, x] = col
            m[yy, x] = True
    ring = dilate(m) & ~m
    cv.put(ring, P['ink'])
    put_px(cv, cx - 3, y + s * 6, WHITE_HOT)


# ------------------------------------------------------------------ tabs and cords
TABS = [('ХРОНИКА ПУТИ', 70, 186), ('КЛЕЙМЕНИЕ РЕЛИКВИЙ', 196, 352)]


def tabs(cv, active, T, top):
    for k, (label, x0, x1) in enumerate(TABS):
        on = k == active
        y0 = 3 if on else 7
        y1 = top[(x0 + x1) // 2] + (7 if on else 5)
        body = np.zeros((CH, CW), bool)
        body[y0:y1, x0:x1] = True
        # swallowtail at the lower end lying on the paper
        yy, xx = np.mgrid[0:CH, 0:CW]
        cx = (x0 + x1) / 2
        notch = (yy > y1 - 4) & (np.abs(xx - cx) < (yy - (y1 - 4)) * 4)
        body &= ~notch
        cv.put(body, P['cin'] if on else P['cin_dk'])
        cv.put(body & ~shift(body, 0, -1), P['cin_hi'] if on else P['cin_lo'])
        cv.put(body & ~shift(body, -1, 0), P['cin_hi'] if on else P['cin_lo'])
        cv.put(body & ~shift(body, 1, 0), P['cin_lo'] if on else P['ink'])
        # woven edge stitches + gold clasp where the tab meets the paper
        cv.img[y0 + 2:y1 - 6, x0 + 2:x1 - 2:4][:, :, :] = cv.img[y0 + 2:y1 - 6, x0 + 2:x1 - 2:4]
        cy = top[int(cx)] - 2
        cv.img[cy:cy + 3, x0 + 1:x1 - 1] = P['gold'] if on else P['gold_lo']
        cv.img[cy, x0 + 1:x1 - 1] = P['gold_hi'] if on else P['gold']
        cv.img[cy + 2, x0 + 1:x1 - 1] = P['gold_dk']
        T.append((cx, (y0 + cy) / 2 + 0.5, label, 'tab', P['gold_hi'] if on else TEXT, 'mm', False))


def cords(cv, bot):
    for x in (132, 468):
        y0 = bot[x] - 1
        for dx in (-1, 1):
            pts = [A([x + dx, y0]), A([x + dx * 2 + 1, y0 + 4]), A([x + dx, y0 + 8]), A([x + dx * 0.5, y0 + 10])]
            m = cv.mask(sweep(pts, [1.2] * 4, 6, (False, False)), 0.4)
            cv.put(m, P['cin'])
            cv.put(m & ~shift(m, -1, 0), P['cin_hi'])
        wax(cv, x, y0 + 14, 5.2, 'intact')


# ------------------------------------------------------------------ the Dragon breaks through (choice spread)
def stone_breach(cv, box, seed=9, q=1.0, fire=False, glow=3, t=0):
    """burnt hole in the paper with a cracked dark stone slab and smouldering cinnabar behind it.
    q: how far the burn has spread (0..1 of the final hole), fire: the front is still burning, glow: crack heat 1..3"""
    x0, y0, x1, y1 = box
    yy, xx = np.mgrid[0:CH, 0:CW]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    n = value_noise(CW, CH, 6, seed)
    d = np.maximum(np.abs(xx - cx) / ((x1 - x0) / 2), np.abs(yy - cy) / ((y1 - y0) / 2)) + (n - 0.5) * 0.18
    if q <= 0:
        return np.zeros((CH, CW), bool)
    hole = d < q
    rim = (d >= q) & (d < q + 0.06)
    char = (d >= q + 0.06) & (d < q + 0.14)
    tex = quantize(0.45 + (value_noise(CW, CH, 5, seed + 1) - 0.5) * 0.7, STONE, band=0.5)
    cv.img[hole] = tex[hole]
    # slab joints and cracks with embers
    for y in range(int(y0) + 26, int(y1), 46):
        cv.put(hole & (yy == y), STONE[0])
    for pts, sd in (([(x0 + 12, y0 + 4), (x0 + 22, y0 + 40), (x0 + 14, y0 + 80), (x0 + 26, y0 + 130), (x0 + 18, y1 - 6)], 1),
                    ([(x1 - 10, y0 + 30), (x1 - 22, y0 + 74), (x1 - 12, y0 + 120), (x1 - 20, y1 - 10)], 2),
                    ([(cx - 10, y0 + 2), (cx + 4, y0 + 18), (cx - 6, y0 + 30)], 3)):
        Pg = dict(P)
        Pg['cin_hi'] = {1: P['cin_lo'], 2: P['cin'], 3: P['cin_hi']}[glow]
        E.crack(cv, Pg, pts, clip=hole, seed=sd)
    cv.put(char & dither(char, 0.5), P['ink'])
    cv.put(char & ~dither(char, 0.5), P['bg'][0])
    if fire:  # the burning front: a ragged tongue of cinnabar and gold eating outward
        inner = hole & (d >= q - 0.05)
        cv.put(dither(inner, 0.5), P['cin'])
        cv.put(rim, P['cin'])
        hot = rim & (d < q + 0.03)
        cv.put(hot, P['cin_hi'])
        rng = np.random.default_rng(seed + 100 + t)
        flick = rng.random((CH, CW)) < 0.35
        cv.put(hot & flick, P['gold_hi'])
        cv.put(char & (d < q + 0.09) & dither(char, 0.5), P['cin_lo'])
        return hole
    cv.put(rim, P['ink'])
    rng = np.random.default_rng(seed)
    ys, xs = np.where(rim)
    for i in rng.choice(len(ys), min(40, len(ys)), replace=False):
        cv.img[ys[i], xs[i]] = P['cin_hi'] if i % 3 == 0 else P['cin']
    return hole


# ------------------------------------------------------------------ the 7 titles
TITLES = ['НОВИЧОК', 'УЧЕНИК', 'МАСТЕР', 'СВЯТОЙ', 'КОРОЛЬ', 'ИМПЕРАТОР', 'БОГ']


def medal_apprentice(cv, P_, cx, cy, r):
    UI.medal_base(cv, P_, cx, cy, r, 'iron')
    UI.mini_sword(cv, P_, (cx - 3, cy + 8), np.radians(-80), 15)
    UI.mini_sword(cv, P_, (cx + 4, cy + 8), np.radians(-100), 12)


def medal_master(cv, P_, cx, cy, r):
    UI.medal_base(cv, P_, cx, cy, r, 'silver')
    UI.mini_sword(cv, P_, (cx - 7, cy + 7), np.radians(-55), 15)
    UI.mini_sword(cv, P_, (cx + 7, cy + 7), np.radians(-125), 15)
    yy, xx = np.mgrid[0:cv.H, 0:cv.W]
    d = np.sqrt((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2)
    cv.put((d >= r + 0.5) & (d < r + 1.6) & (((np.arctan2(yy - cy, xx - cx) * 8 / np.pi) % 2) < 1), P_['gold_lo'])


def medal_emperor(cv, P_, cx, cy, r):
    for i, a in enumerate(np.linspace(0, 2 * np.pi, 12, endpoint=False)):
        u = A([np.cos(a), np.sin(a)])
        p0 = A([cx, cy]) + u * (r - 1)
        nv = A([-u[1], u[0]])
        m = cv.mask([A([p0 - nv * 2.4, p0 + u * 5.5, p0 + nv * 2.4])])
        cv.put(m, P_['gold'])
        cv.put(m & ~shift(m, -1, -1), P_['gold_hi'])
    UI.medal_base(cv, P_, cx, cy, r, 'gold')
    crown = [(cx - 8, cy + 3), (cx - 8, cy - 6), (cx - 5, cy - 2), (cx - 3, cy - 9), (cx, cy - 3), (cx + 3, cy - 9),
             (cx + 5, cy - 2), (cx + 8, cy - 6), (cx + 8, cy + 3)]
    m = cv.mask([A(crown, float)])
    cv.put(m, P_['gold'])
    cv.put(m & ~shift(m, -1, -1), P_['gold_hi'])
    cv.put(cv.mask(poly([(cx - 8, cy + 3), (cx + 8, cy + 3), (cx + 8, cy + 6), (cx - 8, cy + 6)])), P_['gold_lo'])
    for x in (cx - 4, cx, cx + 4):
        put_px(cv, x, cy + 4, P_['cin_hi'])


MEDALS = [UI.medal_novice, medal_apprentice, medal_master, UI.medal_saint, UI.medal_king, medal_emperor,
          lambda cv, P_, cx, cy, r: UI.medal_god(cv, P_, cx, cy, r)]


def medal(cv, i, cx, cy, r, state):
    """state: earned | current | trial | sealed"""
    if state == 'sealed':
        UI.medal_base(cv, P, cx, cy, r, 'iron')
        yy, xx = np.mgrid[0:cv.H, 0:cv.W]
        d = np.sqrt((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2)
        cv.put((d < r - 3), P['ink'])
        cv.put((d < r) & (d >= r - 3), P['gold_dk'])
        glyph(cv, 'blade', (cx, cy), P['bg'][2], 0.9)
        return
    if state == 'current':
        yy, xx = np.mgrid[0:cv.H, 0:cv.W]
        d = np.sqrt((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2)
        cv.put(dither((d >= r + 4) & (d < r + 7), 0.5), P['gold_lo'])
        cv.put((d >= r + 7) & (d < r + 8), P['gold'])
    MEDALS[i](cv, P, cx, cy, r)
    if state == 'trial':
        yy, xx = np.mgrid[0:cv.H, 0:cv.W]
        d = np.sqrt((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2)
        inner = d < r - 3
        cv.put(dither(inner, 0.5), P['ink'])     # half-carved: it waits for the trial
        ring = (d >= r + 2) & (d < r + 3) & (((np.arctan2(yy - cy, xx - cx) * 10 / np.pi) % 2) < 1)
        cv.put(ring, P['cin_hi'])


# ------------------------------------------------------------------ assembling the artifact
def artifact(pg, T_page, active_tab, theme='sword', breach=None, seed=3, rollers=True, extras=True, breach_kw=None):
    """lay a 540x336 page on the scroll. breach: page-space box for the Dragon's stone slab (choice spread)"""
    cv = Canvas(CW, CH)
    cv.img[:] = SHEET_BG
    m, top, bot = paper_mask(seed)
    full = np.zeros((CH, CW, 3), np.uint8)
    full[:] = P['bg'][2]
    full[O[1]:O[1] + PH, O[0]:O[0] + PW] = pg.img
    # the paper beyond the page box (ragged margins) is plain parchment
    cv.img[m] = full[m]
    scorch(cv, m, top, bot, [(150, 'top', 10), (520, 'top', 7), (90, 'bot', 9), (390, 'bot', 12)], seed + 2)
    if breach is not None:
        bx = (breach[0] + O[0], breach[1] + O[1], breach[2] + O[0], breach[3] + O[1])
        stone_breach(cv, bx, **(breach_kw or {}))
    T = [(x + O[0], y + O[1], s, f, c, a, sh) for (x, y, s, f, c, a, sh) in T_page]
    if extras:
        tabs(cv, active_tab, T, top)
        cords(cv, bot)
    if rollers:
        for x0 in (8, CW - 34):
            draw_roller(cv, x0)
    return cv, T


def draw_roller(cv, x0):
    roller(cv, x0, x0 + 26, 14, CH - 14)
    knob(cv, x0 + 13, 13, up=True)
    knob(cv, x0 + 13, CH - 14, up=False)


FONTS = {}


def fonts(sc):
    if sc not in FONTS:
        FONTS[sc] = {'title': font('palab.ttf', 11 * sc), 'h': font('palab.ttf', 7 * sc), 'label': font('palab.ttf', 6 * sc),
                     'card': font('palab.ttf', 7 * sc), 'small': font('pala.ttf', 6 * sc),
                     'tiny': font('palab.ttf', 5 * sc), 'tab': font('palab.ttf', 6 * sc)}
    return FONTS[sc]


def render(cv, T, sc=SC):
    im = cv.pil(sc)
    d = ImageDraw.Draw(im)
    fn = fonts(sc)
    for x, y, s, fk, col, anc, ink in T:
        if not ink:
            d.text((x * sc + 1, y * sc + 1), s, font=fn[fk], fill=(6, 5, 4), anchor=anc)
        d.text((x * sc, y * sc), s, font=fn[fk], fill=rgb(col), anchor=anc)
    return im


def t(T, x, y, s, fk, col, anc='lm', ink=False):
    T.append((x, y, s, fk, col, anc, ink))


def sheet(im, path, title, sub):
    pad = 32
    out = Image.new('RGB', (im.width + pad * 2, im.height + 130), SHEET_BG)
    d = ImageDraw.Draw(out)
    d.text((pad, 24), title, font=font('palab.ttf', 42), fill=rgb(P['gold_hi']))
    d.text((pad, 80), sub, font=font('pala.ttf', 22), fill=TEXT)
    out.paste(im, (pad, 116))
    out.save(path)
