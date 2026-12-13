"""Shot 5, the second memory: the Water master at the river crossing, the night of the battle.
The accepted scene (water.py / water_v7) with: people running from the valley huddled at the parapet - the killers on the
bridge were waiting for them, and he stands between; a tighter cut; and a new ending in the puddle - the sky over the valley
goes red and a wing's shadow passes over it.
    python water_lore.py look.png [out frames]      python water_lore.py -> out/warrior_lore_water
"""
import sys
import numpy as np
import kit
from kit import A, W, H, BS, ease, span, clamp, lerp, Xf
import body as B
import present as PR
import water as WA

SRC = list(range(72, 120)) + list(range(138, WA.SHOT_D)) + list(range(WA.SHOT_D, WA.N))
N = len(SRC)
GLOW = (WA.SHOT_D + 30, WA.SHOT_D + 60)
WING = (WA.SHOT_D + 54, WA.SHOT_D + 74)

WA.LINES = [(74, 136, ['Второй мастер жил внизу, у переправы.', 'В ту ночь через мост бежали люди из долины, и их уже ждали.']),
            (150, 330, ['Он никогда не бил первым.', 'Но и ударить того, кто стоит за его спиной, не давал.']),
            (WA.SHOT_D + 30, WA.N, ['В луже отразилось зарево над долиной.', 'Он пошёл туда, откуда бежали все.'])]

DRAB = dict(coat=[(16, 18, 24), (30, 34, 42), (48, 54, 64), (70, 78, 88), (96, 104, 112)],
            cloak=[(22, 18, 16), (40, 32, 28), (62, 50, 42), (86, 70, 58), (112, 94, 78)],
            legs=[(12, 12, 16), (22, 22, 28), (36, 36, 44), (52, 52, 60), (72, 72, 80)])
REFUGEES = [(286, 'old', 2.1), (300, 'mother', 0.0), (311, 'child', 1.3)]


def refugee_pose(kind, f, ph):
    J = PR.kneel()
    J['face'] = 1
    J.pop('staff', None)
    shiver = np.sin(f * 0.9 + ph) * 0.4
    J['head'] = tuple(A(J['head'], float) + A([shiver, 2.0]))
    sh = A(J['chest'], float) + A([1.0, -6.0])
    if kind == 'mother':                             # arms round the child
        J['near_arm'] = PR.ik(sh, sh + A([14.0, 14.0]), bend=-1)
        J['far_arm'] = PR.ik(sh, sh + A([12.0, 18.0]), bend=-1)
    else:
        J['near_arm'] = PR.ik(sh, sh + A([8.0, 20.0]), bend=-1)
        J['far_arm'] = PR.ik(sh, sh + A([4.0, 22.0]), bend=-1)
    J['near_arm_kw'] = dict(hand_dir=(0.3, 1), drop=(-2, 6))
    J['far_arm_kw'] = dict(hand_dir=(0.3, 1), drop=(-2, 6))
    return PR.gear(J, f)


_draw_hero = WA.draw_hero


def draw_hero(img, J, X, f, k, tilt, wind=0.5):
    if f < WA.SHOT_D:                                 # they crouch against the parapet, behind him, and watch
        for x, kind, ph in REFUGEES:
            p, kk = WA.to_screen((x, WA.DECK), f)
            s = WA.HERO[1] * kk * (0.55 if kind == 'child' else 0.95)
            Xr = Xf(s, p[0], p[1] - 100 * s)
            C = B.costume('pilgrim', **DRAB)
            if kind == 'old':
                C['extras'] = ()
            B.draw(img, refugee_pose(kind, f, ph), Xr, C, light=(0.6, -0.6), rim_col=(240, 176, 84), rim_side=(1, 0), dim=0.7)
    return _draw_hero(img, J, X, f, k, tilt, wind)


WA.draw_hero = draw_hero


def ending(img, f):
    """the puddle shot: the sky over the valley goes red, and a wing's shadow crosses it, there and in the water"""
    g = ease(span(f, *GLOW))
    if g <= 0:
        return
    import fx
    top = (fx.YY < 100) & (fx.YY >= kit.BAR)
    low = (fx.YY > 196) & (fx.YY < H - kit.BAR)
    for m, k, prof in ((top, 1.0, np.clip((fx.YY - 30) / 70, 0, 1)), (low, 0.7, np.clip((250 - fx.YY) / 50, 0, 1))):
        bluish = img[..., 2].astype(int) >= img[..., 0].astype(int)
        warm = m & bluish & (BS < g * k * prof * 0.9)
        img[warm] = np.clip(img[warm].astype(np.float32) * 0.62 + A([170, 70, 40]) * 0.38, 0, 255).astype(np.uint8)
    if WING[0] <= f < WING[1]:
        t = span(f, *WING)
        cx = W + 60 - (W + 160) * t
        for cy, flip in ((60, 1), (226, -1)):
            pts = [(cx - 50, cy), (cx - 10, cy - 16 * flip), (cx + 6, cy - 4 * flip), (cx + 30, cy - 20 * flip), (cx + 60, cy + 2 * flip),
                   (cx + 10, cy + 6 * flip)]
            wm = kit.raster([np.asarray(pts, float)]) & (top if flip > 0 else low)
            img[wm & (BS < 0.8)] = (20, 10, 14)


def frame(i):
    f = SRC[i]
    img = WA.frame(STATE, f)
    ending(img, f)
    kit.fade(img, 1 - span(i, 0, 10))
    return img


STATE = None


def main():
    global STATE
    STATE = WA.build()
    if len(sys.argv) > 1:
        picks = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [20, 70, 120, 200, 240, 300, 330, 336]
        kit.sheet(frame, picks, sys.argv[1])
        return
    print(kit.write('warrior_lore_water', [frame(i) for i in range(N)]))


if __name__ == '__main__':
    main()
