"""v6 build: spreads, slots sheet, the branding stamp animation, keyframes sheet and the clean 1x export.

    python build6.py           everything
    python build6.py export    only export_1x/ + README (+ keyframes sheet from rendered frames)
"""
import os
import sys
import json
import numpy as np
from PIL import Image, ImageDraw
import tablet as TB
from tablet import (Canvas, Layer, P, A, FPS, SHEET_BG, TEXT, WHITE_HOT, rgb, sweep, dither, shift, erode, dilate,
                    ellipse, poly, star, sparks_ring, put_px, font, save_anim, hx, UI, S5)
import spreads as SP
import slots as SL

ROOT = TB.ROOT
EXP = os.path.join(ROOT, 'export_1x')


# ------------------------------------------------------------------ the brand stamp (tool)
def stamp_tool(school='sword'):
    """a heavy brand: turned wooden handle, gold ferrule, iron head, cinnabar seal face. 44 x 62"""
    L = Layer(44, 62)
    # handle
    for y in range(2, 30):
        for x in range(18, 27):
            t = (x - 18 + 0.5) / 9
            k = int(np.clip(1 - abs(t - 0.36) * 2.1, 0, 0.999) * (len(TB.WOOD) - 1) + 0.5)
            m = np.zeros((L.H, L.W), bool)
            m[y, x] = True
            L.put(m, TB.WOOD[k])
    knob = L.mask(ellipse((22.5, 3.5), 6.5, 3.5))
    L.put(knob, P['gold_lo'])
    L.put(knob & ~shift(knob, -1, -1), P['gold_hi'])
    for yb in (12, 26):
        band = np.zeros((L.H, L.W), bool)
        band[yb:yb + 3, 17:28] = True
        L.put(band, P['gold'])
        L.put(band & (np.arange(L.H)[:, None] == yb), P['gold_hi'])
    # iron head with gold band
    head = np.zeros((L.H, L.W), bool)
    head[30:52, 4:40] = True
    L.put(head, hx('2b2a2e'))
    L.put(head & (np.arange(L.W)[None, :] < 9), hx('47454c'))
    L.put(head & (np.arange(L.H)[:, None] == 30), hx('5c5a62'))
    band = np.zeros((L.H, L.W), bool)
    band[38:43, 3:41] = True
    L.put(band, P['gold'])
    L.put(band & (np.arange(L.H)[:, None] == 38), P['gold_hi'])
    L.put(band & (np.arange(L.H)[:, None] == 42), P['gold_lo'])
    for x in (7, 22, 36):
        m = np.zeros((L.H, L.W), bool)
        m[40, x] = True
        L.put(m, P['ink'])
    # the seal face: cinnabar plate with the school's mark in relief
    face = np.zeros((L.H, L.W), bool)
    face[52:60, 6:38] = True
    L.put(face, P['cin'])
    L.put(face & (np.arange(L.H)[:, None] == 52), P['cin_hi'])
    L.put(face & (np.arange(L.H)[:, None] >= 58), P['cin_lo'])
    m = L.line_mask([(9, 59), (35, 53)], 1.0, 0.4, 1)
    L.put(m, P['gold_hi'])
    L.outline(P['ink'], 1)
    return L


def smoke(cv, cx, cy, age, seed=3):
    rng = np.random.default_rng(seed)
    for k in range(12):
        side = -1 if k % 2 else 1
        r = rng.uniform(2.5, 5.0) + age * 1.1
        c = (cx + side * (24 + age * rng.uniform(2.0, 4.0)), cy - rng.uniform(0, 5) - age * rng.uniform(0.5, 1.4))
        m = cv.mask(ellipse(c, r, r * 0.65))
        if age <= 2:
            cv.put(m, P['ink'])
            cv.put(m & ~shift(m, 0, -1), P['bg'][2])
        elif age <= 5:
            cv.put(dither(m, 0.55), P['ink'])
        elif age <= 8:
            cv.put(dither(m, 0.25), P['bg'][1])


# ------------------------------------------------------------------ branding showcase (84 frames at 24 fps = 3.5 s)
import hammer as HM

NB = 84
DAIS = (208, 84)                       # page coords of the x2 slot on the anvil
CROP = (36, 0, 366, TB.CH)             # artifact-space fragment: relics column, anvil, buttons


def ease(a, b, t, p=2.0):
    t = min(max(t, 0.0), 1.0)
    return a + (b - a) * (1 - (1 - t) ** p)


def hammer_state(f):
    """(theta, screen y offset, smear) or None"""
    if f < 26 or f > 74:
        return None
    if f < 32:                                    # drops in, upright, from above
        return 0.0, ease(-120, 0, (f - 26) / 5.0, 3), 0.0
    if f < 42:                                    # winds back
        return ease(0, -32, (f - 32) / 9.0, 2), 0.0, 0.0
    if f < 45:
        return -32.0, 0.0, 0.0
    if f < 50:                                    # the fall: accelerating over the hinge
        return [-24.0, -2.0, 28.0, 58.0, 82.0][f - 45], 0.0, (1.0 if f >= 47 else 0.5)
    if f < 56:
        return 90.0, 0.0, 0.0                     # on the slot
    if f < 59:
        return [80.0, 88.0, 86.0][f - 56], 0.0, 0.0   # recoil
    if f < 69:
        return ease(86, 0, (f - 59) / 9.0, 2), 0.0, 0.0
    return 0.0, ease(0, -140, (f - 69) / 5.0, 2), 0.0


def stamp_frame(f):
    st = {'sel': 0 if f < 12 else 3, 'brand': 0, 'counter': 3}
    if 22 <= f < 26:
        st['pressed'] = True
    if f >= 53:
        st['stamped'] = {3: 1}
        st['counter'] = 4
    cv, T = SP.branding('sword', st)
    ox, oy = TB.O
    sc = (DAIS[0] + ox + 26, DAIS[1] + oy + 26)
    hs = hammer_state(f)
    if hs is not None:
        th, dy, smear = hs
        cover = HM.draw(cv, sc, th, smear, dy)
        ys, xs = np.where(cover)
        if len(ys):
            x0, x1, y0, y1 = xs.min() - 2, xs.max() + 2, ys.min() - 2, ys.max() + 2
            T = [it for it in T if not (x0 <= it[0] <= x1 and y0 <= it[1] <= y1)]
    if 50 <= f <= 54:   # the blow: cinnabar sparks round the struck face
        k = f - 50
        sparks_ring(cv, (sc[0], sc[1] + 2), 18 + 3 * k, 26 + 6 * k, 18, 40 + k,
                    cols=[P['cin_hi'], P['gold_hi'], P['cin']])
    if 50 <= f <= 72:
        smoke(cv, sc[0], sc[1] + 20, (f - 50) // 2)
    if 70 <= f <= 77:   # the fresh brand catches the light, on the anvil and in the list
        r = [2, 3, 4, 4, 3, 2, 1, 1][f - 70]
        star(cv, (sc[0] + 21, sc[1] + 21), r)
        star(cv, (22 + 24 + ox, 72 + 3 * 36 + 22 + oy), max(1, r - 1))
    shake = {50: (0, 2), 51: (0, -2), 52: (0, 1), 53: (0, -1)}.get(f, (0, 0))
    if shake != (0, 0):
        img = cv.img.copy()
        cv.img[:] = SHEET_BG
        dx, dy = shake
        H = cv.H
        cv.img[max(0, dy):H + min(0, dy), :] = img[max(0, -dy):H - max(0, dy), :]
        T = [(x, y + dy, s, fk, c, a, ink) for (x, y, s, fk, c, a, ink) in T]
    im = TB.render(cv, T)
    x0, y0, x1, y1 = CROP
    return im.crop((x0 * TB.SC, y0 * TB.SC, x1 * TB.SC, y1 * TB.SC))


def stamp_anim():
    frames = [stamp_frame(f) for f in range(NB)]
    save_anim(frames, 'branding_stamp_showcase', ROOT)
    return frames


# ------------------------------------------------------------------ the scroll unrolls (72 frames at 24 fps = 3.0 s)
NU = 72


def unroll_anim():
    sc = TB.SC
    cv, T = SP.chronicle()
    full = TB.render(cv, T)                                   # everything
    pg = TB.page('sword')
    cvb, Tb = SP.chronicle_page() if hasattr(SP, 'chronicle_page') else (None, None)
    # the same spread without rollers / tabs / cords
    base_cv, base_T = SP.chronicle(rollers=False, extras=False)
    base = np.asarray(TB.render(base_cv, base_T)).copy()
    nr_cv, nr_T = SP.chronicle(rollers=False, extras=True)
    with_extras = np.asarray(TB.render(nr_cv, nr_T)).copy()
    extra_m = (with_extras != base).any(-1)                    # tabs, their labels, cords
    H, W = base.shape[:2]
    bg = np.zeros_like(base)
    bg[:] = SHEET_BG
    frames = []
    cx = TB.CW // 2
    for f in range(NU):
        # roller x (art px) of the left roller: closed at the centre, then rolled apart with a small overshoot
        if f < 4:
            p = 0.0
        elif f < 28:
            p = 1 - (1 - (f - 4) / 24.0) ** 2.4
        else:
            p = 1.0 + [0.012, 0.006, -0.003, 0.0][min(f - 28, 3)]
        xl = int(round((cx - 26) + (8 - (cx - 26)) * p))
        xr = int(round(cx + ((TB.CW - 34) - cx) * p))
        img = bg.copy()
        a0, a1 = (xl + 26) * sc, xr * sc
        if a1 > a0:
            img[:, a0:a1] = base[:, a0:a1]
            # the paper curls into the rollers: a shaded band right next to each
            for x in (a0, a1 - 3 * sc):
                band = img[:, x:x + 3 * sc].astype(int)
                img[:, x:x + 3 * sc] = (band * 0.62).astype(np.uint8)
        # tabs drop in and cords swing once the scroll is open
        if f >= 30:
            dy = int(round([-18, -10, -4, 1, 0][min(f - 30, 4)] * sc))
            m = np.roll(extra_m, dy, axis=0)
            src = np.roll(with_extras, dy, axis=0)
            if dy < 0:
                m[dy:] = False
            img[m] = src[m]
        # rollers
        rc = TB.Canvas(TB.CW, TB.CH)
        rc.img[:] = (255, 0, 255)
        TB.draw_roller(rc, max(0, xl))
        TB.draw_roller(rc, min(TB.CW - 26, xr))
        rim = rc.pil(sc)
        ra = np.asarray(rim)
        rm = ~(ra == np.array([255, 0, 255], np.uint8)).all(-1)
        img[rm] = ra[rm]
        frames.append(Image.fromarray(img))
    save_anim(frames, 'scroll_unroll_showcase', ROOT)
    return frames


KEYS = [(14, 'выбран обычный аксессуар'), (23, 'нажата «Приложить печать»'), (32, 'молот стоит торчком'),
        (43, 'замах назад'), (47, 'опрокидывается вперёд'), (49, 'перед ударом'), (50, 'удар: тряска, искры'),
        (57, 'отскок'), (63, 'молот поднимается'), (74, 'уходит, ячейка заклеймена'), (76, 'блик новой печати I'),
        (83, 'итог')]


# ------------------------------------------------------------------ the Dragon burns through (72 frames, 24 fps)
NBURN = 48            # 2.0 s at 24 fps: no prelude - the paper starts burning on the first frame


def breach_field():
    """the same distance field stone_breach() uses, in artifact space"""
    x0, y0, x1, y1 = (SP.BREACH[0] + TB.O[0], SP.BREACH[1] + TB.O[1], SP.BREACH[2] + TB.O[0], SP.BREACH[3] + TB.O[1])
    yy, xx = np.mgrid[0:TB.CH, 0:TB.CW]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    n = TB.value_noise(TB.CW, TB.CH, 6, 9)
    return np.maximum(np.abs(xx - cx) / ((x1 - x0) / 2), np.abs(yy - cy) / ((y1 - y0) / 2)) + (n - 0.5) * 0.18


Q0 = 0.74                      # the card hides the burn up to about here, so the visible fire starts at once


def burn_q(f):
    tt = min(1.0, f / 28.0)
    return Q0 + (1.0 - Q0) * (1 - (1 - tt) ** 1.6)


def burn_frame(f, D):
    # the card is already in place; the paper under it burns outward from the first frame
    q = burn_q(f)
    burning = q < 0.995
    glow = 1 if f < 12 else (2 if f < 24 else 3)
    burn = {'q': q, 'fire': burning, 'glow': glow, 't': f}
    cv, T = SP.choice(burn=burn)
    # ash and sparks lifting off the visible part of the front
    cx0, cy0, cx1, cy1 = 406 + TB.O[0], 56 + TB.O[1], 526 + TB.O[0], 238 + TB.O[1]
    yy_, xx_ = np.mgrid[0:TB.CH, 0:TB.CW]
    under_card = (xx_ >= cx0) & (xx_ < cx1) & (yy_ >= cy0) & (yy_ < cy1)
    for b in range(max(0, f - 14), f + 1):
        qb = burn_q(b)
        if qb >= 0.995:
            continue
        front = (D >= qb) & (D < qb + 0.03) & ~under_card
        ys, xs = np.where(front)
        if not len(ys):
            continue
        rng = np.random.default_rng(500 + b)
        for i in rng.choice(len(ys), min(5, len(ys)), replace=False):
            age = f - b
            x = xs[i] + np.sin(age * 0.6 + i) * 1.5 + rng.uniform(-0.5, 0.5) * age
            y = ys[i] - age * 1.4
            col = (P['gold_hi'] if age < 3 else P['cin_hi'] if age < 6 else P['bg'][5] if age < 10 else P['bg'][3])
            if 0 <= int(y) < TB.CH and 0 <= int(x) < TB.CW and not under_card[int(y), int(x)]:
                cv.img[int(y), int(x)] = col
    return TB.render(cv, T)


def burn_anim():
    D = breach_field()
    frames = [burn_frame(f, D) for f in range(NBURN)]
    save_anim(frames, 'scroll_choice_burn_showcase', ROOT)
    return frames


BKEYS = [(0, 'бумага сразу вспыхивает у краёв карточки'), (6, 'фронт расходится'), (12, 'камень проступает'),
         (20, 'трещины наливаются киноварью'), (30, 'фронт гаснет, угольки'), (47, 'тлеет, итог')]


UKEYS = [(2, 'свиток свёрнут'), (10, 'валики расходятся'), (18, 'пергамент раскатывается'), (28, 'раскрыт'),
         (32, 'падают закладки'), (71, 'готов')]


def keyframes_sheet(path):
    ims = [Image.open(os.path.join(ROOT, 'frames_branding_stamp_showcase', 'f%03d.png' % i)).convert('RGB') for i, _ in KEYS]
    th = [im.resize((im.width * 2 // 3, im.height * 2 // 3), Image.NEAREST) for im in ims]
    uims = [Image.open(os.path.join(ROOT, 'frames_scroll_unroll_showcase', 'f%03d.png' % i)).convert('RGB') for i, _ in UKEYS]
    uth = [im.resize((im.width // 3, im.height // 3), Image.NEAREST) for im in uims]
    pad, gap, cap = 28, 16, 40
    cols = 4
    W = pad * 2 + max(cols * th[0].width + (cols - 1) * gap, 3 * uth[0].width + 2 * gap)
    bims = [Image.open(os.path.join(ROOT, 'frames_scroll_choice_burn_showcase', 'f%03d.png' % i)).convert('RGB')
            for i, _ in BKEYS]
    bth = [im.resize((im.width // 3, im.height // 3), Image.NEAREST) for im in bims]
    H = 130 + 3 * (th[0].height + cap) + 2 * (70 + 2 * (uth[0].height + cap)) + pad
    sh = Image.new('RGB', (W, H), SHEET_BG)
    d = ImageDraw.Draw(sh)
    d.text((pad, 26), 'СВИТОК ВОИНА · v6 — ключевые кадры', font=font('palab.ttf', 40), fill=rgb(P['gold_hi']))
    d.text((pad, 78), '24 fps · клеймение 84 кадра · раскрытие свитка 72 · прогорание 48 (кадры уменьшены)',
           font=font('pala.ttf', 22), fill=TEXT)
    y0 = 124
    for j, im in enumerate(th):
        x = pad + (j % cols) * (im.width + gap)
        y = y0 + (j // cols) * (im.height + cap)
        sh.paste(im, (x, y))
        i, note = KEYS[j]
        d.text((x, y + im.height + 8), 'кадр %d · %.2f с · %s' % (i, i / FPS, note), font=font('pala.ttf', 19), fill=TEXT)
    y0 += 3 * (th[0].height + cap) + 20
    d.text((pad, y0), 'scroll_unroll_showcase — раскрытие свитка', font=font('palab.ttf', 26), fill=rgb(P['gold']))
    y0 += 44
    for j, im in enumerate(uth):
        x = pad + (j % 3) * (im.width + gap)
        y = y0 + (j // 3) * (im.height + cap)
        sh.paste(im, (x, y))
        i, note = UKEYS[j]
        d.text((x, y + im.height + 8), 'кадр %d · %.2f с · %s' % (i, i / FPS, note), font=font('pala.ttf', 19), fill=TEXT)
    y0 += 2 * (uth[0].height + cap) + 20
    d.text((pad, y0), 'scroll_choice_burn_showcase — Дракон прожигает свиток', font=font('palab.ttf', 26),
           fill=rgb(P['cin_hi']))
    y0 += 44
    for j, im in enumerate(bth):
        x = pad + (j % 3) * (im.width + gap)
        y = y0 + (j // 3) * (im.height + cap)
        sh.paste(im, (x, y))
        i, note = BKEYS[j]
        d.text((x, y + im.height + 8), 'кадр %d · %.2f с · %s' % (i, i / FPS, note), font=font('pala.ttf', 19), fill=TEXT)
    sh.save(path)


# ------------------------------------------------------------------ export
def save(im, *parts):
    p = os.path.join(EXP, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    im.save(p)
    return p


def layer_from_canvas_region(cv, box, key):
    x0, y0, x1, y1 = box
    sub = cv.img[y0:y1, x0:x1]
    a = ~(sub == A(key, np.uint8)).all(-1)
    out = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    out[..., :3] = sub
    out[..., 3] = a * 255
    return Image.fromarray(out, 'RGBA')


def export():
    KEY = (255, 0, 255)
    # --- scroll silhouette parts
    cv = Canvas(TB.CW, TB.CH)
    cv.img[:] = KEY
    TB.roller(cv, 8, 34, 14, TB.CH - 14)
    TB.knob(cv, 21, 13, up=True)
    TB.knob(cv, 21, TB.CH - 14, up=False)
    save(layer_from_canvas_region(cv, (0, 0, 44, TB.CH), KEY), 'scroll', 'roller_left_with_knobs_44x384.png')
    save(layer_from_canvas_region(cv, (0, 30, 44, 62), KEY), 'scroll', 'roller_tile_44x32.png')
    cv2 = Canvas(44, 18)
    cv2.img[:] = KEY
    TB.knob(cv2, 21, 16, up=True)
    save(layer_from_canvas_region(cv2, (0, 0, 44, 18), KEY), 'scroll', 'knob_top_44x18.png')
    cv3 = Canvas(44, 18)
    cv3.img[:] = KEY
    TB.knob(cv3, 21, 1, up=False)
    save(layer_from_canvas_region(cv3, (0, 0, 44, 18), KEY), 'scroll', 'knob_bottom_44x18.png')
    # ragged paper edges (top / bottom strips) and the full blank paper
    m, top, bot = TB.paper_mask(3)
    pc = Canvas(TB.CW, TB.CH)
    pc.img[:] = KEY
    full = np.zeros((TB.CH, TB.CW, 3), np.uint8)
    full[:] = P['bg'][2]
    pg = TB.page('sword')
    full[TB.O[1]:TB.O[1] + TB.PH, TB.O[0]:TB.O[0] + TB.PW] = pg.img
    pc.img[m] = full[m]
    TB.scorch(pc, m, top, bot, [(150, 'top', 10), (520, 'top', 7), (90, 'bot', 9), (390, 'bot', 12)], 5)
    save(layer_from_canvas_region(pc, (26, 10, 574, 34), KEY), 'scroll', 'paper_edge_top_548x24.png')
    save(layer_from_canvas_region(pc, (26, TB.CH - 34, 574, TB.CH - 10), KEY), 'scroll', 'paper_edge_bottom_548x24.png')
    save(layer_from_canvas_region(pc, (0, 0, TB.CW, TB.CH), KEY), 'scroll', 'paper_full_sword_600x384.png')
    for th_name in S5.THEMES:
        pg = TB.page(th_name)
        save(pg.pil(1), 'scroll', 'page_%s_540x336.png' % th_name)
    # bookmark tabs (active / inactive)
    for k, on in ((0, True), (1, False)):
        tc = Canvas(TB.CW, TB.CH)
        tc.img[:] = KEY
        tt = []
        TB.tabs(tc, 0 if on else -1, tt, np.full(TB.CW, 22))
        lab, x0, x1 = TB.TABS[0]
        save(layer_from_canvas_region(tc, (x0, 0, x1, 30), KEY), 'scroll', 'tab_%s_116x30.png' % ('active' if on else 'idle'))
    # cords with wax
    cc = Canvas(20, 26)
    cc.img[:] = KEY
    TB.cords.__globals__  # noqa
    for dx in (-1, 1):
        pts = [A([10 + dx, 1]), A([10 + dx * 2 + 1, 5]), A([10 + dx, 9]), A([10 + dx * 0.5, 11])]
        mm = cc.mask(sweep(pts, [1.2] * 4, 6, (False, False)), 0.4)
        cc.put(mm, P['cin'])
        cc.put(mm & ~shift(mm, -1, 0), P['cin_hi'])
    from tablet import wax
    wax(cc, 10, 16, 5.2, 'intact')
    save(layer_from_canvas_region(cc, (0, 0, 20, 26), KEY), 'scroll', 'cord_with_wax_20x26.png')
    # the Dragon's stone breach (on its own)
    bc = Canvas(TB.CW, TB.CH)
    bc.img[:] = KEY
    TB.stone_breach(bc, (431, 88, 575, 262))
    save(layer_from_canvas_region(bc, (412, 66, 594, 284), KEY), 'scroll', 'dragon_stone_breach_182x218.png')
    # --- branded slots: 4 schools x 3 tiers (+ unbranded) and corner stamps
    for sch in SL.SCHOOLS:
        for tier in (1, 2, 3):
            save(SL.slot(sch, tier).rgba(), 'slots', '%s' % sch, 'slot_%s_t%d.png' % (sch, tier))
            save(SL.slot(sch, tier, with_stamp=False).rgba(), 'slots', '%s' % sch, 'slot_%s_t%d_nostamp.png' % (sch, tier))
    save(SL.slot(None, 0).rgba(), 'slots', 'slot_unbranded.png')
    for tier in (1, 2, 3):
        L = Layer(9, 9)
        SL.stamp(L, 1, 1, tier)
        save(L.rgba(), 'slots', 'stamps', 'corner_stamp_t%d_9x9.png' % tier)
    # --- the falling brand + spark sprites
    old = os.path.join(EXP, 'stamp', 'brand_stamp_tool_44x62.png')
    if os.path.exists(old):
        os.remove(old)
    for th_ in (0, -16, -32, -2, 28, 58, 82, 90, 80, 88):
        hc = Canvas(120, 160)
        hc.img[:] = KEY
        cov = HM.draw(hc, (60, 120), th_)
        ys, xs = np.where(cov)
        box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        tag = ('m%02d' % -th_) if th_ < 0 else ('%02d' % th_)
        save(layer_from_canvas_region(hc, box, KEY), 'stamp', 'hammer', 'hammer_theta_%s.png' % tag)
    for k in range(3):
        L = Layer(72, 40)
        sparks_ring(L, (36, 36), 18 + 4 * k, 26 + 7 * k, 16, 40 + k, cols=[P['cin_hi'], P['gold_hi'], P['cin']])
        save(L.rgba(), 'stamp', 'impact_sparks_%d_72x40.png' % k)
    for k in range(0, 9, 2):
        L = Layer(90, 30)
        smoke(L, 45, 26, k)
        save(L.rgba(), 'stamp', 'ink_smoke_age%d_90x30.png' % k)
    # --- medallions of the 7 titles (earned state) for the chronicle ladder
    for i, nm in enumerate(['novice', 'apprentice', 'master', 'saint', 'king', 'emperor', 'god']):
        for stt in ('earned', 'trial', 'sealed'):
            r = 17 if i == 6 else 13
            sz = 2 * r + 20
            mc = Canvas(sz, sz)
            mc.img[:] = KEY
            TB.medal(mc, i, sz // 2, sz // 2, r, stt)
            save(layer_from_canvas_region(mc, (0, 0, sz, sz), KEY), 'titles', 'title_%d_%s_%s.png' % (i + 1, nm, stt))
    with open(os.path.join(EXP, 'README.md'), 'w', encoding='utf8') as f:
        f.write(README)


README = """# Warrior UI · v6 final export (1x, smoked parchment)

**Where everything lives (final set for the developer):**
- combat HUD of the four schools -> `../../v5_remaining_ui/export_1x/hud/` (+ its README for fills and timings)
- the four school ornaments (meander / seigaiha / chipped diamonds / dragon iron) -> `../../v5_remaining_ui/export_1x/frames/`
- the cutscene "Sword of Light" -> `../../v4_anim/cutscene/` (gif/mp4/webp + frames)
- the window as a scroll-tablet and the branded accessory slots -> **this folder**

All UI animations run at 24 fps (the cutscene stays at 12). All sprites are 1 art px = 1 texture px, drawn point-sampled at whole scales only (windows x3 in the mocks, slots x2
in the inventory = 52 px, x4 on the review sheets). No filtering, rotation or fractional scale.

Game design this set supports (final): no technique tree. Progress = a straight ladder of 7 titles earned by combat
trials (double seal - boss + school trial - up to King) and Relic Branding. Dragon God (+1) is open from the start
("Запретный путь · Открыт с начала · Клятва навсегда"). One oath per character, the school can't be changed.

## scroll/  the scroll-tablet silhouette
- `roller_left_with_knobs_44x384.png` full roller with both forged finials (mirror it for the right side);
  `roller_tile_44x32.png` a repeatable middle piece (gold bands sit at fixed places in the full roller -
  for other heights rebuild from tile + `knob_top_44x18.png` / `knob_bottom_44x18.png`).
- `paper_edge_top_548x24.png`, `paper_edge_bottom_548x24.png` ragged, aged edges with burnt patches;
  `paper_full_sword_600x384.png` the whole sheet as used in the mocks (page at x=30, y=24).
- `page_<school>_540x336.png` the parchment page with that school's ornament border (sword, water, north, dragon).
- `tab_active_116x30.png`, `tab_idle_116x30.png` the bookmark ribbons. Their labels are game text:
  "ХРОНИКА ПУТИ" and "КЛЕЙМЕНИЕ РЕЛИКВИЙ" (gold #e6c77e on active, #be a073 on idle). In the mocks they sit at
  x 70-186 and 196-352 of the 600 px sheet.
- `cord_with_wax_20x26.png` cinnabar cords hanging from the bottom edge (x 132 and 468).
- `dragon_stone_breach_182x218.png` cracked stone slab with smouldering cinnabar showing through burnt paper; it sits
  behind the Dragon card on the 3 + 1 choice spread (page box 401,64 - 545,238; the burnt rim
  reaches about 24 px further out). The heading "ЧЕТВЁРТЫЙ ПУТЬ" sits above it at page y = 40.

## titles/  the ladder of 7 titles
`title_<n>_<name>_<state>.png`, states: `earned` (full colour), `trial` (half-carved, dashed cinnabar ring - the
title being tried for), `sealed` (dark). r = 13 (God r = 17). Names: Новичок, Ученик, Мастер, Святой, Король,
Император, Бог. The current title gets a soft gold halo in the mock (drawn by code, 4-8 px outside the medal).

## slots/  branded accessory slots (26x26; in game x2 = the 52 px inventory slot)
- `<school>/slot_<school>_t1|t2|t3.png` with the corner stamp, `_nostamp` without it; `slot_unbranded.png`.
- The item icon is never redrawn: draw the vanilla item sprite on top, centred.
- sword: umber with a thin diagonal gold cut (quiet behind the item) and sharp corner serifs;
  water: ink with a quiet Hokusai crest on the bottom edge; north: diagonal split, faint chipped diamonds,
  stitched gold frame; dragon: dark stone, cinnabar cracks in the frame (more and hotter per tier).
- `stamps/corner_stamp_t1|t2|t3_9x9.png` the 7x7 stamp with its 1 px surround: I gold diamond mark, II gold seal
  with a cinnabar heart, III burning cinnabar seal. It sits at slot (17,17).

## stamp/  the branding animation pieces
- `hammer/hammer_theta_<angle>.png` the brand hammer, re-drawn (not rotated) for each phase of its swing. It is a
  small 3D model (`../src/hammer.py`) seen from above with a slight southward tilt: ink-lacquered head with gilt
  bevels and meander bands, gold back cap with the school's mark, cinnabar seal face on the striking end, handle
  wrapped like a katana grip. theta 0 = upright, head towards the viewer; m16/m32 = wound back (the seal face turns
  to the viewer); 28/58/82 = falling forward; 90 = the seal face flat on the slot; 80/88 = recoil.
  Anchor: the slot centre is at (60,120) of the 120x160 canvas the sprites were cut from; each file is cropped to
  its bounding box, so place them by the table below or re-run hammer.py.
- `impact_sparks_0..2_72x40.png` the impact frames; `ink_smoke_age0..8_90x30.png` the ink puff over time.
- timing of `branding_stamp_showcase.*` (24 fps, 84 frames): select a plain relic 12, button down 22-25, the hammer
  drops in upright 26-31, winds back 32-41 (to -32), holds 42-44, falls 45-49 (-24, -2, 28, 58, 82; ghosts of the
  sweep on 47-49), strikes 50 (2 px shake 50-53, sparks 50-54, smoke 50-72), the slot is rebranded from 53, recoil
  56-58 (80, 88, 86), lifts back upright 59-68, leaves 69-74, the new stamp glints 70-77.
- `scroll_choice_burn_showcase.*` (24 fps, 48 frames): the 3 + 1 choice with the Dragon card already in place; the
  paper under it is burning from the first frame - the front (ragged cinnabar-gold, ash and sparks lifting off it)
  spreads from just inside the card's edges to the final breach over frames 0-28 (ease-out); the cracked slab shows
  through and its cracks heat up (cinnabar low -> mid -> hot at 12 and 24); then it smoulders - final state = the
  static mock. No prelude, no falling card.
- `scroll_unroll_showcase.*` (24 fps, 72 frames): rollers closed at the centre 0-3, roll apart 4-27 (ease-out, paper
  shaded 3 px where it curls into each roller), settle 28-31, tabs drop and cords appear 30-34, hold.

## palette
Same smoked-parchment palette as v5: `../../v5_remaining_ui/export_1x/palette.json`.

Generators: `../src/` (tablet.py, slots.py, spreads.py, build6.py); they import the approved v3/v4/v5 code read-only.
"""


if __name__ == '__main__':
    only = 'export' in sys.argv
    if 'burn' in sys.argv:
        burn_anim()
        keyframes_sheet(os.path.join(ROOT, 'v6_keyframes_sheet.png'))
        with open(os.path.join(EXP, 'README.md'), 'w', encoding='utf8') as f:
            f.write(README)
        sys.exit(0)
    if not only:
        cv, T = SP.chronicle()
        TB.sheet(TB.render(cv, T), os.path.join(ROOT, 'scroll_path_chronicle.png'), 'СВИТОК ВОИНА · ХРОНИКА ПУТИ',
                 'Стиль Бога Меча · титул Святой · лестница 7 титулов через испытания, без дерева навыков')
        cv, T = SP.branding()
        TB.sheet(TB.render(cv, T), os.path.join(ROOT, 'scroll_relic_branding.png'), 'СВИТОК ВОИНА · КЛЕЙМЕНИЕ РЕЛИКВИЙ',
                 'главный экран билда: реликвии игрока, наковальня клейма, клейма школы, закалка I · II · III')
        cv, T = SP.choice()
        TB.sheet(TB.render(cv, T), os.path.join(ROOT, 'scroll_choice_3plus1.png'), 'СВИТОК ВОИНА · ВЫБОР ПУТИ 3 + 1',
                 'окно выбора в силуэте свитка-скрижали · Дракон прорывает обгоревшую бумагу каменной плитой · открыт с начала')
        SL.sheet(os.path.join(ROOT, 'branded_slots_4schools.png'))
        stamp_anim()
        unroll_anim()
        burn_anim()
    export()
    keyframes_sheet(os.path.join(ROOT, 'v6_keyframes_sheet.png'))
    print('done')
