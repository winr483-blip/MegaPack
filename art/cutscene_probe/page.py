"""The warrior film in one local page (the video is embedded, so the page plays from anywhere)."""
import base64
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
data = base64.b64encode(open(os.path.join(OUT, 'warrior_ink.mp4'), 'rb').read()).decode()
html = ('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>Воин: капли туши</title><style>body{margin:0;padding:12px;background:#0b0807}'
        'video{width:100%;max-width:1280px;display:block;margin:0 auto;image-rendering:pixelated}</style>'
        '<video controls autoplay loop muted playsinline src="data:video/mp4;base64,' + data + '"></video>')
open(os.path.join(OUT, 'warrior_ink.html'), 'w', encoding='utf-8').write(html)
print('page', round(len(html) / 1e6, 1), 'MB')
