"""Shared kit for the Warrior lore cut: screen, dither, shaded forms, subtitles, output.
Same grid and look as the accepted scenes (480x270 art pixels, letterbox bars, palette + ordered dither, x4 nearest)."""
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt as EDT, gaussian_filter, binary_erosion

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True
import gates as G  # noqa: E402
from gates import noise, ease, span, up, down, left, right, font, text_mask  # noqa: E402,F401
from lib import sweep, blob, ellipse, circle, catmull, Xf  # noqa: E402,F401

A = np.array
W, H, BAR, FPS = G.W, G.H, G.BAR, 24
BS = G.BS                       # ordered dither threshold per screen pixel, 0..1
OUT = os.path.join(ROOT, 'out')
SR = 44100
INK = (3, 4, 6)


def clamp(t, a=0.0, b=1.0):
    return max(a, min(b, t))


def lerp(a, b, t):
    return a + (b - a) * t


def spring(t, amp, period=7.0, decay=4.0):
    return amp * np.exp(-t / decay) * np.cos(t * 2 * np.pi / period) if t >= 0 else 0.0


# ------------------------------------------------------------------ rasterising
SS = 4


def raster(polys, w=W, h=H, thr=0.5):
    """polygons (pixel coords) -> bool mask, supersampled inside their own box only"""
    pts = [np.asarray(p, float) for p in polys if p is not None and len(p) >= 3]
    out = np.zeros((h, w), bool)
    if not pts:
        return out
    every = np.concatenate(pts)
    x0, y0 = max(0, int(every[:, 0].min()) - 2), max(0, int(every[:, 1].min()) - 2)
    x1, y1 = min(w, int(every[:, 0].max()) + 3), min(h, int(every[:, 1].max()) + 3)
    if x1 <= x0 or y1 <= y0:
        return out
    im = Image.new('L', ((x1 - x0) * SS, (y1 - y0) * SS), 0)
    d = ImageDraw.Draw(im)
    for p in pts:
        d.polygon([(float(x - x0) * SS, float(y - y0) * SS) for x, y in p], fill=255)
    a = np.asarray(im, np.float32).reshape(y1 - y0, SS, x1 - x0, SS).mean(axis=(1, 3)) / 255
    out[y0:y1, x0:x1] = a >= thr
    return out


def bbox(m, pad=3):
    ys, xs = np.nonzero(m)
    if len(ys) == 0:
        return None
    h, w = m.shape
    return max(ys.min() - pad, 0), min(ys.max() + pad + 1, h), max(xs.min() - pad, 0), min(xs.max() + pad + 1, w)


def light_of(mask, light=(-0.8, -0.45), lz=0.62, R=6.0, rough=None):
    """0..1 lambert light on a rounded profile of the mask (within its box); rough: added height noise"""
    lam = np.zeros(mask.shape, np.float32)
    bb = bbox(mask)
    if bb is None:
        return lam
    y0, y1, x0, x1 = bb
    m = mask[y0:y1, x0:x1]
    d = EDT(m)
    hgt = np.sqrt(np.minimum(d, R) / R)
    if rough is not None:
        hgt = hgt + rough[y0:y1, x0:x1] * m
    hgt = gaussian_filter(hgt, 0.9)
    gy, gx = np.gradient(hgt)
    nx, ny = -gx * R * 0.9, -gy * R * 0.9
    n = np.sqrt(nx * nx + ny * ny + 1)
    L = A([light[0], light[1], lz])
    L = L / np.linalg.norm(L)
    lam[y0:y1, x0:x1] = np.clip((nx * L[0] + ny * L[1] + L[2]) / n, 0, 1) * m
    return lam


def tones(lam, ramp, mask, gamma=1.3, bias=0.15, dither=0.35):
    """light -> the ramp's own few tones; the band edges are broken by the ordered dither, not smooth"""
    k = lam ** gamma * (len(ramp) - 1) + bias + (BS[:lam.shape[0], :lam.shape[1]] - 0.5) * dither
    idx = np.clip(np.floor(k + 0.5).astype(int), 0, len(ramp) - 1)
    rgb = A(ramp, np.float32)[idx]
    return rgb, mask


def paint(img, mask, ramp, light=(-0.8, -0.45), R=6.0, outline=True, rough=None, gamma=1.3, bias=0.15, dark_edge=0.65, lz=0.62):
    """a shaded form straight onto the frame"""
    if not mask.any():
        return
    lam = light_of(mask, light, lz=lz, R=R, rough=rough)
    rgb, _ = tones(lam, ramp, mask, gamma, bias)
    img[mask] = rgb[mask].astype(np.uint8)
    if outline:
        inner = binary_erosion(mask)
        edge = mask & ~inner
        L = A(light, float)
        away = edge & ~(np.roll(mask, int(np.sign(-L[0])), 1) & np.roll(mask, int(np.sign(-L[1])), 0))
        img[away] = (A(ramp[0], np.float32) * dark_edge).astype(np.uint8)


def rim(img, mask, colour, side=(-1, 0), width=1, under=None):
    """a thin bright edge on the side facing a light behind the form"""
    m = mask.copy()
    for _ in range(width):
        m = m & np.roll(mask, -side[0], 1) & np.roll(mask, -side[1], 0)
    e = mask & ~(np.roll(mask, -side[0], 1) & np.roll(mask, -side[1], 0)) if width == 1 else mask & ~m
    if under is not None:
        e &= under
    img[e] = colour


def dot(img, p, r, col):
    x0, y0 = int(round(p[0] - r / 2)), int(round(p[1] - r / 2))
    img[max(y0, 0):max(min(y0 + r, H), 0), max(x0, 0):max(min(x0 + r, W), 0)] = col


def glow(img, x, y, r, col, k=1.0, mask=None):
    """warm light added round a point, stepped by the dither (no smooth blur)"""
    YY, XX = np.mgrid[0:H, 0:W]
    d = np.sqrt((XX - x) ** 2 + (YY - y) ** 2) / r
    a = np.clip(1 - d, 0, 1) ** 2 * k
    on = BS < a
    if mask is not None:
        on &= mask
    add = (A(col, np.float32) * 0.35)
    img[on] = np.clip(img[on].astype(np.float32) + add, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ words
FACE = None


def subtitles(img, f, lines):
    """lines: [(from, to, [one or two lines])]; drawn in the bottom bar"""
    global FACE
    if FACE is None:
        FACE = font('palab.ttf', 13)
    for a, b, rows in lines:
        t = min(span(f, a, a + 10), 1 - span(f, b - 8, b))
        if t <= 0:
            continue
        for i, ln in enumerate(rows):
            y = H - BAR + (9 if len(rows) == 1 else 2) + i * 14
            x = int((W - FACE.getlength(ln)) / 2)
            assert x > 4, ln
            m = text_mask(W, H, (x, y), ln, FACE) & (BS < t)
            img[(np.roll(m, 1, 0) | np.roll(m, 1, 1)) & ~m] = (0, 0, 0)
            img[m] = (222, 228, 230)


def bars(img):
    img[:BAR] = INK
    img[H - BAR:] = INK


def fade(img, k, col=INK):
    """k 0..1: how much of the frame has gone to col, through the dither"""
    if k > 0:
        img[BS < k] = col


# ------------------------------------------------------------------ output
def sheet(frame, picks, path, scale=2):
    cols = 2
    rows = (len(picks) + cols - 1) // cols
    out = Image.new('RGB', (W * scale * cols + 6, (H * scale + 6) * rows), (255, 0, 255))
    for i, f in enumerate(picks):
        out.paste(Image.fromarray(frame(f)).resize((W * scale, H * scale), Image.NEAREST),
                  (i % cols * (W * scale + 6), i // cols * (H * scale + 6)))
    out.save(path)


def crop_png(frame, f, box, path, scale=4):
    """a close look at one region of one frame: box = (x0, y0, x1, y1) in art pixels"""
    im = Image.fromarray(frame(f)).crop(box)
    im.resize((im.width * scale, im.height * scale), Image.NEAREST).save(path)


def write(name, frames, audio=None, gif=True):
    os.makedirs(OUT, exist_ok=True)
    mp4 = os.path.join(OUT, name + '.mp4')
    raw = b''.join(np.ascontiguousarray(im).tobytes() for im in frames)
    base = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H),
            '-r', str(FPS), '-i', '-']
    extra = []
    wav = None
    if audio is not None:
        wav = os.path.join(OUT, name + '.wav')
        x = np.int16(audio / max(np.abs(audio).max(), 1e-6) * 0.88 * 32767)
        with wave.open(wav, 'wb') as fh:
            fh.setnchannels(1)
            fh.setsampwidth(2)
            fh.setframerate(SR)
            fh.writeframes(x.tobytes())
        extra = ['-i', wav, '-c:a', 'aac', '-b:a', '160k', '-shortest']
    subprocess.run(base + extra + ['-vf', 'scale=1920:1080:flags=neighbor', '-c:v', 'libx264', '-preset', 'slow',
                                   '-crf', '14', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', mp4],
                   input=raw, check=True)
    if gif:
        g = os.path.join(OUT, name + '.gif')
        subprocess.run(base + ['-filter_complex', 'fps=12,scale=960:540:flags=neighbor,split[a][b];[a]palettegen=max_colors=128:'
                               'stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle', '-loop', '0', g],
                       input=raw, check=True)
    if wav:
        os.remove(wav)
    return mp4
