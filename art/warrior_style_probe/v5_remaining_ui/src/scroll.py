"""Part 1 - 'School scroll · technique tree' screen: static mock, school themes strip, carve showcase."""
import numpy as np
from PIL import Image, ImageDraw
from common import (Canvas, Xf, P, A, FPS, SHEET_BG, TEXT, WHITE_HOT, rgb, sweep, dither, shift, erode, dilate, font,
                    ellipse, glyph, node, groove, wax, star, sparks_ring, stroke, put_px, ROOT, save_anim)
import ui as UI
import scene as S
import emblems as E
import figures as F
from lib import render_figure

W, H = UI.WW, UI.WH            # same window as 'Выбор пути · 3 + 1': 540 x 336 art px
SC = 3
TIER_Y = {7: 76, 6: 110, 5: 144, 4: 178, 3: 212, 2: 246, 1: 280}
TIER_LABEL = {1: 'I · НОВИЧОК', 2: 'II', 3: 'III', 4: 'IV · СВЯТОЙ', 5: 'V · КОРОЛЬ', 6: 'VI', 7: 'VII · БОГ'}
CUR_TIER = 4

# the Sword school tree: id -> tier, x, glyph, state, key, name
NODES = {
    'n1': (1, 200, 'blade', 'learned', False, 'ОБНАЖЕНИЕ'),
    'n2a': (2, 165, 'wind', 'learned', False, 'ШАГ ВЕТРА'),
    'n2b': (2, 235, 'dash', 'learned', False, 'ЧИСТЫЙ СРЕЗ'),
    'n3': (3, 200, 'cross', 'learned', False, 'ВТОРОЙ ВЗМАХ'),
    'n4a': (4, 158, 'crescent', 'learned', True, 'ПОЛУМЕСЯЦ'),
    'n4b': (4, 242, 'sheath', 'available', True, 'БЕЗЗВУЧНЫЙ ВЫПАД'),
    'n5a': (5, 165, 'eye', 'sealed', False, 'ГЛАЗ КЛИНКА'),
    'n5b': (5, 235, 'cross', 'sealed', False, 'РАЗРЕЗ ПУСТОТЫ'),
    'n6': (6, 200, 'wind', 'sealed', False, 'ТЫСЯЧА ШАГОВ'),
    'n7': (7, 200, 'sun', 'sealed', True, 'МЕЧ СВЕТА'),
}
EDGES = [('n1', 'n2a'), ('n1', 'n2b'), ('n2a', 'n3'), ('n2b', 'n3'), ('n3', 'n4a'), ('n3', 'n4b'),
         ('n4a', 'n5a'), ('n4b', 'n5b'), ('n5a', 'n6'), ('n5b', 'n6'), ('n6', 'n7')]
INFO = {
    'n4a': ('Ступень IV · Святой', ['Широкий дуговой взмах, что режет', 'всё перед мечником полумесяцем.',
                                     'Каждый третий удар оставляет', 'в воздухе золотой след на 0,5 с.'],
            'Изучено на ступени Святого'),
    'n4b': ('Ступень IV · Святой', ['Клинок покидает ножны без звука.', 'Первый удар после рывка не даёт',
                                     'врагу времени на защиту: +40%', 'урона и мгновенный отскок назад.'],
            'Цена: 1 печать мастерства'),
}


def radius(nid):
    t, x, g, st, key, name = NODES[nid]
    return 15 if nid == 'n7' else (13 if key else 10)


def pos(nid):
    t, x = NODES[nid][:2]
    return A([x, TIER_Y[t]], float)


# ------------------------------------------------------------------ themes
THEMES = {
    'sword': dict(title='СТИЛЬ БОГА МЕЧА', emblem='blade', band='meander', rank='saint', dark=False),
    'water': dict(title='СТИЛЬ БОГА ВОДЫ', emblem='wave', band='seigaiha', rank='novice', dark=False),
    'north': dict(title='СТИЛЬ БОГА СЕВЕРА', emblem='shards', band='shards', rank='novice', dark=False),
    'dragon': dict(title='СТИЛЬ БОГА ДРАКОНА  +1', emblem='seal', band='cracked', rank='king', dark=True),
}


def theme_pal(th):
    if not th['dark']:
        return P
    PF = dict(P)
    PF.update(gold_hi=P['gold_lo'], gold=P['gold_dk'], gold_lo=P['gold_dk'])
    return PF


def band(cv, th, x0, x1, y, flip=False):
    kind = th['band']
    if kind == 'meander':
        UI.meander(cv, P, x0, x1, y, flip)
        return
    cv.img[y - 2:y + 9, x0:x1] = P['ink']
    cv.img[y - 2, x0:x1] = P['gold_lo'] if kind != 'cracked' else P['gold_dk']
    cv.img[y + 8, x0:x1] = P['gold_lo'] if kind != 'cracked' else P['gold_dk']
    yy, xx = np.mgrid[0:cv.H, 0:cv.W]
    inband = (yy >= y - 1) & (yy <= y + 7) & (xx >= x0) & (xx < x1)
    if kind == 'seigaiha':  # overlapping wave scales
        m = np.zeros((cv.H, cv.W), bool)
        base = y + 7 if not flip else y - 1
        for cx in range(x0 + 5, x1, 10):
            for off, (r0, r1) in ((0, (4.3, 5.3)), (0, (2.0, 3.0))):
                d = np.sqrt((xx + 0.5 - cx) ** 2 + (yy + 0.5 - base) ** 2)
                arc = (d >= r0) & (d < r1) & ((yy < base) if not flip else (yy >= base))
                m |= arc
        m &= inband
        cv.put(m, P['gold'])
        cv.put(m & ~shift(m, 0, -1), P['gold_hi'])
    elif kind == 'shards':  # broken diamonds strung on a thread
        cv.img[y + 3, x0:x1] = P['gold_lo']
        for k, cx in enumerate(range(x0 + 6, x1 - 3, 12)):
            dm = (np.abs(xx + 0.5 - cx) / 2.6 + np.abs(yy + 0.5 - (y + 3)) / 4.2) < 1
            cv.put(dm, P['gold'])
            cv.put(dm & ~shift(dm, -1, -1), P['gold_hi'])
            if k % 3 == 1:  # a chipped one
                cv.put(dm & (xx > cx) & (yy < y + 3), P['ink'])
    else:  # cracked iron band with embers in the cracks
        UI.meander(cv, theme_pal(th), x0, x1, y, flip)
        rng = np.random.default_rng(x0 + y)
        for cx in range(x0 + 20, x1 - 10, 46):
            cx += int(rng.integers(-8, 8))
            E.crack(cv, P, [(cx, y - 2), (cx + 2, y + 3), (cx - 1, y + 8)], seed=int(cx), jag=1.0)


def frame(cv, th):
    PF = theme_pal(th)
    UI.double_frame(cv, PF, 0, 0, W, H, hi=True,
                    cracked=[(int(W * .22), 0, 3), (W - 2, int(H * .45), 5), (0, int(H * .62), 5), (int(W * .7), H - 3, 3)]
                    if th['dark'] else None)
    band(cv, th, 6, W - 6, 7)
    band(cv, th, 6, W - 6, H - 15, flip=True)
    for x, y in ((0, 0), (W - 18, 0), (0, H - 18), (W - 18, H - 18)):
        UI.corner(cv, PF, x, y)
    if th['dark']:
        for (pts, sd) in (([(2, H * .18), (5, H * .27), (2, H * .36)], 1),
                          ([(W - 3, H * .65), (W - 6, H * .74), (W - 2, H * .83)], 2)):
            E.crack(cv, P, pts, seed=sd)


def plaque_box(cv, th, x0, y0, x1, y1, hi=False):
    cv.img[y0:y1, x0:x1] = P['ink']
    PF = dict(P)
    if th['dark']:
        PF.update(gold_hi=P['cin_hi'], gold=P['cin'], gold_lo=P['cin_lo'])
    UI.double_frame(cv, PF, x0, y0, x1, y1, hi=hi)


def emblem(cv, th, cx, cy):
    if th['emblem'] == 'seal':
        E.seal(cv, P, cx, cy, 10)
        return
    yy, xx = np.mgrid[0:cv.H, 0:cv.W]
    d = np.sqrt((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2)
    cv.put(d < 10, P['gold'])
    cv.put((d < 10) & (d >= 9), P['gold_hi'])
    cv.put(d < 8, P['ink'])
    glyph(cv, th['emblem'], (cx, cy), P['gold_hi'], 0.85)


def header(cv, th, T, counter=3):
    # back button
    plaque_box(cv, th, 22, 18, 116, 40)
    ax, ay = 32, 29
    stroke(cv, [(ax, ay), (ax + 9, ay)], 1.6, P['gold_hi'])
    stroke(cv, [(ax + 4, ay - 4), (ax, ay), (ax + 4, ay + 4)], 1.6, P['gold_hi'])
    T.append((48, 29.5, 'ВЫБОР ПУТИ', 'label', P['gold'], 'lm'))
    # title plaque with the school emblem
    plaque_box(cv, th, 150, 14, 390, 46, hi=True)
    emblem(cv, th, 168, 30)
    T.append((278, 30, th['title'], 'title2', P['cin_hi'] if th['dark'] else P['gold_hi'], 'mm'))
    # rank medallion and mastery seals
    rk = th['rank']
    {'saint': UI.medal_saint, 'novice': UI.medal_novice, 'king': UI.medal_king}[rk](cv, P, 412, 30, 11)
    T.append((432, 30, {'saint': 'СВЯТОЙ', 'novice': 'НОВИЧОК', 'king': 'КОРОЛЬ'}[rk], 'label', P['gold'], 'lm'))
    wax(cv, 488, 30, 5.5, 'intact')
    T.append((497, 30, '× %d' % counter, 'card', P['gold_hi'], 'lm'))


def scroll_paper(cv, th):
    x0, x1, y0, y1 = 18, 320, 56, 298
    yy, xx = np.mgrid[0:cv.H, 0:cv.W]
    from lib import value_noise, quantize
    n = value_noise(cv.W, cv.H, 18, 515)
    f = 0.55 + (n - 0.5) * 0.5 - 0.25 * (np.abs(xx - 169) / 151) ** 2
    paper = quantize(f, P['bg'][2:6], band=0.5)
    m = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    cv.img[m] = paper[m]
    # the current rank's row is lit a little
    ty = TIER_Y[CUR_TIER]
    cur = m & (np.abs(yy - ty) <= 15)
    cv.put(dither(cur, 0.5), P['bg'][5])
    # tier rules
    for t in range(1, 7):
        y = (TIER_Y[t] + TIER_Y[t + 1]) // 2
        cv.img[y, x0 + 6:x1 - 6:2] = P['gold_dk']
    cv.img[y0:y1, x0] = P['gold_dk']
    cv.img[y0:y1, x1 - 1] = P['gold_dk']
    # rods top and bottom
    for ry in (y0 - 6, y1):
        cv.img[ry:ry + 6, x0 - 4:x1 + 4] = P['ink']
        cv.img[ry + 1, x0 - 3:x1 + 3] = P['gold_lo']
        cv.img[ry + 2:ry + 4, x0 - 3:x1 + 3] = P['bg'][1]
        cv.img[ry + 4, x0 - 3:x1 + 3] = P['gold_dk']
        for ex in (x0 - 6, x1 + 1):
            cv.img[ry - 1:ry + 7, ex:ex + 5] = P['gold']
            cv.img[ry - 1, ex:ex + 5] = P['gold_hi']
            cv.img[ry + 6, ex:ex + 5] = P['gold_lo']


def preview(kind):
    """small live window for the technique card"""
    pv = Canvas(178, 62)
    S.background(pv, P, 77, disc=(140, 22, 14))
    S.ground(pv, P, 54, seed=8)
    if kind == 'n4b':
        S.speed_lines(pv, P, 8, 4, (-10, 12, 90, 50), 0.0, cols=[P['rim2'], P['gold_lo']], lmin=14, lmax=40)
        render_figure(pv, F.warrior(F.pose_lunge(), Xf(0.5, 80, 6)), P, light=(1, -1), rim2=False)
    else:
        J = F.pose_slash()
        render_figure(pv, F.warrior(J, Xf(0.5, 64, 6)), P, light=(1, -1), rim2=False)
        m = pv.mask(sweep([A([60, 46]), A([84, 14]), A([118, 6]), A([150, 12])], [0.5, 3.0, 2.4, 0.3], 10,
                          (False, False)), 0.4)
        pv.put(m, P['gold'])
        pv.put(m & ~shift(m, 0, -1), P['gold_hi'])
    return pv


def button(cv, x0, y0, x1, y1, state, pressed=False, breath=1):
    if state == 'active':
        cv.img[y0:y1, x0:x1] = P['ink']
        PF = dict(P)
        UI.double_frame(cv, PF, x0, y0, x1, y1, hi=True)
        edge = P['cin_hi'] if breath == 2 else (P['cin'] if breath == 1 else P['cin_lo'])
        UI.rect(cv, x0 - 1, y0 - 1, x1 + 1, y1 + 1, edge)
        if pressed:
            cv.img[y0 + 1:y1 - 1, x0 + 1:x1 - 1] = cv.img[y0:y1 - 2, x0 + 1:x1 - 1].copy()
            cv.img[y0 + 4:y1 - 4, x0 + 4:x1 - 4] = P['cin_dk']
    else:  # learned: a gold plate with the word engraved in ink
        cv.img[y0:y1, x0:x1] = P['gold']
        cv.img[y1 - 3:y1 - 1, x0 + 1:x1 - 1] = P['gold_lo']
        UI.rect(cv, x0, y0, x1, y1, P['gold_hi'])
        UI.rect(cv, x0 + 1, y0 + 1, x1 - 1, y1 - 1, P['gold_dk'])


def panel(cv, th, T, nid, reveal=1.0, btn='active', pressed=False, breath=1, show_mini=True):
    x0, x1, y0, y1 = 330, 524, 50, 304
    cv.img[y0:y1, x0:x1] = P['ink']
    UI.double_frame(cv, theme_pal(th), x0, y0, x1, y1)
    cut = y0 + int((y1 - y0) * reveal)
    state = 'learned' if (btn == 'learned') else NODES[nid][3]
    t, xx_, kind, _, key, name = NODES[nid]
    sub = Canvas(cv.W, cv.H)
    sub.img = cv.img.copy()
    pv = preview(nid)
    sub.img[58:120, 338:516] = pv.img
    UI.rect(sub, 337, 57, 517, 121, P['gold'])
    UI.rect(sub, 336, 56, 518, 122, P['gold_dk'])
    node(sub, 352, 140, 12, kind, state, key=key, breath=breath if state == 'available' else 0)
    sub.img[160, 338:516] = P['gold_dk']
    sub.img[160, 338:516:3] = P['gold_lo']
    tier_txt, lines, cost = INFO[nid]
    wax(sub, 342, 233, 3.5, 'intact')
    bx = (338, 254, 452, 278)
    if btn == 'active':
        button(sub, *bx, 'active', pressed, breath)
    else:
        button(sub, *bx, 'learned')
    if show_mini:  # the second state of the button, small, for reference
        button(sub, 458, 258, 516, 274, 'learned' if btn == 'active' else 'active', breath=1)
    rows = np.arange(cv.H)[:, None] < cut
    m = (sub.img != cv.img).any(-1) & rows
    cv.img[m] = sub.img[m]
    if cut < y1 - 2:  # the scan line of the update
        cv.img[cut, x0 + 3:x1 - 3] = P['gold']
    items = [(370, 136, name, 'card', P['gold_hi']), (370, 147, tier_txt, 'small', TEXT)]
    items += [(338, 170 + 11 * k, ln, 'small', TEXT) for k, ln in enumerate(lines)]
    items += [(350, 233.5, cost if btn == 'active' else 'Техника высечена', 'small',
               P['cin_hi'] if btn == 'active' else P['gold'])]
    items += [((bx[0] + bx[2]) / 2, 266, 'ВЫСЕЧЬ ТЕХНИКУ' if btn == 'active' else 'ИЗУЧЕНО', 'card',
               P['gold_hi'] if btn == 'active' else P['ink'], 'mm')]
    if show_mini:
        items += [(487, 266, 'ИЗУЧЕНО' if btn == 'active' else 'ВЫСЕЧЬ', 'label',
                   P['ink'] if btn == 'active' else P['gold_hi'], 'mm')]
    for it in items:
        x, y, s_, f_, c = it[:5]
        if y < cut:
            T.append((x, y, s_, f_, c, it[5] if len(it) > 5 else ('lm' if f_ != 'tiny' else 'mm')))


def window(theme='sword', st=None):
    st = st or {}
    th = THEMES[theme]
    cv = Canvas(W, H)
    UI.window_bg(cv, P)
    T = []
    frame(cv, th)
    header(cv, th, T, st.get('counter', 3))
    scroll_paper(cv, th)
    states = {k: v[3] for k, v in NODES.items()}
    states.update(st.get('states', {}))
    fills = st.get('fills', {})
    for a, b in EDGES:
        f = fills.get((a, b), 1.0 if states[b] == 'learned' else 0.0)
        ra, rb = radius(a), radius(b)
        pa, pb = pos(a), pos(b)
        u = (pb - pa) / np.linalg.norm(pb - pa)
        groove(cv, pa + u * (ra + 1), pb - u * (rb + 1), f)
    for nid, (t, x, kind, _, key, name) in NODES.items():
        s_ = states[nid]
        node(cv, x, TIER_Y[t], radius(nid), kind, s_, key=key, breath=st.get('breath', 1),
             selected=(nid == st.get('focus', 'n4b')), flash=st.get('flash', {}).get(nid, 0),
             seal_state=st.get('seal', {}).get(nid), seal_fall=st.get('seal_fall', 0))
    for t, lab in TIER_LABEL.items():
        reached = t <= CUR_TIER
        y = TIER_Y[t]
        w = 64 if '·' in lab else 22
        cv.img[y - 6:y + 6, 22:22 + w] = P['ink']
        UI.rect(cv, 22, y - 6, 22 + w, y + 6, P['gold'] if t == CUR_TIER else (P['gold_lo'] if reached else P['gold_dk']))
        T.append((26, y + 0.5, lab, 'label', P['gold_hi'] if t == CUR_TIER else (P['gold'] if reached else TEXT), 'lm'))
    if 'carve' in st:  # chisel strike on a node
        c, k = st['carve']
        sparks_ring(cv, c, 14, 22 + 3 * k, 14, 7 + k)
        star(cv, (c[0] + 12, c[1] - 12), 4 - k if k < 3 else 1)
    panel(cv, th, T, st.get('panel', 'n4b'), st.get('reveal', 1.0), st.get('btn', 'active'), st.get('pressed', False),
          st.get('breath', 1))
    return cv, T


FN = None


def render(cv, T, sc=SC):
    im = cv.pil(sc)
    d = ImageDraw.Draw(im)
    fn = {'title': font('palab.ttf', 13 * sc), 'title2': font('palab.ttf', 11 * sc), 'label': font('palab.ttf', 6 * sc),
          'card': font('palab.ttf', 7 * sc), 'small': font('pala.ttf', 6 * sc), 'tiny': font('palab.ttf', 5 * sc)}
    for x, y, s_, fk, col, anc in T:
        if col is not P['ink'] and tuple(col) != tuple(P['ink']):
            d.text((x * sc + 1, y * sc + 1), s_, font=fn[fk], fill=(6, 5, 4), anchor=anc)
        d.text((x * sc, y * sc), s_, font=fn[fk], fill=rgb(col), anchor=anc)
    return im


def static_mock(path):
    cv, T = window('sword')
    a = render(cv, T)
    pad = 32
    im = Image.new('RGB', (a.width + pad * 2, a.height + 150), SHEET_BG)
    d = ImageDraw.Draw(im)
    d.text((pad, 26), 'СВИТОК ШКОЛЫ · ДРЕВО ТЕХНИК', font=font('palab.ttf', 44), fill=rgb(P['gold_hi']))
    d.text((pad, 84), 'Стиль Бога Меча · узлы: изучено (золотая гравюра) · доступно (кромка дышит, сургуч надколот) · '
           'запечатано (тушь под целой печатью)', font=font('pala.ttf', 22), fill=TEXT)
    im.paste(a, (pad, 120))
    im.save(path)
    return a


def themes_strip(path):
    pad = 32
    rows = []
    for k in ('sword', 'water', 'north', 'dragon'):
        cv, T = window(k)
        full = render(cv, T)
        rows.append((k, full.crop((0, 0, full.width, 64 * SC)), full.crop((0, full.height - 40 * SC, full.width,
                                                                              full.height))))
    names = {'sword': 'МЕЧ · меандр, золото', 'water': 'ВОДА · чешуя волн сэйгайха, эмблема волны',
             'north': 'СЕВЕР · нить с колотыми ромбами-осколками', 'dragon': 'ДРАКОН +1 · тёмное железо, трещины '
                                                                              'с тлеющей киноварью, красная печать'}
    h1 = rows[0][1].height
    h2 = rows[0][2].height
    Wt = rows[0][1].width + pad * 2
    Ht = 120 + len(rows) * (h1 + h2 + 70)
    im = Image.new('RGB', (Wt, Ht), SHEET_BG)
    d = ImageDraw.Draw(im)
    d.text((pad, 26), 'СВИТОК ШКОЛЫ · ТЕМЫ ЧЕТЫРЁХ ШКОЛ', font=font('palab.ttf', 44), fill=rgb(P['gold_hi']))
    d.text((pad, 84), 'верхний баннер, эмблема и акценты рамки того же окна (верх и низ рамки)', font=font('pala.ttf', 22),
           fill=TEXT)
    y = 120
    for k, top, bot in rows:
        d.text((pad, y + 4), names[k], font=font('palab.ttf', 24), fill=rgb(P['cin_hi'] if k == 'dragon' else P['gold']))
        y += 40
        im.paste(top, (pad, y))
        im.paste(bot, (pad, y + h1 + 4))
        y += h1 + h2 + 30
    im.save(path)


# ------------------------------------------------------------------ showcase animation (48 frames = 4.0 s)
NS = 96            # 24 fps (the schedule below is written in 12 fps beats and sampled at half steps)


def showcase_frame(f24):
    f = f24 / 2.0
    fi = int(f)
    st = dict(breath=[1, 1, 2, 2, 1, 1][fi % 6] if f < 22 else 1)
    if f < 9:  # studying a learned node
        st.update(focus='n4a', panel='n4a', btn='learned')
    elif f < 12:  # focus jumps; the card re-inks top to bottom
        st.update(focus='n4b', panel='n4b', reveal=float(np.interp(f, [9, 12], [0.1, 1.0])))
    elif f < 21:
        st.update(focus='n4b', panel='n4b')
    elif f < 23:  # the button goes down
        st.update(focus='n4b', panel='n4b', pressed=True, breath=2)
    else:
        k = f - 23
        st.update(focus='n4b', panel='n4b')
        if k < 4:  # chisel: flash, sparks, the wax splits and drops
            st['carve'] = (pos('n4b'), int(k))
            st['flash'] = {'n4b': 1 if k < 2 else 0}
            st['states'] = {'n4b': 'learned' if k >= 2 else 'available'}
            st['seal'] = {'n4b': 'split'}
            st['seal_fall'] = int(round(np.interp(k, [0, 1, 2, 3, 4], [0, 2, 5, 9, 9])))
            st['fills'] = {('n3', 'n4b'): 0.0}
        else:
            st['states'] = {'n4b': 'learned'}
            st['seal'] = {'n4b': 'split' if k < 7 else None}
            st['seal_fall'] = int(round(9 + (k - 4) * 4))
            fill = min(1.0, (k - 3) / 5.0)
            st['fills'] = {('n3', 'n4b'): fill}
            if fill >= 1.0:
                st['btn'] = 'learned'
                st['counter'] = 2
            if 9 <= k < 9.5:
                st['reveal'] = 0.5
    cv, T = window('sword', st)
    return render(cv, T)


def showcase(out_dir):
    frames = [showcase_frame(f) for f in range(NS)]
    save_anim(frames, 'school_scroll_showcase', out_dir)
    return frames
