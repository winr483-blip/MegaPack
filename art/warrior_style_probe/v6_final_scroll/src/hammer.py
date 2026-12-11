"""The brand hammer as a small 3D object, re-rasterised for every swing angle (never a rotated bitmap).

Top-down camera over the parchment. The hammer is hinged at a pivot just above the paper on the far (upper) side of
the slot: at theta = 0 it stands upright with its head towards the viewer; it winds back (theta < 0), then falls
forward over the hinge (towards the viewer's side of the table) and at theta = 90 deg its cinnabar seal face lies flat
on the slot."""
import numpy as np
from tablet import Canvas, P, A, sweep, shift, dilate, erode, dither, hx, WOOD, WHITE_HOT, glyph, poly

ZC = 300.0                     # camera height above the paper (art px)
TILT = 0.55                    # the camera sits a little to the south: height shows as 'up' on screen
VIEW = np.array([0.0, TILT, 1.0])
LIGHT = np.array([-0.45, -0.55, 0.70])
LIGHT /= np.linalg.norm(LIGHT)
LACQ = [P['ink'], P['body2'], P['bg'][0], P['bg'][1], P['bg'][2], P['bg'][3]]   # black ink lacquer, warmed by the parchment light
CIN = [P['cin_dk'], P['cin_lo'], P['cin'], P['cin_hi']]
GOLD = [P['gold_dk'], P['gold_lo'], P['gold'], P['gold_hi']]

# dimensions (art px)
LC = 52.0      # pivot -> head centre
HA = 22.0      # head thickness along the handle
HB = 28.0      # head thickness across (screen x)
HN = 32.0      # head LENGTH along the swing: it strikes with its end, the seal face
RH = 3.2       # handle radius


def ramp(cols, v):
    return cols[int(np.clip(v, 0, 0.999) * len(cols))]


class Pose:
    def __init__(self, slot_c, theta, oy=0.0):
        self.oy = oy
        self.sx, self.sy = slot_c
        th = np.radians(theta)
        self.d = A([0.0, np.sin(th), np.cos(th)])           # along the handle, pivot -> head
        self.n = A([0.0, np.cos(th), -np.sin(th)])          # towards the seal face
        self.x = A([1.0, 0.0, 0.0])
        # the hand travels with the swing: over the slot while upright, back to the hinge line as the head lands
        self.piv = A([self.sx, self.sy - LC * max(0.0, np.sin(th)) + 6 * min(0.0, np.sin(th)), HN / 2])
        self.c = self.piv + self.d * LC

    def proj(self, p):
        k = ZC / (ZC - p[2])
        return A([self.sx + (p[0] - self.sx) * k, self.sy + (p[1] - self.sy) * k - p[2] * TILT + self.oy]), k


def cuboid_faces(c, ax, ay, az, hx_, hy, hz):
    """6 faces (corners, outward normal) of a box centred at c with axes/half-sizes"""
    faces = []
    for axis, h, o1, h1, o2, h2 in ((ax, hx_, ay, hy, az, hz), (ay, hy, ax, hx_, az, hz), (az, hz, ax, hx_, ay, hy)):
        for s in (1, -1):
            fc = c + axis * h * s
            corners = [fc + o1 * h1 * a + o2 * h2 * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            faces.append((corners, axis * s))
    return faces


def draw(cv, slot_c, theta, smear=0.0, oy=0.0):
    """rasterise the hammer at angle theta (degrees) onto cv; returns the covered mask"""
    po = Pose(slot_c, theta, oy)
    cam = A([po.sx, po.sy, ZC])
    items = []   # (depth, kind, data)
    # handle: from the pivot to the head's back face
    h0 = po.piv
    h1 = po.c - po.d * HA / 2
    items.append((float(np.dot((h0 + h1) / 2, VIEW)), 'handle', (h0, h1)))
    # head: iron block, two gold bands, cinnabar face (+n side)
    for corners, nrm in cuboid_faces(po.c, po.x, po.d, po.n, HB / 2, HA / 2, HN / 2):
        fc = np.mean(corners, 0)
        if np.dot(nrm, VIEW) <= 0.02:
            continue
        kind = 'face' if np.allclose(nrm, po.n) else ('cap' if np.allclose(nrm, -po.n) else 'iron')
        items.append((float(np.dot(fc, VIEW)) + 0.01, kind, (corners, nrm)))
    for bn in (-HN / 2 + 5, HN / 2 - 6):
        bc = po.c + po.n * bn
        for corners, nrm in cuboid_faces(bc, po.x, po.d, po.n, HB / 2 + 0.7, HA / 2 + 0.7, 1.7):
            fc = np.mean(corners, 0)
            if np.dot(nrm, VIEW) <= 0.02 or abs(np.dot(nrm, po.n)) > 0.5:
                continue
            items.append((float(np.dot(fc, VIEW)) + 0.02, 'gold', (corners, nrm)))
    items.sort(key=lambda it: it[0])
    cover = np.zeros((cv.H, cv.W), bool)
    if smear > 0:  # ghosts of the phases the head just swept through
        for k, back in enumerate((16, 32)):
            tmp = Canvas(cv.W, cv.H)
            tmp.img[:] = 0
            g = draw(tmp, slot_c, theta - back * smear, 0.0, oy)
            cv.put(dither(g, 0.5 if k == 0 else 0.25), P['gold_lo'] if k == 0 else P['gold_dk'])
    for depth, kind, data in items:
        if kind == 'handle':
            (p0, k0), (p1, k1) = po.proj(data[0]), po.proj(data[1])
            if np.linalg.norm(p1 - p0) < 1.0:   # seen end-on
                m = cv.mask([circ(p1, RH * k1)])
                cv.put(m, WOOD[3])
                cv.put(m & ~shift(m, -1, -1), WOOD[5])
                cover |= m
                continue
            m = cv.mask(sweep([p0, p1], [2 * RH * k0, 2 * RH * k1], 2, (True, True)))
            u = (p1 - p0) / np.linalg.norm(p1 - p0)
            side = A([-u[1], u[0]])
            if side[0] > 0:
                side = -side
            lit = cv.mask(sweep([p0 + side * RH * k0 * 0.5, p1 + side * RH * k1 * 0.5], [RH * k0 * 0.5, RH * k1 * 0.5], 2,
                                (False, False)))
            cv.put(m, P['ink'])
            cv.put(lit & m, P['bg'][1])
            # silk wrap: gold diamonds down the grip, like a katana's tsuka
            L = np.linalg.norm(p1 - p0)
            for t in np.arange(5.0, L - 5.0, 5.5):
                c = p0 + u * t
                kk = k0 + (k1 - k0) * t / L
                w = RH * kk * 0.9
                dm = cv.mask(poly([tuple(c - u * 2.2), tuple(c + side * w), tuple(c + u * 2.2), tuple(c - side * w)]))
                cv.put(dm & m, P['gold_lo'])
                cv.put(dm & m & ~shift(dm, -1, -1), P['gold'])
            cv.put(m & ~shift(m, 1, 1), P['ink'])
            # gold ferrule near the head, pommel ring at the hinge
            f0, kf = po.proj(data[1] - po.d * 4)
            f1, _ = po.proj(data[1] - po.d * 1)
            fm = cv.mask(sweep([f0, f1], [2 * RH * kf + 1.5, 2 * RH * kf + 1.5], 2, (False, False)))
            cv.put(fm, P['gold'])
            cv.put(fm & ~shift(fm, -1, -1), P['gold_hi'])
            pm = cv.mask([circ(p0, RH * k0 + 1.4)])
            cv.put(pm, P['gold_lo'])
            cv.put(pm & ~shift(pm, -1, -1), P['gold'])
            cover |= m | fm | pm
        else:
            corners, nrm = data
            pts = [po.proj(c)[0] for c in corners]
            m = cv.mask([A(pts)])
            lv = 0.5 + 0.5 * float(np.dot(nrm, LIGHT))
            if kind == 'iron':
                cv.put(m, ramp(LACQ, lv))
                e1 = erode(m)
                e3 = erode(erode(e1))
                cv.put(dither(e1 & ~e3, 0.5), ramp(LACQ, lv + 0.2))          # soft lacquer sheen at the rim
                cv.put(e3 & ~erode(e3), P['gold_lo'])                        # engraved inner frame, as on the cards
                cv.put(m & ~e1, P['gold_lo'])                                # gilt bevel
                cv.put(m & ~shift(m, -1, -1), P['gold_hi'] if lv > 0.55 else P['gold'])
            elif kind == 'cap':
                cv.put(m, ramp(GOLD, lv))
                cv.put(m & ~erode(m), P['gold_lo'])
                cv.put(erode(erode(m)) & ~erode(erode(erode(m))), P['gold_hi'])
                if np.dot(nrm, VIEW) / np.linalg.norm(VIEW) > 0.45:
                    cc, kc = po.proj(np.mean(corners, 0))
                    glyph(cv, 'blade', (cc[0], cc[1]), P['ink'], 0.62 * kc)
            elif kind == 'gold':
                cv.put(m, ramp(GOLD, lv))
                yy, xx = np.mgrid[0:cv.H, 0:cv.W]
                cv.put(m & erode(m) & ((xx + 2 * yy) % 4 == 0), P['gold_dk'])   # a meander bite in the band
                cv.put(m & ~shift(m, -1, -1), P['gold_hi'])
            else:  # the seal face: cinnabar with a gold sword-cut in relief
                # the seal face carries the Sword brand it leaves on the slot: a bold two-tone gold cut with
                # sharp corner serifs inside a dark rim
                cv.put(m, ramp(CIN, lv + 0.15))
                cv.put(m & ~erode(m), P['cin_dk'])
                fcen = po.c + po.n * HN / 2
                F = lambda ax, ad: po.proj(fcen + po.x * ax + po.d * ad)[0]
                kf = po.proj(fcen)[1]
                a, b = F(-HB / 2 + 4, HA / 2 - 4), F(HB / 2 - 4, -HA / 2 + 4)
                cut = cv.line_mask([a, b], 2.4 * kf, 0.4, 1) & erode(m)
                cv.put(cut, P['gold'])
                cv.put(cut & ~shift(cut, -1, -1), P['gold_hi'])
                cv.put(cut & ~shift(cut, 1, 1), P['gold_lo'])
                for sx_, sy_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    c0 = F(sx_ * (HB / 2 - 2.5), sy_ * (HA / 2 - 2.5))
                    c1 = F(sx_ * (HB / 2 - 6.5), sy_ * (HA / 2 - 2.5))
                    c2 = F(sx_ * (HB / 2 - 2.5), sy_ * (HA / 2 - 6.5))
                    cv.put(cv.line_mask([c1, c0, c2], 1.2 * kf, 0.4, 1) & m, P['gold'])
            cover |= m
    ring = dilate(cover) & ~cover
    cv.put(ring, P['ink'])
    return cover | ring


def circ(c, r, n=24):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 1)
