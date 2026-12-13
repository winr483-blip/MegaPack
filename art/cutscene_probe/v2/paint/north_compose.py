"""N1 plate: ruins, fire, figure, props, eyes; compose all layers.  python north_compose.py"""
import numpy as np, cv2
from north_plate import *
from north_build import station, foreground, drifts
from north_props import props_all, stump_and_sword, grass

FIRE_PAL = ramp("7a2c18", "cf561c", "f39a2c", "ffd35a", "fff3c4")


def line_mask(p0, p1, th):
    m = np.zeros((AH, AW), np.uint8)
    cv2.line(m, tuple(map(int, p0)), tuple(map(int, p1)), 1, th)
    return m.astype(np.float32)


def ruins():
    # back wall (inner face, lit by the fire), broken top, a doorway
    w, h, X0, YB = 300, 125, 170, 396
    top = ridge(w, 45, 40, 40, 41, sharp=1.3).clip(2, 100)
    top[:16] = 0                                                   # corner pillar stays tall
    m, hgt, mort, tone = rubble_wall(w, h, 42, size=10, broken=top)
    m[h - 70:, 212:244] = 0; hgt[h - 70:, 212:244] = 0             # doorway
    M = full(m, X0, YB - h); H = full(hgt, X0, YB - h); MO = full(mort, X0, YB - h)
    H = H - MO * 0.6; TONE = full(tone, X0, YB - h)
    # front stub wall, left of the fire
    w2, h2 = 120, 42
    top2 = ridge(w2, 16, 20, 22, 43).clip(0, 36)
    m2, hgt2, mort2, tone2 = rubble_wall(w2, h2, 44, size=9, broken=top2)
    M2 = full(m2, 110, 424 - h2); H2 = full(hgt2 - mort2 * 0.5, 110, 424 - h2)
    walls, _ = lit_object(M, H, STONE, STONE_WARM, 45, angle=0, nstr=4, tone=TONE)
    stub, _ = lit_object(M2, H2, STONE, STONE_WARM, 46, angle=0, nstr=4, tone=full(tone2, 110, 424 - h2))
    snowcap(walls, M, 3, 47); snowcap(stub, M2, 3, 48)
    # roof beams: one still resting on the pillar, one fallen inside
    B = np.maximum(line_mask((176, 276), (430, 300), 5), line_mask((196, 280), (226, 392), 4))
    B = np.maximum(B, line_mask((430, 300), (448, 322), 4))        # snapped end
    bh = cv2.GaussianBlur(B, (0, 0), 1.0)
    beams, _ = lit_object(B, bh, WOOD, WOOD_WARM, 49, angle=10, nstr=4)
    snowcap(beams, B, 1, 50)
    foot = np.zeros((AH, AW), np.float32)
    foot[392:397, 170:470] = 1; foot[392:397, 382:414] = 0; foot[420:425, 110:230] = 1
    return walls, stub, beams, foot


def figure():
    """Huddled traveller: a clean dark silhouette, warm rim toward the fire, snow on the shoulders."""
    k = 1.05; FX, FB = 318, 405                                   # local sprite 56 px tall, hands near the fire
    P = lambda pts: np.int32([[FX + x * k, FB - 54 * k + y * k] for x, y in pts])
    m = np.zeros((AH, AW), np.uint8); f = np.zeros((AH, AW), np.uint8); hand = np.zeros((AH, AW), np.uint8)
    cv2.fillPoly(m, [P([(5, 54), (2, 44), (4, 31), (9, 21), (15, 12), (20, 5), (26, 1), (32, 2), (37, 7), (38, 14),
                        (35, 20), (36, 30), (42, 38), (44, 54)])], 1)                    # hood, back, cloak hem
    cv2.fillPoly(m, [P([(34, 34), (46, 30), (53, 33), (55, 40), (54, 54), (45, 54), (40, 46)])], 1)   # knees, boots
    cv2.line(m, tuple(P([(33, 22)])[0]), tuple(P([(51, 29)])[0]), 1, 5)                 # forearms toward the fire
    cv2.fillPoly(hand, [P([(50, 26), (56, 27), (57, 31), (51, 33)])], 1)
    cv2.ellipse(f, tuple(P([(34, 11)])[0]), (3, 4), 0, 0, 360, 1, -1)                  # face in the hood opening
    M = (m | hand) > 0
    F = (f > 0) & M
    img = layer()
    def away(dx, dy):                          # pixels of M whose neighbour (dx,dy) is outside
        sh = np.zeros_like(M); sh[max(0, -dy):AH - max(0, dy), max(0, -dx):AW - max(0, dx)] = \
            M[max(0, dy):AH - max(0, -dy), max(0, dx):AW - max(0, -dx)]
        return M & ~sh
    folds = strokes(AH, AW, 55, angle=78, length=6, scale=2)       # cloak folds run down from the shoulders
    hgt = mask_height(M.astype(np.float32), 9, 0.6) + folds * 0.12
    tot, warm = lights(normals(hgt, 6), cold=0.25, amb=0.06, fire_z=10, fire=0.6)
    col = paint(tot, FUR, folds, warm, FUR_WARM, rough=0.35)
    rim = away(3, 0) | away(3, -2); col[rim] = FUR_WARM[2]
    hot = away(1, 0) | away(1, -1); col[hot] = FUR_WARM[3]
    top = away(0, -1) | away(0, -2); col[top & ~hot] = SNOW[4]
    col[away(-1, 0) & ~top] = FUR[0]                # cold side outline
    col[F] = hexc("4a2616"); col[F & away(2, 0) & ~away(0, -2)] = hexc("b06a3a")  # face deep in the hood, nose lit
    H_ = (hand > 0); col[H_] = hexc("9a5a32"); col[H_ & away(1, 0)] = hexc("e09a5a")  # hands held to the flame
    put(img, col, M.astype(np.float32))
    foot = np.zeros((AH, AW), np.float32); foot[396:403, FX + 2:FX + 50] = 1
    return img, foot


def fire():
    img = layer()
    fx, fy = FIRE
    for dx in (-11, -6, 5, 10):                                    # ring of stones, lit on top
        img[fy + 1:fy + 4, fx + dx:fx + dx + 4, :3] = STONE[2]; img[fy + 1, fx + dx:fx + dx + 4, :3] = STONE_WARM[4]
        img[fy + 1:fy + 4, fx + dx:fx + dx + 4, 3] = 1
    logs = np.maximum(line_mask((fx - 8, fy + 2), (fx + 7, fy - 1), 2), line_mask((fx - 6, fy - 1), (fx + 8, fy + 2), 2))
    put(img, np.broadcast_to(WOOD_WARM[2], (AH, AW, 3)).copy(), logs)
    r = np.random.default_rng(60)
    for k in range(5):                                             # flame tongues, cool outside to hot core
        hgt = 22 - k * 4; wid = 7 - k
        for y in range(hgt):
            f = y / hgt
            half = wid * (1 - f) ** 0.7 * (0.8 + 0.3 * r.random())
            sway = int(round(np.sin(f * 3 + k) * 1.5 * f))
            x0, x1 = int(fx - half) + sway, int(fx + half) + sway + 1
            img[fy - y, x0:x1, :3] = FIRE_PAL[min(4, k)]
            img[fy - y, x0:x1, 3] = 1
    return img


def props():
    """Broken cart sunk in the snow and a leaning signpost: travellers stopped here and did not leave."""
    W_ = np.zeros((AH, AW), np.uint8)
    cv2.ellipse(W_, (604, 384), (11, 12), 15, 0, 360, 1, 2)       # upright wheel
    for a in range(0, 180, 30):
        t = np.radians(a + 15)
        cv2.line(W_, (int(604 - 10 * np.cos(t)), int(384 - 10 * np.sin(t))),
                 (int(604 + 10 * np.cos(t)), int(384 + 10 * np.sin(t))), 1, 1)
    cv2.circle(W_, (604, 384), 2, 1, -1)
    bed = np.array([[548, 388], [600, 376], [602, 383], [550, 396]], np.int32)   # tilted bed
    cv2.fillPoly(W_, [bed], 1)
    cv2.line(W_, (550, 392), (528, 402), 1, 2)                     # shaft, nose in the snow
    cv2.ellipse(W_, (566, 398), (10, 3), 0, 0, 360, 1, 2)          # fallen wheel lying flat
    P = np.zeros((AH, AW), np.uint8)
    cv2.line(P, (668, 383), (676, 326), 1, 3)                      # leaning post
    cv2.line(P, (672, 336), (698, 340), 1, 4)                      # arm still pointing down the road
    cv2.line(P, (674, 346), (660, 356), 1, 3)                      # arm hanging broken
    M = np.maximum(W_, P).astype(np.float32)
    A = np.float32([[1.7, 0, 600 - 1.7 * 600], [0, 1.7, 390 - 1.7 * 390]]); A[:, 2] += (160, 14)
    M = cv2.warpAffine(M, A, (AW, AH), flags=cv2.INTER_NEAREST)
    hgt = cv2.GaussianBlur(M, (0, 0), 0.9) + noise(AH, AW, 2, 61, octaves=2) * 0.2 * M
    img, _ = lit_object(M, hgt, WOOD, WOOD_WARM, 62, angle=20, nstr=4, cold=0.45)
    snowcap(img, M, 1, 63)
    return img


def eyes():
    img = layer()
    for x, y in ((842, 244), (852, 243)):                          # three times a man's height above the ground
        img[y, x:x + 2, :3] = hexc("e8f0c8"); img[y, x:x + 2, 3] = 1
        for dx, dy in ((-1, 0), (2, 0), (0, 1), (1, 1)):
            img[y + dy, x + dx, :3] = hexc("7d8c62"); img[y + dy, x + dx, 3] = 1
    return img


def glow(img, cx, cy, r, col, amt):
    yy, xx = np.mgrid[0:AH, 0:AW].astype(np.float32)
    a = np.clip(1 - np.hypot(xx - cx, (yy - cy) * 1.5) / r, 0, 1) ** 1.6 * amt
    q = np.floor(a * 9 + BAYER) / 9
    img[..., :3] += q[..., None] * col


def snowfall(seed, n, sizes=(1,)):
    img = layer(); r = np.random.default_rng(seed)
    for _ in range(n):
        x, y = r.integers(0, AW), r.integers(0, 430)
        s = r.choice(sizes)
        img[y:y + s, x:x + s, :3] = SNOW[5 + (s > 1)]; img[y:y + s, x:x + s, 3] = r.uniform(0.5, 1)
    return img


def fog(y0, y1, amt, col, seed):
    yy = np.arange(AH)[:, None].astype(np.float32)
    prof = np.clip(1 - np.abs(yy - (y0 + y1) / 2) / ((y1 - y0) / 2), 0, 1) ** 1.3
    n = cv2.resize(noise(AH, AW // 6, 8, seed, octaves=3), (AW, AH))
    a = np.clip((n - 0.3) * 1.8, 0, 1) * prof * amt
    q = np.floor(a * 6 + BAYER) / 6
    img = layer(); img[..., 3] = q; img[..., :3] = col
    return img


def compose():
    walls, stub, beams, foot_r = station()
    fig, foot_f = figure()
    # the fire throws the figure's shadow up the wall behind it: it separates him from the lit stones
    fm = (fig[..., 3] > 0.5).astype(np.float32)
    sh = cv2.warpAffine(fm, np.float32([[1.6, 0, FIRE[0] * (1 - 1.6)], [0, 1.6, 404 * (1 - 1.6)]]), (AW, AH))
    sh = cv2.GaussianBlur(sh, (0, 0), 1.5)
    q = np.floor(np.clip(sh, 0, 1) * 3 + BAYER) / 3
    for lay in (walls, stub):
        lay[..., :3] *= (1 - 0.45 * q)[..., None]
    shadow = footprint_shadow(np.maximum(foot_r, foot_f))
    P_, F_ = props_all(), foreground()
    sw = stump_and_sword()
    sw[:, :400] = 0                                                              # only the sword, no stump
    objs = np.zeros((AH, AW), np.float32)
    for lay in (walls, stub, fig, P_, F_):
        objs = np.maximum(objs, lay[..., 3])
    occl = np.clip(cv2.GaussianBlur(np.roll(objs, 3, 0), (0, 0), 3.5) * 1.6, 0, 1) * (1 - objs)
    L = dict(sky=sky(), mountains=mountains(),
             forest_far=forest(110, 50, 110, HY - 2, 8, HAZE_PINE, 0.45, 70),
             forest_mid=forest(80, 110, 220, HY + 6, 14, PINE, 0.06, 71, warm=True, avoid=(600, 700)),
             fog_base=fog(270, 330, 0.7, hexc("1e2836"), 90), ground=ground(shadow, occl), eyes=eyes(), walls=walls, beams=beams, figure=fig, fire=fire(),
             stub=stub, props=P_, fore=F_, sword=sw, grass=grass(161),
             trees_near=forest(2, 500, 560, AH + 40, 0, PINE, 0.0, 72, warm=True, xs=[10, 992]),
             snow=snowfall(80, 900, (1, 1, 1, 2)))
    # snow banked against the forest edge: trunks sink into it instead of standing on a ruler line
    bank = layer(); nz = noise(1, AW, 14, 171, octaves=3)[0]
    for x in range(AW):
        top = int(HY + 2 - nz[x] * 12)
        for y in range(top, HY + 16):
            k = (y - top) / max(1, HY + 16 - top)
            bank[y, x, :3] = SNOW[3 if y == top else 2 if k < 0.5 else 1]; bank[y, x, 3] = 1
    L["bank"] = bank
    # openings in the wall look into the dark beyond, not onto a lit snow panel
    holes = layer(); hm = np.zeros((AH, AW), bool)
    hm[404 - 84:404 - 54, 262:292] = True; hm[404 - 66:404, 478:508] = True
    yy_ = np.arange(AH)[:, None].astype(np.float32)
    v = np.clip((yy_ - 330) / 70, 0, 1) * 0.5 + noise(AH, AW, 6, 181, octaves=2) * 0.25   # snow beyond, lit lower
    lv = np.clip(np.floor(v * 5 + BAYER), 0, 4).astype(int)
    holes[hm, :3] = SNOW[lv[hm]]; holes[hm, 3] = 1
    door_floor = hm & (yy_ > 396)
    holes[door_floor, :3] = SNOW[5]
    jam = np.zeros((AH, AW), np.uint8)                                             # door jambs and lintel left standing
    cv2.rectangle(jam, (476, 404 - 68), (479, 404), 1, -1); cv2.rectangle(jam, (507, 404 - 68), (510, 404), 1, -1)
    cv2.rectangle(jam, (474, 404 - 70), (512, 404 - 66), 1, -1)
    jf = jam.astype(np.float32)
    jl, _ = lit_object(jf, cv2.GaussianBlur(jf, (0, 0), 0.8), WOOD, WOOD_WARM, 182, angle=90, nstr=4)
    snowcap(jl, jf, 2, 183)
    L["holes"] = holes; L["jambs"] = jl
    L["drift"] = drifts([L[k][..., 3] for k in ("figure", "props", "fore")])
    over(L["drift"], drifts([L[k][..., 3] for k in ("walls", "stub")], 98, big=18, scale=14))   # snow piled at the walls
    out = layer()
    for k in ("sky", "mountains", "forest_far", "forest_mid", "eyes", "bank", "ground", "fog_base", "holes", "walls", "jambs", "beams", "figure",
              "fire", "sword", "stub", "props", "fore", "drift", "grass", "trees_near", "snow"):
        over(out, L[k])
    keep = out[..., :3].copy(); figm = L["figure"][..., 3:4] > 0.5
    glow(out, FIRE[0], FIRE[1] - 8, 95, hexc("8a3a16"), 0.5)
    out[..., :3] = np.where(figm, keep, out[..., :3])                # no checker glow over the figure
    glow(out, 847, 244, 14, hexc("5a6a48"), 0.5)
    yy = np.arange(AH)[:, None].astype(np.float32)
    out[..., :3] *= np.clip(1 - (yy - 420) / 120, 0.25, 1)[..., None]   # quiet bottom for subtitles
    return out, L


if __name__ == "__main__":
    out, L = compose()
    (OUT / "north_layers").mkdir(parents=True, exist_ok=True)
    save(OUT / "north_plate.png", out)
    for k, v in L.items():
        cv2.imwrite(str(OUT / "north_layers" / f"{k}.png"),
                    (upscale(np.clip(v, 0, 1)) * 255).astype(np.uint8)[..., [2, 1, 0, 3]])
