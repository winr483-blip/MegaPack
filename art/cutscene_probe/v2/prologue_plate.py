"""The prologue frame brought to life: a slow push in with depth, fire and its light, the dying eye, cloth, embers, ash, fog,
the camp. 6 s, the picture at the reference's own size, its subtitle bar kept.
python prologue_plate.py            -> out/prologue_live.mp4 + .gif
python prologue_plate.py sheet.png  -> a few frames"""
import math
import os
import subprocess
import sys
import numpy as np
import cv2
from PIL import Image, ImageDraw

import plate
import props
from plate import PW, PH

FPS, N = 24, 144
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
YY, XX = np.mgrid[0:PH, 0:PW].astype(np.float32)
FIRES = [(287, 340, 0.65), (861, 345, 0.55), (452, 536, 1.0), (1430, 354, 0.6)]
CENTRE = (820.0, 330.0)


def over(dst, rgba):
    a = rgba[..., 3:4].astype(np.float32) / 255.0
    dst[:] = dst * (1 - a) + rgba[..., :3] * a


def full(im):
    return np.asarray(im.resize((PW, PH), Image.NEAREST)).astype(np.float32)


def glow(img, x, y, rx, ry, colour, k):
    """light added to what is there, fading out round a point; brighter on what already catches light"""
    x0, x1, y0, y1 = max(0, int(x - rx)), min(PW, int(x + rx)), max(0, int(y - ry)), min(PH, int(y + ry))
    if x1 <= x0 or y1 <= y0:
        return
    d = ((XX[y0:y1, x0:x1] - x) / rx) ** 2 + ((YY[y0:y1, x0:x1] - y) / ry) ** 2
    w = np.clip(1 - d, 0, 1) ** 2 * k
    part = img[y0:y1, x0:x1]
    lum = part.mean(-1) / 255.0
    part += w[..., None] * np.array(colour, np.float32) * (0.45 + 1.6 * lum)[..., None]


def block(img, x, y, colour, s=2, a=1.0):
    x, y = int(x) // 2 * 2, int(y) // 2 * 2
    if 0 <= x < PW - s and 0 <= y < PH - s:
        img[y:y + s, x:x + s] = img[y:y + s, x:x + s] * (1 - a) + np.array(colour, np.float32) * a


def flames(d, x, y, s, f, seed):
    ph = f * 0.9 + seed
    for h, w, c in ((34, 12, (176, 62, 26)), (25, 9, (240, 136, 40)), (15, 5, (255, 222, 128))):
        h, w = h * s * (1 + 0.18 * math.sin(ph * 1.7 + h)), w * s
        lean = math.sin(ph + h * 0.2) * 5 * s
        pts = [(x - w, y), (x - w * 0.7, y - h * 0.45), (x - w * 0.15 + lean * 0.3, y - h * 0.4), (x + lean, y - h),
               (x + w * 0.35, y - h * 0.5), (x + w * 0.85 + math.sin(ph * 2.3) * 3 * s, y - h * 0.68), (x + w, y)]
        props.poly(d, pts, c)


def warp(rgba, dx, dy):
    """the layer pulled by a displacement field (positive dx moves it right)"""
    return cv2.remap(rgba, XX - dx, YY - dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def living_knight(knight, f):
    t = f / FPS
    # the cloak and the ribbons fly behind him: still at the shoulder, more the further from it
    cloak = np.clip((1032 - XX) / 78.0, 0, 1) * np.clip((YY - 384) / 26.0, 0, 1) * np.clip((522 - YY) / 24.0, 0, 1)
    ribbon = np.clip((1004 - XX) / 46.0, 0, 1) * np.clip((432 - YY) / 16.0, 0, 1)
    dx = cloak * (np.sin(t * 5.2 - (1032 - XX) * 0.07 - YY * 0.03) * 7.0 - 3.0) + ribbon * np.sin(t * 9.0 - XX * 0.12) * 4
    dy = cloak * np.sin(t * 4.1 - (1032 - XX) * 0.09) * 3.5 + ribbon * np.sin(t * 8.0 - XX * 0.15) * 7
    # one breath every three seconds, from the belt up
    breath = np.clip((488 - YY) / 40.0, 0, 1) * np.clip((XX - 950) / 30.0, 0, 1) * np.clip((1056 - XX) / 14.0, 0, 1)
    dy = dy + breath * (math.sin(t * 2.1) * 1.8 - 0.6)
    return warp(knight, (dx).astype(np.float32), (dy).astype(np.float32))


def build():
    back, knight, bar = plate.cut()
    far, near = props.still()
    base = back.astype(np.float32)
    for im in far:
        over(base, full(im))
    rng = np.random.default_rng(7)
    fog = cv2.resize(rng.random((10, 40)).astype(np.float32), (PW * 2, 220), interpolation=cv2.INTER_CUBIC)
    motes = rng.random((170, 4)).astype(np.float32)
    return base, full(near), knight.astype(np.float32), bar, fog, motes


def frame(S, f):
    base, near, knight, bar, fog, motes = S
    t = f / FPS
    img = base.copy()
    # the glow behind the skeleton breathes; the eye is going out, and flares once
    glow(img, 815, 322, 300, 90, (60, 34, 8), 0.34 * (0.5 + 0.5 * math.sin(t * 1.3)))
    flare = math.exp(-((t - 3.4) / 0.22) ** 2)
    glow(img, 672, 284, 30 + 26 * flare, 22 + 18 * flare, (255, 130, 30), 0.35 + 0.22 * math.sin(t * 2.6) + 0.9 * flare)
    # a star falls once
    if 0.5 < t < 1.3:
        k = (t - 0.5) / 0.8
        hx, hy = 900 - 190 * k, 8 + 74 * k
        for i in range(34):
            block(img, hx + i * 3.4, hy - i * 1.33, (246, 236, 214), 2, (1 - i / 34.0) * (1 - abs(k - 0.5)))
    im = props.layer(); d = ImageDraw.Draw(im)
    for i, (x, y, s) in enumerate(FIRES):
        flames(d, x, y, s, f // 2, i * 2.2)
    props.banner(d, f // 2)
    step = (0, 4, 0, -4)[(f // 6) % 4]
    wx = 1188 + t * 17
    props.man(d, wx, 368 - abs(step) * 0.4, 34, step=step, torch=True)
    over(img, full(im))
    flames_at = [(wx + 10, 368 - 36, 0.34)]
    im = props.layer(); d = ImageDraw.Draw(im)
    flames(d, flames_at[0][0], flames_at[0][1], flames_at[0][2], f // 2, 9.0)
    over(img, full(im))
    for i, (x, y, s) in enumerate(FIRES + flames_at):
        flick = 0.75 + 0.25 * math.sin(f * 0.9 + i * 2) * math.sin(f * 0.37 + i)
        glow(img, x, y - 6, 120 * s + 30, 66 * s + 20, (82, 42, 10), flick)
        glow(img, x, y - 14, 20 * s + 6, 20 * s + 6, (200, 130, 50), 0.55 * flick)
        for k in range(12):                                        # sparks going up
            a = (t * (0.55 + (k % 5) * 0.09) + k * 0.083 + i * 0.3) % 1.0
            block(img, x + math.sin(k * 3.7 + a * 5) * (5 + 22 * a) * s, y - 14 - a * 96 * s,
                  (255, 176 - 80 * a, 70), 2 if k % 4 else 4, (1 - a) * 0.95)
    # thin smoke over the camp
    for k in range(26):
        a = (t * 0.16 + k / 26.0) % 1.0
        block(img, 1430 + math.sin(a * 7 + k) * 8 + a * 34, 338 - a * 130, (104, 96, 108), 4, 0.42 * (1 - a) * min(1, a * 5))
    over(img, near)
    over(img, living_knight(knight, f))
    # low mist drifting across the field, thickest between the two grounds
    ys, ye = 372, 592
    shift = int(t * 36) % PW
    band = fog[:, PW - shift:2 * PW - shift]
    weight = np.clip(1 - np.abs(np.linspace(-1, 1, ye - ys)), 0, 1)[:, None] * np.clip(band - 0.38, 0, 1) * 0.55
    img[ys:ye] += weight[..., None] * (np.array((74, 82, 112), np.float32) - img[ys:ye])
    glow(img, 452, 530, 150, 70, (70, 36, 10), 0.5 + 0.1 * math.sin(f * 0.8))
    for i, (ux, uy, size, speed) in enumerate(motes):              # ash and embers on the wind
        x = (ux * PW + t * (20 + 60 * speed)) % PW
        y = (uy * PH - t * (6 + 22 * speed) + math.sin(t * 1.7 + i) * 9) % PH
        ember = i % 6 == 0
        block(img, x, y, (255, 150, 60) if ember else (150, 144, 156), 4 if size > 0.82 else 2,
              (0.9 if ember else 0.45) * (0.6 + 0.4 * math.sin(t * 3 + i)))
    # the blade catches the light once
    g = (t - 4.3) / 0.5
    if 0 <= g <= 1:
        gy = 462 + 74 * g
        glow(img, 1068, gy, 14, 20, (255, 230, 180), 0.9)
        for k in range(-7, 8):
            block(img, 1068 + k * 2, gy, (255, 246, 222), 2, 1 - abs(k) / 8.0)
            block(img, 1068, gy + k * 2, (255, 246, 222), 2, 1 - abs(k) / 8.0)

    # the camera: a slow push toward the field; the near ground grows faster than the far one (one warp, no seams)
    u = f / (N - 1.0)
    u = u * u * (3 - 2 * u)
    depth = np.clip((YY - 360) / 240.0, 0, 1)
    z = 1.0 + u * (0.045 + 0.055 * depth)
    mx = (CENTRE[0] + (XX - CENTRE[0]) / z + u * 6 * (depth - 0.3)).astype(np.float32)
    my = (CENTRE[1] + (YY - CENTRE[1]) / z).astype(np.float32)
    img = cv2.remap(np.clip(img, 0, 255).astype(np.float32), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    fade = min(1.0, t / 0.8, (N - f) / (0.5 * FPS))
    out = np.zeros((PH + bar.shape[0] - 1 + 1, PW, 3), np.uint8)
    out[:PH] = np.clip(img * fade, 0, 255).astype(np.uint8)
    words = np.clip((t - 0.9) / 0.6, 0, 1) * min(1.0, (N - f) / (0.5 * FPS))
    out[PH:PH + bar.shape[0]] = (bar * words).astype(np.uint8)[:out.shape[0] - PH]
    return out[:out.shape[0] // 2 * 2]


def main():
    S = build()
    if len(sys.argv) > 1:
        picks = [30, 82, 108]
        sheet = Image.new('RGB', (PW, (frame(S, 0).shape[0] + 6) * len(picks)), (255, 0, 255))
        for i, f in enumerate(picks):
            a = Image.fromarray(frame(S, f))
            sheet.paste(a, (0, i * (a.height + 6)))
        sheet.save(sys.argv[1])
        return
    os.makedirs(OUT, exist_ok=True)
    h = frame(S, 0).shape[0]
    base = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (PW, h), '-r', str(FPS), '-i', '-']
    raw = b''.join(frame(S, f).tobytes() for f in range(N))
    subprocess.run(base + ['-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', os.path.join(OUT, 'prologue_live.mp4')], input=raw, check=True)
    subprocess.run(base + ['-filter_complex', 'fps=15,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=160:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle',
                           '-loop', '0', os.path.join(OUT, 'prologue_live.gif')], input=raw, check=True)
    print(N, 'frames', h)


if __name__ == '__main__':
    main()
