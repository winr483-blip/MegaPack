"""Shot 4, the first memory: the Sword master on the cliff above the clouds, on the day of the battle.
The accepted scene (sword3.py / sword_v4) with: students and master in shaded costume instead of black cut-outs (the master's
hilt carries the red cord the pilgrim found), a tighter cut, and a new ending - fire crosses the sky from the south, the master
raises his hand to keep the students where they are and goes down alone.
    python sword_lore.py look.png [out frames]      python sword_lore.py -> out/warrior_lore_sword
"""
import sys
import numpy as np
import kit
from kit import A, W, H, BS, ease, span, clamp, lerp, Xf
import fx
import body as B
import sword3 as S3
import sword2 as V
import figures as F
import present as PR

END0 = 432                          # the source scene ends here; the new ending runs on past it
END_N = 104
V.N = END0 + END_N + 20             # keep the source from fading out at its old end
SRC = list(range(140, 196)) + list(range(230, 314)) + list(range(314, 400)) + list(range(END0, END0 + END_N))
N = len(SRC)
STREAK = (END0 + 4, END0 + 40)
TURN = END0 + 30
HAND = (END0 + 36, END0 + 50)
LEAVE = END0 + 54

V.S0.LINES = [(146, 300, ['Первый из них учил мечу на скале над облаками.', 'Его ученики годами повторяли одно и то же движение.']),
              (322, 398, ['Сам он показывал удар один раз, и этого хватало.']),
              (END0 + 8, END0 + END_N, ['В то утро по небу с юга прошёл огонь.', 'Он велел ученикам остаться и спустился один.'])]

LIGHT = (0.85, -0.25)               # the sun is low on the right, behind them
RIM = (255, 214, 150)


def stand_c(img, J, s, foot, k, who, flip=False):
    fx_, fy = foot
    X = Xf(s * k, fx_, fy - 100 * s * k, flip=flip)
    C = B.costume(who)
    m, tip = B.draw(img, J, X, C, light=LIGHT if not flip else (-LIGHT[0], LIGHT[1]), rim_col=RIM, rim_side=(1, 0), dim=0.8)
    length = int(60 * s * k)                                   # the shadow lies back toward us, along the rock
    cols = np.nonzero(m[int(fy) - 1])[0] if 0 < fy < H else []
    x1 = int(cols.max()) if len(cols) else int(fx_)
    for i in range(length):
        x, y = x1 - i, int(round(fy)) + 1
        if 0 <= x < W and 0 <= y < H and BS[y, x] < 1 - i / length:
            img[y, x] = (14, 10, 20)
    return X


def look_up(J, k):
    J = dict(J)
    J['head'] = tuple(A(J['head'], float) + A([0.5, -2.0]) * k)
    J['head_rot'] = J.get('head_rot', 0.0) - 0.35 * k
    return J


def master_end(f):
    """after the bow: he looks up at the fire, turns, puts up a hand - stay - and walks off the cliff path, away"""
    J = S3.master_body(min(f, END0 - 1))
    J = dict(J)
    if f >= STREAK[0]:
        J = look_up(J, ease(span(f, STREAK[0] + 4, STREAK[0] + 12)))
    if f >= HAND[0]:                                             # the near hand comes up, palm to the students
        k = ease(span(f, *HAND)) * (1 - ease(span(f, HAND[1] + 6, LEAVE)))
        sh = A(J['chest'], float) + A([1.0, -6.0])
        J['near_arm'] = PR.ik(sh, sh + A([-6.0 - 10 * k, 12.0 - 14 * k]), bend=1)
        J['near_arm_kw'] = dict(hand_dir=(-1, -0.4), drop=(-2, 6), fist=False)
    return J


def people(img, layers, f):
    plat = layers['plateau']
    for i, (x, s, ph) in enumerate(S3.STUDENTS):
        foot, k = V.to_screen(plat, f, (x, V.TOP_Y + 1))
        J, g = S3.student_pose(i, min(f, END0 - 1))
        if f >= STREAK[0]:
            J = look_up(J, ease(span(f, STREAK[0] + 6 + i * 2, STREAK[0] + 14 + i * 2)))
        X = stand_c(img, J, s, foot, k, 'student')
        for d in S3.SCHED[i][0]:
            if g - d in (0, 1) and f < END0:
                S3.smear(img, X, S3.KIT['stance']['arc'], 0)
    mx = S3.MASTER[0]
    flip = False
    if f >= LEAVE:                                              # he turns and walks off to the left, down the path
        t = f - LEAVE
        mx = S3.MASTER[0] - t * 2.4
        flip = True
        mb = S3.master_body(END0 - 1)
        J = PR.walk(t * 0.32)
        J = {**J, 'cloak_s': mb.get('cloak_s', []), 'saya': mb.get('saya'), 'sword': mb.get('sword')}
        J = {k_: v_ for k_, v_ in J.items() if v_ is not None}
        J.pop('staff', None)
    elif f >= END0:
        J = master_end(f)
    else:
        J = S3.master_pose(f)
    foot, k = V.to_screen(plat, f, (mx, V.TOP_Y + 1))
    X = stand_c(img, J, S3.MASTER[1], foot, k, 'sword', flip=flip)
    if f < END0:
        if S3.CUT <= f < S3.CUT + 2:
            S3.smear(img, X, S3.KIT['up']['arc'], f - S3.CUT)
        if S3.FLICK <= f < S3.FLICK + 2:
            S3.smear(img, X, S3.KIT['up']['arc'], f - S3.FLICK, flick=True)
    return X


V.people = people


def streak(img, f):
    """far off over the clouds, something burning goes across the sky: the dragon, already wounded, going north"""
    if not (STREAK[0] <= f < STREAK[1] + 30):
        return
    t = span(f, *STREAK)
    head = A([W + 30.0, 48.0]) + A([-W - 80.0, 30.0]) * t
    fade = 1 - span(f, STREAK[1], STREAK[1] + 30) if f >= STREAK[1] else 1.0
    heat = np.zeros((H, W), np.float32)
    d = A([1.0, -0.37]) / np.hypot(1.0, 0.37)
    for j in range(90):                                  # a burning plume behind it, widening and cooling
        q = head + d * 2.2 * j + A([0, np.sin(j * 0.31 + f * 0.2) * j * 0.05])
        r = 2.0 + j * 0.06
        x0, x1, y0, y1 = int(q[0] - r - 1), int(q[0] + r + 2), int(q[1] - r - 1), int(q[1] + r + 2)
        if x1 < 0 or x0 >= W or y1 < 0 or y0 >= H:
            continue
        x0, y0 = max(x0, 0), max(y0, 0)
        dd = np.hypot(fx.XX[y0:y1, x0:x1] - q[0], fx.YY[y0:y1, x0:x1] - q[1]) / r
        v = np.clip(1 - dd, 0, 1) * (1.2 - j / 75) * fade
        heat[y0:y1, x0:x1] = np.maximum(heat[y0:y1, x0:x1], v)
    smoke = (heat > 0.02) & (heat <= 0.15) & (BS < 0.6)
    img[smoke] = fx.SMOKE[2]
    on = heat > 0.15
    img[on] = fx.ramp_at(fx.FIRE, np.clip(heat * 0.9, 0, 1))[on]
    if f < STREAK[1]:                                     # the shape at its head: spread wings, dark against its own fire
        wing = kit.raster([np.asarray([head + A([-6, 1]), head + A([0, -7]), head + A([3, -1]), head + A([6, -8]), head + A([9, 1]),
                                       head + A([2, 3])])])
        img[wing] = (36, 16, 22)


def frame(i):
    f = SRC[i]
    img = V.frame(LAYERS, f)
    streak(img, f)
    kit.fade(img, 1 - span(i, 0, 10), (255, 246, 226))       # it comes out of the white of the blade
    kit.fade(img, span(i, N - 10, N))
    return img


LAYERS = None


def main():
    global LAYERS
    LAYERS = V.build()
    if len(sys.argv) > 1:
        picks = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [10, 70, 130, 150, 200, 240, 262, 290]
        kit.sheet(frame, picks, sys.argv[1])
        return
    print(kit.write('warrior_lore_sword', [frame(i) for i in range(N)]))


if __name__ == '__main__':
    main()
