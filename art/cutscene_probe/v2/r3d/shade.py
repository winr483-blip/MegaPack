"""Pixel-art painting over the 3D G-buffer: light in material tone ramps with ragged borders, snow on up-facing
surfaces, stone and plank patterns from world coordinates, moon shadows, firelight, outlines, depth haze."""
import sys
import numpy as np, cv2
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "paint"))
from kit import paint, strokes, noise, BAYER, hexc, ramp
from north_plate import SNOW, SNOW_WARM, STONE, STONE_WARM, WOOD, WOOD_WARM, FUR, FUR_WARM, MUD, MUD_WARM
from raster import render, shadow_lookup, ortho_light
from scene_north import SNOWG, STONE as M_STONE, WOOD as M_WOOD, PLANK, FUR as M_FUR, STEEL, ROCK, WHEEL, LOGEND, SKIN

STEEL_R = ramp("1c1e24", "3a3e48", "6a707c", "a4acb8", "dfe4ea")
SKIN_R = ramp("2a1610", "4a2a1c", "6e4028", "9a5e3a", "c88458")
PALE = ramp("2a2016", "4a3a26", "6e5838", "927a50", "b49c6c")
ROCK_R = ramp("101114", "1c1d21", "2b2b30", "3d3c40", "55534f")


def voronoi_stones(u, v, size=0.34, seed=3):
    """Fieldstones in (u,v) metres: returns bevel 0..1 (1 = stone middle), mortar bool, per-stone tone -1..1."""
    cu, cv_ = np.floor(u / size), np.floor(v / (size * 0.8))
    best = np.full(u.shape, 1e9); second = np.full(u.shape, 1e9); bid = np.zeros(u.shape)
    for du in (-1, 0, 1):
        for dv in (-1, 0, 1):
            gu, gv = cu + du, cv_ + dv
            hsh = np.sin(gu * 127.1 + gv * 311.7 + seed) * 43758.5453
            r1 = hsh - np.floor(hsh)
            hsh2 = np.sin(gu * 269.5 + gv * 183.3 + seed) * 23421.631
            r2 = hsh2 - np.floor(hsh2)
            pu = (gu + 0.15 + 0.7 * r1 + 0.5 * (gv % 2)) * size
            pv = (gv + 0.2 + 0.6 * r2) * size * 0.8
            d = np.hypot(u - pu, (v - pv) * 1.25)
            closer = d < best
            second = np.where(closer, best, np.minimum(second, d))
            bid = np.where(closer, r1 * 7.3 + r2 * 3.1, bid)
            best = np.where(closer, d, best)
    edge = second - best
    return np.clip(edge / (size * 0.28), 0, 1) ** 0.6, edge < size * 0.045, np.sin(bid * 12.9)


def shade(g, eye, moon_dir, smap, Lm, S, fire_pos, path_fn, H, W):
    pos, n, mat, obj, z = g["pos"], g["n"].copy(), g["mat"], g["obj"], g["z"]
    view = pos - np.asarray(eye)
    flip = (n * view).sum(2) > 0
    n[flip] *= -1
    has = mat >= 0
    md = np.asarray(moon_dir, float); md /= np.linalg.norm(md)
    sh = shadow_lookup(pos, Lm, smap, S, bias=0.06)
    lam = np.clip((n * md).sum(2), 0, 1) * sh
    sky = 0.5 + 0.5 * n[..., 1]
    L = 0.16 + 0.55 * lam + 0.18 * sky
    # firelight (no shadows; walls face away from it on the outside anyway)
    fv = np.asarray(fire_pos) + np.array([0, 0.35, 0]) - pos
    fd = np.linalg.norm(fv, axis=2) + 1e-6
    fl = np.clip((n * fv).sum(2) / fd, 0, 1) * 1.6 / (1 + (fd / 1.6) ** 2)
    L = np.clip(L + fl, 0, 1)
    warm = np.clip(fl * 2.2, 0, 1)
    st = strokes(H, W, 41, angle=0, length=3, scale=1)
    col = np.zeros((H, W, 3), np.float32)

    def put(m, rampc, wramp, light, rough=0.45):
        c = paint(np.clip(light + (BAYER - 0.5) * 0.06, 0, 1), rampc, st, warm, wramp, rough=rough)
        col[m] = c[m]

    # snow on anything facing up (thickness noise), and on the ground except the path
    sn_noise = noise(H, W, 3, 42, octaves=2)
    up = n[..., 1] > 0.62 - 0.25 * (sn_noise - 0.5)
    ground = mat == SNOWG
    on_path = ground & path_fn(pos)
    snow = has & ((ground & ~on_path) | (up & ~np.isin(mat, [SKIN, STEEL, LOGEND]) & ~ground))
    # stone walls with fieldstone pattern from world coordinates
    stone = (mat == M_STONE) & ~snow
    if stone.any():
        u = np.where(np.abs(n[..., 0]) > np.abs(n[..., 2]), pos[..., 2], pos[..., 0]) + np.where(n[..., 1] > 0.5, pos[..., 2], 0)
        bev, mort, tone = voronoi_stones(u, pos[..., 1])
        Ls = L * (0.62 + 0.45 * bev) + tone * 0.07 - mort * 0.22
        put(stone, STONE, STONE_WARM, np.clip(Ls, 0, 1))
    # planks: seams across the board direction
    wood = np.isin(mat, [M_WOOD, PLANK]) & ~snow
    if wood.any():
        coord = np.where(np.abs(n[..., 1]) > 0.5, pos[..., 0], pos[..., 1] + pos[..., 0] * 0.02)
        seam = (mat == PLANK) & ((coord / (0.25 if True else 1)) % 1 < 0.14)
        grain = strokes(H, W, 43, angle=0, length=5, scale=1) * 0.08
        put(wood, WOOD, WOOD_WARM, np.clip(L * 0.95 + grain - seam * 0.25, 0, 1))
    put(has & (mat == M_FUR) & ~snow, FUR, FUR_WARM, L * 0.9, 0.35)
    put(has & (mat == SKIN), SKIN_R, SKIN_R, L)
    put(has & (mat == STEEL), STEEL_R, STEEL_R, np.clip(L * 1.1, 0, 1))
    put(has & (mat == ROCK) & ~snow, ROCK_R, STONE_WARM, L)
    put(has & (mat == LOGEND), PALE, WOOD_WARM, np.clip(L + 0.15, 0, 1))
    put(on_path, MUD, MUD_WARM, np.clip(L * 0.75 + (sn_noise - 0.5) * 0.15, 0, 1), 0.6)
    put(snow, SNOW, SNOW_WARM, np.clip(L * 0.78 + 0.02, 0, 1), 0.35)
    # wheels: rim, spokes, hub, the rest is the dark gap between spokes
    for oid in np.unique(obj[mat == WHEEL]):
        m = (obj == oid) & (mat == WHEEL)
        if m.sum() < 12:
            continue
        ys, xs = np.nonzero(m)
        cy, cx = ys.mean(), xs.mean()
        rr = np.hypot(ys - cy, xs - cx); rmax = rr.max() + 1e-6
        ang = np.arctan2(ys - cy, xs - cx)
        spoke = np.abs(((ang / (2 * np.pi / 10)) + 0.5) % 1 - 0.5) < 0.12
        part = (rr > rmax * 0.78) | (rr < rmax * 0.2) | spoke
        light = L[ys, xs]
        c = paint(light[None], WOOD, st[ys, xs][None], warm[ys, xs][None], WOOD_WARM)[0]
        c[~part] = WOOD[0]
        c[rr > rmax * 0.92] = STONE[1]                                       # iron tyre
        col[ys, xs] = c
    # log ends in the stack: dark bark ring around pale cut wood
    le = (mat == LOGEND).astype(np.uint8)
    ring = (le > 0) & (cv2.erode(le, np.ones((3, 3), np.uint8)) == 0)
    col[ring] = WOOD[1]
    # outlines: an object's edge where it is in front of something else
    out = np.zeros((H, W), bool)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        o2 = np.roll(obj, (dy, dx), (0, 1)); z2 = np.roll(z, (dy, dx), (0, 1))
        out |= (obj != o2) & (z < z2 - 0.3) & (mat != SNOWG)
    col[out] = col[out] * 0.45
    # depth haze toward the forest
    hz = np.clip((z - 18) / 22, 0, 0.55)[..., None]
    col = col * (1 - hz) + SNOW[2] * hz
    alpha = has.astype(np.float32)
    return col, alpha, snow
