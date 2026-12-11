from lib import hexc

BASALT = dict(
    name='basalt',
    bg=[hexc(c) for c in ('#0d0e11', '#121418', '#171a1f', '#1d2026', '#23272e', '#2b3038')],
    body=hexc('#060709'), body2=hexc('#0f1115'), cloth=hexc('#060709'), sleeve=hexc('#22262d'),
    gap=hexc('#2a2e35'), rim=hexc('#e2bf6a'), rim2=hexc('#8a6a2e'),
    gold=hexc('#c99a45'), gold_hi=hexc('#f3dc98'), gold_lo=hexc('#7a5a26'), gold_dk=hexc('#3f2e15'),
    blade=hexc('#e6e0cc'), hilt=hexc('#060709'),
    cin=hexc('#d8391f'), cin_hi=hexc('#ff8a52'), cin_lo=hexc('#7d1a10'), cin_dk=hexc('#3a0c08'),
    mouth=hexc('#7d1a10'), bone=hexc('#b9ab88'), eye=hexc('#ff8a52'),
    ink=hexc('#060709'), paper=hexc('#2b3038'),
)

PARCH = dict(
    name='parch',
    bg=[hexc(c) for c in ('#1b120b', '#24180e', '#2e1f12', '#3a2817', '#47321d', '#553d24')],
    body=hexc('#080605'), body2=hexc('#140e0a'), cloth=hexc('#080605'), sleeve=hexc('#33231a'),
    gap=hexc('#4a3420'), rim=hexc('#cfa65a'), rim2=hexc('#7d5d2b'),
    gold=hexc('#b48a44'), gold_hi=hexc('#e6c77e'), gold_lo=hexc('#6e5226'), gold_dk=hexc('#3a2a14'),
    blade=hexc('#e9d4a0'), hilt=hexc('#080605'),
    cin=hexc('#c2341f'), cin_hi=hexc('#f0663f'), cin_lo=hexc('#7a1d10'), cin_dk=hexc('#3d100a'),
    mouth=hexc('#7a1d10'), bone=hexc('#c9b07c'), eye=hexc('#f0663f'),
    ink=hexc('#080605'), paper=hexc('#553d24'),
)

for P in (BASALT, PARCH):
    P['line_gold'] = P['gold']
