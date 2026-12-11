"""python make.py ranger|warrior [--sheet-only]

Renders the menu plus one class scene to out/<name>.mp4 (1280 x 720) and a contact sheet out/<name>_sheet.png.
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
import stage as S  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')


def frames(name):
    pick = {'warrior': 0, 'ranger': 1}[name]
    last = None
    for last in S.menu(pick):
        yield last
    mod = __import__(name)
    yield from mod.scene(last)


def main(name, sheet_only=False):
    os.makedirs(OUT, exist_ok=True)
    mp4 = os.path.join(OUT, name + '.mp4')
    pipe = None
    if not sheet_only:
        pipe = subprocess.Popen(
            ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (S.W, S.H),
             '-r', str(S.FPS), '-i', '-', '-vf', 'scale=%d:%d:flags=neighbor' % (S.W * 2, S.H * 2),
             '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', mp4],
            stdin=subprocess.PIPE)
    thumbs, n = [], 0
    for img in frames(name):
        rgb = img.convert('RGB')
        if pipe:
            pipe.stdin.write(rgb.tobytes())
        if n % 30 == 15:
            thumbs.append((n, rgb.resize((320, 180), Image.NEAREST)))
        n += 1
    if pipe:
        pipe.stdin.close()
        pipe.wait()
    cols = 4
    sheet = Image.new('RGB', (cols * 322, (len(thumbs) + cols - 1) // cols * 182), (30, 30, 30))
    d = ImageDraw.Draw(sheet)
    for i, (at, t) in enumerate(thumbs):
        x, y = i % cols * 322, i // cols * 182
        sheet.paste(t, (x, y))
        d.rectangle((x, y, x + 40, y + 11), fill=(0, 0, 0))
        d.text((x + 2, y), '%.1fs' % (at / S.FPS), fill=(255, 255, 0))
    sheet.save(os.path.join(OUT, name + '_sheet.png'))
    print(name, n, 'frames', '%.1f s' % (n / S.FPS), '' if sheet_only else '%.1f MB' % (os.path.getsize(mp4) / 1e6))


if __name__ == '__main__':
    main(sys.argv[1], '--sheet-only' in sys.argv)
