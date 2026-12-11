"""schools_v3_2styles.png - four school pictograms (3 human schools + the Dragon), two palettes."""
import os
import numpy as np
from PIL import Image, ImageDraw
from lib import (Canvas, Xf, render_figure, dither, shift, dilate, erode, sweep, ellipse, poly, blob, font, Part,
                 value_noise, quantize)
import figures as F
import scene as S
import emblems as E
from palettes import BASALT, PARCH

A = np.array
IW = IH = 128
OUT = os.path.join(os.path.dirname(__file__), '..')
ID = Xf(1.0, 0, 0)


def base(P, seed, disc=None, ground_y=114):
    cv = Canvas(IW, IH)
    S.background(cv, P, seed, disc=disc)
    if ground_y:
        S.ground(cv, P, ground_y, seed=seed + 1)
    return cv


# ------------------------------------------------------------------ Sword God
def icon_sword(P, cv=None):
    cv = cv or base(P, 101, disc=(104, 30, 18))
    J = F.pose_slash()
    ang = np.radians(-22)
    J['sword'] = dict(J['sword'], ang=ang)
    WX = Xf(0.5, 14, 65)
    K = J['sword']['K']
    tip = WX.pt(K + A([np.cos(ang), np.sin(ang)]) * 58)
    u = A([np.cos(ang), np.sin(ang)])
    a, b = WX.pt(K) - u * 18, tip + u * 80
    s, ox, oy = 0.52, 66, 63
    up = S.half_plane(cv, a, b, True)
    S.ground_shadow(cv, P, 96, 115, 28)
    render_figure(cv, F.beast(Xf(s, ox, oy)), P, light=(-1, -1), clip=~up)
    off = u * 7.0 + A([u[1], -u[0]]) * 3.0
    up2 = S.half_plane(cv, a + off, b + off, True)
    render_figure(cv, F.beast(Xf(s, ox + off[0], oy + off[1])), P, light=(-1, -1), clip=up2)
    S.ground_shadow(cv, P, 18, 115, 14)
    render_figure(cv, F.warrior(J, WX), P, light=(1, -1), rim2=False)
    S.slash(cv, P, [tip - u * 4, tip + u * 25, tip + u * 50, b], 2.6)
    S.sparks(cv, P, tip + u * 28, 12, 5, r=(3, 12))
    S.frame_border(cv, P)
    return cv


# ------------------------------------------------------------------ Water God
def icon_water(P, cv=None):
    cv = cv or base(P, 202, ground_y=0)
    yy, xx = np.mgrid[0:IH, 0:IW]
    S.draw_disc(cv, P, 66, 66, 17)
    # the great wave: a leaning wall of water rising on the left, breaking into claws over the right
    E.wave(cv, P, ID, [(-6, 140), (-2, 112), (6, 86), (18, 62), (36, 42), (60, 28), (86, 24), (106, 32), (118, 48),
                       (116, 64), (106, 72), (96, 68), (95, 58), (101, 54)],
           [44, 40, 35, 30, 25, 21, 18, 16, 14, 11, 8, 5, 2, 0], outer=-1, claws=(0.4, 0.93), nclaw=16, stripes=5)
    # a low counter-swell from the right
    E.wave(cv, P, ID, [(136, 126), (124, 110), (110, 102), (97, 104), (90, 112), (94, 120), (101, 118)],
           [22, 20, 15, 11, 6, 3, 0], outer=1, claws=(0.25, 0.75), nclaw=7, stripes=3)
    # spears thrown at the swordsman, turned aside by the water
    for tip, ang, L in (((100, 20), np.radians(-112), 46), ((122, 82), np.radians(-150), 40),
                        ((24, 40), np.radians(-58), 40)):
        render_figure(cv, E.spear_parts(ID, tip, ang, L), P, light=(-1, -1), rim2=False)
    sea = (yy >= 117)
    cv.put(sea, P['body'])
    cv.put(sea & ~shift(sea, 0, -1), P['gold'])
    S.ground_shadow(cv, P, 64, 118, 18)
    render_figure(cv, F.warrior(F.pose_calm(), Xf(0.68, 62, 50)), P, light=(1, -1), rim2=False)
    S.frame_border(cv, P)
    return cv


# ------------------------------------------------------------------ North God
def decoy(cv, P, J, X, tears):
    """hollow, shattered husk of the swordsman"""
    parts = F.warrior(J, X, sword=False)
    m = np.zeros((cv.H, cv.W), bool)
    for p in parts:
        if not p.role.startswith('line'):
            m |= cv.mask(p.polys, p.thr)
    out = np.zeros_like(m)
    inner = np.zeros_like(m)
    for clip, (dx, dy) in tears:
        piece = m & clip
        piece = shift(piece, -dx, -dy)
        out |= piece & ~erode(piece)
        inner |= erode(piece)
    cv.put(dither(inner, 0.25), P['gold_dk'] if P['name'] == 'basalt' else P['bg'][1])
    cv.put(dither(out, 0.75), P['rim'])
    return out | inner


def icon_north(P, cv=None):
    cv = cv or base(P, 303, disc=(92, 34, 21))
    # the husk being torn apart (it took the beast's charge)
    J = F.pose_calm()
    XD = Xf(0.54, 22, 60)
    cut = S.half_plane(cv, (0, 74), (44, 94), True)
    decoy(cv, P, J, XD, [(cut, (-5, -6)), (~cut, (1, 2))])
    rng = np.random.default_rng(3)
    for i in range(10):
        c = A([rng.uniform(4, 44), rng.uniform(62, 100)])
        r = rng.uniform(1.4, 3.0)
        a0 = rng.uniform(0, 6.28)
        tri = [c + A([np.cos(a0 + k * 2.2), np.sin(a0 + k * 2.2)]) * r * (1 if k else 1.7) for k in range(3)]
        m = cv.mask([A(tri)])
        cv.put(m, P['rim2'])
        cv.put(m & ~shift(m, -1, -1), P['rim'])
    S.ground_shadow(cv, P, 74, 115, 28)
    render_figure(cv, F.beast(Xf(0.52, 40, 62), 'grab'), P, light=(-1, -1))
    # the real swordsman: above and behind, blade driven down into the back
    WX = Xf(0.56, 92, 14, flip=True)
    render_figure(cv, F.warrior(F.pose_plunge(), WX), P, light=(-1, -1), rim2=False)
    tip = WX.pt((8.5, 33 + 65))
    S.sparks(cv, P, tip, 12, 7, r=(2, 10))
    S.frame_border(cv, P)
    return cv


# ------------------------------------------------------------------ Dragon God (+1)
def gate_parts():
    P = []
    ad = lambda polys, role='body', **k: P.append(Part(ID(polys), role, **k))
    ln = lambda pts, w=1.0: P.append(Part(ID(sweep([A(p, float) for p in pts], [w] * len(pts), 2, (False, False))),
                                          'line', thr=0.4))
    for x0, x1 in ((18, 35), (93, 110)):
        ad(poly([(x0 + 1.5, 34), (x1 - 1.5, 34), (x1 + 1, 110), (x0 - 1, 110)]))
        ad(poly([(x0 - 4, 104), (x1 + 4, 104), (x1 + 5, 114), (x0 - 5, 114)]))
        for y in (60, 86):
            ln([(x0 + 1, y), (x1 - 1, y)])
    ad(poly([(8, 46), (120, 46), (116, 53), (12, 53)]))                     # nuki
    ad(poly([(52, 30), (76, 30), (76, 47), (52, 47)]))                      # strut behind the seal
    ad(poly([(10, 31), (118, 31), (115, 37), (13, 37)]))                    # shimaki
    ad(sweep([(-6, 4), (2, 15), (16, 23), (40, 26.5), (64, 27), (88, 26.5), (112, 23), (126, 15), (134, 4)],
             [0, 7, 9, 9.5, 9.5, 9.5, 9, 7, 0], 10, (False, False)))       # kasagi with horned ends
    ln([(10, 20), (40, 23), (64, 23.5), (88, 23), (118, 20)])
    ad(poly([(0, 114), (128, 114), (128, 128), (0, 128)]))
    ln([(0, 120), (128, 120)])
    return P


def icon_dragon(P, cv=None):
    cv = cv or base(P, 404, ground_y=0)
    yy, xx = np.mgrid[0:IH, 0:IW]
    # the gate's mouth burns: backlight so the lone figure stands out black
    d = np.sqrt(((xx - 64) / 34.0) ** 2 + ((yy - 96) / 46.0) ** 2)
    glow = [P['cin_dk'], P['cin_lo'], P['cin'], P['gold']] if P['name'] == 'basalt' else         [P['cin_dk'], P['cin_lo'], P['cin'], P['gold_hi']]
    from lib import quantize
    g = quantize(np.clip(1.15 - d, 0, 1) ** 1.2, [cv.img[0, 0]] + glow, band=0.6)
    m = d < 1.15
    cv.img[m] = g[m]
    gate = render_figure(cv, gate_parts(), P, light=(-1, -1), rim2=False)
    E.crack(cv, P, [(44, 20), (42, 27), (46, 32), (43, 37)], clip=gate, seed=1)
    E.crack(cv, P, [(27, 38), (24, 52), (29, 66), (25, 80)], clip=gate, seed=2)
    E.crack(cv, P, [(101, 56), (105, 70), (100, 84), (103, 96)], clip=gate, seed=3)
    # the hail: spears from both flanks, each stopped dead on the gate's breath
    hits = []
    for tip, ang, L in (((44, 66), np.radians(24), 48), ((46, 82), np.radians(10), 50), ((47, 97), np.radians(-6), 46),
                        ((84, 64), np.radians(156), 48), ((82, 80), np.radians(170), 50), ((81, 95), np.radians(186), 46)):
        render_figure(cv, E.spear_parts(ID, tip, ang, L), P, light=(-1, -1), rim2=False)
        hits.append(tip)
    for i, h in enumerate(hits):
        S.sparks(cv, P, h, 7, 20 + i, r=(2, 6), cols=[P['gold_hi'], P['cin_hi'], P['gold_hi']])
    S.ground_shadow(cv, P, 64, 114, 10, 1.5)
    render_figure(cv, F.warrior(F.pose_guard(), Xf(0.5, 63, 64)), P, light=(1, -1), rim2=False)
    E.seal(cv, P, 64, 38, 19, cracked=True)
    S.frame_border(cv, P)
    return cv


ICONS = [(icon_sword, 'СТИЛЬ БОГА МЕЧА', 'скорость · один чистый разрез'),
         (icon_water, 'СТИЛЬ БОГА ВОДЫ', 'парирование · сила вспять'),
         (icon_north, 'СТИЛЬ БОГА СЕВЕРА', 'обман · удар в спину'),
         (icon_dragon, 'СТИЛЬ БОГА ДРАКОНА  +1', 'древние Врата · запретный путь')]


def sheet(path, scale=3):
    pad, gap = 28, 22
    s = IW * scale
    row_h = 50 + s + 70
    Wt = pad * 2 + s * 4 + gap * 3 + 26
    Ht = 100 + row_h * 2 + 10
    im = Image.new('RGB', (Wt, Ht), (11, 11, 12))
    d = ImageDraw.Draw(im)
    fT, fH_, fC, fS = font('palab.ttf', 38), font('palab.ttf', 24), font('palab.ttf', 21), font('pala.ttf', 18)
    d.text((pad, 28), 'ШКОЛЫ ВОИНА · 3 + 1', font=fT, fill=(226, 191, 106))
    d.text((pad + 470, 44), 'три человеческие школы и запретный путь Дракона', font=fS, fill=(150, 130, 95))
    for ri, (P, title) in enumerate(((BASALT, 'I · ТЁМНЫЙ БАЗАЛЬТ'), (PARCH, 'II · ПРОКУРЕННЫЙ ПЕРГАМЕНТ'))):
        y0 = 100 + ri * row_h
        gold = tuple(int(c) for c in P['gold'])
        d.text((pad, y0), title, font=fH_, fill=gold)
        for i, (fn, name, motto) in enumerate(ICONS):
            x = pad + i * (s + gap) + (26 if i == 3 else 0)
            im.paste(fn(P).pil(scale), (x, y0 + 42))
            cin = tuple(int(c) for c in P['cin_hi'])
            d.text((x, y0 + 42 + s + 10), name, font=fC, fill=cin if i == 3 else gold)
            d.text((x, y0 + 42 + s + 38), motto, font=fS, fill=(150, 130, 95))
        # separator before the forbidden path
        xs = pad + 3 * (s + gap) + 2
        d.line([(xs, y0 + 42), (xs, y0 + 42 + s)], fill=tuple(int(c) for c in P['cin_lo']), width=3)
    im.save(path)


def sheet_parch(path, scale=4):
    P = PARCH
    pad, gap, sep = 32, 24, 34
    s = IW * scale
    Wt = pad * 2 + s * 4 + gap * 2 + sep
    Ht = 130 + s + 100
    im = Image.new('RGB', (Wt, Ht), (14, 10, 7))
    d = ImageDraw.Draw(im)
    d.text((pad, 30), 'ШКОЛЫ ВОИНА · 3 + 1', font=font('palab.ttf', 44), fill=tuple(int(c) for c in P['gold_hi']))
    d.text((pad, 84), 'три человеческие школы и запретный путь Дракона · прокуренный пергамент', font=font('pala.ttf', 22),
           fill=(190, 160, 115))
    gold, cin = tuple(int(c) for c in P['gold']), tuple(int(c) for c in P['cin_hi'])
    for i, (fn, name, motto) in enumerate(ICONS):
        x = pad + i * (s + gap) + (sep - gap if i == 3 else 0)
        im.paste(fn(P).pil(scale), (x, 130))
        d.text((x, 130 + s + 14), name, font=font('palab.ttf', 26), fill=cin if i == 3 else gold)
        d.text((x, 130 + s + 50), motto, font=font('pala.ttf', 21), fill=(190, 160, 115))
    xs = (pad + 2 * (s + gap) + s + pad + 3 * (s + gap) + (sep - gap)) // 2
    d.line([(xs, 130), (xs, 130 + s)], fill=tuple(int(c) for c in P['cin_lo']), width=4)
    im.save(path)


if __name__ == '__main__':
    import sys
    if 'both' in sys.argv:
        sheet(os.path.join(OUT, 'schools_v3_2styles.png'))
    sheet_parch(os.path.join(OUT, 'schools_v3_parchment.png'))
