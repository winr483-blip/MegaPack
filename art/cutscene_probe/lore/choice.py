"""Shot 10: the choice. Through his eyes again, before the gates: the half sword held up, and in its clean steel the four ways
come one after another - the dawn over the clouds, the rain on the bridge, the snow on the road, the fire behind the door.
Then dark: the game's own choice screen takes over.
    python choice.py look.png [frames]      python choice.py -> out/warrior_lore_choice
"""
import sys
import numpy as np
import kit
from kit import A, W, H, BS, ease, span, clamp, lerp
import fx
import prologue as P
import touch as T

N = 84
WAYS = [(6, 'dawn'), (24, 'rain'), (42, 'snow'), (60, 'fire')]
OUT0 = 76


def background(f):
    yy = fx.YY
    v = np.clip((yy - 60) / 200, 0, 1) ** 1.5 * 0.7 + (T.N1 - 0.5) * 0.08
    return fx.ramp_at([(6, 4, 6), (14, 8, 10), (30, 12, 12), (60, 20, 16), (100, 34, 20)], np.clip(v, 0, 1))


def reflection(img, clean, along, across, way, k):
    v = np.clip((across + 9) / 16, 0, 1)
    band = clean & (np.abs(along - 0.5) < 0.46) & (BS < k * 1.3)
    if way == 'dawn':
        c = fx.ramp_at([(120, 70, 110), (200, 110, 110), (240, 160, 110), (255, 214, 150)], v)
        img[band] = c[band]
        peaks = 0.32 + 0.12 * np.abs(np.sin(along * 38))
        img[band & (v < peaks)] = (70, 52, 92)
    elif way == 'rain':
        c = fx.ramp_at([(8, 22, 26), (14, 40, 44), (30, 70, 72)], v)
        img[band] = c[band]
        streak = band & (np.abs(np.sin(along * 70 + across * 0.9 + fx.N2 * 6)) < 0.08)
        img[streak] = (120, 160, 160)
        lamp = band & (np.hypot((along - 0.3) * P.BLEN, across - 1) < 3)
        img[lamp] = (240, 176, 84)
    elif way == 'snow':
        c = fx.ramp_at([(14, 18, 30), (28, 36, 56), (60, 72, 100)], v)
        img[band] = c[band]
        pines = band & (v < 0.3 + 0.2 * np.abs(np.sin(along * 60)))
        img[pines] = (10, 14, 22)
        flakes = band & (fx.N1 > 0.66) & (np.roll(fx.N2, 3, 1) > 0.55)
        img[flakes] = (230, 236, 246)
    else:
        heat = np.clip(v * 1.2 + (fx.N1 - 0.5) * 0.8, 0, 1)
        c = fx.ramp_at(fx.FIRE[1:], heat)
        img[band] = c[band]


def frame(f):
    img = background(f)
    P.knees(img, 0.0)
    clean = T.blade(img, f, 1.0, 0.0)
    xx, yy = fx.XX, fx.YY
    q0 = P.BL0
    across = (xx - q0[0]) * P.BN[0] + (yy - q0[1]) * P.BN[1]
    along = ((xx - q0[0]) * P.BU[0] + (yy - q0[1]) * P.BU[1]) / P.BLEN
    for i, (t0, way) in enumerate(WAYS):
        t1 = WAYS[i + 1][0] if i + 1 < len(WAYS) else N
        if t0 <= f < t1:
            k = min(span(f, t0, t0 + 5), 1 - span(f, t1 - 4, t1)) if way != 'fire' else span(f, t0, t0 + 5)
            reflection(img, clean, along, across, way, k)
    P.draw_left(img, 0.0)
    T.cord(img, f, 0.0)
    kit.fade(img, span(f, OUT0, N))
    kit.bars(img)
    kit.subtitles(img, f, [(4, 80, ['Их путь теперь мой.', 'Осталось решить, каким из четырёх я пойду.'])])
    return img


def main():
    if len(sys.argv) > 1:
        picks = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [14, 32, 50, 70]
        kit.sheet(frame, picks, sys.argv[1])
        return
    print(kit.write('warrior_lore_choice', [frame(f) for f in range(N)]))


if __name__ == '__main__':
    main()
