"""N1 alive: parallax over the code-painted layers, fire flicker, snowfall, the eyes blink and vanish.

python north_anim.py --stills 1,3.05,5.5  |  python north_anim.py  -> ../out/north_probe.mp4 + .gif
"""
import sys, subprocess, numpy as np, cv2
from north_compose import *

FPS, T = 24, 6.0
M0 = 16                                         # margin hidden by the crop, eats the parallax shift
DEPTH = dict(sky=0.03, mountains=0.08, forest_far=0.2, forest_mid=0.4, eyes=0.4, fog_base=0.45, ground=0.6,
             walls=0.6, beams=0.6, figure=0.6, fire=0.6, stub=0.6, props=0.6, fore=0.6, drift=0.6, sword=0.6, grass=0.6, bank=0.42, holes=0.6, jambs=0.6, trees_near=1.3)
OUT_, L = compose()
ORDER = ("sky", "mountains", "forest_far", "forest_mid", "eyes", "bank", "ground", "fog_base", "holes", "walls", "jambs", "beams", "figure",
         "fire", "sword", "stub", "props", "fore", "drift", "grass", "trees_near")
R2 = np.random.default_rng(5)
FLAKES = [dict(x=R2.uniform(0, AW), y=R2.uniform(-AH, AH), v=R2.uniform(14, 26) * d, d=d,
               s=1 if d < 1.2 else 2, ph=R2.uniform(0, 6))
          for d in (0.4, 0.4, 0.8, 0.8, 0.8, 1.4) for _ in range(140)]


def shift(img, dx):
    k = int(round(dx))
    return np.roll(img, k, axis=1) if k else img


def flame(t):
    img = layer(); fx, fy = FIRE
    r = np.random.default_rng(int(t * 12))       # on twos
    for k in range(5):
        hgt = (22 - k * 4) * r.uniform(0.75, 1.15); wid = 7 - k
        for y in range(int(hgt)):
            f = y / hgt
            half = wid * (1 - f) ** 0.7 * (0.8 + 0.3 * r.random())
            sway = int(round(np.sin(f * 3 + k + t * 9) * 2 * f))
            x0, x1 = int(fx - half) + sway, int(fx + half) + sway + 1
            img[fy - y, x0:x1, :3] = FIRE_PAL[min(4, k)]; img[fy - y, x0:x1, 3] = 1
    for j in range(6):                            # sparks
        a = (t * 0.9 + j / 6) % 1
        x = fx + np.sin(j * 7 + t * 2) * 6 - a * 8; y = fy - 18 - a * 60
        if a < 0.9:
            img[int(y), int(x), :3] = FIRE_PAL[3 - int(a * 3)]; img[int(y), int(x), 3] = 1
    return img


def frame(t):
    pan = -14 * (t / T)                           # slow move to the left: the ruins drift right
    out = layer()
    for k in ORDER:
        src = L[k]
        if k == "fire":
            base = L["fire"].copy()                # logs and stones stay, the painted flame is replaced
            base[FIRE[1] - 24:FIRE[1] + 1, FIRE[0] - 10:FIRE[0] + 11] = 0
            over(out, shift(base, pan * DEPTH[k])); over(out, shift(flame(t), pan * DEPTH[k]))
            continue
        if k == "eyes" and (2.9 < t < 3.05 or t > 4.6):
            continue
        over(out, shift(src, pan * DEPTH[k]))
    fx = FIRE[0] + pan * DEPTH["fire"]
    f = 0.5 * np.sin(t * 7.1) + 0.5 * (np.random.default_rng(int(t * 12) + 99).random() * 2 - 1)
    rgb = out[..., :3]
    yy, xx = np.mgrid[0:AH, 0:AW].astype(np.float32)
    warmth = np.clip((rgb[..., 0] - rgb[..., 2]) * 4, 0, 1) * np.clip(1 - np.hypot(xx - fx, yy - FIRE[1]) / 220, 0, 1)
    rgb *= 1 + 0.16 * f * warmth[..., None]
    keep = out[..., :3].copy(); figm = shift(L["figure"], pan * DEPTH["figure"])[..., 3:4] > 0.5
    glow(out, fx, FIRE[1] - 8, 95, hexc("8a3a16"), 0.45 + 0.1 * f)
    out[..., :3] = np.where(figm, keep, out[..., :3])
    if not (2.9 < t < 3.05 or t > 4.6):          # the eyes' faint glow follows the eyes
        glow(out, 847 + pan * 0.4, 244, 14, hexc("5a6a48"), 0.5)
    for p in FLAKES:
        x = (p["x"] + pan * p["d"] - 6 * t * p["d"] + 3 * np.sin(t * 1.3 + p["ph"])) % AW
        y = (p["y"] + p["v"] * t) % (AH + 40) - 20
        if 0 <= y < AH - 2:
            out[int(y):int(y) + p["s"], int(x):int(x) + p["s"], :3] = SNOW[5 + (p["d"] > 1)]
    out[..., :3] *= np.clip(1 - (yy - 420) / 120, 0.25, 1)[..., None]
    fade = min(1, t / 0.6) * min(1, (T - t) / 0.6)
    crop = np.clip(out[:, M0:AW - M0, :3] * fade, 0, 1)
    return (upscale(crop) * 255).astype(np.uint8)


def main():
    o = Path(__file__).resolve().parent.parent / "out"
    if "--stills" in sys.argv:
        for ts in sys.argv[sys.argv.index("--stills") + 1].split(","):
            cv2.imwrite(str(o / f"np_still_{ts}.png"), frame(float(ts))[..., ::-1])
        return
    h, w = AH * 2, (AW - 2 * M0) * 2
    mp4 = o / "north_probe.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(mp4)],
                          stdin=subprocess.PIPE)
    for i in range(int(T * FPS)):
        ff.stdin.write(frame(i / FPS).tobytes())
    ff.stdin.close(); ff.wait()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4), "-vf",
                    "fps=12,scale=800:-1:flags=area,split[a][b];[a]palettegen=max_colors=160:stats_mode=full[p];"
                    "[b][p]paletteuse=dither=bayer:bayer_scale=3", str(o / "north_probe.gif")], check=True)


if __name__ == "__main__":
    main()
