"""Shot 7: the battle, long ago, on the same field. The dying ancient dragon - the god-spear still in its side - turns on
the valley where people are running; three founders stand in its way. Each holds it with his own art: the Sword master
cuts its breath in two, the Water master turns its tail aside, the North master leaves it his cloak and is on its neck.
It falls; its last breath takes all three. The Sword master's blade breaks in its skull.
    python battle.py look.png [frames]      a sheet of frames
    python battle.py                        out/warrior_lore_battle.mp4 + .gif
"""
import sys
import numpy as np
import kit
from kit import A, W, H, BAR, BS, ease, span, clamp, lerp, spring, Xf
import fx
import body as B
import dragon as D
import figures as F

N = 16 * kit.FPS
T_B2, T_B3, T_B4, T_B5 = 100, 160, 222, 284
GROUND = 206                                  # the ground line in the close shots

# ------------------------------------------------------------------ palettes of the burning evening
SKY_TOP = [(10, 8, 14), (18, 12, 20), (30, 16, 24)]
SKY_MID = [(48, 22, 28), (74, 30, 30), (104, 42, 34)]
SKY_GLOW = [(150, 62, 38), (200, 96, 48), (236, 146, 74)]
FAR = [(22, 14, 20), (34, 20, 24), (50, 28, 30), (70, 38, 34)]
MID = [(14, 10, 14), (22, 15, 18), (34, 22, 24), (52, 32, 30)]
EARTH = [(10, 8, 10), (18, 13, 14), (30, 20, 20), (46, 30, 26), (70, 44, 32), (104, 62, 40)]
ROAD = [(40, 28, 26), (60, 40, 32)]


def earth(img, top, seed, light_x=420, k=1.0):
    """burnt ground from the line `top` down: furrows, ash, the fire's light from the right"""
    m = fx.YY >= top
    depth = np.clip((fx.YY - top) / 40, 0, 1)
    v = 0.55 - depth * 0.35 + (fx.N1 - 0.5) * 0.25 + np.clip((fx.XX - light_x) / 400 + 0.3, 0, 0.6) * 0.4 * k
    img[m] = fx.ramp_at(EARTH, np.clip(v, 0, 1))[m]
    furrow = m & (np.abs(np.sin(fx.XX * 0.05 + fx.N2 * 8 + fx.YY * 0.6)) < 0.06) & (fx.YY > top + 4)
    img[furrow] = EARTH[0]
    edge = m & ~np.roll(m, 1, 0)
    img[edge] = EARTH[4]


# ------------------------------------------------------------------ the wide set (shots 1 and 5)
WIDE_GROUND = 176                             # the plain
RISE = lambda x: 196 - 14 * np.exp(-((x - 150) / 90) ** 2)     # the low rise the three stand on


def build_wide():
    img = fx.sky(SKY_TOP, SKY_MID, SKY_GLOW, 168, seed=11, x_glow=360)
    fx.ridge(img, 150, 26, 40, 3, FAR, light=0.5)
    fx.ridge(img, 164, 14, 24, 4, MID, light=0.3)
    # the valley on the left falls away: lower ground, a river glint, the roofs of the village they are running to
    earth(img, WIDE_GROUND, 5)
    vy = WIDE_GROUND + 2
    for x in range(8, 120, 11):
        h = 4 + (x * 7) % 5
        img[vy - h:vy, x:x + 7] = (26, 18, 22)
        img[vy - h - 3:vy - h, x + 1:x + 6] = (40, 26, 28)
        if (x // 11) % 3 == 0:
            img[vy - 3:vy - 1, x + 3:x + 4] = (240, 170, 80)
    # the rise in front
    ys = RISE(np.arange(W))
    m = fx.YY >= ys[None, :]
    v = 0.42 - np.clip((fx.YY - ys[None, :]) / 50, 0, 1) * 0.3 + (fx.N2 - 0.5) * 0.2
    img[m] = fx.ramp_at(EARTH, np.clip(v, 0, 1))[m]
    rimm = m & ~np.roll(m, 1, 0)
    img[rimm] = EARTH[3]
    return img


ROAD_PTS = [A([236.0, 182.0]), A([170.0, 186.0]), A([100.0, 181.0]), A([30.0, 179.0]), A([-20.0, 178.0])]


def refugees(img, f):
    """a line of torches and carts on the road behind the three, going away to the valley"""
    for i in range(16):
        t = ((i * 0.071 + f * 0.0018) % 1.0)
        seg = t * (len(ROAD_PTS) - 1)
        j = int(seg)
        p = lerp(ROAD_PTS[j], ROAD_PTS[min(j + 1, len(ROAD_PTS) - 1)], seg - j)
        x, y = int(p[0]), int(p[1])
        if not (0 <= x < W - 2):
            continue
        img[y - 3:y, x:x + 1] = (30, 22, 24)                         # a walker
        img[y - 4, x] = (40, 30, 30)
        if i % 3 == 0:                                                 # a torch
            fl = (f // 3 + i) % 2
            img[y - 6, x + 1] = (255, 200, 100) if fl else (240, 140, 60)
        if i % 5 == 2:                                                 # a cart
            img[y - 3:y, x - 4:x] = (36, 26, 26)


# ------------------------------------------------------------------ the founders' poses
def stance():
    return F.pose_stance()


def calm():
    return F.pose_calm()


def north_ready():
    J = F.pose_sheathe()
    J['sword'] = dict(K=A([13.0, 44.0]), ang=0.6, sori=0.0, tsuka=8, blade=24, gold=False)
    return J


def circle(t):
    """the Water master: one turn of the blade, hands high"""
    J = F.pose_calm()
    ang = -1.3 + 5.3 * (t * t * (3 - 2 * t))
    K = A([19.0 + 5 * np.cos(ang), 26.0 + 5 * np.sin(ang)])
    J.update(head=(2, 13), neck=(1, 20), chest=(1, 31))
    J['near_arm'] = [(3, 24), tuple((A([3.0, 24.0]) + K) / 2 + A([2.0, 3.0])), tuple(K)]
    J['far_arm'] = [(-2, 24), tuple((A([-2.0, 24.0]) + K) / 2 + A([0.0, 4.0])), tuple(K - A([np.cos(ang), np.sin(ang)]) * 3)]
    J['far_arm_kw'] = dict(hand_dir=(np.cos(ang), np.sin(ang)), drop=(-1, 7))
    J['sword'] = dict(K=K - A([np.cos(ang), np.sin(ang)]) * 12, ang=ang, sori=0.08, tsuka=12, blade=42)
    return J


def wind(J, f, k=1.0):
    """cloth goes with the hot wind off the fire (from the right)"""
    J = dict(J)
    if 'cloak_s' in J:
        cs = []
        for pts, ws in J['cloak_s']:
            q = []
            for i, p in enumerate(pts):
                s = i / max(len(pts) - 1, 1)
                q.append((p[0] - 6 * s * k + np.sin(f * 0.5 - i) * 2 * s * k, p[1] + np.cos(f * 0.43 - i * 1.3) * 2.4 * s * k))
            cs.append((q, ws))
        J['cloak_s'] = cs
    return J


# ------------------------------------------------------------------ wide set as parallax layers
def build_wide_layers():
    pad = 80
    Wp = W + pad
    save = fx.XX, fx.YY
    sky = fx.sky(SKY_TOP, SKY_MID, SKY_GLOW, 168, seed=11, x_glow=360)
    far = np.zeros((H, W, 3), np.uint8)
    mf, _ = fx.ridge(far, 150, 26, 40, 3, FAR, light=0.5)
    mm, _ = fx.ridge(far, 164, 14, 24, 4, MID, light=0.3)
    plain = np.zeros((H, W, 3), np.uint8)
    earth(plain, WIDE_GROUND, 5)
    mp = fx.YY >= WIDE_GROUND
    vy = WIDE_GROUND + 2
    for x in range(8, 120, 11):                      # the village they are running to, in the valley on the left
        h = 4 + (x * 7) % 5
        plain[vy - h:vy, x:x + 7] = (26, 18, 22)
        plain[vy - h - 3:vy - h, x + 1:x + 6] = (40, 26, 28)
        mp[vy - h - 3:vy, x:x + 7] = True
        if (x // 11) % 3 == 0:
            plain[vy - 3:vy - 1, x + 3:x + 4] = (240, 170, 80)
    rise = np.zeros((H, W, 3), np.uint8)
    ys = RISE(np.arange(W))
    mr = fx.YY >= ys[None, :]
    v = 0.42 - np.clip((fx.YY - ys[None, :]) / 50, 0, 1) * 0.3 + (fx.N2 - 0.5) * 0.2
    rise[mr] = fx.ramp_at(EARTH, np.clip(v, 0, 1))[mr]
    rise[mr & ~np.roll(mr, 1, 0)] = EARTH[3]
    for x in (30, 52, 250, 284, 300):                # broken spears of men who held here before them
        y = int(RISE(x))
        for k in range(14):
            xx, yy = x + k // 3, y - k
            if 0 <= xx < W:
                rise[yy, xx] = (60, 44, 36)
                mr[yy, xx] = True
    return dict(sky=(sky, np.ones((H, W), bool), 0.15), far=(far, mf | mm, 0.35), plain=(plain, mp, 0.75),
                rise=(rise, mr, 1.0))


def put_layer(img, L, cam):
    im, m, depth = L
    dx = int(round(cam * depth))
    if dx:
        im, m = np.roll(im, -dx, 1), np.roll(m, -dx, 1)
    img[m] = im[m]


# ------------------------------------------------------------------ the dragon over time (wide units)
def dragon_pose(f):
    P = D.pose_rear()
    if f < 60:
        roar = ease(span(f, 26, 44)) * (1 - ease(span(f, 50, 60)))
        P = dict(P)
        P['jaw'] = 0.15 + 0.6 * roar
        P['head_ang'] = 0.35 - 0.4 * roar
        return D.sway(P, f, 1.0 + roar)
    if f < T_B2:
        t = ease(span(f, 60, 90))
        Q = D.blend(D.pose_rear(), D.pose_low(), t)
        return D.sway(Q, f, 1.0 - 0.6 * t)
    return D.pose_low()


SET = {}


def wide(f, cam):
    img = np.zeros((H, W, 3), np.uint8)
    L = SET['wide']
    for k in ('sky', 'far', 'plain'):
        put_layer(img, L[k], cam)
    refugees(img, f)
    P = dragon_pose(f)
    X = Xf(0.36, 336 - cam * 0.85, WIDE_GROUND + 2)
    out = D.draw(img, P, X, light=(0.6, -0.5), rim_col=(255, 176, 96), rim_side=(1, 0), f=f)
    if f >= 84:                                     # the breath, at the three on the rise
        mo, dv = D.mouth(P)
        o = X.pt(mo)
        tgt = A([150.0 - cam, 180.0])
        dd = tgt - o
        reach = clamp((f - 84) / 14)
        heat = fx.fire_jet(img, o, dd, np.linalg.norm(dd) * 1.05, 9, f, 84, reach)
        fx.ground_light(img, o[0] + dd[0] * reach * 0.8, o[1] + dd[1] * reach * 0.8 + 10, 90, 0.6)
    put_layer(img, L['rise'], cam)
    for name, x, J in (('water', 120, calm()), ('sword', 148, stance()), ('north', 176, north_ready())):
        xs = x - cam
        Xp = Xf(0.17, xs, RISE(x) - 17)
        B.draw(img, wind(J, f), Xp, B.costume(name), light=(0.7, -0.4), rim_col=(255, 190, 110), rim_side=(1, 0))
    return img


# ------------------------------------------------------------------ close sets
def build_close(seed, glow_x=420):
    img = fx.sky(SKY_TOP, SKY_MID, SKY_GLOW, 196, seed=seed, x_glow=glow_x)
    fx.ridge(img, 176, 30, 60, seed + 1, FAR, light=0.5)
    fx.ridge(img, 192, 16, 30, seed + 2, MID, light=0.3)
    earth(img, GROUND, seed + 3, light_x=glow_x)
    return img


def figure(img, name, J, x, s, f, light=(0.7, -0.4), rim_col=(255, 190, 110)):
    X = Xf(s, x, GROUND - 100 * s)
    m, tip = B.draw(img, wind(J, f), X, B.costume(name), light=light, rim_col=rim_col, rim_side=(1, 0))
    sh = (fx.YY >= GROUND) & (fx.YY <= GROUND + 2) & (np.abs(fx.XX - x - 4 * s) < 22 * s)   # contact shadow
    img[sh & (BS < 0.7)] = EARTH[0]
    return m, tip, X


# ------------------------------------------------------------------ B2: the Sword master cuts the breath in two
SW_X, SW_S = 168, 0.78
CUT_F = 112


def sword_pose(f):
    if f < CUT_F - 4:
        k = ease(span(f, 100, CUT_F - 4))
        J = stance()
        return {**J, 'head': tuple(A(J['head']) + A([-1, 2]) * k)}
    if f < CUT_F - 1:
        return F.pose_lunge()
    if f < CUT_F + 30:
        return F.pose_slash()
    return D.blend(F.pose_slash(), F.pose_lunge(), ease(span(f, CUT_F + 30, CUT_F + 46)) * 0.5) if False else F.pose_slash()


def shot_sword(f):
    img = SET['c_sword'].copy()
    X = Xf(SW_S, SW_X, GROUND - 100 * SW_S)
    o = A([W + 30.0, 112.0])
    d = A([-1.0, 0.15])
    cut = None
    gap = 0.0
    shoulder = X.pt(A([24.0, 40.0]))
    if f >= CUT_F:
        cut = (shoulder + A([44.0, -4.0]), A([0.0, 1.0]))
        gap = 70 + 14 * ease(span(f, CUT_F, CUT_F + 6))
    k = 1 - span(f, 146, 160)
    reach = clamp((f - 102) * 0.44 / (CUT_F + 1 - 102))       # the front reaches him just as the blade comes out
    if f >= 102:
        fx.ground_light(img, 300, GROUND, 260, 0.8 * k)
        fx.fire_jet(img, o, d, 600, 30, f, 102, reach, cut=cut, gap=gap, k=k)
    m, tip, _ = figure(img, 'sword', wind(sword_pose(f), f, 1.6), SW_X, SW_S, f)
    if CUT_F <= f < CUT_F + 8:                        # the line of the cut, straight into the breath, glowing out
        k = 1 - (f - CUT_F) / 8
        a = shoulder + A([6.0, -4.0])
        b = a + A([1.0, -0.15]) * (60 + 220 * min(1.0, (f - CUT_F + 1) / 3))
        fx.straight_smear(img, a, b, 3.5 * k + 0.5, k=k)
    SET['emb'].draw(img, f, wind=(-1.2, -0.2))
    return img


# ------------------------------------------------------------------ B3: the Water master turns the tail aside
WA_X, WA_S = 236, 0.8
TURN = (170, 182)
HIT_W = 178


def tail_tip(f):
    up_, hit, ground = A([420.0, 30.0]), A([268.0, 118.0]), A([96.0, 214.0])
    if f < 170:
        return lerp(A([440.0, 70.0]), up_, ease(span(f, 160, 170)))
    if f < HIT_W:
        t = span(f, 170, HIT_W)
        return lerp(up_, hit, t * t)
    if f < HIT_W + 7:
        return lerp(hit, ground, ease(span(f, HIT_W, HIT_W + 7)))
    return ground + A([np.sin(f * 0.3) * 2, 0])


def draw_tail(img, f):
    tip = tail_tip(f)
    base = A([600.0, -40.0])
    dvec = tip - base
    nrm = A([-dvec[1], dvec[0]]) / (np.linalg.norm(dvec) + 1e-9)
    pts = [base, lerp(base, tip, 0.3) + nrm * 40, lerp(base, tip, 0.6) + nrm * 34, lerp(base, tip, 0.85) + nrm * 12, tip]
    m = kit.raster(kit.sweep(pts, [130, 92, 58, 26, 3], 12))
    under = kit.raster(kit.sweep([p - nrm * w * 0.28 for p, w in zip(pts, [130, 92, 58, 26, 3])], [40, 30, 18, 8, 1], 12)) & m
    kit.paint(img, m, D.SCALE, light=(0.6, -0.6), R=14, rough=D.ROUGH * 0.5, lz=0.45)
    kit.paint(img, under, D.BELLY, light=(0.0, 1.0), R=6, outline=False)
    plates = under & (np.abs(np.sin((fx.XX * 0.6 + fx.YY * 0.8) * 0.5)) < 0.18)
    img[plates] = D.BELLY[1]
    C = kit.catmull(pts, 8)
    for i in range(4, len(C) - 2, 3):                 # spikes along the top of the tail
        a, b = C[i], C[i + 1]
        dv = (b - a) / (np.linalg.norm(b - a) + 1e-9)
        nv = A([dv[1], -dv[0]])
        w = np.interp(i, [0, len(C) - 1], [130, 3])
        if np.dot(nv, nrm) < 0:
            nv = -nv
        sp = kit.raster([np.asarray([a + nv * w * 0.42 - dv * 6, a + nv * (w * 0.5 + 6 + w * 0.12) + dv * 8, a + nv * w * 0.42 + dv * 9])])
        kit.paint(img, sp, D.HORN, light=(0.6, -0.6), R=2)
    kit.rim(img, m, (255, 176, 96), (1, 0))
    return m, tip


def shot_water(f):
    img = SET['c_water'].copy()
    X = Xf(WA_S, WA_X, GROUND - 100 * WA_S)
    if f < TURN[0]:
        J = calm()
    elif f < TURN[1]:
        J = circle(span(f, *TURN))
    else:
        J = D.blend(circle(1.0), calm(), ease(span(f, TURN[1] + 10, TURN[1] + 26)))
    fx.ground_light(img, 360, GROUND, 220, 0.5)
    tm, tip = draw_tail(img, f)
    m, btip, _ = figure(img, 'water', wind(J, f), WA_X, WA_S, f)
    c = X.pt(A([2.0, 40.0]))
    if HIT_W - 1 <= f <= HIT_W + 1:                   # steel on scale: the flash where they meet
        hp = A([268.0, 118.0])
        kit.glow(img, hp[0], hp[1], 34, (255, 240, 200), 1.4)
    fz = HIT_W <= f < HIT_W + 16
    ring = 46 + (0 if fz else (f - HIT_W - 16) * 0.6)
    if f >= HIT_W:
        for i in range(30):                            # the embers the blade went through hang in a ring, then fall
            a = i / 30 * 2 * np.pi
            fall = 0 if fz else (f - HIT_W - 16) ** 1.6 * 0.08 * (1 + (i % 3))
            p = c + A([np.cos(a), np.sin(a) * 0.85]) * ring + A([0, fall])
            if f - HIT_W < 60:
                kit.dot(img, p, 2 if i % 2 else 1, fx.FIRE[5] if fz else fx.FIRE[3])
    fx.dust(img, 110, GROUND, f - HIT_W - 6, size=60, seed=8)
    SET['emb'].draw(img, f, wind=(-0.8, -0.2), frozen_at=HIT_W if fz else None)
    return img


# ------------------------------------------------------------------ B4: the North master gives it his cloak
BITE = 240
DROP = (246, 252)
NO_S = 0.62


def head_root(f):
    """where the huge head's dragon root sits on screen: it comes in from the right, bites, then rears from the stab"""
    if f < BITE:
        x = lerp(700.0, 530.0, ease(span(f, T_B4, BITE)) ** 1.5)
    else:
        x = 530.0 + spring(f - BITE, -8, 9, 5)
    return A([x, 282.0])


def head_pose(f):
    P = D.pose_low()
    P = dict(P)
    if f < BITE - 4:
        P['jaw'] = 0.75
    elif f < BITE:
        P['jaw'] = lerp(0.75, 0.05, span(f, BITE - 4, BITE))
    else:
        P['jaw'] = 0.05
    if f >= DROP[1]:                                     # the blades go in: the head comes up, the mouth opens in a scream
        k = ease(span(f, DROP[1], DROP[1] + 8))
        P['jaw'] = 0.05 + 0.6 * k
        P['head_ang'] = 0.3 - 0.55 * k
        nk = [tuple(A(p) + A([0, -26 * k * i / 3])) for i, p in enumerate(P['neck'])]
        P['neck'] = nk
        P['head'] = nk[-1]
    return D.sway(P, f, 0.4)


CLOAK_X = 214


def crouch():
    """crouched low by the fire smoke, hood up, facing the beast: what the dragon takes for the man"""
    J = F.pose_sheathe()
    J = dict(J, head=(6, 42), neck=(4, 48), chest=(2, 57), waist=(-1, 66), pelvis=(-3, 74),
             near_leg=[(0, 75), (14, 82), (8, 99), (15, 100)], far_leg=[(-6, 74), (4, 86), (-10, 99), (-3, 100)],
             near_arm=[(4, 52), (12, 62), (16, 70)], far_arm=[(0, 52), (6, 64), (12, 72)])
    J.pop('sword', None)
    J.pop('saya', None)
    return J


def fur_cloak(img, f):
    """the decoy: his fur mantle and hood over a crouched shape - empty, as the bite shows"""
    if f >= BITE + 1:
        return
    X = Xf(NO_S, CLOAK_X, GROUND - 100 * NO_S)
    B.draw(img, wind(crouch(), f), X, B.costume('north'), light=(0.7, -0.4), rim_col=(255, 190, 110))


def north_pose(f):
    J = F.pose_plunge()
    J = dict(J)
    J['sword'] = dict(J['sword'], blade=30, gold=False)
    if f < DROP[1]:
        J['sword'] = dict(J['sword'], ang=np.radians(70))
    return J


def shot_north(f):
    img = SET['c_north'].copy()
    shake = spring(f - DROP[1], 4, 4, 3) if f >= DROP[1] else 0.0
    if BITE <= f < BITE + 4:
        shake += 3 * (1 - (f - BITE) / 4)
    fx.ground_light(img, 330, GROUND, 200, 0.5)
    fur_cloak(img, f)
    P = head_pose(f)
    r = head_root(f)
    X = Xf(1.5, r[0], r[1])
    out = D.draw(img, P, X, light=(0.5, -0.6), rim_col=(255, 176, 96), rim_side=(1, 0), f=f, spear=False)
    if BITE <= f < BITE + 30:                            # the cloak in its teeth, rags of fur thrown out
        fx.dust(img, CLOAK_X, GROUND - 10, f - BITE, size=40, col=(150, 148, 150), seed=12, n=14)
    if f >= DROP[0]:
        nk = A(P['neck'][2]) * 0.6 + A(P['neck'][3]) * 0.4
        top = X.pt(nk) + A([0, -1.5 * 20])
        top = A([min(top[0], W - 40.0), max(top[1], BAR + 60.0)])
        y = lerp(-60.0, top[1], ease(span(f, *DROP))) if f < DROP[1] else top[1]
        Xn = Xf(NO_S, top[0] - 4, y - 84 * NO_S)
        B.draw(img, north_pose(f), Xn, B.costume('north'), light=(0.7, -0.4), rim_col=(255, 190, 110))
        if f >= DROP[1]:                                 # the wound spits embers
            for i in range(14):
                a = -np.pi / 2 + (i - 7) * 0.2
                t = (f - DROP[1]) * (0.6 + 0.1 * (i % 4))
                p = top + A([np.cos(a), np.sin(a)]) * t * 3 + A([0, 0.08 * t * t])
                if t < 26:
                    kit.dot(img, p, 2, fx.FIRE[4 + i % 2])
    SET['emb'].draw(img, f, wind=(-0.6, -0.3))
    if shake:
        img = np.roll(img, int(round(shake)), 0)
    return img


# ------------------------------------------------------------------ B5: it falls; the blade breaks; the last breath
FALL = (288, 316)
THRUST = 314
EXHALE = 326
WHITE = 352


def fall_pose(f):
    t = ease(span(f, *FALL))
    P = D.blend(D.pose_low(), D.pose_fallen(), t)
    P = dict(P)
    if f >= EXHALE - 6:
        P['jaw'] = lerp(P['jaw'], 0.6, ease(span(f, EXHALE - 6, EXHALE)))
    return D.sway(P, f, 0.5 * (1 - t))


def sword_run(f):
    if f < 298:
        return stance(), 150.0
    if f < THRUST - 2:
        t = span(f, 298, THRUST - 2)
        J = F.pose_lunge()
        return J, lerp(150.0, 190.0, t)
    J = F.pose_lunge()
    J = dict(J)
    J['near_arm'] = [(25, 40), (38, 44), (50, 44)]
    J['far_arm'] = [(21, 41), (34, 46), (46, 46)]
    J['sword'] = dict(K=A([44.0, 45.0]), ang=-0.08, sori=0.02, tsuka=12, blade=46 if f < THRUST + 2 else 20,
                      broken=f >= THRUST + 2)
    return J, 190.0


def shot_fall(f):
    img = SET['c_fall'].copy()
    fx.ground_light(img, 360, GROUND, 260, 0.6)
    P = fall_pose(f)
    X = Xf(0.82, 376, GROUND + 4)
    shake = spring(f - FALL[1], 5, 5, 4) if f >= FALL[1] else 0.0
    out = D.draw(img, P, X, light=(0.5, -0.6), rim_col=(255, 176, 96), rim_side=(1, 0), f=f, glow=1.0 + span(f, EXHALE, WHITE))
    if f >= FALL[1]:
        fx.dust(img, 300, GROUND, f - FALL[1], size=90, seed=21, n=26)
    J, sx = sword_run(f)
    s = 0.45
    figure(img, 'water', calm(), 106, s, f)
    m, tip, Xs = figure(img, 'sword', J, sx, s, f)
    eye = out['eye']
    if f >= THRUST:                                     # the point stays in the skull, by the eye
        shard = eye + A([-10.0, 6.0])
        kit.dot(img, shard, 2, (230, 236, 240))
        if f - THRUST < 6:
            kit.glow(img, shard[0], shard[1], 30, (255, 240, 200), 1.6 - (f - THRUST) * 0.25)
    if f >= EXHALE:                                     # the last breath rolls out over both of them
        mo, dv = D.mouth(P)
        o = X.pt(mo)
        reach = clamp((f - EXHALE) / 18)
        fx.fire_jet(img, o, A([-1.0, 0.05]), 420, 40, f, EXHALE, reach, k=1.4, seed=5)
        kit.fade(img, clamp((f - EXHALE - 8) / 30) * 0.5, (255, 236, 190))
    SET['emb'].draw(img, f, wind=(-0.8, -0.3))
    if shake:
        img = np.roll(img, int(round(shake)), 0)
    return img


# ------------------------------------------------------------------ the whole shot
LINES = [(8, 96, ['Этот дракон был старше богов. Боги ранили его насмерть,', 'и, умирая, он пошёл на долину, где жили люди.']),
         (110, 214, ['Трое мастеров встали у него на пути. Убить его они не могли,', 'им нужно было только удержать его здесь, пока он не угаснет.']),
         (236, 344, ['Они держали его до рассвета.', 'Последний огонь дракона накрыл всех троих.'])]


def setup():
    if SET:
        return
    SET['wide'] = build_wide_layers()
    SET['c_sword'] = build_close(21, glow_x=470)
    SET['c_water'] = build_close(31, glow_x=420)
    SET['c_north'] = build_close(41, glow_x=320)
    SET['c_fall'] = build_close(51, glow_x=380)
    SET['emb'] = fx.Embers(70, (0, BAR, W, H - BAR), 7, up=0.8)


def frame(f):
    setup()
    if f < T_B2:
        img = wide(f, cam=f * 0.25)
    elif f < T_B3:
        img = shot_sword(f)
    elif f < T_B4:
        img = shot_water(f)
    elif f < T_B5:
        img = shot_north(f)
    else:
        img = shot_fall(f)
    kit.fade(img, 1 - span(f, 0, 12))
    if f >= WHITE:
        kit.fade(img, span(f, WHITE, WHITE + 18), (255, 246, 226))
    kit.bars(img)
    kit.subtitles(img, f, LINES)
    return img


def main():
    if len(sys.argv) > 1:
        picks = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [40, 92, 108, 116, 176, 186, 240, 256, 310, 336]
        kit.sheet(frame, picks, sys.argv[1])
        return
    frames = [frame(f) for f in range(N)]
    print(kit.write('warrior_lore_battle', frames))


if __name__ == '__main__':
    main()
