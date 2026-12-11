"""Healer UI: the user's reference sheet copied cell by cell into a fine pixel grid.

One art pixel = 2x2 reference pixels (1000x558), 256-colour palette, no dithering.
Outputs next to this file: trauma_grid_1x.png (the asset) and trauma_grid_2x.png (preview).
"""
import os

from PIL import Image, ImageFilter

CELL = 2
COLORS = 256
HERE = os.path.dirname(os.path.abspath(__file__))


def grid():
    ref = Image.open(os.path.join(HERE, 'reference.jpg')).convert('RGB')
    # sharpen first so thin lines survive the cell averaging
    ref = ref.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
    small = ref.resize((ref.width // CELL, ref.height // CELL), Image.BOX)
    return small.quantize(colors=COLORS, method=Image.Quantize.MEDIANCUT, kmeans=3, dither=Image.Dither.NONE)


def main():
    art = grid()
    art.save(os.path.join(HERE, 'trauma_grid_1x.png'))
    art.resize((art.width * CELL, art.height * CELL), Image.NEAREST).save(os.path.join(HERE, 'trauma_grid_2x.png'))
    print(art.size)


if __name__ == '__main__':
    main()
