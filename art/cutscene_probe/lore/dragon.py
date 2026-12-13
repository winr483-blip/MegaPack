"""The ancient dragon: alive (dark scales, ember wounds, the god-spear in its side) and, in the same pose, its skeleton.
Dragon units: ground at y=0, x to the right, it faces left (-x). A pose is a dict of joint points; poses blend.
draw(img, P, X, mode='alive'|'bones', ...) paints it onto the screen through X (dragon units -> screen)."""
import numpy as np
from kit import A, raster, paint, rim, sweep, blob, ellipse, lerp, catmull, noise, BS, W, H

SCALE = [(6, 5, 8), (14, 10, 14), (26, 16, 20), (44, 24, 26), (74, 38, 34), (120, 62, 44)]
BELLY = [(14, 10, 12), (34, 22, 20), (62, 38, 30), (100, 60, 40), (150, 96, 58)]
HORN = [(16, 12, 12), (40, 32, 28), (76, 62, 50), (120, 100, 80), (170, 146, 112)]
MEMB = [(10, 6, 10), (24, 12, 16), (44, 20, 22), (74, 32, 28)]
BONE = [(30, 24, 34), (52, 42, 52), (86, 70, 72), (132, 104, 94), (200, 152, 118)]
EMBER = [(120, 40, 20), (200, 80, 30), (250, 150, 60), (255, 220, 140)]
SPEAR = [(255, 250, 220), (255, 230, 150), (240, 190, 90)]
ROUGH = noise(H, W, 3, 77) * 0.35
CRACK = noise(H, W, 9, 9, octaves=2)


def pose_rear():
    return dict(
        spine=[(360, -10), (300, -26), (240, -14), (180, -24), (125, -52), (75, -92), (30, -132), (0, -156)],
        neck=[(0, -156), (-22, -196), (-52, -222), (-90, -222)],
        head=(-90, -222), head_ang=0.35, jaw=0.15,
        front_near=[(-4, -136), (-34, -108), (-44, -80), (-62, -82)],
        front_far=[(8, -140), (-16, -110), (-20, -84), (-38, -86)],
        hind_near=[(70, -80), (40, -44), (66, -20), (48, 0)],
        hind_far=[(84, -84), (60, -48), (90, -20), (74, 0)],
        wing_near=dict(root=(20, -150), wrist=(40, -310), fingers=[(120, -362), (200, -324), (262, -244), (292, -150)],
                       back=(180, -90)),
        wing_far=dict(root=(34, -154), wrist=(70, -336), fingers=[(150, -396), (232, -356), (296, -276), (326, -186)], back=(220, -100)),
    )


def pose_low():
    """head down, neck stretched along the ground toward the line of men: the breath and the bite"""
    P = pose_rear()
    P.update(spine=[(360, -8), (300, -20), (240, -12), (180, -20), (125, -44), (75, -74), (30, -100), (0, -110)],
             neck=[(0, -110), (-36, -112), (-80, -96), (-124, -72)], head=(-124, -72), head_ang=0.3, jaw=0.55,
             front_near=[(-4, -92), (-34, -66), (-40, -30), (-60, 0)], front_far=[(8, -96), (-16, -66), (-18, -28), (-36, 0)])
    P['wing_near'] = dict(root=(25, -106), wrist=(60, -262), fingers=[(150, -300), (230, -262), (290, -186), (318, -100)], back=(190, -60))
    P['wing_far'] = dict(root=(38, -110), wrist=(96, -286), fingers=[(180, -330), (260, -292), (320, -214), (346, -126)], back=(230, -66))
    return P


def pose_fallen():
    """dead: the body down along the ground, the neck thrown out, the head on its side. The skeleton keeps this pose."""
    P = pose_rear()
    P.update(spine=[(330, -6), (280, -10), (225, -8), (170, -12), (115, -24), (65, -34), (25, -36), (0, -30)],
             neck=[(0, -30), (-34, -26), (-74, -18), (-112, -12)], head=(-112, -12), head_ang=0.1, jaw=0.35,
             front_near=[(0, -26), (-26, -14), (-34, -4), (-50, 0)], front_far=[(10, -28), (-10, -16), (-12, -4), (-26, 0)],
             hind_near=[(70, -30), (50, -12), (74, -4), (60, 0)], hind_far=[(80, -32), (64, -14), (92, -4), (80, 0)])
    P['wing_near'] = dict(root=(25, -36), wrist=(90, -110), fingers=[(40, -140), (110, -150), (180, -110), (220, -40)], back=(130, -16))
    P['wing_far'] = dict(root=(35, -38), wrist=(130, -100), fingers=[(120, -150), (200, -130), (250, -60)], back=(170, -16))
    return P


def blend(P, Q, t):
    def mix(a, b):
        if isinstance(a, dict):
            return {k: mix(a[k], b[k]) for k in a}
        if isinstance(a, (list, tuple)) and a and isinstance(a[0], (list, tuple)):
            return [mix(x, y) for x, y in zip(a, b)]
        return tuple(A(a, float) * (1 - t) + A(b, float) * t) if isinstance(a, (list, tuple)) else a * (1 - t) + b * t
    return mix(P, Q)


def sway(P, f, amp=1.0):
    """the dying animal is never still: the neck and the tail swing, the wings shudder"""
    P = dict(P)
    P['neck'] = [tuple(A(p) + A([np.sin(f * 0.11 + i) * 3 * i, np.cos(f * 0.09 + i) * 2 * i]) * amp) for i, p in enumerate(P['neck'])]
    P['head'] = P['neck'][-1]
    P['spine'] = [tuple(A(p) + A([0, np.sin(f * 0.07 - i * 0.7) * 3 * max(0, 4 - i)]) * amp) for i, p in enumerate(P['spine'])]
    for k in ('wing_near', 'wing_far'):
        w = dict(P[k])
        w['fingers'] = [tuple(A(q) + A([0, np.sin(f * 0.2 + j) * 4]) * amp) for j, q in enumerate(w['fingers'])]
        P[k] = w
    return P


# ------------------------------------------------------------------ head geometry (head units: joint at 0, snout to -x)
SKULL = [(10, -4), (6, -12), (-2, -15), (-8, -12), (-16, -12), (-20, -9), (-30, -7), (-40, -6), (-46, -3), (-47, 1), (-44, 4), (-30, 5), (-14, 6), (0, 10), (10, 6)]
JAW = [(8, 4), (-8, 6), (-26, 7), (-42, 5), (-41, 9), (-28, 12), (-10, 16), (4, 15), (10, 9)]
HORNS = [[(2, -9), (16, -20), (32, -24), (48, -18)], [(-6, -11), (4, -25), (16, -35), (28, -36)], [(6, 6), (16, 9), (26, 9)]]
EYE = (-12, -6)
HS = 2.2


def head_xf(P):
    c = A(P['head'], float)
    a = P['head_ang']
    R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    return lambda pts, s=1.0: [c + R @ (A(p, float) * s) for p in pts]


def jaw_pts(P, hx):
    j = P['jaw']
    R = np.array([[np.cos(-j), -np.sin(-j)], [np.sin(-j), np.cos(-j)]])
    piv = A([4.0, 5.0])
    return hx([piv + R @ (A(p, float) - piv) for p in JAW], HS)


def mouth(P):
    """the point the breath comes out of, and its direction (dragon units)"""
    hx = head_xf(P)
    a = hx([(-44, 3)], HS)[0]
    b = hx([(-30, 3)], HS)[0]
    d = a - b
    return a, d / (np.linalg.norm(d) + 1e-9)


def limb(pts, ws):
    return sweep([A(p, float) for p in pts], ws, 8)


def claws(foot, n=3, size=8, ang=0.0, spread=0.5):
    out = []
    for i in range(n):
        a = ang + (i - (n - 1) / 2) * spread
        d = A([np.cos(a), np.sin(a)])
        out += sweep([A(foot), A(foot) + d * size * 0.6 + A([0, 2]), A(foot) + d * size], [3.0, 2.0, 0.0], 5)
    return out


def membrane(w):
    pts = [A(w['root']), A(w['wrist'])] + [A(q) for q in w['fingers']] + [A(w['back'])]
    ring_ = [pts[0], pts[1]]
    fs = [A(q) for q in w['fingers']]
    for i, q in enumerate(fs):                        # scalloped trailing edge between fingertips
        ring_.append(q)
        nxt = fs[i + 1] if i + 1 < len(fs) else A(w['back'])
        mid = (q + nxt) / 2 + (A(w['wrist']) - (q + nxt) / 2) * 0.22
        ring_.append(mid)
    ring_.append(A(w['back']))
    return [np.asarray(ring_)]


def kit_glow(img, p, r):
    YY, XX = np.mgrid[0:H, 0:W]
    a = np.clip(1 - np.hypot(XX - p[0], YY - p[1]) / r, 0, 1) ** 2
    on = BS < a * 0.6
    img[on] = np.clip(img[on].astype(np.float32) * 0.7 + A([255, 150, 70]) * 0.3, 0, 255).astype(np.uint8)


def to_px(X, polys):
    return raster(X(polys))


def draw(img, P, X, mode='alive', light=(0.5, -0.6), rim_col=(255, 170, 90), rim_side=(1, 0), f=0, glow=1.0,
         torn=True, spear=True, dim=1.0):
    """returns dict of screen masks: body, head, mouth point"""
    alive = mode == 'alive'
    sc = SCALE if alive else BONE
    dm = (lambda r: [tuple(int(c * dim) for c in t) for t in r]) if dim != 1 else (lambda r: r)
    out = {}
    R = max(3.0, 10 * X.s)

    def put(polys, ramp, r=R, rough=True, outline=True):
        m = to_px(X, polys)
        if m.any():
            paint(img, m, dm(ramp), light=light, R=r, rough=ROUGH * min(1.0, 0.5 / X.s) if rough else None, outline=outline, lz=0.45)
        return m

    # far side first: far wing, far legs
    if alive:
        wf = P['wing_far']
        mf = to_px(X, membrane(wf))
        if mf.any():
            paint(img, mf, dm(MEMB), light=light, R=R * 2, outline=False)
            if torn:                                   # holes through the far wing: sky shows through
                hole = mf & (ROUGH > 0.24) & (np.roll(ROUGH, 3, 1) > 0.2)
                img[hole] = (img[hole] * 0.5 + A([90, 50, 40]) * 0.5).astype(np.uint8)
    for k in ('hind_far', 'front_far'):
        L = P[k]
        if alive:
            put(limb(L, [40, 26, 14, 10] if k.startswith('hind') else [30, 20, 12, 9]) + claws(L[-1], size=14, ang=np.pi * 0.95),
                [tuple(int(c * 0.6) for c in t) for t in sc])
        else:
            put(limb(L, [6, 5, 4, 3]), [tuple(int(c * 0.7) for c in t) for t in BONE], rough=False)
    wf = P['wing_far']
    put(limb([wf['root'], wf['wrist']], [10, 6]) if alive else limb([wf['root'], wf['wrist']], [4, 3]), sc)
    for q in wf['fingers']:
        put(limb([wf['wrist'], q], [4, 1.5] if alive else [3, 1]), HORN if alive else BONE, rough=False)

    # body along the spine and neck
    path = P['spine'] + P['neck'][1:]
    widths = [3, 10, 18, 28, 44, 70, 84, 72, 52, 40, 32][:len(path)]
    widths += [16] * (len(path) - len(widths))
    if alive:
        bm = put(sweep([A(p) for p in path], widths, 10), sc, r=R * 1.6)
        # belly plates: the underside of the neck and chest catches the fire from below
        belly = sweep([A(p) + A([0, w * 0.32]) for p, w in zip(path[3:], widths[3:])], [w * 0.36 for w in widths[3:]], 10)
        mb = to_px(X, belly) & bm
        paint(img, mb, dm(BELLY), light=(0.0, 0.9), R=R, outline=False, lz=0.4)
        for i in range(len(path) - 1):                # the ridge of spines along the back
            a, b = A(path[i]), A(path[i + 1])
            for t in (0.25, 0.75):
                p = lerp(a, b, t)
                nrm = A([-(b - a)[1], (b - a)[0]])
                nrm = nrm / (np.linalg.norm(nrm) + 1e-9)
                if nrm[1] > 0:
                    nrm = -nrm
                wd = widths[i] * (1 - t) + widths[i + 1] * t
                tip = p + nrm * (wd * 0.5 + 4 + wd * 0.18) - (b - a) / (np.linalg.norm(b - a) + 1e-9) * 4
                put([np.asarray([p + nrm * wd * 0.4 - (b - a) * 0.08, tip, p + nrm * wd * 0.4 + (b - a) * 0.08])], HORN, r=2, rough=False)
        out['body'] = bm
    else:
        # vertebrae along the spine, ribs hanging from the chest, half sunk in the earth
        bm = np.zeros((H, W), bool)
        C = catmull([A(p) for p in path], 8)
        for i in range(0, len(C), 2):
            wv = 5 if i < len(C) - 12 else 4
            bm |= put(ellipse(C[i], wv * 0.9, wv * 0.7), BONE, r=2, rough=False)
        for i in range(int(len(C) * 0.42), int(len(C) * 0.72), 3):
            a = C[i]
            rib = [a, a + A([-6, 12]), a + A([-4, 26]), a + A([4, 34])]
            rib = [p for p in rib if p[1] <= 2]
            if len(rib) > 2:
                bm |= put(limb(rib, [4, 3, 2.5, 2][:len(rib)]), BONE, r=2, rough=False)
        out['body'] = bm

    # near legs
    for k in ('hind_near', 'front_near'):
        L = P[k]
        if alive and k == 'hind_near':
            h0, k0 = A(L[0]), A(L[1])
            put(ellipse(lerp(h0, k0, 0.35), 36, 26, np.arctan2(*(k0 - h0)[::-1])), sc, r=R)
        if alive:
            put(limb(L, [48, 30, 16, 12] if k.startswith('hind') else [34, 22, 14, 10]) + claws(L[-1], size=16, ang=np.pi * 0.95), sc, r=R)
        else:
            put(limb(L, [7, 6, 5, 3]), BONE, r=2, rough=False)

    # head
    hx = head_xf(P)
    s = HS
    if alive:
        jp = jaw_pts(P, hx)
        if P['jaw'] > 0.08:                           # the open mouth: dark gums, the throat full of fire
            lip = hx([(-44, 4), (-30, 5), (-14, 6), (0, 9), (8, 6)], s)
            gm = to_px(X, [np.asarray(lip + [jp[0], jp[1], jp[2], jp[3]][::-1])])
            img[gm] = (40, 10, 12)
            th = to_px(X, [np.asarray(hx([(0, 9), (8, 6)], s) + [jp[0], jp[1]][::-1] + hx([(-14, 6)], s))])
            hot = th | (gm & (BS < 0.25))
            img[gm & (BS < 0.5)] = (70, 18, 16)
            img[th] = EMBER[1]
            img[th & (BS < 0.5)] = EMBER[2]
        mj = put([np.asarray(jp)], sc, r=R * 0.6)
        mh = put([np.asarray(hx(SKULL, s))], sc, r=R * 0.7)
        teeth = []                                    # a row of teeth along the lip and the jaw
        for i in range(7):
            u = -8 - i * 5.0
            ln = 2.4 + (i % 3) * 0.9 if i else 4.2
            teeth.append(np.asarray(hx([(u - 1.1, 4.8), (u, 4.8 + ln), (u + 1.1, 4.8)], s)))
            if P['jaw'] > 0.12:
                q = lerp(A(jp[1]), A(jp[3]), i / 6.0)
                dn = A(jp[1]) - A(jp[2])
                up_ = A([0, -1.0]) * (3.2 * s * X.s / X.s)
                teeth.append(np.asarray([q + A([-1.0 * s, 0]), q + up_ * (0.6 + (i % 2) * 0.4), q + A([1.0 * s, 0])]))
        tm = to_px(X, teeth)
        img[tm] = (150, 128, 100)
        img[tm & ~np.roll(tm, 1, 1)] = (210, 186, 146)
        brow = hx([(-4, -14), (-12, -11), (-22, -9), (-14, -8)], s)
        put([np.asarray(brow)], sc, r=R * 0.3)
        nost = to_px(X, ellipse(hx([(-42, -3)], s)[0], 1.4 * s, 0.9 * s))
        img[nost] = (6, 4, 6)
        for hn in HORNS:
            put(limb(hx(hn, s), [12, 9, 5, 0][-len(hn):]), HORN, r=3, rough=False)
        e = hx([EYE], s)[0]
        ep = X.pt(e)
        er = max(1.0, 2.2 * s * X.s)
        em = to_px(X, ellipse(e, 2.4 * s, 1.3 * s, P['head_ang']))
        img[em] = EMBER[2]
        img[em & (BS < 0.5)] = EMBER[3]
        if er > 2:
            kit_glow(img, ep, er * 4)
        out['head'] = mh | mj
        out['eye'] = ep
    else:
        put([np.asarray(jaw_pts(P, hx))], BONE, r=2, rough=False)
        mh = put([np.asarray(hx(SKULL, s))], BONE, r=3, rough=False)
        e = hx([EYE], s)[0]
        sock = to_px(X, ellipse(e, 3.2, 2.6))
        img[sock] = (8, 6, 10)
        for hn in HORNS:
            put(limb(hx(hn, s), [6, 4, 3, 0][-len(hn):]), BONE, r=2, rough=False)
        out['head'] = mh
        out['eye'] = X.pt(e)

    # near wing over everything
    wn = P['wing_near']
    if alive:
        mm = to_px(X, membrane(wn))
        paint(img, mm, dm(MEMB), light=light, R=R * 2, outline=False)
        if torn:
            rip = mm & (ROUGH > 0.28)
            img[rip] = (img[rip] * 0.45 + A([110, 60, 44]) * 0.55).astype(np.uint8)
        put(limb([wn['root'], wn['wrist']], [14, 8]), sc, r=R)
        for q in wn['fingers']:
            put(limb([wn['wrist'], q], [5, 2]), HORN, r=2, rough=False)
    else:
        put(limb([wn['root'], wn['wrist']], [5, 4]), BONE, r=2, rough=False)
        for q in wn['fingers']:
            put(limb([wn['wrist'], q], [3, 1]), BONE, r=2, rough=False)

    if alive and rim_col is not None:
        allm = out['body'] | out['head']
        rim(img, allm, rim_col, rim_side)

    # the wound: the god-spear through the flank, and ember cracks running out of it across the scales
    if alive and spear:
        wp = lerp(A(P['spine'][5]), A(P['spine'][4]), 0.4) + A([0, 6])
        d = A([0.55, -0.83])
        a, b = X.pt(wp - d * 12), X.pt(wp + d * 300)
        sm = raster([np.asarray(sweep([a, b], [max(2.0, 4 * X.s), max(1.0, 2.5 * X.s)], 4)[0])])
        halo = sm.copy()
        for _ in range(int(3 + 5 * X.s)):
            halo |= np.roll(halo, 1, 0) | np.roll(halo, -1, 0) | np.roll(halo, 1, 1) | np.roll(halo, -1, 1)
        hz = halo & ~sm & (BS < 0.4)
        img[hz] = np.clip(img[hz].astype(np.float32) * 0.6 + A([240, 200, 120]) * 0.4, 0, 255).astype(np.uint8)
        img[sm] = SPEAR[1]
        core = raster([np.asarray(sweep([a, b], [max(1.0, 1.6 * X.s), 1.0], 4)[0])])
        img[core] = SPEAR[0]
        out['wound'] = X.pt(wp)
        cr = out['body'] & (np.abs(CRACK - 0.5) < 0.018 * glow)
        near = np.hypot(*(np.mgrid[0:H, 0:W][::-1] - A(out['wound'])[:, None, None])) < 110 * X.s
        img[cr & near] = EMBER[2]
    return out


# ------------------------------------------------------------------ the bones, years later
def pose_bones():
    """the fallen pose as it lies now: the wings have collapsed, finger bones spread over the ground"""
    P = pose_fallen()
    P['wing_near'] = dict(root=(25, -34), wrist=(80, -64), fingers=[(40, -96), (120, -84), (190, -40), (230, -6)], back=(130, -6))
    P['wing_far'] = dict(root=(35, -36), wrist=(120, -70), fingers=[(150, -100), (220, -70), (270, -20)], back=(180, -6))
    P['jaw'] = 0.45
    return P


def skeleton(img, P, X, light=(-0.4, -0.9), ramp=BONE, sink=0.0):
    """vertebrae with spines, a cage of ribs, long bones with knuckled joints, the skull with empty sockets"""
    out = np.zeros((H, W), bool)

    def put(polys, r=2.5, rmp=None):
        m = raster(X(polys))
        if m.any():
            paint(img, m, rmp or ramp, light=light, R=max(1.5, r * X.s * 3), lz=0.5)
        return m

    far = [tuple(int(c * 0.55) for c in t) for t in ramp]
    path = P['spine'] + P['neck'][1:]
    C = catmull([A(p) for p in path], 10)
    n = len(C)
    # the far ribs first, darker
    for i in range(int(n * 0.40), int(n * 0.70), 3):
        a = C[i] + A([6, 0])
        L = 36 - abs(i - n * 0.55) * 0.9
        rib = [a, a + A([-4, L * 0.45]), a + A([-2, L * 0.85]), a + A([6, min(L, -a[1] + 2)])]
        out |= put(sweep(rib, [3.4, 3.0, 2.4, 1.6], 6), 1.5, far)
    # wings: arm bones and the long fingers lying in the grass
    for k, rmp in (('wing_far', far), ('wing_near', ramp)):
        w = P[k]
        out |= put(sweep([A(w['root']), A(w['wrist'])], [6, 4.5], 6), 2, rmp)
        out |= put(ellipse(A(w['wrist']), 4.5, 4.0), 2, rmp)
        for q in w['fingers']:
            out |= put(sweep([A(w['wrist']), lerp(A(w['wrist']), A(q), 0.5) + A([0, 3]), A(q)], [3.4, 2.6, 1.4], 8), 1.5, rmp)
    for k in ('hind_far', 'front_far'):
        L = [A(p) for p in P[k]]
        out |= put(sweep(L[:2], [7, 6], 4) + sweep(L[1:3], [5.5, 4.5], 4), 2, far)
    # spine: a centrum and a neural spine every few units, smaller toward the tail
    for i in range(0, n - 1, 2):
        p, q = C[i], C[min(i + 1, n - 1)]
        dv = (q - p) / (np.linalg.norm(q - p) + 1e-9)
        nv = A([dv[1], -dv[0]])
        if nv[1] > 0:
            nv = -nv
        sz = 2.0 + 5.5 * min(i / (n * 0.6), 1.0) if i < n * 0.6 else 7.5 - 2.5 * (i - n * 0.6) / (n * 0.4)
        out |= put(ellipse(p, sz, sz * 0.8, np.arctan2(dv[1], dv[0])), 1.5)
        out |= put(sweep([p + nv * sz * 0.5, p + nv * sz * 1.9 - dv * sz * 0.5], [sz * 0.7, sz * 0.3], 3), 1)
    # near ribs over the spine
    for i in range(int(n * 0.40), int(n * 0.70), 3):
        a = C[i]
        L = 40 - abs(i - n * 0.55) * 0.9
        rib = [a, a + A([-6, L * 0.4]), a + A([-5, L * 0.8]), a + A([3, min(L, -a[1] + 2)])]
        out |= put(sweep(rib, [4.0, 3.6, 3.0, 2.0], 6), 1.5)
    for k in ('hind_near', 'front_near'):
        L = [A(p) for p in P[k]]
        out |= put(sweep(L[:2], [9, 7.5], 4), 2.5)
        out |= put(sweep(L[1:3], [6.5, 5.5], 4), 2)
        out |= put(sweep(L[2:], [4.5, 3], 4), 1.5)
        for j in (1, 2):
            out |= put(ellipse(L[j], 5.5 if j == 1 else 4.5, 4.5 if j == 1 else 3.5), 2)
        for c in range(3):
            a = np.pi * 0.95 + (c - 1) * 0.5
            out |= put(sweep([L[-1], L[-1] + A([np.cos(a), np.sin(a)]) * 12], [2.6, 0.6], 4), 1)
    # skull and jaw, with holes for the eye and the nose
    hx = head_xf(P)
    s = HS
    out |= put([np.asarray(jaw_pts(P, hx))], 3)
    sk = put([np.asarray(hx(SKULL, s))], 4)
    out |= sk
    for hn in HORNS:
        out |= put(limb(hx(hn, s), [11, 8, 4, 0][-len(hn):]), 2)
    e = hx([EYE], s)[0]
    for hole, rx, ry in ((e, 5.2, 4.2), (hx([(-42, -2)], s)[0], 2.4, 1.6), (hx([(-26, -1)], s)[0], 4.6, 2.6)):
        hm = raster(X(ellipse(hole, rx * s / 2.2 * 1.4, ry * s / 2.2 * 1.4, P['head_ang']))) & sk
        img[hm] = (8, 7, 10)
        img[hm & ~np.roll(hm, 1, 0)] = (4, 3, 6)
    for i in range(6):
        u = -10 - i * 5.0
        t = raster(X([np.asarray(hx([(u - 1.1, 4.8), (u, 7.6 + (i % 2)), (u + 1.1, 4.8)], s))]))
        img[t] = ramp[3]
    return out, X.pt(e)
