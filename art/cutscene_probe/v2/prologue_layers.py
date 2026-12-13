"""Warrior prologue from the user's 4 layers: parallax push-in + fire, sparks, fog, eye, star, flags, breath.

python v2/prologue_layers.py --stills 2,5.5,8   -> v2/out/pl_still_*.png (full res, for checking)
python v2/prologue_layers.py                    -> v2/out/prologue_layers.mp4 + .gif
"""
import sys, subprocess, numpy as np, cv2
from pathlib import Path
from layers_prep import prep, W, H, PX, DC, FIRES, EYE

OUT = Path(__file__).resolve().parent / "out"
FPS, T = 24, 11.0
OW, OH = 1280, 660
F = (1180.0, 640.0)                        # push-in focus: between skull and hero, on the ground line
DEPTH = dict(sky=0.12, skeleton=0.4, ground=0.85)
P = prep()
R = np.random.default_rng(3)


def hexc(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


FIRE_PAL = [hexc(c) for c in ("fff3c4", "ffd35a", "f39a2c", "cf561c", "7a2c18")]
FOG_BACK, FOG_FRONT = hexc("54483f"), hexc("3a4254")


def ease(x):
    x = min(max(x, 0), 1)
    return x * x * (3 - 2 * x)


def zoom(t):
    return 1 + 0.11 * (0.25 * t / T + 0.75 * ease(t / T))


def mat(depth, t):
    s = 1 + (zoom(t) - 1) * depth
    dy = -6 * depth * ease(t / T)          # a slight rise of the camera
    return np.float32([[s, 0, F[0] * (1 - s)], [0, s, F[1] * (1 - s) + dy]])


def over(dst, src):
    dst *= 1 - src[..., 3:4]
    dst += src


def square(img, x, y, size, col, a=1.0):
    x = int(round(x / PX)) * PX; y = int(round(y / PX)) * PX
    if x < 0 or y < 0 or x + size > W or y + size > H:
        return
    blk = img[y:y + size, x:x + size]
    blk[..., :3] = blk[..., :3] * (1 - a) + col * a
    blk[..., 3] = blk[..., 3] * (1 - a) + a


def dither_glow(img, cx, cy, r, col, amt):
    """Additive halo quantized to the 4 px checker, like the painted horizon glow."""
    x0, y0 = int(cx - r) // DC * DC, int(cy - r) // DC * DC
    x1, y1 = min(W, x0 + int(2 * r) + DC), min(H, y0 + int(2 * r) + DC)
    yy, xx = np.mgrid[y0:y1:DC, x0:x1:DC].astype(np.float32) + DC / 2
    a = np.clip(1 - np.hypot(xx - cx, (yy - cy) * 1.6) / r, 0, 1) ** 1.5 * amt
    q = np.floor(a * 10 + P["bayer"][y0:y1:DC, x0:x1:DC]) / 10      # close tones, like the painted dither
    q = np.repeat(np.repeat(q, DC, 0), DC, 1)[:y1 - y0, :x1 - x0]
    img[y0:y1, x0:x1, :3] += q[..., None] * col


def flick(i, t):
    k = int(t * 12)                        # fire changes on twos
    r = np.random.default_rng(1000 * i + k).random()
    return 0.55 * np.sin(t * 7.3 + i) * 0.5 + 0.45 * (r * 2 - 1)


# particles: precomputed so the render is deterministic
def make_flames():
    ps = []
    for i, (fx, fy, s) in enumerate(FIRES):
        n = int(70 * T * s)
        for _ in range(n):
            ps.append(dict(f=i, t0=R.uniform(-1, T), life=R.uniform(0.25, 0.6),
                           x=fx + R.normal(0, 5 * s), vx=R.normal(-6, 6) * s,
                           vy=-R.uniform(40, 85) * s, size=4 if s > 0.6 else 2))
    return ps


def make_sparks():
    ps = []
    fx, fy, _ = FIRES[2]
    for _ in range(int(7 * T)):
        ps.append(dict(t0=R.uniform(-2, T), life=R.uniform(1.6, 3.2), x=fx + R.normal(0, 6), y=fy - 10,
                       vx=-R.uniform(8, 30), vy=-R.uniform(45, 80), ph=R.uniform(0, 6)))
    return ps


ASH = [dict(x=R.uniform(0, W * 1.2), y=R.uniform(0, H * 0.85), v=R.uniform(10, 30), ph=R.uniform(0, 6),
            size=PX if R.random() < 0.8 else 2 * PX, warm=R.random() < 0.35) for _ in range(70)]
FLAMES, SPARKS = make_flames(), make_sparks()


def layer_sky(t):
    s = P["L"]["sky"].copy()
    for j, (x, y, n) in enumerate(P["stars"]):
        f = 0.6 + 0.4 * np.sin(t * (1.3 + j % 5 * 0.4) + j * 2.1)
        sub = s[y - 3:y + 4, x - 3:x + 4]
        b = sub[..., :3].mean(2) > 0.3
        sub[b, :3] *= f
    ts = 5.6                               # shooting star, same path as the painted one
    if ts <= t <= ts + 0.75:
        k = (t - ts) / 0.75
        hx, hy = 1210 - 330 * k, -10 + 205 * k
        for j in range(18):
            a = (1 - j / 18) * (1 - max(0, k - 0.75) * 4)
            col = FIRE_PAL[0] if j < 3 else hexc("a8bcd8")
            square(s, hx + j * 6.3, hy - j * 3.9, PX * (2 if j < 2 else 1), col, a)
    return s


def layer_skeleton(t):
    s = P["L"]["skeleton"].copy()
    for i, fl in enumerate(P["flags"]):
        img, ax, w = fl["img"], fl["ax"], fl["w"]
        h, ww = img.shape[:2]
        amp = 4 if w > 60 else 2
        out = np.zeros_like(img)
        for c in range(0, ww, PX):
            d = max(0, c - ax) / w
            off = int(round(amp * d * np.sin(t * 3.1 + i * 1.7 - d * 5.0) / PX)) * PX
            col = img[:, c:c + PX]
            if off >= 0:
                out[off:, c:c + PX] = col[:h - off]
            else:
                out[:off, c:c + PX] = col[-off:]
        over(s[fl["y"]:fl["y"] + h, fl["x"]:fl["x"] + ww], out)
    # eye: slow smoulder, one flare
    g = 0.5 + 0.5 * np.sin(t * 2 * np.pi / 3.4 - 1.2)
    g = 0.35 + 0.45 * g + 0.8 * np.exp(-((t - 8.3) / 0.35) ** 2)
    ex, ey = EYE
    s[ey - 30:ey + 30, ex - 40:ex + 40, :3] += P["eye"][..., None] * hexc("ff8a30") * 0.55 * g
    dither_glow(s, ex, ey, 30, hexc("a8401a"), 0.22 * g)
    return s


def layer_ground(t):
    s = P["L"]["ground"].copy()
    for i, (fx, fy, sz) in enumerate(FIRES):
        f = flick(i, t)
        s[..., :3] *= 1 + P["lights"][i][..., None] * (0.22 * f + 0.06)
        dither_glow(s, fx, fy - 8 * sz, 70 * sz + 16, hexc("8a3a16"), 0.22 + 0.08 * f)
    for p in FLAMES:
        a = (t - p["t0"]) / p["life"]
        if 0 <= a < 1:
            k = (t - p["t0"])
            sz = FIRES[p["f"]][2]
            x = p["x"] + p["vx"] * k + 2 * np.sin(k * 20 + p["t0"])
            y = FIRES[p["f"]][1] - 4 * sz + p["vy"] * k
            ci = min(4, int(a * 5))
            square(s, x, y, p["size"] if a < 0.5 else PX, FIRE_PAL[ci], 1.0 if ci < 4 else 0.6)
    for p in SPARKS:
        k = t - p["t0"]
        if 0 <= k < p["life"]:
            a = k / p["life"]
            x = p["x"] + p["vx"] * k + 6 * np.sin(k * 3 + p["ph"])
            y = p["y"] + p["vy"] * k + 6 * k * k
            tw = 0.5 + 0.5 * np.sin(k * 14 + p["ph"])
            square(s, x, y, PX, FIRE_PAL[1] * (1 - a) + FIRE_PAL[3] * a, (1 - a) * (0.4 + 0.6 * tw))
    return s


def fog_band(t, y0, y1, amt, speed, off, col):
    """Fog in 4 px cells, ordered-dithered alpha, scrolling with the wind."""
    fq = P["fog"][::DC, ::DC]
    sh = int(t * speed / DC + off) % (fq.shape[1] - W // DC)
    f = fq[:, sh:sh + W // DC]
    rows = np.arange(H // DC)[:, None] * DC
    prof = np.clip(1 - np.abs(rows - (y0 + y1) / 2) / ((y1 - y0) / 2), 0, 1) ** 1.2
    fh = np.zeros((H // DC, W // DC), np.float32)
    fh[:] = f[np.clip(rows[:, 0] // DC % f.shape[0], 0, f.shape[0] - 1)]
    a = np.clip((fh - 0.35) * 2.2, 0, 1) * prof * amt
    q = np.floor(a * 6 + P["bayer"][::DC, ::DC]) / 6
    q = np.repeat(np.repeat(q, DC, 0), DC, 1)[:H, :W]
    img = np.zeros((H, W, 4), np.float32)
    img[..., 3] = q
    img[..., :3] = q[..., None] * col
    return img


def frame(t):
    out = np.zeros((H, W, 4), np.float32)
    warp = lambda img, d: cv2.warpAffine(img, mat(d, t), (W, H), flags=cv2.INTER_LINEAR,
                                         borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    over(out, warp(layer_sky(t), DEPTH["sky"]))
    over(out, warp(layer_skeleton(t), DEPTH["skeleton"]))
    over(out, warp(fog_band(t, 380, 540, 0.6, -22, 0, FOG_BACK), 0.55))
    over(out, warp(layer_ground(t), DEPTH["ground"]))
    over(out, warp(fog_band(t, 610, 740, 0.45, -34, 150, FOG_FRONT), DEPTH["ground"]))
    hero = P["lower"].copy()
    breath = PX if np.sin(t * 2 * np.pi / 3.8) < -0.25 else 0   # settle 1 art px on the exhale
    up = np.zeros_like(hero); up[breath:] = P["upper"][:H - breath]
    over(hero, up)
    if 8.9 <= t <= 9.5:                    # glint runs down the blade
        k = (t - 8.9) / 0.6
        gy = 600 + 90 * k
        band = hero[int(gy) - 6:int(gy) + 6, 1394:1407]          # light slides down the steel only
        w = np.exp(-((np.arange(band.shape[0]) - 6) / 3.0) ** 2)[:, None, None] * np.sin(k * np.pi)
        band[..., :3] += w * 0.45 * band[..., 3:4] * hexc("ffe8c0")
    over(out, warp(hero, DEPTH["ground"]))
    for p in ASH:                          # screen-space ash in front of everything
        x = (p["x"] - p["v"] * 1.6 * t) % (W * 1.2) - W * 0.1
        y = p["y"] + p["v"] * 0.5 * t + 8 * np.sin(t * 0.9 + p["ph"])
        a = 0.35 + 0.25 * np.sin(t * 3 + p["ph"])
        col = FIRE_PAL[2] if p["warm"] else hexc("6c6a6a")
        square(out, x, y % H, p["size"], col, a)
    rgb = np.clip(out[..., :3], 0, 1)
    fade = min(1, t / 1.2) * min(1, (T - t) / 0.8)
    return (rgb * fade * 255).astype(np.uint8)


def main():
    OUT.mkdir(exist_ok=True)
    if "--stills" in sys.argv:
        for ts in sys.argv[sys.argv.index("--stills") + 1].split(","):
            cv2.imwrite(str(OUT / f"pl_still_{ts}.png"), frame(float(ts))[..., ::-1])
        return
    mp4 = OUT / "prologue_layers.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16",
                           "-pix_fmt", "yuv420p", str(mp4)], stdin=subprocess.PIPE)
    for i in range(int(T * FPS)):
        f = cv2.resize(frame(i / FPS), (OW, OH), interpolation=cv2.INTER_AREA)
        ff.stdin.write(f.tobytes())
    ff.stdin.close(); ff.wait()
    gif = OUT / "prologue_layers.gif"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4), "-vf",
                    "fps=12,scale=800:-1:flags=area,split[a][b];[a]palettegen=max_colors=200:stats_mode=full[p];"
                    "[b][p]paletteuse=dither=bayer:bayer_scale=3", str(gif)], check=True)


if __name__ == "__main__":
    main()
