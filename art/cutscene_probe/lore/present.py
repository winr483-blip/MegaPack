"""The present: shots 1, 2 (with the find) and 8. Night under the rift; the same field as the battle, long after.
    python present.py open look.png [frames]     shots 1-2 sheet          python present.py open     -> out/warrior_lore_open
    python present.py after look.png [frames]    shot 8 sheet             python present.py after    -> out/warrior_lore_after
"""
import sys
import numpy as np
import kit
from kit import A, W, H, BAR, BS, ease, span, clamp, lerp, spring, Xf
import fx
import body as B
import dragon as D
import figures as F
import battle as BT

GROUND = BT.GROUND
NSKY_TOP = [(4, 5, 12), (8, 9, 20), (12, 13, 28)]
NSKY_MID = [(16, 17, 36), (22, 22, 46), (30, 28, 58)]
NSKY_LOW = [(40, 36, 70), (52, 44, 82), (66, 54, 92)]
NFAR = [(10, 11, 22), (16, 16, 30), (24, 22, 40), (34, 30, 52)]
NMID = [(7, 8, 14), (11, 12, 20), (17, 17, 28), (26, 24, 38)]
NEARTH = [(6, 7, 10), (10, 12, 16), (16, 18, 24), (24, 27, 34), (36, 38, 46), (52, 52, 62)]
GRASS = [(8, 12, 14), (14, 20, 22), (22, 32, 30), (34, 46, 40), (50, 62, 52)]
STONE = [(14, 14, 20), (26, 26, 34), (42, 42, 52), (62, 62, 74), (92, 90, 104)]
RIFT = [(120, 90, 200), (176, 150, 240), (226, 214, 255), (252, 250, 255)]
COLD_RIM = (150, 140, 220)
NLIGHT = (-0.2, -0.9)          # the rift is high overhead


# ------------------------------------------------------------------ the rift: a crack across the night sky
def rift_path(x0, y0, length, seed):
    r = np.random.default_rng(seed)
    pts = [A([x0, y0])]
    ang = 0.15
    for i in range(14):
        ang += r.uniform(-0.5, 0.5) * 0.6
        pts.append(pts[-1] + A([np.cos(ang), np.sin(ang)]) * length / 14)
    return pts


RIFT_PTS = rift_path(70, 70, 360, 4)


BRANCHES = [(3, 0.9, 40, 11), (6, -1.0, 34, 12), (9, 1.1, 46, 13), (11, -0.8, 30, 14)]


def draw_rift(img, f, dy=0.0, k=1.0):
    """a tear in the night: a long lens open to a violet dark beyond, edges burning white, thin cracks off it; it breathes"""
    pulse = 0.8 + 0.2 * np.sin(f * 0.11) + (0.35 if (f % 96) < 5 else 0.0)
    pts = [p + A([0.0, dy]) for p in RIFT_PTS]
    nP = len(pts)
    wid = [(1.0 + 9.0 * np.sin(np.pi * i / (nP - 1)) ** 1.5) * pulse * (0.85 + 0.15 * np.sin(i * 2.3 + f * 0.07)) for i in range(nP)]
    glow = np.zeros((H, W), np.float32)
    for p, w in zip(kit.catmull(pts, 3)[::2], np.interp(np.linspace(0, nP - 1, len(kit.catmull(pts, 3)[::2])), np.arange(nP), wid)):
        d = np.hypot(fx.XX - p[0], fx.YY - p[1])
        glow = np.maximum(glow, np.clip(1 - d / (14 + 3 * w), 0, 1) ** 2)
    on = BS < glow * 0.6 * k
    img[on] = np.clip(img[on].astype(np.float32) * 0.55 + A(RIFT[0], np.float32) * 0.5, 0, 255).astype(np.uint8)
    for i0, ang, L, sd in BRANCHES:                      # cracks running off the edges
        r = np.random.default_rng(sd)
        q = [pts[i0]]
        a = np.arctan2(pts[i0 + 1][1] - pts[i0][1], pts[i0 + 1][0] - pts[i0][0]) + ang
        for j in range(5):
            a += r.uniform(-0.6, 0.6)
            q.append(q[-1] + A([np.cos(a), np.sin(a)]) * L / 5)
        cm = kit.raster(kit.sweep(q, [1.4, 1.1, 0.9, 0.7, 0.5, 0.2], 4))
        img[cm] = RIFT[1]
    lens = kit.raster(kit.sweep(pts, wid, 6))
    edge = lens & ~(np.roll(lens, 1, 0) & np.roll(lens, -1, 0) & np.roll(lens, 1, 1) & np.roll(lens, -1, 1))
    inner = lens & ~edge
    img[inner] = (28, 14, 52)
    img[inner & (fx.N1 > 0.55)] = (50, 24, 90)
    sp = inner & (BS < 0.03)
    img[sp] = (220, 200, 255)
    img[edge] = RIFT[2]
    img[edge & (BS < 0.5)] = RIFT[3]
    return pulse


def stars(img, seed, n=140, dy=0.0, y1=150):
    r = np.random.default_rng(seed)
    for _ in range(n):
        x, y = int(r.uniform(0, W)), int(r.uniform(BAR, y1) + dy)
        if BAR <= y < H - BAR:
            img[y, x] = (120, 120, 160) if r.random() < 0.7 else (200, 200, 230)


# ------------------------------------------------------------------ ground and grass
def night_earth(img, top, seed):
    m = fx.YY >= top
    v = 0.5 - np.clip((fx.YY - top) / 50, 0, 1) * 0.35 + (fx.N1 - 0.5) * 0.25
    img[m] = fx.ramp_at(NEARTH, np.clip(v, 0, 1))[m]
    img[m & ~np.roll(m, 1, 0)] = NEARTH[4]


def grass(img, top_fn, x0, x1, f, seed, dens=0.5, tall=7, wind=1.0):
    """blades of grass along a ground line, swaying; they grew over the battle"""
    r = np.random.default_rng(seed)
    for x in range(int(x0), int(x1)):
        if r.random() > dens:
            continue
        y = int(top_fn(x))
        h = int(r.uniform(2, tall))
        lean = np.sin(f * 0.07 + x * 0.21) * wind * 0.25 + 0.15
        tone = GRASS[min(4, 1 + int(r.random() * 3))]
        for k in range(h):
            xx, yy = int(x + lean * k), y - k
            if 0 <= xx < W and BAR <= yy < H - BAR:
                img[yy, xx] = tone if k < h - 1 else GRASS[4]


def cairn(img, x, y, s, seed):
    """a heap of field stones over a grave"""
    r = np.random.default_rng(seed)
    m = np.zeros((H, W), bool)
    rows = [(0, 7), (-1, 5), (-2, 3), (-3, 1)]
    for j, (lift, n) in enumerate(rows):
        for i in range(n):
            cx = x + (i - (n - 1) / 2) * 6.5 * s + r.uniform(-1, 1) * s
            cy = y - (j * 5.2 + 2.6) * s
            m |= kit.raster(kit.ellipse(A([cx, cy]), 3.6 * s, 2.8 * s, r.uniform(-0.4, 0.4)))
    kit.paint(img, m, STONE, light=NLIGHT, R=2.5, rough=fx.N1 * 0.4)
    return m


# ------------------------------------------------------------------ the pilgrim: walk, stop, reach, kneel, pull
def ik(s, w, L1=13.0, L2=11.5, bend=1.0):
    s, w = A(s, float), A(w, float)
    d = w - s
    D_ = float(np.linalg.norm(d)) + 1e-6
    if D_ > L1 + L2:
        L1, L2 = L1 * D_ / (L1 + L2), L2 * D_ / (L1 + L2)
    a = (L1 * L1 - L2 * L2 + D_ * D_) / (2 * D_)
    h = np.sqrt(max(L1 * L1 - a * a, 0.0))
    u = d / D_
    e = s + u * a + A([-u[1], u[0]]) * h * bend
    return [tuple(s), tuple(e), tuple(w)]


def base():
    J = dict(F.pose_sheathe())
    for k in ('sword', 'saya', 'ribbons', 'cloak'):
        J.pop(k, None)
    J['face'] = 1
    return J


def gear(J, f, gust=1.0, staff=True):
    """his travelling cloak off the shoulders, the bundle on his back; the staff in his far hand"""
    nk, ch = A(J['neck'], float), A(J['chest'], float)
    b0 = (nk + ch) / 2 + A([-4.0, 0.0])
    cape = [b0]
    for s in np.linspace(0.2, 1, 5):
        wav = np.sin(f * 0.22 - s * 3.0) * 2.0 * s * gust
        cape.append(b0 + A([-9 * s * gust - 2 * s, 36 * s + wav]))
    J = dict(J)
    J['cloak_s'] = [([tuple(p) for p in cape], [12, 13, 12, 10, 7, 0])]
    J['bundle'] = tuple(ch + A([-9.0, -3.0]))
    return J


def walk(ph, J=None):
    J = base() if J is None else J
    sw = np.sin(ph)
    lift_n, lift_f = max(0.0, np.cos(ph)) * 4, max(0.0, -np.cos(ph)) * 4
    bob = -abs(np.sin(ph)) * 1.4
    for k in ('head', 'neck', 'chest', 'waist', 'pelvis'):
        J[k] = tuple(A(J[k], float) + A([1.5, bob]))
    hp = A(J['pelvis'], float)
    for key, x, lift in (('near_leg', 11 * sw, lift_n), ('far_leg', -11 * sw, lift_f)):
        ank = A([x, 97.5 - lift])
        hip = hp + A([2 if key == 'near_leg' else -2, 1])
        knee = (hip + ank) / 2 + A([4.0 + lift * 0.6, 0.0])
        J[key] = [tuple(hip), tuple(knee), tuple(ank), tuple(ank + A([7.0, 2.5]))]
    sh = A(J['chest'], float) + A([1.0, -6.0])
    J['near_arm'] = ik(sh + A([2, 0]), sh + A([-8 * sw + 3, 21]), bend=-1)
    J['far_arm'] = ik(sh + A([-2, 0]), sh + A([10 + 3 * sw, 18]), bend=-1)
    J['near_arm_kw'] = dict(hand_dir=(0.3, 1), drop=(-2, 6))
    J['far_arm_kw'] = dict(hand_dir=(0.3, 1), drop=(-2, 6))
    J['staff'] = (A(J['far_arm'][2]) + A([2.0, -14.0]), A([14.0 + 3 * sw, 100.0]))
    return J


def stand(J=None):
    J = base() if J is None else J
    sh = A(J['chest'], float) + A([1.0, -6.0])
    J['near_arm'] = ik(sh + A([2, 0]), sh + A([4, 21]), bend=-1)
    J['far_arm'] = ik(sh + A([-2, 0]), sh + A([12, 18]), bend=-1)
    J['near_arm_kw'] = dict(hand_dir=(0.3, 1), drop=(-2, 6))
    J['far_arm_kw'] = dict(hand_dir=(0.3, 1), drop=(-2, 6))
    J['staff'] = (A(J['far_arm'][2]) + A([2.0, -18.0]), A([16.0, 100.0]))
    return J


def kneel():
    J = base()
    J.update(head=(7, 36), neck=(5, 42), chest=(3, 52), waist=(1, 63), pelvis=(0, 71))
    J['near_leg'] = [(3, 72), (17, 74), (17, 97.5), (24, 100)]
    J['far_leg'] = [(-3, 72), (-5, 97), (-24, 98), (-30, 100)]
    return J


def draw_pilgrim(img, J, X, f, rim_col=COLD_RIM, light=NLIGHT, dim=1.0):
    C = B.costume('pilgrim')
    if 'staff' in J:                                     # the staff behind the near side
        a, b = (X.pt(A(p, float)) for p in J['staff'])
        m = kit.raster(kit.sweep([a, b], [max(1.2, 2.4 * X.s), max(1.0, 2.0 * X.s)], 4))
        kit.paint(img, m, B.LEATHER, light=light, R=1.5)
    if 'bundle' in J:
        m = kit.raster(X(kit.ellipse(A(J['bundle'], float), 7.5, 9.0, 0.3)))
        kit.paint(img, m, [(20, 16, 14), (40, 32, 26), (64, 52, 40), (92, 76, 56), (120, 100, 74)], light=light, R=3)
        st = kit.raster(X(kit.sweep([A(J['bundle'], float) + A([5, -7]), A(J['chest'], float) + A([5, 6])], [1.2, 1.2], 3)))
        img[st] = (28, 22, 18)
    return B.draw(img, J, X, C, light=light, rim_col=rim_col, rim_side=(0, -1), dim=dim)


# ------------------------------------------------------------------ shot 1: the road, the waystone
STONE_X = 304
P_S = 0.62
WALK = (16, 112)
X_START, X_STOP = -14.0, 256.0
REACH = (122, 136)
TURN = (150, 160)


def build_road():
    sky = fx.sky(NSKY_TOP, NSKY_MID, NSKY_LOW, 196, seed=61, smoke=0.3, x_glow=200)
    tall = np.zeros((H + 140, W, 3), np.uint8)                # sky is taller: the camera tilts down from it
    tall[:140] = sky[BAR:BAR + 1].repeat(140, 0) * 0 + sky[BAR]
    for y in range(140):
        k = y / 140
        tall[y] = (A(NSKY_TOP[0]) * (1 - k) + A(sky[BAR, 0].astype(float)) * k).astype(np.uint8)
    tall[140:] = sky
    land = np.zeros((H, W, 3), np.uint8)
    mf, _ = fx.ridge(land, 170, 34, 60, 62, NFAR, light=0.25)
    # far below the ridge line, on the plain at the right, the bones lie pale: the place he is going
    far_bones = np.zeros((H, W), bool)
    tmp = land.copy()
    _, eye = D.skeleton(tmp, D.pose_bones(), Xf(0.09, 400, 186), light=NLIGHT,
                        ramp=[(30, 30, 44), (44, 42, 58), (62, 58, 74), (84, 78, 92), (110, 100, 112)])
    fb = np.any(tmp != land, axis=2)
    mm, _ = fx.ridge(land, 192, 12, 30, 63, NMID, light=0.2)
    land[fb & ~mm] = tmp[fb & ~mm]
    night_earth(land, GROUND, 64)
    road = (fx.YY >= GROUND) & (fx.YY < GROUND + 10) & (BS < 0.6)
    land[road] = NEARTH[3]
    m = mf | mm | (fx.YY >= GROUND) | fb
    return dict(sky=tall, land=land, mask=m)


SIGNS = 4


def waystone(img, dy, f, touch=0.0):
    """a standing stone at the fork, the four school marks cut into it; the fourth chiselled away long ago"""
    x, y = STONE_X, GROUND + dy
    poly = [(x - 20, y + 2), (x - 22, y - 50), (x - 17, y - 96), (x - 3, y - 108), (x + 13, y - 100), (x + 20, y - 56), (x + 21, y + 2)]
    m = kit.raster([np.asarray(poly, float)])
    kit.paint(img, m, STONE, light=(-0.6, -0.8), R=5, rough=fx.N1 * 0.6)
    moss = m & (fx.N2 > 0.62) & (fx.YY > y - 30)
    img[moss & (BS < 0.6)] = GRASS[2]
    cut = (34, 30, 44)
    hi = (104, 100, 122)
    cx = x
    rows = [y - 84, y - 62, y - 40, y - 18]
    def carve(p, q):                                     # a cut line: dark groove, its lower lip catching the light
        kit_line(img, p, q, cut)
        kit_line(img, p + A([1, 0]), q + A([1, 0]), cut)
        kit_line(img, p + A([1, 1]), q + A([1, 1]), hi)
    # 1: a blade, point up, with its guard
    carve(A([cx, rows[0] - 9.0]), A([cx, rows[0] + 8.0]))
    carve(A([cx - 4.0, rows[0] + 3.0]), A([cx + 4.0, rows[0] + 3.0]))
    # 2: a wave
    wv = [A([cx - 7 + i * 1.4, rows[1] + np.sin(i * 0.8) * 3.0]) for i in range(11)]
    for p, q in zip(wv[:-1], wv[1:]):
        carve(p, q)
    # 3: a snowflake
    for ang in (0, np.pi / 3, 2 * np.pi / 3):
        d_ = A([np.cos(ang), np.sin(ang)]) * 7
        carve(A([cx, rows[2]]) - d_, A([cx, rows[2]]) + d_)
    # 4: gone. Chisel marks over a rough pale scar where a mark was.
    scar = kit.raster(kit.ellipse(A([cx + 0.5, rows[3]]), 9.0, 7.0, 0.2)) & m
    img[scar] = STONE[3]
    img[scar & (fx.N1 > 0.5)] = STONE[2]
    for i in range(5):
        p = A([cx - 7 + i * 3.2, rows[3] - 6])
        kit_line(img, p, p + A([2.0, 11]), STONE[1])
    if touch > 0:                                        # his fingers on the scar
        kit.glow(img, cx, rows[3], 10, (160, 150, 220), 0.4 * touch)
    return A([cx - 6.0, rows[3]]), m


def kit_line(img, a, b, col):
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
    for t in np.linspace(0, 1, n + 1):
        xx, yy = int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t)
        if 0 <= xx < W and 0 <= yy < H:
            img[yy, xx] = col


def road_pose(f):
    g = f - f % 2
    if g < WALK[0]:
        return gear(stand(), g), X_START
    if g < WALK[1]:
        t = span(g, *WALK)
        x = X_START + (X_STOP - X_START) * (1 - (1 - t) ** 1.4) if t < 1 else X_STOP
        ph = (x - X_START) / (P_S * 26) * np.pi
        return gear(walk(ph), g), x
    J = stand()
    if g >= REACH[0]:                                    # the near hand goes out to the stone, to the scraped mark
        k = ease(span(g, *REACH)) * (1 - ease(span(g, TURN[0], TURN[1])))
        sh = A(J['chest'], float) + A([3.0, -6.0])
        tgt = A([(STONE_X - 9 - X_STOP) / P_S, (GROUND - 18 - (GROUND - 100 * P_S)) / P_S])
        rest = A(J['near_arm'][2], float)
        J['near_arm'] = ik(sh, rest + (tgt - rest) * k, bend=-1)
        J['near_arm_kw'] = dict(hand_dir=(1, 0.2 * (1 - k)), drop=(-2, 6), fist=k < 0.5)
        J['head'] = tuple(A(J['head'], float) + A([1.0, 2.0]) * k)
    if g >= TURN[0]:                                     # and then he looks off to the right, down to the field
        k = ease(span(g, *TURN))
        J['head'] = tuple(A(J['head'], float) + A([1.5, 1.0]) * k)
    return gear(J, g), X_STOP


def shot_road(f):
    S = SET['road']
    dy = int(round(110 * (1 - ease(span(f, 0, 64)))))
    img = S['sky'][140 - int(dy * 0.35) + 0:140 - int(dy * 0.35) + H].copy()
    stars(img, 7, 160, dy=dy * 0.35, y1=180)
    pulse = draw_rift(img, f, dy=dy * 0.35)
    land = np.roll(S['land'], dy, 0)
    m = np.roll(S['mask'], dy, 0)
    m[:dy] = False
    img[m] = land[m]
    touch = ease(span(f, REACH[1] - 4, REACH[1] + 4)) * (1 - ease(span(f, TURN[0], TURN[1])))
    waystone(img, dy, f, touch)
    J, x = road_pose(f)
    X = Xf(P_S, x, GROUND + dy - 100 * P_S)
    draw_pilgrim(img, J, X, f)
    sh = (fx.YY >= GROUND + dy) & (fx.YY <= GROUND + dy + 2) & (np.abs(fx.XX - x - 2) < 12)
    img[sh & (BS < 0.6)] = NEARTH[0]
    grass(img, lambda xx: GROUND + dy + 1, 0, W, f, 65, dens=0.35, tall=6)
    return img


SET = {}


# ------------------------------------------------------------------ shot 2a: the field, wide - the same place as the battle
T_WIDE, T_FIND, N_OPEN = 168, 248, 336
CAIRN_W = (120, 148, 176)


def build_field_wide():
    sky = fx.sky(NSKY_TOP, NSKY_MID, NSKY_LOW, 168, seed=71, smoke=0.3, x_glow=330)
    stars(sky, 9, 160, y1=150)
    land = np.zeros((H, W, 3), np.uint8)
    mf, _ = fx.ridge(land, 150, 26, 40, 3, NFAR, light=0.3)            # the same ridges the battle had behind it
    mm, _ = fx.ridge(land, 164, 14, 24, 4, NMID, light=0.2)
    night_earth(land, BT.WIDE_GROUND, 72)
    m = mf | mm | (fx.YY >= BT.WIDE_GROUND)
    D.skeleton(land, D.pose_bones(), Xf(0.36, 336, BT.WIDE_GROUND + 4), light=NLIGHT)
    m |= np.any(land != 0, axis=2)
    for x in range(8, 120, 11):                                         # the village is gone: low broken walls
        h = 2 + (x * 7) % 3
        land[BT.WIDE_GROUND - h:BT.WIDE_GROUND, x:x + 5] = NEARTH[2]
    ys = BT.RISE(np.arange(W))
    mr = fx.YY >= ys[None, :]
    v = 0.4 - np.clip((fx.YY - ys[None, :]) / 50, 0, 1) * 0.3 + (fx.N2 - 0.5) * 0.2
    land[mr] = fx.ramp_at(NEARTH, np.clip(v, 0, 1))[mr]
    land[mr & ~np.roll(mr, 1, 0)] = NEARTH[4]
    for i, x in enumerate(CAIRN_W):
        cairn(land, x, BT.RISE(x) + 1, 0.42, 80 + i)
    m |= mr
    return dict(sky=sky, land=land, mask=m | np.any(land != 0, axis=2))


def shot_wide(f):
    S = SET['wide']
    img = S['sky'].copy()
    draw_rift(img, f, dy=-20, k=0.8)
    img[S['mask']] = S['land'][S['mask']]
    t = span(f, T_WIDE, T_FIND)
    x = lerp(-10.0, 96.0, t)
    ph = (x + 10) / (0.17 * 26) * np.pi
    J = gear(walk(ph), f - f % 2)
    X = Xf(0.17, x, BT.RISE(x) - 17)
    draw_pilgrim(img, J, X, f)
    grass(img, lambda xx: BT.RISE(xx) + 1, 0, W, f, 73, dens=0.45, tall=4)
    return img


# ------------------------------------------------------------------ shot 2b: the find, closer (the framing of the battle's end)
CAIRNS = ((84, 'hat'), (128, 'fur'), (172, 'saya'))
BLADE_AT = A([232.0, GROUND + 1.0])        # where the hilt comes out of the ground
FS = 0.5
SKX = Xf(0.82, 424, GROUND + 6)
ARRIVE = (T_FIND, T_FIND + 34)
PULSE = 288
KNEEL = (298, 306)
PULL = (308, 318)
POP = 318


def build_close_night():
    img = fx.sky(NSKY_TOP, NSKY_MID, NSKY_LOW, 196, seed=81, smoke=0.3, x_glow=300)
    stars(img, 11, 160, y1=170)
    sky = img.copy()
    fx.ridge(img, 176, 30, 60, 52, NFAR, light=0.3)
    fx.ridge(img, 192, 16, 30, 53, NMID, light=0.2)
    night_earth(img, GROUND, 54)
    D.skeleton(img, D.pose_bones(), SKX, light=NLIGHT)
    for x, what in CAIRNS:
        cairn(img, x, GROUND + 2, 0.9, int(x))
        relic(img, x, what)
    return dict(img=img, sky=sky)


def relic(img, x, what):
    """what they left: his straw hat, a scrap of the wolf fur, the empty scabbard with a strip of red cloth"""
    y = GROUND - 14
    if what == 'hat':
        m = kit.raster([np.asarray([(x - 11, y + 2), (x - 1, y - 7), (x + 10, y + 5), (x + 9, y + 6), (x - 10, y + 4)], float)])
        kit.paint(img, m, [(22, 20, 16), (40, 36, 26), (62, 56, 40), (86, 78, 56), (110, 100, 72)], light=NLIGHT, R=3)
    elif what == 'fur':
        m = kit.raster([np.asarray([(x - 9, y + 2), (x - 6, y - 3), (x + 2, y - 4), (x + 8, y - 1), (x + 10, y + 6), (x + 4, y + 9),
                                    (x - 3, y + 8)], float)])
        kit.paint(img, m, [(26, 28, 34), (48, 50, 58), (76, 76, 84), (104, 104, 110), (136, 134, 138)], light=NLIGHT, R=3,
                  rough=fx.N1 * 0.8)
    else:
        a, b = A([x - 3.0, y + 14]), A([x + 7.0, y - 16])
        m = kit.raster(kit.sweep([a, b], [3.0, 2.6], 4))
        kit.paint(img, m, B.DARK, light=NLIGHT, R=1.5)
        img[kit.raster(kit.ellipse(b, 1.6, 1.6))] = (120, 96, 56)
        rag = kit.raster(kit.sweep([b + A([-1.0, 5.0]), b + A([-6.0, 9.0]), b + A([-7.0, 15.0])], [2.2, 1.8, 1.0], 6))
        img[rag] = (96, 30, 30)
        img[rag & (BS < 0.4)] = (130, 40, 36)


def find_pose(f):
    """(J, x, hilt state): walks in, stops when the light comes, kneels, pulls, it comes out half"""
    g = f if POP - 2 <= f <= POP + 6 else f - f % 2
    if g < ARRIVE[1]:
        t = span(g, *ARRIVE)
        x = lerp(30.0, 210.0, 1 - (1 - t) ** 1.5)
        return gear(walk((x - 30) / (FS * 26) * np.pi), g), x, None
    x = 210.0
    if g < KNEEL[0]:
        J = stand()
        if g >= PULSE + 2:                                # he sees the glint: head goes down to it
            J['head'] = tuple(A(J['head'], float) + A([2.5, 2.5]) * ease(span(g, PULSE + 2, PULSE + 8)))
        return gear(J, g), x, None
    hilt = (BLADE_AT - A([x, GROUND - 100 * FS])) / FS          # the hilt top, in his units
    J = kneel()
    if g < POP:
        strain = span(g, *PULL)
        top = hilt + A([0.0, -22.0])
        jig = A([np.sin(g * 2.7), 0.0]) * 0.8 * strain
        J = {**J, 'chest': tuple(A(J['chest'], float) + A([-2.0, 0.0]) * strain), 'head': tuple(A(J['head'], float) + A([-2.5, 0.5]) * strain)}
        grip = top + jig
        state = ('stuck', grip)
    else:
        t = g - POP
        k = 1 - (1 - min(t / 4.0, 1.0)) ** 2
        look = ease(span(g, POP + 6, POP + 14))
        grip = hilt + A([0.0, -22.0]) + A([-6.0, -16.0]) * k + A([4.0, 6.0]) * look
        J = {**J, 'chest': tuple(A(J['chest'], float) + A([-3.0, 1.0]) * (k - look)),
             'head': tuple(A(J['head'], float) + A([-2.0 + 3 * look, 1.0 + 2 * look]))}
        state = ('out', grip, look)
    sh = A(J['chest'], float) + A([1.0, -6.0])
    J['near_arm'] = ik(sh + A([2, 0]), grip, bend=-1)
    J['far_arm'] = ik(sh + A([-2, 0]), grip + A([-1.0, 4.0]), bend=-1)
    J['near_arm_kw'] = dict(hand_dir=(0, 1), drop=(-2, 5))
    J['far_arm_kw'] = dict(hand_dir=(0, 1), drop=(-2, 5))
    return gear(J, g), x, state


RED = [(40, 8, 12), (96, 20, 24), (170, 40, 36), (220, 80, 56)]


def broken_blade(img, X, state, f):
    """the half sword: red-corded hilt, plain guard, a hand's length of blade ending in a snapped edge"""
    if state is None or state[0] == 'stuck':
        hilt_top = X.pt(state[1]) if state else BLADE_AT + A([0.0, -11.0])
        u = A([0.28, 0.96])
    else:
        hilt_top = X.pt(state[1])
        look = state[2]
        ang = lerp(-1.25, -0.35, look)
        u = -A([np.cos(ang), np.sin(ang)])                  # hilt runs down from the hand; blade goes the other way
    pommel = hilt_top - u * 3.0
    guard = hilt_top + u * 7.0
    tip = guard + u * 13.0 if state and state[0] == 'stuck' else guard - u * 0.0
    if state and state[0] == 'out':
        guard = hilt_top - u * 7.0
        pommel = hilt_top + u * 3.0
        tip = guard - u * 15.0
    hm = kit.raster(kit.sweep([pommel, guard], [2.6, 2.4], 4))
    img[hm] = RED[1]
    img[hm & (BS < 0.4)] = RED[2]
    n = A([-u[1], u[0]])
    gm = kit.raster(kit.sweep([guard - n * 3.2, guard + n * 3.2], [1.8, 1.8], 3))
    img[gm] = (120, 96, 56)
    bm = kit.raster(kit.sweep([guard, tip], [2.2, 1.8], 4))
    if state is None or state[0] == 'stuck':
        bm &= fx.YY < GROUND + 1
    img[bm] = (110, 116, 130)
    img[bm & ~np.roll(bm, 1, 0)] = (200, 206, 220)
    for j in range(3):                                      # the cord off the pommel, swinging
        q = pommel + A([np.sin(f * 0.15 + j) * 1.2 + (j - 1) * 0.8, 2.0 + j * 1.6])
        kit.dot(img, q, 1, RED[2] if j % 2 else RED[1])
    return tip


def shot_find(f):
    S = SET['close']
    img = S['img'].copy()
    pulse = 0.0
    sky_m = np.all(img == S['sky'], axis=2)
    tmp = S['sky'].copy()
    pulse = draw_rift(tmp, f, dy=-50, k=1.0)
    img[sky_m] = tmp[sky_m]
    if PULSE <= f < PULSE + 30:                             # the rift flares; the eye socket of the skull answers, and the blade
        k = 1 - (f - PULSE) / 30
        eye = SKX.pt(D.head_xf(D.pose_bones())([D.EYE], D.HS)[0])
        kit.glow(img, eye[0], eye[1], 16, (170, 150, 240), 1.2 * k)
        kit.glow(img, BLADE_AT[0], BLADE_AT[1] - 8, 22, (200, 190, 255), 1.4 * k)
    J, x, state = find_pose(f)
    X = Xf(FS, x, GROUND - 100 * FS)
    draw_pilgrim(img, J, X, f)
    tip = broken_blade(img, X, state, f)
    if state and state[0] == 'out' and POP + 10 <= f < POP + 20:
        kit.glow(img, tip[0], tip[1], 12, (220, 220, 255), 1.2 * (1 - (f - POP - 10) / 10))
    if state and state[0] == 'out' and f < POP + 12:
        fx.dust(img, BLADE_AT[0], GROUND, f - POP, size=18, col=(30, 30, 38), seed=5, n=10)
    sh = (fx.YY >= GROUND) & (fx.YY <= GROUND + 2) & (np.abs(fx.XX - x - 3) < 14)
    img[sh & (BS < 0.6)] = NEARTH[0]
    grass(img, lambda xx: GROUND + 1, 0, W, f, 83, dens=0.5, tall=7)
    return img


# ------------------------------------------------------------------ shot 8: after the battle. The same framing, now.
N_AFTER = 120


def shot_after(f):
    S = SET['close']
    img = S['img'].copy()
    sky_m = np.all(img == S['sky'], axis=2)
    tmp = S['sky'].copy()
    draw_rift(tmp, f, dy=-50, k=0.7)
    img[sky_m] = tmp[sky_m]
    J = stand()
    J['head'] = tuple(A(J['head'], float) + A([2.5, 3.0]))            # head bowed to the graves
    sh = A(J['chest'], float) + A([1.0, -6.0])
    grip = sh + A([10.0, 22.0])
    J['near_arm'] = ik(sh + A([2, 0]), grip, bend=-1)
    J.pop('staff', None)
    J = gear(J, f - f % 2)
    X = Xf(FS, 230.0, GROUND - 100 * FS)
    draw_pilgrim(img, J, X, f)
    broken_blade(img, X, ('out', grip, 1.0), f)
    grass(img, lambda xx: GROUND + 1, 0, W, f, 83, dens=0.5, tall=7)
    return img


LINES_OPEN = [(10, 80, ['В ту ночь небо треснуло, и всё старое начало просыпаться.', 'Я давно искал, где учили старые школы меча.']),
              (90, 164, ['На камне у дороги было четыре знака.', 'Четвёртый кто-то стесал, и стесал давно.']),
              (176, 244, ['Дорога привела меня на поле, которое все обходят стороной.']),
              (264, 334, ['Под черепом что-то блеснуло в ответ на свет из трещины.', 'Это был меч, вернее, то, что от него осталось.'])]
LINES_AFTER = [(10, 116, ['Ученики похоронили их там же, где они стояли.', 'Меч, который я нашёл, принадлежал первому из них.'])]


def setup():
    if SET:
        return
    SET['road'] = build_road()
    SET['wide'] = build_field_wide()
    SET['close'] = build_close_night()


def frame_open(f):
    setup()
    if f < T_WIDE:
        img = shot_road(f)
    elif f < T_FIND:
        img = shot_wide(f)
    else:
        img = shot_find(f)
    kit.fade(img, 1 - span(f, 0, 16))
    kit.bars(img)
    kit.subtitles(img, f, LINES_OPEN)
    return img


def frame_after(f):
    setup()
    img = shot_after(f)
    kit.fade(img, 1 - span(f, 0, 30), (255, 246, 226))           # out of the battle's white
    kit.fade(img, span(f, N_AFTER - 14, N_AFTER))
    kit.bars(img)
    kit.subtitles(img, f, LINES_AFTER)
    return img


def main():
    which = sys.argv[1]
    fn, n = (frame_open, N_OPEN) if which == 'open' else (frame_after, N_AFTER)
    if len(sys.argv) > 2:
        picks = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else list(range(0, n, n // 8))
        kit.sheet(fn, picks, sys.argv[2])
        return
    print(kit.write('warrior_lore_' + which, [fn(f) for f in range(n)]))


if __name__ == '__main__':
    main()
