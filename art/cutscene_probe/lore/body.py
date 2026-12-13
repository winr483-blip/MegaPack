"""People in costume. Same joint rig as the accepted scenes (figure units: 100 tall, soles at y=100, facing +x),
but every part is a shaded form in its own material, lit from the shot's key light, instead of a black cut-out.

draw(img, J, X, C, light, rim_col) - J joints, X figure->screen transform, C a costume (dict of ramps + extras)."""
import numpy as np
from kit import A, raster, paint, rim, sweep, blob, ellipse, lerp, Xf  # noqa: F401
from figures import HEAD  # noqa: E402


def unit(v):
    v = A(v, float)
    return v / (np.linalg.norm(v) + 1e-9)


def perp(v):
    return A([-v[1], v[0]])


# ------------------------------------------------------------------ materials (shadow -> light)
SKIN_SHADE = [(30, 18, 18), (52, 32, 28), (82, 54, 44), (116, 80, 62), (150, 108, 82)]
SKIN = [(44, 26, 24), (86, 54, 44), (140, 92, 70), (196, 140, 104), (232, 184, 144)]
HAIR = [(10, 10, 14), (20, 20, 26), (34, 32, 38), (56, 50, 56), (90, 80, 82)]
STEEL = [(40, 44, 52), (86, 92, 104), (150, 158, 170), (210, 216, 224), (246, 248, 250)]
GOLD = [(60, 36, 14), (120, 80, 30), (190, 140, 60), (240, 200, 110), (255, 236, 170)]
DARK = [(8, 8, 12), (16, 16, 22), (28, 28, 36), (44, 42, 52), (70, 66, 76)]
LEATHER = [(18, 12, 12), (36, 24, 22), (60, 40, 32), (90, 62, 46), (128, 92, 66)]

COSTUMES = {
    # the Sword master: vermilion haori with gold ties over black hakama; the red cord on his hilt
    'sword': dict(coat=[(46, 12, 22), (98, 24, 34), (160, 42, 42), (222, 92, 58), (255, 168, 104)], legs=DARK,
                  cloak=[(46, 12, 22), (98, 24, 34), (160, 42, 42), (222, 92, 58), (255, 168, 104)],
                  belt=GOLD, hilt=[(40, 8, 12), (96, 20, 24), (170, 40, 36), (220, 80, 56), (250, 140, 90)],
                  hand=SKIN, hair=HAIR, boots=DARK, extras=('ties',)),
    # sword students: grey training cloth, wooden practice swords on some
    'student': dict(coat=[(22, 24, 30), (44, 46, 56), (74, 76, 88), (110, 110, 120), (150, 148, 154)], legs=DARK,
                    belt=DARK, hilt=LEATHER, hand=SKIN, hair=HAIR, boots=DARK, extras=()),
    # the Water master: straw kasa and a straw mino cape over jade cloth
    'water': dict(coat=[(8, 30, 32), (14, 48, 50), (24, 82, 80), (46, 128, 118), (110, 196, 176)], legs=DARK,
                  cloak=[(40, 30, 16), (78, 60, 30), (122, 96, 50), (170, 136, 76), (214, 180, 110)],
                  belt=DARK, hilt=DARK, hand=SKIN, hair=HAIR, boots=DARK, extras=('kasa', 'mino')),
    # the North master: grey wolf-fur mantle with a hood, white scarf, dark leather
    'north': dict(coat=LEATHER, legs=[(12, 12, 16), (24, 24, 30), (40, 38, 46), (60, 56, 64), (88, 82, 88)],
                  cloak=[(30, 32, 38), (60, 62, 70), (104, 104, 110), (156, 154, 156), (212, 210, 206)],
                  scarf=[(70, 74, 86), (130, 136, 148), (186, 190, 200), (226, 228, 232), (250, 250, 252)],
                  belt=DARK, hilt=LEATHER, hand=LEATHER, hair=HAIR, boots=DARK, extras=('hood', 'fur', 'scarf')),
    # the pilgrim (the player): dusty hooded travel cloak, staff, a bundle on the back
    'pilgrim': dict(coat=[(26, 22, 22), (48, 40, 36), (76, 64, 54), (110, 94, 76), (150, 130, 104)],
                    legs=[(16, 14, 16), (30, 26, 28), (48, 42, 42), (70, 62, 58), (98, 88, 80)],
                    cloak=[(30, 24, 20), (56, 44, 34), (88, 70, 52), (124, 100, 72), (164, 136, 98)],
                    belt=LEATHER, hilt=LEATHER, hand=SKIN, hair=HAIR, boots=LEATHER, extras=('hood',)),
}


def costume(name, **over):
    C = dict(COSTUMES[name])
    C.update(over)
    return C


# ------------------------------------------------------------------ geometry in figure units
def head_pts(J, pts, scale=1.18):
    hc = A(J['head'], float)
    hr = J.get('head_rot', 0.0)
    face = J.get('face', 1)
    cr, sr = np.cos(hr), np.sin(hr)
    return [hc + scale * A([x * face * cr - y * sr * face, x * sr + y * cr]) for x, y in pts]


def sword_geo(sw):
    """pommel K, direction ang; returns hilt poly, guard poly, blade poly (figure units) and tip"""
    K = A(sw['K'], float)
    u = A([np.cos(sw['ang']), np.sin(sw['ang'])])
    nv = perp(u)
    T = K + u * sw.get('tsuka', 12)
    hilt = sweep([K, T], [2.7, 2.5], 4)
    guard = ellipse(T, 1.1, sw.get('tsuba_r', 3.0), sw['ang'])
    L = sw.get('blade', 42)
    sori = sw.get('sori', 0.08)
    blade, tip = None, T
    if not sw.get('sheath') and L > 1:
        broken = sw.get('broken', False)
        ts = (0.0, 0.35, 0.7, 0.93, 1.0)
        pts = [T + u * L * t - nv * sori * L * t * t for t in ts]
        ws = [2.2, 2.1, 1.9, 1.4, 1.2 if broken else 0.0]
        blade = sweep(pts, ws, 12, (False, False))
        tip = pts[-1]
    return hilt, guard, blade, tip, K, T, u


def parts(J, C):
    """(material, polys in figure units, kind) back to front"""
    out = []
    ad = lambda mat, polys, kind='': out.append((mat, polys, kind))
    ex = C.get('extras', ())
    for pts, ws in J.get('cloak_s', []):
        ad('cloak' if 'cloak' in C else 'coat', sweep(pts, ws, 12, (True, False)), 'cloth')
    if 'hood' not in ex and 'kasa' not in ex and 'hair' in J:
        h = J['hair']
        ad('hair', sweep(h, np.linspace(4.2, 0.0, len(h)), 10, (True, False)))

    def arm(s, e, w, hand_dir=None, drop=(0, 7), fist=True, **_):
        s, e, w = A(s, float), A(e, float), A(w, float)
        ad('coat', sweep([s, e], [7.6, 6.4], 8))
        a, b = lerp(s, e, 0.35), lerp(e, w, 0.35)
        D = A(drop, float)
        ad('coat', blob([a, lerp(a, b, 0.5) - perp(unit(b - a)), b, b + D * 0.8, lerp(a, b, 0.6) + D * 1.15, a + D * 0.55], 8))
        ad('hand' if C.get('hand') is not None else 'coat', sweep([e, w], [4.4, 3.2], 8), 'forearm')
        hd = unit(hand_dir if hand_dir is not None else w - e)
        if fist:
            ad('hand', ellipse(w + hd * 2.2, 3.0, 2.4, np.arctan2(hd[1], hd[0])), 'fist')
        else:
            ad('hand', sweep([w, w + hd * 3.5, w + hd * 6.2], [3.4, 3.2, 1.0], 6), 'fist')

    def leg(h, k, a, t, flare=14.0):
        h, k, a, t = (A(v, float) for v in (h, k, a, t))
        ad('boots', sweep([a, t], [3.8, 2.6], 6), 'foot')
        ad('boots', sweep([a + unit(a - t) * 1.2 + A([0, -1.0]), a + unit(a - t) * 2.0], [3.2, 2.0], 4), 'foot')
        hem = a + unit(k - a) * 1.5
        ad('legs', sweep([h, k, lerp(k, hem, 0.55), hem], [9.0, 10.0, 11.5, flare], 10, (True, False)), 'leg')

    if J.get('far_arm') is not None:
        arm(*J['far_arm'], **J.get('far_arm_kw', {}))
    sw = J.get('sword')
    if sw is not None and J.get('sword_behind'):
        sword(ad, sw)
    leg(*J['far_leg'], flare=C.get('flare', 14.0))
    hn, kn = A(J['near_leg'][0]), A(J['near_leg'][1])
    hf, kf = A(J['far_leg'][0]), A(J['far_leg'][1])
    ad('legs', blob([A(J['pelvis']) + A([0, -3]), lerp(hn, kn, 0.6) + A([2, 0]), lerp(hf, kf, 0.6) + A([-2, 0])], 8))
    leg(*J['near_leg'], flare=C.get('flare', 14.0))
    neck, chest, waist, pelvis = (A(J[k], float) for k in ('neck', 'chest', 'waist', 'pelvis'))
    if 'mino' in ex:                                   # the straw cape sits over the back, below the shoulders
        bk = -perp(unit(pelvis - neck)) * J.get('face', 1)
        ad('cloak', blob([neck + bk * 2, chest + bk * 9, waist + bk * 10 + A([0, 6]), waist + A([0, 8]) - bk * 2,
                          chest - bk * 5, neck - bk * 2], 8), 'mino')
    ad('coat', sweep([neck, chest, waist, pelvis], J.get('torso_w', [6.5, 13.5, 10.5, 12.0]), 10), 'torso')
    sd = unit(pelvis - chest)
    ob = waist + sd * 2.5
    ad('belt', sweep([ob - perp(sd) * 6.6, ob + perp(sd) * 6.6], [3.2, 3.2], 4), 'belt')
    if 'fur' in ex:                                     # wolf-fur mantle over the shoulders
        bk = -perp(unit(waist - neck)) * J.get('face', 1)
        ad('cloak', blob([neck + A([0, -2]), chest + bk * 9, chest + bk * 8 + A([0, 6]), chest + A([0, 5]),
                          chest - bk * 6 + A([0, 2]), neck - bk * 4], 8), 'fur')
    if 'scarf' in ex:
        ad('scarf', sweep([neck + A([-3, 1]), neck + A([3, 2])], [4.4, 4.4], 4), 'scarf')
    ad('skin_shade' if ('hood' in ex or 'kasa' in ex) else 'skin', blob(head_pts(J, HEAD), 8), 'head')
    ad('hair', sweep(head_pts(J, [(3.0, -1.6), (4.4, -1.8)]), [1.1, 1.1], 2, (False, False)), 'eye')
    if 'hood' not in ex and 'kasa' not in ex:
        ad('hair', blob(head_pts(J, [(-6.0, 0.5), (-5.6, -4.6), (-2.0, -7.2), (2.8, -7.0), (5.4, -4.4), (3.2, -4.6),
                                     (0.5, -3.8), (-2.6, -2.2), (-3.8, 1.2)]), 8))
        ad('hair', sweep(head_pts(J, [(-2.5, -6.5), (-4.5, -9.2), (-7.0, -9.4)]), [3.6, 3.0, 1.8], 6))
    if 'hood' in ex:
        ad('cloak', blob(head_pts(J, [(-8.0, 5.0), (-8.4, -3.0), (-4.0, -9.0), (2.6, -9.4), (6.8, -6.0), (7.0, -3.6),
                                      (3.6, -4.6), (0.4, -3.8), (-1.6, -1.0), (-2.4, 3.4), (-1.0, 7.4), (-5.0, 8.0)]), 8), 'hood')
    if 'kasa' in ex:
        tilt = J.get('kasa_tilt', 0.08)
        hp = head_pts(J, [(-16.0, -1.0 + tilt * 16), (0.0, -11.5), (16.0, -1.0 - tilt * 16), (15.0, 0.4 - tilt * 15),
                          (0.0, -3.4), (-15.0, 0.4 + tilt * 15)])
        ad('cloak', [np.asarray(hp)], 'kasa')
    if 'saya' in J:
        s0, s1 = (A(p, float) for p in J['saya'])
        ad('legs', sweep([s0, lerp(s0, s1, 0.5) + A([0, 1.0]), s1], [2.8, 2.7, 2.5], 8), 'saya')
    if sw is not None and not J.get('sword_behind'):
        sword(ad, sw)
    if J.get('near_arm') is not None:
        arm(*J['near_arm'], **J.get('near_arm_kw', {}))
    if 'ties' in ex:                                    # gold haori ties on the chest
        ad('belt', sweep([chest + A([2, -3]), chest + A([4, 1]), chest + A([3, 4])], [1.3, 1.3, 1.0], 6), 'ties')
    return out


def sword(ad, sw):
    hilt, guard, blade, tip, K, T, u = sword_geo(sw)
    if blade is not None:
        ad('steel', blade, 'blade')
    ad('hilt', hilt, 'hilt')
    ad('belt' if sw.get('gold', True) else 'hilt', guard, 'guard')


MATS = dict(steel=STEEL)


def draw(img, J, X, C, light=(-0.8, -0.45), rim_col=None, rim_side=(-1, 0), dim=1.0, R=None, lz=0.4):
    """paints the figure onto img (screen). Returns the union mask and the blade tip on screen."""
    s = X.s
    R = R if R is not None else max(2.0, 4.0 * s)
    union = np.zeros(img.shape[:2], bool)
    tip = None
    for mat, polys, kind in parts(J, C):
        m = raster(X(polys))
        if not m.any():
            continue
        ramp = C.get(mat) or MATS.get(mat) or C['coat']
        if dim != 1.0:
            ramp = [tuple(int(c * dim) for c in t) for t in ramp]
        rr = R * (0.5 if kind in ('blade', 'hilt', 'foot', 'forearm', 'fist', 'ties', 'saya') else 1.0)
        if mat in ('skin', 'skin_shade'):
            ramp = SKIN if mat == 'skin' else SKIN_SHADE
        paint(img, m, ramp, light=light, R=rr, outline=kind not in ('blade', 'ties', 'eye'), lz=lz)
        union |= m
    sw = J.get('sword')
    if sw is not None:
        tip = X.pt(sword_geo(sw)[3])
    if rim_col is not None:
        rim(img, union, rim_col, rim_side)
    return union, tip
