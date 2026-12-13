"""Shot 9: the sealed school. The accepted Gates (gates.py), turned around: the camera comes DOWN the gates from the dragon's
seal - now held shut by three stone seals of the schools that closed it, the blade, the wave and the snowflake, chained across
the burning crack - to the pilgrim at their foot. The broken blade in his hand starts to glow like the fire behind the door.
He looks at it, and steps back.
    python gates_lore.py look.png [frames]      python gates_lore.py -> out/warrior_lore_gates
"""
import sys
import numpy as np
import kit
from kit import A, W, H, BAR, BS, ease, span, clamp, lerp, Xf
import fx
import gates as G
import present as PR

N = 9 * kit.FPS
G.N = N + 200
DOWN = (8, 120)
GLOW = (130, 160)
BACK = (168, 190)
G.LINES = [(14, 110, ['Была и четвёртая школа. Она училась огню того дракона.']),
           (118, 210, ['Три школы сами закрыли её здесь. Они боялись', 'повторить то, что боги сделали с драконами.'])]
G.camera = lambda f: 1 - ease(span(f, *DOWN))

STONE = [(20, 18, 22), (38, 34, 40), (58, 52, 58), (84, 76, 80), (116, 104, 104)]
IRON = [(10, 8, 10), (24, 20, 22), (42, 36, 36), (66, 56, 52)]
SEALS = [(-np.pi / 2, 'blade'), (np.pi / 6, 'snow'), (5 * np.pi / 6, 'wave')]
STATE = None


def seals(img, f):
    """three stone discs bolted over the dragon's seal, chained to each other across the crack"""
    cam = G.camera(f)
    top = STATE['gate'].window(cam).start
    cx, cy, r = G.SEAL
    c = A([float(cx), float(cy - top)])
    pts = [c + A([np.cos(a), np.sin(a)]) * (r + 2) for a, _ in SEALS]
    for i in range(3):                                   # the chains first, under the discs
        a, b = pts[i], pts[(i + 1) % 3]
        for t in np.linspace(0, 1, 18):
            q = lerp(a, b, t) + A([0, np.sin(np.pi * t) * 6])
            m = kit.raster(kit.ellipse(q, 2.4, 1.6, np.arctan2(*(b - a)[::-1])))
            kit.paint(img, m, IRON, light=(0.3, 0.9), R=1.2)
    for p, (_, sign) in zip(pts, SEALS):
        m = kit.raster(kit.ellipse(p, 19, 19))
        if not m.any():
            continue
        kit.paint(img, m, STONE, light=(0.2, 0.95), R=6, rough=fx.N1 * 0.5)
        ring = m & ~kit.raster(kit.ellipse(p, 15, 15))
        img[ring & (BS < 0.5)] = STONE[1]
        for ang in np.linspace(0, 2 * np.pi, 6, endpoint=False):    # iron bolts round the rim
            kit.dot(img, p + A([np.cos(ang), np.sin(ang)]) * 16.5, 2, IRON[2])
        cut, hi = (14, 10, 14), (96, 86, 88)

        def carve(a, b):
            PR.kit_line(img, a, b, cut)
            PR.kit_line(img, a + A([1, 0]), b + A([1, 0]), cut)
            PR.kit_line(img, a + A([0, 1]), b + A([0, 1]), hi)
        if sign == 'blade':
            carve(p + A([0, -10]), p + A([0, 9]))
            carve(p + A([-5, 4]), p + A([5, 4]))
        elif sign == 'wave':
            wv = [p + A([-9 + i * 1.8, np.sin(i * 0.8) * 3.5]) for i in range(11)]
            for a, b in zip(wv[:-1], wv[1:]):
                carve(a, b)
        else:
            for ang in (0, np.pi / 3, 2 * np.pi / 3):
                d = A([np.cos(ang), np.sin(ang)]) * 9
                carve(p - d, p + d)


_particles = G.particles


def particles(img, f, cam, front):
    if not front:
        seals(img, f)
    return _particles(img, f, cam, front)


G.particles = particles
G.put_blade = lambda img, y, f: None


def put_pilgrim(img, f, y_screen):
    """him at the foot of the gates, looking up; the half sword in his hand starts to glow; he steps back"""
    x = 132.0 - 12 * ease(span(f, *BACK))
    s = 0.62
    g = f - f % 2
    J = PR.stand() if not (BACK[0] <= g < BACK[1]) else PR.walk(-(g - BACK[0]) * 0.35)
    J.pop('staff', None)
    J['head'] = tuple(A(J['head'], float) + A([1.0, -2.5]) * (1 - ease(span(g, GLOW[0], GLOW[0] + 10))) +
                      A([2.0, 3.0]) * ease(span(g, GLOW[0], GLOW[0] + 10)))
    sh = A(J['chest'], float) + A([1.0, -6.0])
    grip = sh + A([14.0, 16.0]) + A([4.0, -8.0]) * ease(span(g, GLOW[0], GLOW[0] + 12))
    J['near_arm'] = PR.ik(sh + A([2, 0]), grip, bend=-1)
    J['near_arm_kw'] = dict(hand_dir=(1, 0), drop=(-2, 5))
    J = PR.gear(J, g)
    X = Xf(s, x, y_screen - 100 * s)
    PR.draw_pilgrim(img, J, X, f, rim_col=(240, 120, 60), light=(0.9, -0.4), dim=0.75)
    tip = PR.broken_blade(img, X, ('out', grip, 0.6), f)
    hot = ease(span(f, *GLOW))
    if hot > 0:                                          # the broken edge answers the fire behind the door
        kit.glow(img, tip[0], tip[1], 14 + 8 * hot, (255, 150, 70), 1.4 * hot)
        kit.dot(img, tip, 2, (255, 220, 150))


G.put_swordsman = put_pilgrim


def frame(f):
    img = G.frame(STATE, f)
    kit.fade(img, 1 - span(f, 0, 14))
    return img


def main():
    global STATE
    STATE = G.build()
    if len(sys.argv) > 1:
        picks = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [10, 60, 110, 140, 170, 200]
        kit.sheet(frame, picks, sys.argv[1])
        return
    print(kit.write('warrior_lore_gates', [frame(f) for f in range(N)]))


if __name__ == '__main__':
    main()
