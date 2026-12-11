"""The two spreads of the scroll-tablet ('Хроника пути', 'Клеймение реликвий') and the 3 + 1 choice laid into it."""
import os
import sys
import numpy as np
from PIL import Image
import tablet as TB
from tablet import (Canvas, Layer, P, A, TEXT, WHITE_HOT, rgb, sweep, dither, shift, erode, dilate, ellipse, poly,
                    glyph, wax, star, sparks_ring, stroke, put_px, t, S5, UI, E, hx)
import slots as SL

DIM = A([120, 98, 66], np.uint8)


def ink_plate(cv, x0, y0, x1, y1, edge=None):
    cv.img[y0:y1, x0:x1] = P['ink']
    UI.rect(cv, x0, y0, x1, y1, edge if edge is not None else P['gold_lo'])


def section_head(cv, T, x0, x1, y, text, col=None):
    cv.img[y + 6, x0:x1] = P['gold_dk']
    cv.img[y + 6, x0:x1:3] = P['gold_lo']
    t(T, x0, y, text, 'h', col if col is not None else P['gold'], 'lm')


def groove_h(cv, x0, x1, y, fill_to=None, part_to=None):
    cv.img[y - 1:y + 2, x0:x1] = P['gold_dk']
    cv.img[y, x0:x1] = P['ink']
    if fill_to is not None and fill_to > x0:
        cv.img[y - 1:y + 2, x0:fill_to] = P['gold_lo']
        cv.img[y, x0:fill_to] = P['gold']
        cv.img[y - 1, x0:fill_to] = P['gold_hi']
    if part_to is not None and fill_to is not None and part_to > fill_to:
        cv.img[y, fill_to:part_to:2] = P['cin']


def oath_header(cv, T, th, title, rank_i, rank_name):
    S5.plaque_box(cv, th, 150, 20, 390, 48, hi=True)
    S5.emblem(cv, th, 168, 34)
    t(T, 280, 34, title, 'title', P['cin_hi'] if th['dark'] else P['gold_hi'], 'mm')
    wax(cv, 30, 34, 6.0, 'intact')
    t(T, 40, 30, 'КЛЯТВА ДАНА', 'label', P['gold'])
    t(T, 40, 39, 'один раз и навсегда', 'tiny', TEXT)
    TB.MEDALS[rank_i](cv, P, 412, 34, 11)
    t(T, 428, 30, 'ТИТУЛ', 'tiny', TEXT)
    t(T, 428, 39, rank_name, 'label', P['gold_hi'])


# =================================================================== spread 1: chronicle of the path
TECHS = [('blade', 'Обнажение', 'I · Новичок', 'open', False),
         ('wind', 'Шаг ветра', 'II · Ученик', 'open', False),
         ('cross', 'Второй взмах', 'III · Мастер', 'open', False),
         ('sheath', 'Беззвучный выпад', 'IV · Святой', 'open', True),
         ('eye', 'Глаз клинка', 'V · Король', 'sealed', False),
         ('wind', 'Тысяча шагов', 'VI · Император', 'sealed', False),
         ('sun', 'Меч Света', 'VII · Бог', 'sealed', True)]


def boss_glyph(cv, cx, cy):
    """a carnivorous jungle bulb: the boss of the trial, drawn as an ink-and-cinnabar emblem"""
    for a in np.linspace(0, 2 * np.pi, 8, endpoint=False):
        u = A([np.cos(a), np.sin(a)])
        stroke(cv, [A([cx, cy]) + u * 5, A([cx, cy]) + u * 9], [2.2, 0.2], P['gold_lo'])
    m = cv.mask(ellipse((cx, cy), 6, 6))
    cv.put(m, P['cin'])
    cv.put(m & ~shift(m, -1, -1), P['cin_hi'])
    mouth = cv.mask(ellipse((cx + 1, cy + 1), 3.2, 2.2))
    cv.put(mouth, P['ink'])
    for dx in (-1.5, 0.5, 2.5):
        put_px(cv, cx + dx, cy, P['bone'])


def padlock(cv, x, y, open_=False):
    body = np.zeros((cv.H, cv.W), bool)
    body[y + 4:y + 10, x:x + 8] = True
    cv.put(body, P['gold'])
    cv.put(body & ~shift(body, -1, -1), P['gold_hi'])
    cv.put(body & ~shift(body, 1, 1), P['gold_lo'])
    shackle = cv.mask(sweep([A([x + 1.5, y + 4.5]), A([x + 1.5, y + 1]), A([x + 4, y - 0.5]), A([x + 6.5, y + 1]),
                             A([x + 6.5, y + (4.5 if not open_ else 2)])], [1.4] * 5, 4, (False, False)), 0.4)
    cv.put(shackle, P['gold'])
    put_px(cv, x + 4, y + 6, P['ink'])
    put_px(cv, x + 4, y + 7, P['ink'])


def seal_disc(cv, cx, cy, r, inner_col=None):
    yy, xx = np.mgrid[0:cv.H, 0:cv.W]
    d = np.sqrt((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2)
    cv.put(d < r, P['gold'])
    cv.put((d < r) & (d >= r - 1) & (yy < cy), P['gold_hi'])
    cv.put(d < r - 2, inner_col if inner_col is not None else P['ink'])


def chronicle(theme='sword', rollers=True, extras=True):
    th = S5.THEMES[theme]
    pg = TB.page(theme)
    T = []
    oath_header(pg, T, th, th['title'], 3, 'СВЯТОЙ')
    # ---- the ladder of seven titles
    xs = [int(x) for x in np.linspace(56, 484, 7)]
    ly = 76
    groove_h(pg, xs[0], xs[6], ly, fill_to=xs[3], part_to=xs[3] + int((xs[4] - xs[3]) * 0.6))
    states = ['earned'] * 3 + ['current', 'trial', 'sealed', 'sealed']
    for i, x in enumerate(xs):
        TB.medal(pg, i, x, ly, 17 if i == 6 else 13, states[i])
        col = P['gold_hi'] if states[i] == 'current' else (P['gold'] if states[i] == 'earned' else
                                                            (P['cin_hi'] if states[i] == 'trial' else DIM))
        t(T, x, ly + 24, TB.TITLES[i], 'label', col, 'mm')
        t(T, x, ly + 33, ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII'][i], 'tiny', TEXT if i < 5 else DIM, 'mm')
    # ---- the trial of the next title (double seal up to King)
    bx0, bx1, by0 = 20, 262, 122
    section_head(pg, T, bx0 + 4, bx1, by0 + 4, 'ИСПЫТАНИЕ ТИТУЛА «КОРОЛЬ»')
    t(T, bx0 + 4, by0 + 16, 'двойная печать: нужны обе', 'small', TEXT)
    ink_plate(pg, bx0, by0 + 24, bx1, by0 + 66)
    seal_disc(pg, bx0 + 20, by0 + 45, 15)
    boss_glyph(pg, bx0 + 20, by0 + 45)
    t(T, bx0 + 42, by0 + 38, 'ПОВЕРГНУТЬ: ПЛАНТЕРА', 'card', P['gold_hi'])
    t(T, bx0 + 42, by0 + 51, 'печать босса · ещё не сломлена', 'small', TEXT)
    padlock(pg, bx1 - 18, by0 + 38)
    ink_plate(pg, bx0, by0 + 72, bx1, by0 + 120)
    seal_disc(pg, bx0 + 20, by0 + 94, 15)
    glyph(pg, 'sun', (bx0 + 20, by0 + 94), P['gold_hi'], 0.95)
    t(T, bx0 + 42, by0 + 85, 'РАССЕЧЬ ВРАГОВ МЕЧОМ СВЕТА', 'card', P['gold_hi'])
    gx0, gx1, gy = bx0 + 42, bx1 - 40, by0 + 102
    pg.img[gy - 3:gy + 4, gx0:gx1] = P['gold_dk']
    pg.img[gy - 2:gy + 3, gx0 + 1:gx1 - 1] = P['ink']
    fx = gx0 + 1 + int((gx1 - gx0 - 2) * 12 / 20)
    pg.img[gy - 2:gy + 3, gx0 + 1:fx] = P['gold_lo']
    pg.img[gy - 2, gx0 + 1:fx] = P['gold_hi']
    pg.img[gy - 1:gy + 1, gx0 + 1:fx] = P['gold']
    for k in range(1, 20):
        x = gx0 + 1 + int((gx1 - gx0 - 2) * k / 20)
        pg.img[gy + 2, x] = P['gold_dk'] if x > fx else P['gold_lo']
    t(T, gx1 + 4, gy, '12 / 20', 'label', P['gold_hi'])
    t(T, bx0 + 4, by0 + 132, 'Титул «Король» откроет 4-е клеймо', 'small', TEXT)
    t(T, bx0 + 4, by0 + 143, 'и закалку реликвий до ступени III.', 'small', TEXT)
    # ---- techniques the title has opened (a plain list, no tree)
    rx0, rx1 = 276, 520
    section_head(pg, T, rx0 + 4, rx1, by0 + 4, 'ОТКРЫТЫЕ ПРИЁМЫ ШКОЛЫ')
    t(T, rx0 + 4, by0 + 16, 'каждый титул открывает свой приём', 'small', TEXT)
    for k, (g, name, tier, st, key) in enumerate(TECHS):
        y = by0 + 26 + k * 22
        open_ = st == 'open'
        pg.img[y:y + 19, rx0:rx1] = P['ink'] if open_ else P['bg'][1]
        UI.rect(pg, rx0, y, rx1, y + 19, P['gold_lo'] if open_ else P['gold_dk'])
        if key:
            UI.rect(pg, rx0 - 1, y - 1, rx1 + 1, y + 20, P['gold'] if open_ else P['gold_dk'])
        seal_disc(pg, rx0 + 11, y + 9.5, 8.5, None if open_ else P['bg'][0])
        glyph(pg, g, (rx0 + 11, y + 9.5), P['gold_hi'] if open_ else P['bg'][3], 0.62)
        if not open_:
            wax(pg, rx0 + 17, y + 15, 3.6, 'intact')
        t(T, rx0 + 25, y + 7, name.upper() if open_ else name, 'card' if open_ else 'small',
          P['gold_hi'] if open_ else DIM)
        t(T, rx0 + 25, y + 15, tier + (' · ключевой приём' if key else ''), 'tiny', TEXT if open_ else DIM)
        if key and open_:
            bx = rx1 - 62
            pg.img[y + 3:y + 16, bx:rx1 - 4] = P['ink']
            UI.rect(pg, bx, y + 3, rx1 - 4, y + 16, P['cin'])
            UI.rect(pg, bx + 1, y + 4, rx1 - 5, y + 15, P['gold_lo'])
            tri = pg.mask(poly([(bx + 5, y + 6), (bx + 5, y + 13), (bx + 10, y + 9.5)]))
            pg.put(tri, P['cin_hi'])
            t(T, bx + 13, y + 9.5, 'КАТСЦЕНА', 'tiny', P['gold_hi'])
        elif not open_:
            t(T, rx1 - 6, y + 9.5, 'запечатано', 'tiny', DIM, 'rm')
    t(T, 270, 312, 'Клятва школе даётся один раз на персонажа · сменить школу нельзя', 'tiny', TEXT, 'mm')
    return TB.artifact(pg, T, 0, theme, rollers=rollers, extras=extras)


# =================================================================== spread 2: relic branding
BRANDS = [('sheath', 'Быстрый выхват', ['Первый удар после смены оружия', 'или рывка наносится мгновенно',
                                         'и с +25% к урону.']),
          ('dash', 'Длинный росчерк', ['Росчерк клинка тянется дальше:', '+30% к дальности взмаха,',
                                        'след режет второй раз.']),
          ('crescent', 'Киноварный шов', ['Разрез оставляет на враге шов:', 'через 1 с он вспыхивает',
                                           'и наносит 40% урона удара.']),
          ('wind', 'Шаг после ножен', ['Вложив клинок, мечник делает', 'короткий шаг-уклон и 0,5 с',
                                        'неуязвим к контактному урону.']),
          ('cross', 'Ответный срез', ['Полученный удар заряжает', 'следующий взмах: он бьёт',
                                       'дважды крест-накрест.'])]

EQUIP = [(SL.BOOTS, 'Сапоги скорохода', 2, 'sheath'), (SL.SHIELD, 'Щит стража', 1, 'cross'),
         (SL.EMBLEM, 'Эмблема воина', 3, 'crescent'), (SL.RING, 'Кольцо искр', 0, None),
         (SL.BOOTS, 'Сапоги ловкача', 0, None), (SL.SHIELD, 'Кованый щит', 0, None)]


def blit(cv, L, x, y, scale=1):
    if scale != 1:
        big = Layer(L.W * scale, L.H * scale)
        big.img = np.repeat(np.repeat(L.img, scale, 0), scale, 1)
        big.a = np.repeat(np.repeat(L.a, scale, 0), scale, 1)
        L = big
    sub = cv.img[y:y + L.H, x:x + L.W]
    sub[L.a] = L.img[L.a]


def branding(theme='sword', st=None):
    """st: sel (equip index), brand (index), pressed, stamped (dict idx->tier), stamp_y (None or offset), impact k,
    counter"""
    st = st or {}
    th = S5.THEMES[theme]
    pg = TB.page(theme)
    T = []
    oath_header(pg, T, th, th['title'], 3, 'СВЯТОЙ')
    sel = st.get('sel', 0)
    equip = [list(e) for e in EQUIP]
    for i_, tier in st.get('stamped', {}).items():
        equip[i_][2] = tier
        equip[i_][3] = 'sheath'
    # ---- left: the six equipped accessories
    x0 = 22
    section_head(pg, T, x0, 132, 58, 'РЕЛИКВИИ')
    for k, (item, name, tier, brand) in enumerate(equip):
        y = 72 + k * 36
        L = SL.with_item(SL.slot(theme, tier) if tier else SL.slot(None, 0), item)
        blit(pg, L, x0, y)
        if k == sel:
            pg.img[y - 2, x0 - 2:x0 + 28] = P['gold_hi']
            pg.img[y + 27, x0 - 2:x0 + 28] = P['gold_hi']
            pg.img[y - 2:y + 28, x0 - 2] = P['gold_hi']
            pg.img[y - 2:y + 28, x0 + 27] = P['gold_hi']
            pg.img[y + 8:y + 18, x0 + 30] = P['gold_hi']
            pg.img[y + 10:y + 16, x0 + 31] = P['gold_hi']
            pg.img[y + 12:y + 14, x0 + 32] = P['gold_hi']
        t(T, x0 + 36, y + 9, name, 'small', P['gold_hi'] if k == sel else TEXT)
        t(T, x0 + 36, y + 18, ('клеймо ' + ['', 'I', 'II', 'III'][tier]) if tier else 'без клейма', 'tiny',
          P['cin_hi'] if tier == 3 else (P['gold'] if tier else DIM))
    n_br = sum(1 for e in equip if e[2])
    t(T, x0, 296, 'КЛЕЙМ: %d / 4' % st.get('counter', n_br), 'card', P['gold_hi'])
    t(T, x0, 306, 'лимит растёт с титулом', 'tiny', TEXT)
    # ---- centre: the stone dais with the chosen relic
    cx0, cx1, cy0, cy1 = 152, 316, 58, 230
    pg.img[cy0:cy1, cx0:cx1] = TB.STONE[1]
    tex = Canvas(cx1 - cx0, cy1 - cy0)
    from tablet import quantize, value_noise
    tex.img = quantize(0.5 + (value_noise(cx1 - cx0, cy1 - cy0, 6, 31) - 0.5) * 0.6, TB.STONE[1:], band=0.5)
    pg.img[cy0:cy1, cx0:cx1] = tex.img
    UI.rect(pg, cx0, cy0, cx1, cy1, P['ink'])
    UI.rect(pg, cx0 + 1, cy0 + 1, cx1 - 1, cy1 - 1, P['gold_lo'])
    for (sx, sy) in ((cx0 + 3, cy0 + 3), (cx1 - 8, cy0 + 3), (cx0 + 3, cy1 - 8), (cx1 - 8, cy1 - 8)):
        pg.img[sy:sy + 5, sx:sx + 5] = P['gold_dk']
        pg.img[sy + 1:sy + 4, sx + 1:sx + 4] = P['gold_lo']
        pg.img[sy + 2, sx + 2] = P['gold_hi']
    t(T, (cx0 + cx1) / 2, cy0 + 12, 'НАКОВАЛЬНЯ КЛЕЙМА', 'label', P['gold'], 'mm')
    item, name, tier, brand = equip[sel]
    big = SL.with_item(SL.slot(theme, tier) if tier else SL.slot(None, 0), item)
    bx, by = int((cx0 + cx1) / 2 - SW2), cy0 + 26
    pg.img[by - 4:by + 56, bx - 4:bx + 56] = P['ink']
    UI.rect(pg, bx - 4, by - 4, bx + 56, by + 56, P['gold'])
    blit(pg, big, bx, by, 2)
    t(T, (cx0 + cx1) / 2, cy0 + 100, name.upper(), 'card', P['gold_hi'], 'mm')
    t(T, (cx0 + cx1) / 2, cy0 + 111, ('клеймо: ' + BRANDS[0][1] + ' · ' + ['', 'I', 'II', 'III'][tier]) if tier else
      'обычный аксессуар', 'small', P['gold'] if tier else TEXT, 'mm')
    # temper ladder I -> II -> III
    tx = [int((cx0 + cx1) / 2) - 34, int((cx0 + cx1) / 2), int((cx0 + cx1) / 2) + 34]
    pg.img[cy0 + 135, tx[0]:tx[2]] = P['gold_dk']
    for k, x in enumerate(tx):
        L = Layer(11, 11)
        SL.stamp(L, 2, 2, k + 1)
        if k + 1 > max(tier, 0):
            L.img[L.a] = (L.img[L.a] * 0.35).astype(np.uint8)
        blit(pg, L, x - 5, cy0 + 130)
        t(T, x, cy0 + 147, ['I', 'II', 'III'][k], 'tiny', P['gold_hi'] if k + 1 <= tier else DIM, 'mm')
    t(T, (cx0 + cx1) / 2, cy0 + 160, 'ступень закалки', 'tiny', TEXT, 'mm')
    # heavy button + compact transfer
    pressed = st.get('pressed', False)
    S5.button(pg, cx0, 246, cx0 + 104, 270, 'active', pressed=pressed, breath=2 if not pressed else 1)
    t(T, cx0 + 52, 258 + (1 if pressed else 0), 'ПРИЛОЖИТЬ ПЕЧАТЬ', 'label', P['gold_hi'], 'mm')
    pg.img[248:268, cx0 + 110:cx1 + 8] = P['ink']
    UI.double_frame(pg, P, cx0 + 110, 248, cx1 + 8, 268)
    t(T, (cx0 + 110 + cx1 + 8) / 2, 258, 'ПЕРЕНЕСТИ', 'label', P['gold'], 'mm')
    t(T, (cx0 + cx1) / 2, 280, 'перенос клейма на другой аксессуар — в 1 клик', 'tiny', TEXT, 'mm')
    # ---- right: brands of the school
    r0, r1 = 330, 520
    section_head(pg, T, r0, r1, 58, 'КЛЕЙМО ШКОЛЫ')
    cur = st.get('brand', 0)
    for k, (g, name, lines) in enumerate(BRANDS):
        cx = r0 + 18 + k * 38
        on = k == cur
        seal_disc(pg, cx, 88, 14 if on else 12)
        glyph(pg, g, (cx, 88), P['gold_hi'] if on else P['gold'], 0.8)
        if on:
            yy, xx = np.mgrid[0:pg.H, 0:pg.W]
            d = np.sqrt((xx + 0.5 - cx) ** 2 + (yy + 0.5 - 88) ** 2)
            pg.put((d >= 16) & (d < 17), P['cin_hi'])
            pg.put(dither((d >= 17) & (d < 19), 0.5), P['cin_lo'])
    g, name, lines = BRANDS[cur]
    ink_plate(pg, r0, 110, r1, 214)
    t(T, r0 + 8, 122, name.upper(), 'card', P['gold_hi'])
    t(T, r0 + 8, 133, 'клеймо Стиля Бога Меча', 'tiny', P['cin_hi'])
    for k, ln in enumerate(lines):
        t(T, r0 + 8, 148 + k * 11, ln, 'small', TEXT)
    t(T, r0 + 8, 186, 'I: +25%   II: +40%   III: +60% и киноварный след', 'tiny', P['gold'])
    t(T, r0 + 8, 198, 'закалка — печатями мастерства за испытания', 'tiny', TEXT)
    t(T, (r0 + r1) / 2, 236, 'все приёмы школы — в «Хронике пути»', 'tiny', DIM, 'mm')
    cv, T2 = TB.artifact(pg, T, 1, theme)
    return cv, T2


SW2 = 26   # half of the dais slot drawn x2


# =================================================================== the 3 + 1 choice in the new silhouette
def choice(card_dy=0, show_card=True, burn=None, label=True, title_shift=0):
    sys.path.insert(0, os.path.join(TB.ROOT, '..', 'v4_anim', 'ui'))
    import uianim as UA   # read-only: the approved window pieces
    th = S5.THEMES['sword']
    pg = TB.page('sword')
    T = []
    S5.plaque_box(pg, th, WW2 - 96, 20, WW2 + 96, 44)
    t(T, WW2, 32, 'ВЫБОР ПУТИ  ·  3 + 1', 'title', P['gold_hi'], 'mm')
    t(T, 22, 50, 'ТРИ ЧЕЛОВЕЧЕСКИЕ ШКОЛЫ', 'label', P['gold'])
    if label:
        t(T, 414, 40, 'ЧЕТВЁРТЫЙ ПУТЬ', 'label', P['cin_hi'])
    for k in range(3):
        UA.card(pg, k, UA.icon(k, 0), focus=(k == 0))
        x0 = UA.CARD_X[k]
        name, motto, _ = UA.CARDS[k]
        t(T, x0 + 60, UA.CY0 + 127, name, 'card', P['gold_hi'] if k == 0 else P['gold'], 'mm')
        t(T, x0 + 60, UA.CY0 + 141, motto, 'small', TEXT, 'mm')
    # a compact title track: smaller medals sit lower, leaving room for the Dragon's burnt slab above
    ty = 284
    xs7 = np.linspace(46, 494, 7)
    pg.img[ty - 1:ty + 2, 46:494] = P['gold_lo']
    pg.img[ty - 1, 46:494] = P['gold']
    for i_, x in enumerate(xs7):
        x = int(x)
        if i_ in (0, 3, 4, 6):
            continue
        for dy in range(-3, 4):
            w = 3 - abs(dy)
            pg.img[ty + dy, x - w:x + w + 1] = P['gold_lo']
        pg.img[ty, x] = P['gold']
    UI.medal_novice(pg, P, int(xs7[0]), ty, 14)
    UI.medal_saint(pg, P, int(xs7[3]), ty, 14)
    UI.medal_king(pg, P, int(xs7[4]), ty, 14)
    UI.medal_god(pg, P, int(xs7[6]), ty, 16)
    t(T, WW2, 258, 'СЕМЬ ТИТУЛОВ ШКОЛЫ', 'label', P['gold'], 'mm')
    for i_, nm in ((0, 'НОВИЧОК'), (3, 'СВЯТОЙ'), (4, 'КОРОЛЬ'), (6, 'БОГ')):
        t(T, xs7[i_], 310, nm, 'card', P['cin_hi'] if i_ == 6 else P['gold'], 'mm')
    for i_, num in ((1, 'II'), (2, 'III'), (5, 'VI')):
        t(T, xs7[i_], 294, num, 'tiny', TEXT, 'mm')
    cv, T2 = TB.artifact(pg, T, 0, 'sword', breach=BREACH if (burn is None or burn.get('q', 1) > 0) else None,
                         breach_kw=burn)   # burnt rim shows under the card, clear of the label and the God medal
    # the Dragon card sits on the stone that broke through the burnt paper
    sub = Canvas(cv.W, cv.H)
    sub.img = cv.img.copy()
    ox, oy = TB.O
    tmp = Canvas(TB.PW, TB.PH)
    tmp.img[:] = 1
    if not show_card:
        return cv, T2
    UA.dragon_card(tmp, UA.icon(3, 0))
    m = ~(tmp.img == 1).all(-1)
    if card_dy:   # the card is still falling
        img = np.roll(tmp.img, card_dy, axis=0)
        m = np.roll(m, card_dy, axis=0)
        if card_dy < 0:
            m[card_dy:] = False
        else:
            m[:card_dy] = False
        tmp.img = img
    page = cv.img[oy:oy + TB.PH, ox:ox + TB.PW]
    page[m] = tmp.img[m]
    UA_D = (UA.DX0, UA.DY0, UA.DX1, UA.DY1)
    cx = (UA_D[0] + UA_D[2]) / 2 + ox
    for x, y, s_, fk, c in ((cx, UA_D[1] + 127 + oy, 'СТИЛЬ БОГА ДРАКОНА', 'card', P['cin_hi']),
                            (cx, UA_D[1] + 141 + oy, '+1 · Запретный путь', 'small', TEXT),
                            (cx, UA_D[1] + 152 + oy, 'Открыт с начала', 'tiny', P['gold_hi']),
                            (cx, UA_D[1] + 161 + oy, 'Клятва навсегда', 'tiny', P['cin_hi'])):
        if 0 < y + card_dy < TB.CH:
            T2.append((x, y + card_dy, s_, fk, c, 'mm', False))
    return cv, T2


WW2 = TB.PW // 2
BREACH = (401, 64, 545, 238)
