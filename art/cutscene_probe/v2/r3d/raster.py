"""Tiny numba triangle rasterizer for code-painted cutscenes.

Renders G-buffers at art resolution (one sample per art pixel: crisp, pixel-art friendly):
depth, world position, normal, material id, object id. Also a shadow map from a directional light.
Y is up, camera looks along +Z in view space.
"""
import numpy as np
from numba import njit


def look_at(eye, target, up=(0, 1, 0)):
    eye, target, up = (np.asarray(a, np.float64) for a in (eye, target, up))
    f = target - eye; f /= np.linalg.norm(f)
    r = np.cross(up, f); r /= np.linalg.norm(r)
    u = np.cross(f, r)
    M = np.eye(4)
    M[0, :3], M[1, :3], M[2, :3] = r, u, f
    M[:3, 3] = -M[:3, :3] @ eye
    return M


def perspective(fov_y_deg, aspect, near=0.1):
    f = 1 / np.tan(np.radians(fov_y_deg) / 2)
    P = np.zeros((4, 4))
    P[0, 0], P[1, 1] = f / aspect, f
    P[2, 2], P[2, 3] = 1, -near           # z_ndc unused, keep view depth in w
    P[3, 2] = 1
    return P


def ortho_light(direction, center, half, depth=200.0):
    d = np.asarray(direction, np.float64); d /= np.linalg.norm(d)
    eye = np.asarray(center) + d * depth / 2
    V = look_at(eye, center, up=(0, 0, 1) if abs(d[1]) > 0.99 else (0, 1, 0))
    S = np.diag([1 / half, 1 / half, 1, 1.0])
    return S @ V


@njit(cache=True)
def _raster(sx, sy, sw, wpos, nrm, mat, obj, W, H, persp, zbuf, pbuf, nbuf, mbuf, obuf):
    T = sx.shape[0]
    for t in range(T):
        if sw[t, 0] <= 0.05 or sw[t, 1] <= 0.05 or sw[t, 2] <= 0.05:
            continue
        x0, y0, x1, y1, x2, y2 = sx[t, 0], sy[t, 0], sx[t, 1], sy[t, 1], sx[t, 2], sy[t, 2]
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(area) < 1e-9:
            continue
        minx = max(int(np.floor(min(x0, min(x1, x2)))), 0)
        maxx = min(int(np.ceil(max(x0, max(x1, x2)))), W - 1)
        miny = max(int(np.floor(min(y0, min(y1, y2)))), 0)
        maxy = min(int(np.ceil(max(y0, max(y1, y2)))), H - 1)
        for py in range(miny, maxy + 1):
            for px in range(minx, maxx + 1):
                cx, cy = px + 0.5, py + 0.5
                b0 = ((x1 - cx) * (y2 - cy) - (x2 - cx) * (y1 - cy)) / area
                b1 = ((x2 - cx) * (y0 - cy) - (x0 - cx) * (y2 - cy)) / area
                b2 = 1.0 - b0 - b1
                if b0 < 0 or b1 < 0 or b2 < 0:
                    continue
                if persp:
                    i0, i1, i2 = b0 / sw[t, 0], b1 / sw[t, 1], b2 / sw[t, 2]
                    s = i0 + i1 + i2
                    w0, w1, w2 = i0 / s, i1 / s, i2 / s
                    z = 1.0 / s
                else:
                    w0, w1, w2 = b0, b1, b2
                    z = w0 * sw[t, 0] + w1 * sw[t, 1] + w2 * sw[t, 2]
                if z >= zbuf[py, px]:
                    continue
                zbuf[py, px] = z
                for k in range(3):
                    pbuf[py, px, k] = w0 * wpos[t, 0, k] + w1 * wpos[t, 1, k] + w2 * wpos[t, 2, k]
                    nbuf[py, px, k] = w0 * nrm[t, 0, k] + w1 * nrm[t, 1, k] + w2 * nrm[t, 2, k]
                mbuf[py, px] = mat[t]
                obuf[py, px] = obj[t]


def render(tris, norms, mats, objs, M, W, H, persp=True):
    """tris (T,3,3) world, norms (T,3,3) per-vertex, mats/objs (T,). M: 4x4 world->clip (w = view depth)."""
    v = np.concatenate([tris.reshape(-1, 3), np.ones((tris.shape[0] * 3, 1))], 1) @ M.T
    if persp:
        w = v[:, 3]
        ws = np.where(np.abs(w) < 1e-9, 1e-9, w)
        sx = (v[:, 0] / ws * 0.5 + 0.5) * W
        sy = (0.5 - v[:, 1] / ws * 0.5) * H
        sw = w
    else:
        sx = (v[:, 0] * 0.5 + 0.5) * W
        sy = (0.5 - v[:, 1] * 0.5) * H
        sw = v[:, 2] + 1000.0                       # positive depth along the light
    T = tris.shape[0]
    zbuf = np.full((H, W), np.inf); pbuf = np.zeros((H, W, 3)); nbuf = np.zeros((H, W, 3))
    mbuf = np.full((H, W), -1, np.int32); obuf = np.full((H, W), -1, np.int32)
    _raster(sx.reshape(T, 3), sy.reshape(T, 3), sw.reshape(T, 3), tris.astype(np.float64),
            norms.astype(np.float64), mats.astype(np.int32), objs.astype(np.int32), W, H, persp,
            zbuf, pbuf, nbuf, mbuf, obuf)
    n = np.linalg.norm(nbuf, axis=2, keepdims=True)
    nbuf = np.where(n > 0, nbuf / np.maximum(n, 1e-9), 0)
    return dict(z=zbuf, pos=pbuf, n=nbuf, mat=mbuf, obj=obuf)


def shadow_lookup(pos, L, smap, S, bias=0.05):
    """1 lit, 0 shadow. pos (H,W,3) world; L light matrix; smap depth buffer of size S."""
    h, w = pos.shape[:2]
    v = np.concatenate([pos.reshape(-1, 3), np.ones((h * w, 1))], 1) @ L.T
    sx = ((v[:, 0] * 0.5 + 0.5) * S).astype(int).clip(0, S - 1)
    sy = ((0.5 - v[:, 1] * 0.5) * S).astype(int).clip(0, S - 1)
    d = v[:, 2] + 1000.0
    lit = d <= smap[sy, sx] + bias
    return lit.reshape(h, w).astype(np.float32)
