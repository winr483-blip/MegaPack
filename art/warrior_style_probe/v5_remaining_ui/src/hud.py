"""Part 2 - combat HUD of the four schools: sprites (1x, transparent), readability sheet, battle-cycle animation.

Every HUD is drawn on a transparent Layer and gets a hard ink outline (plus an outer dark-umber halo) so it holds
on a bright Terraria day sky as well as in a cave. fx: 0 idle/charging, 1 ready burst, 2 ready pulse (soft),
3 ready pulse (bright), 4 discharge."""
import numpy as np
from PIL import Image, ImageDraw
from common import (Layer, Canvas, P, A, FPS, SHEET_BG, TEXT, WHITE_HOT, rgb, sweep, dither, shift, erode, dilate,
                    font, ellipse, poly, stroke, star, put_px, glyph, save_anim, value_noise, quantize)
import emblems as E
from lib import catmull

HALO = A([34, 24, 14], np.uint8)   # dark umber: second ring outside the ink outline


def finish(L):
    L.outline(P['ink'], 1)
    L.outline(HALO, 1)
    return L


# ------------------------------------------------------------------ Sword: Sword of Light charge
def hud_sword(v, fx=0, ph=0):
    L = Layer(96, 26)
    y = 13
    saya = sweep([A([10, y + 1.2]), A([36, y + 0.4]), A([63, y - 0.4])], [5.2, 5.4, 5.6], 8)
    m = L.mask(saya)
    L.put(m, P['ink'])
    L.put(m & ~shift(m, 0, -1), P['gold_lo'])            # lacquer catches light on top
    # the groove along the scabbard: fills with gold from the guard towards the tip
    a, b = A([60.0, y - 0.3]), A([14.0, y + 1.0])
    groove = L.line_mask([a, b], 1.6, 0.4, 2)
    L.put(groove, P['gold_dk'])
    if v > 0:
        e = a + (b - a) * min(1.0, v)
        fill = L.line_mask([a, e], 1.6, 0.4, 2)
        L.put(fill, P['gold_hi'] if v >= 1 else P['gold'])
        if v < 1:
            put_px(L, e[0], e[1], WHITE_HOT)
    # kojiri cap, koiguchi ring
    L.put(L.mask(ellipse((9.5, y + 1.3), 2.6, 2.9)), P['gold'])
    L.put(L.mask(ellipse((9.0, y + 0.8), 1.2, 1.2)), P['gold_hi'])
    L.put(L.mask(sweep([A([62, y - 3.4]), A([63, y + 2.6])], [1.4, 1.4], 2, (False, False)), 0.4), P['gold'])
    # tsuba
    tb = L.mask(ellipse((65.5, y - 0.4), 1.8, 5.6))
    L.put(tb, P['gold'] if fx not in (1, 3) else P['gold_hi'])
    L.put(tb & ~shift(tb, -1, -1), P['gold_hi'])
    # tsuka with diamond wrap and kashira
    tk = L.mask(sweep([A([67.5, y - 0.5]), A([86, y - 1.3])], [4.6, 4.4], 4))
    L.put(tk, P['ink'])
    for k, x in enumerate(range(70, 86, 4)):
        L.put(L.mask(poly([(x, y - 1.0), (x + 2, y - 2.8), (x + 4, y - 1.2), (x + 2, y + 0.6)])), P['gold_lo'])
    L.put(L.mask(ellipse((87.5, y - 1.4), 2.0, 2.6)), P['gold'])
    # sageo cord: the rare cinnabar
    L.put(L.mask(sweep([A([52, y + 2.0]), A([49, y + 6.0]), A([44, y + 7.0]), A([41, y + 5.0])], [1.3, 1.3, 1.3, 1.0], 6,
                       (False, False)), 0.4), P['cin'])
    finish(L)
    if fx == 1:   # ready: a cinnabar-gold flare runs over the guard
        star(L, (65.5, y - 0.4), 5)
        L.put(L.mask(ellipse((65.5, y - 0.4), 3.4, 7.4)) & ~L.mask(ellipse((65.5, y - 0.4), 2.2, 6.2)), P['cin_hi'])
    elif fx == 3:
        star(L, (65.5, y - 5.8), 2)
    elif fx == 4:  # the draw: light leaves the scabbard
        for k in range(5):
            stroke(L, [(62 + 2 * k, y - 1 - k), (74 + 5 * k, y - 4 - 2 * k)], [1.2, 0.2], P['gold_hi'] if k % 2 else P['cin_hi'])
    return L


# ------------------------------------------------------------------ Water: flow / parry window
WAVE_PTS = [(7, 40), (6, 29), (11, 17), (22, 9), (36, 7), (48, 11), (55, 20), (52, 27), (46, 27), (45, 21), (49, 18)]
WAVE_W = [10, 9.5, 8.5, 7.5, 6.5, 5.5, 4.5, 3.5, 2.5, 1.5, 0]


def hud_water(v, fx=0, ph=0):
    L = Layer(64, 46)
    C = catmull([A(p, float) for p in WAVE_PTS], 12)
    m_ = len(WAVE_PTS)
    uu = np.linspace(0, m_ - 1, len(C))
    w = np.interp(uu, np.arange(m_), WAVE_W)
    d = np.gradient(C, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    nr = np.stack([d[:, 1], -d[:, 0]], 1)        # outward (away from the curl)
    body = L.mask(sweep(WAVE_PTS, WAVE_W, 12, (True, False)))
    L.put(body, P['ink'])
    # filled part of the flow, measured along the wave from its root
    k_fill = int(len(C) * min(1.0, v))
    if k_fill > 1:
        seg = [np.concatenate([C[:k_fill] + nr[:k_fill] * w[:k_fill, None] / 2,
                               (C[:k_fill] - nr[:k_fill] * w[:k_fill, None] / 2)[::-1]])]
        fm = L.mask(seg) & body
        L.put(fm, P['gold_lo'])
        for f in (-0.22, 0.18):   # flow lines
            line = C[:k_fill] + nr[:k_fill] * w[:k_fill, None] * f
            if len(line[::2]) >= 2:
                L.put(L.line_mask(list(line[::2]), 0.9, 0.4, 1) & fm, P['gold'] if v < 1 else P['gold_hi'])
    L.put(body & ~shift(body, 0, -1), P['gold'])
    # foam claws on the crest
    hot = fx in (1, 3)
    for i, t in enumerate(np.linspace(0.42, 0.86, 6)):
        k = int(t * (len(C) - 1))
        Ep = C[k] + nr[k] * w[k] * 0.45
        s = 0.8
        cl = [Ep - d[k] * 0.8, Ep + nr[k] * 2.2 * s + d[k] * 1.4 * s, Ep + nr[k] * 2.6 * s + d[k] * 3.6 * s]
        col = (WHITE_HOT if (hot and i % 2 == 0) else P['gold_hi']) if v >= 1 else (P['gold'] if t * 1.1 < v else P['gold_dk'])
        L.put(L.mask(sweep(cl, [2.0, 1.4, 0], 4, (False, False)), 0.42), col)
    # water line
    L.put(L.line_mask([(4, 42), (60, 42)], 1.4, 0.4, 1), P['gold_lo'])
    # the central seal: the parry window
    c = (31, 30)
    yy, xx = np.mgrid[0:L.H, 0:L.W]
    dd = np.sqrt((xx + 0.5 - c[0]) ** 2 + (yy + 0.5 - c[1]) ** 2)
    L.put(dd < 7.5, P['gold'] if v >= 1 else P['gold_lo'])
    L.put((dd < 7.5) & (dd >= 6.5) & (yy < c[1]), P['gold_hi'])
    inner = dd < 5.5
    if v >= 1 and fx in (1, 3):
        L.put(inner, P['gold_hi'])
        glyph(L, 'wave', c, P['ink'], 0.55)
    else:
        L.put(inner, P['ink'])
        glyph(L, 'wave', c, P['gold'] if v >= 1 else P['gold_lo'], 0.55)
    finish(L)
    if fx == 1:
        star(L, (c[0] + 6, c[1] - 6), 3)
    if fx == 4:  # parry: the flow is thrown back out
        for k in range(6):
            a = -np.pi / 2 + (k - 2.5) * 0.45
            u = A([np.cos(a), np.sin(a)])
            stroke(L, [A(c) + u * 9, A(c) + u * 14], [1.4, 0.2], P['gold_hi'] if k % 2 else P['gold'])
    return L


# ------------------------------------------------------------------ North: marks of deceit
SHARDS_X = [15, 33, 51, 69]


def shard_poly(cx, cy, k):
    """four irregular blade-shards, each chipped differently"""
    chips = [((0, -7.5), (4.2, -1), (0.5, 7.5), (-4, 0.5)), ((0.5, -7.5), (4, 0), (-0.5, 7.5), (-4.2, -1.5)),
             ((-0.5, -7.5), (4.2, 0.5), (0.5, 7.5), (-4, -0.5)), ((0, -7.5), (4, -1.5), (0, 7.5), (-4.2, 1))][k]
    return [A([(cx + x, cy + y) for x, y in chips])]


def hud_north(v, fx=0, ph=0):
    L = Layer(86, 22)
    cy = 11
    L.put(L.line_mask([(2, cy), (84, cy)], 1.2, 0.4, 1), P['gold_lo'])
    lit = int(np.floor(v * 4 + 1e-6))
    for k, x in enumerate(SHARDS_X):
        m = L.mask(shard_poly(x, cy, k))
        on = k < lit
        if on:
            L.put(m, P['gold'])
            L.put(m & ~shift(m, -1, -1), P['gold_hi'])
            L.put(m & ~shift(m, 1, 1), P['gold_lo'])
            L.put(L.line_mask([(x, cy - 4.5), (x + 0.3, cy + 4.5)], 1.0, 0.45, 1) & erode(m), P['cin'])
        else:
            L.put(m, P['ink'])
            L.put(m & ~erode(m), P['gold_dk'])
    finish(L)
    if fx in (1, 3) and lit >= 4:  # all marks gathered: gold and cinnabar sparks flicker between them
        rng = np.random.default_rng(ph)
        for k in range(10 if fx == 1 else 6):
            x = rng.uniform(4, 82)
            yv = cy + rng.choice([-9, -8, 8, 9])
            put_px(L, x, yv, P['gold_hi'] if k % 2 else P['cin_hi'])
        if fx == 1:
            for x in SHARDS_X:
                star(L, (x, cy - 8), 2)
    if fx == 4:  # the feint is spent: shards flash white and crack
        for x in SHARDS_X:
            stroke(L, [(x - 3, cy - 2), (x + 3, cy + 2)], 1.0, WHITE_HOT)
    return L


# ------------------------------------------------------------------ Dragon: the Gates absorb blows
CRACKS = [[(12, 46), (14, 39), (12, 32), (14, 25), (13, 19)], [(43, 46), (41, 40), (44, 33), (42, 26), (43, 19)],
          [(24, 13), (26, 15), (29, 13), (32, 14)]]


def hud_dragon(v, fx=0, ph=0, hit=False):
    L = Layer(58, 54)
    # mouth of the gate: dark, glowing when full
    yy, xx = np.mgrid[0:L.H, 0:L.W]
    mouth = (xx >= 17) & (xx < 41) & (yy >= 21) & (yy < 49)
    L.put(mouth, P['ink'])
    if v >= 1:
        dd = np.sqrt(((xx - 29) / 12.0) ** 2 + ((yy - 40) / 14.0) ** 2)
        L.put(mouth & dither(dd < 1.1, 0.5), P['cin_lo'])
        L.put(mouth & (dd < 0.6), P['cin_lo'])
        L.put(mouth & dither(dd < 0.45, 0.5), P['cin'])
    # stone: pillars, tie beam, horned lintel, plinths
    stone = np.zeros((L.H, L.W), bool)
    for x0, x1 in ((10, 17), (41, 48)):
        stone |= L.mask(poly([(x0 + 0.5, 15), (x1 - 0.5, 15), (x1 + 0.5, 48), (x0 - 0.5, 48)]))
        stone |= L.mask(poly([(x0 - 2, 46), (x1 + 2, 46), (x1 + 2.5, 51), (x0 - 2.5, 51)]))
    stone |= L.mask(poly([(5, 19), (53, 19), (51, 22), (7, 22)]))
    stone |= L.mask(sweep([A([0, 4]), A([5, 10]), A([18, 13]), A([29, 13.6]), A([40, 13]), A([53, 10]), A([58, 4])],
                          [0, 4.2, 5, 5.2, 5, 4.2, 0], 8, (False, False)))
    L.put(stone, P['ink'])
    L.put(stone & ~shift(stone, -1, -1), P['gold'])
    L.put(stone & ~shift(stone, 1, 1), P['gold_dk'])
    # cracks fill with cinnabar from the ground up
    for pts in CRACKS:
        cm = L.line_mask([A(p, float) for p in pts], 1.0, 0.35, 2) & stone
        hy = 49 - v * 36
        lit = cm & (yy >= hy)
        L.put(cm, P['bg'][1])
        L.put(lit, P['cin_hi'] if (fx in (1, 3) or hit) else P['cin'])
    # the red dragon seal in the gate's mouth
    E.seal(L, P, 29, 33, 9)
    finish(L)
    if v >= 1 and fx in (1, 2, 3):  # embers climbing out of the mouth
        rng = np.random.default_rng(ph)
        for k in range(7):
            put_px(L, rng.uniform(19, 39), rng.uniform(22, 46), P['cin_hi'] if k % 2 else P['gold_hi'])
    if fx == 1:
        star(L, (29, 22), 3)
    if fx == 4:  # the stored force breaks out through the gate
        for k in range(7):
            a = -np.pi / 2 + (k - 3) * 0.38
            u = A([np.cos(a), np.sin(a)])
            stroke(L, [A([29, 30]) + u * 11, A([29, 30]) + u * 17], [1.6, 0.2], P['cin_hi'] if k % 2 else P['gold_hi'])
    return L


HUDS = [('СТИЛЬ БОГА МЕЧА', 'заряд «Меча Света»', hud_sword), ('СТИЛЬ БОГА ВОДЫ', 'поток · окно парирования', hud_water),
        ('СТИЛЬ БОГА СЕВЕРА', 'метки обмана · ритм', hud_north), ('СТИЛЬ БОГА ДРАКОНА  +1', 'Врата · поглощённые удары',
                                                                       hud_dragon)]


# ------------------------------------------------------------------ backgrounds for the readability test
def bg_dark(W, H, seed=1):
    cv = Canvas(W, H)
    n = value_noise(W, H, 10, seed)
    cv.img[:] = quantize(0.25 + (n - 0.5) * 0.5, [A(c, np.uint8) for c in ((12, 13, 20), (20, 22, 31), (29, 32, 44),
                                                                            (40, 42, 56))], band=0.5)
    # a few cave bricks
    for y in range(0, H, 12):
        cv.img[y, :] = (10, 11, 16)
        for x in range((y // 12) % 2 * 10, W, 20):
            cv.img[y:y + 12, x] = (10, 11, 16)
    return cv


def bg_day(W, H, seed=2):
    """Terraria-like daylight: pale sky over a strip of grass"""
    cv = Canvas(W, H)
    yy, xx = np.mgrid[0:H, 0:W]
    sky = [A(c, np.uint8) for c in ((99, 155, 235), (120, 175, 245), (146, 196, 250), (172, 214, 252))]
    cv.img[:] = quantize(np.clip(yy / (H * 0.75), 0, 1), sky, band=0.6)
    g = int(H * 0.72)
    n = value_noise(W, H, 4, seed)
    top = g + ((n[0] - 0.5) * 4).astype(int)
    for x in range(W):
        cv.img[top[x]:, x] = (88, 178, 64)
        cv.img[top[x] + 2:, x] = (64, 146, 48)
        cv.img[top[x] + 6:, x] = (146, 104, 66)
        cv.img[top[x] + 8:, x] = (118, 84, 54)
    cv.img[top[0]:top[0] + 1, :] = cv.img[top[0]:top[0] + 1, :]
    return cv


def cell(bg, L, scale=4):
    cv = Canvas(bg.W, bg.H)
    cv.img = bg.img.copy()
    L.onto(cv, (bg.W - L.W) // 2, (bg.H - L.H) // 2)
    return cv.pil(scale)


def sheet_4schools(path):
    CW, CH, sc = 112, 64, 4
    pad, gap = 32, 14
    states = [(0.0, 0, '0% · покой'), (0.6, 0, '~60% · накопление'), (1.0, 1, '100% · готовность')]
    Wt = pad * 2 + 6 * CW * sc + 5 * gap + 40
    rowh = CH * sc + 70
    Ht = 190 + 4 * rowh
    im = Image.new('RGB', (Wt, Ht), SHEET_BG)
    d = ImageDraw.Draw(im)
    d.text((pad, 26), 'БОЕВОЙ HUD ВОИНА · 4 ШКОЛЫ', font=font('palab.ttf', 44), fill=rgb(P['gold_hi']))
    d.text((pad, 84), 'три состояния на тёмном фоне (ночь, пещера) и на светлом дневном небе с травой · сетка ×4',
           font=font('pala.ttf', 22), fill=TEXT)
    xs = [pad + k * (CW * sc + gap) + (40 if k >= 3 else 0) for k in range(6)]
    d.text((xs[0], 128), 'ТЁМНЫЙ ФОН', font=font('palab.ttf', 24), fill=rgb(P['gold']))
    d.text((xs[3], 128), 'ДНЕВНОЙ ФОН', font=font('palab.ttf', 24), fill=rgb(P['gold']))
    dark, day = bg_dark(CW, CH), bg_day(CW, CH)
    for r, (name, sub, fn) in enumerate(HUDS):
        y = 170 + r * rowh
        for c in range(6):
            v, fx, lab = states[c % 3]
            L = fn(v, fx, 3)
            im.paste(cell(dark if c < 3 else day, L, sc), (xs[c], y))
            d.text((xs[c], y + CH * sc + 6), lab, font=font('pala.ttf', 19), fill=TEXT)
        d.text((xs[0], y + CH * sc + 32), name + ' — ' + sub, font=font('palab.ttf', 21),
               fill=rgb(P['cin_hi'] if r == 3 else P['gold']))
    im.save(path)


# ------------------------------------------------------------------ battle cycle animation (42 frames = 3.5 s)
NH = 84            # 24 fps


def cycle(k, f):
    """(v, fx, hit) of HUD k at time f in 12 fps beats (sampled at half steps for 24 fps):
    charge 0-21, ready 22-31, discharge 32-35, rest 36-41"""
    hit = False
    if f < 22:
        if k == 2:      # marks land one by one
            v = sum(f >= t for t in (4, 9, 14, 19)) / 4
        elif k == 3:    # blows absorbed in jolts
            hits = (3, 7, 10, 14, 17, 21)
            v = sum(f >= t for t in hits) / 6
            hit = any(t <= f < t + 0.5 for t in hits)
        else:
            v = f / 21
        return v, 0, hit
    if f < 32:
        g = f - 22
        return 1.0, 1 if g < 2 else (3 if (int(g) // 2) % 2 == 0 else 2), False
    if f < 36:
        return float(np.interp(f, [32, 33, 34, 35], [0.8, 0.45, 0.15, 0.0])), 4 if f < 34 else 0, False
    return 0.0, 0, False


def anim_frame(f24, sc=4):
    f = f24 / 2.0
    CW, CH = 128, 80
    bgc = Canvas(CW * 2 + 4, CH * 2 + 4)
    bgc.img[:] = (22, 19, 16)
    yy, xx = np.mgrid[0:bgc.H, 0:bgc.W]
    for k, (name, sub, fn) in enumerate(HUDS):
        v, fx, hit = cycle(k, f)
        L = fn(v, fx, int(f), hit=hit) if k == 3 else fn(v, fx, int(f))
        ox = (k % 2) * (CW + 4) + (CW - L.W) // 2
        oy = (k // 2) * (CH + 4) + (CH - L.H) // 2 - 6
        if hit or (fx == 4 and 32 <= f < 32.5):
            oy += 1
        L.onto(bgc, ox, oy)
    bgc.img[:, CW:CW + 4] = SHEET_BG
    bgc.img[CH:CH + 4, :] = SHEET_BG
    im = bgc.pil(sc)
    d = ImageDraw.Draw(im)
    for k, (name, sub, fn) in enumerate(HUDS):
        x = (k % 2) * (CW + 4) * sc + 14
        y = (k // 2) * (CH + 4) * sc + CH * sc - 40
        d.text((x, y), name, font=font('palab.ttf', 20), fill=rgb(P['cin_hi'] if k == 3 else P['gold']))
    return im


def anim(out_dir):
    frames = [anim_frame(f) for f in range(NH)]
    save_anim(frames, 'combat_hud_anim', out_dir)
    return frames
