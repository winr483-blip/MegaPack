"""Branded accessory slots: 4 schools x 3 temper tiers, corner stamps, sample accessory sprites, the vanilla-like
reference slot. A slot is 26x26 art px (the game draws it x2 = Terraria's 52 px inventory slot)."""
import numpy as np
from PIL import Image, ImageDraw
from tablet import (Canvas, Layer, P, A, SHEET_BG, TEXT, WHITE_HOT, rgb, sweep, dither, shift, erode, dilate, font,
                    ellipse, poly, put_px, value_noise, quantize, hx, STONE, E)

SW = 26
SCHOOLS = ['sword', 'water', 'north', 'dragon']
SCHOOL_RU = {'sword': 'МЕЧ', 'water': 'ВОДА', 'north': 'СЕВЕР', 'dragon': 'ДРАКОН +1'}


# ------------------------------------------------------------------ sample accessories (hand-placed pixels)
def grid_sprite(rows, cols):
    H, W = len(rows), len(rows[0])
    L = Layer(W, H)
    for y, r in enumerate(rows):
        assert len(r) == W, (r, len(r), W)
        for x, ch in enumerate(r):
            if ch != '.':
                m = np.zeros((H, W), bool)
                m[y, x] = True
                L.put(m, hx(cols[ch]))
    return L


BOOTS = grid_sprite([
    '..............',
    '....kkkkk.....',
    '....kblbk.....',
    '.ww.kblbk.....',
    'wWwkkblbk.....',
    '.wwkbblbk.....',
    '..kkbblbkkk...',
    '..kbbbbbbbbk..',
    '..kbbbbbbbbbk.',
    '..kbbllllbbbk.',
    '..kdbbbbbbbdk.',
    '..kkkkkkkkkkk.',
    '..ksssssssssk.',
    '...kkkkkkkkk..'],
    {'k': '2a170b', 'b': '8b5a2b', 'l': 'c08c4c', 'd': '6a4220', 's': '4a3020', 'w': 'dfe4ee', 'W': 'ffffff'})

SHIELD = grid_sprite([
    '..kkkkkkkkkk..',
    '.kllllllllssk.',
    '.klssssssssdk.',
    '.klssssgsssdk.',
    '.klsssgygssdk.',
    '.klssgyyygsdk.',
    '.klsssgygssdk.',
    '.klssssgsssdk.',
    '..klssssssdk..',
    '..klssssssdk..',
    '...klsssddk...',
    '....klsddk....',
    '.....kddk.....',
    '......kk......'],
    {'k': '1c2230', 's': '8199b3', 'l': 'c9d7e4', 'd': '56657d', 'g': 'c99a3c', 'y': 'f6dc78'})

EMBLEM = grid_sprite([
    '....kkkkkk....',
    '..kkggggggkk..',
    '.kggyyyyyyggk.',
    '.kgyrrrrrrygk.',
    'kgyrrwrrrrrygk'[:14],
    'kgyrwrrrrrrygk'[:14],
    'kgyrrrrrrrrygk'[:14],
    'kgyrrrrrrrrygk'[:14],
    'kgyrrrrrrdrygk'[:14],
    '.kgyrrrrddygk.',
    '.kggyyyyyyggk.',
    '..kkggggggkk..',
    '....kkkkkk....',
    '..............'],
    {'k': '2b1a08', 'g': 'b8861f', 'y': 'f2cf5c', 'r': 'b0303a', 'w': 'ff9aa0', 'd': '6e1620'})

RING = grid_sprite([
    '..............',
    '.....kkkk.....',
    '....kcwcck....',
    '....kcccck....',
    '.....kkkk.....',
    '....kkggkk....',
    '...kgyyyygk...',
    '..kgyk..kygk..',
    '..kgk....kgk..',
    '..kgk....kdk..',
    '..kgyk..kddk..',
    '...kgyyyddk...',
    '....kkkkkk....',
    '..............'],
    {'k': '1d1a14', 'g': 'c99a3c', 'y': 'f2d77a', 'd': '7d5a22', 'c': '4fc7d9', 'w': 'd8fbff'})

ITEMS = [('сапоги', BOOTS), ('щит', SHIELD), ('эмблема', EMBLEM), ('кольцо', RING)]


# ------------------------------------------------------------------ corner stamps (7x7)
def stamp(L, x, y, tier):
    """tier 1: gold diamond mark · 2: gold seal with a cinnabar heart · 3: burning cinnabar seal"""
    cx, cy = x + 3, y + 3
    yy, xx = np.mgrid[0:L.H, 0:L.W]
    dm = (np.abs(xx - cx) + np.abs(yy - cy)) <= 3
    sq = (np.abs(xx - cx) <= 3) & (np.abs(yy - cy) <= 3) & ~((np.abs(xx - cx) == 3) & (np.abs(yy - cy) == 3))
    if tier == 1:
        L.put(dm, P['ink'])
        L.put(dm & ((np.abs(xx - cx) + np.abs(yy - cy)) >= 2), P['gold'])
        L.put((xx == cx) & (yy == cy), P['gold_hi'])
    elif tier == 2:
        L.put(sq, P['gold'])
        L.put(sq & ((xx == cx - 3) | (yy == cy - 3)), P['gold_hi'])
        L.put(sq & ((xx == cx + 3) | (yy == cy + 3)), P['gold_lo'])
        L.put((np.abs(xx - cx) + np.abs(yy - cy)) <= 1, P['cin'])
    else:
        glow = (np.abs(xx - cx) <= 4) & (np.abs(yy - cy) <= 4) & ~sq
        L.put(glow & dither(glow, 0.5), P['cin_lo'])
        L.put(sq, P['cin'])
        L.put(sq & ((xx == cx - 3) | (yy == cy - 3)), P['cin_hi'])
        L.put(sq & ((xx == cx + 3) | (yy == cy + 3)), P['cin_lo'])
        L.put((np.abs(xx - cx) + np.abs(yy - cy)) <= 1, P['gold_hi'])
        L.put((xx == cx) & (yy == cy), WHITE_HOT)


# ------------------------------------------------------------------ slot backgrounds
def frame_cols(tier):
    return {0: (P['gold_dk'], P['gold_dk']), 1: (P['gold_lo'], P['gold_dk']), 2: (P['gold'], P['gold_lo']),
            3: (P['gold_hi'], P['gold'])}[tier]


def slot(school, tier, with_stamp=True):
    """26x26 slot layer. tier 0 = plain warrior slot (unbranded)"""
    L = Layer(SW, SW)
    yy, xx = np.mgrid[0:SW, 0:SW]
    inner = (xx >= 2) & (xx < SW - 2) & (yy >= 2) & (yy < SW - 2)
    allm = np.ones((SW, SW), bool)
    corner = ((xx == 0) | (xx == SW - 1)) & ((yy == 0) | (yy == SW - 1))
    L.put(allm & ~corner, P['ink'])
    centre = (np.abs(xx - 12.5) < 7) & (np.abs(yy - 12.5) < 7)
    o, i_ = frame_cols(tier)
    if tier == 0 or school is None:
        L.put(inner, hx('2a2018'))
        L.put(dither(inner & (yy > 13), 0.25), hx('231a13'))
    elif school == 'sword':
        L.put(inner, hx('2a1c11'))
        L.put(dither(inner & (xx + yy > 30), 0.25), hx('22170e'))
        # the thin diagonal cut, quieter behind the item
        cut = (np.abs((xx + yy) - (SW - 1)) <= 0) & inner
        col = {1: P['gold_lo'], 2: P['gold'], 3: P['gold_hi']}[tier]
        L.put(cut & ~centre, col)
        L.put(cut & centre, P['gold_dk'] if tier < 3 else P['gold_lo'])
        if tier == 3:
            L.put(shift(cut, 1, 0) & inner & ~centre, P['cin'])
        # sharp serifs pointing in from the corners
        for (cx, cy, sx, sy) in ((2, 2, 1, 1), (SW - 3, 2, -1, 1), (2, SW - 3, 1, -1), (SW - 3, SW - 3, -1, -1)):
            for k in range(3):
                put_px(L, cx + sx * k, cy, o)
                put_px(L, cx, cy + sy * k, o)
            put_px(L, cx + sx, cy + sy, o)
    elif school == 'water':
        L.put(inner, P['ink'])
        # a quiet Hokusai crest along the bottom edge
        crest = np.zeros((SW, SW), bool)
        for cx0 in (4, 12, 20):
            d = np.sqrt((xx + 0.5 - cx0) ** 2 + (yy + 0.5 - (SW - 1)) ** 2)
            crest |= (d >= 3.2) & (d < 4.3) & (yy < SW - 2)
        crest &= inner
        L.put(crest, {1: P['bg'][4], 2: P['gold_lo'], 3: P['gold']}[tier])
        if tier >= 2:
            L.put(crest & ~shift(crest, 0, -1), P['gold'] if tier == 2 else P['gold_hi'])
        if tier == 3:
            for x in (6, 14, 22):
                put_px(L, x, SW - 7, WHITE_HOT)
    elif school == 'north':
        L.put(inner & (xx + yy < SW - 1), hx('2b2017'))
        L.put(inner & (xx + yy >= SW - 1), P['ink'])
        chips = np.zeros((SW, SW), bool)
        for (cx0, cy0) in ((6, 6), (19, 19), (19, 6), (6, 19)):
            chips |= (np.abs(xx - cx0) / 2.0 + np.abs(yy - cy0) / 3.0) < 1
        L.put(dither(chips & inner & ~centre, 0.5), P['bg'][2] if tier < 3 else P['gold_dk'])
    elif school == 'dragon':
        nz = value_noise(SW, SW, 4, 7)
        tex = quantize(0.45 + (nz - 0.5) * 0.7, STONE[1:], band=0.5)
        calm = quantize(0.5 + (nz - 0.5) * 0.35, STONE[1:3], band=0.5)   # quieter where the item sits
        L.put(inner, STONE[1])
        L.img[inner] = np.where(centre[inner][:, None], calm[inner], tex[inner])
    # the frame: 1 px gold line inside the ink border (North: a dashed stitch)
    ring = (xx >= 1) & (xx < SW - 1) & (yy >= 1) & (yy < SW - 1) & ~((xx >= 2) & (xx < SW - 2) & (yy >= 2) & (yy < SW - 2))
    if school == 'north' and tier:
        L.put(ring & ((xx + yy) % 2 == 0), o)
        L.put(ring & ((xx + yy) % 2 == 1), P['ink'] if tier < 3 else P['cin'])
    else:
        L.put(ring, o)
        L.put(ring & ((yy == 1) | (xx == 1)) & ~corner, i_ if tier == 0 else (P['gold_hi'] if tier >= 2 else o))
    if school == 'dragon' and tier:
        cracks = {1: [((4, 1), (5, 5), (3, 8))], 2: [((4, 1), (5, 5), (3, 8)), ((24, 15), (20, 17), (21, 22))],
                  3: [((4, 1), (5, 5), (3, 8)), ((24, 15), (20, 17), (21, 22)), ((14, 1), (16, 4)),
                      ((1, 18), (5, 20))]}[tier]
        for pts in cracks:
            m = L.line_mask([A(p, float) for p in pts], 1.0, 0.35, 2)
            L.put(dilate(m) & ~m & ~centre, P['ink'])
            L.put(m, {1: P['cin_lo'], 2: P['cin'], 3: P['cin_hi']}[tier])
        if tier == 3:
            for (x, y) in ((3, 10), (18, 23), (15, 6)):
                put_px(L, x, y, P['gold_hi'])
    if tier and with_stamp:
        stamp(L, SW - 9, SW - 9, tier)
    return L


def vanilla_slot():
    """reference only: an ordinary blue inventory slot of the base game"""
    L = Layer(SW, SW)
    yy, xx = np.mgrid[0:SW, 0:SW]
    corner = ((xx <= 1) | (xx >= SW - 2)) & ((yy <= 1) | (yy >= SW - 2)) & ~((xx == 1) & (yy == 1)) \
        & ~((xx == SW - 2) & (yy == 1)) & ~((xx == 1) & (yy == SW - 2)) & ~((xx == SW - 2) & (yy == SW - 2))
    allm = np.ones((SW, SW), bool) & ~corner
    L.put(allm, hx('1d2557'))
    L.put(allm & erode(allm), hx('3f4fa8'))
    L.put(allm & erode(erode(allm)), hx('34428f'))
    return L


def with_item(L, item):
    out = Layer(L.W, L.H)
    out.img = L.img.copy()
    out.a = L.a.copy()
    item.onto(out, (SW - item.W) // 2, (SW - item.H) // 2)
    out.a |= np.pad(item.a, (((SW - item.H) // 2, SW - item.H - (SW - item.H) // 2),
                             ((SW - item.W) // 2, SW - item.W - (SW - item.W) // 2)))
    return out


# ------------------------------------------------------------------ the sheet
def game_bg(W, H):
    import hud
    return hud.bg_day(W, H)


def sheet(path, sc=4):
    pad, gap = 36, 10
    cell = SW * sc
    im = Image.new('RGB', (1560, 210 + 4 * (cell + 46) + 90), SHEET_BG)
    d = ImageDraw.Draw(im)
    d.text((pad, 24), 'КЛЕЙМЁНЫЕ ЯЧЕЙКИ · 4 ШКОЛЫ × 3 СТУПЕНИ', font=font('palab.ttf', 40),
           fill=rgb(P['gold_hi']))
    d.text((pad, 78), 'иконка предмета не меняется: меняется подложка ячейки и угловой штамп 7×7 · ячейка 26×26 '
           '(в игре ×2 = 52 px) · лист ×4', font=font('pala.ttf', 21), fill=TEXT)
    xA = pad + 120
    xB = xA + 3 * (cell + gap) + 140
    d.text((xA, 120), 'ПУСТЫЕ · чистый узор', font=font('palab.ttf', 24), fill=rgb(P['gold']))
    d.text((xB, 120), 'С АКСЕССУАРОМ · дневной фон', font=font('palab.ttf', 24), fill=rgb(P['gold']))
    for c, lab in enumerate(['I', 'II', 'III']):
        d.text((xA + c * (cell + gap) + cell // 2, 162), lab, font=font('palab.ttf', 24), fill=rgb(P['gold_hi']),
               anchor='mm')
        d.text((xB + c * (cell + gap) + cell // 2, 162), lab, font=font('palab.ttf', 24), fill=rgb(P['gold_hi']),
               anchor='mm')
    bgw = 3 * (cell + gap) + gap
    for r, sch in enumerate(SCHOOLS):
        y = 186 + r * (cell + 46)
        gb = game_bg(bgw // sc + 1, (cell + 2 * gap) // sc + 1).pil(sc)
        im.paste(gb, (xB - gap, y - gap))
        for c in range(3):
            L = slot(sch, c + 1)
            im.paste(Canvas_from(L).pil(sc), (xA + c * (cell + gap), y))
            Li = with_item(L, ITEMS[(r + c) % 4][1])
            paste_layer(im, Li, xB + c * (cell + gap), y, sc)
    for r, sch in enumerate(SCHOOLS):
        y = 186 + r * (cell + 46)
        d.text((pad, y + cell // 2 - (12 if sch == 'dragon' else 0)), SCHOOL_RU[sch].split(' ')[0],
               font=font('palab.ttf', 24), fill=rgb(P['cin_hi'] if sch == 'dragon' else P['gold']), anchor='lm')
        if sch == 'dragon':
            d.text((pad, y + cell // 2 + 16), '+1', font=font('palab.ttf', 24), fill=rgb(P['cin_hi']), anchor='lm')
    # references: an unbranded warrior slot and the base-game slot, both with an item
    xr = xB + 3 * (cell + gap) + 90
    d.text((xr - 10, 150), 'сравнение', font=font('palab.ttf', 24), fill=rgb(P['gold']))
    yb = 186
    gb = game_bg(cell // sc + 6, (2 * cell + 80) // sc + 1).pil(sc)
    im.paste(gb, (xr - 12, yb - gap))
    paste_layer(im, with_item(slot(None, 0), BOOTS), xr, yb, sc)
    d.text((xr, yb + cell + 4), 'без клейма', font=font('pala.ttf', 19), fill=(20, 16, 12))
    paste_layer(im, with_item(vanilla_slot(), BOOTS), xr, yb + cell + 40, sc)
    d.text((xr, yb + 2 * cell + 44), 'ванильная', font=font('pala.ttf', 19), fill=(20, 16, 12))
    # stamps alone
    ys = 186 + 4 * (cell + 46) + 6
    d.text((pad, ys + 16), 'угловые штампы 7×7:', font=font('palab.ttf', 22), fill=rgb(P['gold']))
    for t in (1, 2, 3):
        L = Layer(11, 11)
        stamp(L, 2, 2, t)
        paste_layer(im, L, pad + 260 + (t - 1) * 120, ys, sc)
        d.text((pad + 260 + (t - 1) * 120 + 50, ys + 16), ['I', 'II', 'III'][t - 1], font=font('palab.ttf', 22),
               fill=rgb(P['gold_hi']), anchor='lm')
    im.save(path)


def Canvas_from(L):
    cv = Canvas(L.W, L.H)
    cv.img[:] = SHEET_BG
    cv.img[L.a] = L.img[L.a]
    return cv


def paste_layer(im, L, x, y, sc):
    rgba = L.rgba().resize((L.W * sc, L.H * sc), Image.NEAREST)
    im.paste(rgba, (x, y), rgba)
