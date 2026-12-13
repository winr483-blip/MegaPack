"""N1 rendered from the 3D scene + painted 2D background. python north3d.py -> ../out/north3d.png"""
import sys
import numpy as np, cv2
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "paint"))
from raster import look_at, perspective, render, ortho_light
from scene_north import build, FIRE_POS
from mesh import rot_y
from shade import shade
from kit import AW, AH, layer, over, upscale, hexc, BAYER, noise
import north_plate as NP
from north_compose import FIRE_PAL, glow, snowfall

EYE, TARGET, FOV = (1.0, 5.0, -15.5), (-0.5, 1.3, 4.5), 36
MOON = (-0.55, 0.75, -0.4)                        # toward the moon: high, front-left
FIRE3 = np.array([-3.0, 0, 4.5]) + rot_y(0.6) @ (FIRE_POS - np.array([-3.0, 0, 4.5]))
PATH = [(-1.0, -9.5), (-0.6, -5.0), (-1.4, -1.0), (-2.0, 1.5), (FIRE3[0] + 0.6, FIRE3[2] - 0.6)]


def path_fn(pos):
    x, zz = pos[..., 0], pos[..., 2]
    d = np.full(x.shape, 1e9)
    for (ax, az), (bx, bz) in zip(PATH, PATH[1:]):
        vx, vz = bx - ax, bz - az
        t = np.clip(((x - ax) * vx + (zz - az) * vz) / (vx * vx + vz * vz), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - t * vx, zz - az - t * vz))
    nz = noise(512, 512, 18, 77, octaves=3)                     # ragged trodden edge in world space
    ix = ((x + 30) * 8).astype(int).clip(0, 511); iz = ((zz + 12) * 8).astype(int).clip(0, 511)
    wob = (nz[iz, ix] - 0.5) * 0.7
    return d < 0.5 + wob


def project(p, M):
    v = M @ np.append(p, 1)
    return (v[0] / v[3] * 0.5 + 0.5) * AW, (0.5 - v[1] / v[3] * 0.5) * AH


def fire_sprite(img, fx, fy, t=0.0):
    r = np.random.default_rng(int(t * 12) + 5)
    fx, fy = int(fx), int(fy)
    for k in range(5):
        hgt = int((20 - k * 4) * r.uniform(0.8, 1.15)); wid = 6 - k
        for y in range(hgt):
            f = y / max(1, hgt)
            half = wid * (1 - f) ** 0.7 * (0.8 + 0.3 * r.random())
            sway = int(round(np.sin(f * 3 + k + t * 9) * 1.5 * f))
            img[fy - y, int(fx - half) + sway:int(fx + half) + sway + 1, :3] = FIRE_PAL[min(4, k)]
            img[fy - y, int(fx - half) + sway:int(fx + half) + sway + 1, 3] = 1


def frame(t=0.0, cache={}):
    if "g" not in cache:
        S = build(); T, N, M, O = S.arrays()
        V = look_at(EYE, TARGET); P = perspective(FOV, AW / AH)
        cache["M"] = P @ V
        cache["g"] = render(T, N, M, O, cache["M"], AW, AH)
        SM = 2048
        Lm = ortho_light(MOON, np.array([0, 0, 6.0]), 24)
        sm = render(T, N, M, O, Lm, SM, SM, persp=False)
        cache["col"], cache["a"], _ = shade(cache["g"], EYE, MOON, sm["z"], Lm, SM, FIRE3, path_fn, AH, AW)
        # background: sky, mountains, painted forest standing on the far edge of the 3D ground
        bg = layer()
        NP.HY = 196
        for L in (NP.sky(), NP.mountains(),
                  NP.forest(110, 50, 110, 196, 6, NP.HAZE_PINE, 0.45, 70),
                  NP.forest(70, 110, 200, 206, 10, NP.PINE, 0.06, 71)):
            over(bg, L)
        cache["bg"] = bg
        cache["near"] = NP.forest(2, 500, 560, AH + 40, 0, NP.PINE, 0.0, 72, xs=[6, 996])
    out = cache["bg"].copy()
    fg = layer(); fg[..., :3] = cache["col"]; fg[..., 3] = cache["a"]
    over(out, fg)
    fx, fy = project(FIRE3, cache["M"])
    fl = layer(); fire_sprite(fl, fx, fy, t); over(out, fl)
    glow(out, fx, fy - 8, 80, hexc("8a3a16"), 0.45)
    over(out, cache["near"])
    over(out, snowfall(80 + int(t * 8), 700, (1, 1, 1, 2)))
    return np.clip(out[..., :3], 0, 1)


if __name__ == "__main__":
    img = frame()
    o = HERE.parent / "out"
    cv2.imwrite(str(o / "north3d.png"), (upscale(img) * 255).astype(np.uint8)[..., ::-1])
    cv2.imwrite(str(HERE.parent / "layers_check" / "n3d_small.png"),
                cv2.resize((upscale(img) * 255).astype(np.uint8)[..., ::-1], (1280, 660), interpolation=cv2.INTER_AREA))
