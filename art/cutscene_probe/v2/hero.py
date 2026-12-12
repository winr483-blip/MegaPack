"""The North school's man: sheepskin coat with a fur collar, hood, short blade held point-down (reverse grip).
Each pose is its own drawing. Figure space: origin on the ground, y down, about 125 px tall, facing right."""
import math
from cel import paint, capsule, ell, place, stroke, dot, INK

# joints: head, neck, chest, hip; legs (hip -> knee -> foot) near/far; arms (shoulder -> elbow -> hand) near/far
POSES = {
    # sunk low in the dark, weight on the back leg, blade drawn back along the forearm
    'coil': dict(head=(10, -92), neck=(4, -82), chest=(-2, -68), hip=(-14, -46),
                 nk=(12, -30), nf=(22, 0), fk=(-34, -22), ff=(-38, 0),
                 ne=(-18, -62), nh=(-26, -46), fe=(16, -58), fh=(30, -62), blade=2.75,
                 tail=[(-10, -48), (-26, -40), (-34, -18), (-20, -26), (-12, -30), (-4, -36)]),
    # the whole body thrown forward off the back foot
    'strike': dict(head=(34, -84), neck=(26, -78), chest=(14, -68), hip=(-6, -48),
                   nk=(26, -34), nf=(36, 0), fk=(-28, -24), ff=(-48, -1),
                   ne=(42, -66), nh=(62, -62), fe=(-10, -66), fh=(-26, -56), blade=-0.20,
                   tail=[(-4, -52), (-34, -54), (-58, -44), (-36, -38), (-44, -26), (-12, -34)]),
    # past the target: low, the arm carried all the way across, head still turned to it
    'follow': dict(head=(38, -70), neck=(30, -66), chest=(18, -58), hip=(-4, -40),
                   nk=(30, -30), nf=(34, 0), fk=(-24, -14), ff=(-50, -1),
                   ne=(40, -46), nh=(54, -34), fe=(2, -50), fh=(-14, -40), blade=0.55,
                   tail=[(-2, -44), (-30, -50), (-52, -34), (-32, -32), (-34, -16), (-10, -26)]),
    # stands, not looking back; the blade hangs
    'stand': dict(head=(4, -108), neck=(2, -97), chest=(0, -82), hip=(-2, -58),
                  nk=(8, -30), nf=(12, 0), fk=(-10, -30), ff=(-16, 0),
                  ne=(12, -72), nh=(18, -54), fe=(-12, -72), fh=(-12, -52), blade=1.75,
                  tail=[(-8, -62), (-20, -44), (-22, -22), (-12, -30), (-6, -24), (2, -36)]),
}
# the flick that throws the blade clean
POSES['flick'] = dict(POSES['stand'], ne=(18, -74), nh=(36, -68), blade=0.35, head=(6, -107))


def _limb(img, at, flip, warm, a, b, c, r, mat):
    paint(img, [place(capsule(a, b, r[0], r[1]), at, flip)], mat, warm)
    paint(img, [place(capsule(b, c, r[1], r[2]), at, flip)], mat, warm)


def blade_line(J, at, flip):
    """hilt end, guard and tip on screen"""
    hx, hy = J['nh']
    c, s = math.cos(J['blade']), math.sin(J['blade'])
    return place([(hx - c * 7, hy - s * 7), (hx + c * 5, hy + s * 5), (hx + c * 46, hy + s * 46)], at, flip)


def draw_blade(img, J, at, flip, warm, flat=None):
    butt, guard, tip = blade_line(J, at, flip)
    gx, gy = guard
    dx, dy = tip[0] - gx, tip[1] - gy
    d = math.hypot(dx, dy)
    nx, ny = -dy / d, dx / d
    paint(img, [[butt, guard]], 'wood', warm, flat=INK)
    paint(img, [[(butt[0] + nx * 2, butt[1] + ny * 2), (gx + nx * 2, gy + ny * 2), (gx - nx * 2, gy - ny * 2), (butt[0] - nx * 2, butt[1] - ny * 2)]], 'leath', warm, flat=flat)
    mid = (gx + dx * 0.8, gy + dy * 0.8)
    paint(img, [[(gx + nx * 2.2, gy + ny * 2.2), (mid[0] + nx * 1.8, mid[1] + ny * 1.8), tip, (mid[0] - nx * 1.4, mid[1] - ny * 1.4), (gx - nx * 1.6, gy - ny * 1.6)]], 'steel', warm, flat=flat, rim=False)
    if flat is None:
        stroke(img, [(gx + nx, gy + ny), (mid[0] + nx, mid[1] + ny), tip], (236, 244, 255))
    paint(img, [[(gx + nx * 4, gy + ny * 4), (gx - nx * 4, gy - ny * 4)]], 'leath', warm, flat=flat or (196, 150, 80))


def draw(img, pose, at, flip=False, warm=1, flat=None, sway=0, J=None):
    """the man in one pose. sway = how far the wind carries the coat's tail this drawing"""
    J = J or POSES[pose]
    P = lambda pts: [place(pts, at, flip)]
    w = warm
    kw = dict(flat=flat)

    def limb(a, b, c, r, mat):
        paint(img, P(capsule(a, b, r[0], r[1])), mat, w, **kw)
        paint(img, P(capsule(b, c, r[1], r[2])), mat, w, **kw)

    hip, chest, neck, head = J['hip'], J['chest'], J['neck'], J['head']
    hx, hy = hip
    cx, cy = chest
    # far side first
    limb((hx - 3, hy), J['fk'], (J['ff'][0], J['ff'][1] - 7), (8, 6, 4.5), 'pantsf')
    fx, fy = J['ff']
    paint(img, P([(fx - 6, fy - 10), (fx + 3, fy - 10), (fx + 11, fy - 2), (fx + 11, fy), (fx - 7, fy)]), 'boot', w, **kw)
    limb((cx - 5, cy - 8), J['fe'], J['fh'], (7, 5, 3.5), 'coatf')
    paint(img, P(ell(J['fh'][0], J['fh'][1], 4.2, 3.8)), 'leath', w, **kw)
    tail = [(x + (sway if i in (1, 2, 4) else 0), y + (sway * 0.4 if i == 2 else 0)) for i, (x, y) in enumerate(J['tail'])]
    paint(img, P(tail), 'coatf', w, **kw)
    # near leg
    limb((hx + 2, hy + 1), J['nk'], (J['nf'][0], J['nf'][1] - 8), (9, 7, 5), 'pants')
    nx, ny = J['nf']
    paint(img, P([(nx - 7, ny - 16), (nx + 4, ny - 16), (nx + 5, ny - 7), (nx + 13, ny - 3), (nx + 13, ny), (nx - 8, ny)]), 'boot', w, **kw)
    for k in (13, 9):                                   # wrappings on the boot
        paint(img, P([(nx - 7, ny - k), (nx + 5, ny - k - 1)]), 'leath', w, line=False, flat=flat or (130, 90, 56))
    # torso: shoulders broad, waist belted, the coat falling open over the near thigh
    ux, uy = neck[0] - hx, neck[1] - hy
    d = math.hypot(ux, uy) or 1
    ux, uy = ux / d, uy / d
    px, py = -uy, ux                                    # to the front
    torso = [(neck[0] - px * 9, neck[1] - py * 9), (cx - px * 15, cy - py * 15), (hx - px * 11 - ux * 2, hy - py * 11 - uy * 2),
             (hx + px * 11, hy + py * 11), (cx + px * 14, cy + py * 14), (neck[0] + px * 9, neck[1] + py * 9)]
    paint(img, P(torso), 'coat', w, **kw)
    skirt = [(hx - px * 11, hy - py * 11), (hx + px * 11, hy + py * 11), (J['nk'][0] + 9, J['nk'][1] - 6 + sway * 0.3),
             (J['nk'][0] - 2, J['nk'][1] - 2), (hx - 6, hy + 14), (hx - 16 - sway * 0.5, hy + 18)]
    paint(img, P(skirt), 'coat', w, **kw)
    belt = [(hx - px * 11 + ux * 5, hy - py * 11 + uy * 5), (hx + px * 11 + ux * 5, hy + py * 11 + uy * 5),
            (hx + px * 11 - ux, hy + py * 11 - uy), (hx - px * 11 - ux, hy - py * 11 - uy)]
    paint(img, P(belt), 'leath', w, **kw)
    paint(img, P([(cx + px * 2, cy + py * 2), (hx + px * 6 + ux * 5, hy + py * 6 + uy * 5)]), 'leath', w, line=False, flat=flat or (130, 90, 56))
    # fur collar, hood and what little shows of the face
    collar = [(neck[0] - 18, neck[1] + 5), (neck[0] - 15, neck[1] - 4), (neck[0] - 5, neck[1] - 7), (neck[0] + 5, neck[1] - 5),
              (neck[0] + 12, neck[1] - 1), (neck[0] + 10, neck[1] + 6), (neck[0] + 5, neck[1] + 4), (neck[0] + 1, neck[1] + 8),
              (neck[0] - 4, neck[1] + 7), (neck[0] - 9, neck[1] + 11), (neck[0] - 13, neck[1] + 8)]
    x, y = head
    paint(img, P([(x - 5, y - 13), (x + 6, y - 11), (x + 11, y - 3), (x + 10, y + 9), (x + 2, y + 13), (x - 9, y + 11), (x - 13, y + 2), (x - 11, y - 8)]), 'coat', w, **kw)
    paint(img, P([(x + 1, y - 7), (x + 8, y - 4), (x + 10, y + 1), (x + 12, y + 3), (x + 9, y + 5), (x + 9, y + 9), (x + 3, y + 9), (x, y + 2)]), 'skin', w, line=False, **kw)
    if flat is None:
        paint(img, P([(x + 1, y - 7), (x + 8, y - 4), (x + 9, y - 1), (x + 1, y - 1)]), 'skin', 0, line=False, flat=(52, 34, 38))   # the hood's shadow
        ex, ey = place([(x + 7, y)], at, flip)[0]
        dot(img, ex, ey, (246, 250, 255))
        dot(img, ex - (-1 if flip else 1), ey, (30, 20, 24))
    paint(img, P([(x + 2, y + 6), (x + 10, y + 5), (x + 8, y + 11), (x + 1, y + 11)]), 'red', w, **kw)          # scarf over the mouth
    paint(img, P(collar), 'fur', w, **kw)
    # near arm over everything, the blade behind the fist that holds it
    limb((cx + 1, cy - 10), J['ne'], J['nh'], (8.5, 6, 4), 'coat')
    ex, ey = J['ne']
    hx2, hy2 = J['nh']
    m = (ex + (hx2 - ex) * 0.6, ey + (hy2 - ey) * 0.6)
    paint(img, P(capsule(m, (ex + (hx2 - ex) * 0.86, ey + (hy2 - ey) * 0.86), 4.8, 4.4)), 'leath', w, **kw)      # bracer
    draw_blade(img, J, at, flip, w, flat=flat)
    paint(img, P(ell(hx2, hy2, 4.8, 4.4)), 'leath', w, **kw)
    a = J['blade']
    paint(img, P([(hx2 + math.cos(a) * 1 - 1, hy2 - 3), (hx2 + math.cos(a) * 4, hy2 + math.sin(a) * 4 - 2)]), 'leath', w, line=False, flat=flat or (168, 118, 72))  # thumb
