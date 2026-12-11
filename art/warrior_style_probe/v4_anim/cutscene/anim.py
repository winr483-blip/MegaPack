"""Sword God style: Sword of Light - animated prototype (parchment).

A living engraving, not tweened flash: every frame is re-rasterised on the 240x135 art grid from the v3
vector rigs, upscaled x4 nearest-neighbour. 12 fps base, holds, hard cuts, impact frames and a hit-stop.

    python anim.py            -> frames/, sword_of_light.gif/.webp/.mp4, cutscene_timeline_sheet.png
"""
import os
import sys
import copy
import shutil
import subprocess
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'v3', 'src'))

from lib import Canvas, Xf, render_figure, dither, shift, dilate, erode, sweep, ellipse, font  # noqa: E402
import figures as F  # noqa: E402
import scene as S  # noqa: E402
from palettes import PARCH as P  # noqa: E402

A = np.array
FW, FH = 240, 135
FPS = 12
SCALE = 4


# ------------------------------------------------------------------ helpers
def unit(v):
    v = A(v, float)
    return v / (np.linalg.norm(v) + 1e-9)


def ik(s, w, l1, l2, bend=1):
    """two-bone elbow; bend=+1 / -1 picks the side"""
    s, w = A(s, float), A(w, float)
    d = np.linalg.norm(w - s)
    d = min(d, l1 + l2 - 0.01)
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = np.sqrt(max(l1 * l1 - a * a, 0))
    u = unit(w - s)
    return s + u * a + A([-u[1], u[0]]) * h * bend


def windy(J, k, amp=1.5, hair_amp=1.2, hem=0.9):
    """four clean flutter phases: tails wave more than roots"""
    J = copy.deepcopy(J)
    ph = k * np.pi / 2
    if 'cloak_s' in J:
        out = []
        for pts, ws in J['cloak_s']:
            n = len(pts)
            q = [(x, y + amp * (i / (n - 1)) ** 1.3 * np.sin(ph + i * 1.2)) for i, (x, y) in enumerate(pts)]
            out.append((q, ws))
        J['cloak_s'] = out
    if 'hair' in J:
        n = len(J['hair'])
        J['hair'] = [(x, y + hair_amp * (i / (n - 1)) * np.sin(ph + 0.8 + i)) for i, (x, y) in enumerate(J['hair'])]
    J['flare_far'] = 15.5 + hem * np.sin(ph)
    J['flare_near'] = 15.5 + hem * np.sin(ph + 1.7)
    return J


def paper_breath(cv, step, mask_keep=None):
    """faint living grain + dust motes, re-seeded every few frames"""
    rng = np.random.default_rng(1000 + step)
    H, W = cv.H, cv.W
    m = rng.random((H, W)) < 0.012
    if mask_keep is not None:
        m &= ~mask_keep
    d = rng.choice([-7, 6, 9], size=(H, W))
    img = cv.img.astype(int)
    img[m] += d[m][:, None]
    cv.img[:] = np.clip(img, 0, 255).astype(np.uint8)
    for _ in range(7):
        x, y = rng.integers(4, W - 4), rng.integers(4, H - 4)
        if mask_keep is None or not mask_keep[y, x]:
            cv.img[y, x] = P['bg'][5] if rng.random() < 0.6 else P['gold_lo']


def shake(cv, dx, dy):
    if dx or dy:
        src = cv.img.copy()
        cv.img[:] = P['ink']
        H, W = cv.H, cv.W
        ys, yd = (slice(0, H - dy), slice(dy, H)) if dy >= 0 else (slice(-dy, H), slice(0, H + dy))
        xs, xd = (slice(0, W - dx), slice(dx, W)) if dx >= 0 else (slice(-dx, W), slice(0, W + dx))
        cv.img[yd, xd] = src[ys, xs]


def star(cv, c, r, core=True):
    """4-point glint, integer arms"""
    x, y = int(round(c[0])), int(round(c[1]))
    for k in range(-r, r + 1):
        col = P['gold_hi'] if abs(k) <= max(1, r // 2) else P['gold']
        for (px, py) in ((x + k, y), (x, y + k)):
            if 0 <= px < cv.W and 0 <= py < cv.H:
                cv.img[py, px] = col
    if r >= 3:
        for k in range(1, r // 2 + 1):
            for (px, py) in ((x - k, y - k), (x + k, y - k), (x - k, y + k), (x + k, y + k)):
                if 0 <= px < cv.W and 0 <= py < cv.H:
                    cv.img[py, px] = P['gold'] if k > 1 else P['gold_hi']
    if core:
        cv.img[y, x] = (255, 244, 214)


def finish(cv, step, keep=None):
    paper_breath(cv, step // 3, keep)
    S.frame_border(cv, P)
    return cv


# ------------------------------------------------------------------ beast helpers
def beast_breath(b, jaw=1.0, head_dy=0.0, head_rot=0.0):
    J = F.beast_joints('loom')
    J['torso'] = [(x, y - b * 0.9) if i in (0, 1, 9, 10, 11, 12, 13, 14) else (x, y) for i, (x, y) in
                  enumerate(J['torso'])]
    for k in ('near_arm', 'far_arm'):
        J[k] = [(J[k][0][0], J[k][0][1] - b), J[k][1], J[k][2]]
    J['head'] = (0, -b * 0.6 + head_dy)
    J['jaw_open'] = jaw
    J['head_rot'] = head_rot
    return J


def eye_flash(cv, X, J):
    c = X.pt(A([2.0, 23.6]) + A(J['head'], float))
    x, y = int(c[0]), int(c[1])
    for dx, dy in ((-3, 0), (3, 0), (0, -2), (0, 2)):
        if 0 <= x + dx < cv.W and 0 <= y + dy < cv.H:
            cv.img[y + dy, x + dx] = P['cin_hi']


# ------------------------------------------------------------------ act 1: stance
def act1(i, step):
    cv = Canvas(FW, FH)
    S.background(cv, P, 11, disc=(104, 50, 30))
    from cutscene import crag_left, crag_right
    crag_left(cv, P, 116)
    crag_right(cv, P, 116)
    S.ground(cv, P, 116, seed=4)
    S.ground_shadow(cv, P, 165, 117, 46)
    S.ground_shadow(cv, P, 54, 117, 24)
    b = [0, 0, 1, 1, 2, 2, 1, 1][i % 8]
    J = beast_breath(b, jaw=1.0 + 0.12 * b)
    BX = Xf(1.0, 128, 16)
    pal = dict(P)
    flash = i in (6, 7)
    if flash:
        pal['eye'] = P['gold_hi']
    beast = render_figure(cv, F.beast(BX, J=J), pal, light=(-1, -1))
    if flash:
        eye_flash(cv, BX, J)
    WJ = windy(F.pose_stance(), (i // 3) % 4)
    WX = Xf(0.74, 54, 42)
    war = render_figure(cv, F.warrior(WJ, WX), P, light=(1, -1), rim2=False)
    # tension: a gold glint runs across the guard near the end of the act
    if i >= 11:
        sw = WJ['sword']
        u = A([np.cos(sw['ang']), np.sin(sw['ang'])])
        T = sw['K'] + u * sw['tsuka']
        nv = A([-u[1], u[0]])
        k = i - 11
        if k < 4:
            p = WX.pt(T + nv * (2.4 - k * 1.6))
            star(cv, p, [1, 2, 2, 1][k])
    return finish(cv, step, beast | war)


# ------------------------------------------------------------------ act 2: dash
def act2(j, step):
    cv = Canvas(FW, FH)
    S.background(cv, P, 21)
    rot = -0.13
    S.ground(cv, P, 128, 100, seed=5)
    S.speed_lines(cv, P, 18, 300 + j, (-20 - j * 10, 10, 200, 110), rot,
                  cols=[P['rim2'], P['bg'][1]], lmin=18, lmax=70)
    jaw = [1.0, 1.0, 1.15, 1.45, 1.5, 1.35, 1.15, 1.05][j]
    hr = [0, 0, -0.03, -0.07, -0.08, -0.05, -0.02, 0][j]
    J = F.beast_joints('loom')
    J['jaw_open'] = jaw
    J['head_rot'] = hr
    beast = render_figure(cv, F.beast(Xf(1.45, 236, -12, rot=rot * 0.6, pivot=(40, 60)), J=J), P, light=(-1, -1))
    xs = [60, 66, 80, 95, 108, 118, 126, 131]
    x = xs[j]
    base = F.pose_lunge()
    # after-images trail in counter-phase to the body's flutter
    if j >= 2:
        for lag, tone, ec in ((2, P['bg'][2], P['gold_dk']), (1, P['bg'][1], P['rim2'])):
            xg = xs[max(0, j - lag)] - 6 * lag
            GJ = windy(base, (j + 2) % 4, amp=2.2)
            m = np.zeros((FH, FW), bool)
            for p in F.warrior(GJ, Xf(1.0, xg, 30 + (x - xg) * 0.0, rot=rot, pivot=(0, 60))):
                if not p.role.startswith('line'):
                    m |= cv.mask(p.polys, p.thr)
            cv.put(m, tone)
            cv.put(m & ~shift(m, 1, -1), ec)
    WJ = windy(base, j % 4, amp=2.2)
    if j < 2:  # coiled: a hair lower before the release
        WX = Xf(1.0, x, 33, rot=rot, pivot=(0, 60))
    else:
        WX = Xf(1.0, x, 30, rot=rot, pivot=(0, 60))
    war = render_figure(cv, F.warrior(WJ, WX), P, light=(1, -1), rim2=False)
    if j >= 2:
        S.speed_lines(cv, P, 7, 400 + j, (x - 120, 30, x - 10, 110), rot, cols=[P['gold_hi'], P['rim']], lmin=20,
                      lmax=46)
        rng = np.random.default_rng(j)
        foot = WX.pt((-44, 93))
        for k in range(10):
            c = foot + A([rng.uniform(-20 - 3 * j, 2), rng.uniform(-6, 3)])
            m = cv.mask(ellipse(c, rng.uniform(0.8, 2.2), rng.uniform(0.6, 1.3)))
            cv.put(m, P['rim2'] if k % 3 else P['gold_lo'])
    shake(cv, *[(2, -1), (-1, 1), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0), (0, 0)][j])
    return finish(cv, step, beast | war)


# ------------------------------------------------------------------ act 3: cut
SLASH_A, SLASH_B = A([246.0, -4.0]), A([-6.0, 141.0])


def slash_pts():
    a, b = SLASH_A, SLASH_B
    return [a, a + (b - a) * 0.3 + A([-3, -2]), a + (b - a) * 0.7 + A([-2, -1]), b]


def make_sparks():
    rng = np.random.default_rng(77)
    out = []
    for t0 in np.linspace(0.25, 0.7, 7):
        o = SLASH_A + (SLASH_B - SLASH_A) * t0
        for _ in range(7):
            a = rng.uniform(0, 2 * np.pi)
            sp = rng.uniform(5, 16)
            col = [P['gold_hi'], P['cin_hi'], P['gold'], P['cin']][rng.integers(0, 4)]
            out.append((o, A([np.cos(a), np.sin(a)]) * sp, col))
    return out


SPARKS = make_sparks()


def draw_sparks(cv, t, life=1.0):
    for o, v, col in SPARKS:
        if t > life:
            continue
        p1 = o + v * t + A([0, 18 * t * t])
        p0 = o + v * max(0, t - 0.18) + A([0, 18 * max(0, t - 0.18) ** 2])
        L = np.linalg.norm(p1 - p0)
        if L < 0.5:
            p0 = p1 - unit(v) * 2.5
        w = max(0.8, 1.6 * (1 - t))
        m = cv.mask(sweep([p0, (p0 + p1) / 2, p1], [0, w, 0.4], 4, (False, False)), 0.3)
        cv.put(m, col)


def act3(m, step):
    cv = Canvas(FW, FH)
    S.background(cv, P, 31)
    bx = Xf(2.05, 92, 4)
    beast = render_figure(cv, F.beast(bx, clean=True), P, light=(-1, -1), depth=7)
    if m in (0, 1):
        # impact frames: the engraving flips to pure contrast
        sl = cv.mask(sweep(slash_pts(), [0, 9, 9, 0], 16, (False, False)))
        if m == 0:
            cv.img[:] = P['cin']
            cv.put(beast, P['ink'])
            cv.put(sl, P['gold_hi'])
            cv.put(sl & ~erode(erode(sl)), (255, 244, 214))
        else:
            cv.img[:] = P['ink']
            cv.put(beast, P['gold_hi'])
            cv.put(beast & ~erode(beast), P['gold'])
            cv.put(sl, P['cin'])
        S.frame_border(cv, P)
        return cv
    widths = {2: 5.5, 3: 5.5, 4: 5.5, 5: 5.0, 6: 4.2, 7: 3.4, 8: 2.6, 9: 2.0, 10: 1.6}
    S.slash(cv, P, slash_pts(), widths[m], halo=m <= 7)
    # sparks: frozen during the hit-stop (m 2..4), then they fly
    t = 0.05 if m <= 4 else (m - 4) * 0.13
    draw_sparks(cv, t)
    shake(cv, *{2: (3, -2), 3: (-2, 2), 4: (2, 1)}.get(m, (0, 0)))
    return finish(cv, step, beast)


# ------------------------------------------------------------------ act 4: silence
MOUTH = A([4.0, 48.0])
SAYA_END = A([-32.0, 62.0])


def sheathe_pose(d, k):
    """d = blade still showing (units) between guard and saya mouth"""
    J = windy(F.pose_sheathe(), k, amp=1.0, hair_amp=0.8, hem=0.5)
    u = unit(MOUTH - SAYA_END)  # direction out of the scabbard
    tsuka = 13.0
    K = MOUTH + u * (tsuka + d)  # pommel
    ang = np.arctan2(-u[1], -u[0])  # sword points into the saya
    J['sword'] = dict(K=K, ang=ang, sori=0.0, tsuka=tsuka, blade=d + 3.0, sheath=d <= 0.01)
    J['saya'] = [tuple(MOUTH), tuple(SAYA_END)]
    J['saya_front'] = True
    grip = K - u * 4.0
    sh = A([2.5, 24.0])
    hd = -u
    wrist = grip - hd * 2.4
    el = ik(sh, wrist, 14.5, 13.5, bend=-1)
    J['near_arm'] = [tuple(sh), tuple(el), tuple(wrist)]
    J['near_arm_kw'] = dict(hand_dir=tuple(hd), drop=(-2, 6))
    return J, K, u


# Act 4: after the guard clicks home the carcass burns out from the seam and blows away as ash
B_S, B_OX, B_OY = 0.98, 44, 18
LA, LB = A([100.0, 14.0]), A([-22.0, 62.0])   # the cut, upper-right -> lower-left
GROUND = 117
CLICK = 8
BURN = 15          # frames for the burning front to cross the whole body
N4 = CLICK + 30    # click + burn + drifting ash + ~0.7 s of silence
_DIS = {}


def dissolve_field():
    """per-pixel burn-out time (in frames after the click) and the beast's own colours, computed once"""
    if _DIS:
        return _DIS
    cv = Canvas(FW, FH)
    cv.img[:] = 0
    X = Xf(B_S, B_OX, B_OY)
    M = render_figure(cv, F.beast(X), P, light=(-1, -1))
    cols = cv.img.copy()
    la, lb = X.pt(LA), X.pt(LB)
    yy, xx = np.mgrid[0:FH, 0:FW]
    d = lb - la
    dist = np.abs(d[0] * (yy + 0.5 - la[1]) - d[1] * (xx + 0.5 - la[0])) / np.linalg.norm(d)
    dn = dist / dist[M].max()
    from lib import value_noise
    nz = value_noise(FW, FH, 7, 808)
    D = 0.62 * dn + 0.38 * nz
    D = (D - D[M].min()) / (D[M].max() - D[M].min())
    td = 1.0 + D * BURN
    ys, xs = np.where(M)
    rng = np.random.default_rng(4040)
    keep = rng.random(len(ys)) < 0.42
    _DIS.update(M=M, cols=cols, td=td, la=la, lb=lb,
                py=ys[keep].astype(float), px=xs[keep].astype(float), pt=td[ys[keep], xs[keep]],
                vx=-rng.uniform(0.25, 1.3, keep.sum()), vy=-rng.uniform(0.15, 0.85, keep.sum()),
                life=rng.uniform(6, 15, keep.sum()), dark=rng.random(keep.sum()) < 0.28,
                jit=rng.uniform(0, 6.28, keep.sum()))
    return _DIS


def draw_ash(cv, k):
    Dz = dissolve_field()
    age = k - Dz['pt']
    live = (age >= 0) & (age < Dz['life'])
    a = age[live]
    f = a / Dz['life'][live]
    x = Dz['px'][live] + Dz['vx'][live] * a - 0.045 * a * a + np.sin(Dz['jit'][live] + a * 0.7) * 0.8
    y = Dz['py'][live] + Dz['vy'][live] * a - 0.012 * a * a
    dark = Dz['dark'][live]
    xi, yi = np.round(x).astype(int), np.round(y).astype(int)
    ok = (xi >= 1) & (xi < FW - 1) & (yi >= 1) & (yi < GROUND)
    for X_, Y_, F_, D_ in zip(xi[ok], yi[ok], f[ok], dark[ok]):
        if D_:
            col = P['ink'] if F_ < 0.6 else P['bg'][1]
        else:
            col = (P['cin_hi'] if F_ < 0.15 else P['cin'] if F_ < 0.32 else P['gold_lo'] if F_ < 0.55
                   else P['bg'][5] if F_ < 0.8 else P['bg'][4])
        cv.img[Y_, X_] = col


def act4(n, step):
    cv = Canvas(FW, FH)
    S.background(cv, P, 41, disc=(186, 46, 24))
    from cutscene import crag_left
    crag_left(cv, P, 116)
    S.ground(cv, P, 116, seed=6)
    X = Xf(B_S, B_OX, B_OY)
    keep = np.zeros((FH, FW), bool)
    k = n - CLICK
    if k < 0:
        # absolutely whole, absolutely still
        S.ground_shadow(cv, P, 88, 117, 46)
        keep |= render_figure(cv, F.beast(X), P, light=(-1, -1))
    else:
        Dz = dissolve_field()
        M, td = Dz['M'], Dz['td']
        alive = M & (td > k)
        frac = alive.sum() / M.sum()
        if frac > 0.05:
            S.ground_shadow(cv, P, 88, 117, 46 * frac ** 0.5, 2.0 * min(1.0, frac * 2))
        cv.img[alive] = Dz['cols'][alive]
        keep |= alive
        if k == 0:
            # the click: the seam tears open across the whole body in one frame
            la, lb = Dz['la'], Dz['lb']
            seam = cv.line_mask([la, lb], 3.2) & dilate(M)
            cv.put(dither(cv.line_mask([la, lb], 7.5) & ~seam, 0.45), P['cin_lo'])
            cv.put(seam, P['cin'])
            cv.put(cv.line_mask([la, lb], 1.2) & dilate(M), P['gold_hi'])
        else:
            # burning front: a ragged ember rim eats outward from the cut
            front = alive & (td <= k + 1.4)
            hot = alive & (td <= k + 0.6)
            cv.put(front, P['cin'])
            cv.put(hot, P['cin_hi'])
            cv.put(hot & dither(np.ones_like(hot), 0.35), P['gold_hi'])
            # pixels behind the front char to ink-grey before they go
            char = alive & (td <= k + 2.6) & ~front
            cv.put(dither(char, 0.5), P['bg'][1])
            draw_ash(cv, k)
    S.ground_shadow(cv, P, 198, 117, 16)
    d = [12.0] * 4 + [5.0] * 4 + [0.0]
    dd = d[n] if n <= CLICK else 0.0
    WJ, K, u = sheathe_pose(dd, (n // 4) % 4 if n <= CLICK else (n // 6) % 4)
    WX = Xf(0.74, 198, 42)
    keep |= render_figure(cv, F.warrior(WJ, WX), P, light=(1, -1), rim2=False)
    if CLICK <= n <= CLICK + 4:
        star(cv, WX.pt(MOUTH + u * 0.5) + A([0, -1]), [2, 4, 6, 4, 2][n - CLICK])
    return finish(cv, step, keep)


# ------------------------------------------------------------------ timeline
ACTS = [('Акт 1 · Стойка', act1, 16), ('Акт 2 · Рывок', act2, 8), ('Акт 3 · Разрез', act3, 11),
        ('Акт 4 · Тишина', act4, N4)]


def render_all(out_dir):
    frames = []
    step = 0
    for name, fn, n in ACTS:
        for i in range(n):
            cv = fn(i, step)
            frames.append((name, i, step, cv.pil(SCALE)))
            step += 1
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    for _, _, st, im in frames:
        im.save(os.path.join(out_dir, 'f%03d.png' % st))
    return frames


def to_gif(frames, path):
    # merge identical consecutive frames into longer holds (crisp, small)
    ims, starts = [], []
    for k, (_, _, _, im) in enumerate(frames):
        if not (ims and np.array_equal(np.asarray(ims[-1]), np.asarray(im))):
            ims.append(im)
            starts.append(k)
    starts.append(len(frames))
    # GIF counts in 1/100 s: round each frame's start time so the loop stays exactly 12 fps on average
    cs = [int(round(k * 100 / FPS)) for k in starts]
    durs = [(b - a) * 10 for a, b in zip(cs, cs[1:])]
    pal = [im.convert('P', palette=Image.ADAPTIVE, colors=255, dither=Image.NONE) for im in ims]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=durs, loop=0, disposal=1, optimize=False)


def to_video(frame_dir, mp4, webp):
    exe = shutil.which('ffmpeg')
    if not exe:
        return False
    pat = os.path.join(frame_dir, 'f%03d.png')
    subprocess.run([exe, '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', pat, '-c:v', 'libx264',
                    '-pix_fmt', 'yuv420p', '-crf', '10', '-tune', 'animation', '-movflags', '+faststart', mp4],
                   check=True)
    subprocess.run([exe, '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', pat, '-c:v', 'libwebp_anim',
                    '-lossless', '1', '-loop', '0', webp], check=False)
    return True


KEY = [(0, 0), (0, 7), (0, 12), (0, 15),
       (1, 0), (1, 3), (1, 5), (1, 7),
       (2, 0), (2, 1), (2, 3), (2, 8),
       (3, 6), (3, CLICK), (3, CLICK + 7), (3, N4 - 1)]
NOTES = {(0, 0): 'общий план, ветер', (0, 7): 'вспышка глаза, вдох', (0, 12): 'блик по гарде', (0, 15): 'пауза перед срывом',
         (1, 0): 'склейка + толчок камеры', (1, 3): 'выпад, шлейф-тени', (1, 5): 'пасть навстречу', (1, 7): 'на подходе',
         (2, 0): 'импакт: киноварь', (2, 1): 'импакт: инверсия', (2, 3): 'hit-stop + тряска', (2, 8): 'разлёт искр',
         (3, 6): 'зверь цел, вкладывает клинок', (3, CLICK): 'щелчок: звезда и шов',
         (3, CLICK + 7): 'туша выгорает в пепел', (3, N4 - 1): 'пепел унесло, тишина'}


def contact_sheet(frames, path, scale=3):
    idx = {}
    k = 0
    for ai, (_, _, n) in enumerate(ACTS):
        for i in range(n):
            idx[(ai, i)] = k
            k += 1
    tw, th = FW * scale, FH * scale
    pad, gap, cap = 28, 18, 56
    W = pad * 2 + tw * 4 + gap * 3
    H = 120 + (th + cap + gap) * 4
    sheet = Image.new('RGB', (W, H), (14, 10, 7))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 26), 'СТИЛЬ БОГА МЕЧА · «МЕЧ СВЕТА» — таймлайн', font=font('palab.ttf', 40),
           fill=tuple(int(c) for c in P['gold_hi']))
    total = sum(n for _, _, n in ACTS) / FPS
    d.text((pad, 76), '16 ключевых кадров · 12 fps · цикл %.2f с · сетка 240×135, вывод ×4' % total,
           font=font('pala.ttf', 22), fill=(190, 160, 115))
    for j, key in enumerate(KEY):
        st = idx[key]
        name, i, _, im = frames[st]
        small = im.resize((FW, FH), Image.NEAREST).resize((tw, th), Image.NEAREST)
        x = pad + (j % 4) * (tw + gap)
        y = 120 + (j // 4) * (th + cap + gap)
        sheet.paste(small, (x, y))
        d.text((x, y + th + 6), '%.2f с  ·  кадр %d' % (st / FPS, st), font=font('palab.ttf', 21),
               fill=tuple(int(c) for c in P['gold']))
        d.text((x, y + th + 31), '%s — %s' % (name, NOTES[key]), font=font('pala.ttf', 19), fill=(190, 160, 115))
    sheet.save(path)


if __name__ == '__main__':
    fdir = os.path.join(HERE, 'frames')
    frames = render_all(fdir)
    to_gif(frames, os.path.join(HERE, 'sword_of_light.gif'))
    ok = to_video(fdir, os.path.join(HERE, 'sword_of_light.mp4'), os.path.join(HERE, 'sword_of_light.webp'))
    contact_sheet(frames, os.path.join(HERE, 'cutscene_timeline_sheet.png'))
    print('frames', len(frames), 'seconds', len(frames) / FPS, 'video', ok)
