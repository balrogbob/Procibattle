"""Procedural textures: the unit atlas and tileable world textures.

Needs numpy. Every texture here tiles seamlessly (the noise is periodic), and
every function takes a seed, so the same arguments always give the same image.

    atlas_image(scheme="desert", team="red", tile=128)    -> HxWx3 uint8
    world_texture("grass", size=256, seed=1)               -> HxWx3 uint8
    normal_map(height)                                     -> HxWx3 uint8
"""

import numpy as np

from . import atlas

# --------------------------------------------------------------------------- noise


def _rng(*key):
    import hashlib
    h = hashlib.sha256("-".join(str(k) for k in key).encode()).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "little"))


def value_noise(size, period, rng):
    """Tileable smooth value noise in [0, 1] (period = lattice cells across)."""
    period = max(1, int(period))
    grid = rng.random((period, period))
    coords = np.arange(size) * period / size
    i0 = np.floor(coords).astype(int)
    f = coords - i0
    f = f * f * (3.0 - 2.0 * f)
    i0 %= period
    i1 = (i0 + 1) % period
    y0, y1, fy = i0[:, None], i1[:, None], f[:, None]
    x0, x1, fx = i0[None, :], i1[None, :], f[None, :]
    top = grid[y0, x0] * (1 - fx) + grid[y0, x1] * fx
    bottom = grid[y1, x0] * (1 - fx) + grid[y1, x1] * fx
    return top * (1 - fy) + bottom * fy


def fbm(size, rng, period=4, octaves=5, gain=0.5, stretch=(1, 1)):
    """Fractal noise in [0, 1]. stretch=(sy, sx) multiplies the period per axis
    (e.g. (1, 8) gives streaks along x for brushed metal or wood grain)."""
    out = np.zeros((size, size))
    amp, total = 1.0, 0.0
    for o in range(octaves):
        p = period * (2 ** o)
        if stretch == (1, 1):
            n = value_noise(size, p, rng)
        else:
            n = _value_noise_aniso(size, max(1, int(p * stretch[0])), max(1, int(p * stretch[1])), rng)
        out += n * amp
        total += amp
        amp *= gain
    return out / total


def _value_noise_aniso(size, py, px, rng):
    grid = rng.random((py, px))

    def axis(period):
        c = np.arange(size) * period / size
        i0 = np.floor(c).astype(int)
        f = c - i0
        return i0 % period, (i0 + 1) % period, f * f * (3 - 2 * f)

    ya, yb, fy = axis(py)
    xa, xb, fx = axis(px)
    fy, fx = fy[:, None], fx[None, :]
    top = grid[ya[:, None], xa[None, :]] * (1 - fx) + grid[ya[:, None], xb[None, :]] * fx
    bot = grid[yb[:, None], xa[None, :]] * (1 - fx) + grid[yb[:, None], xb[None, :]] * fx
    return top * (1 - fy) + bot * fy


def worley(size, cells, rng, jitter=1.0):
    """Tileable cellular noise. Returns (F1, F2, cell_id) with distances in cell units."""
    pts = rng.random((cells, cells, 2)) * jitter + (1 - jitter) / 2
    ids = rng.permutation(cells * cells).reshape(cells, cells)
    c = (np.arange(size) + 0.5) * cells / size
    gy, gx = np.meshgrid(c, c, indexing="ij")
    cy, cx = np.floor(gy).astype(int), np.floor(gx).astype(int)
    f1 = np.full((size, size), 9.0)
    f2 = np.full((size, size), 9.0)
    cell = np.zeros((size, size), dtype=int)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ny, nx = cy + dy, cx + dx
            wy, wx = ny % cells, nx % cells
            py = ny + pts[wy, wx, 0]
            px = nx + pts[wy, wx, 1]
            d = np.sqrt((gy - py) ** 2 + (gx - px) ** 2)
            closer = d < f1
            f2 = np.where(closer, f1, np.minimum(f2, d))
            cell = np.where(closer, ids[wy, wx], cell)
            f1 = np.where(closer, d, f1)
    return f1, f2, cell


def warp(field, dx, dy, amount):
    """Sample `field` at positions offset by (dx, dy) * amount pixels, wrapping."""
    size = field.shape[0]
    yy, xx = np.mgrid[0:size, 0:size]
    sy = ((yy + (dy - 0.5) * amount).astype(int)) % size
    sx = ((xx + (dx - 0.5) * amount).astype(int)) % size
    return field[sy, sx]


def stretch(f):
    """Rescale a field to span exactly [0, 1]."""
    lo, hi = f.min(), f.max()
    return (f - lo) / (hi - lo + 1e-12)


def blur(img, radius=1):
    """Wrap-around box blur (keeps tiling)."""
    out = img.astype(float)
    for axis in (0, 1):
        acc = np.zeros_like(out)
        for k in range(-radius, radius + 1):
            acc += np.roll(out, k, axis=axis)
        out = acc / (2 * radius + 1)
    return out


# --------------------------------------------------------------------------- colour helpers

def rgb(c):
    return np.asarray(c, dtype=float).reshape(1, 1, 3)


def mix(a, b, t):
    t = np.asarray(t, dtype=float)
    if t.ndim == 2:
        t = t[:, :, None]
    return a * (1 - t) + b * t


def shade(img, factor):
    f = np.asarray(factor, dtype=float)
    if f.ndim == 2:
        f = f[:, :, None]
    return img * f


def palette(t, stops):
    """Map t in [0, 1] through colour stops [(position, (r, g, b)), ...]."""
    t = np.clip(t, 0, 1)
    pos = np.array([p for p, _ in stops])
    cols = np.array([c for _, c in stops], dtype=float)
    out = np.empty(t.shape + (3,))
    for ch in range(3):
        out[..., ch] = np.interp(t, pos, cols[:, ch])
    return out


def finish(img):
    return np.clip(img, 0, 255).astype(np.uint8)


def _speckle(size, rng, strength=10.0):
    return (rng.random((size, size)) - 0.5) * strength


# --------------------------------------------------------------------------- atlas tiles

def _tile_paint(n, sch, rng, style):
    camo = [rgb(c) for c in sch["camo"]]
    if style == "digital" or (style == "auto" and len(camo) >= 4 and sch is atlas.SCHEMES["urban"]):
        block = max(4, n // 16)
        small = n // block
        out = np.broadcast_to(camo[0], (n, n, 3)).copy()
        for i, col in enumerate(camo[1:]):
            m = stretch(fbm(small, rng, 2, 3)) > 0.6
            m = np.kron(m, np.ones((block, block))).astype(bool)
            out[m] = col[0, 0]
    elif len(camo) <= 2:  # near-flat paint (navy grey)
        out = mix(camo[0], camo[-1], fbm(n, rng, 2, 4))
    else:  # blotches: thresholded, domain-warped noise layers
        out = np.broadcast_to(camo[0], (n, n, 3)).copy()
        for i, col in enumerate(camo[1:]):
            f = stretch(fbm(n, rng, 3, 4))
            f = warp(f, fbm(n, rng, 4, 2), fbm(n, rng, 4, 2), n * 0.25)
            m = f > 0.58 + 0.02 * i
            out[m] = col[0, 0]
    grime = fbm(n, rng, 4, 5)
    out = shade(out, 0.9 + 0.18 * grime)
    return out + _speckle(n, rng, 8)[:, :, None]


def _tile_panel(n, sch, rng):
    base = rgb(sch["panel"])
    out = shade(np.broadcast_to(base, (n, n, 3)).copy(), 0.92 + 0.14 * fbm(n, rng, 4, 4))
    plates = 2
    step = n // plates
    yy, xx = np.mgrid[0:n, 0:n]
    # brick-offset plates with dark seams and light bevels
    off = ((yy // step) % 2) * (step // 2)
    lx = (xx + off) % step
    ly = yy % step
    seam = (lx < 2) | (ly < 2)
    bevel = ((lx >= 2) & (lx < 4)) | ((ly >= 2) & (ly < 4))
    out[bevel] *= 1.15
    out[seam] *= 0.55
    # rivets along the plate edges
    rivet = ((ly - 7) ** 2 + ((lx % (step // 4)) - step // 8) ** 2 <= 4)
    out[rivet] *= 1.3
    return out + _speckle(n, rng, 6)[:, :, None]


def _tile_team(n, team, rng):
    base = rgb(team)
    out = shade(np.broadcast_to(base, (n, n, 3)).copy(), 0.88 + 0.2 * fbm(n, rng, 3, 4))
    wear = fbm(n, rng, 8, 3) > 0.74
    out[wear] = out[wear] * 0.6 + 50
    return out + _speckle(n, rng, 6)[:, :, None]


def _tile_metal(n, rng, colour, brushed=True):
    f = fbm(n, rng, 2, 5, stretch=(1, 16) if brushed else (1, 1))
    out = shade(np.broadcast_to(rgb(colour), (n, n, 3)).copy(), 0.8 + 0.4 * f)
    return out + _speckle(n, rng, 10)[:, :, None]


def _tile_tread(n, rng):
    yy, xx = np.mgrid[0:n, 0:n]
    links = 8
    period = n // links
    lx = xx % period
    out = np.broadcast_to(rgb(atlas.FIXED_COLOURS["tread"]), (n, n, 3)).copy()
    gap = lx < period // 5
    grouser = (lx > period * 0.45) & (lx < period * 0.65)
    pin = (np.abs(yy - n // 2) < n // 10) & gap
    out[gap] *= 0.35
    out[grouser] *= 1.35
    out[pin] = rgb((120, 118, 112))[0, 0]
    out = shade(out, 0.85 + 0.25 * fbm(n, rng, 4, 4))
    return out + _speckle(n, rng, 10)[:, :, None]


def _tile_rubber(n, rng):
    yy, xx = np.mgrid[0:n, 0:n]
    out = np.broadcast_to(rgb(atlas.FIXED_COLOURS["rubber"]), (n, n, 3)).copy()
    chevron = ((xx + np.abs(yy - n // 2) // 2) % (n // 8)) < 3
    out[chevron] *= 0.55
    return shade(out, 0.9 + 0.2 * fbm(n, rng, 6, 3)) + _speckle(n, rng, 6)[:, :, None]


def _tile_glass(n, rng):
    yy, xx = np.mgrid[0:n, 0:n] / n
    out = palette(yy, [(0.0, (150, 200, 230)), (0.55, (70, 120, 165)), (1.0, (30, 55, 85))])
    streak = np.abs((xx + yy * 0.8) % 1.0 - 0.35) < 0.06
    out[streak] = out[streak] * 0.5 + 120
    return out + _speckle(n, rng, 4)[:, :, None]


def _tile_deck(n, rng):
    """Planks run down the tile (along v), so they run along a ship's length."""
    planks = 8
    w = n // planks
    yy, xx = np.mgrid[0:n, 0:n]
    idx = xx // w
    shade_per_plank = rng.uniform(0.8, 1.1, planks)[idx % planks]
    grain = _value_noise_aniso(n, 32, 2, rng) * 0.6 + fbm(n, rng, 4, 3) * 0.4
    out = shade(np.broadcast_to(rgb(atlas.FIXED_COLOURS["deck"]), (n, n, 3)).copy(), shade_per_plank * (0.8 + 0.35 * grain))
    out[(xx % w) == 0] *= 0.45
    ends = ((yy + (idx * 37) % n) % (n // 2)) == 0
    out[ends] *= 0.55
    return out + _speckle(n, rng, 6)[:, :, None]


def _tile_hull_low(n, rng):
    out = shade(np.broadcast_to(rgb(atlas.FIXED_COLOURS["hull_low"]), (n, n, 3)).copy(), 0.85 + 0.25 * fbm(n, rng, 3, 5))
    algae = fbm(n, rng, 6, 3) > 0.68
    out[algae] = out[algae] * 0.6 + rgb((30, 50, 20))[0, 0] * 0.4
    return out + _speckle(n, rng, 8)[:, :, None]


def _tile_cloth(n, colour, rng):
    yy, xx = np.mgrid[0:n, 0:n]
    weave = ((xx + yy) % 4 < 2) * 0.06 - 0.03
    out = shade(np.broadcast_to(rgb(colour), (n, n, 3)).copy(), 0.9 + 0.15 * fbm(n, rng, 4, 4) + weave)
    folds = fbm(n, rng, 3, 2, stretch=(4, 1))
    return shade(out, 0.88 + 0.2 * folds) + _speckle(n, rng, 6)[:, :, None]


def _tile_skin(n, colour, rng):
    return shade(np.broadcast_to(rgb(colour), (n, n, 3)).copy(), 0.92 + 0.12 * fbm(n, rng, 3, 4)) \
        + _speckle(n, rng, 4)[:, :, None]


def _tile_leather(n, rng):
    f1, _, _ = worley(n, 12, rng)
    out = shade(np.broadcast_to(rgb(atlas.FIXED_COLOURS["leather"]), (n, n, 3)).copy(),
                0.75 + 0.3 * np.clip(f1, 0, 1) + 0.15 * fbm(n, rng, 4, 3))
    return out + _speckle(n, rng, 6)[:, :, None]


def _tile_glow(n, rng):
    yy, xx = (np.mgrid[0:n, 0:n] + 0.5) / n - 0.5
    d = np.sqrt(xx ** 2 + yy ** 2) * 2
    return palette(d, [(0.0, (255, 252, 230)), (0.45, (255, 214, 110)), (1.0, (240, 140, 40))])


def _tile_insignia(n, paint_tile, team, rng):
    """Team roundel over the paint, framed by a white ring (reads well from above)."""
    yy, xx = (np.mgrid[0:n, 0:n] + 0.5) / n - 0.5
    d = np.sqrt(xx ** 2 + yy ** 2) * 2
    out = paint_tile.copy()
    t = rgb(team)
    white = rgb((235, 235, 230))
    dark = rgb((25, 25, 28))
    out[d < 0.92] = dark[0, 0]
    out[d < 0.84] = white[0, 0]
    out[d < 0.68] = t[0, 0]
    # five-point star: the ray at angle a (within one point) meets the edge
    # from the outer vertex P to the inner vertex Q at distance cross(P, Q-P) / cross(dir, Q-P)
    ang = np.arctan2(xx, -yy)
    k = 2 * np.pi / 5
    a = np.abs(np.mod(ang + k / 2, k) - k / 2)
    r_out, r_in = 0.46, 0.19
    px, py = r_out, 0.0
    qx, qy = r_in * np.cos(k / 2), r_in * np.sin(k / 2)
    ex, ey = qx - px, qy - py
    edge = (px * ey - py * ex) / (np.cos(a) * ey - np.sin(a) * ex)
    out[d < edge] = white[0, 0]
    return shade(out, 0.94 + 0.1 * fbm(n, rng, 4, 3))


def _tile_grille(n, rng):
    yy, xx = np.mgrid[0:n, 0:n]
    out = np.broadcast_to(rgb(atlas.FIXED_COLOURS["grille"]), (n, n, 3)).copy()
    slat = (yy % (n // 10)) < (n // 20)
    out[slat] *= 2.0
    frame = (xx < 4) | (xx >= n - 4) | (yy < 4) | (yy >= n - 4)
    out[frame] = rgb((90, 92, 94))[0, 0]
    return out + _speckle(n, rng, 6)[:, :, None]


def atlas_tiles(scheme="woodland", team="blue", tile=128, seed=0, skin=None, camo_style="auto"):
    """Every atlas tile as a dict name -> tile x tile x 3 float array."""
    sch = atlas.scheme(scheme)
    team_rgb = atlas.parse_colour(team)
    skin_rgb = atlas.parse_colour(skin) if skin is not None else atlas.FIXED_COLOURS["skin"]
    r = lambda name: _rng("atlas", scheme, seed, name)  # noqa: E731 - independent stream per tile
    t = {}
    t["paint"] = _tile_paint(tile, sch, r("paint"), camo_style)
    t["panel"] = _tile_panel(tile, sch, r("panel"))
    t["team"] = _tile_team(tile, team_rgb, r("team"))
    t["metal"] = _tile_metal(tile, r("metal"), atlas.FIXED_COLOURS["metal"])
    t["gunmetal"] = _tile_metal(tile, r("gunmetal"), atlas.FIXED_COLOURS["gunmetal"], brushed=False)
    t["tread"] = _tile_tread(tile, r("tread"))
    t["rubber"] = _tile_rubber(tile, r("rubber"))
    t["glass"] = _tile_glass(tile, r("glass"))
    t["deck"] = _tile_deck(tile, r("deck"))
    t["hull_low"] = _tile_hull_low(tile, r("hull_low"))
    t["skin"] = _tile_skin(tile, skin_rgb, r("skin"))
    t["cloth"] = _tile_cloth(tile, sch["cloth"], r("cloth"))
    t["leather"] = _tile_leather(tile, r("leather"))
    t["glow"] = _tile_glow(tile, r("glow"))
    t["insignia"] = _tile_insignia(tile, t["paint"], team_rgb, r("insignia"))
    t["grille"] = _tile_grille(tile, r("grille"))
    return t


def atlas_image(scheme="woodland", team="blue", tile=128, seed=0, skin=None, camo_style="auto"):
    """The full atlas (4x4 tiles) as an RGB uint8 array, ready for pngio.write_png."""
    tiles = atlas_tiles(scheme, team, tile, seed, skin, camo_style)
    g = atlas.GRID
    out = np.zeros((tile * g, tile * g, 3))
    for name, img in tiles.items():
        i = atlas.SLOT_INDEX[name]
        r, c = divmod(i, g)
        out[r * tile:(r + 1) * tile, c * tile:(c + 1) * tile] = img
    return finish(out)


# --------------------------------------------------------------------------- world textures

def _grass(n, rng):
    base = fbm(n, rng, 4, 5)
    blades = rng.random((n, n))
    blades = np.maximum(blades, np.roll(blades, 1, 0) * 0.9)
    t = base * 0.6 + blades * 0.4
    col = palette(t, [(0.0, (44, 74, 28)), (0.45, (72, 112, 40)), (0.8, (104, 146, 56)), (1.0, (150, 172, 80))])
    dry = fbm(n, rng, 3, 3) > 0.66
    col[dry] = col[dry] * 0.7 + rgb((150, 140, 80))[0, 0] * 0.3
    return col, t


def _dirt(n, rng):
    t = fbm(n, rng, 4, 6)
    f1, _, _ = worley(n, 24, rng)
    pebbles = np.clip(1 - f1 * 3.5, 0, 1)
    col = palette(t, [(0.0, (74, 52, 34)), (0.5, (110, 80, 52)), (1.0, (146, 112, 76))])
    col = mix(col, rgb((150, 136, 120)), pebbles * 0.6)
    return col + _speckle(n, rng, 12)[:, :, None], t * 0.7 + pebbles * 0.3


def _sand(n, rng):
    t = fbm(n, rng, 3, 5)
    yy, xx = np.mgrid[0:n, 0:n]
    ripples = np.sin((yy + fbm(n, rng, 2, 3) * n * 0.25) * 2 * np.pi * 10 / n) * 0.5 + 0.5
    h = t * 0.6 + ripples * 0.4
    col = palette(h, [(0.0, (186, 160, 110)), (0.6, (216, 192, 140)), (1.0, (236, 218, 172))])
    return col + _speckle(n, rng, 14)[:, :, None], h


def _rock(n, rng):
    f1, f2, cell = worley(n, 7, rng)
    cracks = np.clip((f2 - f1) * 4, 0, 1)
    t = fbm(n, rng, 4, 6)
    tone = (cell % 7) / 7.0
    h = t * 0.5 + cracks * 0.4 + tone * 0.1
    col = palette(t * 0.7 + tone * 0.3, [(0.0, (88, 86, 84)), (0.5, (124, 120, 114)), (1.0, (160, 156, 148))])
    col = shade(col, 0.35 + 0.65 * cracks)
    return col + _speckle(n, rng, 10)[:, :, None], h


def _snow(n, rng):
    t = fbm(n, rng, 3, 5)
    col = palette(t, [(0.0, (196, 208, 224)), (0.6, (232, 238, 246)), (1.0, (252, 252, 255))])
    sparkle = rng.random((n, n)) > 0.995
    col[sparkle] = 255
    return col, t


def _water(n, rng):
    f1, f2, _ = worley(n, 8, rng)
    caustic = np.clip(1 - (f2 - f1) * 3, 0, 1) ** 3
    t = fbm(n, rng, 2, 4)
    col = palette(t, [(0.0, (18, 52, 92)), (0.5, (28, 82, 128)), (1.0, (40, 110, 150))])
    col = col + caustic[:, :, None] * rgb((70, 110, 120))
    return col, t * 0.5 + caustic * 0.5


def _mud(n, rng):
    t = fbm(n, rng, 3, 6)
    f1, _, _ = worley(n, 6, rng)
    puddle = np.clip((0.35 - f1) * 6, 0, 1) * (fbm(n, rng, 2, 3) > 0.45)
    col = palette(t, [(0.0, (52, 40, 28)), (0.6, (82, 64, 44)), (1.0, (110, 88, 62))])
    col = mix(col, rgb((60, 58, 50)), puddle * 0.7)
    return col + _speckle(n, rng, 8)[:, :, None], t * (1 - puddle * 0.8)


def _asphalt(n, rng):
    t = fbm(n, rng, 8, 4)
    col = palette(t, [(0.0, (42, 42, 44)), (1.0, (78, 78, 80))])
    grit = rng.random((n, n))
    col[grit > 0.97] += 50
    col[grit < 0.03] -= 20
    return col, t


def _cobble(n, rng):
    f1, f2, cell = worley(n, 8, rng, jitter=0.6)
    edge = np.clip((f2 - f1) * 5, 0, 1)
    stone = edge > 0.18
    tone = ((cell * 2654435761) % 1000) / 1000.0
    col = palette(tone * 0.6 + fbm(n, rng, 6, 3) * 0.4,
                  [(0.0, (96, 92, 86)), (0.5, (132, 126, 116)), (1.0, (162, 154, 140))])
    col = shade(col, 0.6 + 0.4 * np.sqrt(edge))
    col[~stone] = rgb((58, 52, 44))[0, 0]
    return col + _speckle(n, rng, 10)[:, :, None], np.where(stone, np.sqrt(edge), 0.0)


def _concrete(n, rng):
    t = fbm(n, rng, 4, 6)
    col = palette(t, [(0.0, (132, 132, 128)), (1.0, (176, 174, 168))])
    yy, xx = np.mgrid[0:n, 0:n]
    joint = ((xx + n // 4) % (n // 2) < 2) | ((yy + n // 4) % (n // 2) < 2)
    col[joint] *= 0.6
    stains = fbm(n, rng, 2, 3) > 0.62
    col[stains] *= 0.85
    return col + _speckle(n, rng, 12)[:, :, None], np.where(joint, 0.0, t)


def _forest(n, rng):
    t = fbm(n, rng, 4, 5)
    col = palette(t, [(0.0, (48, 38, 24)), (0.5, (78, 60, 36)), (1.0, (96, 84, 46))])
    for _ in range(3):  # scattered leaves and needles
        leaf = rng.random((n, n)) > 0.94
        leaf = leaf | np.roll(leaf, 1, 1)
        tint = rgb(rng.choice([(120, 84, 34), (150, 110, 40), (70, 90, 36)]))
        col[leaf] = tint[0, 0] * rng.uniform(0.7, 1.1)
    moss = fbm(n, rng, 3, 3) > 0.62
    col[moss] = col[moss] * 0.5 + rgb((54, 88, 34))[0, 0] * 0.5
    return col, t


def _gravel(n, rng):
    f1, f2, cell = worley(n, 20, rng)
    stone = (f2 - f1) > 0.12
    tone = ((cell * 40503) % 997) / 997.0
    col = palette(tone, [(0.0, (90, 86, 80)), (0.5, (140, 134, 124)), (1.0, (180, 172, 160))])
    col = shade(col, 0.6 + 0.5 * np.clip(1 - f1, 0, 1))
    col[~stone] = rgb((60, 54, 46))[0, 0]
    return col, np.where(stone, 1 - f1, 0.0)


def _lava(n, rng):
    f1, f2, _ = worley(n, 6, rng)
    cracks = np.clip(1 - (f2 - f1) * 5, 0, 1) ** 2
    t = fbm(n, rng, 3, 5)
    crust = palette(t, [(0.0, (30, 24, 22)), (1.0, (70, 56, 48))])
    hot = palette(cracks, [(0.0, (120, 20, 0)), (0.6, (240, 110, 10)), (1.0, (255, 230, 120))])
    return mix(crust, hot, cracks), 1 - cracks


def _ice(n, rng):
    f1, f2, _ = worley(n, 5, rng)
    cracks = np.clip((f2 - f1) * 8, 0, 1)
    t = fbm(n, rng, 3, 4)
    col = palette(t, [(0.0, (150, 190, 214)), (1.0, (214, 236, 246))])
    col = shade(col, 0.75 + 0.25 * cracks)
    return col, t * 0.3 + cracks * 0.7


WORLD_TEXTURES = {
    "grass": _grass, "dirt": _dirt, "sand": _sand, "rock": _rock, "snow": _snow, "water": _water,
    "mud": _mud, "asphalt": _asphalt, "cobble": _cobble, "concrete": _concrete, "forest": _forest,
    "gravel": _gravel, "lava": _lava, "ice": _ice,
}


def world_texture(name, size=256, seed=0, with_height=False):
    """Seamless world texture. with_height=True also returns its height field (for normal_map)."""
    try:
        fn = WORLD_TEXTURES[name]
    except KeyError:
        raise ValueError(f"unknown world texture {name!r}: use one of {sorted(WORLD_TEXTURES)}") from None
    col, height = fn(size, _rng("world", name, seed))
    col = finish(col)
    return (col, height) if with_height else col


def normal_map(height, strength=4.0):
    """Tangent-space normal map (OpenGL convention, +Y up) from a height field."""
    h = blur(height, 1)
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    n = np.stack([-dx, dy, np.ones_like(h)], axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return finish((n * 0.5 + 0.5) * 255)


def terrain_blend(heightmap, size=None, seed=0, layers=None):
    """Paint a terrain colour map from a heightmap in [0, 1] (water, sand,
    grass, rock, snow by height). Returns a uint8 RGB image the size of the
    heightmap; the layer textures repeat every `tile` pixels."""
    h = np.asarray(heightmap, dtype=float)
    hh, ww = h.shape
    layers = layers or [(0.0, "water"), (0.30, "sand"), (0.36, "grass"), (0.62, "rock"), (0.82, "snow")]
    tile = size or 128
    out = np.zeros((hh, ww, 3))
    weight_total = np.zeros((hh, ww))
    noise = value_noise(max(hh, ww), 8, _rng("blend", seed))[:hh, :ww] * 0.04
    for i, (start, name) in enumerate(layers):
        end = layers[i + 1][0] if i + 1 < len(layers) else 1.01
        tex = world_texture(name, tile, seed).astype(float)
        reps = (hh // tile + 1, ww // tile + 1, 1)
        tex = np.tile(tex, reps)[:hh, :ww]
        hv = h + noise
        w = np.clip(np.minimum(hv - start + 0.03, end - hv + 0.03) / 0.03, 0, 1)
        out += tex * w[:, :, None]
        weight_total += w
    return finish(out / np.maximum(weight_total, 1e-6)[:, :, None])
