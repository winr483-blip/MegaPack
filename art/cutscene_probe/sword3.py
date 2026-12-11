"""The Sword, third cut. Nobody holds a pose for its own sake any more.

The students drill the draw over and over, each on his own rhythm (the "years" of the line). The master stands upright
and easy at the edge, hand nowhere near the hilt. When the wind drops the students finish their last repetition, step
out of the stance and watch. The master draws once from a plain standing posture; the sea of clouds parts. He puts the
blade away and the students bow.

    python sword3.py look.png [frames]
    python sword3.py                       out/sword_v3.mp4 and .gif
"""
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
import sword2 as V  # noqa: E402
from sword2 import (A, W, H, FPS, LIGHT, TOP_Y, MASTER, STUDENTS, CUT, FLICK, NOTO, HOME, QUIET, N, G,  # noqa: E402
                    F, anim, blend, Xf, ease, span, shifted, spring, with_lag, gust, wind_level, stand, to_screen,
                    pose_draw, pose_flick, MOUTH)


# ------------------------------------------------------------------ two kits of the same technique
def pose_up():
    """standing easy: upright, left hand resting on the saya mouth, right arm loose"""
    J = dict(F.pose_calm())
    J['near_arm'] = [(3, 24), (6, 36), (7, 48)]
    J['near_arm_kw'] = dict(hand_dir=(0.2, 1), drop=(0, 6))
    J['far_arm'] = [(-2, 24), (-1, 36), (6, 47)]
    J['far_arm_kw'] = dict(hand_dir=(1, 0.2), drop=(-2, 6))
    J['saya'] = [(6, 48), (-30, 60)]
    J['sword'] = dict(K=A([19.3, 43.6]), ang=np.arctan2(4.4, -13.3), sheath=True, tsuka=14)
    return J


def pose_up_ready():
    """the same, the right hand come up onto the hilt and the knees given a little"""
    J = pose_up()
    J['near_arm'] = [(3, 24), (11, 34), (19, 43)]
    J['near_arm_kw'] = dict(hand_dir=(0.6, 0.5), drop=(-2, 6))
    return J


def pose_draw_up(over=0.0):
    J = pose_up()
    J.update(head=(3, 13), neck=(2, 20), chest=(3, 30))
    J['near_arm'] = [(5, 25), (19, 28), (33, 27 - 2 * over)]
    J['near_arm_kw'] = dict(hand_dir=(1, -0.2), drop=(-3, 6))
    J['far_arm'] = [(-1, 25), (-6, 36), (-1, 48)]
    J['saya'] = [(1, 50), (-34, 57)]                     # saya-biki: the left hand pulls the scabbard back
    J['sword'] = dict(K=A([33.0, 27.0 - 2 * over]), ang=-0.22 - 0.12 * over, sori=0.08, tsuka=12, blade=46)
    return J


def pose_flick_up():
    J = pose_draw_up()
    J['near_arm'] = [(5, 25), (18, 33), (29, 39)]
    J['sword'] = dict(K=A([29.0, 39.0]), ang=0.75, sori=0.08, tsuka=12, blade=46)
    return J


KIT = {
    'stance': dict(rest=F.pose_stance, ready=F.pose_stance, draw=pose_draw, flick=pose_flick, mouth=MOUTH,
                   home=A([23.6, 52.6]), sink=A([-2.5, 3.0]), arc=(A([20.0, 54.0]), A([41.0, 35.0]))),
    'up': dict(rest=pose_up, ready=pose_up_ready, draw=pose_draw_up, flick=pose_flick_up, mouth=A([6.0, 48.0]),
               home=A([19.3, 43.6]), sink=A([-1.0, 2.5]), arc=(A([17.0, 44.0]), A([33.0, 27.0]))),
}


def noto(kit, t):
    """the blade slides home along the saya; the hand ends on the hilt"""
    fl, rest = kit['flick'](), kit['ready']()
    if t >= 1:
        return rest
    J = dict(blend(fl, rest, ease(t)))
    K0 = A(fl['sword']['K'], float)
    K = K0 + (kit['home'] - K0) * ease(t)
    J['near_arm'] = list(J['near_arm'][:2]) + [(float(K[0]), float(K[1]))]
    m = kit['mouth']
    J['sword'] = dict(K=K, ang=float(np.arctan2(m[1] - K[1], m[0] - K[0])), sori=0.04, tsuka=12,
                      blade=max(0.0, float(np.linalg.norm(K - m)) - 2))
    return J


def iai(kit, T, t):
    """one draw-flick-sheathe, t frames from the moment of the draw. T: (wind-up, flick, sheathe, home) offsets"""
    a, fl, nt, hm = T
    if t < a:
        return kit['rest']()
    if t < 0:                                            # anticipation: hand to the hilt, sink, go still
        k = ease(span(t, a, a * 0.35))
        return shifted(blend(kit['rest'](), kit['ready'](), ease(span(t, a, a * 0.5))), kit['sink'] * k)
    if t < fl - 4:                                       # the draw: thrown past the mark, springs back
        J = kit['draw'](over=max(0.0, 1 - t / 3))
        return shifted(J, (1.0 + spring(t, 5.0, 9, 4), -0.5 + spring(t, -1.5, 9, 4)))
    if t < fl:                                           # wind up for the flick
        k = ease(span(t, fl - 4, fl))
        return shifted(kit['draw'](over=1.0 + 0.8 * k), (1.0 - 1.5 * k, -0.5))
    if t < nt:                                           # the flick snaps and settles
        J = kit['flick']()
        J['sword'] = dict(J['sword'], ang=0.75 + spring(t - fl, 0.35, 8, 3))
        return shifted(J, (-0.5 + spring(t - fl, 2.0, 8, 3), 0.5))
    u = span(t, nt, hm)
    return shifted(noto(kit, u), A([-0.5, 0.5]) * (1 - ease(u)))


def step(Ja, Jb, t):
    """from one footing to another one foot at a time, each foot lifted and set down, never slid"""
    J = dict(blend(Ja, Jb, ease(t)))
    for leg, (a0, a1) in (('far_leg', (0.0, 0.55)), ('near_leg', (0.45, 1.0))):
        u = span(t, a0, a1)
        pa, pb = np.asarray(Ja[leg], float), np.asarray(Jb[leg], float)
        p = pa + (pb - pa) * ease(u)
        p[1:] += np.outer([0.5, 1.0, 1.0], [0.0, -5.0 * np.sin(np.pi * u)])
        p[0] = J[leg][0]
        J[leg] = [tuple(q) for q in p]
    return J


def bow(J, k):
    if k <= 0:
        return J
    J = dict(J)
    for key, d in (('head', (11, 12)), ('neck', (8, 8.5)), ('chest', (4.5, 4)), ('waist', (1, 1))):
        if key in J:
            J[key] = tuple(A(J[key], float) + A(d, float) * k)
    for arm in ('near_arm', 'far_arm'):
        J[arm] = [tuple(A(p, float) + A([4.0, 4.5]) * k * (1 - 0.25 * i)) for i, p in enumerate(J[arm])]
    for key in ('hair',):
        if key in J:
            J[key] = [tuple(A(p, float) + A([11, 12]) * k) for p in J[key]]
    if 'ribbons' in J:
        J['ribbons'] = [[tuple(A(p, float) + A([11, 12]) * k) for p in r] for r in J['ribbons']]
    return J


# ------------------------------------------------------------------ the students' timetable
STUDENT_T = (-12, 14, 20, 40)
PERIOD = 62


def schedule(i):
    x, s, ph = STUDENTS[i]
    first = 14 + 2 * int(ph * 7)                          # even, so their twos line up with their draws
    stop = 206 + 8 * i                                    # the wind is going; this is the last moment to begin
    draws = [first + k * PERIOD for k in range(8) if first + k * PERIOD + 12 <= stop]
    rise = max(draws[-1] + STUDENT_T[3], 216 + 6 * i)
    return draws, rise


SCHED = [schedule(i) for i in range(len(STUDENTS))]
BOW = HOME + 20


def student_body(i, g):
    draws, rise = SCHED[i]
    if g < rise:
        for d in draws:
            if d + STUDENT_T[0] <= g < d + STUDENT_T[3]:
                return iai(KIT['stance'], STUDENT_T, g - d)
        return F.pose_stance()
    J = step(F.pose_stance(), pose_up(), span(g, rise, rise + 16))
    b = BOW + 3 * i
    k = ease(span(g, b, b + 8)) * (1 - ease(span(g, b + 26, b + 36)))
    return bow(J, k)


def student_pose(i, f):
    draws, _ = SCHED[i]
    g = f - (f - draws[0]) % 2
    x = STUDENTS[i][0]
    J = with_lag(lambda q: student_body(i, q), g)
    return anim.alive_pose(J, g / 3.0 + STUDENTS[i][2], 1.0 + 2.6 * wind_level(g) + gust(g, x)), g


# ------------------------------------------------------------------ the master
MASTER_T = (-34, FLICK - CUT, NOTO - CUT, HOME - CUT)


def master_body(f):
    J = iai(KIT['up'], MASTER_T, f - CUT)
    if f >= HOME:                                        # home: one small exhale
        k = ease(span(f, HOME + 2, HOME + 16))
        J = shifted(J, (0, 1.0 * k))
        J['head'] = tuple(A(J['head'], float) + A([0.6, 0.8]) * k)
    return J


def master_pose(f):
    near_cut = CUT - 2 <= f <= CUT + 8 or FLICK - 1 <= f <= FLICK + 4
    g = f if near_cut else f - f % 2
    J = dict(with_lag(master_body, g), use_ribbons=True)
    still = 1 - 0.85 * ease(span(g, CUT - 16, CUT - 8)) * (1 - ease(span(g, CUT + 2, CUT + 20)))
    return anim.alive_pose(J, g / 3.0 * still + 40, (1.0 + 2.6 * wind_level(g)) * still + gust(g, MASTER[0]) * 0.4)


# ------------------------------------------------------------------ the master in colour: a vermilion haori, gold, red ties
from lib import Canvas  # noqa: E402

RED = [(46, 12, 22), (98, 24, 34), (160, 42, 42), (222, 92, 58), (255, 168, 104)]
GOLD = (240, 192, 96)


def master_colour(img, J, X):
    """the students stay black against the sun; the master's haori and ties take the light"""
    parts = F.warrior(J, X)
    cv = Canvas(W, H, (255, 0, 255))
    owner = np.zeros((H, W), np.int8)
    folds = np.zeros((H, W), bool)
    first = len(J.get('cloak_s', [])) + (len(J.get('ribbons', [])) if J.get('use_ribbons') else 0)
    m = np.zeros((H, W), bool)
    cx, cy = (int(v) for v in X.pt(A(J['chest'], float) * 0.6 + A(J['waist'], float) * 0.4))
    torso_done = False
    for i, p in enumerate(parts):
        mk = cv.mask(p.polys)
        if not torso_done and p.role == 'body' and not p.sep and 0 <= cy < H and 0 <= cx < W and mk[cy, cx] and mk.sum() > 30:
            owner[mk] = 2                                # the haori's body
            torso_done = True
            m |= mk
            continue
        if p.role == 'line_gold':
            owner[mk] = 3
        elif p.role.startswith('line'):
            folds |= mk & (owner == 2)
        elif i < first or p.role == 'sleeve':
            owner[mk] = 2
        elif p.role == 'gold':
            owner[mk] = 3
        else:
            owner[mk] = 1
            folds &= ~mk
        m |= mk
    inside = m & V.right(m) & V.up(m)                  # keep the gold rim on the figure's outer edge
    R = (owner == 2) & inside
    r = V.right
    img[R] = RED[1]
    img[R & ~r(r(r(r(R)))) & (G.BS < 0.6)] = RED[2]
    img[R & ~r(r(r(R)))] = RED[2]
    img[R & ~r(r(R))] = RED[3]
    img[R & (~r(R) | ~V.up(R))] = RED[4]
    img[R & ~V.left(R)] = RED[0]
    img[folds & R] = RED[0]
    img[(owner == 3) & m] = GOLD


# ------------------------------------------------------------------ smears
def smear(img, X, arc, age, flick=False):
    if flick:
        K0, K1, a0, a1 = arc[1], arc[1] + A([-3.0, 12.0]), -0.6, 0.95
    else:
        K0, K1, a0, a1 = arc[0], arc[1], 0.55, -0.34
    pts_in, pts_out = [], []
    for i in range(13):
        t = i / 12
        K = K0 + (K1 - K0) * t + A([1.0, -0.5])
        u = A([np.cos(a0 + (a1 - a0) * t), np.sin(a0 + (a1 - a0) * t)])
        pts_in.append(X.pt(K + u * (14 + 20 * t)))
        pts_out.append(X.pt(K + u * 52))
    if flick:
        if age == 0:
            for p, q in zip(pts_out[:-1], pts_out[1:]):
                for t in np.linspace(0, 1, 12):
                    x_, y_ = (p + (q - p) * t).astype(int)
                    if 0 <= x_ < W and 0 <= y_ < H:
                        img[y_, x_] = LIGHT
        return
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon([tuple(p) for p in pts_out] + [tuple(p) for p in pts_in[::-1]], fill=255)
    m = np.asarray(m) > 0
    lead = pts_out[-1]
    dist = np.hypot(G.XX - lead[0], G.YY - lead[1])
    reach = np.hypot(*(pts_out[0] - lead)) + 1
    img[m & ((1 - dist / reach) * (1.9 - 0.9 * age) > G.BS)] = LIGHT
    img[m & ~V.up(m) & (G.BS < 0.8 - 0.3 * age)] = (255, 255, 255)


def blade(img, X, sw):
    if sw.get('sheath') or sw.get('blade', 44) < 1:
        return
    u = A([np.cos(sw['ang']), np.sin(sw['ang'])])
    Kp = A(sw['K'], float)
    for i in range(int(sw['blade'])):
        q = X.pt(Kp + u * (6 + i))
        if 0 <= int(q[0]) < W and 0 <= int(q[1]) < H:
            img[int(q[1]), int(q[0])] = LIGHT


def people(img, layers, f):
    plat = layers['plateau']
    for i, (x, s, ph) in enumerate(STUDENTS):
        foot, k = to_screen(plat, f, (x, TOP_Y + 1))
        J, g = student_pose(i, f)
        X = stand(img, J, s, foot, k)
        for d in SCHED[i][0]:
            if g - d in (0, 1):
                smear(img, X, KIT['stance']['arc'], 0)
            if g - d - STUDENT_T[1] in (0, 1):
                smear(img, X, KIT['stance']['arc'], 0, flick=True)
        blade(img, X, J['sword'])
    foot, k = to_screen(plat, f, (MASTER[0], TOP_Y + 1))
    J = master_pose(f)
    X = stand(img, J, MASTER[1], foot, k)
    master_colour(img, J, X)
    if CUT <= f < CUT + 2:
        smear(img, X, KIT['up']['arc'], f - CUT)
    if FLICK <= f < FLICK + 2:
        smear(img, X, KIT['up']['arc'], f - FLICK, flick=True)
    blade(img, X, J['sword'])
    if HOME <= f < HOME + 5:
        q = X.pt(KIT['up']['mouth'])
        for d in range(1, 2 + (f - HOME)):
            for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d)):
                x_, y_ = int(q[0] + dx), int(q[1] + dy)
                if 0 <= x_ < W and 0 <= y_ < H:
                    img[y_, x_] = LIGHT
    return X


_C = {}


def cut_line(layers):
    if 'c' not in _C:
        sw = pose_draw_up()['sword']
        foot, k = to_screen(layers['plateau'], CUT, (MASTER[0], TOP_Y + 1))
        X = Xf(MASTER[1] * k, foot[0], foot[1] - 100 * MASTER[1] * k)
        u = A([np.cos(sw['ang']), np.sin(sw['ang'])])
        a = X.pt(A(sw['K'], float) + u * 6)
        b = X.pt(A(sw['K'], float) + u * (6 + sw['blade']))
        _C['c'] = (a + (b - a) * 0.6, (b - a) / np.linalg.norm(b - a))
    return _C['c']


V.people = people
V.cut_line = cut_line


# ------------------------------------------------------------------ the sound: the drill under the wind
def track(seconds):
    out = V.track(seconds)
    rng = np.random.default_rng(12)
    SR = V.SR
    n = len(out)
    for i in range(len(STUDENTS)):
        for d in SCHED[i][0]:
            for at, lo, hi, amp, dur in ((d, 2500, 9000, 0.10, 0.12), (d + STUDENT_T[1], 1500, 6000, 0.06, 0.1)):
                j = int(SR * at / FPS)
                k = np.arange(int(SR * dur))
                if j + len(k) < n:
                    out[j:j + len(k)] += V.band(rng, len(k), lo, hi) * np.sin(np.pi * k / len(k)) ** 2 * amp
            j = int(SR * (d + STUDENT_T[3]) / FPS)       # each sheathing a small click
            k = np.arange(int(SR * 0.12))
            if j + len(k) < n:
                out[j:j + len(k)] += V.band(rng, len(k), 1800, 7000) * np.exp(-k / SR / 0.005) * 0.12
    return out


def main():
    L = V.build()
    if len(sys.argv) > 1:
        picks = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [40, 150, 230, 280, 290, 300, 400, 420]
        sheet = Image.new('RGB', (W * 2 * 2 + 6, H * 2 * ((len(picks) + 1) // 2) + 6 * len(picks)), (255, 0, 255))
        for i, f in enumerate(picks):
            sheet.paste(Image.fromarray(V.frame(L, f)).resize((W * 2, H * 2), Image.NEAREST), (i % 2 * (W * 2 + 6), i // 2 * (H * 2 + 6)))
        sheet.save(sys.argv[1])
        return
    os.makedirs(V.OUT, exist_ok=True)
    wav, mp4, gif = (os.path.join(V.OUT, 'sword_v4' + e) for e in ('.wav', '.mp4', '.gif'))
    x = track(N / FPS)
    x = np.int16(x / np.abs(x).max() * 0.88 * 32767)
    with wave.open(wav, 'wb') as fh:
        fh.setnchannels(1)
        fh.setsampwidth(2)
        fh.setframerate(V.SR)
        fh.writeframes(x.tobytes())
    raw = b''.join(V.frame(L, f).tobytes() for f in range(N))
    base = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-']
    subprocess.run(base + ['-i', wav, '-vf', 'scale=1920:1080:flags=neighbor', '-c:v', 'libx264', '-preset', 'slow', '-crf', '14',
                           '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', mp4],
                   input=raw, check=True)
    subprocess.run(base + ['-filter_complex', 'fps=24,scale=960:540:flags=neighbor,split[a][b];[a]palettegen=max_colors=96:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle',
                           '-loop', '0', gif], input=raw, check=True)
    os.remove(wav)
    print(N, 'frames', 'mp4 %.1f MB' % (os.path.getsize(mp4) / 1e6), 'gif %.1f MB' % (os.path.getsize(gif) / 1e6))


if __name__ == '__main__':
    main()
