"""N1 props after the user's example: wagon with a barrel, rail fences, a lean-to with firewood, fallen logs,
snow-capped rocks, a stump to sit on, a sword planted by the fire. Every prop is lit and carries real snow."""
import numpy as np, cv2
from north_plate import *

IRON = ramp("0b0b0d", "17171a", "26262b", "3a3a40", "55555c")


def _poly(m, pts):
    cv2.fillPoly(m, [np.int32(pts)], 1)


def _line(m, a, b, th):
    cv2.line(m, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])), 1, th)


def icicles(img, mask, seed, chance=0.3, maxlen=6):
    """Hang icicles under snow caps: from the lowest cap pixel down over the face below it."""
    r = np.random.default_rng(seed)
    m = mask > 0.5
    snow = (img[..., 3] > 0) & (img[..., 2] > 0.45) & (img[..., 2] > img[..., 0] * 1.05)
    below = np.zeros_like(snow); below[:-1] = snow[1:]
    ys, xs = np.nonzero(snow & ~below & np.roll(m, -1, 0))
    for y, x in zip(ys, xs):
        if r.random() > chance:
            continue
        n = int(r.integers(2, maxlen + 1))
        for j in range(1, n + 1):
            if y + j < AH and m[y + j, x]:
                img[y + j, x, :3] = SNOW[8 if j < n * 0.5 else 6]


def wood_prop(M, hgt, seed, cold=0.5, snow_depth=3, ice=True):
    img, _ = lit_object(M, hgt, WOOD, WOOD_WARM, seed, angle=0, nstr=4, cold=cold)
    if snow_depth > 0:
        snowcap(img, M, snow_depth, seed + 1)
    if ice:
        icicles(img, M, seed + 2, 0.25, 4)
    return img


def wagon(x0=690, yb=410):
    M = np.zeros((AH, AW), np.uint8); planks = np.zeros((AH, AW), np.float32)
    _poly(M, [(x0 + 10, yb - 36), (x0 + 116, yb - 46), (x0 + 118, yb - 28), (x0 + 12, yb - 18)])      # bed side
    _poly(M, [(x0 + 12, yb - 40), (x0 + 16, yb - 40), (x0 + 16, yb - 18), (x0 + 12, yb - 18)])       # corner stake
    _poly(M, [(x0 + 112, yb - 50), (x0 + 116, yb - 50), (x0 + 116, yb - 28), (x0 + 112, yb - 28)])
    _line(M, (x0 + 12, yb - 24), (x0 - 18, yb - 2), 3)                                              # shaft in the snow
    wood = M.astype(np.float32)
    seams = np.zeros((AH, AW), np.uint8)
    for k in range(3):
        _line(seams, (x0 + 14, yb - 22 - k * 5), (x0 + 114, yb - 32 - k * 5), 1)
    hgt = cv2.GaussianBlur(wood, (0, 0), 1.0) - seams * 0.5
    img = wood_prop(wood, hgt, 101)
    # wheels: rim, spokes, hub, iron tyre
    for cx, cy, rr in ((x0 + 40, yb - 12, 15), (x0 + 96, yb - 16, 17)):
        W = np.zeros((AH, AW), np.uint8)
        cv2.circle(W, (cx, cy), rr, 1, 3)
        for a in range(0, 180, 30):
            t = np.radians(a)
            _line(W, (cx - rr * np.cos(t), cy - rr * np.sin(t)), (cx + rr * np.cos(t), cy + rr * np.sin(t)), 1)
        cv2.circle(W, (cx, cy), 3, 1, -1)
        Wf = W.astype(np.float32)
        wi = wood_prop(Wf, cv2.GaussianBlur(Wf, (0, 0), 0.8), 102 + cx, snow_depth=1, ice=False)
        tyre = np.zeros((AH, AW), np.uint8); cv2.circle(tyre, (cx, cy), rr + 1, 1, 1)
        wi[tyre > 0, :3] = IRON[3]; wi[tyre > 0, 3] = 1
        over(img, wi)
    # a barrel still standing in the bed
    over(img, barrel(x0 + 76, yb - 42, 8, 15, 104))
    return img


def barrel(cx, yb, rw, h, seed):
    B = np.zeros((AH, AW), np.uint8)
    cv2.rectangle(B, (cx - rw, yb - h), (cx + rw, yb), 1, -1)
    cv2.ellipse(B, (cx, yb - h), (rw, 2), 0, 0, 360, 1, -1)
    Bf = B.astype(np.float32)
    xx = np.arange(AW)[None, :]
    img = wood_prop(Bf, Bf * np.clip(1 - np.abs(xx - cx) / (rw + 1), 0, 1) ** 0.5, seed, snow_depth=3, ice=False)
    for hy in (yb - h + 4, yb - 4):
        img[hy, cx - rw:cx + rw + 1, :3] = IRON[1]; img[hy - 1, cx - rw + 1:cx + rw, :3] = IRON[3]
    return img


def rail_fence(posts, seed, broken=()):
    """posts: list of (x, y_ground, height). Two rails between neighbours unless the gap index is in broken."""
    M = np.zeros((AH, AW), np.uint8)
    for x, y, h in posts:
        _line(M, (x, y), (x, y - h), 3)
    for i, ((x0, y0, h0), (x1, y1, h1)) in enumerate(zip(posts, posts[1:])):
        for f in (0.35, 0.75):
            if i in broken and f == 0.75:
                _line(M, (x0, y0 - h0 * f), (x0 + (x1 - x0) * 0.4, y0 + 2), 2)     # rail fallen to the snow
                continue
            _line(M, (x0, y0 - h0 * f), (x1, y1 - h1 * f), 3)
    Mf = M.astype(np.float32)
    return wood_prop(Mf, cv2.GaussianBlur(Mf, (0, 0), 0.8), seed, snow_depth=1)


def lean_to(x0=830, yb=352):
    M = np.zeros((AH, AW), np.uint8)
    _line(M, (x0, yb), (x0 + 4, yb - 66), 4)                                       # front post
    _line(M, (x0 + 78, yb - 6), (x0 + 78, yb - 44), 4)                              # back post
    _poly(M, [(x0 - 8, yb - 70), (x0 + 90, yb - 46), (x0 + 90, yb - 40), (x0 - 8, yb - 63)])   # slanted roof
    _line(M, (x0 + 8, yb - 60), (x0 + 70, yb - 8), 2)                               # brace
    Mf = M.astype(np.float32)
    img = wood_prop(Mf, cv2.GaussianBlur(Mf, (0, 0), 0.9), 111, snow_depth=6)
    # firewood stacked inside: log ends
    E = np.zeros((AH, AW), np.uint8); r = np.random.default_rng(112)
    for row in range(4):
        for c in range(5):
            cv2.circle(E, (x0 + 18 + c * 9 + (row % 2) * 4, yb - 5 - row * 7), 3, 1, -1)
    Ef = E.astype(np.float32)
    ends = wood_prop(Ef, mask_height(Ef, 2, 0.6), 113, snow_depth=0, ice=False)
    core = cv2.erode(E, np.ones((3, 3), np.uint8)) > 0
    ends[core, :3] = hexc("6a4a2c")                                             # pale cut wood, dark bark ring
    over(ends, img)
    return ends


def log(a, b, th, seed, snow=5):
    M = np.zeros((AH, AW), np.uint8)
    _line(M, a, b, th)
    Mf = M.astype(np.float32)
    bark = strokes(AH, AW, seed, angle=np.degrees(np.arctan2(b[1] - a[1], b[0] - a[0])), length=6, scale=1)
    img = wood_prop(Mf, mask_height(Mf, th / 2, 0.6) + bark * 0.25, seed, snow_depth=snow, ice=False)
    cv2.ellipse(img, (int(b[0]), int(b[1])), (max(2, th // 3), th // 2), 0, 0, 360,
                tuple(float(v) for v in (*WOOD[4], 1.0)), -1)                       # cut end with pale wood
    return img


def rocks(spec, seed):
    R = np.zeros((AH, AW), np.uint8)
    for cx, cy, rx, ry in spec:
        cv2.ellipse(R, (cx, cy), (rx, ry), 0, 180, 360, 1, -1)
        cv2.ellipse(R, (cx, cy), (rx, max(1, ry // 3)), 0, 0, 180, 1, -1)
    Rf = R.astype(np.float32)
    img, _ = lit_object(Rf, mask_height(Rf, 5, 0.7) + noise(AH, AW, 3, seed, octaves=2) * 0.3, STONE, STONE_WARM,
                        seed + 1, angle=30, nstr=5, cold=0.5)
    snowcap(img, Rf, 3, seed + 2)
    return img


def stump_and_sword(sx=330, sy=404, wx=414):
    S = np.zeros((AH, AW), np.uint8)
    cv2.rectangle(S, (sx - 11, sy - 12), (sx + 11, sy), 1, -1)
    Sf = S.astype(np.float32)
    img = wood_prop(Sf, mask_height(Sf, 4, 0.6), 121, snow_depth=1, ice=False)
    img[sy - 12, sx - 10:sx + 11, :3] = WOOD_WARM[3]                                  # cut top catches the fire
    # sword planted in the snow: blade, crossguard, grip, pommel; steel lit from the fire side
    sw = layer()
    for y in range(sy - 40, sy + 2):
        sw[y, wx:wx + 2, :3] = (hexc("d8dde4") if y < sy - 30 else hexc("9aa4b0")); sw[y, wx:wx + 2, 3] = 1
        sw[y, wx - 1, :3] = hexc("5a626e"); sw[y, wx - 1, 3] = 1
    sw[sy - 42:sy - 40, wx - 6:wx + 8, :3] = hexc("8a6a3a"); sw[sy - 42:sy - 40, wx - 6:wx + 8, 3] = 1   # guard
    sw[sy - 52:sy - 42, wx:wx + 2, :3] = hexc("4a2a1a"); sw[sy - 52:sy - 42, wx:wx + 2, 3] = 1          # grip
    sw[sy - 55:sy - 52, wx - 1:wx + 3, :3] = hexc("a07a44"); sw[sy - 55:sy - 52, wx - 1:wx + 3, 3] = 1  # pommel
    over(img, sw)
    return img


def grass(seed, n=60):
    img = layer(); r = np.random.default_rng(seed)
    for _ in range(n):
        x = int(r.uniform(10, 990)); y = int(r.uniform(330, 505))
        if 136 < x < 570 and y < 410:
            continue
        hh = int(4 + (y - 300) / 18 * r.uniform(0.6, 1.4))
        for j in range(int(r.integers(3, 7))):
            dx = int(r.normal(0, hh * 0.35))
            c = WOOD[int(r.integers(1, 4))]
            cv2.line(img, (x + int(r.integers(-1, 2)), y), (x + dx, y - int(hh * r.uniform(0.5, 1))), (*map(float, c), 1.0), 1)
    return img


def props_all():
    L = layer()
    over(L, rail_fence([(84, 362, 22), (106, 360, 22), (128, 358, 22)], 131))                      # behind the house
    over(L, log((640, 342), (744, 330), 9, 141))                                                    # fallen log right
    over(L, lean_to())
    over(L, rail_fence([(770, 332, 18), (790, 331, 18), (812, 330, 18)], 132))
    over(L, wagon())
    over(L, rail_fence([(592, 424, 26), (622, 426, 26), (652, 428, 26), (682, 430, 26), (712, 432, 26)], 133,
                       broken=(2,)))
    over(L, rail_fence([(768, 436, 26), (800, 438, 26), (832, 440, 26), (864, 442, 26), (896, 444, 26)], 134))
    over(L, rocks([(300, 452, 20, 13), (742, 476, 28, 16), (560, 500, 16, 9)], 151))
    over(L, log((110, 440), (276, 474), 15, 142, snow=7))                                           # foreground log
    over(L, log((150, 424), (186, 410), 4, 143, snow=2))                                            # broken branch
    return L
