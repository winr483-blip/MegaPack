"""Joins the rendered shots into the one Warrior cutscene: out/warrior_lore.mp4 (1920x1080) and out/warrior_lore.gif (small).
Each shot is rendered on its own first (see the scripts); this only concatenates them in story order.
    python cut.py
"""
import os
import subprocess

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'out')
ORDER = ['open', 'touch', 'sword', 'water', 'north', 'battle', 'after', 'gates', 'choice']


def main():
    lst = os.path.join(OUT, 'warrior_lore_list.txt')
    with open(lst, 'w', encoding='utf-8') as fh:
        for name in ORDER:
            fh.write("file '%s'\n" % os.path.join(OUT, 'warrior_lore_%s.mp4' % name).replace('\\', '/'))
    mp4 = os.path.join(OUT, 'warrior_lore.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', mp4], check=True)
    gif = os.path.join(OUT, 'warrior_lore.gif')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', mp4, '-filter_complex',
                    'fps=12,scale=640:360:flags=neighbor,split[a][b];[a]palettegen=max_colors=160:stats_mode=full[p];'
                    '[b][p]paletteuse=dither=none:diff_mode=rectangle', '-loop', '0', gif], check=True)
    os.remove(lst)
    for p in (mp4, gif):
        print(p, '%.1f MB' % (os.path.getsize(p) / 1e6))


if __name__ == '__main__':
    main()
