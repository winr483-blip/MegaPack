"""Hand-authored figures: the swordsman (joint rig + clothing) and the horned beast."""
import numpy as np
from lib import sweep, blob, poly, ellipse, catmull, Part, circle

A = np.array


def lerp(a, b, t):
    return A(a, float) + (A(b, float) - A(a, float)) * t


def unit(v):
    v = A(v, float)
    return v / (np.linalg.norm(v) + 1e-9)


def perp(v):
    return A([-v[1], v[0]])


def ridges(pts, widths, ts, frac=0.8, n=12):
    """short cross lines on a sweep (horn rings, wrap on a hilt)"""
    C = catmull(pts, n)
    m = len(pts)
    u = np.linspace(0, m - 1, len(C))
    w = np.interp(u, np.arange(m), widths)
    out = []
    for t in ts:
        k = int(t * (len(C) - 1))
        k = min(max(k, 1), len(C) - 2)
        d = unit(C[k + 1] - C[k - 1])
        nv = perp(d)
        hw = w[k] / 2 * frac
        out += sweep([C[k] - nv * hw + d * 0.6, C[k], C[k] + nv * hw - d * 0.6], [0.9, 1.0, 0.9], 6, (False, False))
    return out


# =================================================================== swordsman
HEAD = [(-5.6, -1.0), (-4.6, -4.6), (-1.5, -6.6), (2.2, -6.2), (4.6, -4.2), (5.3, -1.6), (6.7, 0.9),
        (5.5, 2.0), (5.6, 3.0), (4.9, 4.6), (2.4, 6.2), (-0.6, 6.0), (-3.6, 3.8)]


def sword_parts(K, ang, sori=0.10, tsuka=13.0, blade=44.0, sheath=False, X=None, tsuba_r=3.2):
    """K = pommel point, ang = direction (radians) from pommel to tip"""
    u = A([np.cos(ang), np.sin(ang)])
    nv = perp(u)
    T = K + u * tsuka
    parts = []
    parts.append(Part(X(sweep([K, T], [2.7, 2.5], 4)), 'hilt', sep=True))
    parts.append(Part(X(ridges([K, T], [2.7, 2.5], [0.25, 0.5, 0.75], 1.0)), 'line_gold', thr=0.4))
    if not sheath:
        pts = [T + u * blade * t - nv * sori * blade * (t * t) for t in (0.0, 0.35, 0.7, 0.93, 1.0)]
        parts.append(Part(X(sweep(pts, [2.1, 2.0, 1.8, 1.3, 0.0], 14, (False, False))), 'blade', sep=False, thr=0.42))
    parts.append(Part(X(ellipse(T, 1.1, tsuba_r, ang)), 'gold', sep=False))
    return parts, T, u, nv


def warrior(J, X, sword=True):
    """J: joints in figure units (standing height 100, facing +x). X: Xf to pixels."""
    P = []
    ad = lambda polys, role='body', **k: P.append(Part(X(polys), role, **k))
    wind = A(J.get('wind', (-1, 0)), float)

    # -- cloak / haori tails (behind)
    for pts, ws in J.get('cloak_s', []):
        ad(sweep(pts, ws, 12, (True, False)), 'body')
    if 'cloak' in J and 'cloak_s' not in J:
        ad(blob(J['cloak'], 12), 'body')
        for fl in J.get('cloak_folds', []):
            P.append(Part(X(sweep(fl, [1.0] * len(fl), 8, (False, False))), 'line', thr=0.4))
    # -- headband tails
    for rb in (J.get('ribbons', []) if J.get('use_ribbons') else []):
        ad(sweep(rb, np.linspace(2.4, 0.5, len(rb)), 10), 'body')
    # -- hair tail
    if 'hair' in J:
        h = J['hair']
        ad(sweep(h, np.linspace(4.6, 0.0, len(h)), 10, (True, False)), 'body')

    def arm(s, e, w, hand_dir=None, drop=(0, 7), sleeve=True, fist=True, hi=False):
        s, e, w = A(s, float), A(e, float), A(w, float)
        if sleeve:
            ad(sweep([s, e], [7.8, 6.6], 8), 'sleeve', hi=hi)
            pv = perp(unit(e - s))
            P.append(Part(X(sweep([lerp(s, e, 0.25) + pv * 1.6, lerp(s, e, 0.85) + pv * 0.8], [0.9, 0.9], 4,
                                  (False, False))), 'line', thr=0.42))
            a = lerp(s, e, 0.35)
            b = lerp(e, w, 0.35)
            D = A(drop, float)
            ad(blob([a, lerp(a, b, 0.5) + perp(unit(b - a)) * -1.0, b, b + D * 0.8, lerp(a, b, 0.6) + D * 1.15,
                     a + D * 0.55], 8), 'sleeve', sep=False)
        ad(sweep([e, w], [4.6, 3.3], 8), 'body', hi=hi)
        hd = unit(hand_dir if hand_dir is not None else w - e)
        if fist:
            ad(ellipse(w + hd * 2.4, 3.1, 2.5, np.arctan2(hd[1], hd[0])), 'body')
        else:
            # open hand: palm + fingers as one tapered blade
            ad(sweep([w, w + hd * 3.5, w + hd * 6.5], [3.6, 3.4, 1.0], 6), 'body')
            ad(sweep([w + hd * 1.5, w + hd * 2.5 + perp(hd) * 2.6], [1.8, 1.0], 4), 'body', sep=False)

    def leg(h, k, a, t, flare=15.5, hi=False):
        h, k, a, t = (A(v, float) for v in (h, k, a, t))
        ad(sweep([a, t], [3.6, 2.4], 6), 'body')
        ad(sweep([a + unit(a - t) * 1.2 + A([0, -1.0]), a + unit(a - t) * 2.0], [3.2, 2.0], 4), 'body', sep=False)
        hem = a + unit(k - a) * 1.5
        mid = lerp(k, hem, 0.55)
        ad(sweep([h, k, mid, hem], [9.0, 10.2, 12.4, flare], 10, (True, False)), 'body', hi=hi)
        sd = perp(unit(hem - k))
        for o in (-0.27, 0.05, 0.3):
            q = [lerp(h, k, 0.55) + sd * o * 6, k + sd * o * 9, hem + sd * o * flare * 0.9 - unit(hem - k) * 0.8]
            P.append(Part(X(sweep(q, [0.9, 1.0, 1.1], 8, (False, False))), 'line', thr=0.42))

    # far side first
    if J.get('far_arm') is not None:
        arm(*J['far_arm'], **J.get('far_arm_kw', {}))
    if 'saya_back' in J:
        s0, s1 = J['saya_back']
        ad(sweep([s0, lerp(s0, s1, 0.5) + A([0, 1.2]), s1], [2.9, 2.8, 2.6], 8), 'body')
        ad(ellipse(s1, 1.6, 1.6), 'gold', sep=False)
    leg(*J['far_leg'], flare=J.get('flare_far', 15.5))
    if J.get('panel', True):
        hn, kn = A(J['near_leg'][0]), A(J['near_leg'][1])
        hf, kf = A(J['far_leg'][0]), A(J['far_leg'][1])
        ad(blob([J['pelvis'] + A([0, -3]), lerp(hn, kn, 0.6) + A([2, 0]), lerp(hf, kf, 0.6) + A([-2, 0])], 8), 'body',
           sep=False)
    leg(*J['near_leg'], hi=True, flare=J.get('flare_near', 15.5))
    # torso
    neck, chest, waist, pelvis = (A(J[k], float) for k in ('neck', 'chest', 'waist', 'pelvis'))
    ad(sweep([neck, chest, waist, pelvis], J.get('torso_w', [6.5, 13.5, 10.5, 12.0]), 10), 'body', sep=False)
    # obi
    sd = unit(pelvis - chest)
    ob = waist + sd * 2.5
    pv = perp(sd)
    ad(sweep([ob - pv * 6.8, ob + pv * 6.8], [3.6, 3.6], 4), 'body')
    # collar
    hc = A(J['head'], float)
    fwd = A([1.0, 0.0]) if J.get('face', 1) > 0 else A([-1.0, 0.0])
    P.append(Part(X(sweep([neck + fwd * 1.5, lerp(neck, chest, 0.5) + fwd * 4.0, waist + fwd * 2.5], [1.0, 1.0, 1.0], 8,
                          (False, False))), 'line', thr=0.4))
    # head
    hr = J.get('head_rot', 0.0)
    cr, sr = np.cos(hr), np.sin(hr)
    face = J.get('face', 1)
    HS = 1.18
    hq = lambda pts: [hc + HS * A([x * face * cr - y * sr * face, x * sr + y * cr]) for x, y in pts]
    ad(blob(hq(HEAD), 8), 'body')
    # hair: swept-back mass + topknot, a lock falling over the brow
    ad(blob(hq([(-6.0, 0.5), (-5.6, -4.6), (-2.0, -7.2), (2.8, -7.0), (5.4, -4.4), (3.2, -4.6), (0.5, -3.8),
                (-2.6, -2.2), (-3.8, 1.2)]), 8), 'body', sep=False)
    ad(sweep(hq([(-2.5, -6.5), (-4.5, -9.2), (-7.5, -9.6)]), [3.4 * HS, 2.8 * HS, 1.6 * HS], 6), 'body', sep=False)
    ad(sweep(hq([(4.0, -6.0), (6.4, -3.6), (6.2, -1.2)]), [1.6, 1.2, 0.2], 6, (True, False)), 'body', sep=False)
    # headband
    P.append(Part(X(sweep(hq([(5.0, -3.6), (1.0, -4.4), (-5.8, -2.8)]),
                          [1.2, 1.2, 1.2], 6, (False, False))), 'line_gold', thr=0.45))
    # eye glint
    P.append(Part(X(sweep(hq([(3.4, -1.1), (4.6, -1.3)]), [0.9, 0.9], 2, (False, False))), 'line_rim', thr=0.4))
    def saya():
        s0, s1 = J['saya']
        ad(sweep([s0, lerp(s0, s1, 0.5) + A([0, 1.0]), s1], [2.9, 2.8, 2.6], 8), 'body')
        ad(ellipse(s1, 1.6, 1.6), 'gold', sep=False)
        ad(ellipse(s0, 1.0, 1.9, np.arctan2(*(A(s1, float) - A(s0, float))[::-1])), 'gold', sep=False)  # koiguchi

    if 'saya' in J and not J.get('saya_front'):
        saya()
    if J.get('near_arm') is not None:
        arm(*J['near_arm'], hi=True, **J.get('near_arm_kw', {}))
    if sword and 'sword' in J:
        sp, T, u, nv = sword_parts(X=X, **J['sword'])
        P.extend(sp)
    if 'glint' in J:
        g = A(J['glint'], float)
        ad(sweep([g + A([-1.5, 0.3]), g + A([4, -0.6]), g + A([9, -1.8])], [1.8, 1.4, 0], 6, (False, False)), 'blade', sep=False)
    if 'saya' in J and J.get('saya_front'):  # blade sliding home: the scabbard hides what is inside
        saya()
    if J.get('near_arm_over') is not None:  # hand that grips over the hilt
        arm(*J['near_arm_over'], **J.get('near_arm_over_kw', {}))
    return P


# ---------------------------------------------------------------- poses (units, facing +x, sole y=100)
def pose_stance():
    """iai: low, collected, right hand on the hilt, blade still in the saya"""
    return dict(
        head=(13, 25), neck=(9.5, 31), chest=(7, 40), waist=(3, 52), pelvis=(1, 60),
        near_leg=[(4, 61), (21, 73), (24, 97.5), (31, 100)],
        far_leg=[(-2, 60), (-15, 76), (-27, 96), (-21, 100.0)],
        near_arm=[(9, 35), (20, 42), (19.5, 50.5)], near_arm_kw=dict(hand_dir=(0.5, 0.6), drop=(-3, 6)),
        far_arm=[(6, 35), (2, 47), (8, 55)], far_arm_kw=dict(hand_dir=(1, 0.3), drop=(-3, 6)),
        saya=[(9, 56), (-34, 66)],
        sword=dict(K=A([23.6, 52.6]), ang=np.radians(167), sheath=True, tsuka=15),
        hair=[(9, 20), (0, 19), (-8, 22), (-15, 21), (-20, 24)],
        ribbons=[[(7, 22), (-1, 25), (-8, 24), (-15, 28), (-21, 27)]],
        cloak_s=[([(8, 30), (0, 33), (-8, 38), (-18, 40), (-28, 38), (-40, 42)], [6, 10, 12, 11, 8, 0]), ([(3, 38), (-5, 47), (-15, 51), (-26, 49), (-34, 53)], [6, 9, 8, 6, 0])],
        cloak=[(8, 29), (2, 31), (-3, 40), (-8, 52), (-12, 60), (-24, 57), (-31, 62), (-36, 56), (-44, 58), (-40, 50),
               (-30, 46), (-20, 38), (-10, 32)],
        cloak_folds=[[(-2, 36), (-12, 46), (-26, 52)], [(-6, 34), (-20, 42), (-34, 50)]],
        wind=(-1, 0),
    )


def pose_lunge():
    """explosive dash: torso pitched forward, hand on the hilt, blade just leaving the saya"""
    return dict(
        head=(35, 30), neck=(29, 36), chest=(22, 42), waist=(13, 51), pelvis=(6, 58),
        head_rot=0.15,
        near_leg=[(9, 59), (28, 68), (33, 92), (42, 97)],
        far_leg=[(2, 58), (-16, 72), (-36, 88), (-45, 93)],
        near_arm=[(25, 40), (30, 49), (28.5, 55.5)], near_arm_kw=dict(hand_dir=(1, -0.1), drop=(-8, 1)),
        far_arm=[(21, 40), (13, 50), (14, 58)], far_arm_kw=dict(hand_dir=(1, 0.2), drop=(-8, 1)),
        saya=[(18, 58), (-24, 64)],
        sword=dict(K=A([31.9, 56.0]), ang=np.radians(172), sheath=True, tsuka=14),
        glint=(18, 58),
        hair=[(31, 25), (22, 23), (12, 24), (2, 20), (-8, 21)],
        ribbons=[[(30, 27), (20, 28), (10, 26), (-2, 29), (-14, 26)]],
        cloak_s=[([(26, 36), (14, 36), (0, 33), (-16, 29), (-32, 31), (-48, 25), (-62, 27)], [6, 10, 13, 13, 11, 7, 0]), ([(12, 41), (-4, 43), (-20, 45), (-36, 42), (-50, 46)], [5, 8, 8, 6, 0])],
        cloak=[(27, 35), (19, 37), (10, 44), (-2, 46), (-16, 44), (-30, 48), (-44, 44), (-58, 48), (-52, 40),
               (-62, 32), (-46, 32), (-32, 30), (-16, 32), (2, 32), (14, 31)],
        cloak_folds=[[(8, 38), (-10, 38), (-32, 38)], [(2, 43), (-18, 42), (-40, 42)]],
        wind=(-1, 0),
    )


def pose_slash():
    """follow-through of the draw cut: blade flung up-forward along the stroke"""
    return dict(
        head=(34, 31), neck=(28, 37), chest=(21, 43), waist=(12, 51), pelvis=(5, 58),
        head_rot=0.05,
        near_leg=[(8, 59), (27, 68), (32, 92), (41, 97)],
        far_leg=[(1, 58), (-16, 72), (-35, 88), (-44, 93)],
        near_arm=[(25, 40), (37, 35), (47, 28)], near_arm_kw=dict(hand_dir=(1, -0.7), drop=(-7, 2)),
        far_arm=[(21, 41), (10, 47), (-1, 50)], far_arm_kw=dict(hand_dir=(-1, 0.3), drop=(-7, 2), fist=False),
        saya=[(14, 56), (-24, 62)],
        sword=dict(K=A([45.0, 31.5]), ang=np.radians(-36), sori=0.08, tsuka=12, blade=46),
        hair=[(31, 26), (22, 25), (12, 26), (2, 22), (-8, 23)],
        ribbons=[[(30, 28), (20, 29), (10, 27), (-2, 30), (-14, 27)]],
        cloak_s=[([(26, 37), (14, 37), (0, 34), (-16, 30), (-32, 32), (-48, 26), (-62, 28)], [6, 10, 13, 13, 11, 7, 0]), ([(12, 42), (-4, 44), (-20, 46), (-36, 43), (-50, 47)], [5, 8, 8, 6, 0])],
        cloak=[(27, 35), (19, 37), (10, 44), (-2, 46), (-16, 44), (-30, 48), (-44, 44), (-58, 48), (-52, 40),
               (-62, 32), (-46, 32), (-32, 30), (-16, 32), (2, 32), (14, 31)],
        cloak_folds=[[(8, 38), (-10, 38), (-32, 38)], [(2, 43), (-18, 42), (-40, 42)]],
        wind=(-1, 0),
    )


def pose_plunge():
    """North: in the air above the beast's back, both hands on the hilt, blade driven straight down"""
    return dict(
        head=(3, 13), neck=(1, 20), chest=(0, 31), waist=(-1, 43), pelvis=(-2, 51),
        near_leg=[(1, 53), (13, 60), (8, 77), (14, 80)],
        far_leg=[(-5, 52), (-10, 70), (-18, 83), (-12, 86)],
        near_arm=[(4, 24), (12, 32), (9, 39)], near_arm_kw=dict(hand_dir=(-0.2, 1), drop=(-3, -6)),
        far_arm=[(-1, 24), (7, 33), (8, 41)], far_arm_kw=dict(hand_dir=(-0.2, 1), drop=(-3, -6)),
        sword=dict(K=A([8.5, 33.0]), ang=np.radians(90), sori=0.02, tsuka=13, blade=52),
        hair=[(-2, 7), (-5, 1), (-8, -5), (-8, -11)],
        cloak_s=[([(-1, 20), (-9, 15), (-17, 5), (-22, -5), (-23, -15)], [6, 10, 12, 9, 0]),
                 ([(-4, 30), (-14, 27), (-24, 21), (-33, 18)], [5, 8, 7, 0])],
        wind=(0, -1), panel=True,
    )


def pose_sheathe():
    """standing tall, back toward the beast, sliding the blade home"""
    return dict(
        head=(1, 12), neck=(0, 19), chest=(0, 30), waist=(0, 43), pelvis=(0, 52),
        near_leg=[(3, 53), (6, 75), (6, 97.5), (13, 100)],
        far_leg=[(-3, 53), (-8, 74), (-12, 97), (-5, 100)],
        near_arm=[(2, 24), (13, 34), (16, 44)], near_arm_kw=dict(hand_dir=(-0.2, 1), drop=(-2, 6)),
        far_arm=[(-1, 24), (-5, 36), (3, 47)], far_arm_kw=dict(hand_dir=(1, 0.3), drop=(-2, 6)),
        saya=[(4, 48), (-32, 62)],
        sword=dict(K=A([16.0, 41.0]), ang=np.radians(157), sori=0.06, tsuka=13, blade=8),
        hair=[(-3, 8), (-8, 10), (-13, 14), (-17, 16)],
        ribbons=[[(-4, 9), (-10, 13), (-16, 12), (-22, 16)]],
        cloak_s=[([(-1, 20), (-5, 32), (-8, 48), (-11, 64), (-16, 80), (-23, 88)], [6, 10, 12, 13, 11, 0]), ([(-4, 40), (-10, 58), (-18, 74), (-27, 80)], [5, 8, 8, 0])],
        cloak=[(-1, 18), (-5, 22), (-7, 40), (-9, 60), (-12, 80), (-20, 84), (-26, 80), (-30, 84), (-26, 70),
               (-20, 52), (-14, 34), (-6, 20)],
        cloak_folds=[[(-6, 30), (-11, 52), (-18, 76)]],
        wind=(-1, 0.2),
        panel=True,
    )


def pose_dive():
    """North: dropping from above-behind, blade driven down"""
    return dict(
        head=(10, 28), neck=(4, 33), chest=(0, 42), waist=(-6, 52), pelvis=(-10, 60),
        head_rot=0.5,
        near_leg=[(-8, 61), (8, 70), (2, 86), (8, 92)],
        far_leg=[(-13, 60), (-26, 70), (-30, 88), (-24, 92)],
        near_arm=[(3, 36), (16, 40), (22, 48)], near_arm_kw=dict(hand_dir=(0.5, 1), drop=(-6, -2)),
        far_arm=[(1, 35), (13, 40), (21, 47)], far_arm_kw=dict(hand_dir=(0.5, 1), drop=(-6, -2)),
        sword=dict(K=A([19.0, 42.0]), ang=np.radians(62), sori=-0.05, tsuka=12, blade=42),
        hair=[(4, 22), (-4, 17), (-12, 15), (-18, 10)],
        ribbons=[[(4, 23), (-6, 20), (-14, 18), (-22, 14)]],
        cloak_s=[([(2, 32), (-8, 32), (-20, 30), (-32, 25), (-44, 25), (-55, 19)], [6, 10, 12, 11, 8, 0]), ([(-4, 37), (-18, 41), (-32, 39), (-45, 43)], [5, 8, 7, 0])],
        cloak=[(2, 31), (-4, 33), (-14, 40), (-26, 44), (-38, 38), (-46, 42), (-44, 32), (-52, 26), (-40, 24),
               (-28, 26), (-14, 28)],
        cloak_folds=[[(-10, 34), (-24, 36), (-38, 32)]],
        wind=(-1, -0.3),
    )


def pose_calm():
    """Water: upright, centred, blade held low and level in one hand, other palm open"""
    return dict(
        head=(1, 12), neck=(0, 19), chest=(1, 30), waist=(0, 43), pelvis=(0, 52),
        near_leg=[(3, 53), (10, 74), (14, 97.5), (21, 100)],
        far_leg=[(-3, 53), (-10, 74), (-14, 97), (-8, 100)],
        near_arm=[(3, 24), (11, 35), (19, 39)], near_arm_kw=dict(hand_dir=(1, 0), drop=(1, 7)),
        far_arm=[(-2, 24), (-10, 34), (-18, 32)], far_arm_kw=dict(hand_dir=(-1, -0.5), drop=(-1, 7), fist=False),
        sword=dict(K=A([15.0, 42.0]), ang=np.radians(-38), sori=0.08, tsuka=12, blade=40),
        saya=[(3, 47), (-30, 58)],
        hair=[(-3, 8), (-9, 11), (-14, 16), (-16, 22)],
        ribbons=[[(-4, 9), (-11, 14), (-15, 20), (-21, 22)]],
        cloak_s=[([(-1, 20), (-5, 32), (-9, 48), (-13, 64), (-18, 80), (-26, 86)], [6, 10, 12, 13, 11, 0]), ([(-4, 40), (-12, 56), (-21, 70), (-31, 74)], [5, 8, 8, 0])],
        cloak=[(-1, 18), (-5, 22), (-8, 40), (-10, 60), (-12, 80), (-18, 84), (-22, 80), (-26, 86), (-24, 70),
               (-18, 50), (-12, 30), (-6, 20)],
        cloak_folds=[[(-7, 30), (-12, 52), (-17, 76)]],
        wind=(-1, 0.3),
    )


def pose_guard():
    """Dragon: feet planted in the gate, blade raised vertical before the face"""
    return dict(
        head=(1, 13), neck=(0, 20), chest=(0, 31), waist=(0, 44), pelvis=(0, 53),
        near_leg=[(4, 54), (14, 74), (20, 97.5), (27, 100)],
        far_leg=[(-4, 54), (-14, 74), (-20, 97), (-13, 100)],
        near_arm=[(4, 25), (14, 35), (6, 43)], near_arm_kw=dict(hand_dir=(-0.2, -1), drop=(2, 6)),
        far_arm=[(-3, 25), (-11, 36), (1, 44)], far_arm_kw=dict(hand_dir=(0.3, -1), drop=(-2, 6)),
        sword=dict(K=A([3.0, 52.0]), ang=np.radians(-90), sori=0.05, tsuka=12, blade=44),
        saya=[(3, 48), (-30, 60)],
        hair=[(-3, 9), (-8, 12), (-12, 18), (-13, 26)],
        cloak_s=[([(-1, 21), (-6, 33), (-11, 50), (-15, 66), (-20, 82), (-28, 90)], [6, 10, 12, 13, 11, 0]), ([(-5, 41), (-13, 58), (-22, 72), (-32, 78)], [5, 8, 8, 0])],
        cloak=[(-1, 19), (-6, 22), (-12, 40), (-16, 62), (-20, 84), (-27, 88), (-30, 80), (-36, 86), (-32, 68),
               (-24, 46), (-14, 28), (-6, 21)],
        cloak_folds=[[(-9, 32), (-16, 54), (-25, 78)]],
        wind=(-1, 0.15),
    )


# =================================================================== beast
def beast_joints(pose='loom'):
    J = dict(
        torso=[(13, 38), (17, 52), (29, 62), (44, 64), (56, 62), (66, 58), (76, 50), (77, 40), (69, 29), (57, 15),
               (44, 3), (30, 1), (20, 7), (12, 17), (9, 28)],
        head=(0, 0), jaw_open=1.0, head_rot=0.0,
        near_arm=[(31, 30), (29, 58), (17, 84)], near_hand=dict(d=(-0.5, 1), spread=1.15, curl=0.55),
        far_arm=[(25, 24), (10, 48), (-3, 80)], far_hand=dict(d=(-0.6, 1), spread=1.15, curl=0.55),
        near_leg=[(62, 55), (51, 75), (59, 89), (49, 100)],
        far_leg=[(71, 51), (77, 73), (89, 87), (82, 100)],
        tail=[(74, 50), (88, 49), (99, 58), (104, 72), (114, 78), (123, 72)],
    )
    if pose == 'grab':
        J['near_arm'] = [(30, 30), (24, 52), (3, 57)]
        J['near_hand'] = dict(d=(-1, -0.45), spread=1.2, curl=1.1)
        J['far_arm'] = [(27, 20), (24, 0), (3, 4)]
        J['far_hand'] = dict(d=(-1, 0.55), spread=1.2, curl=1.1)
        J['head_rot'] = -0.05
    if pose == 'low':  # both fists down, for the slit frame
        J['far_arm'] = [(28, 22), (17, 46), (5, 70)]
        J['far_hand'] = dict(d=(-0.6, 1), spread=1.1, curl=0.8)
    return J


def claw_hand(w, d, spread=1.0, curl=1.0, size=1.0):
    """palm + four hooked fingers + thumb. returns list of (polys, role)"""
    d = unit(d)
    nv = perp(d)
    if nv[1] < 0:
        nv = -nv
    out = [(sweep([w, w + d * 5 * size], [10 * size, 9 * size], 6), 'body')]
    base = w + d * 4.8 * size
    for i, o in enumerate((-1.5, -0.5, 0.5, 1.5)):
        b = base + nv * o * 2.5 * spread * size
        dd = unit(d + nv * o * 0.25 * spread)
        ln = 1.0 - abs(o) * 0.12
        m = b + dd * 4.6 * size * ln + nv * 1.0 * curl * size
        k = m + dd * 2.6 * size * ln + nv * 3.0 * curl * size
        t = k + dd * 1.4 * size + nv * 4.2 * curl * size
        out.append((sweep([b, m, k], [3.6 * size, 3.1 * size, 2.5 * size], 6), 'body'))
        out.append((sweep([k - unit(k - m) * 0.5, k + (t - k) * 0.5 + dd * 0.8 * size, t],
                          [2.4 * size, 1.6 * size, 0.0], 6, (False, False)), 'bone'))
    th = w + d * 3 * size - nv * 5.2 * size
    out.append((sweep([w + d * 2 * size - nv * 2.5 * size, th, th + d * 2.4 * size - nv * 0.4 * size],
                      [3.8 * size, 3.0 * size, 1.6 * size], 6), 'body'))
    out.append((sweep([th + d * 2.0 * size - nv * 0.3 * size, th + d * 3.6 * size + nv * 1.4 * size],
                      [1.8 * size, 0.0], 4, (False, False)), 'bone'))
    return out


def beast(X, pose='loom', J=None, clean=False):
    J = J or beast_joints(pose)
    P = []
    ad = lambda polys, role='body', **k: P.append(Part(X(polys), role, **k))
    ln = lambda pts, w=1.0, role='line': P.append(
        Part(X(sweep([A(p, float) for p in pts], [w] * len(pts), 8, (False, False))), role, thr=0.42))

    t = J['tail']
    ad(sweep(t, [14, 11, 9, 6.5, 4, 0], 12, (True, False)))
    for a, h in ((3, 5.5), (4, 4.5)):
        p = A(t[a], float)
        ad(sweep([p + A([-2, 0]), p + A([3, -7])], [h, 0], 4, (False, False)))

    def leg(h, k, a, toe, s=1.0):
        h, k, a, toe = (A(v, float) for v in (h, k, a, toe))
        ad(sweep([h, lerp(h, k, 0.5) + A([1, 2]), k], [28 * s, 22 * s, 14 * s], 8))
        ad(sweep([k, lerp(k, a, 0.45) + A([2, 0]), a], [14 * s, 11 * s, 8.5 * s], 8))
        ad(sweep([a, toe], [9 * s, 8 * s], 6))
        for o in (-3.2, 0, 3.2):
            b = toe + A([o * s - 2.5, -3.2])
            ad(sweep([b, b + A([-2.6, 0.6]), b + A([-3.8, 3.2])], [3.0, 2.0, 0], 6, (False, False)), 'bone', sep=False)
        ad(sweep([a + A([2, -1]), a + A([8, 3])], [3.4, 0], 4, (False, False)))
        ln([lerp(h, k, 0.15) + A([-5, 5]), lerp(h, k, 0.55) + A([-4, 4]), k + A([-3, -1])])

    def arm(s, e, w, hand, size=1.0):
        s, e, w = (A(v, float) for v in (s, e, w))
        ue = unit(e - s)
        ad(sweep([s, lerp(s, e, 0.5) + perp(ue) * 2.5, e], [27 * size, 20 * size, 14 * size], 8))
        uw = unit(w - e)
        ad(sweep([e, lerp(e, w, 0.35) + perp(uw) * -2.0, w], [15 * size, 18 * size, 11 * size], 8))
        ad(sweep([e - uw * 1, e - uw * 8 + ue * 3], [6, 0], 4, (False, False)))  # elbow spur
        for pp, r in claw_hand(w, hand['d'], hand['spread'], hand['curl'], 1.25 * size):
            ad(pp, r, sep=(r == 'body'))
        ln([lerp(s, e, 0.2) + perp(ue) * 5, lerp(s, e, 0.75) + perp(ue) * 4])
        ln([lerp(e, w, 0.15) + perp(uw) * -4, lerp(e, w, 0.6) + perp(uw) * -4.5])

    n0 = len(P)
    leg(*J['far_leg'], s=0.9)
    arm(*J['far_arm'], J['far_hand'], 0.92)
    if clean:  # far limbs read as one dark mass behind: no inner seams or muscle strokes
        P[n0:] = [q for q in P[n0:] if q.role != 'line']
        for q in P[n0:]:
            q.sep = False
    hx = Head(J)
    hx.horn(ad, far=True)
    ad(blob(J['torso'], 10), sep=not clean)
    for (x, y), h in zip([(33, 2), (42, 1), (51, 6), (59, 13), (66, 21), (72, 30)], [7, 10, 11, 10, 8, 6]):
        b = A([x, y], float)
        ad(sweep([b + A([-3, 2.5]), b + A([1.5, -h * 0.6]), b + A([5, -h])], [6.5, 3, 0], 6, (False, False)), sep=False)
    # mass lines: deltoid, pectoral, ribs, belly
    ln([(20, 12), (30, 9), (38, 16), (40, 28)], 1.1)
    ln([(14, 40), (22, 47), (31, 50)], 1.1)
    if not clean:
        for k in range(3):
            x0 = 46 + k * 6
            ln([(x0, 30 + k * 2), (x0 + 3.5, 39 + k), (x0 + 2.5, 50)])
        ln([(34, 57), (44, 60)], 1.0)
    else:
        for k in range(3):  # ribs as broad strokes, wide enough to read at 2x
            x0 = 47 + k * 7
            ln([(x0, 31 + k * 2), (x0 + 4, 40 + k), (x0 + 3, 50)], 1.6)
            P[-1].keep = True
    n1 = len(P)
    leg(*J['near_leg'])
    n2 = len(P)
    hx.draw(ad, ln)
    n3 = len(P)
    arm(*J['near_arm'], J['near_hand'])
    if clean:  # close-up: only the head keeps its inner seams; limb strokes go
        for i, q in enumerate(P):
            if not (n2 <= i < n3):
                q.sep = False
        P[:] = [q for i, q in enumerate(P) if q.role != 'line' or n2 <= i < n3 or (n0 <= i < n1 and False)
                or (i < n1 and q.polys is not None and getattr(q, 'keep', False))]
    return P


class Head:
    """bull-demon skull + open jaw, facing -x. pivot (10,30)"""

    def __init__(self, J):
        self.J = J
        self.rot = J.get('head_rot', 0.0)
        self.o = A(J['head'], float)
        self.piv = A([10, 30], float)

    def T(self, pts):
        cr, sr = np.cos(self.rot), np.sin(self.rot)
        out = []
        for p in pts:
            q = A(p, float) - self.piv
            out.append(self.piv + A([q[0] * cr - q[1] * sr, q[0] * sr + q[1] * cr]) + self.o)
        return out

    def horn(self, ad, far=False):
        if far:
            pts = self.T([(19, 16), (16, 7), (10, 2), (6, -6), (8, -13), (13, -16)])
            w = [8, 7, 5.6, 4.2, 2.6, 0]
        else:
            pts = self.T([(13, 19), (7, 12), (-1, 8), (-7, 1), (-8, -7), (-4, -13)])
            w = [9.5, 8.4, 6.8, 5.0, 3.0, 0]
        ad(sweep(pts, w, 12, (True, False)))
        ad(ridges(pts, w, [0.12, 0.25, 0.38, 0.5], 0.8), 'line', thr=0.45)

    def draw(self, ad, ln):
        T = self.T
        jo = self.J.get('jaw_open', 1.0)
        ad(blob(T([(-12, 33.5), (0, 34.5), (13, 36.5), (9, 43), (-1, 46 + 2 * (jo - 1)), (-11, 47 + 4 * (jo - 1))]), 8),
           'mouth', sep=False)
        hinge = A([13, 36])
        a = 0.2 * (jo - 1)
        cr, sr = np.cos(a), np.sin(a)
        R = lambda x, y: hinge + A([(x - hinge[0]) * cr - (y - hinge[1]) * sr, (x - hinge[0]) * sr + (y - hinge[1]) * cr])
        jaw = [R(x, y) for x, y in [(16, 34), (15, 41), (7, 46.5), (-3, 48.5), (-10, 48), (-12, 45.8), (-7, 45),
                                    (1, 43.2), (10, 39)]]
        ad(blob(T(jaw), 8))
        for x0, y0, h in ((-8.5, 45.4, 6.5), (-2.5, 44.0, 3.6), (3.5, 42.4, 2.6)):
            b = R(x0, y0)
            ad(poly(T([b + A([-1.4, 0.6]), b + A([1.4, 0.4]), b + A([0.2, -h])])), 'bone', sep=False)
        ad(blob(T([(19, 21), (11, 16), (3, 18.5), (0, 22), (-5, 25), (-10, 28.5), (-12, 33), (-8, 35), (-1, 34.8),
                   (6, 35.2), (13, 37), (19, 33), (21, 27)]), 8))
        for x0, h in ((-9.0, 8.0), (-3.5, 4.0), (1.5, 3.4), (6.5, 2.4)):
            ad(poly(T([(x0 - 1.5, 34.4), (x0 + 1.5, 34.8), (x0 + 0.1, 34.4 + h)])), 'bone', sep=False)
        # heavy brow, cheek, nostril, eye
        ad(sweep(T([(-3, 21.5), (4, 19.6), (12, 19.5)]), [3.2, 3.0, 2.0], 6), sep=False)
        ln(T([(-2, 25.6), (5, 24.2)]), 1.0)
        ln(T([(3, 30.5), (10, 29), (17, 31)]), 1.0)
        ln(T([(-8, 29.5), (-6, 31)]), 1.1)
        ad(poly(T([(-2.6, 24.0), (6.0, 21.8), (4.6, 25.2)])), 'eye', sep=False)
        self.horn(ad, far=False)
