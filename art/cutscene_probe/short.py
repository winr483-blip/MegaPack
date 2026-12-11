"""The short cut of the warrior's cutscene, in four beats: steel in the dark, the four paths, a flash of each style, the
oath. The long cut (warrior_ink.py) is left as it is; this one borrows its sheets and joins.

    python short.py look.png     key frames only
    python short.py              out/warrior_short.mp4 (with draft sound) and out/warrior_short.gif
"""
import itertools
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
import warrior_ink as w  # noqa: E402
import anim  # noqa: E402
import ink  # noqa: E402
from anim import A, B, XX, YY, W, H, P, F, E, Xf, span, ease, blend, alive_pose, write, stroke, man, ground, mark, font  # noqa: E402

FPS = 24
RATE = 3                                    # the joins run three times faster here
FLASH = {'sword': 42, 'water': 34, 'north': 34, 'dragon': 34}        # frames a style is on screen after its join
SEALS = (194, 228, 262, 299)
CLICKS = (50, 60, 70)
HIT = 94                                    # the red line, after a held silence

# ------------------------------------------------------------------ the words (variant A, trimmed ending)
OPEN = ('Сталь не знает пощады.', 'И не прощает слабости.')
VERDICTS = {'sword': ['Один удар.', 'Без права на промах.'],
            'water': ['Чужая ярость', 'утопит своего', 'хозяина.'],
            'north': ['Враг бьёт', 'в пустоту —', 'и падает.'],
            'dragon': ['Открой Врата —', 'и перестань', 'быть человеком.']}


def quick_words(cv, kind, f):
    s = anim.STYLES[kind]
    x, y = s['at']
    t = span(f, anim.START[kind] - 11, anim.START[kind] - 4)
    red = s.get('red', False)
    write(cv, x + 1, y, 'Стиль Бога', 13, None, t)
    write(cv, x, y + 13, s['name'], 28, P['cin_hi'] if red else P['gold_hi'], t)
    if t > 0:
        wide = int(font('palab.ttf', 28).getlength(s['name']))
        stroke(cv, [(x - 2, y + 46), (x + wide * 0.6 * t, y + 44), (x + wide * t + 6, y + 45)], [0.4, 1.8, 0.2], P['cin'])
    lx, ly = s.get('text_at', (x + 1, y + 50))
    for i, line in enumerate(VERDICTS[kind]):
        write(cv, lx, ly + i * 14, line, 13, None, t)


# ------------------------------------------------------------------ beat two: three blows of text
def paths_sheet(cv, f, g):
    anim.enso(cv, ease(span(f, -22, 22)))
    ground(cv, 160, 36, 168, 2)
    stance, cut, guard = F.pose_stance(), F.pose_slash(), F.pose_guard()
    if g < HIT:
        J = blend(F.pose_calm(), stance, ease(span(g, 40, 58)))
    elif g < HIT + 18:
        J = blend(stance, cut, ease(span(g, HIT - 2, HIT + 4)))
    else:
        J = blend(cut, guard, ease(span(g, HIT + 18, HIT + 30)))
    if HIT <= f < HIT + 9:
        t, fade = span(f, HIT, HIT + 3), 1 - span(f, HIT + 3, HIT + 9)
        arc = [(70 + 100 * u, 128 - 92 * np.sin(u * 1.9)) for u in np.linspace(0, t, 14)]
        stroke(cv, arc, [max(0.2, 5 * fade * (i / 13)) for i in range(14)], P['gold_hi'])
    man(cv, alive_pose(J, g / 3.2), 96, 38, 1.22)

    x = 180
    write(cv, x, 14, 'Четыре пути', 17, P['gold_hi'], span(f, 8, 20))
    write(cv, x, 32, 'клинка.', 17, P['gold_hi'], span(f, 17, 26))
    write(cv, x, 58, 'Три из них —', 13, None, span(f, 42, 48))
    write(cv, x, 72, 'для смертных.', 13, None, span(f, 46, 54))
    if f >= HIT:
        write(cv, x, 94, 'Четвёртый —', 13, P['cin_hi'])
        write(cv, x, 108, 'под запретом.', 13, P['cin_hi'])
    for i, at in enumerate(CLICKS + (HIT,)):
        age = f - at
        if age < 0:
            continue
        pop = 1.18 - 0.18 * span(age, 1, 5) if age >= 1 else 0.7
        mark(cv, i, SEALS[i], 147, pop if i < 3 else min(1.1, pop), f)
        if age < 8:
            ring = np.sqrt((XX - SEALS[i]) ** 2 + (YY - 147) ** 2)
            cv.put((np.abs(ring - 18 - age * (3 if i < 3 else 7)) < 1.1) & (B < 0.9 - age * 0.1),
                   P['gold_hi'] if i < 3 else P['cin_hi'])


# ------------------------------------------------------------------ beat four: the seals go out
def oath_sheet(cv, f, g):
    anim.enso(cv, 1.0)
    ground(cv, 160, 36, 168, 2)
    low = dict(F.pose_calm())
    low['sword'] = dict(low['sword'], ang=1.02)                        # the point goes down
    J = blend(F.pose_guard(), low, ease(span(g, 4, 34)))
    man(cv, alive_pose(J, g / 3.2), 96, 38, 1.22)
    for i in range(4):
        mark(cv, i, SEALS[i], 147, 1.0, f)
        out = span(f, 12 + i * 7, 20 + i * 7)
        if out > 0:
            ring = np.sqrt((XX - SEALS[i]) ** 2 + (YY - 147) ** 2)
            cv.put((ring < 17) & (B < 0.78 * out), P['ink'])
    write(cv, 180, 30, 'Клятва даётся', 17, None, span(f, 6, 20))
    write(cv, 180, 48, 'один раз.', 17, None, span(f, 16, 28))
    if f >= 44:
        write(cv, 180, 84, 'Выбирай.', 24, P['gold_hi'])


_finish = anim.finish


def finish(kind, f, img):
    if kind == 'paths':
        kind = 'warrior'
    if kind == 'warrior':
        if f >= HIT:
            ink.splash(img, SEALS[3], 147, f - HIT, 8, ink.INK, 34, 0.9)
        if HIT <= f < HIT + 2:
            two = np.zeros_like(img) + A([194, 52, 31], np.uint8)
            two[img.astype(int).sum(axis=2) < 175] = (8, 6, 5)
            return two
        if HIT + 2 <= f < HIT + 12:
            return anim.shaken(img, f, max(1, 6 - (f - HIT - 2) // 2))
        return img
    if kind == 'oath':
        return anim.shaken(img, f, 2) if 44 <= f < 48 else img
    return _finish(kind, f, img)


anim.SHEETS['warrior'] = paths_sheet
anim.SHEETS['oath'] = oath_sheet
anim.style_words = quick_words
anim.finish = finish
anim.START.update({'warrior': 6, 'sword': 20, 'water': 58, 'north': 24, 'dragon': 54, 'oath': 0})
w.build()
w.PAGES['oath'] = (ink.paper(1, (0.36, 0.5)), anim.layer('oath', 0), (104, 92))


def incoming(kind, i, total):
    return w.still(kind, anim.START[kind] - (total - 1 - i) // RATE)


w.incoming = incoming


# ------------------------------------------------------------------ beat one: dark parchment, one line of steel
def steel():
    dark = (ink.paper(5, (0.5, 0.5)) * 0.34).astype(np.uint8)
    a, b = A([-8.0, 104.0]), A([328.0, 78.0])
    white = (255, 248, 226)
    for f in range(66):
        im = Image.fromarray(dark.copy())
        d = ImageDraw.Draw(im)
        if f >= 10:
            t = span(f, 10, 13)
            end = a + (b - a) * t
            fade = 1 - span(f, 16, 58)
            if f < 18:
                d.line([tuple(a), tuple(end)], fill=white, width=3 if f < 14 else 2)
            else:
                shade = tuple(int(v * (0.35 + 0.65 * fade)) for v in white)
                d.line([tuple(a), tuple(end)], fill=shade, width=1)
        img = np.asarray(im).copy()
        if 12 <= f < 15:
            img = np.clip(img.astype(int) + A([72, 58, 34]) - (f - 12) * 20, 0, 255).astype(np.uint8)
        cv = anim.Canvas(W, H, anim.KEY)
        for line, y, t0 in ((OPEN[0], 58, 16), (OPEN[1], 108, 30)):
            face = font('palab.ttf', 18)
            write(cv, int((W - face.getlength(line)) / 2), y, line, 18, P['gold_hi'], span(f, t0, t0 + 12))
        m = ~np.all(cv.img == A(anim.KEY, np.uint8), axis=2)
        img[m] = cv.img[m]
        if f >= 58:
            img[B < (f - 57) / 8] = w.BLACK[0, 0]
        yield img


# ------------------------------------------------------------------ the film
def film(events):
    frames = []

    def add(seq):
        for img in seq:
            frames.append(img.copy())

    def at(name, offset=0, gain=1.0):
        events.append((len(frames) + offset, name, gain))

    at('blade', 10)
    add(steel())
    opening = list(itertools.islice(w.opening(), 10 + 18 + 48))
    add(opening[5:10])
    at('drip', 17)
    add(opening[10:28])
    add(opening[28:76:2])

    start = anim.START['warrior']
    for i, c in enumerate(CLICKS):
        at('click', c - start, 0.8 + 0.1 * i)
    at('drum', HIT - start, 1.0)
    for f in range(start, 134):
        frames.append(w.still('warrior', f))

    moments = {'sword': ((24, 'swoosh', 0.7), (30, 'clash', 1.0), (54, 'click', 0.7)),
               'water': ((62, 'clash', 0.9), (76, 'swoosh', 0.9)),
               'north': ((29, 'clash', 0.8), (50, 'drum', 0.6)),
               'dragon': ((62, 'drum', 0.9), (63, 'swoosh', 0.9))}
    for move, kind in ((w.cut_to_sword, 'sword'), (w.wave_to_water, 'water'), (w.page_to_north, 'north'), (w.burn_to_dragon, 'dragon')):
        at('fire' if kind == 'dragon' else 'swoosh', 0, 0.6)
        add(list(move(frames[-1]))[RATE - 1::RATE])
        s = anim.START[kind]
        for f, name, gain in moments[kind]:
            if s <= f < s + FLASH[kind]:
                at(name, f - s, gain)
        for f in range(s, s + FLASH[kind]):
            frames.append(w.still(kind, f))

    # the loved page turn brings the swordsman back for the oath
    w.incoming = lambda kind, i, total: w.still('oath', 0)
    at('swoosh', 0, 0.6)
    add(list(w.page_to_north(frames[-1]))[1::2])
    w.incoming = incoming
    for i in range(4):
        at('click', 12 + i * 7, 0.35)
    at('drum', 44, 0.8)
    for f in range(84):
        frames.append(w.still('oath', f))
    last = frames[-1]
    for f in range(14):
        img = last.copy()
        img[B < f / 13] = w.BLACK[0, 0]
        frames.append(img)
    return frames


# ------------------------------------------------------------------ draft sound, synthesised
SR = 44100
RNG = np.random.default_rng(2)


def band(dur, lo, hi):
    n = int(SR * dur)
    spec = np.fft.rfft(RNG.standard_normal(n))
    freq = np.fft.rfftfreq(n, 1 / SR)
    spec *= np.clip((freq - lo * 0.7) / (lo * 0.3 + 1), 0, 1) * np.clip((hi * 1.3 - freq) / (hi * 0.3), 0, 1)
    out = np.fft.irfft(spec, n)
    return out / (np.abs(out).max() + 1e-9)


def tone(freqs, dur, decay):
    t = np.arange(int(SR * dur)) / SR
    out = sum(np.sin(2 * np.pi * f * t) / (1 + 0.5 * i) for i, f in enumerate(freqs))
    return out * np.exp(-t / decay) * np.minimum(1, t / 0.004) / len(freqs)


def mix(*parts):
    n = max(len(p) + int(SR * d) for p, d in parts)
    out = np.zeros(n)
    for p, d in parts:
        i = int(SR * d)
        out[i:i + len(p)] += p
    return out


def sound(name):
    if name == 'blade':
        s = band(0.32, 2500, 9000)
        s *= np.sin(np.linspace(0, np.pi, len(s))) ** 2
        return mix((s * 0.55, 0), (tone((2140, 3390, 5230), 1.6, 0.45) * 0.45, 0.1))
    if name == 'drip':
        t = np.arange(int(SR * 0.12)) / SR
        return np.sin(2 * np.pi * (520 * t + 3600 * t * t)) * np.exp(-t / 0.035) * 0.5
    if name == 'click':
        s = band(0.04, 1500, 7000)
        s *= np.exp(-np.arange(len(s)) / SR / 0.006)
        return mix((s * 0.7, 0), (tone((1760, 2630), 0.25, 0.05) * 0.7, 0))
    if name == 'drum':
        t = np.arange(int(SR * 1.4)) / SR
        low = np.sin(2 * np.pi * np.cumsum(46 + 60 * np.exp(-t / 0.07)) / SR) * np.exp(-t / 0.42)
        thud = band(0.14, 50, 420)
        thud *= np.exp(-np.arange(len(thud)) / SR / 0.04)
        return mix((low, 0), (thud * 0.6, 0), (tone((97, 151, 233, 361), 2.2, 0.8) * 0.5, 0.01))
    if name == 'clash':
        s = band(0.1, 2000, 10000)
        s *= np.exp(-np.arange(len(s)) / SR / 0.02)
        return mix((s * 0.7, 0), (tone((1690, 2910, 4130), 0.6, 0.12) * 0.8, 0))
    if name == 'swoosh':
        s = band(0.42, 300, 2600)
        return s * np.sin(np.linspace(0, np.pi, len(s))) ** 3 * 0.45
    s = band(0.8, 200, 5000)                                    # fire
    grain = np.repeat(RNG.random(len(s) // 220 + 1) ** 3, 220)[:len(s)]
    return s * grain * np.sin(np.linspace(0, np.pi, len(s))) * 0.7


def track(events, seconds, path):
    out = np.zeros(int(SR * seconds) + SR)
    for frame, name, gain in events:
        s = sound(name) * gain
        i = int(SR * frame / FPS)
        out[i:i + len(s)] += s[:len(out) - i]
    out = out[:int(SR * seconds)]
    out = np.int16(out / max(1.0, np.abs(out).max() / 0.92) * 32767 * 0.9)
    with wave.open(path, 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(out.tobytes())


def main():
    events = []
    frames = film(events)
    if len(sys.argv) > 1:
        every = frames[::6]
        sheet = Image.new('RGB', (6 * 242, (len(every) + 5) // 6 * 137), (255, 0, 255))
        for i, img in enumerate(every):
            sheet.paste(Image.fromarray(img).resize((240, 135), Image.BILINEAR), (i % 6 * 242, i // 6 * 137))
        sheet.save(sys.argv[1])
        print(len(frames), 'frames', '%.1f s' % (len(frames) / FPS))
        return
    os.makedirs(w.OUT, exist_ok=True)
    wav, mp4, gif = (os.path.join(w.OUT, 'warrior_short' + e) for e in ('.wav', '.mp4', '.gif'))
    track(events, len(frames) / FPS, wav)
    raw = b''.join(f.tobytes() for f in frames)
    base = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-']
    subprocess.run(base + ['-i', wav, '-vf', 'scale=1280:720:flags=neighbor', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16',
                           '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', mp4],
                   input=raw, check=True)
    subprocess.run(base + ['-filter_complex', 'fps=20,scale=960:540:flags=neighbor,split[a][b];[a]palettegen=max_colors=112:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle',
                           '-loop', '0', gif], input=raw, check=True)
    os.remove(wav)
    print(len(frames), 'frames', '%.1f s' % (len(frames) / FPS), 'mp4 %.1f MB' % (os.path.getsize(mp4) / 1e6), 'gif %.1f MB' % (os.path.getsize(gif) / 1e6))


if __name__ == '__main__':
    main()
