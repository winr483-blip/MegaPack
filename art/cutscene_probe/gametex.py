"""Terraria's own sprites for the cutscene mock-ups, read from the installed game into a private cache outside the repo.

Uses the throw-away xnbdump tool and the uncompressed font copy made by an earlier session of the classes mod
(art/xnbtex.py and art/tr_font.py there). The game's files are only read.
"""
import os
import sys

REPO = r'C:\Users\Notebook\Documents\My Games\Terraria\tModLoader\RagnarokClasses-repo'
CACHE = os.environ.get('CUTSCENE_CACHE', r'C:\Users\Notebook\AppData\Local\Temp\claude\s\461878620132\scratchpad\vanilla')
os.makedirs(CACHE, exist_ok=True)
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(REPO, 'art'))

import xnbtex  # noqa: E402
from tr_font import TerrariaFont  # noqa: E402,F401

xnbtex.CACHE = CACHE
load = xnbtex.load
