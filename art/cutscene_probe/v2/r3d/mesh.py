"""Mesh builder: boxes, prisms, cylinders, quads, heightfield. Collects triangles with flat or smooth normals."""
import numpy as np


def rot_y(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_z(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def rot_x(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


class Scene:
    def __init__(self):
        self.t, self.n, self.m, self.o = [], [], [], []
        self.next_obj = 0

    def obj(self):
        self.next_obj += 1
        return self.next_obj

    def tri(self, a, b, c, mat, obj, na=None, nb=None, nc=None):
        a, b, c = (np.asarray(p, np.float64) for p in (a, b, c))
        if na is None:
            fn = np.cross(b - a, c - a)
            fn = fn / (np.linalg.norm(fn) + 1e-12)
            na = nb = nc = fn
        self.t.append([a, b, c]); self.n.append([na, nb, nc]); self.m.append(mat); self.o.append(obj)

    def quad(self, a, b, c, d, mat, obj):
        """a b c d counter-clockwise seen from the front (normal toward the viewer side)."""
        self.tri(a, b, c, mat, obj); self.tri(a, c, d, mat, obj)

    def poly(self, pts, mat, obj):
        """Convex planar polygon, fan triangulated."""
        for i in range(1, len(pts) - 1):
            self.tri(pts[0], pts[i], pts[i + 1], mat, obj)

    def box(self, center, size, mat, R=None, obj=None):
        obj = obj or self.obj()
        R = np.eye(3) if R is None else R
        hx, hy, hz = np.asarray(size) / 2
        c = np.asarray(center, np.float64)
        P = lambda x, y, z: c + R @ np.array([x, y, z])
        v = [P(sx * hx, sy * hy, sz * hz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        # index: (sx,sy,sz) -> 4*(sx>0)+2*(sy>0)+(sz>0)
        F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        for f in F:
            self.quad(*[v[i] for i in f], mat, obj)
        return obj

    def prism(self, profile, depth, origin, mat, R=None, obj=None):
        """Extrude a convex 2D profile (x,y list, counter-clockwise) along local z by depth."""
        obj = obj or self.obj()
        R = np.eye(3) if R is None else R
        o = np.asarray(origin, np.float64)
        P = lambda x, y, z: o + R @ np.array([x, y, z])
        front = [P(x, y, 0) for x, y in profile]
        back = [P(x, y, depth) for x, y in profile]
        self.poly(front[::-1], mat, obj)
        self.poly(back, mat, obj)
        n = len(profile)
        for i in range(n):
            j = (i + 1) % n
            self.quad(front[i], front[j], back[j], back[i], mat, obj)
        return obj

    def cylinder(self, a, b, r, mat, seg=10, caps=True, obj=None, cap_mat=None):
        obj = obj or self.obj()
        a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
        ax = b - a; ax /= np.linalg.norm(ax)
        tmp = np.array([0, 1, 0]) if abs(ax[1]) < 0.9 else np.array([1, 0, 0])
        u = np.cross(ax, tmp); u /= np.linalg.norm(u); w = np.cross(ax, u)
        ring = [np.cos(2 * np.pi * k / seg) * u + np.sin(2 * np.pi * k / seg) * w for k in range(seg)]
        r0, r1 = (r, r) if np.isscalar(r) else r
        for k in range(seg):
            j = (k + 1) % seg
            p0, p1, p2, p3 = a + r0 * ring[k], a + r0 * ring[j], b + r1 * ring[j], b + r1 * ring[k]
            self.tri(p0, p1, p2, mat, obj, ring[k], ring[j], ring[j])
            self.tri(p0, p2, p3, mat, obj, ring[k], ring[j], ring[k])
        if caps:
            cm = mat if cap_mat is None else cap_mat
            for c, s, rr in ((a, -1, r0), (b, 1, r1)):
                for k in range(seg):
                    j = (k + 1) % seg
                    p, q = c + rr * ring[k], c + rr * ring[j]
                    if s > 0:
                        self.tri(c, p, q, cm, obj, ax, ax, ax)
                    else:
                        self.tri(c, q, p, cm, obj, -ax, -ax, -ax)
        return obj

    def heightfield(self, x0, x1, z0, z1, nx, nz, hfun, mat, obj=None):
        obj = obj or self.obj()
        xs = np.linspace(x0, x1, nx); zs = np.linspace(z0, z1, nz)
        X, Z = np.meshgrid(xs, zs)
        Y = hfun(X, Z)
        P = np.dstack([X, Y, Z])
        gy, gx = np.gradient(Y, zs, xs)
        N = np.dstack([-gx, np.ones_like(Y), -gy]); N /= np.linalg.norm(N, axis=2, keepdims=True)
        for i in range(nz - 1):
            for j in range(nx - 1):
                a, b, c, d = P[i, j], P[i, j + 1], P[i + 1, j + 1], P[i + 1, j]
                self.tri(a, d, c, mat, obj, N[i, j], N[i + 1, j], N[i + 1, j + 1])
                self.tri(a, c, b, mat, obj, N[i, j], N[i + 1, j + 1], N[i, j + 1])
        return obj

    def arrays(self):
        return (np.array(self.t), np.array(self.n), np.array(self.m, np.int32), np.array(self.o, np.int32))
