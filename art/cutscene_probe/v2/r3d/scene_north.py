"""North N1 as a 3D scene: ruined post station, lean-to with firewood, wagon, fences, logs, rocks, terrain.
Units: metres, Y up. Materials are ints, painted later by shade.py."""
import numpy as np
from mesh import Scene, rot_y, rot_z, rot_x

SNOWG, STONE, WOOD, PLANK, FUR, STEEL, ROCK, WHEEL, LOGEND, SKIN = range(10)
FIRE_POS = np.array([-3.0, 0.25, 5.3])
R = np.random.default_rng(7)


def terrain_h(X, Z):
    h = 0.22 * np.sin(X * 0.9 + 1.3) * np.sin(Z * 0.7) + 0.12 * np.sin(X * 2.3 + Z * 1.7) + 0.07 * np.sin(X * 4.1 - Z * 3.3)
    h += 0.35 * np.clip((np.abs(X) - 12) / 8, 0, 1) ** 2                      # snow rises to the forest edges
    h += 0.25 * np.exp(-(((X + 8) / 2.5) ** 2 + ((Z - 1) / 1.5) ** 2))      # drift by the gable
    return h


def wall_run(S, x0, x1, z, heights, thick=0.5, gaps=()):
    """A straight stone wall along x, built of 0.5 m columns of given heights (broken top). gaps: (xa, xb, ytop)."""
    xs = np.arange(x0, x1, 0.3)
    o = S.obj()
    for i, x in enumerate(xs):
        f = (x - x0) / 0.5
        k = min(int(f), len(heights) - 1); k2 = min(k + 1, len(heights) - 1)
        h = heights[k] + (heights[k2] - heights[k]) * (f - int(f)) + R.uniform(-0.15, 0.15)
        h = max(h, 0) if heights[k] > 0.05 else 0
        xc = x + 0.15
        cut = [(ya, yb) for xa, xb, ya, yb in gaps if xa <= xc <= xb]
        if cut:
            ya, yb = cut[0]
            if ya > 0.05:
                S.box((xc, ya / 2, z), (0.3, ya, thick), STONE, obj=o)
            if h > yb:
                S.box((xc, (yb + h) / 2, z), (0.3, h - yb, thick), STONE, obj=o)
        elif h > 0.05:
            S.box((xc, h / 2, z), (0.3, h, thick), STONE, obj=o)
    return o


def station(S):
    # left gable end wall (x = -7..-6.5), with its triangle and a chimney
    gab = [(2.0, 0), (7.0, 0), (7.0, 3.0), (4.5, 4.6), (2.0, 3.0)]
    S.prism(gab, 0.5, (-6.5, 0, 0), STONE, R=rot_y(-np.pi / 2))
    S.box((-6.75, 4.0, 6.1), (0.9, 2.8, 0.9), STONE)
    # back wall, full height on the left, falling apart to the right, with a doorway
    wall_run(S, -6.5, 1.0, 6.75, [3.0] * 7 + [2.9, 2.6, 2.2, 2.0, 1.7, 1.3, 1.0, 0.8], gaps=[(-1.2, -0.2, 0.0, 2.2)])
    # front wall: a tall piece with a window by the gable, then rubble stubs so we see inside
    wall_run(S, -6.5, -4.0, 2.25, [2.9, 2.8, 2.6, 2.3, 1.9], gaps=[(-5.6, -4.9, 1.1, 1.9)])
    wall_run(S, -4.0, 1.0, 2.25, [1.2, 0.8, 0.5, 0.2, 0.0, 0.0, 0.3, 0.6, 0.9, 1.1])
    # right gable end, collapsed low
    for z in np.arange(2.5, 6.6, 0.5):
        h = 1.0 + 0.4 * np.sin(z * 2) + R.uniform(-0.15, 0.15)
        S.box((0.75, h / 2, z + 0.25), (0.5, h, 0.5), STONE)
    # roof: ridge beam (snapped), what is left of the back roof plane, bare rafters at the front
    S.cylinder((-7.1, 4.55, 4.5), (-1.8, 4.45, 4.5), 0.13, WOOD, seg=6)
    S.cylinder((-1.8, 4.45, 4.5), (-0.9, 3.1, 4.1), 0.12, WOOD, seg=6)
    o = S.obj()
    for i, x in enumerate(np.arange(-7.0, -3.6, 0.25)):                      # planks on the back slope
        dx = 0.24
        S.quad((x, 4.6, 4.5), (x + dx, 4.6, 4.5), (x + dx, 2.95, 7.25), (x, 2.95, 7.25), PLANK, o)
    for x in (-6.0, -5.0, -4.0, -3.0):                                       # rafters on the open side
        S.cylinder((x, 4.55, 4.5), (x, 2.95, 1.9), 0.08, WOOD, seg=5)
    S.cylinder((-2.0, 4.45, 4.5), (-1.6, 2.4, 2.6), 0.08, WOOD, seg=5)       # one hanging loose
    for x in (-3.4, -2.6, -1.8):                                             # back rafters beyond the planks
        S.cylinder((x, 4.5, 4.5), (x, 2.95, 7.1), 0.08, WOOD, seg=5)


def figure(S):
    """Hooded traveller sitting by the fire, hands toward it (built of cones, so he has volume)."""
    x, z = -3.95, 5.0
    o = S.obj()
    S.cylinder((x, 0.0, z), (x + 0.05, 0.95, z + 0.05), (0.48, 0.26), FUR, seg=10, obj=o)        # cloak
    S.cylinder((x + 0.05, 0.92, z + 0.05), (x + 0.12, 1.32, z + 0.08), (0.24, 0.1), FUR, seg=8, obj=o)  # hood
    S.cylinder((x + 0.15, 0.8, z - 0.1), (x + 0.6, 0.55, z - 0.05), 0.09, FUR, seg=6, obj=o)     # arm
    S.cylinder((x + 0.15, 0.8, z + 0.15), (x + 0.6, 0.57, z + 0.12), 0.09, FUR, seg=6, obj=o)    # arm
    S.box((x + 0.66, 0.56, z + 0.03), (0.12, 0.1, 0.22), SKIN, obj=o)                           # hands
    S.box((x + 0.35, 0.25, z), (0.5, 0.35, 0.55), FUR, obj=o)                                   # knees under cloak
    S.box((x + 0.16, 1.12, z + 0.06), (0.08, 0.16, 0.12), SKIN, obj=o)                          # face in the hood
    # his sword planted in the floor by the fire
    s = S.obj()
    S.box((-2.4, 0.5, 5.6), (0.05, 1.0, 0.012), STEEL, obj=s)
    S.box((-2.4, 1.02, 5.6), (0.3, 0.04, 0.05), WOOD, obj=s)
    S.box((-2.4, 1.15, 5.6), (0.04, 0.22, 0.04), WOOD, obj=s)


def lean_to(S, x0=4.5, z0=6.0):
    for dx, dz, h in ((0, 0, 2.0), (2.6, 0, 2.0), (0, 2.2, 2.5), (2.6, 2.2, 2.5)):
        S.cylinder((x0 + dx, 0, z0 + dz), (x0 + dx, h + 0.1, z0 + dz), 0.09, WOOD, seg=6)
    o = S.obj()
    for i in range(12):                                                      # roof boards, sloping to the front
        x = x0 - 0.3 + i * 0.27
        S.box((x + 0.13, 2.3, z0 + 1.1), (0.25, 0.07, 2.9), PLANK, R=rot_x(np.arctan2(0.5, 2.2)), obj=o)
    o = S.obj()
    for row in range(6):                                                     # firewood stack, ends to the camera
        for c in range(10):
            x = x0 + 0.2 + c * 0.24 + (row % 2) * 0.1
            y = 0.12 + row * 0.21
            S.cylinder((x, y, z0 + 0.3), (x, y, z0 + 1.9), 0.11, WOOD, seg=7, obj=o, cap_mat=LOGEND)


def wagon(S, x0=4.2, z0=2.0):
    tilt = rot_z(0.08)                                                       # one wheel sunk in the snow
    c = np.array([x0, 0.85, z0])
    S.box(c, (2.4, 0.12, 1.2), PLANK, R=tilt)
    for dz in (-0.58, 0.58):
        S.box(c + tilt @ np.array([0, 0.25, dz]), (2.4, 0.4, 0.06), PLANK, R=tilt)
    for dx in (-1.17, 1.17):
        S.box(c + tilt @ np.array([dx, 0.25, 0]), (0.06, 0.4, 1.2), PLANK, R=tilt)
    S.cylinder(c + np.array([-1.2, -0.25, 0]), (x0 - 2.6, 0.08, z0 - 0.3), 0.06, WOOD, seg=5)     # shaft
    for dx, dz, r in ((-0.8, -0.7, 0.48), (0.8, -0.7, 0.5), (0.8, 0.7, 0.5)):
        p = c + tilt @ np.array([dx, -0.35, dz])
        S.cylinder(p, p + np.array([0, 0, 0.09 * np.sign(dz)]), r, WHEEL, seg=16)
    S.cylinder((x0 - 1.4, 0.05, z0 + 1.2), (x0 - 1.4, 0.14, z0 + 1.2), 0.48, WHEEL, seg=16)       # wheel off, lying
    S.cylinder((x0 + 0.4, 1.0, z0 + 0.1), (x0 + 0.42, 1.75, z0 + 0.1), 0.3, WOOD, seg=10, cap_mat=LOGEND)  # barrel


def fence(S, pts, broken=()):
    for i, (x, z) in enumerate(pts):
        S.cylinder((x, -0.1, z), (x, 1.15 + R.uniform(-0.1, 0.05), z), 0.07, WOOD, seg=5)
    for i, ((xa, za), (xb, zb)) in enumerate(zip(pts, pts[1:])):
        for y in (0.45, 0.9):
            if i in broken and y > 0.5:
                S.cylinder((xa, y, za), ((xa + xb) / 2, 0.08, (za + zb) / 2), 0.045, WOOD, seg=5)
                continue
            S.cylinder((xa, y, za), (xb, y + R.uniform(-0.05, 0.05), zb), 0.045, WOOD, seg=5)


def rock(S, x, z, r, h):
    S.cylinder((x, -0.2, z), (x + R.uniform(-0.1, 0.1), h, z), (r, r * 0.6), ROCK, seg=6)


def turn(S, n0, a, c):
    Rm = rot_y(a)
    for i in range(n0, len(S.t)):
        S.t[i] = [c + Rm @ (np.asarray(p) - c) for p in S.t[i]]
        S.n[i] = [Rm @ np.asarray(q) for q in S.n[i]]


def build():
    S = Scene()
    S.heightfield(-26, 26, -9, 34, 104, 86, terrain_h, SNOWG)
    n0 = len(S.t)
    station(S); figure(S)
    turn(S, n0, 0.6, np.array([-3.0, 0, 4.5]))      # swing the gable end toward the camera
    lean_to(S); wagon(S)
    fence(S, [(1.8, 0.2), (3.2, 0.0), (4.6, -0.2), (6.0, -0.3), (7.4, -0.3), (8.8, -0.2)], broken=(2,))
    fence(S, [(-11, 8.5), (-9.6, 8.4), (-8.2, 8.3)])
    fence(S, [(7.6, 9.0), (9.0, 9.2), (10.4, 9.3)])
    S.cylinder((-9.5, 0.3, -1.5), (-5.5, 0.3, -3.0), 0.32, WOOD, seg=9, cap_mat=LOGEND)       # foreground log
    S.cylinder((1.5, 0.25, 9.5), (4.2, 0.25, 10.2), 0.27, WOOD, seg=9, cap_mat=LOGEND)        # fallen log behind
    for x, z, r, h in ((-5.0, -1.0, 0.5, 0.35), (2.5, -3.5, 0.7, 0.45), (6.5, -2.0, 0.45, 0.3), (-1.0, 0.6, 0.3, 0.2)):
        rock(S, x, z, r, h)
    S.box((-1.6, 0.1, 1.0), (1.0, 0.08, 2.0), PLANK, R=rot_y(0.6))                            # torn-off door
    return S
