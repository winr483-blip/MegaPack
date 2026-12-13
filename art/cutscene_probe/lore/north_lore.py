"""Shot 6, the third memory: the North master on the snowed-in road, the night of the battle.
The accepted scene (north.py / north_v3) with: the master in his own costume (grey wolf fur, hood, white scarf) lit by the fire
instead of a black cut-out, brought in closer to the frame so his strike reads; the beast is running from the fire in the south;
a shorter wait by the fire; a new ending - hot ash falls with the snow, the sky over the forest glows, and he goes toward it.
    python north_lore.py look.png [out frames]      python north_lore.py -> out/warrior_lore_north
"""
import sys
import numpy as np
import kit
from kit import A, W, H, BAR, BS, ease, span, clamp, lerp, Xf
import fx
import body as B
import present as PR
import north as NO

END0 = 336
END_N = 66
NO.N = END0 + END_N + 30
SRC = list(range(124, END0)) + list(range(END0, END0 + END_N))
N = len(SRC)
WALK0 = END0 + 14

NO.LINES = [(126, 250, ['Третий был следопытом на северных трактах.', 'В ту ночь звери бежали с юга, не разбирая дороги.']),
            (262, 334, ['Его никогда не находили там, где он сидел.']),
            (END0 + 4, END0 + END_N, ['Следом за зверями с неба посыпался горячий пепел.', 'Он пошёл на юг, на зарево.'])]

_sw = NO.swordsman_at


def swordsman_at(f, road):
    if f < WALK0:
        J, X = _sw(f, road)
        if f < NO.DASH:                                  # closer and smaller than before: the whole man is in the frame
            X = Xf(X.s * 0.72, X.ox + 20, X.oy + 100 * X.s * 0.28 - 12)
        return J, X
    J0, X0 = _sw(WALK0 - 1, road)
    t = f - WALK0
    J = PR.walk(t * 0.34)
    J.pop('staff', None)
    J['sword'] = dict(J0.get('sword', {}), sheath=True) if J0.get('sword') else None
    if J['sword'] is None:
        J.pop('sword')
    return J, Xf(X0.s, X0.ox + t * 1.7, X0.oy)


NO.swordsman_at = swordsman_at


def road_of(S, f):
    return S['road'].window(NO.camera(f)).start


FUR = [(8, 8, 12), (18, 16, 22), (32, 28, 34), (52, 44, 48), (84, 68, 64)]


def beast(img, f):
    """the beast: shaggy dark fur lit by the fire on one side, singed - it has run through burning country - and one eye"""
    if not (NO.LUNGE <= f < NO.ASH_AT):
        return
    road = road_of(STATE, f)
    J, X = NO.beast_at(f, road)
    m = NO.rig_mask(NO.F.beast(X, 'grab', J=J))
    m[:BAR] = False
    m[H - BAR:] = False
    kit.paint(img, m, FUR, light=(-0.8, -0.3), R=4, rough=fx.N1 * 0.9)
    singe = m & (fx.N2 > 0.6) & (BS < 0.5)
    img[singe] = (110, 50, 30)
    kit.rim(img, m, (230, 150, 90), (-1, 0))
    hd = X.pt(A(J['head'], float))
    kit.dot(img, hd + A([-3.0, -1.0]), 2, (255, 120, 60))


def recolour(img, f):
    """paint the master over his silhouette: his own clothes, lit from the fire"""
    beast(img, f)
    if f < NO.STEP:
        return
    road = road_of(STATE, f)
    J, X = swordsman_at(f, road)
    fxp = A([NO.FX - road, NO.FY], float)
    me = X.pt(A(J['chest'], float))
    d = fxp - me
    d = d / (np.linalg.norm(d) + 1e-9)
    lvl = NO.fire_level(f)
    tmp = img.copy()
    J = dict(J)
    J.pop('ribbons', None)
    B.draw(tmp, J, X, B.costume('north'), light=(d[0], min(d[1], -0.2)), rim_col=(255, 190, 120),
           rim_side=(int(np.sign(d[0])) or 1, 0), dim=0.55 + 0.35 * lvl)
    clip = np.zeros((H, W), bool)
    clip[BAR:H - BAR] = True
    img[clip] = tmp[clip]


def ending(img, f):
    if f < END0:
        return
    g = ease(span(f, END0, END0 + 30))
    top = (fx.YY < 110) & (fx.YY >= BAR)
    prof = np.clip((110 - fx.YY) / 80, 0, 1) * np.clip((fx.XX - 120) / 300, 0, 1)
    bluish = img[..., 2].astype(int) >= img[..., 0].astype(int)
    warm = top & bluish & (BS < g * prof * 0.8)
    img[warm] = np.clip(img[warm].astype(np.float32) * 0.6 + A([170, 70, 40]) * 0.4, 0, 255).astype(np.uint8)
    r = np.random.default_rng(3)
    for i in range(50):                                  # hot ash among the snow, sinking and glowing
        x0, v = r.uniform(0, W + 80), r.uniform(0.5, 1.1)
        t = f - END0 - r.uniform(0, 30)
        if t < 0:
            continue
        p = A([x0 - t * 0.8, BAR + (t * v * 1.6) % (H - 2 * BAR)])
        if 0 <= p[0] < W:
            kit.dot(img, p, 1, fx.FIRE[4] if (i + f // 4) % 3 else fx.FIRE[5])


def frame(i):
    f = SRC[i]
    img = NO.frame(STATE, f)
    recolour(img, f)
    ending(img, f)
    kit.bars(img)
    NO.subtitles(img, f)
    kit.fade(img, 1 - span(i, 0, 10))
    kit.fade(img, span(i, N - 12, N))
    return img


STATE = None


def main():
    global STATE
    STATE = NO.build()
    if len(sys.argv) > 1:
        picks = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [20, 80, 110, 106, 130, 140, 200, 250]
        kit.sheet(frame, picks, sys.argv[1])
        return
    print(kit.write('warrior_lore_north', [frame(i) for i in range(N)]))


if __name__ == '__main__':
    main()
