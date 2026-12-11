"""cutscene_v3_2styles.png - Sword God style: Sword of Light, four shots in two palettes."""
import os
import numpy as np
from PIL import Image, ImageDraw
from lib import Canvas, Xf, render_figure, dither, shift, dilate, erode, sweep, ellipse, font
import figures as F
import scene as S
from palettes import BASALT, PARCH

A = np.array
FW, FH = 240, 135
OUT = os.path.join(os.path.dirname(__file__), '..')


def ghost(cv, P, parts, tone, edge_col):
    """after-image: flat wash silhouette with a thin outer edge, no inner seams"""
    m = np.zeros((cv.H, cv.W), bool)
    for p in parts:
        if not p.role.startswith('line'):
            m |= cv.mask(p.polys, p.thr)
    cv.put(m, tone)
    cv.put(m & ~shift(m, 1, -1), edge_col)


def crag_left(cv, P, y):
    col = P['bg'][1] if P['name'] == 'basalt' else P['bg'][2]
    S.ridge(cv, P, [(-4, y - 8), (12, y - 20), (22, y - 17), (34, y - 34), (42, y - 30), (52, y - 42), (60, y - 26),
                    (74, y - 18), (92, y - 10), (110, y - 6)], col)


def crag_right(cv, P, y):
    col = P['bg'][1] if P['name'] == 'basalt' else P['bg'][2]
    S.ridge(cv, P, [(130, y - 4), (150, y - 12), (168, y - 10), (182, y - 28), (192, y - 24), (204, y - 46),
                    (214, y - 40), (226, y - 52), (236, y - 30), (246, y - 24)], col)


def frame1(P):
    """Stance: wide shot, low collected stance under the towering beast"""
    cv = Canvas(FW, FH)
    S.background(cv, P, 11, disc=(104, 50, 30))
    crag_left(cv, P, 116)
    crag_right(cv, P, 116)
    S.ground(cv, P, 116, seed=4)
    S.ground_shadow(cv, P, 165, 117, 46)
    S.ground_shadow(cv, P, 52, 117, 24)
    render_figure(cv, F.beast(Xf(1.0, 128, 16)), P, light=(-1, -1))
    render_figure(cv, F.warrior(F.pose_stance(), Xf(0.74, 54, 42)), P, light=(1, -1), rim2=False)
    S.frame_border(cv, P)
    return cv


def frame2(P):
    """Dash: Dutch angle, explosive lunge, cloak streaming, speed strokes"""
    cv = Canvas(FW, FH)
    S.background(cv, P, 21)
    rot = -0.13
    S.ground(cv, P, 128, 100, seed=5)
    u = (np.cos(rot), np.sin(rot))
    S.speed_lines(cv, P, 18, 3, (-20, 10, 200, 110), rot, cols=[P['rim2'], P['gold_dk'] if P['name']=='basalt' else P['bg'][1]], lmin=18, lmax=70)
    # beast's planted claw and horned head entering at the right edge
    render_figure(cv, F.beast(Xf(1.45, 236, -12, rot=rot * 0.6, pivot=(40, 60))), P, light=(-1, -1))
    wx = Xf(1.0, 96, 30, rot=rot, pivot=(0, 60))
    far = (P['bg'][2], P['gold_dk']) if P['name'] == 'parch' else (P['bg'][3], P['gold_dk'])
    near = (P['bg'][1], P['rim2']) if P['name'] == 'parch' else (P['bg'][2], P['rim2'])
    for k, (tone, ec) in ((52, far), (27, near)):
        ghost(cv, P, F.warrior(F.pose_lunge(), Xf(1.0, 96 - k, 30 + k * 0.13, rot=rot, pivot=(0, 60))), tone, ec)
    render_figure(cv, F.warrior(F.pose_lunge(), wx), P, light=(1, -1), rim2=False)
    # dust kicked from the back foot
    rng = np.random.default_rng(9)
    foot = wx.pt((-44, 93))
    for i in range(14):
        c = foot + A([rng.uniform(-22, 2), rng.uniform(-6, 3)])
        m = cv.mask(ellipse(c, rng.uniform(0.8, 2.4), rng.uniform(0.6, 1.4)))
        cv.put(m, P['rim2'] if i % 3 else P['gold_lo'])
    S.speed_lines(cv, P, 6, 8, (-10, 30, 90, 110), rot, cols=[P['gold_hi'], P['rim']], lmin=20, lmax=44)
    S.frame_border(cv, P)
    return cv


def frame3(P):
    """Cut: close graphic shot, one clean diagonal stroke through the beast, sparks"""
    cv = Canvas(FW, FH)
    S.background(cv, P, 31)
    bx = Xf(2.05, 92, 4)
    render_figure(cv, F.beast(bx, clean=True), P, light=(-1, -1), depth=7)
    a, b = A([246.0, -4.0]), A([-6.0, 141.0])
    pts = [a, a + (b - a) * 0.3 + A([-3, -2]), a + (b - a) * 0.7 + A([-2, -1]), b]
    S.slash(cv, P, pts, 5.0)
    # sparks where the stroke bites the hide
    for t, sd in ((0.33, 1), (0.48, 2), (0.6, 3)):
        o = a + (b - a) * t
        S.sparks(cv, P, o, 16, sd, r=(3, 22))
    S.frame_border(cv, P)
    return cv


def frame4(P):
    """Silence: the swordsman, back to the beast, slides the blade home; the beast's top half slips"""
    cv = Canvas(FW, FH)
    S.background(cv, P, 41, disc=(186, 46, 24))
    crag_left(cv, P, 116)
    S.ground(cv, P, 116, seed=6)
    S.ground_shadow(cv, P, 72, 117, 46)
    s, ox, oy = 0.98, 26, 18
    X = Xf(s, ox, oy)
    a, b = X.pt((100, 14)), X.pt((-22, 62))
    upper = S.half_plane(cv, a, b, True)
    d = (b - a) / np.linalg.norm(b - a)
    nup = A([d[1], -d[0]]) if d[1] * 0 + (-d[0]) < 0 else A([-d[1], d[0]])
    if nup[1] > 0:
        nup = -nup
    off = d * 15.0 + nup * 3.0
    low = render_figure(cv, F.beast(X), P, light=(-1, -1), clip=~upper)
    X2 = Xf(s, ox + off[0], oy + off[1])
    upper2 = S.half_plane(cv, a + off, b + off, True)
    up = render_figure(cv, F.beast(X2), P, light=(-1, -1), clip=upper2)
    # raw face of the cut on the lower piece, lips glowing cinnabar
    face = cv.line_mask([a, b], 2.6) & low
    cv.put(face, P['cin'])
    lip = cv.line_mask([a - nup * 0.6, b - nup * 0.6], 1.0) & low
    cv.put(lip, P['cin_hi'])
    cv.put(cv.line_mask([a + nup * 0.2, b + nup * 0.2], 0.8) & low & face, P['gold_hi'])
    lip2 = cv.line_mask([a + off, b + off], 1.6) & up
    cv.put(lip2, P['cin_lo'])
    # a few drops falling from the seam
    rng = np.random.default_rng(4)
    for i in range(7):
        t = rng.uniform(0.15, 0.8)
        p = a + (b - a) * t + A([rng.uniform(-1, 1), rng.uniform(4, 14)])
        m = cv.mask(sweep([p - A([0, 2.5]), p], [0, 1.6], 4))
        cv.put(m & ~low & ~up, P['cin'])
    S.ground_shadow(cv, P, 198, 117, 16)
    render_figure(cv, F.warrior(F.pose_sheathe(), Xf(0.74, 198, 42)), P, light=(1, -1), rim2=False)
    S.frame_border(cv, P)
    return cv


FRAMES = [(frame1, '1 · СТОЙКА', 'общий план: низкая собранная стойка'),
          (frame2, '2 · РЫВОК', 'наклонный план: взрывной выпад'),
          (frame3, '3 · РАЗРЕЗ', 'крупный план: один чистый росчерк'),
          (frame4, '4 · ТИШИНА', 'клинок в ножнах, зверь сползает по срезу')]


def sheet(path, scale=3):
    pad, gap = 28, 18
    fw, fh = FW * scale, FH * scale
    strip_h = 56 + fh + 50
    Wt = pad * 2 + fw * 4 + gap * 3
    Ht = 110 + strip_h * 2 + 30
    im = Image.new('RGB', (Wt, Ht), (11, 11, 12))
    d = ImageDraw.Draw(im)
    fT, fH_, fC, fS = font('palab.ttf', 40), font('palab.ttf', 26), font('palab.ttf', 22), font('pala.ttf', 18)
    d.text((pad, 30), 'СТИЛЬ БОГА МЕЧА · «МЕЧ СВЕТА»', font=fT, fill=(226, 191, 106))
    d.text((pad + 760, 46), 'мини-катсцена, 4 кадра · пробник стиля Воина v3', font=fS, fill=(150, 130, 95))
    for si, (P, title) in enumerate(((BASALT, 'I · ТЁМНЫЙ БАЗАЛЬТ + АНТИЧНОЕ ЗОЛОТО И КИНОВАРЬ'),
                                     (PARCH, 'II · ПРОКУРЕННЫЙ ПЕРГАМЕНТ + ЧЁРНАЯ ТУШЬ, ЗОЛОТО И КИНОВАРЬ'))):
        y0 = 110 + si * strip_h
        gold = tuple(int(c) for c in P['gold'])
        d.text((pad, y0 + 10), title, font=fH_, fill=gold)
        for i, (fn, cap, sub) in enumerate(FRAMES):
            cv = fn(P)
            x = pad + i * (fw + gap)
            im.paste(cv.pil(scale), (x, y0 + 56))
            d.text((x, y0 + 56 + fh + 10), cap, font=fC, fill=gold)
            d.text((x + 170, y0 + 56 + fh + 14), sub, font=fS, fill=(150, 130, 95))
    im.save(path)
    return im


def sheet_parch(path, scale=4):
    P = PARCH
    pad, gap = 32, 24
    fw, fh = FW * scale, FH * scale
    Wt = pad * 2 + fw * 2 + gap
    Ht = 120 + (fh + 60) * 2 + 10
    im = Image.new('RGB', (Wt, Ht), (14, 10, 7))
    d = ImageDraw.Draw(im)
    gold = tuple(int(c) for c in P['gold'])
    d.text((pad, 30), 'СТИЛЬ БОГА МЕЧА · «МЕЧ СВЕТА»', font=font('palab.ttf', 44), fill=tuple(int(c) for c in P['gold_hi']))
    d.text((pad, 84), 'мини-катсцена Воина · прокуренный пергамент, чёрная тушь, золото и киноварь', font=font('pala.ttf', 22),
           fill=(190, 160, 115))
    for i, (fn, cap, sub) in enumerate(FRAMES):
        x = pad + (i % 2) * (fw + gap)
        y = 120 + (i // 2) * (fh + 60)
        im.paste(fn(P).pil(scale), (x, y))
        d.text((x, y + fh + 12), cap, font=font('palab.ttf', 26), fill=gold)
        d.text((x + 200, y + fh + 17), sub, font=font('pala.ttf', 21), fill=(190, 160, 115))
    im.save(path)


if __name__ == '__main__':
    import sys
    if 'both' in sys.argv:
        sheet(os.path.join(OUT, 'cutscene_v3_2styles.png'))
    sheet_parch(os.path.join(OUT, 'cutscene_v3_parchment.png'))
